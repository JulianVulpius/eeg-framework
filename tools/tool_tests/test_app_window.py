import http.client
import json
import os
import socket
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

from .helpers import ROOT, FakeSetup, free_port, wait_until
import app_window            # noqa: E402
import launch            # noqa: E402


FAKE_BROWSER = textwrap.dedent('''
    """A browser for the tests: writes down how it was started and stays until its "window" is closed (the file
    close appears in its folder). EEG_FAKE_BROWSER: at-once = ends at once and leaves nothing (the window cannot
    be followed); neustart = like Edge on Windows it starts itself a second time and ends - the second process
    keeps the lock in the profile folder as long as the window is open."""
    import json, os, subprocess, sys, time
    from pathlib import Path
    folder, words = Path(sys.argv[1]), sys.argv[2:]
    kind = os.environ.get('EEG_FAKE_BROWSER', '')
    if kind == 'restart':
        subprocess.Popen([sys.executable, __file__, str(folder), *words], env=dict(os.environ, EEG_FAKE_BROWSER='zweiter'),
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        sys.exit(0)
    (folder / 'call.json').write_text(json.dumps(words))
    if kind == 'at-once':
        sys.exit(0)
    lock = None
    if kind == 'zweiter':
        profile = Path(next(word for word in words if word.startswith('--user-data-dir=')).split('=', 1)[1])
        profile.mkdir(parents=True, exist_ok=True)
        time.sleep(0.4)
        lock = profile / os.environ['EEG_FAKE_LOCK']
        lock.write_text('')
    while not (folder / 'close').exists():
        time.sleep(0.05)
    if lock:
        lock.unlink()
''')


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.dir = Path(self.folder.name)
        (self.dir / 'browser.py').write_text(FAKE_BROWSER, encoding='utf-8')
        self.browser = [sys.executable, str(self.dir / 'browser.py'), str(self.dir)]
        self.said, self.notes, self.asked, self.classic, self.seen = [], [], [], [], {}
        self.addCleanup(self.close_window)
        early = mock.patch.object(app_window, 'EARLY_EXIT', 0.0)
        early.start()
        self.addCleanup(early.stop)

    def web_server(self, key, title, port=None):
        port = port or free_port()
        return launch.Service(key, title, [sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'],
                               str(self.dir), port)

    def launcher(self, parts, prepare=(), timeout=30):
        launcher = launch.Launcher(parts=parts, prepare=list(prepare), out=self.said.append, logs=self.dir / 'logs',
                                    timeout=timeout)
        self.addCleanup(launcher.stop_all)
        return launcher

    def start(self, launcher, **options):
        result = {}
        options.setdefault('browser', self.browser)

        def target():
            result['code'] = app_window.run(
                launcher=launcher, profile=self.dir / 'profile', env={}, set_up=lambda: True, poll=0.05,
                notify=lambda text, kind='info': self.notes.append(text), ask_stop=lambda: self.asked.append(True),
                classic=lambda: self.classic.append(True) or 7,
                on_window=lambda window, status, running: self.seen.update(window=window, status=status), **options)
        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        return thread, result

    def close_window(self):
        (self.dir / 'close').write_text('')

    def call(self):
        self.assertTrue(wait_until((self.dir / 'call.json').exists), 'the browser was not started')
        return json.loads((self.dir / 'call.json').read_text())

    def state(self):
        return self.seen['status'].snapshot() if 'status' in self.seen else {'state': 'no window'}

    def test_the_window_shows_the_start_page_then_the_app_and_closing_it_stops_everything(self):
        parts = [self.web_server('backend', 'Backend (data)'), self.web_server('engine', 'Engine (markers and devices)')]
        prepare = [('Bring the database up to date', [sys.executable, '-c', 'pass'], str(self.dir), True),
                   ('Tidy up logs and trash', [sys.executable, '-c', 'raise SystemExit(1)'], str(self.dir), False)]
        launcher = self.launcher(parts, prepare)
        thread, result = self.start(launcher, url='http://localhost:5173')
        self.assertTrue(wait_until(lambda: self.state()['state'] == 'ready'), '\n'.join(self.said))
        words = self.call()
        page = words[0].removeprefix('--app=')
        self.assertRegex(page, r'^http://127\.0\.0\.1:803\d/$', 'the window first opens the start page of this computer')
        self.assertIn(f'--user-data-dir={self.dir / "profile"}', words, 'own browser profile: only then the browser ends '
                                                                       'with the window')
        self.assertIn('--start-maximized', words, 'large at the very first start')
        self.assertFalse([word for word in words if 'remote-debugging' in word], 'no remote control port in normal use')
        state = json.loads(urllib.request.urlopen(page + 'status', timeout=5).read())
        self.assertEqual((state['state'], state['url']), ('ready', 'http://localhost:5173'))
        self.assertEqual([(step['title'], step['state']) for step in state['steps']],
                         [('Bring the database up to date', 'ok'), ('Tidy up logs and trash', 'skipped'),
                          ('Backend (data)', 'ok'), ('Engine (markers and devices)', 'ok')])
        self.assertEqual(state['steps'][0]['title_de'], 'Datenbank auf Stand bringen')
        self.assertTrue(thread.is_alive(), 'as long as the window is open, the EEG Framework runs')
        self.assertEqual(launcher.ports_state()[0], 'running')

        self.close_window()
        thread.join(20)
        self.assertEqual(result.get('code'), 0, '\n'.join(map(str, self.said)))
        self.assertTrue(launcher.ports_closed(6), 'the window is closed, but a part keeps running')
        self.assertTrue(all(part.process.poll() is not None for part in parts))
        self.assertEqual((self.notes, self.asked, self.classic), ([], [], []), 'a normal run needs no dialog')

    def test_a_failed_start_stands_on_the_start_page_and_nothing_keeps_running(self):
        part = self.web_server('backend', 'Backend (data)')
        broken = ('Bring the database up to date',
                  [sys.executable, '-c', "print('OperationalError: database is locked'); raise SystemExit(1)"], str(self.dir), True)
        launcher = self.launcher([part], [broken])
        thread, result = self.start(launcher)
        self.assertTrue(wait_until(lambda: self.state()['state'] == 'failed'), '\n'.join(self.said))
        error = self.state()['error']
        self.assertEqual((error['title'], error['title_de']), ('Bring the database up to date', 'Datenbank auf Stand bringen'))
        self.assertIn('OperationalError: database is locked', '\n'.join(error['lines']), 'the reason is missing on the '
                                                                                         'start page')
        self.assertTrue(error['log'].endswith('start.log'), 'the start page names the log')
        self.assertIsNone(part.process, 'after a failed preparation no part may start')
        self.assertTrue(thread.is_alive(), 'the window stays open until the message is read')
        self.close_window()
        thread.join(20)
        self.assertEqual(result.get('code'), 1)

    def test_closing_the_window_while_the_parts_start_stops_them(self):
        silent = launch.Service('quiet', 'Backend (data)', [sys.executable, '-c', 'import time; time.sleep(120)'],
                                 str(self.dir), free_port())
        launcher = self.launcher([silent], timeout=60)
        thread, result = self.start(launcher)
        self.assertTrue(wait_until(lambda: silent.process is not None))
        self.close_window()
        thread.join(20)
        self.assertEqual(result.get('code'), 0, 'no waiting for parts when the window is closed already')
        self.assertIsNotNone(silent.process.poll(), 'the part that was just started keeps running')

    def test_a_browser_that_hands_its_window_over_gets_a_dialog_to_stop(self):
        part = self.web_server('backend', 'Backend (data)')
        launcher = self.launcher([part])
        with mock.patch.dict(os.environ, {'EEG_FAKE_BROWSER': 'at-once'}), mock.patch.object(app_window, 'LOCK_WAIT', 1.0), \
                mock.patch.object(app_window, 'EARLY_EXIT', 4.0):
            thread, result = self.start(launcher)
            thread.join(30)
        self.assertEqual(result.get('code'), 0, '\n'.join(map(str, self.said)))
        self.assertEqual(self.asked, [True], 'when the window cannot be followed, a dialog stops the EEG Framework')
        self.assertEqual(self.seen['window'].followed_by, '')
        self.assertTrue(launcher.ports_closed(6), 'after the dialog a part still runs')

    def test_a_browser_that_starts_itself_again_is_followed_by_its_profile(self):
        part = self.web_server('backend', 'Backend (data)')
        launcher = self.launcher([part])
        lock = app_window.profile_lock(self.dir / 'profile')
        with mock.patch.dict(os.environ, {'EEG_FAKE_BROWSER': 'restart', 'EEG_FAKE_LOCK': lock.name}), \
                mock.patch.object(app_window, 'EARLY_EXIT', 4.0):
            thread, result = self.start(launcher)
            self.assertTrue(wait_until(lambda: self.state()['state'] == 'ready'), '\n'.join(map(str, self.said)))
            self.assertTrue(wait_until(lock.exists), 'the second browser process does not hold the profile')
            self.assertTrue(wait_until(lambda: self.seen['window'].followed_by == 'profile'), '\n'.join(map(str, self.said)))
        time.sleep(1.5)
        self.assertTrue(thread.is_alive(), 'the started process has ended but the window is open: it has to keep running')
        self.assertEqual(launcher.ports_state()[0], 'running')
        self.assertEqual(self.asked, [], 'no dialog as long as the window can be followed through its profile')
        self.close_window()
        thread.join(20)
        self.assertEqual(result.get('code'), 0, '\n'.join(map(str, self.said)))
        self.assertTrue(launcher.ports_closed(6), 'the window is closed, but a part keeps running')

    def test_a_part_that_ends_later_is_reported_once_and_the_window_stays(self):
        parts = [self.web_server('backend', 'Backend (data)'), self.web_server('engine', 'Engine (markers and devices)')]
        launcher = self.launcher(parts)
        thread, result = self.start(launcher)
        self.assertTrue(wait_until(lambda: self.state()['state'] == 'ready'), '\n'.join(self.said))
        launch.kill_tree(parts[1].process)
        self.assertTrue(wait_until(lambda: self.notes), 'a part that ended has to be reported')
        time.sleep(0.4)
        self.assertEqual(len(self.notes), 1, 'only one message per part')
        self.assertIn('Engine', self.notes[0])
        self.assertTrue(thread.is_alive())
        self.close_window()
        thread.join(20)
        self.assertEqual(result.get('code'), 0)

    def test_a_running_framework_only_gets_another_window(self):
        parts = [self.web_server('backend', 'Backend (data)')]
        first = self.launcher(parts)
        first.start_all()
        self.assertTrue(first.wait_ready())
        again = self.launcher([launch.Service('backend', 'Backend (data)', ['nie'], str(self.dir), parts[0].port)])
        thread, result = self.start(again, url='http://localhost:5173')
        thread.join(20)
        self.assertEqual(result.get('code'), 0)
        self.assertEqual(self.call()[0], '--app=http://localhost:5173', 'the second window opens the app at once')
        self.assertIsNone(again.parts[0].process, 'a second start must not start anything again')
        self.assertEqual(first.ports_state()[0], 'running', 'the second start ended the running EEG Framework')

    def test_a_half_running_framework_is_explained_in_a_dialog(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as taken:
            taken.bind(('127.0.0.1', 0))
            taken.listen(1)
            parts = [self.web_server('backend', 'Backend (data)', taken.getsockname()[1]),
                     self.web_server('engine', 'Engine (markers and devices)')]
            thread, result = self.start(self.launcher(parts))
            thread.join(20)
        self.assertEqual(result.get('code'), 1)
        self.assertEqual(len(self.notes), 1)
        self.assertIn(str(parts[0].port), self.notes[0], 'the dialog names the port in use')
        self.assertFalse((self.dir / 'call.json').exists(), 'no window without a start')

    def test_without_setup_or_without_a_browser_nothing_is_started(self):
        launcher = self.launcher([self.web_server('backend', 'Backend (data)')])
        code = app_window.run(launcher=launcher, browser=self.browser, set_up=lambda: False, env={},
                           notify=lambda text, kind='info': self.notes.append(text))
        self.assertEqual((code, len(self.notes)), (1, 1))
        self.assertIn('setup.bat', self.notes[0])
        code = app_window.run(launcher=launcher, env={'EEG_APP_BROWSER': str(self.dir / 'does-not-exist.exe')},
                           set_up=lambda: True, classic=lambda: self.classic.append(True) or 7)
        self.assertEqual((code, self.classic), (7, [True]))
        self.assertIsNone(launcher.parts[0].process)
        self.assertFalse((self.dir / 'call.json').exists())

    def test_the_start_page_answers_this_computer_only(self):
        status = app_window.Status(['Bring the database up to date'])
        page = app_window.StartPage(status, port=free_port())
        self.addCleanup(page.close)
        port = page.server.server_address[1]

        def ask(path, host=None, method='GET'):
            connection = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
            connection.request(method, path, headers={'Host': host or f'127.0.0.1:{port}'})
            response = connection.getresponse()
            body = response.read().decode('utf-8', errors='replace')
            connection.close()
            return response.status, body, response
        code, body, response = ask('/')
        self.assertEqual(code, 200)
        self.assertIn('<title>EEG Framework</title>', body)
        self.assertEqual(response.getheader('Cache-Control'), 'no-store')
        self.assertIn("default-src 'none'", response.getheader('Content-Security-Policy'))
        code, body, _ = ask('/status')
        self.assertEqual((code, json.loads(body)['steps'][0]['state']), (200, 'waiting'))
        self.assertEqual(ask('/status', host='evil.example')[0], 403, 'a foreign website must not read the state')
        self.assertEqual(ask('/status', host=f'localhost:{port}')[0], 200)
        self.assertEqual(ask('/../launch.py')[0], 404, 'the start page hands out no files')
        self.assertEqual(ask('/status', method='POST')[0], 501, 'the start page accepts nothing')
        status.step('Bring the database up to date', 'failed', ['too much'] * 30, 'x.log')
        error = json.loads(ask('/status')[1])['error']
        self.assertEqual(len(error['lines']), 12, 'at most the last lines')

    def test_the_start_page_is_bilingual_and_writes_no_markup_from_the_state(self):
        page = app_window.PAGE.read_text(encoding='utf-8')
        for text in ('wird gestartet', 'is starting', 'Der Start hat nicht geklappt', 'The start did not work',
                     'Wenn Sie dieses Fenster schließen, wird das EEG Framework beendet', 'Closing this window stops the EEG Framework'):
            self.assertIn(text, page)
        self.assertNotIn('innerHTML', page, 'texts from the state reach the page as text, never as HTML')
        self.assertIn('if (state.state === \'ready\' && local(state.url))', page, 'only an address of this computer is '
                                                                                   'opened')
        for file in (app_window.PAGE, ROOT / 'frontend' / 'index.html'):
            self.assertIn('<meta name="google" content="notranslate">', file.read_text(encoding='utf-8'),
                          f'{file.name}: otherwise the browser offers to translate the app (it has its own choice of '
                          'language)')
        self.assertEqual(app_window.ICON.read_bytes()[:4], b'\x00\x00\x01\x00')
        self.assertEqual((ROOT / 'frontend' / 'public' / 'favicon.ico').read_bytes(), app_window.ICON.read_bytes(),
                         'the window of the app and the start page carry the same icon')

    def test_every_step_has_a_german_name(self):
        for mode in ('local', 'lan'):
            titles = [title for title, *_ in launch.preparation(mode)] + [part.title for part in launch.services(mode)]
            missing = [title for title in titles if title not in launch.GERMAN]
            self.assertEqual(missing, [], 'steps without a German name (launch.GERMAN) - the start page would show them in '
                                          'English')

    def test_the_browser_is_found_like_kiosk_bat_finds_it(self):
        env = {'ProgramFiles(x86)': str(self.dir / 'pf86'), 'ProgramFiles': str(self.dir / 'pf'),
               'LOCALAPPDATA': str(self.dir / 'local')}
        edge = str(Path(env['ProgramFiles(x86)'], 'Microsoft', 'Edge', 'Application', 'msedge.exe'))
        chrome = str(Path(env['LOCALAPPDATA'], 'Google', 'Chrome', 'Application', 'chrome.exe'))
        other = str(self.dir / 'vivaldi.exe')

        def find(there, env=env):
            return app_window.find_browser(env, exists=lambda path: path in there, which=lambda name: None, windows=True)
        self.assertEqual(find({edge, chrome}), edge, 'Edge first: it belongs to Windows 10 and 11')
        self.assertEqual(find({chrome}), chrome)
        self.assertIsNone(find(set()))
        self.assertEqual(find({other, edge}, {**env, 'EEG_APP_BROWSER': other}), other)
        self.assertIsNone(find({edge}, {**env, 'EEG_APP_BROWSER': str(self.dir / 'does-not-exist.exe')}),
                          'a named browser that does not exist is not replaced silently')
        self.assertEqual(app_window.find_browser({}, which=lambda name: f'/usr/bin/{name}' if name == 'chromium' else None,
                                              windows=False, platform='linux'), '/usr/bin/chromium')
        profile = app_window.profile_dir(env, windows=True)
        self.assertEqual(profile, Path(env['LOCALAPPDATA']) / 'eeg-framework-app')
        self.assertNotIn('kiosk', profile.name, 'subject mode (scripts\\kiosk.bat) has its own profile')
        self.assertEqual(app_window.profile_dir({'EEG_APP_PROFILE': str(self.dir / 'other')}), self.dir / 'other')
        later = app_window.browser_command(edge, 'http://127.0.0.1:8030/', profile, first_start=False)
        self.assertEqual(later[:3], [edge, '--app=http://127.0.0.1:8030/', f'--user-data-dir={profile}'])
        self.assertNotIn('--start-maximized', later, 'later the browser remembers where the window was')
        self.assertIn('--edge-skip-compat-layer-relaunch', later, 'Edge should not start itself a second time')
        self.assertEqual(app_window.profile_lock(profile, windows=True).name, 'lockfile')
        self.assertEqual(app_window.profile_lock(profile, windows=False).name, 'SingletonLock')
        self.assertIn('--remote-debugging-port=9333', app_window.browser_command(edge, 'x', profile, debug_port=9333))

    def test_the_symbol_starts_without_console_windows_and_children_end_with_it(self):
        self.assertEqual(launch.popen_kwargs(True), {'creationflags': launch.NO_WINDOW} if launch.WINDOWS
                         else {'start_new_session': True})
        source = (ROOT / 'tools' / 'app_window.py').read_text(encoding='utf-8')
        self.assertIn('launch.Launcher(mode, out=Log(launch.LOGS), hidden=True, job=Job(breakaway_ok=True))', source,
                      'the icon starts the parts without windows of their own and in a job that ends them with the program')
        batch = (ROOT / 'tools' / 'app_window.bat').read_text(encoding='utf-8')
        self.assertIn('start "" backend\\venv\\Scripts\\pythonw.exe tools\\app_window.py', batch)
        job = app_window.Job()
        if not launch.WINDOWS:
            self.assertIsNone(job.handle)
            return
        code = textwrap.dedent(f'''
            import os, subprocess, sys
            sys.path.insert(0, {str(ROOT / 'tools')!r})
            import app_window
            child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])
            print(child.pid if app_window.Job().add(child) else 'no job', flush=True)
            os._exit(0)
        ''')
        answer = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=60).stdout.strip()
        self.assertTrue(answer.isdigit(), f'the job could not be created: {answer!r}')
        listed = lambda: answer in subprocess.run(['tasklist', '/FI', f'PID eq {answer}', '/NH'], capture_output=True,  # noqa: E731
                                                  text=True).stdout
        self.assertTrue(wait_until(lambda: not listed(), 15),
                        'the child kept running although its start program had ended (job "kill on close" has no effect)')

    def test_a_symbol_of_an_older_version_is_replaced(self):
        setup = FakeSetup(self.dir / 'project')
        setup.execute()
        self.assertTrue(setup.shortcuts_done())
        setup.links['EEG Framework starten'] = (str(setup.root / 'tools' / 'launch.bat'), '')
        setup.links['EEG Framework testen'] = (str(setup.root / 'backend' / 'venv' / 'Scripts' / 'pythonw.exe'), '')
        setup.links['EEG Framework einrichten'] = (r'C:\anderer Ordner\setup.bat', '')
        self.assertFalse(setup.shortcuts_done(), 'the three earlier icons have to count as outdated')
        setup.execute()
        self.assertNotIn('EEG Framework starten', setup.links)
        self.assertNotIn('EEG Framework testen', setup.links)
        self.assertIn('EEG Framework einrichten', setup.links, 'an icon of another folder stays')
        target = setup.links[setup.shortcut_list()[0][0]][0]
        self.assertEqual(Path(target).name, 'app_window.bat')
        self.assertTrue(setup.shortcuts_done())
