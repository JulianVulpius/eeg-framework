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

import paket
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
    return 'paket' if rt.installation() else 'lokal'


def services(mode='lokal'):
    backend_py, engine_py = str(rt.BACKEND_PY), str(rt.ENGINE_PY)
    engine = Service('engine', 'Engine (Marker und Geräte)', [engine_py, 'main.py'], rt.ENGINE, 8001, '/health')
    if mode in ('netz', 'paket'):
        return [Service('backend', 'Server mit App und Daten', [backend_py, 'serve.py'], rt.BACKEND, 8000, '/'), engine]
    return [Service('backend', 'Backend (Daten)', [backend_py, 'manage.py', 'runserver'], rt.BACKEND, 8000, '/api/'),
            engine,
            Service('frontend', 'Oberfläche (Web-App)', rt.npm('run', 'dev'), rt.FRONTEND, 5173, '/')]


ENGLISH = {
    'Vorgemerkte Wiederherstellung (falls es eine gibt)': 'Scheduled restore (if there is one)',
    'Sicherung (wenn eine fällig ist)': 'Backup (if one is due)',
    'Datenbank auf Stand bringen': 'Bring the database up to date',
    'Version prüfen': 'Check the version',
    'Wechsel zwischen diesem Rechner und dem Server': 'Change between this computer and the server',
    'Verbindung zum Server prüfen': 'Check the connection to the server',
    'Sicherung vor dem Update': 'Backup before the update',
    'Protokolle und Papierkorb aufräumen': 'Tidy up logs and trash',
    'Oberfläche bauen (nur nach Änderungen)': 'Build the interface (only after changes)',
    'Backend (Daten)': 'Backend (data)',
    'Engine (Marker und Geräte)': 'Engine (markers and devices)',
    'Oberfläche (Web-App)': 'Interface (web app)',
    'Server mit App und Daten': 'Server with app and data',
}
CONSOLE_ENGLISH = (
    ('Das EEG Framework läuft gerade. Die Startprobe braucht die Ports selbst. Bitte erst beenden.',
     'The EEG Framework is running. The start probe needs the ports itself. Please close it first.'),
    ('Das EEG Framework läuft bereits. Die App wird im Browser geöffnet:',
     'The EEG Framework is already running. The app opens in the browser:'),
    ('Ein Teil läuft schon oder ein Port ist belegt:', 'A part is already running or a port is in use:'),
    ('Vermutlich ist noch ein altes Fenster offen (Backend, Engine, Frontend oder "EEG Framework").',
     'Probably an old window is still open (backend, engine, frontend or "EEG Framework").'),
    ('Bitte diese Fenster schließen und dann erneut starten.', 'Please close these windows and start again.'),
    ('Zum Neustart dieses Fenster schließen und das EEG Framework erneut starten.',
     'To restart, close this window and start the EEG Framework again.'),
    ('Die Teile starten (das dauert einige Sekunden) ...', 'The parts are starting (this takes a few seconds) ...'),
    ('Nach dem Beenden ist noch ein Port belegt. Ein Teil läuft weiter.',
     'A port is still in use after closing. A part keeps running.'),
    ('Nach dem Beenden sind alle Ports wieder frei', 'After closing all ports are free again'),
    ('Startprobe NICHT bestanden, siehe oben.', 'Start probe NOT passed, see above.'),
    ('Startprobe bestanden.', 'Start probe passed.'),
    ('Die App ist im Browser geöffnet:', 'The app is open in the browser:'),
    ('Dieses Fenster offen lassen, solange Sie arbeiten.', 'Keep this window open while you work.'),
    ('Beenden: dieses Fenster schließen.', 'To quit: close this window.'),
    ('Protokolle der Teile:', 'Logs of the parts:'),
    (': hat nicht geklappt. Die letzten Zeilen:', ': did not work. The last lines:'),
    ('Die letzten Zeilen:', 'The last lines:'),
    ('Alles dazu steht in', 'Everything about it is in'),
    (': nicht geklappt (Einzelheiten in', ': did not work (details in'),
    ('wurde beendet (Code', 'has ended (code'),
    ('antwortet nach', 'does not answer after'),
    ('Sekunden noch nicht (Port', 'seconds (port'),
    ('läuft (Port', 'is running (port'),
    ('Sprache der Installation', 'Language of the installation'),
    ('die Anmeldeseite beginnt in ihr', 'the login page starts in it'),
    ('das Backend nennt der Anmeldeseite', 'the backend tells the login page'),
    ('keine Antwort', 'no answer'),
    ('Update: die Daten stammen von Version', 'Update: the data is from version'),
    (', das Programm ist Version', ', the program is version'),
    ('[FEHLER]', '[ERROR] '),
    (' - Startprobe', ' - start probe'),
    ('(Labornetz)', '(lab network)'),
    ('Beendet.', 'Closed.'),
)


def in_english(text):
    for german, english in sorted(ENGLISH.items(), key=lambda item: -len(item[0])):
        text = text.replace(german, english)
    for german, english in CONSOLE_ENGLISH:
        text = text.replace(german, english)
    return text


def speaker(language=None, out=print):
    language = paket.language() if language is None else language
    if language != 'en':
        return out
    return lambda text='': out(in_english(str(text)))


VERSION_STEP = 'Version prüfen'
UPDATE_BACKUP_STEP = 'Sicherung vor dem Update'
SERVER_ORDER_STEP = 'Wechsel zwischen diesem Rechner und dem Server'
SERVER_CHECK_STEP = 'Verbindung zum Server prüfen'
STEP_TIMEOUT = 5 * 3600


def preparation(mode='lokal'):
    python = str(rt.BACKEND_PY)
    steps = [('Vorgemerkte Wiederherstellung (falls es eine gibt)', [python, 'manage.py', 'restore_backup', '--pending'],
              rt.BACKEND, False),
             ('Sicherung (wenn eine fällig ist)', [python, 'manage.py', 'backup_data', '--auto'], rt.BACKEND, False),
             ('Datenbank auf Stand bringen', [python, 'manage.py', 'migrate', '--no-input'], rt.BACKEND, True),
             ('Protokolle und Papierkorb aufräumen', [python, 'manage.py', 'cleanup_logs'], rt.BACKEND, False)]
    if mode == 'netz' and not rt.installation():
        steps.append(('Oberfläche bauen (nur nach Änderungen)', [rt.NODE or 'node', 'scripts/build-if-needed.mjs'],
                      rt.FRONTEND, True))
    return steps


def app_url(mode='lokal'):
    return 'http://localhost:8000' if mode in ('netz', 'paket') else 'http://localhost:5173'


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


class Launcher:
    def __init__(self, mode='lokal', parts=None, prepare=None, out=print, open_browser=webbrowser.open, logs=LOGS,
                 timeout=START_TIMEOUT, env=None, on_step=None, hidden=False, job=None, cancel=None):
        self.mode, self.out, self.open_browser, self.logs, self.timeout = mode, out, open_browser, logs, timeout
        self.on_step, self.hidden, self.job, self.cancel = on_step, hidden, job, cancel
        self.parts = services(mode) if parts is None else parts
        self.prepare = preparation(mode) if prepare is None else prepare
        self.env = env if env is not None else self.child_env()
        self.stopped = False

    def child_env(self):
        env = rt.child_env()
        if self.mode == 'netz':
            env['EEG_LAN'] = '1'
        elif self.mode == 'paket':
            env['EEG_LAN'] = '0'
            env.setdefault('ENGINE_HOST', '127.0.0.1')
        else:
            env.pop('EEG_LAN', None)
        if rt.installation():
            for name in ('PYTHONHOME', 'PYTHONPATH'):
                env.pop(name, None)
        chosen = paket.language(env=env)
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
            return 'laeuft', ports
        busy = [port for port in ports if port in answering or port_reserved(port)]
        return ('teilweise' if busy else 'frei'), busy

    def version_check(self):
        folder, program = rt.data_dir(self.env), paket.program_version()
        if paket.server_active(folder, self.env):
            return 'server', program, '', folder
        if folder is None or not program:
            return 'projekt', program, '', folder
        noted = paket.data_version(folder)
        return paket.version_state(program, noted, (folder / 'db.sqlite3').is_file()), program, noted, folder

    def carry_out_server_order(self, log):
        command = [str(rt.BACKEND_PY), 'manage.py', 'server_check', '--pending']
        self.note(SERVER_ORDER_STEP, 'laeuft')
        code, lines = rt.run_command(command, rt.BACKEND, self.env, log, STEP_TIMEOUT, echo=False,
                                     popen=popen_kwargs(self.hidden))
        self.out(f' [{"OK" if code == 0 else "--"}]     {SERVER_ORDER_STEP}')
        for line in rt.last_lines(lines, 4):
            self.out(f'            {line}')
        self.note(SERVER_ORDER_STEP, 'ok' if code == 0 else 'uebersprungen')

    def refuse_older_program(self, program, noted, log):
        lines = paket.older_program_lines(program, noted)
        self.out(f' [FEHLER] {VERSION_STEP}')
        for line in lines:
            self.out(f'            {line}')
        with open(log, 'a', encoding='utf-8') as file:
            file.write('\n'.join(lines) + '\n')
        self.note(VERSION_STEP, 'fehler', lines, log)

    def carry_out_step(self, step, log):
        title, command, cwd, required = step
        self.note(title, 'laeuft')
        code, lines = rt.run_command(command, cwd, self.env, log, STEP_TIMEOUT, echo=False, popen=popen_kwargs(self.hidden))
        if code == 0:
            self.out(f' [OK]     {title}')
            self.note(title, 'ok')
            return True
        if not required:
            self.out(f' [--]     {title}: nicht geklappt (Einzelheiten in {log.name})')
            self.note(title, 'uebersprungen')
            return True
        self.out(f' [FEHLER] {title}: hat nicht geklappt. Die letzten Zeilen:')
        for line in rt.last_lines(lines):
            self.out(f'            {line}')
        self.out(f'          Alles dazu steht in {log}')
        self.note(title, 'fehler', lines[-12:], log)
        return False

    def prepare_all(self):
        self.logs.mkdir(parents=True, exist_ok=True)
        log = self.logs / 'start.log'
        log.write_text('', encoding='utf-8')
        if self.prepare and paket.server_ordered(rt.data_dir(self.env)):
            self.carry_out_server_order(log)
        state, program, noted, folder = self.version_check()
        steps = list(self.prepare)
        if state == 'server' and steps:
            steps.insert(0, (SERVER_CHECK_STEP, [str(rt.BACKEND_PY), 'manage.py', 'server_check'], rt.BACKEND, True))
        if state == 'aelter':
            self.refuse_older_program(program, noted, log)
            return False
        if state == 'update' and steps:
            self.out(f' Update: die Daten stammen von Version {noted or "unbekannt"}, das Programm ist Version {program}.')
            steps.insert(0, (UPDATE_BACKUP_STEP, [str(rt.BACKEND_PY), 'manage.py', 'backup_data', '--before-update',
                                                  noted or 'unbekannt'], rt.BACKEND, True))
        if not all(self.carry_out_step(step, log) for step in steps):
            return False
        if state in ('neu', 'update') or (state == 'gleich' and noted != program):
            paket.write_data_version(folder, program)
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
            self.note(part.title, 'laeuft')

    def report_end(self, part):
        part.ended = True
        self.out(f' [FEHLER] {part.title} wurde beendet (Code {part.process.returncode}). Die letzten Zeilen:')
        for line in tail(part.log_path):
            self.out(f'            {line}')
        self.out(f'          Alles dazu steht in {part.log_path}')
        self.note(part.title, 'fehler', tail(part.log_path), part.log_path)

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
                    self.out(f' [OK]     {part.title} läuft (Port {part.port})')
                    self.note(part.title, 'ok')
            if all(part.ready for part in self.parts):
                return True
            time.sleep(0.5)
        for part in self.parts:
            if not part.ready:
                self.out(f' [FEHLER] {part.title} antwortet nach {self.timeout} Sekunden noch nicht (Port {part.port}).')
                for line in tail(part.log_path):
                    self.out(f'            {line}')
                self.out(f'          Alles dazu steht in {part.log_path}')
                self.note(part.title, 'fehler', [f'Antwortet nach {self.timeout} Sekunden noch nicht (Port {part.port}).',
                                                 *tail(part.log_path)], part.log_path)
        return False

    def check_answers(self):
        good = True
        for part in self.parts:
            url = f'http://localhost:{part.port}{part.check_path}'
            status = http_status(url)
            answered = status is not None and status < 500
            good = good and answered
            self.out(f' [{"OK" if answered else "FEHLER"}]     {part.title}: {url} -> '
                     f'{"keine Antwort" if status is None else "HTTP " + str(status)}')
        wanted = self.env.get('EEG_DEFAULT_LANGUAGE', '')
        backend = next((part for part in self.parts if part.key == 'backend'), None)
        if wanted and backend is not None:
            told = http_json(f'http://localhost:{backend.port}/api/auth/state/').get('default_language')
            good = good and told == wanted
            self.out(f' [{"OK" if told == wanted else "FEHLER"}]     Sprache der Installation ({wanted}): '
                     + ('die Anmeldeseite beginnt in ihr' if told == wanted else
                        f'das Backend nennt der Anmeldeseite "{told}"'))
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
                        self.out('          Zum Neustart dieses Fenster schließen und das EEG Framework erneut starten.')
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
    out(' [OK]     Nach dem Beenden sind alle Ports wieder frei' if closed else
        ' [FEHLER] Nach dem Beenden ist noch ein Port belegt. Ein Teil läuft weiter.')
    out('')
    out(' Startprobe bestanden.' if good and closed else ' Startprobe NICHT bestanden, siehe oben.')
    return 0 if good and closed else 1


def ports_taken(launcher, probe, out):
    state, busy = launcher.ports_state()
    if state == 'laeuft' and probe:
        out(' Das EEG Framework läuft gerade. Die Startprobe braucht die Ports selbst. Bitte erst beenden.')
        return 2
    if state == 'laeuft':
        url = app_url(launcher.mode)
        out(f' Das EEG Framework läuft bereits. Die App wird im Browser geöffnet: {url}')
        launcher.open_browser(url)
        time.sleep(4)
        return 0
    if state == 'teilweise':
        out(f' Ein Teil läuft schon oder ein Port ist belegt: {", ".join(str(port) for port in busy)}.')
        out(' Vermutlich ist noch ein altes Fenster offen (Backend, Engine, Frontend oder "EEG Framework").')
        out(' Bitte diese Fenster schließen und dann erneut starten.')
        return 1
    return None


def open_and_watch(launcher, out):
    url = app_url(launcher.mode)
    out('')
    out(f' Die App ist im Browser geöffnet: {url}')
    if launcher.mode == 'netz':
        for line in [line for line in tail(launcher.parts[0].log_path, 40) if 'http://' in line][:6]:
            out(f'   {line.strip()}')
    launcher.open_browser(url)
    out('')
    out(' Dieses Fenster offen lassen, solange Sie arbeiten.')
    out(' Beenden: dieses Fenster schließen.')
    out(f' Protokolle der Teile: {launcher.logs}')
    code = launcher.watch()
    launcher.stop_all()
    out(' Beendet.')
    return code


def main(argv):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    words = [word.lower().lstrip('-') for word in argv]
    mode = 'netz' if ('netz' in words or 'lan' in words) else default_mode()
    if rt.installation():
        paket.repair()
    paket.hold_running_mark()
    probe = 'probe' in words
    out = speaker()
    out('')
    out(' EEG Framework' + (' - Startprobe' if probe else '') + (' (Labornetz)' if mode == 'netz' else ''))
    out(' ' + '=' * 60)
    if not is_set_up():
        for line in not_set_up_text()[1 if paket.language() == 'en' else 0].splitlines():
            if line.strip():
                out(f' {line}')
        return 1
    launcher = Launcher(mode, out=out)
    code = ports_taken(launcher, probe, out)
    if code is not None:
        return code
    if not launcher.prepare_all():
        return 1
    console_title('EEG Framework - running (close the window to quit)' if paket.language() == 'en'
                  else 'EEG Framework - läuft (Fenster schließen = beenden)')
    launcher.start_all()
    atexit.register(launcher.stop_all)
    on_console_close(launcher.stop_all)
    out(' Die Teile starten (das dauert einige Sekunden) ...')
    if not launcher.wait_ready():
        launcher.stop_all()
        return 1
    return start_probe(launcher, out) if probe else open_and_watch(launcher, out)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
