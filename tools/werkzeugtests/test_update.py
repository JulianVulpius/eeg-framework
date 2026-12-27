import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from .hilfen import ROOT, make_files
import fenster            # noqa: E402
import hilfepaket         # noqa: E402
import installer_bauen    # noqa: E402
import paket              # noqa: E402
import run_tests          # noqa: E402
import starten            # noqa: E402


class UpdateTests(unittest.TestCase):

    def launcher(self, data, steps, said, version='0.24.0', on_step=None):
        env = {name: value for name, value in os.environ.items() if not name.startswith('EEG_')}
        env['EEG_DATA_DIR'] = str(data)
        patch = mock.patch.object(paket, 'program_version', lambda root=None: version)
        patch.start()
        self.addCleanup(patch.stop)
        return starten.Launcher('paket', parts=[], prepare=steps, out=said.append, logs=Path(data) / 'logs', env=env,
                                on_step=on_step)

    def test_versions_are_compared_as_numbers_and_never_block_without_reason(self):
        self.assertEqual(paket.version_key('0.24.1'), (0, 24, 1, 0))
        self.assertEqual(paket.version_key('0.24'), paket.version_key('0.24.0'))
        self.assertLess(paket.version_key('0.24.9'), paket.version_key('0.24.10'), 'als Zahlen, nicht als Text')
        for nonsense in ('', None, 'neu', '1.x', '1.2.3.4.5', '-1.0'):
            self.assertIsNone(paket.version_key(nonsense), nonsense)
        state = paket.version_state
        self.assertEqual(state('0.24.0', '', False), 'neu', 'ohne Datenbank gibt es nichts zu schützen')
        self.assertEqual(state('0.24.0', '99.0.0', False), 'neu')
        self.assertEqual(state('0.24.0', '0.24.0', True), 'gleich')
        self.assertEqual(state('0.24.0', '0.23.0', True), 'update')
        self.assertEqual(state('0.24.0', '', True), 'update', 'Daten ohne Notiz stammen von einer älteren Fassung')
        self.assertEqual(state('0.24.0', 'kaputt', True), 'update')
        self.assertEqual(state('0.24.0', '0.24.1', True), 'aelter')
        self.assertEqual(state('0.9.0', '0.10.0', True), 'aelter')
        self.assertEqual(state('', '99.0.0', True), 'gleich', 'eine unlesbare eigene Version sperrt niemanden aus')
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / 'neu' / 'Daten'
            self.assertEqual(paket.data_version(data), '')
            self.assertTrue(paket.write_data_version(data, '0.24.0'))
            self.assertEqual(paket.data_version(data), '0.24.0')
            (data / paket.VERSION_NOTE).write_text('kein json', encoding='utf-8')
            self.assertEqual(paket.data_version(data), '')
        self.assertEqual(paket.program_version(ROOT).count('.'), 2)

    def test_a_program_older_than_its_data_does_not_start_and_changes_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / 'Daten'
            data.mkdir()
            (data / 'db.sqlite3').write_bytes(b'Datenbank der neueren Version')
            paket.write_data_version(data, '0.25.0')
            marker, said, seen = Path(folder) / 'lief', [], []
            steps = [('Datenbank auf Stand bringen', [sys.executable, '-c', f'open(r"{marker}", "w").close()'], folder, True)]
            launcher = self.launcher(data, steps, said, on_step=lambda *step: seen.append(step))
            self.assertFalse(launcher.prepare_all(), 'ein älteres Programm darf auf neueren Daten nicht starten')
            self.assertFalse(marker.exists(), 'die Datenbank wurde trotzdem angefasst')
            self.assertEqual(paket.data_version(data), '0.25.0')
            self.assertEqual((data / 'db.sqlite3').read_bytes(), b'Datenbank der neueren Version')
            text = '\n'.join(said)
            self.assertIn('0.25.0', text)
            self.assertIn('0.24.0', text)
            self.assertIn('installieren', text)
            self.assertEqual(seen[-1][:2], (starten.VERSION_STEP, 'fehler'), 'die Startseite zeigt den Grund')
            for title in (starten.VERSION_STEP, starten.UPDATE_BACKUP_STEP):
                self.assertNotEqual(starten.ENGLISH.get(title, title), title, 'die Startseite braucht den Schritt auf Englisch')
            status = fenster.Status(['Sicherung (wenn eine fällig ist)', 'Datenbank auf Stand bringen', 'Backend'])
            status.step(starten.UPDATE_BACKUP_STEP, 'laeuft')
            self.assertEqual([step['title'] for step in status.steps][0], starten.UPDATE_BACKUP_STEP)
            status.step(starten.UPDATE_BACKUP_STEP, 'ok')
            status.step('Sicherung (wenn eine fällig ist)', 'ok')
            status.step('Zwischenschritt', 'laeuft')
            self.assertEqual([step['title'] for step in status.steps],
                             [starten.UPDATE_BACKUP_STEP, 'Sicherung (wenn eine fällig ist)', 'Zwischenschritt',
                              'Datenbank auf Stand bringen', 'Backend'])
            self.assertIn('0.25.0', ' '.join(seen[-1][2]))
            paket.write_data_version(data, '0.24.0')
            self.assertTrue(self.launcher(data, steps, said).prepare_all())
            self.assertTrue(marker.exists())

    def test_an_update_backs_up_the_database_before_anything_changes_it(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / 'Daten'
            data.mkdir()
            (data / 'db.sqlite3').write_bytes(b'x')
            paket.write_data_version(data, '0.23.0')
            ran, answers = [], {}

            def fake_run(command, cwd, env, log, timeout, echo=False, popen=None):
                self.assertGreaterEqual(timeout, 5 * 3600, 'große Daten brauchen Stunden')
                ran.append([str(part) for part in command])
                return answers.get(len(ran), (0, []))
            steps = [('Datenbank auf Stand bringen', ['python', 'manage.py', 'migrate'], folder, True)]
            with mock.patch.object(run_tests, 'run_command', fake_run):
                answers[1] = (1, ['Not enough room'])
                said = []
                self.assertFalse(self.launcher(data, steps, said).prepare_all())
                self.assertEqual(len(ran), 1, 'ohne Sicherung darf die Datenbank nicht verändert werden')
                self.assertEqual(ran[0][1:], ['manage.py', 'backup_data', '--before-update', '0.23.0'])
                self.assertEqual(paket.data_version(data), '0.23.0')
                self.assertIn('Sicherung vor dem Update', '\n'.join(said))
                ran.clear()
                answers.clear()
                self.assertTrue(self.launcher(data, steps, []).prepare_all())
                self.assertEqual([command[2] for command in ran], ['backup_data', 'migrate'], 'erst sichern, dann ändern')
                self.assertEqual(paket.data_version(data), '0.24.0')
                ran.clear()
                self.assertTrue(self.launcher(data, steps, []).prepare_all())
                self.assertEqual([command[2] for command in ran], ['migrate'])
                (data / paket.VERSION_NOTE).unlink()
                ran.clear()
                self.assertTrue(self.launcher(data, steps, []).prepare_all())
                self.assertEqual(ran[0][2:], ['backup_data', '--before-update', 'unbekannt'])
                fresh = Path(folder) / 'Neu'
                ran.clear()
                self.assertTrue(self.launcher(fresh, steps, []).prepare_all())
                self.assertEqual([command[2] for command in ran], ['migrate'])
                self.assertEqual(paket.data_version(fresh), '0.24.0')
                project = starten.Launcher('lokal', parts=[], prepare=steps, out=[].append, logs=Path(folder) / 'logs',
                                           env={name: value for name, value in os.environ.items() if not name.startswith('EEG_')})
                ran.clear()
                self.assertEqual(project.version_check()[0], 'projekt')
                self.assertTrue(project.prepare_all())
                self.assertEqual([command[2] for command in ran], ['migrate'])

    def test_the_help_package_never_holds_data_keys_or_addresses(self):
        with tempfile.TemporaryDirectory() as folder:
            root, data, out = Path(folder) / 'Programm', Path(folder) / 'EEG Daten', Path(folder) / 'Ziel'
            make_files(root, ['backend/manage.py', 'installation.json'])
            (root / 'VERSION').write_text('0.24.0\n', encoding='utf-8')
            (root / 'installation.json').write_text(json.dumps({'data_dir': str(data)}), encoding='utf-8')
            make_files(root, ['backend/.env'], 'EEG_EMAIL_PASSWORD=projekt-geheim-4711\n')
            make_files(data, ['.env'], 'EEG_EMAIL_HOST=mail.uni.example\nEEG_EMAIL_PASSWORD=daten-geheim-0815\n# KOMMENTAR=x\n')
            make_files(data, ['.secret_key'], 'schluessel-der-installation-123')
            make_files(data, ['db.sqlite3', 'media/foto.png', 'backups/eeg_backup_2026-11-17_08-00-00.zip',
                              'outbox/mail.eml', 'lsl_recordings/a.xdf'], 'ANTWORT-VON-P-007')
            paket.write_data_version(data, '0.24.0')
            make_files(data, ['logs/backend.log'],
                       'Login anna.meier@uni.example ok\nPOST /api/auth/login/ password=hunter2secret\n'
                       'sessionid=0123456789abcdef0123456789abcdef\nTraceback: ValueError in views/session.py\n')
            make_files(data, ['logs/start.log'], 'x' * 500_000 + '\nletzte Zeile des Starts\n')
            make_files(data, ['logs/db.sqlite3', 'logs/geheim.env'], 'ANTWORT-VON-P-007')
            env = {'USERPROFILE': str(Path(folder) / 'Benutzer'), 'HOME': str(Path(folder) / 'Benutzer')}
            said = []
            path = hilfepaket.build(root, env, target=out, out=said.append, with_programs=False,
                                    now=__import__('datetime').datetime(2026, 11, 17, 9, 5))
            self.assertEqual(path.name, 'EEG-Framework-Hilfepaket_2026-11-17_09-05.zip')
            with zipfile.ZipFile(path) as archive:
                names = archive.namelist()
                everything = '\n'.join(archive.read(name).decode('utf-8', errors='replace') for name in names)
                start = archive.read('logs/start.log').decode('utf-8')
            self.assertEqual(sorted(names), ['LIESMICH.txt', 'logs/backend.log', 'logs/start.log', 'uebersicht.txt'])
            for secret in ('projekt-geheim-4711', 'daten-geheim-0815', 'schluessel-der-installation-123', 'ANTWORT-VON-P-007',
                           'anna.meier@uni.example', 'hunter2secret', '0123456789abcdef0123456789abcdef', 'mail.uni.example'):
                self.assertNotIn(secret, everything, 'das gehört nicht in ein Paket, das per E-Mail verschickt wird')
            self.assertIn('Version des Programms:   0.24.0', everything)
            self.assertIn('Installierte Fassung:    ja', everything)
            self.assertIn(str(data), everything)
            self.assertIn('EEG_EMAIL_HOST, EEG_EMAIL_PASSWORD', everything)
            self.assertNotIn('KOMMENTAR', everything)
            self.assertIn('<E-Mail>', everything)
            self.assertIn('password=<...>', everything)
            self.assertIn('ValueError in views/session.py', everything)
            self.assertIn('letzte Zeile des Starts', start)
            self.assertLess(len(start), hilfepaket.LOG_LIMIT + 200, 'von langen Protokollen nur das Ende')
            self.assertIn('der Anfang fehlt', start)
            self.assertIn('NICHT drin', everything)
        text = hilfepaket.clean('eeg_backup_auto_2026-11-15_08-00-00.zip test_a_program_older_than_its_data_does_not_start '
                                'token: abc 9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08')
        self.assertEqual(text, 'eeg_backup_auto_2026-11-15_08-00-00.zip test_a_program_older_than_its_data_does_not_start '
                               'token: <...> <...>')
        for name in ('db.sqlite3', '.env', '.env.local', '.secret_key', 'x.sqlite3-wal', 'aufnahme.xdf', 'mail.eml', 'a.zip'):
            self.assertFalse(hilfepaket.allowed(name), name)
        self.assertTrue(hilfepaket.allowed('backend.log'))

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
            self.assertEqual(hilfepaket.clean(text), wanted)
        for harmless in ('FATAL:  password authentication failed for user "eeg"', 'PasswordChangeRequired: Please change it',
                         'http://127.0.0.1:8000/api/sessions/4/'):
            self.assertEqual(hilfepaket.clean(harmless), harmless)

    def test_the_installed_copy_offers_lab_network_and_help_package_in_the_start_menu(self):
        script = installer_bauen.script_text()
        self.assertIn(r'Name: "{group}\{cm:LabNetwork}"; Filename: "{app}\python\pythonw.exe"; '
                      r'Parameters: "-E -s ""{app}\tools\fenster.py"" netz"', script)
        self.assertIn(r'Name: "{group}\{cm:HelpPackage}"; Filename: "{app}\python\pythonw.exe"; '
                      r'Parameters: "-E -s ""{app}\tools\hilfepaket.py"""', script)
        for message in ('LabNetwork', 'HelpPackage'):
            for language in ('de', 'en'):
                self.assertIn(f'{language}.{message}=', script)
        for name in ('hilfepaket.py', 'hilfepaket.bat', 'paket.py', 'starten.bat'):
            self.assertIn(name, installer_bauen.TOOLS, f'{name} fehlt im Paket')
            self.assertTrue(installer_bauen.wanted(f'tools/{name}'))
        self.assertFalse(installer_bauen.wanted('version.json'), 'die Notiz zur Version gehört zu den Daten')
        for name in ('starten.bat', 'hilfepaket.bat'):
            text = (ROOT / 'tools' / name).read_text(encoding='utf-8')
            self.assertIn('python\\python.exe', text, name)
        self.assertIn('python\\python.exe -E -s tools\\starten.py %*', (ROOT / 'tools' / 'starten.bat').read_text(encoding='utf-8'))
