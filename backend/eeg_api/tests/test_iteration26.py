import re
import tempfile

from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from eeg_api.management.commands import demo_data
from eeg_api.models import AuditLogEntry, DeviceModel, DeviceModelEEGChannel, EEGChannel, Manufacturer
from eeg_api.services import starter
from eeg_api.services.notifications import render_mail

from .fixtures import logged_in_client
from .test_auth import PASSWORD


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


class MailWordingTests(TestCase):

    INFORMAL = re.compile(r'\b(du|dich|dir|dein\w*|euch|euer\w*)\b', re.IGNORECASE)
    CONTEXT = {'name': 'Anna Beispiel', 'username': 'anna', 'login_url': 'http://lab/login', 'is_subject': True,
               'sender': 'Ben', 'appointment': 'Messung A', 'study': 'Studie X', 'my_data_url': 'http://lab/my-data',
               'app_url': 'http://lab/'}

    def test_german_mails_address_the_reader_formally(self):
        for template in ('account_created', 'password_reset', 'questionnaire_released', 'test'):
            subject, body = render_mail(template, 'de', self.CONTEXT)
            for text in (subject, body):
                self.assertIsNone(self.INFORMAL.search(text), f'{template}: {text[:80]}')
            self.assertRegex(subject + body, r'\b(Sie|Ihr\w*)\b', template)
        subject, body = render_mail('questionnaire_released', 'de', self.CONTEXT)
        self.assertEqual(subject, 'Ein Fragebogen wartet auf Sie')
        self.assertIn('Guten Tag Anna Beispiel,', body)
        self.assertIn('Messung A', body)

    def test_the_english_mails_are_untouched_by_this(self):
        subject, body = render_mail('account_created', 'en', self.CONTEXT)
        self.assertIn('anna', body)
        self.assertNotIn('Guten Tag', body)
