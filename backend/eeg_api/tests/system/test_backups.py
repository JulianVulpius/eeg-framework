import io
import os
import shutil
import sqlite3
import tempfile
import time
import zipfile
from contextlib import closing
from datetime import datetime
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from eeg_api.management.commands import backup_data, restore_backup
from eeg_api.management.commands.backup_data import write_backup
from eeg_api.models import Event, SystemSettings
from eeg_api.services.system.backups import reminder_days
from eeg_api.tests.fixtures import TempMediaMixin, logged_in_client, login, make_user


def database(path, value):
    connection = sqlite3.connect(path)
    connection.execute('create table t (v text)')
    connection.execute('insert into t values (?)', (value,))
    connection.commit()
    connection.close()


class BackupAndRestoreTests(SimpleTestCase):

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix='eeg_backup_test_'))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)

    def touch(self, name, age_days=0):
        path = self.folder / name
        path.write_bytes(b'zip')
        stamp = time.time() - age_days * 86400
        os.utime(path, (stamp, stamp))
        return path

    def test_only_automatic_backups_are_pruned_and_due(self):
        self.assertTrue(backup_data.auto_backup_due(self.folder, 1))
        self.touch('eeg_backup_2026-01-01_08-00-00.zip', age_days=30)
        for age in (3, 2, 1):
            self.touch(f'eeg_backup_auto_2026-11-1{age}_08-00-00.zip', age_days=age)
        self.assertEqual(backup_data.prune_auto_backups(self.folder, keep=2), 1)
        names = [e['name'] for e in backup_data.list_backups(self.folder)]
        self.assertEqual(names, ['eeg_backup_auto_2026-11-11_08-00-00.zip', 'eeg_backup_auto_2026-11-12_08-00-00.zip',
                                 'eeg_backup_2026-01-01_08-00-00.zip'])
        self.assertTrue(backup_data.auto_backup_due(self.folder, 1))
        self.assertFalse(backup_data.auto_backup_due(self.folder, 2))
        self.touch('eeg_backup_auto_2031-01-01_08-00-00.zip', age_days=-900)
        self.assertTrue(backup_data.auto_backup_due(self.folder, 1), 'made while the clock of the computer was wrong')
        made, next_morning = datetime(2020, 3, 10, 9, 30).timestamp(), datetime(2020, 3, 11, 8, 15).timestamp()
        os.utime(self.touch('eeg_backup_auto_2020-03-10_09-30-00.zip'), (made, made))
        self.assertFalse(backup_data.auto_backup_due(self.folder, 1, now=made + 3600))
        self.assertTrue(backup_data.auto_backup_due(self.folder, 1, now=next_morning), 'a new day, started earlier than the last')
        self.assertFalse(backup_data.auto_backup_due(self.folder, 2, now=next_morning))

    def test_restore_keeps_the_current_state(self):
        source = self.folder / 'source.sqlite3'
        database(source, 'from backup')
        archive = self.folder / 'eeg_backup_test.zip'
        with zipfile.ZipFile(archive, 'w') as z:
            z.write(source, 'backend/db.sqlite3')
            z.writestr('media/stimuli/a.png', b'png')
            z.writestr('media/../evil.txt', b'x')
            z.writestr('lsl_recordings/new.xdf', b'xdf')
            z.writestr('lsl_recordings/old.xdf', b'replaced?')
        live = self.folder / 'live'
        (live / 'media').mkdir(parents=True)
        (live / 'media' / 'current.txt').write_text('mine')
        (live / 'lsl').mkdir()
        (live / 'lsl' / 'old.xdf').write_bytes(b'original')
        db_path = live / 'db.sqlite3'
        database(db_path, 'current')
        (live / 'db.sqlite3-wal').write_bytes(b'stale')

        result = restore_backup.restore(archive, db_path, live / 'media', live / 'lsl', stamp='T', log=lambda *_: None)
        connection = sqlite3.connect(db_path)
        self.assertEqual(connection.execute('select v from t').fetchone()[0], 'from backup')
        connection.close()
        self.assertFalse((live / 'db.sqlite3-wal').exists())
        kept = sqlite3.connect(live / 'db_before_restore_T.sqlite3')
        self.assertEqual(kept.execute('select v from t').fetchone()[0], 'current')
        kept.close()
        self.assertEqual((live / 'media_before_restore_T' / 'current.txt').read_text(), 'mine')
        self.assertTrue((live / 'media' / 'stimuli' / 'a.png').is_file())
        self.assertFalse((live / 'evil.txt').exists())
        self.assertEqual((live / 'lsl' / 'old.xdf').read_bytes(), b'original')
        self.assertEqual((result['media_files'], result['xdf_files']), (1, 1))

    def test_a_damaged_recording_stops_the_restore_before_anything_is_replaced(self):
        source = self.folder / 'source.sqlite3'
        database(source, 'from backup')
        archive = self.folder / 'eeg_backup_test.zip'
        with zipfile.ZipFile(archive, 'w') as z:
            z.write(source, 'backend/db.sqlite3')
            z.writestr('media/stimuli/a.png', b'png')
            z.writestr('lsl_recordings/new.xdf', b'recording')
        archive.write_bytes(archive.read_bytes().replace(b'recording', b'recordinG', 1))
        live = self.folder / 'live'
        (live / 'media').mkdir(parents=True)
        (live / 'lsl').mkdir()
        database(live / 'db.sqlite3', 'current')

        with self.assertRaises(zipfile.BadZipFile):
            restore_backup.restore(archive, live / 'db.sqlite3', live / 'media', live / 'lsl', stamp='T', log=lambda *_: None)
        connection = sqlite3.connect(live / 'db.sqlite3')
        self.assertEqual(connection.execute('select v from t').fetchone()[0], 'current')
        connection.close()
        self.assertEqual([path.name for path in (live / 'media').iterdir()], [])
        self.assertEqual([path.name for path in (live / 'lsl').iterdir()], [])

    def test_a_backup_holds_no_key_of_a_running_sign_in_and_nothing_deleted(self):
        source, target, key = self.folder / 'db.sqlite3', self.folder / 'backup.zip', 'schluessel-der-anmeldung'
        with closing(sqlite3.connect(source)) as live, live:
            live.execute('PRAGMA journal_mode = WAL')
            live.execute('CREATE TABLE django_session (session_key text, session_data text)')
            live.execute('CREATE TABLE t (v text)')
            live.executemany('INSERT INTO django_session VALUES (?, ?)', [(key, 'x' * 100)] * 50)
            live.executemany('INSERT INTO t VALUES (?)', [('Name einer geleerten Person',), ('bleibt',)])
            live.execute("DELETE FROM t WHERE v != 'bleibt'")
        write_backup(target, source)
        with zipfile.ZipFile(target) as archive:
            for gone in (key, 'geleerten Person'):
                self.assertNotIn(gone.encode(), archive.read('backend/db.sqlite3'))
            archive.extract('backend/db.sqlite3', self.folder)
        for path, rows in ((self.folder / 'backend' / 'db.sqlite3', 0), (source, 50)):
            with closing(sqlite3.connect(path)) as database:
                found = [database.execute(f'SELECT count(*) FROM {table}').fetchone()[0] for table in ('django_session', 't')]
            self.assertEqual(found, [rows, 1], path)

    def test_zip_without_database_is_refused(self):
        archive = self.folder / 'other.zip'
        with zipfile.ZipFile(archive, 'w') as z:
            z.writestr('readme.txt', 'x')
        with self.assertRaises(Exception):
            restore_backup.restore(archive, self.folder / 'db.sqlite3', self.folder / 'media', None, log=lambda *_: None)


def fake_backup(target, *args, **kwargs):
    Path(target).write_bytes(b'zip')
    return 0, 0


class AutoBackupCommandTests(TempMediaMixin, TestCase):

    @mock.patch('eeg_api.management.commands.backup_data.write_backup', side_effect=fake_backup)
    def test_auto_backup_follows_the_settings(self, _write):
        folder = Path(self.media_root) / 'backups'
        system = SystemSettings.load()
        system.auto_backup = False
        system.save()
        with override_settings(EEG_BACKUP_DIR=str(folder), EEG_LSL_INCOMING_DIR=''):
            call_command('backup_data', '--auto', stdout=io.StringIO())
            self.assertFalse(folder.exists())
            system.auto_backup, system.auto_backup_media = True, False
            system.save()
            call_command('backup_data', '--auto', stdout=io.StringIO())
            autos = [e for e in backup_data.list_backups(folder) if e['auto']]
            self.assertEqual(len(autos), 1)
            call_command('backup_data', '--auto', stdout=io.StringIO())
            self.assertEqual(len(backup_data.list_backups(folder)), 1)
            shown = logged_in_client().get('/api/admin/backups/').data['backups']
            self.assertEqual([entry['kind'] for entry in shown], ['auto'])
            from_before = folder / 'eeg_backup_auto_2031-01-01_08-00-00.zip'
            (folder / shown[0]['name']).rename(from_before)
            os.utime(from_before, (time.time() + 86400, time.time() + 86400))
            system.auto_backup_keep = 1
            system.save()
            call_command('backup_data', '--auto', stdout=io.StringIO())
            kept = [entry['name'] for entry in backup_data.list_backups(folder)]
            self.assertEqual(len(kept), 1)
            self.assertNotEqual(kept, [from_before.name], 'the clock was set back: the backup just written stays')
        refused = logged_in_client().put('/api/admin/settings/', {'auto_backup_days': 0}, format='json')
        self.assertEqual(refused.status_code, 400)


MB = 1024 ** 2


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
        (self.folder / 'media' / '_trash').mkdir()
        (self.folder / 'media' / '_trash' / 'alt.csv').write_bytes(b'x' * 77)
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
    def test_without_room_every_backup_ends_with_an_error(self, write):
        with override_settings(EEG_BACKUP_DIR=str(self.folder), EEG_LSL_INCOMING_DIR=''):
            with mock.patch.object(backup_data, 'free_space', return_value=10 * MB):
                for kind in ('--auto', '--no-media'):
                    with self.subTest(kind), self.assertRaisesMessage(CommandError, 'Not enough free disk space'):
                        call_command('backup_data', kind, stdout=io.StringIO())
            write.assert_not_called()
            call_command('backup_data', '--no-media', stdout=io.StringIO())
        self.assertEqual(len(backup_data.list_backups(self.folder)), 1)

    def test_the_page_shows_the_size_of_all_backups_and_the_free_space(self):
        self.folder.mkdir(parents=True)
        (self.folder / 'eeg_backup_2026-11-01_08-00-00.zip').write_bytes(b'x' * 300)
        (self.folder / 'eeg_backup_auto_2026-11-02_08-00-00.zip').write_bytes(b'x' * 700)
        with override_settings(EEG_BACKUP_DIR=str(self.folder)):
            overview = logged_in_client().get('/api/admin/backups/').data
        self.assertEqual(overview['total_size'], 1000)
        self.assertEqual(sorted(entry['kind'] for entry in overview['backups']), ['auto', 'manual'])
        self.assertGreater(overview['free_space'], 0)


class BackupAndLanguageTests(TestCase):

    def test_backup_contains_database_media_and_xdf_files(self):
        folder = Path(tempfile.mkdtemp(prefix='eeg_test_backup_'))
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        db = folder / 'db.sqlite3'
        connection = sqlite3.connect(db)
        connection.execute('CREATE TABLE t (x INTEGER)')
        connection.commit()
        connection.close()
        media = folder / 'media'
        (media / 'assets').mkdir(parents=True)
        (media / 'assets' / 'a.png').write_bytes(b'png')
        (media / '_trash' / '2026-12-27').mkdir(parents=True)
        (media / '_trash' / '2026-12-27' / 'geloescht.csv').write_bytes(b'eeg')
        lsl = folder / 'lsl'
        (lsl / 'imported').mkdir(parents=True)
        (lsl / 'new.xdf').write_bytes(b'XDF:')
        (lsl / 'imported' / 'old.xdf').write_bytes(b'XDF:')
        (lsl / 'notes.txt').write_text('not a recording')
        os.utime(media / 'assets' / 'a.png', (0, 0))
        os.utime(lsl / 'new.xdf', (2 ** 32, 2 ** 32 + 10 ** 8))

        target = folder / 'backup.zip'
        self.assertEqual(write_backup(target, db, media_root=media, lsl_root=lsl), (1, 2))
        with zipfile.ZipFile(target) as archive:
            packed = {entry.filename: entry.compress_type != zipfile.ZIP_STORED for entry in archive.infolist()}
        self.assertEqual(packed, {'backend/db.sqlite3': True, 'media/assets/a.png': False, 'lsl_recordings/new.xdf': False,
                                  'lsl_recordings/imported/old.xdf': False}, 'packing recordings takes many times longer')
        self.assertEqual(write_backup(folder / 'db_only.zip', db), (0, 0))

    def test_django_messages_follow_the_app_language(self):
        english = APIClient().get('/api/stimuli/')
        self.assertEqual(english.data['detail'], 'Authentication credentials were not provided.')
        german = APIClient().get('/api/stimuli/', HTTP_ACCEPT_LANGUAGE='de')
        self.assertEqual(german.status_code, 401)
        self.assertEqual(german['Content-Language'], 'de')
        self.assertEqual(german.data['error_code'], 'NOT_AUTHENTICATED')
        self.assertNotEqual(german.data['detail'], english.data['detail'])


class BackupReminderDaysTests(TestCase):
    def set(self, **values):
        current = SystemSettings.load()
        for key, value in values.items():
            setattr(current, key, value)
        current.save()

    def test_at_least_seven_days_and_twice_the_interval(self):
        self.set(auto_backup=True, auto_backup_days=1)
        self.assertEqual(reminder_days(), 7)
        self.set(auto_backup_days=14)
        self.assertEqual(reminder_days(), 28)
        self.set(auto_backup=False)
        self.assertEqual(reminder_days(), 7)

    def test_the_backup_page_says_it(self):
        self.set(auto_backup=True, auto_backup_days=10)
        client = login(make_user('chefin', role_keys=['admin']))
        answer = client.get('/api/admin/backups/')
        self.assertEqual(answer.status_code, 200)
        self.assertEqual((answer.data['reminder_days'], answer.data['has_studies']), (20, False))
        Event.objects.create(name='Übung', is_practice=True)
        self.assertFalse(client.get('/api/admin/backups/').data['has_studies'], 'a tour creates the practice study by itself')
        Event.objects.create(name='Erste Studie')
        self.assertTrue(client.get('/api/admin/backups/').data['has_studies'], 'from now on there is something to lose')
