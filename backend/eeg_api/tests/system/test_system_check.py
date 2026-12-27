import os
import tempfile
import time
from pathlib import Path
from unittest import mock

from django.core.files.base import ContentFile
from django.db import DatabaseError, connection
from django.test import TestCase

from eeg_api.models import Recording, Role, Stimulus, SystemSettings
from eeg_api.services.system import system_check
from eeg_api.tests.fixture_files import upload_xdf
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin, login, make_user

KEYS = ['program', 'database', 'migrations', 'files', 'data_folder', 'free_space', 'backups', 'engine', 'lsl', 'labrecorder']


class SystemCheckViewTests(TestCase):
    def test_administrators_see_every_check_in_order(self):
        admin = login(make_user('admin', role_keys=['admin']))
        with mock.patch.object(system_check, 'engine_health', return_value={'status': 'ok', 'lsl': {'available': True}}):
            answer = admin.get('/api/admin/test-centre/check/')
        self.assertEqual(answer.status_code, 200, answer.data)
        self.assertEqual([item['key'] for item in answer.data['checks']], KEYS)
        states = {item['key']: item['state'] for item in answer.data['checks']}
        self.assertEqual(states['program'], 'ok')
        self.assertEqual(states['engine'], 'ok')
        self.assertEqual(states['lsl'], 'ok')
        self.assertIn(answer.data['result'], ('ok', 'warn'))

    def test_only_administrators(self):
        experimenter = login(make_user('anna', role_keys=['experimenter']))
        self.assertEqual(experimenter.get('/api/admin/test-centre/check/').status_code, 403)
        reader = login(make_user('leser', roles=[Role.objects.create(name='Benutzer ansehen', permissions={'users': 'view'})]))
        self.assertEqual(reader.get('/api/admin/test-centre/check/').status_code, 403)

    def test_a_hidden_biosignal_area_skips_lsl_and_labrecorder(self):
        settings_row = SystemSettings.load()
        settings_row.hidden_modules = ['biosignals']
        settings_row.save()
        admin = login(make_user('admin', role_keys=['admin']))
        with mock.patch.object(system_check, 'engine_health', return_value=None):
            checks = {item['key']: item['state'] for item in admin.get('/api/admin/test-centre/check/').data['checks']}
        self.assertEqual(checks['lsl'], 'skipped')
        self.assertEqual(checks['labrecorder'], 'skipped')
        self.assertEqual(checks['engine'], 'error')


class SystemCheckPartsTests(TestCase):
    def test_free_space_ok_warn_error(self):
        gb = system_check.GB
        for free, expected in [(5 * gb, 'ok'), (500 * 1024 ** 2, 'warn'), (50 * 1024 ** 2, 'error'), (None, 'note')]:
            with mock.patch.object(system_check, 'free_space', return_value=free):
                self.assertEqual(system_check.check_free_space('/tmp')['state'], expected, free)

    def test_backups_none_old_and_new(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(system_check.check_backups(folder)['state'], 'warn')
            backup = Path(folder) / 'eeg_backup_2026-11-01_10-00-00.zip'
            backup.write_bytes(b'PK')
            old = time.time() - 40 * 86400
            os.utime(backup, (old, old))
            self.assertEqual(system_check.check_backups(folder)['state'], 'warn')
            self.assertEqual(system_check.check_backups(folder, now=old + 86400)['params']['days'], 1)
            self.assertEqual(system_check.check_backups(folder, now=old + 86400)['state'], 'ok')

    def test_data_folder_that_cannot_be_written_is_an_error(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(system_check.check_data_folder(folder)['state'], 'ok')
            blocked = Path(folder) / 'a-file'
            blocked.write_text('x')
            self.assertEqual(system_check.check_data_folder(blocked / 'inside')['state'], 'error')

    def test_database_and_migrations_of_this_copy(self):
        self.assertEqual(system_check.check_database()['state'], 'ok')
        self.assertEqual(system_check.check_migrations(), {'key': 'migrations', 'state': 'ok', 'params': {'open': 0}})

    def test_a_row_without_its_parent_is_an_error_of_the_database(self):
        if connection.vendor != 'sqlite':
            self.skipTest('The server refuses such rows by itself.')
        with connection.cursor() as cursor:
            cursor.execute('INSERT INTO "PageGroup_Page" ("order", page_id, page_group_id) VALUES (1, 999, 999)')
            answer = system_check.check_database()
            cursor.execute('DELETE FROM "PageGroup_Page"')
        self.assertEqual(answer['state'], 'error')
        self.assertIn('PageGroup_Page', answer['params']['detail'])

    def test_engine_and_lsl_from_the_answer_of_the_engine(self):
        self.assertEqual(system_check.check_engine(None)['state'], 'error')
        self.assertEqual(system_check.check_engine({'status': 'ok'})['state'], 'ok')
        self.assertEqual(system_check.check_lsl({'status': 'ok', 'lsl': {'available': False}})['state'], 'warn')
        self.assertEqual(system_check.check_lsl(None)['state'], 'note')
        self.assertIsNone(system_check.engine_health(port=1))

    def test_labrecorder_in_the_program_folder(self):
        with tempfile.TemporaryDirectory() as base, mock.patch.dict(os.environ, {'ENGINE_LABRECORDER': '', 'LABRECORDER_EXE': ''}):
            self.assertEqual(system_check.check_labrecorder(base=base)['state'], 'note')
            exe = Path(base) / 'tools' / 'LabRecorder' / 'LabRecorder.exe'
            exe.parent.mkdir(parents=True)
            exe.write_bytes(b'MZ')
            found = system_check.check_labrecorder(base=base)
            self.assertEqual(found['state'], 'ok')
            self.assertEqual(found['params']['path'], str(exe))


class StoredFileTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.recording = Recording.objects.get(pk=upload_xdf(self.client, self.make_session(), seconds=2))
        self.stimulus = Stimulus.objects.create(name='Ton')
        self.stimulus.file.save('ton.mp3', ContentFile(b'laut'))

    def test_every_file_is_there(self):
        self.assertEqual(system_check.check_files(), {
            'key': 'files', 'state': 'ok', 'params': {'count': 2, 'missing': 0, 'changed': 0, 'names': ''}})

    def test_missing_and_changed_files_are_named(self):
        os.remove(self.stimulus.file.path)
        with open(self.recording.file.path, 'ab') as handle:
            handle.write(b'x')
        answer = system_check.check_files()
        self.assertEqual((answer['state'], answer['params']['missing'], answer['params']['changed']), ('error', 1, 1))
        self.assertEqual(answer['params']['names'], f'{self.stimulus.file.name}, {self.recording.file.name}')

    def test_a_broken_database_does_not_stop_the_other_checks(self):
        with mock.patch.object(system_check, '_stored_files', side_effect=DatabaseError):
            self.assertEqual(system_check.check_files()['state'], 'note')
