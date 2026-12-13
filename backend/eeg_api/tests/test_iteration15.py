import io
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase, override_settings

from eeg_api.management.commands import backup_data
from eeg_api.models import SystemSettings

from .fixtures import TempMediaMixin, logged_in_client

MB = 1024 ** 2


def fake_backup(target, *args, **kwargs):
    Path(target).write_bytes(b'zip')
    return 0, 0


class DiskSpaceTests(SimpleTestCase):

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix='eeg_space_'))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)

    def test_estimate_counts_database_media_and_xdf_files(self):
        (self.folder / 'db.sqlite3').write_bytes(b'x' * 1000)
        (self.folder / 'db.sqlite3-wal').write_bytes(b'x' * 200)
        media = self.folder / 'media' / 'stimuli'
        media.mkdir(parents=True)
        (media / 'film.mp4').write_bytes(b'x' * 3000)
        lsl = self.folder / 'lsl'
        lsl.mkdir()
        (lsl / 'aufnahme.xdf').write_bytes(b'x' * 500)
        (lsl / 'notiz.txt').write_bytes(b'x' * 99)
        self.assertEqual(backup_data.estimated_size(self.folder / 'db.sqlite3', self.folder / 'media', lsl), 4700)
        self.assertEqual(backup_data.estimated_size(self.folder / 'db.sqlite3'), 1200)
        self.assertEqual(backup_data.estimated_size(self.folder / 'fehlt.sqlite3', self.folder / 'nichts'), 0)

    def test_problem_only_without_room_for_the_backup_and_the_reserve(self):
        with mock.patch.object(backup_data, 'free_space', return_value=600 * MB):
            self.assertIsNone(backup_data.space_problem(self.folder, 50 * MB))
            message = backup_data.space_problem(self.folder, 200 * MB)
        self.assertIn('Not enough free disk space', message)
        self.assertIn('200.0 MB', message)
        self.assertIn('600.0 MB', message)
        with mock.patch.object(backup_data, 'free_space', return_value=None):
            self.assertIsNone(backup_data.space_problem(self.folder, 10 ** 15))
        self.assertGreater(backup_data.free_space(self.folder / 'noch' / 'nicht' / 'da'), 0)
        self.assertEqual(backup_data.format_size(int(819.5 * MB)), '819.5 MB')
        self.assertEqual(backup_data.format_size(int(11.5 * 1024 * MB)), '11.5 GB')


class BackupCommandSpaceTests(TempMediaMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.folder = Path(self.media_root) / 'backups'
        system = SystemSettings.load()
        system.auto_backup, system.auto_backup_media = True, False
        system.save()

    @mock.patch('eeg_api.management.commands.backup_data.write_backup', side_effect=fake_backup)
    def test_automatic_backup_is_skipped_but_the_app_starts(self, write):
        errors = io.StringIO()
        with override_settings(EEG_BACKUP_DIR=str(self.folder), EEG_LSL_INCOMING_DIR=''), \
                mock.patch.object(backup_data, 'free_space', return_value=10 * MB):
            call_command('backup_data', '--auto', stdout=io.StringIO(), stderr=errors)
        write.assert_not_called()
        self.assertIn('Automatic backup skipped', errors.getvalue())
        self.assertEqual(backup_data.list_backups(self.folder), [])

    @mock.patch('eeg_api.management.commands.backup_data.write_backup', side_effect=fake_backup)
    def test_backup_by_hand_stops_with_an_explanation(self, write):
        with override_settings(EEG_BACKUP_DIR=str(self.folder), EEG_LSL_INCOMING_DIR=''):
            with mock.patch.object(backup_data, 'free_space', return_value=10 * MB):
                with self.assertRaisesMessage(CommandError, 'Not enough free disk space'):
                    call_command('backup_data', '--no-media', stdout=io.StringIO())
            write.assert_not_called()
            call_command('backup_data', '--no-media', stdout=io.StringIO())
        self.assertEqual(len(backup_data.list_backups(self.folder)), 1)

    def test_settings_show_the_size_of_all_backups_and_the_free_space(self):
        self.folder.mkdir(parents=True)
        (self.folder / 'eeg_backup_2026-11-01_08-00-00.zip').write_bytes(b'x' * 300)
        (self.folder / 'eeg_backup_auto_2026-11-02_08-00-00.zip').write_bytes(b'x' * 700)
        with override_settings(EEG_BACKUP_DIR=str(self.folder)):
            backups = logged_in_client().get('/api/admin/settings/').data['backups']
        self.assertEqual(backups['total_size'], 1000)
        self.assertEqual((backups['count'], backups['auto_count']), (2, 1))
        self.assertGreater(backups['free_space'], 0)
