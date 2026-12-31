import io
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from core.settings import data_dir_of
from eeg_api.management.commands import backup_data, restore_backup
from eeg_api.tests.fixtures import logged_in_client, login, make_user

BACKEND = Path(settings.BASE_DIR)


class DataFolderTests(SimpleTestCase):

    def test_a_project_folder_keeps_everything_where_it_was(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIsNone(data_dir_of({}, Path(folder) / 'installation.json'))
        self.assertFalse((BACKEND.parent / 'installation.json').exists())

    def test_an_installed_copy_takes_the_folder_its_marker_names(self):
        with tempfile.TemporaryDirectory() as folder:
            marker = Path(folder) / 'installation.json'
            marker.write_text(json.dumps({'version': '1.0.0', 'data_dir': str(Path(folder) / 'Daten')}), encoding='utf-8')
            self.assertEqual(data_dir_of({}, marker), Path(folder) / 'Daten')
            self.assertEqual(data_dir_of({'EEG_DATA_DIR': ' D:/Studie '}, marker), Path('D:/Studie'))
            marker.write_text(json.dumps({'data_dir': '$EEG_PROFIL/Daten'}), encoding='utf-8')
            with mock.patch.dict(os.environ, {'EEG_PROFIL': f'{folder}/labor$ 50%'}):
                self.assertEqual(data_dir_of({}, marker), Path(folder) / 'labor$ 50%' / 'Daten')
            marker.write_text(json.dumps({'data_dir': '%EEG_GIBT_ES_NICHT%\\Daten'}), encoding='utf-8')
            self.assertIsNone(data_dir_of({}, marker))
            for broken in ('', 'kein json', '[]', '{"data_dir": ""}', '{"data_dir": null}'):
                marker.write_text(broken, encoding='utf-8')
                self.assertIsNone(data_dir_of({}, marker), broken)

    def test_with_a_data_folder_nothing_is_written_into_the_program(self):
        code = ("import json, django; from django.conf import settings; django.setup(); "
                "print(json.dumps({'db': str(settings.DATABASES['default']['NAME']), 'media': str(settings.MEDIA_ROOT), "
                "'backups': str(settings.EEG_BACKUP_DIR), 'outbox': str(settings.EMAIL_FILE_PATH), "
                "'lsl': str(settings.EEG_LSL_INCOMING_DIR), 'cache': str(settings.ANALYSIS_CACHE_DIR), "
                "'log': settings.LOGGING['handlers']['file']['filename'], 'key': len(settings.SECRET_KEY)}))")
        with tempfile.TemporaryDirectory() as folder:
            env = {name: value for name, value in os.environ.items()
                   if not name.startswith(('EEG_', 'DJANGO_'))}
            env.update(EEG_DATA_DIR=folder, DJANGO_SETTINGS_MODULE='core.settings')
            done = subprocess.run([sys.executable, '-c', code], cwd=BACKEND, env=env, capture_output=True, text=True,
                                  timeout=120)
            self.assertEqual(done.returncode, 0, done.stderr[-800:])
            places = json.loads(done.stdout.strip().splitlines()[-1])
            data = Path(folder).resolve()
            for name in ('db', 'media', 'backups', 'outbox', 'lsl', 'cache', 'log'):
                self.assertIn(data, Path(places[name]).resolve().parents, f'{name} is not in the data folder: {places[name]}')
            self.assertEqual(Path(places['db']).name, 'db.sqlite3')
            self.assertGreaterEqual(places['key'], 40)
            self.assertTrue((Path(folder) / '.secret_key').is_file())
            (Path(folder) / '.env').write_text('EEG_EMAIL_MODE=console\nEEG_DEFAULT_LANGUAGE=en\n', encoding='utf-8')
            again = subprocess.run([sys.executable, '-c', 'import django; from django.conf import settings; '
                                    'django.setup(); print(settings.EEG_EMAIL_MODE, settings.EEG_DEFAULT_LANGUAGE)'], cwd=BACKEND, env=env,
                                   capture_output=True, text=True, timeout=120)
            self.assertEqual(again.stdout.strip().splitlines()[-1], 'console en', again.stderr[-400:])


class RestoreFromTheDataFolderTests(SimpleTestCase):

    def test_restore_lists_the_backups_and_finds_one_by_its_name(self):
        with tempfile.TemporaryDirectory() as folder:
            backups = Path(folder) / 'Daten' / 'backups'
            backups.mkdir(parents=True)
            old, new = backups / 'eeg_backup_2026-11-01_08-00-00.zip', backups / 'eeg_backup_2026-11-16_08-00-00.zip'
            for age, path in enumerate((old, new)):
                path.write_bytes(b'zip')
                os.utime(path, (1_790_000_000 + age, 1_790_000_000 + age))
            (backups / 'notiz.txt').write_text('keine Sicherung', encoding='utf-8')
            self.assertEqual([entry['name'] for entry in backup_data.list_backups(backups)], [new.name, old.name],
                             'the newest backup is at the top')
            self.assertEqual(backup_data.list_backups(Path(folder) / 'fehlt'), [])
            self.assertEqual(restore_backup.find_archive(new.name, backups), new, 'the name from the list is enough')
            self.assertEqual(restore_backup.find_archive(str(old), backups), old)
            self.assertEqual(restore_backup.find_archive('unterordner/' + new.name, backups), Path('unterordner') / new.name)
            self.assertEqual(restore_backup.find_archive('gibt_es_nicht.zip', backups), Path('gibt_es_nicht.zip'))
            out = io.StringIO()
            with override_settings(EEG_BACKUP_DIR=str(backups)):
                call_command('restore_backup', stdout=out)
            text = out.getvalue()
            self.assertIn(str(backups), text, 'the list names the folder of the backups')
            self.assertLess(text.index(new.name), text.index(old.name))
            self.assertNotIn('notiz.txt', text)
            out = io.StringIO()
            with override_settings(EEG_BACKUP_DIR=str(Path(folder) / 'leer')):
                call_command('restore_backup', stdout=out)
            self.assertIn('none yet', out.getvalue())

    def test_restore_bat_asks_the_command_instead_of_looking_into_the_program_folder(self):
        text = (BACKEND.parent / 'scripts' / 'restore.bat').read_text(encoding='utf-8')
        self.assertNotIn('dir /b', text, 'restore.bat looks for the backups in the program folder again')
        self.assertIn('manage.py restore_backup\n', text.replace('\r\n', '\n'))


class VersionTests(TestCase):

    def test_everybody_sees_the_version_and_only_administrators_see_the_folders(self):
        version = (Path(settings.BASE_DIR).parent / 'VERSION').read_text(encoding='utf-8').strip()
        self.assertRegex(version, r'^\d+\.\d+\.\d+$', 'VERSION: three numbers like 0.24.0')
        self.assertEqual(settings.EEG_VERSION, version)
        self.assertEqual(APIClient().get('/api/auth/state/').data['version'], version)
        installation = logged_in_client().get('/api/admin/settings/').data['installation']
        self.assertEqual(installation['version'], version)
        self.assertFalse(installation['installed'], 'the tests run in a project folder')
        self.assertEqual(installation['program_folder'], str(Path(settings.BASE_DIR).parent))
        self.assertEqual(installation['data_folder'], '')
        self.assertIn('database', installation)
        experimenter = login(make_user('anna', role_keys=['experimenter']))
        self.assertEqual(experimenter.get('/api/admin/settings/').status_code, 403)
        self.assertNotIn('program_folder', str(experimenter.get('/api/auth/state/').data))

    def test_an_installed_copy_says_where_its_data_lies(self):
        from eeg_api.views.system_settings import installation_state
        with override_settings(EEG_INSTALLED=True, DATA_DIR=Path('C:/Users/x/AppData/Local/EEG Framework/Daten')):
            state = installation_state()
        self.assertTrue(state['installed'])
        self.assertEqual(Path(state['data_folder']).name, 'Daten')


class BackupBeforeUpdateTests(SimpleTestCase):

    @unittest.skipUnless(connection.vendor == 'sqlite', 'the database file of one computer')
    def test_the_backup_before_an_update_holds_the_database_and_is_never_cleaned_up(self):
        with tempfile.TemporaryDirectory() as folder:
            database, backups, media = Path(folder) / 'db.sqlite3', Path(folder) / 'backups', Path(folder) / 'media'
            with sqlite3.connect(database) as link:
                link.execute('create table antworten (text)')
                link.execute("insert into antworten values ('vor dem Update')")
            link.close()
            media.mkdir()
            (media / 'gross.mp4').write_bytes(b'x' * 1000)
            out = io.StringIO()
            with mock.patch.dict(settings.DATABASES['default'], {'NAME': str(database)}), \
                    override_settings(EEG_BACKUP_DIR=str(backups), MEDIA_ROOT=str(media), EEG_LSL_INCOMING_DIR=''):
                call_command('backup_data', '--before-update', '0.23.0', stdout=out)
                entries = backup_data.list_backups(backups)
                self.assertEqual(len(entries), 1, out.getvalue())
                self.assertRegex(entries[0]['name'], r'^eeg_backup_before_update_from_0\.23\.0_\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d\.zip$')
                self.assertFalse(entries[0]['auto'], 'a backup before an update is never deleted automatically')
                with zipfile.ZipFile(backups / entries[0]['name']) as archive:
                    names = archive.namelist()
                    self.assertIn('backend/db.sqlite3', names)
                    self.assertFalse([name for name in names if 'gross.mp4' in name],
                                     'the start must not wait for gigabytes of media')
                    restored = Path(folder) / 'zurueck.sqlite3'
                    restored.write_bytes(archive.read('backend/db.sqlite3'))
                with sqlite3.connect(restored) as link:
                    self.assertEqual(link.execute('select text from antworten').fetchone()[0], 'vor dem Update')
                link.close()
                self.assertEqual(backup_data.prune_auto_backups(backups, keep=0), 0)
                self.assertTrue(backup_data.auto_backup_due(backups, 1))
                database.unlink()
                out = io.StringIO()
                call_command('backup_data', '--before-update', 'unknown', stdout=out)
                self.assertFalse(database.exists(), 'a backup creates no empty database')
                self.assertEqual(len(backup_data.list_backups(backups)), 1)
                self.assertIn('nothing to back up', out.getvalue())

    def test_the_version_in_the_file_name_cannot_leave_the_backup_folder(self):
        self.assertEqual(backup_data.update_prefix('0.23.0'), 'eeg_backup_before_update_from_0.23.0_')
        self.assertEqual(backup_data.update_prefix('../../Windows\\x'), 'eeg_backup_before_update_from_....Windowsx_')
        self.assertEqual(backup_data.update_prefix(''), 'eeg_backup_before_update_from_unknown_')
        self.assertLessEqual(len(backup_data.update_prefix('9' * 200)), 51)
        for version in ('0.23.0', '../../x', 'a b/c'):
            self.assertNotRegex(backup_data.update_prefix(version), r'[\\/ ]')
