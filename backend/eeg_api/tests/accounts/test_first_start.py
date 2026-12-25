import re
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from core.settings import language_of
from eeg_api.management.commands import demo_data
from eeg_api.models import AuditLogEntry, ComponentType, DeviceModel, DeviceModelEEGChannel, EEGChannel, Manufacturer
from eeg_api.services.accounts.accounts import default_language, get_profile
from eeg_api.services.studies import starter
from eeg_api.tests.fixtures import PASSWORD, logged_in_client


class InstallationLanguageTests(SimpleTestCase):

    def test_only_the_two_languages_of_the_app_count(self):
        self.assertEqual(language_of({'EEG_DEFAULT_LANGUAGE': 'en'}), 'en')
        self.assertEqual(language_of({'EEG_DEFAULT_LANGUAGE': ' DE '}), 'de')
        for nothing in ({}, {'EEG_DEFAULT_LANGUAGE': ''}, {'EEG_DEFAULT_LANGUAGE': 'fr'}, {'EEG_DEFAULT_LANGUAGE': 'english'},
                        {'EEG_DEFAULT_LANGUAGE': None}):
            self.assertEqual(language_of(nothing), '', nothing)

    def test_new_accounts_are_german_unless_the_installation_says_otherwise(self):
        with override_settings(EEG_DEFAULT_LANGUAGE=''):
            self.assertEqual(default_language(), 'de')
        with override_settings(EEG_DEFAULT_LANGUAGE='en'):
            self.assertEqual(default_language(), 'en')
        with override_settings(EEG_DEFAULT_LANGUAGE='xx'):
            self.assertEqual(default_language(), 'de')


class LanguageBeforeLoginTests(TestCase):

    def test_everybody_is_told_the_language_of_the_installation(self):
        with override_settings(EEG_DEFAULT_LANGUAGE=''):
            self.assertEqual(APIClient().get('/api/auth/state/').data['default_language'], '')
        with override_settings(EEG_DEFAULT_LANGUAGE='en'):
            state = APIClient().get('/api/auth/state/').data
        self.assertEqual(state['default_language'], 'en')
        self.assertIsNone(state['user'])

    def test_the_first_administrator_keeps_the_language_the_page_was_shown_in(self):
        client = APIClient()
        created = client.post('/api/auth/setup/', {'username': 'anna', 'password': PASSWORD, 'language': 'en'}, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(created.data['language'], 'en')
        self.assertEqual(get_profile(User.objects.get(username='anna')).language, 'en')

    def test_without_a_language_the_first_administrator_gets_the_one_of_the_installation(self):
        with override_settings(EEG_DEFAULT_LANGUAGE='en'):
            created = APIClient().post('/api/auth/setup/', {'username': 'anna', 'password': PASSWORD}, format='json')
        self.assertEqual(created.data['language'], 'en')

    def test_an_unknown_language_is_not_taken_over(self):
        for wrong in ('fr', '', 5, ['en'], None):
            User.objects.all().delete()
            created = APIClient().post('/api/auth/setup/', {'username': 'anna', 'password': PASSWORD, 'language': wrong}, format='json')
            self.assertEqual(created.status_code, 201, (wrong, created.data))
            self.assertEqual(created.data['language'], 'de', wrong)

    def test_accounts_the_administration_creates_start_in_the_language_of_the_installation(self):
        admin = logged_in_client()
        with override_settings(EEG_DEFAULT_LANGUAGE='en'):
            created = admin.post('/api/users/', {'username': 'ben', 'first_name': 'Ben', 'last_name': 'B'}, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(get_profile(User.objects.get(username='ben')).language, 'en')
        admin.post('/api/users/', {'username': 'cem', 'first_name': 'Cem', 'last_name': 'C'}, format='json')
        self.assertEqual(get_profile(User.objects.get(username='cem')).language, 'de')


class FreshInstallationTests(TestCase):

    STANDARD = {'TEXT_BLOCK', 'METADATA_FORM', 'RECORDING_UPLOAD', 'DEVICE_SETUP', 'MEDIA', 'DOCUMENT', 'ADDON', 'PRESENTATION'}

    def test_a_new_database_has_every_standard_component_type_once(self):
        found = list(ComponentType.objects.values_list('identifier', flat=True))
        self.assertEqual(sorted(found), sorted(self.STANDARD), 'Bausteintypen einer neuen Datenbank')
        names = list(ComponentType.objects.values_list('name', flat=True))
        self.assertEqual(len(names), len(set(names)))

    def test_every_type_the_component_page_knows_comes_with_the_database(self):
        page = Path(settings.BASE_DIR).parent / 'frontend' / 'src' / 'utils' / 'studies' / 'componentKinds.js'
        if not page.is_file():
            self.skipTest('ohne Projektordner (installierte Fassung) gibt es die Quelle der Seite nicht')
        known = set(re.findall(r"id: '([A-Z_]+)'", page.read_text(encoding='utf-8')))
        self.assertGreaterEqual(len(known), 5, 'Schreibweise in componentKinds.js geändert?')
        missing = sorted(known - set(ComponentType.objects.values_list('identifier', flat=True)))
        self.assertEqual(missing, [], 'Bausteintypen, die die Seite "Bausteine" kennt, die eine neue Datenbank aber nicht hat '
                                      '(eine Migration wie 0031_standard_component_types ergänzen)')

    def test_the_practice_study_uses_the_types_that_are_there(self):
        before = ComponentType.objects.count()
        created = logged_in_client().post('/api/tutorial/practice/', {}, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(ComponentType.objects.count(), before, 'die Übungsstudie legt keine zweiten Typen an')


def first_administrator():
    client = APIClient()
    created = client.post('/api/auth/setup/', {'username': 'anna', 'password': PASSWORD}, format='json')
    assert created.status_code == 201, created.data
    return client


class StarterDeviceTests(TestCase):

    def test_a_new_installation_starts_with_the_unicorn_and_a_smartwatch(self):
        client = first_administrator()
        self.assertEqual(set(DeviceModel.objects.values_list('name', flat=True)), {'Unicorn Hybrid Black', 'Smartwatch'})
        unicorn = DeviceModel.objects.get(name='Unicorn Hybrid Black')
        self.assertTrue(unicorn.is_eeg and unicorn.is_active)
        self.assertEqual(unicorn.manufacturer.name, 'g.tec')
        channels = list(DeviceModelEEGChannel.objects.filter(device_model=unicorn).order_by('position')
                        .values_list('position', 'eeg_channel__name'))
        self.assertEqual(channels, list(enumerate(['Fz', 'C3', 'Cz', 'C4', 'Pz', 'PO7', 'Oz', 'PO8'], start=1)))
        watch = DeviceModel.objects.get(name='Smartwatch')
        self.assertFalse(watch.is_eeg)
        self.assertEqual(watch.channels.count(), 0)
        listed = client.get('/api/device-models/')
        self.assertEqual(listed.status_code, 200)
        rows = listed.data['results'] if isinstance(listed.data, dict) else listed.data
        self.assertEqual({row['name'] for row in rows}, {'Unicorn Hybrid Black', 'Smartwatch'})

    def test_the_log_says_what_came_with_the_first_account(self):
        first_administrator()
        entry = AuditLogEntry.objects.get(action='setup')
        self.assertEqual(entry.details, {'starter_devices': ['Unicorn Hybrid Black', 'Smartwatch']})

    def test_a_database_that_has_devices_is_left_alone(self):
        DeviceModel.objects.create(name='Labor-EEG 32', is_eeg=True)
        first_administrator()
        self.assertEqual(list(DeviceModel.objects.values_list('name', flat=True)), ['Labor-EEG 32'])
        self.assertFalse(Manufacturer.objects.exists())
        self.assertFalse(EEGChannel.objects.exists())
        self.assertIsNone(AuditLogEntry.objects.get(action='setup').details or None)

    def test_channels_and_a_manufacturer_that_exist_are_used_not_doubled(self):
        Manufacturer.objects.create(name='g.tec', description='aus der alten Liste')
        EEGChannel.objects.create(name='Cz')
        self.assertEqual(starter.add_starter_devices(), ['Unicorn Hybrid Black', 'Smartwatch'])
        self.assertEqual(Manufacturer.objects.count(), 1)
        self.assertEqual(Manufacturer.objects.get().description, 'aus der alten Liste')
        self.assertEqual(EEGChannel.objects.count(), 8)
        self.assertEqual(starter.add_starter_devices(), [], 'ein zweiter Aufruf legt nichts mehr an')
        self.assertEqual(DeviceModel.objects.count(), 2)

    def test_accounts_created_without_the_first_page_get_no_devices(self):
        logged_in_client()
        self.assertFalse(DeviceModel.objects.exists())

    def test_the_devices_are_ordinary_entries_afterwards(self):
        client = first_administrator()
        watch = DeviceModel.objects.get(name='Smartwatch')
        renamed = client.patch(f'/api/device-models/{watch.id}/', {'name': 'Polar-Uhr'}, format='json')
        self.assertEqual(renamed.status_code, 200, renamed.data)
        unicorn = DeviceModel.objects.get(name='Unicorn Hybrid Black')
        self.assertEqual(client.delete(f'/api/device-models/{unicorn.id}/').status_code, 204)
        self.assertEqual(list(DeviceModel.objects.values_list('name', flat=True)), ['Polar-Uhr'])
        self.assertEqual(starter.add_starter_devices(), [])

    def test_the_demo_study_uses_the_unicorn_of_the_installation(self):
        self.assertEqual((demo_data.UNICORN_NAME, demo_data.UNICORN_CHANNELS), (starter.UNICORN, list(starter.UNICORN_CHANNELS)))
        first_administrator()
        with tempfile.TemporaryDirectory(prefix='eeg_demo_media_') as folder, override_settings(MEDIA_ROOT=folder):
            call_command('demo_data', verbosity=0)
        self.assertEqual(DeviceModel.objects.filter(name=starter.UNICORN).count(), 1)
        self.assertEqual(DeviceModelEEGChannel.objects.filter(device_model__name=starter.UNICORN).count(), 8)
