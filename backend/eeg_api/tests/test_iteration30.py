import json

from django.test import TestCase
from rest_framework.test import APIClient

from eeg_api import preferences
from eeg_api.models import MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition, SystemSettings
from eeg_api.serializers.metadata import MetaDataDefinitionSerializer
from eeg_api.services import form_exchange, templates
from eeg_api.services.accounts import get_profile
from eeg_api.services.take_home import _question
from eeg_api.services.utils import normalize_metadata_value

from .test_auth import login, make_user

CAFFEINE = ['Kaffee', 'Tee', 'Energydrink', 'Nichts davon']


def caffeine_question(**extra):
    return MetaDataDefinition.objects.create(name='Koffein', expected_data_type='MULTI_CHOICE', choices=CAFFEINE,
                                             exclusive_choices=['Nichts davon'], **extra)


class ExclusiveChoiceTests(TestCase):
    def test_the_question_keeps_only_options_it_has_in_their_order(self):
        data = {'name': 'Koffein', 'expected_data_type': 'MULTI_CHOICE', 'choices': CAFFEINE,
                'exclusive_choices': ['Nichts davon']}
        serializer = MetaDataDefinitionSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data['exclusive_choices'], ['Nichts davon'])
        wrong = MetaDataDefinitionSerializer(data={**data, 'exclusive_choices': ['Kakao']})
        self.assertFalse(wrong.is_valid())
        self.assertIn('exclusive_choices', wrong.errors)
        everything = MetaDataDefinitionSerializer(data={**data, 'exclusive_choices': CAFFEINE})
        self.assertFalse(everything.is_valid())

    def test_other_types_drop_the_setting(self):
        serializer = MetaDataDefinitionSerializer(data={'name': 'Wahl', 'expected_data_type': 'CHOICE', 'choices': ['a', 'b'],
                                                        'exclusive_choices': ['a']})
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data['exclusive_choices'], [])

    def test_an_answer_that_combines_it_with_others_is_refused(self):
        question = caffeine_question()
        self.assertEqual(normalize_metadata_value(question, ['Nichts davon']), json.dumps(['Nichts davon']))
        self.assertEqual(normalize_metadata_value(question, ['Tee', 'Kaffee']), json.dumps(['Kaffee', 'Tee']))
        with self.assertRaisesMessage(ValueError, 'cannot be combined'):
            normalize_metadata_value(question, ['Kaffee', 'Nichts davon'])

    def test_the_api_returns_it_and_the_home_questionnaire_carries_it(self):
        admin = make_user('chefin', role_keys=['admin'])
        question = caffeine_question()
        answer = login(admin).get(f'/api/metadata/definitions/{question.id}/')
        self.assertEqual(answer.data['exclusive_choices'], ['Nichts davon'])
        self.assertEqual(_question({'id': 1, 'expected_data_type': 'MULTI_CHOICE', 'choices': CAFFEINE,
                                    'exclusive_choices': ['Nichts davon']})['exclusive'], ['Nichts davon'])

    def test_the_caffeine_template_sets_none_of_these_alone(self):
        templates.add_pack('day_form', 'en')
        question = MetaDataDefinition.objects.get(name='Caffeine today')
        self.assertEqual(question.exclusive_choices, ['None of these'])


class LabStandardTests(TestCase):
    def setUp(self):
        self.admin = make_user('chefin', role_keys=['admin'])
        self.anna = make_user('anna', role_keys=['experimenter'])

    def set_standard(self, **values):
        return login(self.admin).put('/api/admin/settings/', {'display_defaults': values}, format='json')

    def test_accounts_without_a_choice_follow_the_standard(self):
        answer = self.set_standard(toast_position='bottom-center', font_scale='large')
        self.assertEqual(answer.status_code, 200, answer.data)
        self.assertEqual(SystemSettings.load().display_defaults, {'toast_position': 'bottom-center', 'font_scale': 'large'})
        me = login(self.anna).get('/api/auth/me/').data
        self.assertEqual(me['preferences']['toast_position'], 'bottom-center')
        self.assertEqual(me['lab_preferences']['font_scale'], 'large')
        self.assertEqual(APIClient().get('/api/auth/state/').data['lab_preferences']['toast_position'], 'bottom-center')

    def test_a_personal_choice_wins_and_one_equal_to_the_standard_is_not_stored(self):
        self.set_standard(toast_position='bottom-center')
        client = login(self.anna)
        client.patch('/api/auth/me/', {'preferences': {'toast_position': 'top-right'}}, format='json')
        self.assertEqual(client.get('/api/auth/me/').data['preferences']['toast_position'], 'top-right')
        client.patch('/api/auth/me/', {'preferences': {'toast_position': 'bottom-center'}}, format='json')
        self.assertNotIn('toast_position', get_profile(self.anna).preferences)
        self.set_standard(toast_position='top-left')
        self.assertEqual(client.get('/api/auth/me/').data['preferences']['toast_position'], 'top-left')

    def test_unknown_values_are_refused_and_defaults_are_not_stored(self):
        answer = self.set_standard(toast_position='middle')
        self.assertEqual(answer.status_code, 400)
        self.assertIn('display_defaults', answer.data)
        self.set_standard(toast_position='top-right', density='compact')
        self.assertEqual(SystemSettings.load().display_defaults, {'density': 'compact'})
        self.assertEqual(preferences.merged({}, {'density': 'compact'})['density'], 'compact')

    def test_only_administrators_set_it(self):
        answer = login(self.anna).put('/api/admin/settings/', {'display_defaults': {'density': 'compact'}}, format='json')
        self.assertEqual(answer.status_code, 403)


class FormFileTests(TestCase):
    def setUp(self):
        self.admin = make_user('chefin', role_keys=['admin'])
        self.form = MetaDataGroup.objects.create(name='Tagesform', description='vor der Messung')
        caffeine = caffeine_question()
        sleep = MetaDataDefinition.objects.create(name='Schlaf (Stunden)', expected_data_type='INTEGER', min_value=0,
                                                  max_value=16)
        MetaDataGroupDefinition.objects.create(group=self.form, definition=sleep, order=1, is_required=True)
        MetaDataGroupDefinition.objects.create(group=self.form, definition=caffeine, order=2, is_required=False)

    def export(self, client=None):
        answer = (client or login(self.admin)).get(f'/api/metadata/groups/{self.form.id}/export/')
        self.assertEqual(answer.status_code, 200)
        self.assertIn('Tagesform.eeg-form.json', answer['Content-Disposition'])
        return json.loads(answer.content.decode('utf-8'))

    def test_the_file_holds_the_form_and_its_questions_without_ids(self):
        data = self.export()
        self.assertEqual(data['format'], 'eeg-framework-form')
        self.assertEqual(data['form']['name'], 'Tagesform')
        self.assertEqual([q['name'] for q in data['questions']], ['Schlaf (Stunden)', 'Koffein'])
        self.assertEqual(data['questions'][1]['exclusive_choices'], ['Nichts davon'])
        self.assertFalse(data['questions'][1]['required'])
        self.assertNotIn('id', json.dumps(data['questions']).replace('"', ' ').split())

    def test_a_dry_run_writes_nothing_and_says_what_would_happen(self):
        data = self.export()
        client = login(self.admin)
        answer = client.post('/api/metadata/form-import/', {'content': json.dumps(data), 'dry_run': True}, format='json')
        self.assertEqual(answer.status_code, 200, answer.data)
        self.assertEqual(answer.data['form'], 'Tagesform (2)')
        self.assertEqual([q['action'] for q in answer.data['questions']], ['reuse', 'reuse'])
        self.assertEqual(MetaDataGroup.objects.count(), 1)

    def test_the_import_uses_equal_questions_and_renames_changed_ones(self):
        data = self.export()
        data['questions'][0]['max_value'] = 20
        answer = login(self.admin).post('/api/metadata/form-import/', {'content': data}, format='json')
        self.assertEqual(answer.status_code, 201, answer.data)
        self.assertEqual([q['action'] for q in answer.data['questions']], ['renamed', 'reuse'])
        form = MetaDataGroup.objects.get(pk=answer.data['id'])
        names = list(MetaDataGroupDefinition.objects.filter(group=form).order_by('order').values_list('definition__name', flat=True))
        self.assertEqual(names, ['Schlaf (Stunden) (2)', 'Koffein'])
        self.assertEqual(MetaDataDefinition.objects.get(name='Schlaf (Stunden)').max_value, 16)

    def test_on_an_empty_installation_everything_is_new(self):
        data = self.export()
        MetaDataGroup.objects.all().delete()
        MetaDataDefinition.objects.all().delete()
        answer = login(self.admin).post('/api/metadata/form-import/', {'content': data}, format='json')
        self.assertEqual(answer.status_code, 201, answer.data)
        self.assertEqual(answer.data['form'], 'Tagesform')
        self.assertEqual(MetaDataDefinition.objects.get(name='Koffein').exclusive_choices, ['Nichts davon'])

    def test_files_that_are_no_form_are_refused_with_a_reason(self):
        client = login(self.admin)
        for content, code in (('kein json', 'not_a_form'), ({'format': 'other'}, 'not_a_form'),
                              ({'format': 'eeg-framework-form', 'version': 99}, 'too_new'),
                              ({'format': 'eeg-framework-form', 'version': 1, 'form': {'name': 'X'}, 'questions': []},
                               'no_questions')):
            answer = client.post('/api/metadata/form-import/', {'content': content}, format='json',
                                 HTTP_ACCEPT_LANGUAGE='de')
            self.assertEqual(answer.status_code, 400)
            self.assertEqual(answer.data['code'], code)
        bad = {'format': 'eeg-framework-form', 'version': 1, 'form': {'name': 'X'},
               'questions': [{'name': 'Wahl', 'type': 'CHOICE', 'choices': ['nur eine']}]}
        answer = client.post('/api/metadata/form-import/', {'content': bad}, format='json')
        self.assertEqual(answer.data['code'], 'bad_questions')
        self.assertFalse(MetaDataGroup.objects.filter(name='X').exists())

    def test_reading_may_export_only_editing_may_import(self):
        analyst = make_user('nur', role_keys=['analyst'])
        client = login(analyst)
        data = self.export(client)
        answer = client.post('/api/metadata/form-import/', {'content': data}, format='json')
        self.assertEqual(answer.status_code, 403)

    def test_the_file_name_is_safe(self):
        from eeg_api.views.form_exchange import file_name
        self.assertEqual(file_name('Tagesform: vor/nach?'), 'Tagesform_vornach.eeg-form.json')
        self.assertEqual(file_name('***'), 'formular.eeg-form.json')
        self.assertIsNotNone(form_exchange.FORMAT)
