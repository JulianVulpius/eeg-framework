import os
import tempfile
import time
from pathlib import Path
from unittest import mock

from django.test import TestCase

from eeg_api.models import Role, SystemSettings
from eeg_api.services.system import system_check
from eeg_api.tests.fixtures import login, make_user

KEYS = ['program', 'database', 'migrations', 'data_folder', 'free_space', 'backups', 'engine', 'lsl', 'labrecorder']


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
