import io
import sqlite3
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

from eeg_api.management.commands import backup_data
from eeg_api.models import SubjectProfile

from .fixtures import logged_in_client
from .test_auth import login, make_user


class VersionTests(TestCase):

    def test_everybody_sees_the_version_and_only_administrators_see_the_folders(self):
        version = (Path(settings.BASE_DIR).parent / 'VERSION').read_text(encoding='utf-8').strip()
        self.assertRegex(version, r'^\d+\.\d+\.\d+$', 'VERSION: drei Zahlen wie 0.24.0')
        self.assertEqual(settings.EEG_VERSION, version)
        self.assertEqual(APIClient().get('/api/auth/state/').data['version'], version)
        installation = logged_in_client().get('/api/admin/settings/').data['installation']
        self.assertEqual(installation['version'], version)
        self.assertFalse(installation['installed'], 'die Tests laufen in einem Projektordner')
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
                self.assertRegex(entries[0]['name'], r'^eeg_backup_vor_update_von_0\.23\.0_\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d\.zip$')
                self.assertFalse(entries[0]['auto'], 'eine Sicherung vor einem Update wird nie automatisch gelöscht')
                with zipfile.ZipFile(backups / entries[0]['name']) as archive:
                    names = archive.namelist()
                    self.assertIn('backend/db.sqlite3', names)
                    self.assertFalse([name for name in names if 'gross.mp4' in name],
                                     'der Start darf nicht auf Gigabytes von Medien warten')
                    restored = Path(folder) / 'zurueck.sqlite3'
                    restored.write_bytes(archive.read('backend/db.sqlite3'))
                with sqlite3.connect(restored) as link:
                    self.assertEqual(link.execute('select text from antworten').fetchone()[0], 'vor dem Update')
                link.close()
                self.assertEqual(backup_data.prune_auto_backups(backups, keep=0), 0)
                self.assertTrue(backup_data.auto_backup_due(backups, 1))
                database.unlink()
                out = io.StringIO()
                call_command('backup_data', '--before-update', 'unbekannt', stdout=out)
                self.assertFalse(database.exists(), 'eine Sicherung legt keine leere Datenbank an')
                self.assertEqual(len(backup_data.list_backups(backups)), 1)
                self.assertIn('nothing to back up', out.getvalue())

    def test_the_version_in_the_file_name_cannot_leave_the_backup_folder(self):
        self.assertEqual(backup_data.update_prefix('0.23.0'), 'eeg_backup_vor_update_von_0.23.0_')
        self.assertEqual(backup_data.update_prefix('../../Windows\\x'), 'eeg_backup_vor_update_von_....Windowsx_')
        self.assertEqual(backup_data.update_prefix(''), 'eeg_backup_vor_update_von_unbekannt_')
        self.assertLessEqual(len(backup_data.update_prefix('9' * 200)), 50)
        for version in ('0.23.0', '../../x', 'a b/c'):
            self.assertNotRegex(backup_data.update_prefix(version), r'[\\/ ]')


class SupportInfoTests(TestCase):

    def test_the_help_package_gets_numbers_and_never_content(self):
        SubjectProfile.objects.create(firstname='Geheimnis', lastname='Traeger', identifier='P-GEHEIM-007')
        out = io.StringIO()
        call_command('support_info', stdout=out)
        text = out.getvalue()
        self.assertIn(f'Version des Programms: {settings.EEG_VERSION}', text)
        self.assertIn('Migrationen:', text)
        self.assertIn(', 0 offen', text, 'in den Tests sind alle Migrationen angewendet')
        self.assertIn('quick_check' if connection.vendor == 'sqlite' else 'Version des Datenbank-Servers', text)
        self.assertIn('eeg_api.SubjectProfile: 1', text)
        for secret in ('Geheimnis', 'Traeger', 'P-GEHEIM-007', settings.SECRET_KEY):
            self.assertNotIn(secret, text, 'das Hilfe-Paket nennt Zahlen, nie Inhalte')
