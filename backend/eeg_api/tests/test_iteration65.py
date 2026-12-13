from pathlib import Path

from django.test import TestCase

from eeg_api.models import MetaDataGroup, PageGroup, Role, SystemSettings
from eeg_api.models.system_settings import OPTIONAL_MODULES

from .test_auth import login, make_user

TASKS = Path(__file__).resolve().parents[3] / 'frontend' / 'src' / 'addons' / 'tasks'


class ReadyContentInPlaceTests(TestCase):
    def test_a_form_editor_without_studies_sees_and_adds_the_questionnaires(self):
        role = Role.objects.create(name='Nur Formulare', permissions={'metadata': 'edit'})
        client = login(make_user('formulare', roles=[role]))
        listing = client.get('/api/templates/')
        self.assertEqual(listing.status_code, 200, listing.data)
        allowed = {pack['id']: pack['allowed'] for pack in listing.data}
        self.assertTrue(allowed['mood'])
        self.assertFalse(allowed['markers'])
        answer = client.post('/api/templates/', {'packs': ['mood']}, format='json')
        self.assertEqual(answer.status_code, 201, answer.data)
        self.assertTrue(MetaDataGroup.objects.filter(name__icontains='Befinden').exists())

    def test_reading_one_area_shows_the_list_but_adding_needs_edit(self):
        reader = login(make_user('leser', role_keys=['analyst']))
        self.assertEqual(reader.get('/api/templates/').status_code, 200)
        self.assertEqual(reader.post('/api/templates/', {'packs': ['markers']}, format='json').status_code, 403)
        nobody = login(make_user('niemand', roles=[Role.objects.create(name='Nichts', permissions={})]))
        self.assertEqual(nobody.get('/api/templates/').status_code, 403)

    def test_an_experiment_tells_the_assistant_its_appointment(self):
        client = login(make_user('lead', role_keys=['study_lead']))
        before = {entry['id']: entry for entry in client.get('/api/templates/experiments/').data}
        self.assertIsNone(before['alpha_eyes']['page_group'])
        answer = client.post('/api/templates/experiments/', {
            'experiment': 'alpha_eyes', 'tasks': {'rest_eeg': {'name': 'Vorlage – Ruhe-EEG', 'html': (TASKS / 'rest-eeg.html').read_text(encoding='utf-8')}}}, format='json')
        self.assertIn(answer.status_code, (200, 201), answer.data)
        after = {entry['id']: entry for entry in answer.data['templates']}
        appointment = PageGroup.objects.get(name__startswith='Vorlage – Experiment: Alpha')
        self.assertEqual(after['alpha_eyes']['page_group'], appointment.id)
        self.assertTrue(after['alpha_eyes']['added'])


class HiddenModulesTests(TestCase):
    def setUp(self):
        self.admin = login(make_user('admin', role_keys=['admin']))

    def test_the_lab_hides_parts_and_every_browser_learns_it(self):
        self.assertEqual(self.admin.get('/api/auth/me/').data['app_settings']['hidden_modules'], [])
        answer = self.admin.put('/api/admin/settings/', {'hidden_modules': ['heartrate', 'biosignals', 'heartrate']},
                                format='json')
        self.assertEqual(answer.status_code, 200, answer.data)
        self.assertEqual(answer.data['hidden_modules'], ['biosignals', 'heartrate'])
        experimenter = login(make_user('anna', role_keys=['experimenter']))
        self.assertEqual(experimenter.get('/api/auth/me/').data['app_settings']['hidden_modules'], ['biosignals', 'heartrate'])
        self.assertEqual(experimenter.get('/api/device-models/').status_code, 200)

    def test_only_known_parts_and_only_with_the_right_to_the_settings(self):
        self.assertEqual(self.admin.put('/api/admin/settings/', {'hidden_modules': ['studies']}, format='json').status_code, 400)
        self.assertEqual(self.admin.put('/api/admin/settings/', {'hidden_modules': 'heartrate'}, format='json').status_code, 400)
        experimenter = login(make_user('anna', role_keys=['experimenter']))
        self.assertEqual(experimenter.put('/api/admin/settings/', {'hidden_modules': ['heartrate']}, format='json').status_code, 403)
        self.assertEqual(SystemSettings.load().hidden_modules, [])

    def test_the_optional_parts_are_the_ones_of_the_page(self):
        page = (TASKS.parents[1] / 'utils' / 'modules.js').read_text(encoding='utf-8')
        for module in OPTIONAL_MODULES:
            self.assertIn(f"id: '{module}'", page)
