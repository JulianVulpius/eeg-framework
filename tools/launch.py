import atexit
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser

import installed_app
import run_tests as rt

ROOT = rt.ROOT
LOGS = (rt.data_dir() / 'logs') if rt.data_dir() else ROOT / 'logs'
WINDOWS = rt.WINDOWS
START_TIMEOUT = 120
LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))
NO_WINDOW = rt.NO_WINDOW


class Service:

    def __init__(self, key, title, command, cwd, port, check_path='/'):
        self.key, self.title, self.command, self.cwd, self.port, self.check_path = key, title, command, cwd, port, check_path
        self.process, self.log_path, self.ready, self.ended = None, None, False, False


def default_mode():
    return 'installed' if rt.installation() else 'local'


def services(mode='local'):
    backend_py, engine_py = str(rt.BACKEND_PY), str(rt.ENGINE_PY)
    engine = Service('engine', 'Engine (markers and devices)', [engine_py, 'main.py'], rt.ENGINE, 8001, '/health')
    if mode in ('lan', 'installed'):
        return [Service('backend', 'Server with app and data', [backend_py, 'serve.py'], rt.BACKEND, 8000, '/'), engine]
    return [Service('backend', 'Backend (data)', [backend_py, 'manage.py', 'runserver'], rt.BACKEND, 8000, '/api/'),
            engine,
            Service('frontend', 'Interface (web app)', rt.npm('run', 'dev'), rt.FRONTEND, 5173, '/')]


GERMAN = {
    'Scheduled restore (if there is one)': 'Vorgemerkte Wiederherstellung (falls es eine gibt)',
    'Backup (if one is due)': 'Sicherung (wenn eine fällig ist)',
    'Bring the database up to date': 'Datenbank auf Stand bringen',
    'Check the version': 'Version prüfen',
    'Change between this computer and the server': 'Wechsel zwischen diesem Rechner und dem Server',
    'Check the connection to the server': 'Verbindung zum Server prüfen',
    'Backup before the update': 'Sicherung vor dem Update',
    'Tidy up logs and trash': 'Protokolle und Papierkorb aufräumen',
    'Build the interface (only after changes)': 'Oberfläche bauen (nur nach Änderungen)',
    'Backend (data)': 'Backend (Daten)',
    'Engine (markers and devices)': 'Engine (Marker und Geräte)',
    'Interface (web app)': 'Oberfläche (Web-App)',
    'Server with app and data': 'Server mit App und Daten',
}
CONSOLE_GERMAN = (
    ('The EEG Framework is running. The start probe needs the ports itself. Please close it first.',
     'Das EEG Framework läuft gerade. Die Startprobe braucht die Ports selbst. Bitte erst beenden.'),
    ('The EEG Framework is already running. The app opens in the browser:',
     'Das EEG Framework läuft bereits. Die App wird im Browser geöffnet:'),
    ('A part is already running or a port is in use:', 'Ein Teil läuft schon oder ein Port ist belegt:'),
    ('Probably an old window is still open (backend, engine, frontend or "EEG Framework").',
     'Vermutlich ist noch ein altes Fenster offen (Backend, Engine, Frontend oder "EEG Framework").'),
    ('Please close these windows and start again.', 'Bitte diese Fenster schließen und dann erneut starten.'),
    ('To restart, close this window and start the EEG Framework again.',
     'Zum Neustart dieses Fenster schließen und das EEG Framework erneut starten.'),
    ('The parts are starting (this takes a few seconds) ...', 'Die Teile starten (das dauert einige Sekunden) ...'),
    ('A port is still in use after closing. A part keeps running.',
     'Nach dem Beenden ist noch ein Port belegt. Ein Teil läuft weiter.'),
    ('After closing all ports are free again', 'Nach dem Beenden sind alle Ports wieder frei'),
    ('Start probe NOT passed, see above.', 'Startprobe NICHT bestanden, siehe oben.'),
    ('Start probe passed.', 'Startprobe bestanden.'),
    ('The app is open in the browser:', 'Die App ist im Browser geöffnet:'),
    ('Keep this window open while you work.', 'Dieses Fenster offen lassen, solange Sie arbeiten.'),
    ('To quit: close this window.', 'Beenden: dieses Fenster schließen.'),
    ('Logs of the parts:', 'Protokolle der Teile:'),
    (': did not work. The last lines:', ': hat nicht geklappt. Die letzten Zeilen:'),
    ('The last lines:', 'Die letzten Zeilen:'),
    ('Everything about it is in', 'Alles dazu steht in'),
    (': did not work (details in', ': nicht geklappt (Einzelheiten in'),
    ('has ended (code', 'wurde beendet (Code'),
    ('does not answer after', 'antwortet nach'),
    ('seconds (port', 'Sekunden noch nicht (Port'),
    ('is running (port', 'läuft (Port'),
    ('Language of the installation', 'Sprache der Installation'),
    ('the login page starts in it', 'die Anmeldeseite beginnt in ihr'),
    ('the backend tells the login page', 'das Backend nennt der Anmeldeseite'),
    ('-> no answer', '-> keine Antwort'),
    ('Update: the data is from version', 'Update: die Daten stammen von Version'),
    ('unknown, the program is version', 'unbekannt, das Programm ist Version'),
    (', the program is version', ', das Programm ist Version'),
    ('[FAILED]', '[FEHLER]'),
    (' - start probe', ' - Startprobe'),
    ('(lab network)', '(Labornetz)'),
    ('Closed.', 'Beendet.'),
)


def in_german(text):
    for english, german in sorted(GERMAN.items(), key=lambda item: -len(item[0])):
        text = text.replace(english, german)
    for english, german in CONSOLE_GERMAN:
        text = text.replace(english, german)
    return text


def speaker(language=None, out=print):
    language = installed_app.language() if language is None else language
    if language == 'en':
        return out
    return lambda text='': out(in_german(str(text)))


VERSION_STEP = 'Check the version'
UPDATE_BACKUP_STEP = 'Backup before the update'
SERVER_ORDER_STEP = 'Change between this computer and the server'
SERVER_CHECK_STEP = 'Check the connection to the server'
STEP_TIMEOUT = 5 * 3600


def preparation(mode='local'):
    python = str(rt.BACKEND_PY)
    steps = [('Scheduled restore (if there is one)', [python, 'manage.py', 'restore_backup', '--pending'],
              rt.BACKEND, False),
             ('Backup (if one is due)', [python, 'manage.py', 'backup_data', '--auto'], rt.BACKEND, False),
             ('Bring the database up to date', [python, 'manage.py', 'migrate', '--no-input'], rt.BACKEND, True),
             ('Tidy up logs and trash', [python, 'manage.py', 'cleanup_logs'], rt.BACKEND, False)]
    if mode == 'lan' and not rt.installation():
        steps.append(('Build the interface (only after changes)', [rt.NODE or 'node', 'scripts/build-if-needed.mjs'],
                      rt.FRONTEND, True))
    return steps


def app_url(mode='local'):
    return 'http://localhost:8000' if mode in ('lan', 'installed') else 'http://localhost:5173'


def port_open(port, host='localhost', timeout=0.25):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def port_reserved(port):
    try:
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', port))
    except OSError as exc:
        return isinstance(exc, PermissionError)
    return False


def http_status(url, timeout=5):
    try:
        with LOCAL.open(url, timeout=timeout) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except (OSError, ValueError):
        return None


def http_json(url, timeout=5):
    try:
        with LOCAL.open(url, timeout=timeout) as response:
            data = json.loads(response.read().decode('utf-8'))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def popen_kwargs(hidden=False):
    if not WINDOWS:
        return {'start_new_session': True}
    return {'creationflags': NO_WINDOW} if hidden else {}


def without_console(executable=None, windows=None):
    windows = WINDOWS if windows is None else windows
    name = str(executable or sys.executable).replace('\\', '/').rsplit('/', 1)[-1].lower()
    return bool(windows) and name in ('pythonw.exe', 'pythonw')


def hand_over_to_hidden_console(script, words=(), executable=None, popen=subprocess.Popen, cwd=None):
    python = os.path.join(os.path.dirname(str(executable or sys.executable)), 'python.exe')
    if not os.path.isfile(python):
        return False
    popen([python, str(script), *words], cwd=str(cwd or ROOT), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
          stderr=subprocess.DEVNULL, creationflags=NO_WINDOW, close_fds=True)
    return True


def kill_tree(process, wait=10):
    if process is None or process.poll() is not None:
        return
    if WINDOWS:
        subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'], capture_output=True, creationflags=NO_WINDOW)
    else:
        try:
            os.killpg(os.getpgid(process.pid), signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            pass
    try:
        process.wait(timeout=wait)
    except subprocess.TimeoutExpired:
        process.kill()


def tail(path, count=12):
    try:
        return rt.last_lines(path.read_text(encoding='utf-8', errors='replace').splitlines(), count)
    except OSError:
        return []


def no_answer_text(seconds, port):
    return installed_app.tr(f'Antwortet nach {seconds} Sekunden noch nicht (Port {port}).',
                            f'Does not answer after {seconds} seconds (port {port}).')


class Launcher:
    def __init__(self, mode='local', parts=None, prepare=None, out=print, open_browser=webbrowser.open, logs=LOGS,
                 timeout=START_TIMEOUT, env=None, on_step=None, hidden=False, job=None, cancel=None):
        self.mode, self.out, self.open_browser, self.logs, self.timeout = mode, out, open_browser, logs, timeout
        self.on_step, self.hidden, self.job, self.cancel = on_step, hidden, job, cancel
        self.parts = services(mode) if parts is None else parts
        self.prepare = preparation(mode) if prepare is None else prepare
        self.env = env if env is not None else self.child_env()
        self.stopped = False

    def child_env(self):
        env = rt.child_env()
        if self.mode == 'lan':
            env['EEG_LAN'] = '1'
        elif self.mode == 'installed':
            env['EEG_LAN'] = '0'
            env.setdefault('ENGINE_HOST', '127.0.0.1')
        else:
            env.pop('EEG_LAN', None)
        if rt.installation():
            for name in ('PYTHONHOME', 'PYTHONPATH'):
                env.pop(name, None)
        chosen = installed_app.language(env=env)
        if chosen:
            env.setdefault('EEG_DEFAULT_LANGUAGE', chosen)
        folder = rt.data_dir(env)
        if folder is not None:
            for name, value in rt.data_env(folder).items():
                env.setdefault(name, value)
        return env

    def note(self, title, state, lines=(), log=None):
        if self.on_step:
            self.on_step(title, state, [line for line in lines if line.strip()], str(log) if log else '')

    def ports_state(self):
        ports = [part.port for part in self.parts]
        answering = [port for port in ports if port_open(port)]
        if answering and answering == ports:
            return 'running', ports
        busy = [port for port in ports if port in answering or port_reserved(port)]
        return ('partly' if busy else 'free'), busy

    def version_check(self):
        folder, program = rt.data_dir(self.env), installed_app.program_version()
        if installed_app.server_active(folder, self.env):
            return 'server', program, '', folder
        if folder is None or not program:
            return 'project', program, '', folder
        noted = installed_app.data_version(folder)
        return installed_app.version_state(program, noted, (folder / 'db.sqlite3').is_file()), program, noted, folder

    def carry_out_server_order(self, log):
        command = [str(rt.BACKEND_PY), 'manage.py', 'server_check', '--pending']
        self.note(SERVER_ORDER_STEP, 'running')
        code, lines = rt.run_command(command, rt.BACKEND, self.env, log, STEP_TIMEOUT, echo=False,
                                     popen=popen_kwargs(self.hidden))
        self.out(f' [{"OK" if code == 0 else "--"}]     {SERVER_ORDER_STEP}')
        for line in rt.last_lines(lines, 4):
            self.out(f'            {line}')
        self.note(SERVER_ORDER_STEP, 'ok' if code == 0 else 'skipped')

    def refuse_older_program(self, program, noted, log):
        lines = installed_app.older_program_lines(program, noted)
        self.out(f' [FAILED] {VERSION_STEP}')
        for line in lines:
            self.out(f'            {line}')
        with open(log, 'a', encoding='utf-8') as file:
            file.write('\n'.join(lines) + '\n')
        self.note(VERSION_STEP, 'failed', lines, log)

    def carry_out_step(self, step, log):
        title, command, cwd, required = step
        self.note(title, 'running')
        code, lines = rt.run_command(command, cwd, self.env, log, STEP_TIMEOUT, echo=False, popen=popen_kwargs(self.hidden))
        if code == 0:
            self.out(f' [OK]     {title}')
            self.note(title, 'ok')
            return True
        if not required:
            self.out(f' [--]     {title}: did not work (details in {log.name})')
            self.note(title, 'skipped')
            return True
        self.out(f' [FAILED] {title}: did not work. The last lines:')
        for line in rt.last_lines(lines):
            self.out(f'            {line}')
        self.out(f'          Everything about it is in {log}')
        self.note(title, 'failed', lines[-12:], log)
        return False

    def prepare_all(self):
        self.logs.mkdir(parents=True, exist_ok=True)
        log = self.logs / 'start.log'
        log.write_text('', encoding='utf-8')
        if self.prepare and installed_app.server_ordered(rt.data_dir(self.env)):
            self.carry_out_server_order(log)
        state, program, noted, folder = self.version_check()
        steps = list(self.prepare)
        if state == 'server' and steps:
            steps.insert(0, (SERVER_CHECK_STEP, [str(rt.BACKEND_PY), 'manage.py', 'server_check'], rt.BACKEND, True))
        if state == 'older':
            self.refuse_older_program(program, noted, log)
            return False
        if state == 'update' and steps:
            self.out(f' Update: the data is from version {noted or "unknown"}, the program is version {program}.')
            steps.insert(0, (UPDATE_BACKUP_STEP, [str(rt.BACKEND_PY), 'manage.py', 'backup_data', '--before-update',
                                                  noted or 'unknown'], rt.BACKEND, True))
        if not all(self.carry_out_step(step, log) for step in steps):
            return False
        if state in ('new', 'update') or (state == 'same' and noted != program):
            installed_app.write_data_version(folder, program)
        return True

    def start_all(self):
        self.logs.mkdir(parents=True, exist_ok=True)
        for part in self.parts:
            part.log_path = self.logs / f'{part.key}.log'
            with open(part.log_path, 'wb') as log:
                part.process = subprocess.Popen([str(c) for c in part.command], cwd=part.cwd, env=self.env, stdout=log,
                                                stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                                **popen_kwargs(self.hidden))
            if self.job:
                self.job.add(part.process)
            self.note(part.title, 'running')

    def report_end(self, part):
        part.ended = True
        self.out(f' [FAILED] {part.title} has ended (code {part.process.returncode}). The last lines:')
        for line in tail(part.log_path):
            self.out(f'            {line}')
        self.out(f'          Everything about it is in {part.log_path}')
        self.note(part.title, 'failed', tail(part.log_path), part.log_path)

    def wait_ready(self):
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            if self.cancel and self.cancel():
                return False
            for part in self.parts:
                if part.ready:
                    continue
                if part.process.poll() is not None:
                    self.report_end(part)
                    return False
                if port_open(part.port):
                    part.ready = True
                    self.out(f' [OK]     {part.title} is running (port {part.port})')
                    self.note(part.title, 'ok')
            if all(part.ready for part in self.parts):
                return True
            time.sleep(0.5)
        for part in self.parts:
            if not part.ready:
                self.out(f' [FAILED] {part.title} does not answer after {self.timeout} seconds (port {part.port}).')
                for line in tail(part.log_path):
                    self.out(f'            {line}')
                self.out(f'          Everything about it is in {part.log_path}')
                self.note(part.title, 'failed', [no_answer_text(self.timeout, part.port),
                                                 *tail(part.log_path)], part.log_path)
        return False

    def check_answers(self):
        good = True
        for part in self.parts:
            url = f'http://localhost:{part.port}{part.check_path}'
            status = http_status(url)
            answered = status is not None and status < 500
            good = good and answered
            self.out(f' [{"OK" if answered else "FAILED"}]     {part.title}: {url} -> '
                     f'{"no answer" if status is None else "HTTP " + str(status)}')
        wanted = self.env.get('EEG_DEFAULT_LANGUAGE', '')
        backend = next((part for part in self.parts if part.key == 'backend'), None)
        if wanted and backend is not None:
            told = http_json(f'http://localhost:{backend.port}/api/auth/state/').get('default_language')
            good = good and told == wanted
            self.out(f' [{"OK" if told == wanted else "FAILED"}]     Language of the installation ({wanted}): '
                     + ('the login page starts in it' if told == wanted else
                        f'the backend tells the login page "{told}"'))
        return good

    def stop_all(self):
        if self.stopped:
            return
        self.stopped = True
        for part in self.parts:
            kill_tree(part.process)

    def ports_closed(self, wait=15):
        deadline = time.time() + wait
        while time.time() < deadline:
            if not any(port_open(part.port) for part in self.parts):
                return True
            time.sleep(0.5)
        return False

    def watch(self):
        try:
            while True:
                time.sleep(1)
                for part in self.parts:
                    if not part.ended and part.process.poll() is not None:
                        self.report_end(part)
                        self.out('          To restart, close this window and start the EEG Framework again.')
                if all(part.ended for part in self.parts):
                    return 1
        except KeyboardInterrupt:
            return 0


def console_title(text):
    if WINDOWS:
        try:
            import ctypes
            ctypes.windll.kernel32.SetConsoleTitleW(text)
        except Exception:
            pass


def on_console_close(callback):
    if not WINDOWS:
        return
    try:
        import ctypes
        handler_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_uint)

        def handler(event):
            if event in (2, 5, 6):
                callback()
            return False
        on_console_close.keep = handler_type(handler)
        ctypes.windll.kernel32.SetConsoleCtrlHandler(on_console_close.keep, True)
    except Exception:
        pass


def data_folder_missing():
    return rt.installation() is not None and rt.data_dir() is None


def is_set_up():
    if data_folder_missing():
        return False
    if rt.installation():
        return rt.BACKEND_PY.exists() and rt.ENGINE_PY.exists() and (rt.FRONTEND / 'dist' / 'index.html').is_file()
    return rt.BACKEND_PY.exists() and rt.ENGINE_PY.exists() and rt.NODE_MODULES.is_dir()


def not_set_up_text():
    if data_folder_missing():
        return ('Das EEG Framework startet nicht, weil es seinen Datenordner nicht findet. Neue Daten lägen sonst im '
                'Programmordner, und das nächste Update würde sie löschen.\n\n'
                'Bitte das Setup-Programm noch einmal ausführen (vorhandene Daten bleiben erhalten).',
                'The EEG Framework does not start because it cannot find its data folder. New data would otherwise be in the '
                'program folder, and the next update would delete it.\n\n'
                'Please run the setup program again (existing data is kept).')
    if rt.installation():
        return ('Die Installation des EEG Frameworks ist unvollständig.\n\n'
                'Bitte das Setup-Programm noch einmal ausführen (die Daten bleiben erhalten).',
                'The installation of the EEG Framework is incomplete.\n\n'
                'Please run the setup program again (your data is kept).')
    return ('Das EEG Framework ist auf diesem Rechner noch nicht eingerichtet.\n\n'
            'Bitte zuerst setup.bat im Projektordner doppelklicken.',
            'The EEG Framework is not set up on this computer yet.\n\n'
            'Please double-click setup.bat in the project folder first.')


def start_probe(launcher, out):
    good = launcher.check_answers()
    launcher.stop_all()
    closed = launcher.ports_closed()
    out(' [OK]     After closing all ports are free again' if closed else
        ' [FAILED] A port is still in use after closing. A part keeps running.')
    out('')
    out(' Start probe passed.' if good and closed else ' Start probe NOT passed, see above.')
    return 0 if good and closed else 1


def ports_taken(launcher, probe, out):
    state, busy = launcher.ports_state()
    if state == 'running' and probe:
        out(' The EEG Framework is running. The start probe needs the ports itself. Please close it first.')
        return 2
    if state == 'running':
        url = app_url(launcher.mode)
        out(f' The EEG Framework is already running. The app opens in the browser: {url}')
        launcher.open_browser(url)
        time.sleep(4)
        return 0
    if state == 'partly':
        out(f' A part is already running or a port is in use: {", ".join(str(port) for port in busy)}.')
        out(' Probably an old window is still open (backend, engine, frontend or "EEG Framework").')
        out(' Please close these windows and start again.')
        return 1
    return None


def open_and_watch(launcher, out):
    url = app_url(launcher.mode)
    out('')
    out(f' The app is open in the browser: {url}')
    if launcher.mode == 'lan':
        for line in [line for line in tail(launcher.parts[0].log_path, 40) if 'http://' in line][:6]:
            out(f'   {line.strip()}')
    launcher.open_browser(url)
    out('')
    out(' Keep this window open while you work.')
    out(' To quit: close this window.')
    out(f' Logs of the parts: {launcher.logs}')
    code = launcher.watch()
    launcher.stop_all()
    out(' Closed.')
    return code


def main(argv):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    words = [word.lower().lstrip('-') for word in argv]
    mode = 'lan' if ('lan' in words) else default_mode()
    if rt.installation():
        installed_app.repair()
    installed_app.hold_running_mark()
    probe = 'probe' in words
    out = speaker()
    out('')
    out(' EEG Framework' + (' - start probe' if probe else '') + (' (lab network)' if mode == 'lan' else ''))
    out(' ' + '=' * 60)
    if not is_set_up():
        for line in not_set_up_text()[1 if installed_app.language() == 'en' else 0].splitlines():
            if line.strip():
                out(f' {line}')
        return 1
    launcher = Launcher(mode, out=out)
    code = ports_taken(launcher, probe, out)
    if code is not None:
        return code
    if not launcher.prepare_all():
        return 1
    console_title('EEG Framework - running (close the window to quit)' if installed_app.language() == 'en'
                  else 'EEG Framework - läuft (Fenster schließen = beenden)')
    launcher.start_all()
    atexit.register(launcher.stop_all)
    on_console_close(launcher.stop_all)
    out(' The parts are starting (this takes a few seconds) ...')
    if not launcher.wait_ready():
        launcher.stop_all()
        return 1
    return start_probe(launcher, out) if probe else open_and_watch(launcher, out)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
