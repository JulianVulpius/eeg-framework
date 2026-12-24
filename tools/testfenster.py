import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

import lokalseite
import paket
import run_tests as rt
import starten

PAGE = Path(__file__).resolve().parent / 'testfenster.html'
ICON = Path(__file__).resolve().parent / 'symbole' / 'testen.ico'
PORTS = range(8020, 8030)
APP_NAME = 'eeg-testfenster'
IDLE_SECONDS = 600
MAX_LINES = 6000
OFFERED = [
    ('Empfohlen', ['schnell', 'alles']),
    ('Einzelne Bereiche', ['backend', 'frontend', 'engine', 'klick']),
    ('Besondere Prüfungen', ['selbsttest', 'einrichtung', 'startprobe', 'abdeckung']),
]
ENGLISH_GROUPS = {'Empfohlen': 'Recommended', 'Einzelne Bereiche': 'Single parts', 'Besondere Prüfungen': 'Special checks'}
ENGLISH_SUITES = {
    'schnell': ('Quick test', 'about 1-2 min', 'The most important after every small change'),
    'alles': ('All', 'about 15-20 min', 'All parts together, before an update in the lab'),
    'backend': ('Backend', 'about 3-5 min', 'All server tests: data, rights, export, backup ...'),
    'frontend': ('Frontend', 'about 2-3 min', 'Web app: logic, texts, components, build'),
    'engine': ('Engine', 'about 1 min', 'Markers, LSL, smartwatch sources (simulated)'),
    'klick': ('Click tests', 'about 5-10 min', 'A real browser clicks through the app (all pages, all roles)'),
    'selbsttest': ('Self-test', 'about 40 min', 'Checks the tests: errors built in on purpose have to be found'),
    'einrichtung': ('Check the setup', 'about 10 s', 'Is everything set up? Python, Node.js, packages, database, '
                    'test browser, symbol (changes nothing)'),
    'startprobe': ('Start probe', 'about 1 min', 'Starts the EEG Framework like the desktop symbol, in the console '
                   'window and in its own window, checks every answer and stops it again'),
    'abdeckung': ('Coverage', 'about 5 min', 'How much program code the tests run (report in the browser)'),
}
COVERS = {'alles': ['schnell', 'backend', 'frontend', 'engine', 'klick']}
STEP_START = re.compile(r'^\[(\d+)/(\d+)\] (.+)$')
STEP_END = re.compile(r'^\s+-> (OK|FEHLER|HINWEIS) \((\d+) s\)')
STEP_SKIPPED = re.compile(r'^\s+-> übersprungen: (.*)$')
PROBE_LINE = re.compile(r'^\[(\d+)/(\d+)\] (.+?) \.\.\. (.+?)(?: \((\d+) s\))?$')
RUN_DIR = re.compile(r'^Protokolle: (.+)$')
STATUS_OF_CODE = {0: 'ok', 1: 'fehler', 2: 'uebersprungen'}
TEST_PROFILE = 'eeg-framework-tests'


def offered_keys():
    return [key for _, keys in OFFERED for key in keys]


def suites_for_page(german=None):
    german = paket.german() if german is None else german
    groups = []
    for title, keys in OFFERED:
        suites = []
        for key in keys:
            name, duration, description = rt.SUITES[key][:3] if german else ENGLISH_SUITES[key]
            suites.append({'key': key, 'title': name, 'duration': duration, 'description': description,
                           'covers': COVERS.get(key, [])})
        groups.append({'title': title if german else ENGLISH_GROUPS[title], 'suites': suites})
    return groups


def default_command(key):
    return [sys.executable, '-u', str(Path(__file__).resolve().parent / 'run_tests.py'), key]


class TestRuns:

    def __init__(self, command=default_command, cwd=None, echo=print):
        self.command, self.cwd, self.echo = command, cwd or rt.ROOT, echo
        self.lock = threading.Lock()
        self.running, self.cancelled, self.current, self.process, self.thread = False, False, None, None, None
        self.queue, self.results, self.lines, self.dropped = [], [], [], 0
        self.started, self.finished = None, None

    def start(self, keys):
        with self.lock:
            if self.running:
                return False
            self.running, self.cancelled, self.current = True, False, None
            self.queue, self.results, self.lines, self.dropped = list(keys), [], [], 0
            self.started, self.finished = time.time(), None
        self.thread = threading.Thread(target=self.work, daemon=True)
        self.thread.start()
        return True

    def cancel(self):
        with self.lock:
            if not self.running:
                return False
            self.cancelled = True
            process = self.process
        starten.kill_tree(process)
        return True

    def add_line(self, text):
        with self.lock:
            self.lines.append(text)
            if len(self.lines) > MAX_LINES:
                self.dropped += len(self.lines) - MAX_LINES
                del self.lines[:len(self.lines) - MAX_LINES]

    def read_line(self, result, line):
        self.add_line(line)
        steps = result['steps']
        with self.lock:
            found = RUN_DIR.match(line)
            if found:
                result['run_dir'] = found.group(1).strip()
                return
            found = PROBE_LINE.match(line)
            if found:
                status = found.group(4).strip()
                steps.append({'title': found.group(3), 'status': 'ok' if status == 'erkannt' else 'fehler',
                              'seconds': int(found.group(5) or 0), 'why': '' if status == 'erkannt' else status,
                              'number': int(found.group(1)), 'of': int(found.group(2))})
                return
            found = STEP_START.match(line)
            if found:
                steps.append({'title': found.group(3), 'status': 'laeuft', 'seconds': 0, 'why': '',
                              'number': int(found.group(1)), 'of': int(found.group(2))})
                return
            if not steps or steps[-1]['status'] != 'laeuft':
                return
            found = STEP_END.match(line)
            if found:
                steps[-1].update(status={'OK': 'ok', 'FEHLER': 'fehler', 'HINWEIS': 'hinweis'}[found.group(1)],
                                 seconds=int(found.group(2)))
                return
            found = STEP_SKIPPED.match(line)
            if found:
                steps[-1].update(status='uebersprungen', why=found.group(1))

    def work(self):
        for key in list(self.queue):
            title = rt.SUITES[key][0] if key in rt.SUITES else key
            result = {'key': key, 'title': title, 'status': 'laeuft', 'steps': [], 'run_dir': '', 'seconds': 0}
            with self.lock:
                if self.cancelled:
                    result['status'] = 'abgebrochen'
                    self.results.append(result)
                    continue
                self.current = key
                self.results.append(result)
            began = time.time()
            self.add_line(f'===== {title} =====')
            code = self.run_one(key, result)
            with self.lock:
                for step in result['steps']:
                    if step['status'] == 'laeuft':
                        step['status'] = 'abgebrochen' if self.cancelled else 'fehler'
                result['seconds'] = round(time.time() - began)
                result['status'] = 'abgebrochen' if self.cancelled else STATUS_OF_CODE.get(code, 'fehler')
        with self.lock:
            self.running, self.current, self.process, self.finished = False, None, None, time.time()

    def run_one(self, key, result):
        env = rt.child_env(PYTHONUNBUFFERED='1')
        try:
            process = subprocess.Popen([str(part) for part in self.command(key)], cwd=self.cwd, env=env,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                       **starten.popen_kwargs())
        except OSError as exc:
            self.add_line(f'Konnte nicht gestartet werden: {exc}')
            return 127
        with self.lock:
            self.process = process
        for raw in iter(process.stdout.readline, b''):
            line = raw.decode('utf-8', errors='replace').rstrip('\r\n')
            self.read_line(result, line)
            if self.echo:
                self.echo(line)
        process.stdout.close()
        return process.wait()

    def state(self, since=0):
        with self.lock:
            first = max(0, since - self.dropped)
            return {
                'running': self.running, 'cancelled': self.cancelled, 'current': self.current,
                'queue': list(self.queue), 'results': json.loads(json.dumps(self.results)),
                'lines': self.lines[first:], 'next': self.dropped + len(self.lines),
                'started': self.started, 'finished': self.finished,
            }


class Handler(lokalseite.Handler):
    server_version = 'EEGTestfenster'
    app_name = APP_NAME

    def icon(self):
        return ICON

    def get(self, path):
        if path == '/api/state':
            since = re.search(r'[?&]since=(\d+)', self.path)
            self.app.seen()
            return self.send_json(200, self.app.runs.state(int(since.group(1)) if since else 0))
        return self.refuse(404, lokalseite.UNKNOWN)

    def post(self, path, data):
        self.app.seen()
        if path == '/api/run':
            keys = data.get('suites')
            allowed = offered_keys()
            if not isinstance(keys, list) or not keys or any(key not in allowed for key in keys):
                return self.refuse(400, 'Unbekannte Auswahl.')
            ordered = [key for key in allowed if key in keys]
            if not self.app.runs.start(ordered):
                return self.refuse(409, 'Es läuft schon ein Test.')
            return self.send_json(200, {'started': ordered})
        if path == '/api/cancel':
            return self.send_json(200, {'cancelled': self.app.runs.cancel()})
        if path == '/api/open':
            return self.send_json(200, {'opened': self.app.open_folder(data.get('what'))})
        if path == '/api/quit':
            return self.quit_soon()
        return self.refuse(404, lokalseite.UNKNOWN)


Server = lokalseite.Server


class TestWindow:
    def __init__(self, command=default_command, port=None, opener=None, echo=print, cwd=None):
        self.key = secrets.token_urlsafe(24)
        self.runs = TestRuns(command=command, cwd=cwd, echo=echo)
        self.opener = opener or self.open_in_explorer
        self.last_seen = time.time()
        self.server = None
        for candidate in ([port] if port is not None else PORTS):
            try:
                self.server = Server(('127.0.0.1', candidate), Handler)
                break
            except OSError:
                continue
        if self.server is None:
            raise OSError('Kein freier Port für die Testseite (8020-8029).')
        self.server.app = self
        self.port = self.server.server_address[1]
        self.url = f'http://127.0.0.1:{self.port}/'

    def page(self):
        text = PAGE.read_text(encoding='utf-8')
        return (text.replace('__KEY__', self.key).replace('__LANG__', 'de' if paket.german() else 'en')
                .replace('__SUITES__', json.dumps(suites_for_page(), ensure_ascii=False).replace('</', '<\\/')))

    def seen(self):
        self.last_seen = time.time()

    def open_in_explorer(self, path):
        if rt.WINDOWS:
            os.startfile(str(path))
            return True
        return False

    def open_folder(self, what):
        folder = rt.RESULTS
        if what == 'run':
            with self.runs.lock:
                named = [result['run_dir'] for result in self.runs.results if result.get('run_dir')]
            if named and Path(named[-1]).resolve().parent == rt.RESULTS.resolve() and Path(named[-1]).is_dir():
                folder = Path(named[-1])
        if not folder.is_dir():
            return False
        return bool(self.opener(folder))

    def quit(self):
        self.runs.cancel()
        self.server.shutdown()

    def idle(self):
        return not self.runs.running and time.time() - self.last_seen > IDLE_SECONDS

    def serve(self):
        def watchdog():
            while True:
                time.sleep(15)
                if self.idle():
                    self.quit()
                    return
        threading.Thread(target=watchdog, daemon=True).start()
        try:
            self.server.serve_forever()
        finally:
            self.runs.cancel()
            self.server.server_close()


def open_window(url, finder=None, window_class=None, browser_open=webbrowser.open):
    import fenster
    browser = (finder or fenster.find_browser)()
    if not browser:
        browser_open(url)
        return None
    profile = fenster.profile_dir().with_name(TEST_PROFILE)
    command = fenster.browser_command(browser, url, profile, not profile.exists())
    return (window_class or fenster.Window)(command, profile)


def follow(window, on_closed):
    def wait():
        window.ended.wait()
        if not window.handed_over():
            on_closed()
    threading.Thread(target=wait, daemon=True).start()


def running_instance():
    for port in PORTS:
        if not starten.port_open(port, host='127.0.0.1', timeout=0.2):
            continue
        try:
            with starten.LOCAL.open(f'http://127.0.0.1:{port}/api/ping', timeout=2) as response:
                if json.loads(response.read().decode('utf-8')).get('app') == APP_NAME:
                    return f'http://127.0.0.1:{port}/'
        except (OSError, ValueError):
            continue
    return None


def main(argv):
    words = [word.lower().lstrip('-') for word in argv]
    if starten.without_console() and starten.hand_over_to_hidden_console(Path(__file__).resolve(), [*argv, 'fenster']):
        return 0
    in_window = 'fenster' in words
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    print('\n EEG Framework - Tests')
    print(' ' + '=' * 60)
    already = running_instance()
    if already:
        print(paket.tr(f' Die Testseite ist schon offen: {already}', f' The test page is already open: {already}'))
        if in_window:
            open_window(already)
            return 0
        webbrowser.open(already)
        time.sleep(3)
        return 0
    try:
        window = TestWindow()
    except OSError as exc:
        print(f' {exc}')
        return 1
    starten.console_title('EEG Framework - Tests (Fenster schließen = beenden)')
    print(paket.tr(f' Die Testseite ist im Browser geöffnet: {window.url}\n'
                   ' Dort die Tests ankreuzen und starten. Dieses Fenster offen lassen. Hier läuft mit, was die Tests\n'
                   ' ausgeben. Beenden: dieses Fenster schließen (oder "Testseite beenden" auf der Seite).\n'
                   f' Ergebnisse und Protokolle: {rt.RESULTS}\n',
                   f' The test page is open in the browser: {window.url}\n'
                   ' Tick the tests there and start them. Keep this window open. It shows what the tests print.\n'
                   ' End: close this window (or "end the test page" on the page).\n'
                   f' Results and logs: {rt.RESULTS}\n'))
    if in_window:
        shown = open_window(window.url)
        if shown is not None:
            follow(shown, window.quit)
    elif 'ohne-browser' not in words:
        webbrowser.open(window.url)
    try:
        window.serve()
    except KeyboardInterrupt:
        pass
    print(paket.tr('\n Beendet.', '\n Ended.'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
