import json

from django.test import TestCase

from eeg_api.models import (
    AuditLogEntry, Component, ComponentType, Location, MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition,
    MetaDataGroupInstance, MetaDataValue, Page, PageComponent, PageGroupPage, Role, Session, Stimulus,
)
from eeg_api.services.sessions.session_progress import session_status
from eeg_api.services.signals.stimulus_conditions import StimulusAnswers
from eeg_api.tests.fixture_files import csv_file
from eeg_api.tests.fixture_studies import RegistryFixture
from eeg_api.tests.fixtures import StudyFixtureMixin, login, make_user


class RequiredFormTests(RegistryFixture, TestCase):

    def test_missing_required_forms_of_rows_and_sessions(self):
        ct = self.allow('location', required=True)
        other = Location.objects.create(name='Lab 2')
        status = self.client.post('/api/metadata-instances/required-status/',
                                  {'content_type': ct.id, 'object_ids': [self.location.id, other.id]}, format='json')
        self.assertEqual(status.status_code, 200, status.data)
        self.assertEqual(status.data['required'], [{'id': self.category.id, 'name': 'Zusatz'}])
        self.assertEqual(set(status.data['missing']), {str(self.location.id), str(other.id)})
        self.attach(self.location, [(self.valence, 'positiv')])
        status = self.client.post('/api/metadata-instances/required-status/',
                                  {'content_type': ct.id, 'object_ids': [self.location.id, other.id]}, format='json')
        self.assertEqual(status.data['missing'], {str(other.id): ['Zusatz']})

        self.allow('session', required=True)
        session = self.make_session()
        states = self.client.get('/api/sessions/status/').data
        self.assertEqual(states[str(session.id)]['forms_missing'], ['Zusatz'])
        registry = self.client.get('/api/metadata/registry/').data
        self.assertTrue(all('is_required' in row for row in registry))


class TableFormTests(RegistryFixture, TestCase):

    def setUp(self):
        super().setUp()
        self.allow('stimulus')
        self.face = Stimulus.objects.create(name='Bild A', type='IMAGE', trigger_code='11')
        self.dog = Stimulus.objects.create(name='Bild B', type='IMAGE', trigger_code='12')

    def import_csv(self, text, client=None, **options):
        data = {'file': csv_file(text), 'model': 'stimulus', 'group_id': str(self.form.id), **options}
        return (client or self.client).post('/api/import/table-forms/', data, format='multipart')

    def test_import_by_name_with_option_columns_then_export(self):
        text = ('name;Valenz;Merkmale [Gesicht];Merkmale [Tier];Merkmale [Farbe];Fremd\n'
                'Bild A;positiv;1;0;x\nbild b;negativ;0;1;0\nBild Z;positiv;;;\n')
        check = self.import_csv(text)
        self.assertEqual(check.status_code, 200, check.data)
        self.assertEqual((check.data['summary']['ok'], check.data['summary']['error']), (2, 1))
        self.assertEqual(check.data['rows'][2]['errors'][0]['code'], 'row_unknown')
        self.assertEqual(check.data['ignored_columns'], ['Fremd'])
        self.assertFalse(MetaDataValue.objects.exists())
        self.import_csv(text, dry_run='0')
        instance = MetaDataGroupInstance.objects.get(object_id=self.face.id, group=self.form)
        values = {v.definition.name: v.value for v in instance.values.select_related('definition')}
        self.assertEqual(values, {'Valenz': 'positiv', 'Merkmale': json.dumps(['Gesicht', 'Farbe'])})

        export = self.client.get('/api/metadata/table-forms/', {'model': 'stimulus'})
        self.assertEqual(export.status_code, 200)
        lines = export.content.decode('utf-8-sig').splitlines()
        self.assertEqual(lines[0], 'id;name;Bildmerkmale - Valenz;Bildmerkmale - Merkmale [Gesicht];'
                                   'Bildmerkmale - Merkmale [Tier];Bildmerkmale - Merkmale [Farbe]')
        self.assertIn(f'{self.face.id};Bild A;positiv;1;0;1', lines)
        logged = AuditLogEntry.objects.get(action='export')
        self.assertEqual(logged.details, {'file': 'forms_stimulus_stimulus.csv', 'rows': len(lines) - 1})
        template = self.client.get('/api/import/table-forms/template/', {'model': 'stimulus', 'group_id': self.form.id})
        self.assertIn('id;name;Valenz;Merkmale [Gesicht]', template.content.decode('utf-8-sig'))

    def test_rights_and_unknown_tables(self):
        viewer = make_user('viewer', roles=[Role.objects.create(name='Stimuli lesen', permissions={'stimuli': 'view'})])
        refused = self.import_csv('name;Valenz\nBild A;positiv\n', client=login(viewer))
        self.assertEqual(refused.status_code, 403)
        unknown = self.client.post('/api/import/table-forms/', {'file': csv_file('id\n1\n'), 'model': 'session',
                                                                'group_id': str(self.form.id)}, format='multipart')
        self.assertEqual((unknown.status_code, unknown.data['code']), (400, 'table_unknown'))
        not_allowed = self.client.post('/api/import/table-forms/', {'file': csv_file('id\n1\n'), 'model': 'location',
                                                                    'group_id': str(self.form.id)}, format='multipart')
        self.assertEqual(not_allowed.data['code'], 'form_not_allowed_table')

    def test_biosignal_conditions_from_stimulus_forms(self):
        self.attach(self.face, [(self.valence, 'positiv')])
        self.attach(self.dog, [(self.valence, 'negativ'), (self.tags, '["Tier"]')])
        answers = StimulusAnswers(self.valence.id)
        self.assertEqual(answers.by_name, {'bild a': 'positiv', 'bild b': 'negativ'})
        self.assertEqual(answers.by_code, {'11': 'positiv', '12': 'negativ'})
        self.assertEqual(StimulusAnswers(self.tags.id).by_name, {'bild a': None, 'bild b': 'Tier'})
        data = self.client.get('/api/analysis/biosignals/', {'event': self.event.id, 'stream_type': 'HeartRate',
                                                             'condition_question': self.valence.id}).data
        self.assertEqual(data['grouped_by'], {'id': self.valence.id, 'name': 'Valenz'})
        self.assertIn(self.valence.id, [q['id'] for q in data['stimulus_questions']])


class FormOffersTests(RegistryFixture, TestCase):

    def test_a_table_offers_the_forms_of_its_category_and_knows_which_are_used(self):
        kind = self.allow('location').id
        offered = self.client.get('/api/metadata/groups/available-for-table/', {'content_type': kind}).data
        self.assertEqual([form['name'] for form in offered], ['Bildmerkmale'])
        self.assertEqual(self.client.get('/api/metadata/groups/available-for-table/').status_code, 400)
        self.attach(self.location, [(self.valence, 'positiv')])
        used = self.client.get('/api/metadata-instances/used-ids/', {'content_type': kind}).data
        self.assertEqual(used, {'group_ids': [self.form.id], 'definition_ids': [self.valence.id]})
        self.assertEqual(self.client.get('/api/metadata-instances/used-ids/').data, {'group_ids': [], 'definition_ids': []})


class SubjectFormTests(RegistryFixture, TestCase):

    def test_subject_forms_need_the_subjects_right(self):
        ct = self.allow('subjectprofile')
        self.attach(self.subject, [(self.valence, 'positiv')])
        stimuli_only = make_user('stim', roles=[Role.objects.create(name='Stimuli', permissions={'stimuli': 'edit'})])
        client = login(stimuli_only)
        self.assertEqual(client.get('/api/metadata-instances/', {'content_type': ct.id,
                                                                 'object_id': self.subject.id}).data, [])
        self.assertFalse(client.get('/api/metadata-instances/has-any/', {'content_type': ct.id}).data['has_metadata'])
        self.assertEqual(client.get('/api/metadata-instances/used-ids/', {'content_type': ct.id}).data, {'group_ids': [], 'definition_ids': []})
        self.assertEqual(client.post('/api/metadata-instances/search/', {'content_type': ct.id, 'rules': []},
                                     format='json').data, [])
        self.assertEqual(client.get('/api/metadata/table-forms/', {'model': 'subjectprofile'}).status_code, 403)
        team = make_user('team', roles=[Role.objects.create(name='Probanden', permissions={'subjects': 'edit'})])
        listed = login(team).get('/api/metadata-instances/', {'content_type': ct.id, 'object_id': self.subject.id})
        self.assertEqual(len(listed.data), 1)

    def test_subject_account_sees_its_forms(self):
        self.allow('subjectprofile')
        self.attach(self.subject, [(self.valence, 'negativ')])
        account = make_user('s001')
        self.subject.user = account
        self.subject.save()
        data = login(account).get('/api/my/data/').data
        self.assertEqual(data['forms'][0]['form'], 'Bildmerkmale')
        self.assertEqual(data['forms'][0]['answers'], [{'question': 'Valenz', 'data_type': 'CHOICE', 'value': 'negativ'}])


class UnansweredQuestionTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        form_type = ComponentType.objects.get_or_create(identifier='METADATA_FORM', defaults={'name': 'Form'})[0]
        self.coffee = MetaDataDefinition.objects.create(name='Coffee', expected_data_type='BOOLEAN')
        self.order = MetaDataDefinition.objects.create(name='Order', expected_data_type='RANKING', choices=['A', 'B', 'C'])
        self.form = MetaDataGroup.objects.create(name='Before')
        for number, definition in enumerate((self.coffee, self.order), start=1):
            MetaDataGroupDefinition.objects.create(group=self.form, definition=definition, order=number)
        self.component = Component.objects.create(name='Questionnaire', component_type=form_type, parameter={'metadata_group_id': self.form.id})
        page = Page.objects.create(name='Start', scope='ALL')
        PageComponent.objects.create(page=page, component=self.component, order=1)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=1)
        self.session_id = self.launch(self.group_a, self.intro).data['id']

    def save(self, coffee, order):
        return self.client.post(f'/api/sessions/{self.session_id}/save_metadata/', {
            'group_id': self.form.id, 'component_id': self.component.id,
            'values': [{'definition_id': self.coffee.id, 'value': coffee}, {'definition_id': self.order.id, 'value': order}],
        }, format='json')

    def test_a_required_yes_no_or_ranking_without_an_answer_is_refused(self):
        refused = self.save('', [])
        self.assertEqual(refused.status_code, 400)
        self.assertEqual(set(refused.data['values']), {str(self.coffee.id), str(self.order.id)})
        self.assertEqual(self.save('false', ['B', 'A', 'C']).status_code, 200)
        self.assertEqual(session_status(Session.objects.get(id=self.session_id))['state'], 'complete')

    def test_an_optional_one_stays_empty_and_is_not_no(self):
        MetaDataGroupDefinition.objects.filter(group=self.form).update(is_required=False)
        self.client.post(f'/api/sessions/{self.session_id}/reset/', {}, format='json')
        self.assertEqual(self.save('', []).status_code, 200)
        saved = self.client.get(f'/api/sessions/{self.session_id}/saved_metadata/', {'group': self.form.id, 'component': self.component.id}).data
        self.assertFalse(any(saved.values()), saved)

    def test_the_running_session_knows_the_identifier_for_the_team(self):
        blueprint = self.client.get(f'/api/sessions/{self.session_id}/blueprint/').data
        self.assertEqual(blueprint['subject_identifier'], self.subject.identifier)
