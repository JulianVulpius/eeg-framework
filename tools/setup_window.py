import json
import os
import secrets
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import project_setup  # noqa: E402
import app_window  # noqa: E402
import local_page  # noqa: E402
import installed_app  # noqa: E402
import run_tests as rt  # noqa: E402
import launch  # noqa: E402

PAGE = Path(__file__).resolve().parent / 'setup_window.html'
ICON = Path(__file__).resolve().parent / 'icons' / 'setup.ico'
PORTS = range(8010, 8020)
APP_NAME = 'eeg-setup-window'
PROFILE = 'eeg-framework-setup'
MAX_LINES = 4000
QUESTION_WAIT = 1800
BREAKAWAY = 0x01000000


class SetupRun:

    def __init__(self, make_setup=None):
        self.make_setup = make_setup or project_setup.Setup
        self.lock = threading.Lock()
        self.steps, self.output = [], local_page.KeptLines(MAX_LINES)
        self.state, self.code, self.started, self.finished = 'waiting', None, None, None
        self.question, self.answer, self.answered = None, False, threading.Event()
        self.asked = 0
        self.root = rt.ROOT
        self.thread = None

    def add_line(self, text=''):
        with self.lock:
            self.output.add(str(text))

    def update_steps(self, steps):
        with self.lock:
            self.steps = [{'key': step.key, 'title': step.title, 'status': step.status, 'detail': step.detail,
                           'seconds': round(step.seconds), 'required': step.required} for step in steps]

    def ask(self, question):
        with self.lock:
            self.asked += 1
            self.question = {'id': self.asked, 'text': question}
            self.answered.clear()
        self.add_line(project_setup.tr('Frage: ', 'Question: ') + question)
        got = self.answered.wait(QUESTION_WAIT)
        with self.lock:
            answer = bool(self.answer) if got else False
            self.question = None
        text = project_setup.tr('ja', 'yes') if answer else project_setup.tr('nein', 'no')
        self.add_line(project_setup.tr('Antwort: ', 'Answer: ') + text)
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
            if self.state == 'running':
                return False
            self.state, self.started, self.code = 'running', time.time(), None
        self.thread = threading.Thread(target=self.work, daemon=True)
        self.thread.start()
        return True

    def work(self):
        setup = self.make_setup(out=self.add_line, ask=self.ask, echo=self.add_line, notify=self.update_steps)
        self.root = setup.root
        try:
            setup.log.parent.mkdir(exist_ok=True)
            setup.log.write_text(f'Setup {datetime.now():%Y-%m-%d %H:%M} (in the window)\n', encoding='utf-8')
        except OSError:
            pass
        try:
            code, steps = setup.execute()
            self.update_steps(steps)
        except Exception as exc:
            self.add_line(project_setup.tr('Die Einrichtung ist selbst gescheitert: ', 'The setup itself failed: ')
                          + f'{type(exc).__name__}: {exc}')
            code = 1
        with self.lock:
            self.code, self.finished = code, time.time()
            self.state = {0: 'done', 3: 'restart'}.get(code, 'failed')

    def snapshot(self, since=0):
        with self.lock:
            return {'state': self.state, 'code': self.code, 'steps': json.loads(json.dumps(self.steps)),
                    'question': dict(self.question) if self.question else None,
                    **self.output.since(since), 'started': self.started, 'finished': self.finished}


def start_app(root=None, popen=subprocess.Popen):
    root = Path(root or rt.ROOT)
    pythonw = Path(sys.executable).with_name('pythonw.exe') if rt.WINDOWS else Path(sys.executable)
    if not pythonw.is_file():
        pythonw = root / 'backend' / 'venv' / ('Scripts/pythonw.exe' if rt.WINDOWS else 'bin/python')
    if not pythonw.is_file():
        return False
    command = [str(pythonw), str(root / 'tools' / 'app_window.py')]
    options = {'cwd': str(root), 'stdin': subprocess.DEVNULL, 'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL,
               'close_fds': True}
    ways = [{'creationflags': BREAKAWAY}, {'creationflags': 0}] if rt.WINDOWS else [{'start_new_session': True}]
    for way in ways:
        try:
            popen(command, **way, **options)
            return True
        except OSError:
            continue
    return False


class Handler(local_page.Handler):
    server_version = 'EEGSetupWindow'
    app_name = APP_NAME
    json_ascii = False
    icon = ICON

    def get(self, path):
        if path == '/api/state':
            return self.send_json(200, self.app.run.snapshot(self.asked_since()))
        return self.refuse(404, local_page.UNKNOWN)

    def post(self, path, data):
        if path == '/api/answer':
            question = data.get('id')
            if not isinstance(question, int) or not isinstance(data.get('yes'), bool):
                return self.refuse(400, 'Unknown answer.')
            return self.send_json(200, {'taken': self.app.run.give_answer(question, data['yes'])})
        if path == '/api/start-app':
            if self.app.run.snapshot()['state'] != 'done':
                return self.refuse(409, 'The setup is not finished yet.')
            return self.send_json(200, {'started': bool(self.app.launch(self.app.run.root))})
        if path == '/api/quit':
            return self.quit_soon()
        return self.refuse(404, local_page.UNKNOWN)


class SetupWindow:
    def __init__(self, run=None, port=None, launch=start_app, start_after=False):
        self.key = secrets.token_urlsafe(24)
        self.start_after = start_after
        self.run = run or SetupRun()
        self.launch = launch
        self.server = local_page.open_server(Handler, PORTS if port is None else [port],
                                             'No free port for the setup window (8010-8019).')
        self.server.app = self
        self.url = f'http://127.0.0.1:{self.server.server_address[1]}/'

    def page(self):
        language = 'de' if installed_app.german() else 'en'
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


def open_window(url, browser):
    profile = app_window.profile_dir().with_name(PROFILE)
    return app_window.Window(app_window.browser_command(browser, url, profile, not profile.exists()), profile)


def start_from_setup_bat():
    pythonw = Path(sys.executable).with_name('pythonw.exe')
    if not (rt.WINDOWS and pythonw.is_file() and app_window.find_browser()):
        return 1
    try:
        app_window.start_setup_window(pythonw)
    except OSError:
        return 1
    return 0


def main(argv):
    words = [word.lower().lstrip('-') for word in argv]
    if 'open-window' in words:
        return start_from_setup_bat()
    if launch.without_console() and launch.hand_over_to_hidden_console(Path(__file__).resolve(), argv):
        return 0
    browser = app_window.find_browser()
    if not browser:
        app_window.message_box(project_setup.tr('Für das Fenster der Einrichtung fehlt Microsoft Edge oder Google Chrome.\n\n'
                                          'Bitte im Projektordner setup.bat doppelklicken. Dann läuft die Einrichtung '
                                          'im schwarzen Fenster.',
                                          'The setup window needs Microsoft Edge or Google Chrome.\n\n'
                                          'Please double-click setup.bat in the project folder. Then the setup runs in '
                                          'the black window.'), 'warning')
        return 1
    already = local_page.running_page(APP_NAME, PORTS)
    if already:
        open_window(already, browser)
        return 0
    job = app_window.Job(breakaway_ok=True)
    job.add_self()
    window = SetupWindow(start_after='start-after' in words)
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
    if window.run.snapshot()['state'] == 'running':
        os._exit(1)
    return 0 if window.run.code in (0, None) else window.run.code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
