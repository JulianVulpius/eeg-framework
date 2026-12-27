import json

from django.test import TestCase

from eeg_api.models import (
    MetaDataCategory, MetaDataDefinition, MetaDataGroup, MetaDataGroupCategory, MetaDataGroupDefinition,
)
from eeg_api.serializers import form_file
from eeg_api.tests.fixtures import PlanMixin, login, make_user
from eeg_api.tests.forms.test_question_types import caffeine_question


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
        for content, code in (('kein json', 'not_a_form'), ('[' * 200_000, 'not_a_form'), ({'format': 'other'}, 'not_a_form'),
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
        self.assertIsNotNone(form_file.FORMAT)


class FormCopyAndCategoryTests(TestCase):
    def setUp(self):
        self.admin = make_user('chefin', role_keys=['admin'])
        self.category = MetaDataCategory.objects.create(name='Schlaf')
        self.kind = MetaDataGroupCategory.objects.create(name='Tagesform')
        self.form = MetaDataGroup.objects.create(name='Morgens', description='nach dem Aufstehen', category=self.kind)
        sleep = MetaDataDefinition.objects.create(name='Schlafdauer', expected_data_type='INTEGER', min_value=0,
                                                  max_value=16, category=self.category)
        mood = MetaDataDefinition.objects.create(name='Stimmung', expected_data_type='SCALE', min_value=1, max_value=5)
        MetaDataGroupDefinition.objects.create(group=self.form, definition=sleep, order=1, is_required=True)
        MetaDataGroupDefinition.objects.create(group=self.form, definition=mood, order=2, is_required=False)

    def test_a_copy_uses_the_same_questions_and_keeps_required(self):
        answer = login(self.admin).post(f'/api/metadata/groups/{self.form.id}/duplicate/')
        self.assertEqual(answer.status_code, 201, answer.data)
        self.assertEqual(answer.data['name'], 'Morgens (2)')
        copy = MetaDataGroup.objects.get(pk=answer.data['id'])
        links = list(MetaDataGroupDefinition.objects.filter(group=copy).order_by('order'))
        self.assertEqual([link.definition.name for link in links], ['Schlafdauer', 'Stimmung'])
        self.assertEqual([link.is_required for link in links], [True, False])
        self.assertEqual(MetaDataDefinition.objects.count(), 2)
        self.assertEqual(copy.description, 'nach dem Aufstehen')
        self.assertEqual(copy.category, self.kind)
        second = login(self.admin).post(f'/api/metadata/groups/{self.form.id}/duplicate/')
        self.assertEqual(second.data['name'], 'Morgens (3)')

    def test_only_editing_may_copy(self):
        answer = login(make_user('nur', role_keys=['analyst'])).post(f'/api/metadata/groups/{self.form.id}/duplicate/')
        self.assertEqual(answer.status_code, 403)
        self.assertEqual(login(self.admin).post('/api/metadata/groups/99999/duplicate/').status_code, 404)

    def test_the_category_travels_by_name(self):
        client = login(self.admin)
        data = json.loads(client.get(f'/api/metadata/groups/{self.form.id}/export/').content.decode('utf-8'))
        self.assertEqual([q['category'] for q in data['questions']], ['Schlaf', ''])
        MetaDataGroup.objects.all().delete()
        MetaDataDefinition.objects.all().delete()
        MetaDataCategory.objects.all().delete()
        answer = client.post('/api/metadata/form-import/', {'content': data}, format='json')
        self.assertEqual(answer.status_code, 201, answer.data)
        self.assertEqual(MetaDataDefinition.objects.get(name='Schlafdauer').category.name, 'Schlaf')
        self.assertEqual(MetaDataDefinition.objects.get(name='Stimmung').category.name, 'Aus Datei')
        self.assertEqual(MetaDataGroup.objects.get(name='Morgens').category.name, 'Tagesform')

    def test_a_form_without_category_stays_without_one(self):
        self.form.category = None
        self.form.save()
        answer = login(self.admin).post(f'/api/metadata/groups/{self.form.id}/duplicate/')
        self.assertIsNone(MetaDataGroup.objects.get(pk=answer.data['id']).category)
        self.assertEqual(MetaDataGroupCategory.objects.count(), 1)


class ExchangeFormatTests(PlanMixin, TestCase):

    def test_a_form_without_conditions_stays_readable_for_older_versions(self):
        form = self.form('Plain', self.question('Age'))
        self.assertEqual(json.loads(json.dumps(self.client.get(f'/api/metadata/groups/{form.id}/export/').json()))['version'], 1)
