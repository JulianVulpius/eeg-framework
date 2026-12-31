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

import local_page
import installed_app
import run_tests as rt
import launch

PAGE = Path(__file__).resolve().parent / 'test_runner_window.html'
ICON = Path(__file__).resolve().parent / 'icons' / 'tests.ico'
PORTS = range(8020, 8030)
APP_NAME = 'eeg-test-window'
IDLE_SECONDS = 600
MAX_LINES = 6000
OFFERED = [
    ('Recommended', ['quick', 'all']),
    ('Single parts', ['backend', 'frontend', 'engine', 'clicks']),
    ('Special checks', ['self-test', 'setup', 'start-probe', 'coverage']),
]
GERMAN_GROUPS = {'Recommended': 'Empfohlen', 'Single parts': 'Einzelne Bereiche', 'Special checks': 'Besondere Prüfungen'}
GERMAN_SUITES = {
    'quick': ('Schnelltest', 'ca. 1-2 Min.', 'Das Wichtigste nach jeder kleinen Änderung'),
    'all': ('Alles', 'ca. 10-15 Min.', 'Alle Bereiche zusammen, vor einem Update im Labor'),
    'backend': ('Backend', 'ca. 1-2 Min.', 'Alle Server-Tests: Daten, Rechte, Export, Sicherung ...'),
    'frontend': ('Frontend', 'ca. 2-3 Min.', 'Oberfläche: Logik, Texte, Komponenten, Build'),
    'engine': ('Engine', 'ca. 1 Min.', 'Marker, LSL, Smartwatch-Quellen (simuliert)'),
    'clicks': ('Klicktests', 'ca. 5-10 Min.', 'Ein echter Browser klickt durch die App (alle Seiten, alle Rollen)'),
    'self-test': ('Selbsttest', 'ca. 30 Min.', 'Prüft die Tests: absichtlich eingebaute Fehler müssen auffallen'),
    'setup': ('Einrichtung prüfen', 'ca. 10 s', 'Ist alles eingerichtet? Python, Node.js, Pakete, Datenbank, '
              'Testbrowser, Symbole (ändert nichts)'),
    'start-probe': ('Startprobe', 'ca. 1 Min.', 'Startet das EEG Framework wie das Symbol auf dem Desktop, einmal im '
                    'Konsolenfenster und einmal im eigenen Fenster, prüft jede Antwort und beendet es wieder'),
    'coverage': ('Abdeckung', 'ca. 5 Min.', 'Wie viel Programmcode die Tests ausführen (Bericht im Browser)'),
}
GERMAN_LINES = (
    ('Project checks (batch files, texts, guides, syntax)', 'Projektprüfungen (Batch-Dateien, Texte, Anleitungen, Syntax)'),
    ('Backend safety net (login, rights, migrations, packages, export columns)',
     'Sicherheitsnetz des Servers (Anmeldung, Rechte, Migrationen, Pakete, Exportspalten)'),
    ('Backend: all tests', 'Server: alle Tests'),
    ('Frontend: logic and safety tests (texts, components, menu, tours, API addresses)',
     'Oberfläche: Logik und Sicherheitstests (Texte, Komponenten, Menü, Touren, API-Adressen)'),
    ('Frontend: build (like start.bat lan, into a test folder)', 'Oberfläche: Bau (wie start.bat lan, in einen Testordner)'),
    ('Frontend: code style (ESLint)', 'Oberfläche: Codestil (ESLint)'),
    ('Engine: markers, LSL, sources (simulated)', 'Engine: Marker, LSL, Quellen (simuliert)'),
    ('Click tests in the browser (own test server, own test database)',
     'Klicktests im Browser (eigener Testserver, eigene Testdatenbank)'),
    ('Check the setup (Python, Node.js, packages, database, test browser, icons)',
     'Einrichtung prüfen (Python, Node.js, Pakete, Datenbank, Testbrowser, Symbole)'),
    ('Start probe (start backend, engine and web app, let them answer, stop them)',
     'Startprobe (Backend, Engine und Oberfläche starten, antworten lassen, beenden)'),
    ('Window probe (open the own window, show the app, closing the window stops everything)',
     'Fensterprobe (eigenes Fenster öffnen, App zeigen, Fenster schließen beendet alles)'),
    ('Coverage of the backend: tests with measurement', 'Abdeckung des Servers: Tests mit Messung'),
    ('Coverage of the backend: report', 'Abdeckung des Servers: Bericht'),
    ('Coverage of the backend: overview', 'Abdeckung des Servers: Übersicht'),
    ('Coverage of the frontend', 'Abdeckung der Oberfläche'),
    ('The Python environment of the backend is missing (backend\\venv). Run setup.bat first.',
     'Die Python-Umgebung des Servers fehlt (backend\\venv). Zuerst setup.bat ausführen.'),
    ('The Python environment of the engine is missing (engine\\venv). Run setup.bat first.',
     'Die Python-Umgebung der Engine fehlt (engine\\venv). Zuerst setup.bat ausführen.'),
    ('The Django packages are missing in backend\\venv.', 'Django-Pakete fehlen in backend\\venv.'),
    ('Node.js is not installed (see docs\\DEVELOPER.md, section 2).',
     'Node.js ist nicht installiert (siehe docs\\DEVELOPER.md, Abschnitt 2).'),
    ('The packages of the frontend are missing (frontend\\node_modules).',
     'Die Pakete der Oberfläche fehlen (frontend\\node_modules).'),
    ('The backend misses the package waitress (the server of the click tests and of start.bat lan).',
     'Dem Server fehlt das Paket waitress (für die Klicktests und start.bat lan).'),
    ('Playwright is missing in frontend\\node_modules.', 'Playwright fehlt in frontend\\node_modules.'),
    ('The test browser of Playwright is not installed (once, free, about 150 MB).',
     'Der Testbrowser von Playwright ist nicht installiert (einmalig, kostenlos, ca. 150 MB).'),
    ('is in use (is a server of the click tests still running?). Please close its window.',
     'ist belegt (läuft noch ein Klicktest-Server?). Bitte dessen Fenster schließen.'),
    ('The package coverage is missing (only for the coverage report, free).',
     'Das Paket coverage fehlt (nur für den Abdeckungsbericht, kostenlos).'),
    ('The package @vitest/coverage-v8 is missing (only for the coverage report, free).',
     'Das Paket @vitest/coverage-v8 fehlt (nur für den Abdeckungsbericht, kostenlos).'),
    ('is in use. Is the EEG Framework running? The start probe starts it itself: please close it first.',
     'ist belegt. Läuft das EEG Framework gerade? Die Startprobe startet es selbst: bitte erst beenden.'),
    ('To fix it: cd', 'Abhilfe: cd'),
    ('A test is already running.', 'Es läuft schon ein Test.'),
    ('  and then  ', '  und dann  '),
)
COVERS = {'all': ['quick', 'backend', 'frontend', 'engine', 'clicks']}
STEP_START = re.compile(r'^\[(\d+)/(\d+)\] (.+)$')
STEP_END = re.compile(r'^\s+-> (OK|FAILED|NOTE) \((\d+) s\)')
STEP_SKIPPED = re.compile(r'^\s+-> skipped: (.*)$')
PROBE_LINE = re.compile(r'^\[(\d+)/(\d+)\] (.+?) \.\.\. (.+?)(?: \((\d+) s\))?$')
RUN_DIR = re.compile(r'^Logs: (.+)$')
STATUS_OF_CODE = {0: 'ok', 1: 'failed', 2: 'skipped'}
TEST_PROFILE = 'eeg-framework-tests'


def offered_keys():
    return [key for _, keys in OFFERED for key in keys]


def suites_for_page(german=None):
    german = installed_app.german() if german is None else german
    groups = []
    for title, keys in OFFERED:
        suites = []
        for key in keys:
            name, duration, description = GERMAN_SUITES[key] if german else rt.SUITES[key][:3]
            suites.append({'key': key, 'title': name, 'duration': duration, 'description': description,
                           'covers': COVERS.get(key, [])})
        groups.append({'title': GERMAN_GROUPS[title] if german else title, 'suites': suites})
    return groups


def shown_text(text, german=None):
    if installed_app.german() if german is None else german:
        for english, spoken in GERMAN_LINES:
            text = text.replace(english, spoken)
    return text


def default_command(key):
    return [sys.executable, '-u', str(Path(__file__).resolve().parent / 'run_tests.py'), key]


class TestRuns:

    def __init__(self, command=default_command, cwd=None, echo=print):
        self.command, self.cwd, self.echo = command, cwd or rt.ROOT, echo
        self.lock = threading.Lock()
        self.running, self.cancelled, self.current, self.process, self.thread = False, False, None, None, None
        self.queue, self.results, self.output = [], [], local_page.KeptLines(MAX_LINES)
        self.started, self.finished = None, None

    def start(self, keys):
        with self.lock:
            if self.running:
                return False
            self.running, self.cancelled, self.current = True, False, None
            self.queue, self.results, self.output = list(keys), [], local_page.KeptLines(MAX_LINES)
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
        launch.kill_tree(process)
        return True

    def add_line(self, text):
        with self.lock:
            self.output.add(text)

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
                steps.append({'title': found.group(3), 'status': 'ok' if status == 'found' else 'failed',
                              'seconds': int(found.group(5) or 0), 'why': '' if status == 'found' else status,
                              'number': int(found.group(1)), 'of': int(found.group(2))})
                return
            found = STEP_START.match(line)
            if found:
                steps.append({'title': shown_text(found.group(3)), 'status': 'running', 'seconds': 0, 'why': '',
                              'number': int(found.group(1)), 'of': int(found.group(2))})
                return
            if not steps or steps[-1]['status'] != 'running':
                return
            found = STEP_END.match(line)
            if found:
                steps[-1].update(status={'OK': 'ok', 'FAILED': 'failed', 'NOTE': 'note'}[found.group(1)],
                                 seconds=int(found.group(2)))
                return
            found = STEP_SKIPPED.match(line)
            if found:
                steps[-1].update(status='skipped', why=shown_text(found.group(1)))

    def work(self):
        for key in list(self.queue):
            title = rt.SUITES[key][0] if key in rt.SUITES else key
            result = {'key': key, 'title': title, 'status': 'running', 'steps': [], 'run_dir': '', 'seconds': 0}
            with self.lock:
                if self.cancelled:
                    result['status'] = 'cancelled'
                    self.results.append(result)
                    continue
                self.current = key
                self.results.append(result)
            began = time.time()
            self.add_line(f'===== {title} =====')
            code = self.run_one(key, result)
            with self.lock:
                for step in result['steps']:
                    if step['status'] == 'running':
                        step['status'] = 'cancelled' if self.cancelled else 'failed'
                result['seconds'] = round(time.time() - began)
                result['status'] = 'cancelled' if self.cancelled else STATUS_OF_CODE.get(code, 'failed')
        with self.lock:
            self.running, self.current, self.process, self.finished = False, None, None, time.time()

    def run_one(self, key, result):
        env = rt.child_env(PYTHONUNBUFFERED='1')
        try:
            process = subprocess.Popen([str(part) for part in self.command(key)], cwd=self.cwd, env=env,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                       **launch.popen_kwargs())
        except OSError as exc:
            self.add_line(f'Could not be started: {exc}')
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
            return {
                'running': self.running, 'cancelled': self.cancelled, 'current': self.current,
                'queue': list(self.queue), 'results': json.loads(json.dumps(self.results)),
                **self.output.since(since), 'started': self.started, 'finished': self.finished,
            }


class Handler(local_page.Handler):
    server_version = 'EEGTestWindow'
    app_name = APP_NAME
    icon = ICON

    def get(self, path):
        if path == '/api/state':
            self.app.seen()
            return self.send_json(200, self.app.runs.state(self.asked_since()))
        return self.refuse(404, local_page.UNKNOWN)

    def post(self, path, data):
        self.app.seen()
        if path == '/api/run':
            keys = data.get('suites')
            allowed = offered_keys()
            if not isinstance(keys, list) or not keys or any(key not in allowed for key in keys):
                return self.refuse(400, 'Unknown choice.')
            ordered = [key for key in allowed if key in keys]
            if not self.app.runs.start(ordered):
                return self.refuse(409, shown_text('A test is already running.'))
            return self.send_json(200, {'started': ordered})
        if path == '/api/cancel':
            return self.send_json(200, {'cancelled': self.app.runs.cancel()})
        if path == '/api/open':
            return self.send_json(200, {'opened': self.app.open_folder(data.get('what'))})
        if path == '/api/quit':
            return self.quit_soon()
        return self.refuse(404, local_page.UNKNOWN)


class TestWindow:
    def __init__(self, command=default_command, port=None, opener=None, echo=print, cwd=None):
        self.key = secrets.token_urlsafe(24)
        self.runs = TestRuns(command=command, cwd=cwd, echo=echo)
        self.opener = opener or self.open_in_explorer
        self.last_seen = time.time()
        self.server = local_page.open_server(Handler, PORTS if port is None else [port],
                                             'No free port for the test page (8020-8029).')
        self.server.app = self
        self.port = self.server.server_address[1]
        self.url = f'http://127.0.0.1:{self.port}/'

    def page(self):
        text = PAGE.read_text(encoding='utf-8')
        return (text.replace('__KEY__', self.key).replace('__LANG__', 'de' if installed_app.german() else 'en')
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
    import app_window
    browser = (finder or app_window.find_browser)()
    if not browser:
        browser_open(url)
        return None
    profile = app_window.profile_dir().with_name(TEST_PROFILE)
    command = app_window.browser_command(browser, url, profile, not profile.exists())
    return (window_class or app_window.Window)(command, profile)


def follow(window, on_closed):
    def wait():
        window.ended.wait()
        if not window.handed_over():
            on_closed()
    threading.Thread(target=wait, daemon=True).start()


def main(argv):
    words = [word.lower().lstrip('-') for word in argv]
    if launch.without_console() and launch.hand_over_to_hidden_console(Path(__file__).resolve(), [*argv, 'window']):
        return 0
    in_window = 'window' in words
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    print('\n EEG Framework - Tests')
    print(' ' + '=' * 60)
    already = local_page.running_page(APP_NAME, PORTS)
    if already:
        print(installed_app.tr(f' Die Testseite ist schon offen: {already}', f' The test page is already open: {already}'))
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
    launch.console_title(installed_app.tr('EEG Framework - Tests (Fenster schließen = beenden)',
                                         'EEG Framework - tests (close the window to quit)'))
    print(installed_app.tr(f' Die Testseite ist im Browser geöffnet: {window.url}\n'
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
    elif 'no-browser' not in words:
        webbrowser.open(window.url)
    try:
        window.serve()
    except KeyboardInterrupt:
        pass
    print(installed_app.tr('\n Beendet.', '\n Ended.'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
