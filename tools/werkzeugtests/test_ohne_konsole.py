import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from .hilfen import ROOT, FakeSetup, wait_until
import einrichten          # noqa: E402
import einrichtfenster     # noqa: E402
import fenster             # noqa: E402
import hilfepaket          # noqa: E402
import starten             # noqa: E402
import testfenster         # noqa: E402
import installer_bauen


class HiddenConsoleTests(unittest.TestCase):
    def test_only_pythonw_on_windows_counts_as_without_a_console(self):
        self.assertTrue(starten.without_console(r'C:\Python313\pythonw.exe', windows=True))
        self.assertFalse(starten.without_console(r'C:\Python313\python.exe', windows=True))
        self.assertFalse(starten.without_console('/usr/bin/pythonw', windows=False))

    def test_a_start_with_pythonw_hands_over_to_python_with_a_hidden_console(self):
        with tempfile.TemporaryDirectory() as folder:
            pythonw = Path(folder) / 'pythonw.exe'
            started = []
            self.assertFalse(starten.hand_over_to_hidden_console('tool.py', ['a'], executable=pythonw,
                                                                 popen=lambda *a, **k: started.append((a, k))))
            (Path(folder) / 'python.exe').write_text('')
            self.assertTrue(starten.hand_over_to_hidden_console('tool.py', ['a', 'b'], executable=pythonw,
                                                                popen=lambda *a, **k: started.append((a, k))))
        (command,), options = started[0]
        self.assertEqual(command[1:], ['tool.py', 'a', 'b'])
        self.assertTrue(command[0].endswith('python.exe'))
        self.assertEqual(options['creationflags'], starten.NO_WINDOW, 'ohne CREATE_NO_WINDOW öffnet jedes Kind ein Fenster')


class LabNetworkWindowTests(unittest.TestCase):
    def test_the_lab_network_opens_in_the_window(self):
        calls = []
        with mock.patch.object(fenster, 'run', lambda mode=None, **options: calls.append((mode, options)) or 0), \
                mock.patch.object(fenster.paket, 'hold_running_mark', lambda: None), \
                mock.patch.object(fenster.rt, 'installation', lambda *a, **k: False), \
                mock.patch.object(fenster, 'setup_missing', lambda: False):
            self.assertEqual(fenster.main(['netz']), 0)
            self.assertEqual(fenster.main([]), 0)
        self.assertEqual(calls[0][0], 'netz')
        self.assertIn('classic', calls[0][1], 'ohne Edge/Chrome muss die Konsole des Labornetzes übernehmen')
        self.assertEqual(calls[1], (None, {}))

    def test_a_server_for_this_computer_only_gets_no_second_window_in_the_lab_network(self):
        class Running:
            mode, out, parts, prepare = 'netz', staticmethod(lambda text: None), [], []

            def ports_state(self):
                return 'laeuft', [8000, 8001]
        said = []
        with mock.patch.object(fenster.starten, 'http_json', lambda url, timeout=5: {'lab_network': False}), \
                mock.patch.object(fenster, 'Window', lambda *a, **k: said.append('fenster')):
            code = fenster.run('netz', launcher=Running(), browser='edge', profile=tempfile.gettempdir(), env={},
                               notify=lambda text, kind='info': said.append(text), set_up=lambda: True)
        self.assertEqual(code, 1)
        self.assertNotIn('fenster', said)
        self.assertTrue(any('nur für diesen Rechner' in text or 'for this computer only' in text for text in said))


class TestPageWindowTests(unittest.TestCase):
    def test_the_symbol_hands_over_and_the_window_ends_the_page(self):
        with mock.patch.object(testfenster.starten, 'without_console', lambda: True), \
                mock.patch.object(testfenster.starten, 'hand_over_to_hidden_console', lambda script, words: True), \
                mock.patch.object(testfenster, 'TestWindow', side_effect=AssertionError('kein Server im pythonw-Prozess')):
            self.assertEqual(testfenster.main([]), 0)
        opened = []
        self.assertIsNone(testfenster.open_window('http://127.0.0.1:8020/', finder=lambda: None, browser_open=opened.append))
        self.assertEqual(opened, ['http://127.0.0.1:8020/'], 'ohne Edge/Chrome öffnet der Standardbrowser die Seite')

        class Closed:
            ended = threading.Event()

            def handed_over(self):
                return False
        Closed.ended.set()
        quit_called = threading.Event()
        testfenster.follow(Closed(), quit_called.set)
        self.assertTrue(quit_called.wait(5), 'das Schließen des Fensters beendet die Testseite')


class HelpPackageDialogTests(unittest.TestCase):
    def test_without_a_console_the_result_is_a_dialog(self):
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / 'EEG-Framework-Hilfepaket_2026-11-25_15-00.zip'
            package.write_bytes(b'PK')
            shown = []
            with mock.patch.object(hilfepaket, 'build', lambda target=None: package), \
                    mock.patch.object(hilfepaket.sys, 'stdout', None):
                self.assertEqual(hilfepaket.main(['still'], show=lambda text, error: shown.append((text, error))), 0)
            self.assertEqual(len(shown), 1)
            self.assertIn(str(package), shown[0][0])
            self.assertFalse(shown[0][1])
            with mock.patch.object(hilfepaket, 'build', side_effect=OSError('voll')), \
                    mock.patch.object(hilfepaket.sys, 'stdout', None):
                self.assertEqual(hilfepaket.main(['still'], show=lambda text, error: shown.append((text, error))), 1)
            self.assertTrue(shown[1][1] and 'voll' in shown[1][0])


class SymbolTests(unittest.TestCase):
    def test_the_one_symbol_starts_the_app_window_without_a_batch_file_when_pythonw_is_there(self):
        with tempfile.TemporaryDirectory() as folder:
            python = Path(folder) / 'python.exe'
            (Path(folder) / 'pythonw.exe').write_text('')
            setup = FakeSetup(Path(folder) / 'projekt')
            setup.python = str(python)
            symbols = setup.shortcut_list()
        self.assertEqual(len(symbols), 1, 'ein Symbol statt drei')
        name, target, files, icon, _ = symbols[0]
        self.assertEqual(name, 'EEG Framework')
        self.assertTrue(target.endswith('pythonw.exe') and files == (einrichten.APP_WINDOW,))
        self.assertTrue((ROOT / einrichten.APP_WINDOW).is_file() and (ROOT / einrichten.SETUP_WINDOW).is_file())
        without = FakeSetup(Path(tempfile.gettempdir()) / 'eeg-ohne-pythonw')
        self.assertEqual([(t, f) for _, t, f, *_ in without.shortcut_list()], [('tools/fenster.bat', ())])

    def test_the_symbol_points_to_the_same_python_whether_setup_or_the_test_runner_asks(self):
        with tempfile.TemporaryDirectory() as folder:
            base, venv = Path(folder) / 'Python313', Path(folder) / 'projekt' / 'backend' / 'venv' / 'Scripts'
            for place in (base, venv):
                place.mkdir(parents=True)
                (place / 'python.exe').write_text('')
                (place / 'pythonw.exe').write_text('')
            targets = []
            for running in (base / 'python.exe', venv / 'python.exe'):
                with mock.patch.object(einrichten.sys, 'executable', str(running)), \
                        mock.patch.object(einrichten.sys, 'base_prefix', str(base)):
                    setup = FakeSetup(Path(folder) / 'projekt')
                    setup.python = str(running)
                    targets.append(setup.shortcut_list()[0][1])
        self.assertEqual(targets, [str(base / 'pythonw.exe')] * 2,
                         'die Prüfung über test.bat (Python der venv) darf das Symbol der Einrichtung nicht als fehlend melden')

    def test_the_symbol_opens_the_setup_first_when_it_is_not_complete(self):
        started = []
        with mock.patch.object(fenster.rt, 'installation', lambda *a, **k: False), \
                mock.patch.object(fenster.paket, 'hold_running_mark', lambda: None), \
                mock.patch.object(fenster, 'setup_missing', lambda: True), \
                mock.patch.object(fenster, 'open_setup', lambda: started.append('setup') or 0), \
                mock.patch.object(fenster, 'run', lambda *a, **k: started.append('app') or 0):
            self.assertEqual(fenster.main([]), 0)
        self.assertEqual(started, ['setup'])
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(einrichten.quick_missing(folder), ['backend', 'engine', 'frontend'])

    def test_setup_bat_hands_over_to_the_window_and_keeps_the_console_way(self):
        text = (ROOT / 'setup.bat').read_text(encoding='utf-8')
        self.assertIn('%PY% tools\\einrichtfenster.py fenster-starten >nul 2>nul\nif "%ERRORLEVEL%"=="0" exit /b 0\n', text)
        self.assertNotIn('for /f', text, 'die Konsole liest einen Pfad mit Umlaut falsch, sie darf ihn nie weiterreichen')
        self.assertIn('%PY% tools\\einrichten.py %*', text, 'mit Wörtern (pruefen, ja) bleibt die Einrichtung in der Konsole')

    def test_the_help_package_of_the_project_folder_ends_with_a_dialog_too(self):
        text = (ROOT / 'tools' / 'hilfepaket.bat').read_text(encoding='utf-8')
        self.assertIn('start "" "%PYW%" tools\\hilfepaket.py', text)
        self.assertIn('set "PYW=backend\\venv\\Scripts\\pythonw.exe"', text)
        self.assertIn('set "PYW=python\\pythonw.exe"', text)
        self.assertLess(text.index('if not "%~1"=="" goto :console'), text.index('start "" "%PYW%"'),
                        'mit Wörtern (nach=...) bleibt die Konsole')
        self.assertIn('"%PY%" tools\\hilfepaket.py %*', text)

    def test_the_start_menu_and_the_installer_build_open_no_lasting_black_window(self):
        script = installer_bauen.script_text()
        icons = script.split('[Icons]', 1)[1].split('[Run]', 1)[0]
        self.assertNotIn('.bat"', icons, 'ein Eintrag im Startmenü startet noch eine .bat-Datei (schwarzes Fenster)')
        self.assertIn('tools\\fenster.py"" netz"', icons)
        self.assertIn('tools\\hilfepaket.py"""', icons)
        build = (ROOT / 'tools' / 'installer_bauen.bat').read_text(encoding='utf-8')
        self.assertIn('if "%RESULT%"=="0" (', build)
        self.assertLess(build.index('if "%RESULT%"=="0" ('), build.index('pause\nexit /b %RESULT%'))


class FakeRun:

    def __init__(self, code=0, crash=False):
        self.code, self.crash = code, crash
        self.root = Path(tempfile.mkdtemp(prefix='eeg-einrichtfenster-'))
        self.log = self.root / 'test-results' / 'einrichtung.log'

    def __call__(self, out, ask, echo, notify):
        self.out, self.ask, self.echo, self.notify = out, ask, echo, notify
        return self

    def execute(self):
        if self.crash:
            raise RuntimeError('kaputt')
        steps = [einrichten.Step('python', 'Python', lambda: True), einrichten.Step('node', 'Node.js', lambda: False)]
        steps[0].status = einrichten.OK
        steps[1].status = einrichten.RUNNING
        self.notify(steps)
        self.echo('npm install ...')
        self.answer = self.ask('Node.js jetzt automatisch installieren?')
        steps[1].status = einrichten.OK if self.answer else einrichten.FAILED
        return self.code, steps


class SetupWindowTests(unittest.TestCase):
    def start(self, run):
        window = einrichtfenster.SetupWindow(run=einrichtfenster.SetupRun(make_setup=run), port=0,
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
        self.assertEqual([step['status'] for step in state['steps']], ['OK', 'LAEUFT'])
        self.assertIn('npm install ...', state['lines'])
        question = state['question']
        self.assertEqual(self.ask(window, 'POST', '/api/answer', {'id': question['id'], 'yes': 'ja'})[0], 400)
        self.assertFalse(self.ask(window, 'POST', '/api/answer', {'id': question['id'] + 1, 'yes': True})[1]['taken'])
        self.assertTrue(self.ask(window, 'POST', '/api/answer', {'id': question['id'], 'yes': True})[1]['taken'])
        self.assertTrue(wait_until(lambda: self.ask(window, 'GET', '/api/state')[1]['state'] == 'fertig'))
        self.assertTrue(fake.answer)
        self.assertEqual(self.ask(window, 'POST', '/api/start-app', {})[1], {'started': True})
        self.assertEqual(self.launched, [fake.root])

    def test_nobody_else_talks_to_the_window(self):
        window = self.start(FakeRun())
        self.assertEqual(self.ask(window, 'GET', '/')[0], 200)
        self.assertIn(window.key, self.ask(window, 'GET', '/')[1])
        self.assertEqual(self.ask(window, 'GET', '/api/state', key=False)[0], 403)
        self.assertEqual(self.ask(window, 'GET', '/api/state', host='evil.example')[0], 403)
        self.assertEqual(self.ask(window, 'GET', '/api/ping', key=False)[1], {'app': einrichtfenster.APP_NAME})

    def test_a_restart_and_a_crash_are_said_on_the_page(self):
        for fake, expected in ((FakeRun(code=3), 'neustart'), (FakeRun(crash=True), 'fehler')):
            run = einrichtfenster.SetupRun(make_setup=fake)
            run.start()
            if not fake.crash:
                self.assertTrue(wait_until(lambda: run.snapshot()['question']))
                run.give_answer(run.snapshot()['question']['id'], False)
            self.assertTrue(wait_until(lambda: run.snapshot()['state'] != 'laeuft'))
            self.assertEqual(run.snapshot()['state'], expected)
        self.assertTrue(any('kaputt' in line for line in run.snapshot()['lines']))

    def test_the_app_starts_outside_the_window(self):
        with tempfile.TemporaryDirectory() as folder:
            started = []
            self.assertTrue(einrichtfenster.start_app(folder, popen=lambda command, **k: started.append((command, k))))
        command, options = started[0]
        self.assertEqual(Path(command[1]).name, 'fenster.py')
        if einrichtfenster.rt.WINDOWS:
            self.assertEqual(options['creationflags'], einrichtfenster.BREAKAWAY)

    def test_the_setup_window_speaks_the_language_of_windows_and_can_start_the_app_by_itself(self):
        window = einrichtfenster.SetupWindow(run=einrichtfenster.SetupRun(), port=0, start_after=True)
        try:
            with mock.patch.object(einrichtfenster.paket, 'german', lambda env=None: False):
                page = window.page()
            self.assertIn("const LANG = 'en' === 'en'", page)
            self.assertIn('const START_AFTER = true', page)
        finally:
            window.server.server_close()

    def test_setup_bat_gets_the_window_also_when_the_user_name_has_an_umlaut_and_stays_in_the_console_without_one(self):
        started = []
        with tempfile.TemporaryDirectory(prefix='Jörg_Łukasz_') as folder, \
                mock.patch.object(einrichtfenster.sys, 'executable', str(Path(folder) / 'python.exe')), \
                mock.patch.object(einrichtfenster.rt, 'WINDOWS', True), \
                mock.patch.object(fenster.subprocess, 'Popen', lambda command, **k: started.append(command)):
            pythonw = Path(folder) / 'pythonw.exe'
            pythonw.write_text('')
            for browser, code, commands in ((None, 1, []), ('edge', 0, [[str(pythonw), str(ROOT / 'tools' / 'einrichtfenster.py')]])):
                with mock.patch.object(fenster, 'find_browser', lambda found=browser: found):
                    self.assertEqual((einrichtfenster.main(['fenster-starten']), started), (code, commands))


if __name__ == '__main__':
    unittest.main()
