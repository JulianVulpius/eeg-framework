import io
import shutil
import tempfile
import zipfile
from pathlib import Path

from django.conf import settings
from django.core import signals
from django.core.management import call_command
from django.db import close_old_connections, connection
from django.test import TestCase, override_settings

from eeg_api.models import AuditLogEntry, Role, SubjectProfile
from eeg_api.services.system import support
from eeg_api.tests.fixtures import login, make_user


class SupportInfoTests(TestCase):

    def test_the_help_package_gets_numbers_and_never_content(self):
        SubjectProfile.objects.create(firstname='Geheimnis', lastname='Traeger', identifier='P-GEHEIM-007')
        out = io.StringIO()
        call_command('support_info', stdout=out)
        text = out.getvalue()
        self.assertIn(f'Version des Programms: {settings.EEG_VERSION}', text)
        self.assertIn('Migrationen:', text)
        self.assertIn(', 0 offen', text, 'in den Tests sind alle Migrationen angewendet')
        self.assertIn('quick_check' if connection.vendor == 'sqlite' else 'Version des Datenbankservers', text)
        self.assertIn('eeg_api.SubjectProfile: 1', text)
        for secret in ('Geheimnis', 'Traeger', 'P-GEHEIM-007', settings.SECRET_KEY):
            self.assertNotIn(secret, text, 'das Hilfepaket nennt Zahlen, nie Inhalte')

    def test_a_folder_that_cannot_be_reached_does_not_stop_the_report(self):
        out = io.StringIO()
        with override_settings(MEDIA_ROOT='x' * 300):
            call_command('support_info', stdout=out)
        self.assertIn('Medien: nicht vorhanden', out.getvalue())
        self.assertIn('Migrationen:', out.getvalue())


class LabNetworkTests(TestCase):
    def test_the_app_learns_the_addresses_for_tablets_only_in_the_lab_network(self):
        client = login(make_user('anna', role_keys=['experimenter']))
        self.assertEqual(client.get('/api/auth/me/').data['lab_network'], {'on': False, 'addresses': [], 'participants': []})
        with override_settings(EEG_LAN=True, EEG_LAN_ADDRESSES=['192.168.1.20', '10.0.0.5'], EEG_APP_PORT=8000):
            shown = client.get('/api/auth/me/').data['lab_network']
            self.assertEqual(shown, {'on': True, 'addresses': ['http://192.168.1.20:8000', 'http://10.0.0.5:8000'], 'participants': []})
            self.assertEqual(client.get('/api/auth/state/').data['user']['lab_network'], shown)
            from rest_framework.test import APIClient
            self.assertIsNone(APIClient().get('/api/auth/state/').data['user'])


def close(response):
    signals.request_finished.disconnect(close_old_connections)
    response.close()
    signals.request_finished.connect(close_old_connections)


class HelpPackageTests(TestCase):
    def test_the_help_package_is_a_download_without_research_data(self):
        client = login(make_user('admin1', role_keys=['admin']))
        response = client.get('/api/admin/help-package/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment; filename="EEG-Framework-Hilfepaket_', response['Content-Disposition'])
        body = b''.join(response.streaming_content)
        close(response)
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            names = archive.namelist()
        self.assertTrue({'uebersicht.txt'} <= set(names), names)
        self.assertTrue(any(name.startswith(('LIESMICH', 'README')) for name in names), names)
        for name in names:
            self.assertFalse(name.endswith(('.sqlite3', '.env', '.xdf', '.zip')), name)
        self.assertTrue(AuditLogEntry.objects.filter(action='help_package_downloaded').exists())

    def test_the_folder_of_the_package_is_removed_after_the_download(self):
        folder = Path(tempfile.mkdtemp(prefix='eeg-hilfepaket-test-'))
        path = support.build_help_package(target=folder)
        self.assertTrue(path.is_file())
        from eeg_api.views.support import _Cleanup
        handle = _Cleanup(open(path, 'rb'), folder)
        self.assertTrue(handle.read(2) == b'PK')
        handle.close()
        self.assertFalse(folder.exists())

    def test_a_role_without_the_administration_gets_no_package(self):
        client = login(make_user('ben', role_keys=['analyst']))
        self.assertEqual(client.get('/api/admin/help-package/').status_code, 403)
        viewer = Role.objects.create(name='Betreuung', key='support', permissions={'settings': 'view'})
        allowed = login(make_user('cara', roles=[viewer]))
        response = allowed.get('/api/admin/help-package/')
        self.assertEqual(response.status_code, 200)
        close(response)


class DemoDataTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.media_root = tempfile.mkdtemp(prefix='eeg_demo_media_')
        cls._settings = override_settings(MEDIA_ROOT=cls.media_root)
        cls._settings.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._settings.disable()
        shutil.rmtree(cls.media_root, ignore_errors=True)

    def test_the_demo_study_is_made_and_removed_with_a_button(self):
        client = login(make_user('admin1', role_keys=['admin']))
        self.assertEqual(client.get('/api/admin/demo-data/').data, {'exists': False, 'name': 'Emotionsstudie 2026'})
        made = client.post('/api/admin/demo-data/', {'action': 'create'}, format='json')
        self.assertEqual(made.status_code, 200, made.data)
        self.assertTrue(made.data['exists'])
        again = client.post('/api/admin/demo-data/', {'action': 'create'}, format='json')
        self.assertEqual((again.status_code, again.data['error_code']), (409, 'DEMO_EXISTS'))
        removed = client.post('/api/admin/demo-data/', {'action': 'delete'}, format='json')
        self.assertEqual(removed.status_code, 200, removed.data)
        self.assertFalse(removed.data['exists'])
        self.assertEqual(AuditLogEntry.objects.filter(action='demo_data').count(), 2)

    def test_nonsense_and_missing_rights_are_refused(self):
        client = login(make_user('admin1', role_keys=['admin']))
        for nonsense in ('', 'drop', ['create'], None, 5):
            self.assertEqual(client.post('/api/admin/demo-data/', {'action': nonsense}, format='json').status_code, 400)
        viewer = Role.objects.create(name='Nur sehen', key='looker', permissions={'settings': 'view'})
        looker = login(make_user('dora', roles=[viewer]))
        self.assertEqual(looker.get('/api/admin/demo-data/').status_code, 200)
        self.assertEqual(looker.post('/api/admin/demo-data/', {'action': 'create'}, format='json').status_code, 403)
