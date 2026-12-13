import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import einrichten  # noqa: E402
import fenster  # noqa: E402
import lokalseite  # noqa: E402
import paket  # noqa: E402
import run_tests as rt  # noqa: E402
import starten  # noqa: E402

PAGE = Path(__file__).resolve().parent / 'einrichtfenster.html'
ICON = Path(__file__).resolve().parent / 'symbole' / 'einrichten.ico'
PORTS = range(8010, 8020)
APP_NAME = 'eeg-einrichtfenster'
PROFILE = 'eeg-framework-setup'
MAX_LINES = 4000
QUESTION_WAIT = 1800
BREAKAWAY = 0x01000000


class SetupRun:

    def __init__(self, make_setup=None):
        self.make_setup = make_setup or (lambda **hooks: einrichten.Setup(**hooks))
        self.lock = threading.Lock()
        self.steps, self.lines, self.dropped = [], [], 0
        self.state, self.code, self.started, self.finished = 'wartet', None, None, None
        self.question, self.answer, self.answered = None, False, threading.Event()
        self.asked = 0
        self.root = rt.ROOT
        self.thread = None


    def add_line(self, text=''):
        with self.lock:
            self.lines.append(str(text))
            if len(self.lines) > MAX_LINES:
                self.dropped += len(self.lines) - MAX_LINES
                del self.lines[:len(self.lines) - MAX_LINES]

    def update_steps(self, steps):
        with self.lock:
            self.steps = [{'key': step.key, 'title': step.title, 'status': step.status, 'detail': step.detail,
                           'seconds': round(step.seconds), 'required': step.required} for step in steps]

    def ask(self, question):
        with self.lock:
            self.asked += 1
            self.question = {'id': self.asked, 'text': question}
            self.answered.clear()
        self.add_line(einrichten.tr('Frage: ', 'Question: ') + question)
        got = self.answered.wait(QUESTION_WAIT)
        with self.lock:
            answer = bool(self.answer) if got else False
            self.question = None
        self.add_line(einrichten.tr('Antwort: ', 'Answer: ') + (einrichten.tr('ja', 'yes') if answer else einrichten.tr('nein', 'no')))
        return answer

    def give_answer(self, question_id, yes):
        with self.lock:
            if not self.question or self.question['id'] != question_id:
                return False
            self.answer = bool(yes)
        self.answered.set()
        return True


    def start(self):
        with self.lock:
            if self.state == 'laeuft':
                return False
            self.state, self.started, self.code = 'laeuft', time.time(), None
        self.thread = threading.Thread(target=self.work, daemon=True)
        self.thread.start()
        return True

    def work(self):
        setup = self.make_setup(out=self.add_line, ask=self.ask, echo=self.add_line, notify=self.update_steps)
        self.root = setup.root
        try:
            setup.log.parent.mkdir(exist_ok=True)
            setup.log.write_text(einrichten.tr('Einrichtung', 'Setup') + f' {datetime.now():%d.%m.%Y %H:%M} '
                                 + einrichten.tr('(im Fenster)', '(in the window)') + '\n', encoding='utf-8')
        except OSError:
            pass
        try:
            code, steps = setup.execute()
            self.update_steps(steps)
        except Exception as exc:
            self.add_line(einrichten.tr('Die Einrichtung ist selbst gescheitert: ', 'The setup itself failed: ')
                          + f'{type(exc).__name__}: {exc}')
            code = 1
        with self.lock:
            self.code, self.finished = code, time.time()
            self.state = {0: 'fertig', 3: 'neustart'}.get(code, 'fehler')

    def snapshot(self, since=0):
        with self.lock:
            first = max(0, since - self.dropped)
            return {'state': self.state, 'code': self.code, 'steps': json.loads(json.dumps(self.steps)),
                    'question': dict(self.question) if self.question else None,
                    'lines': self.lines[first:], 'next': self.dropped + len(self.lines),
                    'started': self.started, 'finished': self.finished}


def start_app(root=None, popen=subprocess.Popen):
    root = Path(root or rt.ROOT)
    pythonw = Path(sys.executable).with_name('pythonw.exe') if rt.WINDOWS else Path(sys.executable)
    if not pythonw.is_file():
        pythonw = root / 'backend' / 'venv' / ('Scripts/pythonw.exe' if rt.WINDOWS else 'bin/python')
    if not pythonw.is_file():
        return False
    command = [str(pythonw), str(root / 'tools' / 'fenster.py')]
    options = {'cwd': str(root), 'stdin': subprocess.DEVNULL, 'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL,
               'close_fds': True}
    for flags in ((BREAKAWAY,) if rt.WINDOWS else ()) + (0,):
        try:
            popen(command, creationflags=flags, **options) if rt.WINDOWS else popen(command, start_new_session=True, **options)
            return True
        except OSError:
            continue
    return False


class Handler(lokalseite.Handler):
    server_version = 'EEGEinrichtfenster'
    app_name = APP_NAME
    json_ascii = False

    def icon(self):
        return ICON

    def get(self, path):
        if path == '/api/state':
            since = re.search(r'[?&]since=(\d+)', self.path)
            return self.send_json(200, self.app.run.snapshot(int(since.group(1)) if since else 0))
        return self.refuse(404, lokalseite.UNKNOWN)

    def post(self, path, data):
        if path == '/api/answer':
            question = data.get('id')
            if not isinstance(question, int) or not isinstance(data.get('yes'), bool):
                return self.refuse(400, 'Unbekannte Antwort.')
            return self.send_json(200, {'taken': self.app.run.give_answer(question, data['yes'])})
        if path == '/api/start-app':
            if self.app.run.snapshot()['state'] != 'fertig':
                return self.refuse(409, 'Die Einrichtung ist noch nicht fertig.')
            return self.send_json(200, {'started': bool(self.app.launch(self.app.run.root))})
        if path == '/api/quit':
            return self.quit_soon()
        return self.refuse(404, lokalseite.UNKNOWN)


Server = lokalseite.Server


class SetupWindow:
    def __init__(self, run=None, port=None, launch=start_app, start_after=False):
        self.key = secrets.token_urlsafe(24)
        self.start_after = start_after
        self.run = run or SetupRun()
        self.launch = launch
        self.server = None
        for candidate in ([port] if port is not None else PORTS):
            try:
                self.server = Server(('127.0.0.1', candidate), Handler)
                break
            except OSError:
                continue
        if self.server is None:
            raise OSError(einrichten.tr('Kein freier Port für das Fenster der Einrichtung (8010-8019).',
                                        'No free port for the setup window (8010-8019).'))
        self.server.app = self
        self.url = f'http://127.0.0.1:{self.server.server_address[1]}/'

    def page(self):
        language = 'de' if paket.german() else 'en'
        return (PAGE.read_text(encoding='utf-8').replace('__KEY__', self.key).replace('__LANG__', language)
                .replace('__START_AFTER__', 'true' if self.start_after else 'false'))

    def start_when_done(self):
        self.run.thread.join()
        if not self.start_after or self.run.code != 0:
            return
        if self.launch(self.run.root):
            time.sleep(2.5)
            self.quit()

    def quit(self):
        self.server.shutdown()

    def serve(self):
        try:
            self.server.serve_forever()
        finally:
            self.server.server_close()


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


def open_window(url, browser):
    profile = fenster.profile_dir().with_name(PROFILE)
    return fenster.Window(fenster.browser_command(browser, url, profile, not profile.exists()), profile)


def main(argv):
    words = [word.lower().lstrip('-') for word in argv]
    if 'pruefe-browser' in words:
        pythonw = Path(sys.executable).with_name('pythonw.exe')
        if not (rt.WINDOWS and pythonw.is_file() and fenster.find_browser()):
            return 1
        print(pythonw)
        return 0
    if starten.without_console() and starten.hand_over_to_hidden_console(Path(__file__).resolve(), argv):
        return 0
    browser = fenster.find_browser()
    if not browser:
        fenster.message_box(einrichten.tr('Für das Fenster der Einrichtung fehlt Microsoft Edge oder Google Chrome.\n\n'
                                          'Bitte im Projektordner setup.bat doppelklicken - dann läuft die Einrichtung '
                                          'im schwarzen Fenster wie bisher.',
                                          'The setup window needs Microsoft Edge or Google Chrome.\n\n'
                                          'Please double-click setup.bat in the project folder - then the setup runs in '
                                          'the black window as before.'), 'warnung')
        return 1
    already = running_instance()
    if already:
        open_window(already, browser)
        return 0
    job = fenster.Job(breakaway_ok=True)
    job.add_self()
    window = SetupWindow(start_after='danach-starten' in words)
    shown = open_window(window.url, browser)
    window.run.start()
    threading.Thread(target=window.start_when_done, daemon=True).start()

    def follow():
        shown.ended.wait()
        if shown.handed_over():
            window.run.thread.join()
            time.sleep(600)
        window.quit()
    threading.Thread(target=follow, daemon=True).start()
    window.serve()
    if window.run.snapshot()['state'] == 'laeuft':
        os._exit(1)
    return 0 if window.run.code in (0, None) else window.run.code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
