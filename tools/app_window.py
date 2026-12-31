import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler
from pathlib import Path

import local_page
import installed_app
import run_tests as rt
import launch
from installed_app import tr

ROOT = rt.ROOT
WINDOWS = rt.WINDOWS
APP_NAME = 'EEG Framework'
PAGE = Path(__file__).with_name('start_page.html')
ICON = Path(__file__).with_name('icons') / 'app.ico'
PORTS = range(8030, 8040)
EARLY_EXIT = 4.0
LOCK_WAIT = 12.0
LOCK_GONE = 1.0
PROFILE = 'eeg-framework-app'


def named(title):
    return {'title': title, 'title_de': launch.GERMAN.get(title, title)}


def message_box(text, kind='info', title=APP_NAME):
    if WINDOWS:
        try:
            import ctypes
            icon = {'info': 0x40, 'warning': 0x30, 'error': 0x10}.get(kind, 0x40)
            ctypes.windll.user32.MessageBoxW(None, text, title, icon | 0x10000 | 0x40000)
            return
        except Exception:
            pass
    print(f'\n{title}: {text}\n', file=sys.stderr if sys.stderr else None)


def stop_dialog():
    message_box(tr('Das EEG Framework läuft.\n\nDiesen Dialog offen lassen, solange Sie arbeiten.\n'
                   'Ein Klick auf OK beendet das EEG Framework.\n\n'
                   '(Ist kein Fenster erschienen? OK klicken und im Projektordner tools\\launch.bat doppelklicken.)',
                   'The EEG Framework is running.\n\nLeave this dialog open while you work.\n'
                   'A click on OK stops the EEG Framework.\n\n'
                   '(No window appeared? Click OK and double-click tools\\launch.bat in the project folder.)'))


def start_classic(words=()):
    if not WINDOWS:
        return launch.main(list(words))
    batch = str(ROOT / 'tools' / 'launch.bat')
    if words:
        subprocess.Popen([os.environ.get('COMSPEC', 'cmd.exe'), '/c', 'start', APP_NAME, batch, *words],
                         creationflags=launch.NO_WINDOW)
    else:
        os.startfile(batch)
    return 0


def browser_candidates(env, windows=WINDOWS, platform=sys.platform):
    if windows:
        folders = [env.get(name) for name in ('ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA')]
        paths = [('Microsoft', 'Edge', 'Application', 'msedge.exe'), ('Google', 'Chrome', 'Application', 'chrome.exe'),
                 ('Chromium', 'Application', 'chrome.exe')]
        return [str(Path(folder, *parts)) for parts in paths for folder in folders if folder]
    if platform == 'darwin':
        return [f'/Applications/{name}.app/Contents/MacOS/{name}' for name in ('Microsoft Edge', 'Google Chrome', 'Chromium')]
    return ['microsoft-edge', 'google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser']


def find_browser(env=None, exists=os.path.isfile, which=shutil.which, windows=WINDOWS, platform=sys.platform):
    env = os.environ if env is None else env
    wanted = env.get('EEG_APP_BROWSER', '').strip()
    if wanted:
        return wanted if exists(wanted) else which(wanted)
    for candidate in browser_candidates(env, windows, platform):
        if os.path.isabs(candidate):
            if exists(candidate):
                return candidate
        elif which(candidate):
            return which(candidate)
    return None


def profile_dir(env=None, windows=WINDOWS):
    env = os.environ if env is None else env
    if env.get('EEG_APP_PROFILE'):
        return Path(env['EEG_APP_PROFILE'])
    if windows:
        return Path(env.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local') / PROFILE
    return Path(env.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share') / PROFILE


def browser_command(browser, url, profile, first_start=False, debug_port=None, extra=()):
    start = [browser] if isinstance(browser, (str, Path)) else list(browser)
    command = [*map(str, start), f'--app={url}', f'--user-data-dir={profile}', '--no-first-run',
               '--no-default-browser-check', '--disable-background-mode', '--edge-skip-compat-layer-relaunch']
    if first_start:
        command.append('--start-maximized')
    if debug_port:
        command.append(f'--remote-debugging-port={debug_port}')
    return command + [str(word) for word in extra]


def profile_lock(profile, windows=WINDOWS):
    return Path(profile) / ('lockfile' if windows else 'SingletonLock')


def profile_in_use(profile, windows=WINDOWS):
    return os.path.lexists(profile_lock(profile, windows))


class Window:

    def __init__(self, command, profile=None, popen=subprocess.Popen, in_use=profile_in_use, log=None):
        self.command, self.profile, self.in_use, self.log = command, profile, in_use, log or (lambda text: None)
        self.started = time.time()
        self.lifetime = None
        self.followed_by = 'process'
        self.ended = threading.Event()
        self.process = popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        threading.Thread(target=self._wait, daemon=True).start()

    def _wait(self):
        self.process.wait()
        self.lifetime = time.time() - self.started
        if self.lifetime < EARLY_EXIT:
            self.log(f'The started browser process ended after {self.lifetime:.1f} s (code {self.process.returncode}).')
            if self._lock_appears():
                self.followed_by = 'profile'
                self.log('Another browser process holds the profile. The window is followed through the profile.')
                self._until_free()
            else:
                self.followed_by = ''
                self.log('No running browser can be seen in the profile: ' + ', '.join(self._listing()))
        self.ended.set()

    def _lock_appears(self):
        deadline = self.started + LOCK_WAIT
        while self.profile and time.time() < deadline:
            if self.in_use(self.profile):
                return True
            time.sleep(0.2)
        return False

    def _until_free(self):
        free_since = None
        while True:
            if self.in_use(self.profile):
                free_since = None
            else:
                free_since = free_since or time.time()
                if time.time() - free_since >= LOCK_GONE:
                    return
            time.sleep(0.25)

    def _listing(self):
        try:
            return sorted(os.listdir(self.profile))[:40] or ['(empty)']
        except (OSError, TypeError):
            return ['(no folder)']

    def closed(self):
        return self.ended.is_set()

    def handed_over(self):
        return self.ended.is_set() and not self.followed_by


class Job:

    def __init__(self, windows=WINDOWS, breakaway_ok=False):
        self.handle = None
        if windows:
            try:
                self.handle = self._create(breakaway_ok)
            except Exception:
                self.handle = None

    @staticmethod
    def _create(breakaway_ok=False):
        import ctypes
        from ctypes import wintypes

        class Basic(ctypes.Structure):
            _fields_ = [('PerProcessUserTimeLimit', ctypes.c_int64), ('PerJobUserTimeLimit', ctypes.c_int64),
                        ('LimitFlags', wintypes.DWORD), ('MinimumWorkingSetSize', ctypes.c_size_t),
                        ('MaximumWorkingSetSize', ctypes.c_size_t), ('ActiveProcessLimit', wintypes.DWORD),
                        ('Affinity', ctypes.c_size_t), ('PriorityClass', wintypes.DWORD),
                        ('SchedulingClass', wintypes.DWORD)]

        class Counters(ctypes.Structure):
            _fields_ = [(name, ctypes.c_uint64) for name in ('ReadOperationCount', 'WriteOperationCount',
                                                             'OtherOperationCount', 'ReadTransferCount',
                                                             'WriteTransferCount', 'OtherTransferCount')]

        class Extended(ctypes.Structure):
            _fields_ = [('BasicLimitInformation', Basic), ('IoInfo', Counters), ('ProcessMemoryLimit', ctypes.c_size_t),
                        ('JobMemoryLimit', ctypes.c_size_t), ('PeakProcessMemoryUsed', ctypes.c_size_t),
                        ('PeakJobMemoryUsed', ctypes.c_size_t)]

        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.CreateJobObjectW.restype = wintypes.HANDLE
        kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        handle = kernel.CreateJobObjectW(None, None)
        if not handle:
            return None
        info = Extended()
        info.BasicLimitInformation.LimitFlags = 0x2000
        if breakaway_ok:
            info.BasicLimitInformation.LimitFlags |= 0x800
        if not kernel.SetInformationJobObject(handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
            return None
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        Job.kernel = kernel
        return handle

    def add_self(self):
        if not self.handle:
            return False
        try:
            return bool(Job.kernel.AssignProcessToJobObject(self.handle, Job.kernel.GetCurrentProcess()))
        except Exception:
            return False

    def add(self, process):
        if not self.handle:
            return False
        try:
            return bool(Job.kernel.AssignProcessToJobObject(self.handle, int(process._handle)))
        except Exception:
            return False


class Status:

    def __init__(self, titles=()):
        self.lock = threading.Lock()
        self.steps = [{**named(title), 'state': 'waiting'} for title in titles]
        self.state, self.url, self.error = 'starting', '', None

    def step(self, title, state, lines=(), log=''):
        with self.lock:
            entry = next((step for step in self.steps if step['title'] == title), None)
            if entry is None:
                entry = {**named(title), 'state': state}
                position = next((index for index, step in enumerate(self.steps) if step['state'] == 'waiting'),
                                len(self.steps))
                self.steps.insert(position, entry)
            entry['state'] = state
            if state == 'failed':
                self.state = 'failed'
                self.error = {**named(title), 'lines': list(lines)[-12:], 'log': log}

    def ready(self, url):
        with self.lock:
            self.state, self.url = 'ready', url

    def failed(self, title, lines=(), log=''):
        with self.lock:
            if self.error is None:
                self.error = {'title': title, 'title_de': title, 'lines': list(lines)[-12:], 'log': log}
            self.state = 'failed'

    def snapshot(self):
        with self.lock:
            return {'app': APP_NAME, 'state': self.state, 'url': self.url, 'steps': [dict(step) for step in self.steps],
                    'error': dict(self.error) if self.error else None}


class Handler(BaseHTTPRequestHandler):
    server_version = 'EEGWindow'

    def log_message(self, *args):
        pass

    def answer(self, status, kind, body):
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; "
                         "script-src 'unsafe-inline'; connect-src 'self'; img-src 'self'")
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def do_GET(self):
        port = self.server.server_address[1]
        if self.headers.get('Host', '') not in (f'127.0.0.1:{port}', f'localhost:{port}'):
            return self.answer(403, 'text/plain; charset=utf-8', b'This computer only.')
        path = self.path.split('?', 1)[0]
        if path == '/':
            return self.answer(200, 'text/html; charset=utf-8', PAGE.read_bytes())
        if path == '/status':
            return self.answer(200, 'application/json; charset=utf-8',
                               json.dumps(self.server.status.snapshot(), ensure_ascii=False).encode('utf-8'))
        if path == '/favicon.ico' and ICON.is_file():
            return self.answer(200, 'image/x-icon', ICON.read_bytes())
        return self.answer(404, 'text/plain; charset=utf-8', b'Not found.')

    do_HEAD = do_GET


class StartPage:

    def __init__(self, status, port=None):
        self.status = status
        self.server = local_page.open_server(Handler, PORTS if port is None else [port],
                                             'No free port for the start page (8030-8039).')
        self.server.status = status
        chosen = installed_app.language()
        self.url = f'http://127.0.0.1:{self.server.server_address[1]}/' + (f'?lang={chosen}' if chosen else '')
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class Log:

    def __init__(self, folder, fresh=True):
        self.path = Path(folder) / 'window.log'
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            if fresh:
                self.path.write_text('', encoding='utf-8')
        except OSError:
            self.path = None

    def __call__(self, text=''):
        if self.path is None:
            return
        try:
            with open(self.path, 'a', encoding='utf-8', errors='replace') as log:
                log.write(f'{datetime.now():%H:%M:%S} {text}\n')
        except OSError:
            pass


def part_ended_text(part):
    return tr(f'Ein Teil des EEG Frameworks wurde beendet: {launch.GERMAN.get(part.title, part.title)}.\n\n'
              f'Zum Neustart schließen Sie das Fenster und starten Sie das EEG Framework erneut.\n'
              f'Einzelheiten: {part.log_path}',
              f'A part of the EEG Framework has ended: {part.title}.\n\n'
              f'To restart, close the window of the EEG Framework and start it again.\nDetails: {part.log_path}')


def explain_wrong_mode(out, notify):
    out('The EEG Framework is already running, but for this computer only. The lab network does not start.')
    notify(tr('Das EEG Framework läuft schon, aber nur für diesen Rechner. Tablets erreichen es so nicht.\n\n'
              'Bitte das Fenster des EEG Frameworks schließen und dann „EEG Framework im Labornetz“ starten.',
              'The EEG Framework is already running, but for this computer only. Tablets cannot reach it.\n\n'
              'Please close the window of the EEG Framework, then start “EEG Framework in the lab network”.'),
           'warning')


def explain_busy_ports(busy, out, notify):
    ports = ', '.join(str(port) for port in busy)
    out(f'A part is already running or a port is in use: {ports}')
    notify(tr(f'Das EEG Framework kann nicht starten: Ein Teil läuft schon oder ein Port ist belegt ({ports}).\n\n'
              'Vermutlich ist noch ein altes Fenster offen (Backend, Engine, Frontend oder "EEG Framework"). '
              'Bitte diese Fenster schließen und dann erneut starten.',
              f'The EEG Framework cannot start: a part is already running or a port is in use ({ports}).\n\n'
              'Probably an old window is still open (backend, engine, frontend or "EEG Framework"). '
              'Please close these windows and start again.'), 'warning')


def tell_ended_parts(launcher, told, out, notify):
    for part in launcher.parts:
        if part.key in told or part.process is None or part.process.poll() is None:
            continue
        told.add(part.key)
        part.ended = True
        out(f'{part.title} has ended (code {part.process.returncode}).')
        threading.Thread(target=notify, args=(part_ended_text(part), 'warning'), daemon=True).start()


def start_and_follow(launcher, window, status, url, notify, ask_stop, poll):
    out = launcher.out
    good = launcher.prepare_all()
    if good and not launcher.cancel():
        launcher.start_all()
        good = launcher.wait_ready()
    if launcher.cancel():
        out('The window was closed during the start. Everything is stopped.')
        return 0
    if not good:
        launcher.stop_all()
        status.failed('Start', [], str(launcher.logs / 'window.log'))
        out('The start failed. The start page shows the reason.')
        if not window.handed_over():
            window.ended.wait()
        return 1
    status.ready(url)
    out(f'All parts are running. The app: {url}')
    told = set()
    while not window.ended.wait(poll):
        tell_ended_parts(launcher, told, out, notify)
    if window.handed_over():
        out('The window cannot be followed. A dialog stops the EEG Framework.')
        ask_stop()
    else:
        out(f'The window was closed (followed through: {window.followed_by}). Everything is stopped.')
    return 0


def run(mode=None, launcher=None, browser=None, profile=None, env=None, notify=message_box, ask_stop=stop_dialog,
        classic=start_classic, set_up=launch.is_set_up, debug_port=None, on_window=None, poll=0.3, url=None):
    env = os.environ if env is None else env
    mode = mode or launch.default_mode()
    if not set_up():
        notify(tr(*launch.not_set_up_text()), 'warning')
        return 1
    browser = browser or find_browser(env)
    if not browser:
        return classic()
    if launcher is None:
        launcher = launch.Launcher(mode, out=Log(launch.LOGS), hidden=True, job=Job(breakaway_ok=True))
    out = launcher.out
    profile = Path(profile) if profile else profile_dir(env)
    first_start = not profile.exists()
    extra = env.get('EEG_APP_BROWSER_ARGS', '').split()
    url = url or launch.app_url(launcher.mode)

    state, busy = launcher.ports_state()
    if state == 'running' and launcher.mode == 'lan' and not launch.http_json(f'{url}/api/auth/state/').get('lab_network'):
        explain_wrong_mode(out, notify)
        return 1
    if state == 'running':
        out(f'The EEG Framework is already running. Another window opens: {url}')
        Window(browser_command(browser, url, profile, first_start, None, extra))
        return 0
    if state == 'partly':
        explain_busy_ports(busy, out, notify)
        return 1

    status = Status([title for title, *_ in launcher.prepare] + [part.title for part in launcher.parts])
    launcher.on_step = status.step
    page = StartPage(status)
    window = Window(browser_command(browser, page.url, profile, first_start, debug_port, extra), profile, log=out)
    launcher.cancel = lambda: window.closed() and not window.handed_over()
    out(f'Window: {" ".join(window.command)}')
    if on_window:
        on_window(window, status, launcher)
    try:
        return start_and_follow(launcher, window, status, url, notify, ask_stop, poll)
    finally:
        launcher.stop_all()
        page.close()
        out('Closed.')


def devtools(port, path, method='GET', timeout=5):
    request = urllib.request.Request(f'http://127.0.0.1:{port}{path}', method=method)
    with launch.LOCAL.open(request, timeout=timeout) as response:
        return response.read().decode('utf-8', errors='replace')


def window_pages(port):
    try:
        return [target for target in json.loads(devtools(port, '/json/list')) if target.get('type') == 'page']
    except (OSError, ValueError):
        return []


def close_pages(port):
    for target in window_pages(port):
        for method in ('GET', 'PUT'):
            try:
                devtools(port, f'/json/close/{target["id"]}', method)
                break
            except OSError:
                continue


class WindowProbe:

    def __init__(self, port, url, timeout, out):
        self.port, self.url, self.timeout, self.out = port, url, timeout, out
        self.good = True
        self.window = None

    def check(self, ok, text, detail=''):
        self.good = self.good and bool(ok)
        self.out(f' [{"OK" if ok else "FAILED"}]{"     " if ok else " "}{text}{"" if ok or not detail else ": " + detail}')

    def pages(self, field):
        return ', '.join(page.get(field, '?') for page in window_pages(self.port))

    def follow(self, window, status, launcher):
        self.window = window
        threading.Thread(target=self.watch, args=(status, launcher), daemon=True).start()

    def watch(self, status, launcher):
        try:
            state = self.wait_for_start(status, launcher)
            if state == 'ready':
                self.check_app(launcher)
        except Exception as exc:
            self.check(False, 'The window probe itself failed', repr(exc))
        finally:
            close_pages(self.port)
            if not self.window.ended.wait(20):
                self.check(False, 'The window could not be closed')
                launch.kill_tree(self.window.process)

    def wait_for_start(self, status, launcher):
        deadline = time.time() + (self.timeout or launcher.timeout + 60)
        self.check(wait_for(lambda: window_pages(self.port), 30), 'The window is open and shows the start page',
                   'the browser opened no window')
        while time.time() < deadline and status.snapshot()['state'] == 'starting' and not self.window.closed():
            time.sleep(0.3)
        found = status.snapshot()
        error = found.get('error') or {}
        self.check(found['state'] == 'ready', 'All parts have started', error.get('title', 'not in time'))
        for line in error.get('lines', []):
            self.out(f'            {line}')
        return found['state']

    def check_app(self, launcher):
        shown = wait_for(lambda: any(page.get('url', '').startswith(self.url) for page in window_pages(self.port)), 30)
        self.check(shown, f'The window opened the app ({self.url})', 'it shows: ' + self.pages('url'))
        titled = wait_for(lambda: any(APP_NAME in page.get('title', '') for page in window_pages(self.port)), 20)
        self.check(titled, f'The app is loaded (title "{APP_NAME}")', 'title: ' + self.pages('title'))
        self.check(launcher.check_answers(), 'Every part answers')


def probe(mode=None, out=print, launcher=None, browser=None, timeout=None, url=None):
    browser = browser or find_browser()
    if not browser:
        out(' [--]     No Edge, Chrome or Chromium found. There is no window of its own on this computer')
        out('          (the icon then opens the app in the default browser). Window probe skipped.')
        return 0
    mode = mode or launch.default_mode()
    launcher = launcher or launch.Launcher(mode, out=lambda text: None, hidden=True, job=Job())
    test = WindowProbe(free_port(), url or launch.app_url(launcher.mode), timeout, out)
    with tempfile.TemporaryDirectory(prefix='eeg-window-probe-') as folder:
        said = []
        code = run(mode, launcher=launcher, browser=browser, profile=Path(folder) / 'profile',
                   notify=lambda text, kind='info': said.append(text), ask_stop=lambda: said.append('cannot be followed'),
                   classic=lambda: 1, set_up=lambda: True, debug_port=test.port, on_window=test.follow, url=test.url)
        window = test.window
        test.check(window is not None and window.closed() and not window.handed_over(),
                   f'Closing the window was noticed (followed through: {getattr(window, "followed_by", "?") or "nothing"})',
                   'the browser handed the window over' if said else '')
        test.check(code == 0 and not said, 'The start went through without a message', ' | '.join(said)[:300])
        test.check(launcher.ports_closed(), 'After closing the window all ports are free again',
                   'a part keeps running')
        time.sleep(0.5)
    out('')
    out(' Window probe passed.' if test.good else ' Window probe NOT passed, see above.')
    return 0 if test.good else 1


def wait_for(condition, seconds):
    deadline = time.time() + seconds
    while time.time() < deadline:
        value = condition()
        if value:
            return value
        time.sleep(0.25)
    return condition()


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as free:
        free.bind(('127.0.0.1', 0))
        return free.getsockname()[1]


def setup_missing():
    import project_setup
    return bool(project_setup.quick_missing())


def start_setup_window(pythonw, *words):
    subprocess.Popen([str(pythonw), str(ROOT / 'tools' / 'setup_window.py'), *words], cwd=str(ROOT),
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)


def open_setup():
    base = Path(sys.base_prefix)
    candidates = [base / 'pythonw.exe', Path(sys.executable).with_name('pythonw.exe')] if WINDOWS else [Path(sys.executable)]
    pythonw = next((candidate for candidate in candidates if candidate.is_file()), None)
    if pythonw is None:
        message_box(tr('Das EEG Framework ist noch nicht vollständig eingerichtet.\n\nBitte im Projektordner setup.bat '
                       'doppelklicken.',
                       'The EEG Framework is not completely set up yet.\n\nPlease double-click setup.bat in the '
                       'project folder.'), 'warning')
        return 1
    try:
        start_setup_window(pythonw, 'start-after')
    except OSError:
        message_box(tr('Die Einrichtung konnte nicht geöffnet werden.\n\nBitte im Projektordner setup.bat doppelklicken.',
                       'The setup could not be opened.\n\nPlease double-click setup.bat in the project folder.'),
                    'error')
        return 1
    return 0


def main(argv):
    words = [word.lower().lstrip('-') for word in argv]
    if 'probe' in words:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='replace')
        print('\n EEG Framework - window probe\n ' + '=' * 60)
        return probe()
    mode = 'lan' if ('lan' in words) else None
    try:
        if rt.installation():
            installed_app.repair()
        elif setup_missing():
            return open_setup()
        installed_app.hold_running_mark()
        if mode == 'lan':
            return run(mode, classic=lambda: start_classic(['lan']))
        return run()
    except Exception:
        text = traceback.format_exc()
        Log(launch.LOGS, fresh=False)(text)
        message_box(tr('Das EEG Framework konnte nicht gestartet werden.\n\n', 'The EEG Framework could not be started.\n\n')
                    + text.strip().splitlines()[-1] + f'\n\n{launch.LOGS / "window.log"}', 'error')
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
