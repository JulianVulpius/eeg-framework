import tempfile
import unittest
import unittest.mock
from pathlib import Path

from .helpers import ROOT, FakeSetup
import project_setup         # noqa: E402
import installed_app              # noqa: E402


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name) / 'eeg'
        german = unittest.mock.patch.object(installed_app, 'german', lambda *args, **kwargs: True)
        german.start()
        self.addCleanup(german.stop)

    def test_a_fresh_folder_is_set_up_completely_and_in_order(self):
        setup = FakeSetup(self.root)
        code, steps = setup.execute()
        self.assertEqual(code, 0, '\n'.join(setup.said))
        self.assertEqual([step.status for step in steps], [project_setup.OK] * len(steps))
        order = [next(i for i, text in enumerate(setup.commands) if word in text) for word in
                 ('-m venv', 'pip install', 'migrate --no-input', 'npm install', 'playwright install chromium', 'powershell')]
        self.assertEqual(order, sorted(order), f'the order of the setup is wrong: {setup.commands}')
        self.assertEqual(sum('-m venv' in text for text in setup.commands), 2, 'backend and engine need one environment each')
        self.assertEqual(sum('pip install' in text for text in setup.commands), 2)
        self.assertEqual(len(setup.links), 1, 'one icon on the desktop')

        setup.commands.clear()
        code, _ = setup.execute()
        self.assertEqual((code, setup.commands), (0, []), 'a second run must not install anything more')

    def test_checking_changes_nothing(self):
        setup = FakeSetup(self.root)
        code, steps = setup.execute(check_only=True)
        self.assertEqual(setup.commands, [], '"setup.bat check" must not run anything')
        self.assertEqual(code, 1)
        self.assertIn(project_setup.MISSING, [step.status for step in steps])
        self.assertTrue(any('setup.bat doppelklicken' in line for line in setup.said))

    def test_new_migrations_of_an_update_are_only_a_hint_when_checking(self):
        setup = FakeSetup(self.root, older_database=True)
        setup.execute()
        setup.migrated = False
        setup.commands.clear()
        code, steps = setup.execute(check_only=True)
        database = {step.key: step for step in steps}['database']
        self.assertEqual((code, database.status), (0, project_setup.NOTE), '\n'.join(setup.said))
        self.assertIn('beim nächsten Start', database.detail)
        self.assertTrue(any('Hinweis: Datenbank' in line for line in setup.said))
        self.assertEqual(setup.commands, [], '"check" changes nothing')

        fresh = FakeSetup(self.root / 'new')
        fresh.execute()
        fresh.migrated = False
        code, steps = fresh.execute(check_only=True)
        self.assertEqual((code, {step.key: step.status for step in steps}['database']), (1, project_setup.MISSING))

        setup.commands.clear()
        code, _ = setup.execute()
        self.assertEqual(code, 0)
        self.assertTrue(any('migrate --no-input' in text for text in setup.commands))

    def test_changed_requirements_are_installed_again(self):
        setup = FakeSetup(self.root)
        setup.execute()
        (setup.backend / 'requirements.txt').write_text('Django==6.0.4\n')
        (setup.frontend / 'package.json').write_text('{"name": "new"}')
        code, steps = setup.execute(check_only=True)
        missing = [step.key for step in steps if step.status != project_setup.OK]
        self.assertEqual((code, missing), (1, ['backend-packages', 'database', 'frontend-packages', 'test-browser']),
                         'a changed requirements.txt / package.json has to be noticed (what depends on it waits)')
        setup.commands.clear()
        code, _ = setup.execute()
        self.assertEqual(code, 0)
        self.assertEqual([('pip install' in text) or ('npm install' in text) for text in setup.commands], [True, True],
                         f'install only the affected packages again: {setup.commands}')

    def test_a_failed_step_stops_only_what_depends_on_it(self):
        setup = FakeSetup(self.root, fail=('pip install',))
        code, steps = setup.execute()
        status = {step.key: step.status for step in steps}
        self.assertEqual(code, 1)
        self.assertEqual(status['backend-packages'], project_setup.FAILED)
        self.assertEqual(status['database'], project_setup.WAITING, 'without packages the database cannot be created')
        self.assertEqual(status['frontend-packages'], project_setup.OK, 'the web app does not depend on the backend')
        self.assertFalse(any('migrate' in text for text in setup.commands))

    def test_a_missing_test_browser_is_only_a_hint(self):
        setup = FakeSetup(self.root, fail=('playwright install',))
        code, steps = setup.execute()
        self.assertEqual(code, 0, 'the app runs without the test browser, too')
        self.assertEqual({step.key: step.status for step in steps}['test-browser'], project_setup.NOTE)

    def test_node_version_rule(self):
        for version, good in [('v20.19.0', True), ('v22.12.0', True), ('v24.1.0', True), ('22.14.0', True),
                              ('v20.18.1', False), ('v21.7.3', False), ('v22.11.0', False), ('v18.20.4', False),
                              ('', False), (None, False), ('unbekannt', False)]:
            self.assertEqual(project_setup.node_version_ok(version), good, version)

    def test_missing_node_is_explained_or_installed_after_a_question(self):
        setup = FakeSetup(self.root, programs=())
        code, steps = setup.execute()
        status = {step.key: step for step in steps}
        self.assertEqual(code, 1)
        self.assertIn('nodejs.org', status['node'].detail)
        self.assertEqual(status['frontend-packages'].status, project_setup.WAITING)
        self.assertFalse(any('winget' in text for text in setup.commands))

        declined = FakeSetup(self.root / 'b', programs=('winget',), answer=False)
        declined.execute()
        self.assertFalse(any('winget' in text for text in declined.commands), 'nothing is installed without consent')

        agreed = FakeSetup(self.root / 'c', programs=('winget',), answer=True)
        code, _ = agreed.execute()
        self.assertTrue(any('winget install -e --id OpenJS.NodeJS.LTS' in text for text in agreed.commands))
        self.assertEqual(code, 3, 'after the installation setup.bat has to run once more in a new window')
        self.assertTrue(any('noch einmal doppelklicken' in line for line in agreed.said))

    def test_symbols_point_into_this_folder_and_paths_never_enter_the_script(self):
        setup = FakeSetup(self.root)
        setup.execute()
        for env, (name, target, files, icon, _) in zip(setup.link_envs, setup.shortcut_list()):
            self.assertEqual(env['EEG_LNK_NAME'], name)
            self.assertEqual(Path(env['EEG_LNK_TARGET']), Path(setup.target_path(target)))
            self.assertEqual(env['EEG_LNK_ARGS'], ' '.join(f'"{setup.root / file}"' for file in files),
                             'files for the program are in quotation marks (folders with spaces)')
            self.assertEqual(Path(env['EEG_LNK_ICON']), setup.root / icon)
            self.assertEqual(Path(env['EEG_LNK_FOLDER']), setup.root)
        scripts = [text for text in setup.commands if 'powershell' in text]
        self.assertTrue(all(str(setup.root) not in text for text in scripts),
                        'paths belong into environment variables: otherwise a folder name with \' or $ would change the '
                        'script')
        without = FakeSetup(self.root / 'without', shortcuts=False)
        without.execute()
        self.assertEqual(without.links, {}, '"setup.bat no-icons" creates no icons')

    def test_what_the_symbol_starts_exists(self):
        for name, target, files, icon, _ in project_setup.Setup(root=ROOT, windows=True).shortcut_list():
            started = files or (target,)
            for file in started:
                self.assertTrue((ROOT / file).is_file() or Path(file).is_file(), f'icon "{name}" starts {file} - the file is '
                                                                                 'missing')
            self.assertEqual((ROOT / icon).read_bytes()[:4], b'\x00\x00\x01\x00', f'{icon} is no icon file (.ico)')
        self.assertTrue((ROOT / project_setup.APP_WINDOW).is_file())
        setup_bat = (ROOT / 'setup.bat').read_text(encoding='utf-8')
        self.assertIn('tools\\project_setup.py', setup_bat, 'setup.bat no longer calls the full setup')

    def test_the_tools_speak_the_language_of_windows(self):
        with unittest.mock.patch.object(installed_app, 'german', lambda env=None: False):
            setup = FakeSetup(self.root)
            titles = [step.title for step in setup.steps()]
            self.assertIn('Backend: its own Python environment', titles)
            self.assertEqual(setup.shortcut_list()[0][0], 'EEG Framework')
            self.assertEqual(project_setup.word(project_setup.MISSING), 'MISSING')
        with unittest.mock.patch.object(installed_app, 'german', lambda env=None: True):
            self.assertEqual(FakeSetup(self.root / 'de').shortcut_list()[0][0], 'EEG Framework')

    def test_the_symbol_is_called_eeg_framework_and_leaves_an_installed_program_alone(self):
        setup = FakeSetup(self.root)
        installed = r'C:\Users\x\AppData\Local\Programs\EEG Framework\python\pythonw.exe'
        setup.links['EEG Framework'] = (installed, r'-E -s "C:\Users\x\AppData\Local\Programs\EEG Framework\tools\app_window.py"')
        self.assertEqual(setup.shortcut_list()[0][0], 'EEG Framework (Projektordner)')
        setup.execute()
        self.assertEqual(setup.links['EEG Framework'][0], installed, 'the icon of the installed program stays')
        self.assertIn('EEG Framework (Projektordner)', setup.links)
        self.assertEqual(FakeSetup(self.root / 'empty').shortcut_list()[0][0], 'EEG Framework')
        self.assertEqual(project_setup.APP_ICON, 'tools/icons/app.ico', 'the desktop icon shows the logo of the app')

    def test_an_old_symbol_with_another_icon_or_name_is_replaced(self):
        setup = FakeSetup(self.root)
        name, target, files, icon, _ = setup.shortcut_list()[0]
        setup.links['EEG Framework (Entwicklerkopie)'] = (setup.target_path(target), setup.shortcut_arguments(files),
                                                         str(self.root / 'tools' / 'icons' / 'starten.ico') + ',0')
        self.assertFalse(setup.shortcuts_done())
        setup.links[name] = (setup.target_path(target), setup.shortcut_arguments(files),
                             str(self.root / 'tools' / 'icons' / 'starten.ico') + ',0')
        del setup.links['EEG Framework (Entwicklerkopie)']
        self.assertFalse(setup.shortcuts_done(), 'an icon with the old picture is renewed')
        setup.links[name] = (setup.target_path(target), setup.shortcut_arguments(files), str(self.root / icon) + ',0')
        self.assertTrue(setup.shortcuts_done())
