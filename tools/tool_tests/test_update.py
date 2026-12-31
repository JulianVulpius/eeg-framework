import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from .helpers import ROOT, make_files
import app_window            # noqa: E402
import support_package         # noqa: E402
import build_installer    # noqa: E402
import installed_app              # noqa: E402
import run_tests          # noqa: E402
import launch            # noqa: E402


class UpdateTests(unittest.TestCase):

    def launcher(self, data, steps, said, version='0.24.0', on_step=None):
        env = {name: value for name, value in os.environ.items() if not name.startswith('EEG_')}
        env['EEG_DATA_DIR'] = str(data)
        patch = mock.patch.object(installed_app, 'program_version', lambda root=None: version)
        patch.start()
        self.addCleanup(patch.stop)
        return launch.Launcher('installed', parts=[], prepare=steps, out=said.append, logs=Path(data) / 'logs', env=env,
                                on_step=on_step)

    def test_versions_are_compared_as_numbers_and_never_block_without_reason(self):
        self.assertEqual(installed_app.version_key('0.24.1'), (0, 24, 1, 0))
        self.assertEqual(installed_app.version_key('0.24'), installed_app.version_key('0.24.0'))
        self.assertLess(installed_app.version_key('0.24.9'), installed_app.version_key('0.24.10'), 'as numbers, not as text')
        for nonsense in ('', None, 'new', '1.x', '1.2.3.4.5', '-1.0'):
            self.assertIsNone(installed_app.version_key(nonsense), nonsense)
        state = installed_app.version_state
        self.assertEqual(state('0.24.0', '', False), 'new', 'without a database there is nothing to protect')
        self.assertEqual(state('0.24.0', '99.0.0', False), 'new')
        self.assertEqual(state('0.24.0', '0.24.0', True), 'same')
        self.assertEqual(state('0.24.0', '0.23.0', True), 'update')
        self.assertEqual(state('0.24.0', '', True), 'update', 'data without a note comes from an older copy')
        self.assertEqual(state('0.24.0', 'broken', True), 'update')
        self.assertEqual(state('0.24.0', '0.24.1', True), 'older')
        self.assertEqual(state('0.9.0', '0.10.0', True), 'older')
        self.assertEqual(state('', '99.0.0', True), 'same', 'an unreadable own version locks nobody out')
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / 'new' / 'Daten'
            self.assertEqual(installed_app.data_version(data), '')
            self.assertTrue(installed_app.write_data_version(data, '0.24.0'))
            self.assertEqual(installed_app.data_version(data), '0.24.0')
            (data / installed_app.VERSION_NOTE).write_text('no json', encoding='utf-8')
            self.assertEqual(installed_app.data_version(data), '')
        self.assertEqual(installed_app.program_version(ROOT).count('.'), 2)

    def test_a_program_older_than_its_data_does_not_start_and_changes_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / 'Daten'
            data.mkdir()
            (data / 'db.sqlite3').write_bytes(b'database of the newer version')
            installed_app.write_data_version(data, '0.25.0')
            marker, said, seen = Path(folder) / 'lief', [], []
            steps = [('Bring the database up to date', [sys.executable, '-c', f'open(r"{marker}", "w").close()'], folder, True)]
            launcher = self.launcher(data, steps, said, on_step=lambda *step: seen.append(step))
            self.assertFalse(launcher.prepare_all(), 'an older program must not start on newer data')
            self.assertFalse(marker.exists(), 'the database was touched all the same')
            self.assertEqual(installed_app.data_version(data), '0.25.0')
            self.assertEqual((data / 'db.sqlite3').read_bytes(), b'database of the newer version')
            text = '\n'.join(said)
            self.assertIn('0.25.0', text)
            self.assertIn('0.24.0', text)
            self.assertIn('installieren', text)
            self.assertEqual(seen[-1][:2], (launch.VERSION_STEP, 'failed'), 'the start page shows the reason')
            for title in (launch.VERSION_STEP, launch.UPDATE_BACKUP_STEP):
                self.assertNotEqual(launch.GERMAN.get(title, title), title, 'the start page needs the step in German')
            status = app_window.Status(['Backup (if one is due)', 'Bring the database up to date', 'Backend'])
            status.step(launch.UPDATE_BACKUP_STEP, 'running')
            self.assertEqual([step['title'] for step in status.steps][0], launch.UPDATE_BACKUP_STEP)
            status.step(launch.UPDATE_BACKUP_STEP, 'ok')
            status.step('Backup (if one is due)', 'ok')
            status.step('Step in between', 'running')
            self.assertEqual([step['title'] for step in status.steps],
                             [launch.UPDATE_BACKUP_STEP, 'Backup (if one is due)', 'Step in between',
                              'Bring the database up to date', 'Backend'])
            self.assertIn('0.25.0', ' '.join(seen[-1][2]))
            installed_app.write_data_version(data, '0.24.0')
            self.assertTrue(self.launcher(data, steps, said).prepare_all())
            self.assertTrue(marker.exists())

    def test_an_update_backs_up_the_database_before_anything_changes_it(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / 'Daten'
            data.mkdir()
            (data / 'db.sqlite3').write_bytes(b'x')
            installed_app.write_data_version(data, '0.23.0')
            ran, answers = [], {}

            def fake_run(command, cwd, env, log, timeout, echo=False, popen=None):
                self.assertGreaterEqual(timeout, 5 * 3600, 'large data takes hours')
                ran.append([str(part) for part in command])
                return answers.get(len(ran), (0, []))
            steps = [('Bring the database up to date', ['python', 'manage.py', 'migrate'], folder, True)]
            with mock.patch.object(run_tests, 'run_command', fake_run):
                answers[1] = (1, ['Not enough room'])
                said = []
                self.assertFalse(self.launcher(data, steps, said).prepare_all())
                self.assertEqual(len(ran), 1, 'without a backup the database must not be changed')
                self.assertEqual(ran[0][1:], ['manage.py', 'backup_data', '--before-update', '0.23.0'])
                self.assertEqual(installed_app.data_version(data), '0.23.0')
                self.assertIn('Backup before the update', '\n'.join(said))
                ran.clear()
                answers.clear()
                self.assertTrue(self.launcher(data, steps, []).prepare_all())
                self.assertEqual([command[2] for command in ran], ['backup_data', 'migrate'], 'first back up, then change')
                self.assertEqual(installed_app.data_version(data), '0.24.0')
                ran.clear()
                self.assertTrue(self.launcher(data, steps, []).prepare_all())
                self.assertEqual([command[2] for command in ran], ['migrate'])
                (data / installed_app.VERSION_NOTE).unlink()
                ran.clear()
                self.assertTrue(self.launcher(data, steps, []).prepare_all())
                self.assertEqual(ran[0][2:], ['backup_data', '--before-update', 'unknown'])
                fresh = Path(folder) / 'Neu'
                ran.clear()
                self.assertTrue(self.launcher(fresh, steps, []).prepare_all())
                self.assertEqual([command[2] for command in ran], ['migrate'])
                self.assertEqual(installed_app.data_version(fresh), '0.24.0')
                project = launch.Launcher('local', parts=[], prepare=steps, out=[].append, logs=Path(folder) / 'logs',
                                           env={name: value for name, value in os.environ.items() if not name.startswith('EEG_')})
                ran.clear()
                self.assertEqual(project.version_check()[0], 'project')
                self.assertTrue(project.prepare_all())
                self.assertEqual([command[2] for command in ran], ['migrate'])

    def test_the_help_package_never_holds_data_keys_or_addresses(self):
        with tempfile.TemporaryDirectory() as folder:
            root, data, out = Path(folder) / 'Programm', Path(folder) / 'EEG Daten', Path(folder) / 'Ziel'
            make_files(root, ['backend/manage.py', 'installation.json'])
            (root / 'VERSION').write_text('0.24.0\n', encoding='utf-8')
            (root / 'installation.json').write_text(json.dumps({'data_dir': str(data)}), encoding='utf-8')
            make_files(root, ['backend/.env'], 'EEG_EMAIL_PASSWORD=project-secret-4711\n')
            make_files(data, ['.env'], 'EEG_EMAIL_HOST=mail.uni.example\nEEG_EMAIL_PASSWORD=data-secret-0815\n# KOMMENTAR=x\n')
            make_files(data, ['.secret_key'], 'key-of-the-installation-123')
            make_files(data, ['db.sqlite3', 'media/foto.png', 'backups/eeg_backup_2026-11-17_08-00-00.zip',
                              'outbox/mail.eml', 'lsl_recordings/a.xdf'], 'ANSWER-OF-P-007')
            installed_app.write_data_version(data, '0.24.0')
            make_files(data, ['logs/backend.log'],
                       'Login anna.meier@uni.example ok\nPOST /api/auth/login/ password=hunter2secret\n'
                       'sessionid=0123456789abcdef0123456789abcdef\nTraceback: ValueError in views/session.py\n')
            make_files(data, ['logs/start.log'], 'x' * 500_000 + '\nlast line of the start\n')
            make_files(data, ['logs/db.sqlite3', 'logs/geheim.env'], 'ANSWER-OF-P-007')
            env = {'USERPROFILE': str(Path(folder) / 'Benutzer'), 'HOME': str(Path(folder) / 'Benutzer')}
            said = []
            path = support_package.build(root, env, target=out, out=said.append, with_programs=False,
                                    now=__import__('datetime').datetime(2026, 11, 17, 9, 5))
            self.assertEqual(path.name, 'EEG-Framework-Help-Package_2026-11-17_09-05.zip')
            with zipfile.ZipFile(path) as archive:
                names = archive.namelist()
                everything = '\n'.join(archive.read(name).decode('utf-8', errors='replace') for name in names)
                start = archive.read('logs/start.log').decode('utf-8')
            self.assertEqual(sorted(names), ['LIESMICH.txt', 'logs/backend.log', 'logs/start.log', 'overview.txt'])
            for secret in ('project-secret-4711', 'data-secret-0815', 'key-of-the-installation-123', 'ANSWER-OF-P-007',
                           'anna.meier@uni.example', 'hunter2secret', '0123456789abcdef0123456789abcdef', 'mail.uni.example'):
                self.assertNotIn(secret, everything, 'this does not belong into a package that is sent by e-mail')
            self.assertIn('Version of the program:   0.24.0', everything)
            self.assertIn('Installed copy:           yes', everything)
            self.assertIn(str(data), everything)
            self.assertIn('EEG_EMAIL_HOST, EEG_EMAIL_PASSWORD', everything)
            self.assertNotIn('KOMMENTAR', everything)
            self.assertIn('<E-Mail>', everything)
            self.assertIn('password=<...>', everything)
            self.assertIn('ValueError in views/session.py', everything)
            self.assertIn('last line of the start', start)
            self.assertLess(len(start), support_package.LOG_LIMIT + 200, 'only the end of long logs')
            self.assertIn('the beginning is missing', start)
            self.assertIn('NICHT drin', everything)
        text = support_package.clean('eeg_backup_auto_2026-11-15_08-00-00.zip test_a_program_older_than_its_data_does_not_start '
                                'token: abc 9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08')
        self.assertEqual(text, 'eeg_backup_auto_2026-11-15_08-00-00.zip test_a_program_older_than_its_data_does_not_start '
                               'token: <...> <...>')
        for name in ('db.sqlite3', '.env', '.env.local', '.secret_key', 'x.sqlite3-wal', 'aufnahme.xdf', 'mail.eml', 'a.zip'):
            self.assertFalse(support_package.allowed(name), name)
        self.assertTrue(support_package.allowed('backend.log'))

    def test_the_help_package_hides_passwords_and_rows_however_a_log_writes_them(self):
        hidden = {
            "{'password': 'Geheim 1!'}": "{'password': <...>}",
            '"password": "Geheim 1!"': '"password": <...>',
            'EEG_DB_PASSWORD=Geheim1!': 'EEG_DB_PASSWORD=<...>',
            'SECRET_KEY = "Geheim1!"': 'SECRET_KEY = <...>',
            'Authorization: Bearer Geheim.1': 'Authorization: <...>',
            'postgresql://eeg:Geheim1!@192.168.1.5:5432/eeg': 'postgresql://eeg:<...>@192.168.1.5:5432/eeg',
            'DETAIL:  Failing row contains (7, P-007, Anna,\nBecker, 1.5).\n\nThe above': 'DETAIL: <...>\n\nThe above',
            'DETAIL:  Key (identifier)=(P-007) already exists.': 'DETAIL: <...>',
        }
        for text, wanted in hidden.items():
            self.assertEqual(support_package.clean(text), wanted)
        for harmless in ('FATAL:  password authentication failed for user "eeg"', 'PasswordChangeRequired: Please change it',
                         'http://127.0.0.1:8000/api/sessions/4/'):
            self.assertEqual(support_package.clean(harmless), harmless)

    def test_the_installed_copy_offers_lab_network_and_help_package_in_the_start_menu(self):
        script = build_installer.script_text()
        self.assertIn(r'Name: "{group}\{cm:LabNetwork}"; Filename: "{app}\python\pythonw.exe"; '
                      r'Parameters: "-E -s ""{app}\tools\app_window.py"" lan"', script)
        self.assertIn(r'Name: "{group}\{cm:HelpPackage}"; Filename: "{app}\python\pythonw.exe"; '
                      r'Parameters: "-E -s ""{app}\tools\support_package.py"""', script)
        for message in ('LabNetwork', 'HelpPackage'):
            for language in ('de', 'en'):
                self.assertIn(f'{language}.{message}=', script)
        for name in ('support_package.py', 'support_package.bat', 'installed_app.py', 'launch.bat'):
            self.assertIn(name, build_installer.TOOLS, f'{name} is missing in the package')
            self.assertTrue(build_installer.wanted(f'tools/{name}'))
        self.assertFalse(build_installer.wanted('version.json'), 'the note about the version belongs to the data')
        for name in ('launch.bat', 'support_package.bat'):
            text = (ROOT / 'tools' / name).read_text(encoding='utf-8')
            self.assertIn('python\\python.exe', text, name)
        self.assertIn('python\\python.exe -E -s tools\\launch.py %*', (ROOT / 'tools' / 'launch.bat').read_text(encoding='utf-8'))
