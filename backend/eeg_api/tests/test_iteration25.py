import re
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from core.settings import language_of
from eeg_api.models import ComponentType
from eeg_api.services.accounts import default_language, get_profile

from .fixtures import logged_in_client
from .test_auth import PASSWORD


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

    STANDARD = {'TEXT_BLOCK', 'METADATA_FORM', 'RECORDING_UPLOAD', 'DEVICE_SETUP', 'MEDIA', 'DOCUMENT', 'GALLERY', 'ADDON'}

    def test_a_new_database_has_every_standard_component_type_once(self):
        found = list(ComponentType.objects.values_list('identifier', flat=True))
        self.assertEqual(sorted(found), sorted(self.STANDARD), 'Bausteintypen einer neuen Datenbank')
        names = list(ComponentType.objects.values_list('name', flat=True))
        self.assertEqual(len(names), len(set(names)))

    def test_every_type_the_component_page_knows_comes_with_the_database(self):
        page = Path(settings.BASE_DIR).parent / 'frontend' / 'src' / 'views' / 'events' / 'ComponentManagerView.vue'
        if not page.is_file():
            self.skipTest('ohne Projektordner (installierte Fassung) gibt es die Quelle der Seite nicht')
        known = set(re.findall(r"identifier === '([A-Z_]+)'", page.read_text(encoding='utf-8')))
        self.assertGreaterEqual(len(known), 5, 'Schreibweise in ComponentManagerView.vue geändert?')
        missing = sorted(known - set(ComponentType.objects.values_list('identifier', flat=True)))
        self.assertEqual(missing, [], 'Bausteintypen, die die Seite "Bausteine" kennt, die eine neue Datenbank aber nicht hat '
                                      '(eine Migration wie 0031_standard_component_types ergänzen)')

    def test_the_practice_study_uses_the_types_that_are_there(self):
        before = ComponentType.objects.count()
        created = logged_in_client().post('/api/tutorial/practice/', {}, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(ComponentType.objects.count(), before, 'die Übungsstudie legt keine zweiten Typen an')
