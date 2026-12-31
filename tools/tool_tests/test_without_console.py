import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from .helpers import ROOT, FakeSetup, wait_until
import project_setup          # noqa: E402
import setup_window     # noqa: E402
import app_window             # noqa: E402
import support_package          # noqa: E402
import launch             # noqa: E402
import test_runner_window         # noqa: E402
import build_installer


class HiddenConsoleTests(unittest.TestCase):
    def test_only_pythonw_on_windows_counts_as_without_a_console(self):
        self.assertTrue(launch.without_console(r'C:\Python313\pythonw.exe', windows=True))
        self.assertFalse(launch.without_console(r'C:\Python313\python.exe', windows=True))
        self.assertFalse(launch.without_console('/usr/bin/pythonw', windows=False))

    def test_a_start_with_pythonw_hands_over_to_python_with_a_hidden_console(self):
        with tempfile.TemporaryDirectory() as folder:
            pythonw = Path(folder) / 'pythonw.exe'
            started = []
            self.assertFalse(launch.hand_over_to_hidden_console('tool.py', ['a'], executable=pythonw,
                                                                 popen=lambda *a, **k: started.append((a, k))))
            (Path(folder) / 'python.exe').write_text('')
            self.assertTrue(launch.hand_over_to_hidden_console('tool.py', ['a', 'b'], executable=pythonw,
                                                                popen=lambda *a, **k: started.append((a, k))))
        (command,), options = started[0]
        self.assertEqual(command[1:], ['tool.py', 'a', 'b'])
        self.assertTrue(command[0].endswith('python.exe'))
        self.assertEqual(options['creationflags'], launch.NO_WINDOW, 'without CREATE_NO_WINDOW every child opens a window')


class LabNetworkWindowTests(unittest.TestCase):
    def test_the_lab_network_opens_in_the_window(self):
        calls = []
        with mock.patch.object(app_window, 'run', lambda mode=None, **options: calls.append((mode, options)) or 0), \
                mock.patch.object(app_window.installed_app, 'hold_running_mark', lambda: None), \
                mock.patch.object(app_window.rt, 'installation', lambda *a, **k: False), \
                mock.patch.object(app_window, 'setup_missing', lambda: False):
            self.assertEqual(app_window.main(['lan']), 0)
            self.assertEqual(app_window.main([]), 0)
        self.assertEqual(calls[0][0], 'lan')
        self.assertIn('classic', calls[0][1], 'without Edge/Chrome the console of the lab network has to take over')
        self.assertEqual(calls[1], (None, {}))

    def test_a_server_for_this_computer_only_gets_no_second_window_in_the_lab_network(self):
        class Running:
            mode, out, parts, prepare = 'lan', staticmethod(lambda text: None), [], []

            def ports_state(self):
                return 'running', [8000, 8001]
        said = []
        with mock.patch.object(app_window.launch, 'http_json', lambda url, timeout=5: {'lab_network': False}), \
                mock.patch.object(app_window, 'Window', lambda *a, **k: said.append('window')):
            code = app_window.run('lan', launcher=Running(), browser='edge', profile=tempfile.gettempdir(), env={},
                               notify=lambda text, kind='info': said.append(text), set_up=lambda: True)
        self.assertEqual(code, 1)
        self.assertNotIn('window', said)
        self.assertTrue(any('nur für diesen Rechner' in text or 'for this computer only' in text for text in said))


class TestPageWindowTests(unittest.TestCase):
    def test_the_symbol_hands_over_and_the_window_ends_the_page(self):
        with mock.patch.object(test_runner_window.launch, 'without_console', lambda: True), \
                mock.patch.object(test_runner_window.launch, 'hand_over_to_hidden_console', lambda script, words: True), \
                mock.patch.object(test_runner_window, 'TestWindow', side_effect=AssertionError('no server in the pythonw '
                                                                                               'process')):
            self.assertEqual(test_runner_window.main([]), 0)
        opened = []
        self.assertIsNone(test_runner_window.open_window('http://127.0.0.1:8020/', finder=lambda: None, browser_open=opened.append))
        self.assertEqual(opened, ['http://127.0.0.1:8020/'], 'without Edge/Chrome the default browser opens the page')

        class Closed:
            ended = threading.Event()

            def handed_over(self):
                return False
        Closed.ended.set()
        quit_called = threading.Event()
        test_runner_window.follow(Closed(), quit_called.set)
        self.assertTrue(quit_called.wait(5), 'closing the window ends the test page')


class HelpPackageDialogTests(unittest.TestCase):
    def test_without_a_console_the_result_is_a_dialog(self):
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / 'EEG-Framework-Help-Package_2026-11-25_15-00.zip'
            package.write_bytes(b'PK')
            shown = []
            with mock.patch.object(support_package, 'build', lambda target=None: package), \
                    mock.patch.object(support_package.sys, 'stdout', None):
                self.assertEqual(support_package.main(['quiet'], show=lambda text, error: shown.append((text, error))), 0)
            self.assertEqual(len(shown), 1)
            self.assertIn(str(package), shown[0][0])
            self.assertFalse(shown[0][1])
            with mock.patch.object(support_package, 'build', side_effect=OSError('voll')), \
                    mock.patch.object(support_package.sys, 'stdout', None):
                self.assertEqual(support_package.main(['quiet'], show=lambda text, error: shown.append((text, error))), 1)
            self.assertTrue(shown[1][1] and 'voll' in shown[1][0])


class SymbolTests(unittest.TestCase):
    def test_the_one_symbol_starts_the_app_window_without_a_batch_file_when_pythonw_is_there(self):
        with tempfile.TemporaryDirectory() as folder:
            python = Path(folder) / 'python.exe'
            (Path(folder) / 'pythonw.exe').write_text('')
            setup = FakeSetup(Path(folder) / 'project')
            setup.python = str(python)
            symbols = setup.shortcut_list()
        self.assertEqual(len(symbols), 1, 'one icon instead of three')
        name, target, files, icon, _ = symbols[0]
        self.assertEqual(name, 'EEG Framework')
        self.assertTrue(target.endswith('pythonw.exe') and files == (project_setup.APP_WINDOW,))
        self.assertTrue((ROOT / project_setup.APP_WINDOW).is_file() and (ROOT / project_setup.SETUP_WINDOW).is_file())
        without = FakeSetup(Path(tempfile.gettempdir()) / 'eeg-without-pythonw')
        self.assertEqual([(t, f) for _, t, f, *_ in without.shortcut_list()], [('tools/app_window.bat', ())])

    def test_the_symbol_points_to_the_same_python_whether_setup_or_the_test_runner_asks(self):
        with tempfile.TemporaryDirectory() as folder:
            base, venv = Path(folder) / 'Python313', Path(folder) / 'project' / 'backend' / 'venv' / 'Scripts'
            for place in (base, venv):
                place.mkdir(parents=True)
                (place / 'python.exe').write_text('')
                (place / 'pythonw.exe').write_text('')
            targets = []
            for running in (base / 'python.exe', venv / 'python.exe'):
                with mock.patch.object(project_setup.sys, 'executable', str(running)), \
                        mock.patch.object(project_setup.sys, 'base_prefix', str(base)):
                    setup = FakeSetup(Path(folder) / 'project')
                    setup.python = str(running)
                    targets.append(setup.shortcut_list()[0][1])
        self.assertEqual(targets, [str(base / 'pythonw.exe')] * 2,
                         'the check through test.bat (Python of the venv) must not report the icon of the setup as missing')

    def test_the_symbol_opens_the_setup_first_when_it_is_not_complete(self):
        started = []
        with mock.patch.object(app_window.rt, 'installation', lambda *a, **k: False), \
                mock.patch.object(app_window.installed_app, 'hold_running_mark', lambda: None), \
                mock.patch.object(app_window, 'setup_missing', lambda: True), \
                mock.patch.object(app_window, 'open_setup', lambda: started.append('setup') or 0), \
                mock.patch.object(app_window, 'run', lambda *a, **k: started.append('app') or 0):
            self.assertEqual(app_window.main([]), 0)
        self.assertEqual(started, ['setup'])
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(project_setup.quick_missing(folder), ['backend', 'engine', 'frontend'])

    def test_setup_bat_hands_over_to_the_window_and_keeps_the_console_way(self):
        text = (ROOT / 'setup.bat').read_text(encoding='utf-8')
        self.assertIn('%PY% tools\\setup_window.py open-window >nul 2>nul\nif "%ERRORLEVEL%"=="0" exit /b 0\n', text)
        self.assertNotIn('for /f', text, 'the console reads a path with an umlaut wrongly, it must never pass it on')
        self.assertIn('%PY% tools\\project_setup.py %*', text, 'with words (check, yes) the setup stays in the console')

    def test_the_help_package_of_the_project_folder_ends_with_a_dialog_too(self):
        text = (ROOT / 'tools' / 'support_package.bat').read_text(encoding='utf-8')
        self.assertIn('start "" "%PYW%" tools\\support_package.py', text)
        self.assertIn('set "PYW=backend\\venv\\Scripts\\pythonw.exe"', text)
        self.assertIn('set "PYW=python\\pythonw.exe"', text)
        self.assertLess(text.index('if not "%~1"=="" goto :console'), text.index('start "" "%PYW%"'),
                        'with words (to=...) the console stays')
        self.assertIn('"%PY%" tools\\support_package.py %*', text)

    def test_the_start_menu_and_the_installer_build_open_no_lasting_black_window(self):
        script = build_installer.script_text()
        icons = script.split('[Icons]', 1)[1].split('[Run]', 1)[0]
        self.assertNotIn('.bat"', icons, 'an entry in the start menu still starts a .bat file (black window)')
        self.assertIn('tools\\app_window.py"" lan"', icons)
        self.assertIn('tools\\support_package.py"""', icons)
        build = (ROOT / 'scripts' / 'build_installer.bat').read_text(encoding='utf-8')
        self.assertIn('if "%RESULT%"=="0" (', build)
        self.assertLess(build.index('if "%RESULT%"=="0" ('), build.index('pause\nexit /b %RESULT%'))


class FakeRun:

    def __init__(self, code=0, crash=False):
        self.code, self.crash = code, crash
        self.root = Path(tempfile.mkdtemp(prefix='eeg-setup-window-'))
        self.log = self.root / 'test-results' / 'setup.log'

    def __call__(self, out, ask, echo, notify):
        self.out, self.ask, self.echo, self.notify = out, ask, echo, notify
        return self

    def execute(self):
        if self.crash:
            raise RuntimeError('broken')
        steps = [project_setup.Step('python', 'Python', lambda: True), project_setup.Step('node', 'Node.js', lambda: False)]
        steps[0].status = project_setup.OK
        steps[1].status = project_setup.RUNNING
        self.notify(steps)
        self.echo('npm install ...')
        self.answer = self.ask('Node.js jetzt automatisch installieren?')
        steps[1].status = project_setup.OK if self.answer else project_setup.FAILED
        return self.code, steps


class SetupWindowTests(unittest.TestCase):
    def start(self, run):
        window = setup_window.SetupWindow(run=setup_window.SetupRun(make_setup=run), port=0,
                                             launch=lambda root: self.launched.append(root) or True)
        thread = threading.Thread(target=window.serve, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(window.quit)
        return window

    def setUp(self):
        self.launched = []

    def ask(self, window, method, path, body=None, key=True, host=None):
        port = window.server.server_address[1]
        connection = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
        headers = {'Host': host or f'127.0.0.1:{port}'}
        if key:
            headers['X-EEG-Key'] = window.key
        data = None
        if body is not None:
            data = json.dumps(body).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        connection.request(method, path, body=data, headers=headers)
        response = connection.getresponse()
        text = response.read().decode('utf-8')
        connection.close()
        return response.status, (json.loads(text) if text.startswith('{') else text)

    def test_the_steps_a_question_with_two_buttons_and_the_end(self):
        fake = FakeRun()
        window = self.start(fake)
        self.assertEqual(self.ask(window, 'POST', '/api/start-app', {})[0], 409, 'Starten geht erst am Ende')
        window.run.start()
        self.assertTrue(wait_until(lambda: self.ask(window, 'GET', '/api/state')[1]['question']))
        state = self.ask(window, 'GET', '/api/state')[1]
        self.assertEqual([step['status'] for step in state['steps']], ['OK', 'RUNNING'])
        self.assertIn('npm install ...', state['lines'])
        question = state['question']
        self.assertEqual(self.ask(window, 'POST', '/api/answer', {'id': question['id'], 'yes': 'yes'})[0], 400)
        self.assertFalse(self.ask(window, 'POST', '/api/answer', {'id': question['id'] + 1, 'yes': True})[1]['taken'])
        self.assertTrue(self.ask(window, 'POST', '/api/answer', {'id': question['id'], 'yes': True})[1]['taken'])
        self.assertTrue(wait_until(lambda: self.ask(window, 'GET', '/api/state')[1]['state'] == 'done'))
        self.assertTrue(fake.answer)
        self.assertEqual(self.ask(window, 'POST', '/api/start-app', {})[1], {'started': True})
        self.assertEqual(self.launched, [fake.root])

    def test_nobody_else_talks_to_the_window(self):
        window = self.start(FakeRun())
        self.assertEqual(self.ask(window, 'GET', '/')[0], 200)
        self.assertIn(window.key, self.ask(window, 'GET', '/')[1])
        self.assertEqual(self.ask(window, 'GET', '/api/state', key=False)[0], 403)
        self.assertEqual(self.ask(window, 'GET', '/api/state', host='evil.example')[0], 403)
        self.assertEqual(self.ask(window, 'GET', '/api/ping', key=False)[1], {'app': setup_window.APP_NAME})

    def test_a_restart_and_a_crash_are_said_on_the_page(self):
        for fake, expected in ((FakeRun(code=3), 'restart'), (FakeRun(crash=True), 'failed')):
            run = setup_window.SetupRun(make_setup=fake)
            run.start()
            if not fake.crash:
                self.assertTrue(wait_until(lambda: run.snapshot()['question']))
                run.give_answer(run.snapshot()['question']['id'], False)
            self.assertTrue(wait_until(lambda: run.snapshot()['state'] != 'running'))
            self.assertEqual(run.snapshot()['state'], expected)
        self.assertTrue(any('broken' in line for line in run.snapshot()['lines']))

    def test_the_app_starts_outside_the_window(self):
        with tempfile.TemporaryDirectory() as folder:
            started = []
            self.assertTrue(setup_window.start_app(folder, popen=lambda command, **k: started.append((command, k))))
        command, options = started[0]
        self.assertEqual(Path(command[1]).name, 'app_window.py')
        if setup_window.rt.WINDOWS:
            self.assertEqual(options['creationflags'], setup_window.BREAKAWAY)

    def test_the_setup_window_speaks_the_language_of_windows_and_can_start_the_app_by_itself(self):
        window = setup_window.SetupWindow(run=setup_window.SetupRun(), port=0, start_after=True)
        try:
            with mock.patch.object(setup_window.installed_app, 'german', lambda env=None: False):
                page = window.page()
            self.assertIn("const LANG = 'en' === 'en'", page)
            self.assertIn('const START_AFTER = true', page)
        finally:
            window.server.server_close()

    def test_setup_bat_gets_the_window_also_when_the_user_name_has_an_umlaut_and_stays_in_the_console_without_one(self):
        started = []
        with tempfile.TemporaryDirectory(prefix='Jörg_Łukasz_') as folder, \
                mock.patch.object(setup_window.sys, 'executable', str(Path(folder) / 'python.exe')), \
                mock.patch.object(setup_window.rt, 'WINDOWS', True), \
                mock.patch.object(app_window.subprocess, 'Popen', lambda command, **k: started.append(command)):
            pythonw = Path(folder) / 'pythonw.exe'
            pythonw.write_text('')
            for browser, code, commands in ((None, 1, []), ('edge', 0, [[str(pythonw), str(ROOT / 'tools' / 'setup_window.py')]])):
                with mock.patch.object(app_window, 'find_browser', lambda found=browser: found):
                    self.assertEqual((setup_window.main(['open-window']), started), (code, commands))


if __name__ == '__main__':
    unittest.main()
