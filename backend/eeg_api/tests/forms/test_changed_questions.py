import csv
import io

from django.test import TestCase

from eeg_api.models import (
    EventSubjectAssignment, MetaDataDefinition, MetaDataGroupDefinition, MetaDataValue, Session, SubjectProfile,
)
from eeg_api.services.analysis.analysis_table import answers_table
from eeg_api.services.forms.answer_values import normalize_metadata_value
from eeg_api.tests.fixtures import PlanMixin


class ChangedQuestionTests(PlanMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.often = self.question('Sport', 'CHOICE', choices=['nie', 'taeglich'])
        self.which = self.question('Sportart', 'STRING')
        self.group = self.form('Alltag', self.often, self.which, required=False).id
        self.form_part = self.component('METADATA_FORM', 'Alltag', {'metadata_group_id': self.group})
        self.page('Seite', self.form_part)

    def session(self):
        return self.launch(self.group_a, self.intro).json()['id']

    def save(self, session, **answers):
        ids = {'often': self.often.id, 'which': self.which.id}
        return self.save_values(session, {ids[name]: value for name, value in answers.items()})

    def save_values(self, session, values):
        return self.client.post(f'/api/sessions/{session}/save_metadata/', {
            'group_id': self.group, 'component_id': self.form_part.id,
            'values': [{'definition_id': question, 'value': value} for question, value in values.items()]}, format='json')

    def stored(self, session):
        return dict(MetaDataValue.objects.filter(instance__object_id=session).values_list('definition__name', 'value'))

    def table(self):
        text = self.client.get('/api/export/sessions/', {'layout': 'wide'}).content.decode('utf-8-sig')
        return {int(row['session_id']): row for row in csv.DictReader(io.StringIO(text), delimiter=';')}

    def test_the_export_reads_an_old_answer_like_the_question_was_asked(self):
        old = self.session()
        self.assertEqual(self.save(old, often='taeglich').status_code, 200)
        self.client.patch(f'/api/metadata/definitions/{self.often.id}/',
                          {'expected_data_type': 'MULTI_CHOICE', 'choices': ['nie', 'taeglich']}, format='json')
        row = self.table()[old]
        self.assertIn('taeglich', row.values())
        self.assertFalse([name for name in row if name.endswith('[taeglich]') and row[name]])

    def test_a_renamed_option_is_no_answer_of_old_sessions_and_the_condition_follows(self):
        self.client.patch(f'/api/metadata/definitions/{self.often.id}/', {'expected_data_type': 'MULTI_CHOICE'}, format='json')
        MetaDataGroupDefinition.objects.filter(group_id=self.group, definition=self.which).update(
            condition={'question': self.often.id, 'values': ['taeglich']})
        old = self.session()
        self.save(old, often=['nie'])
        answer = self.client.patch(f'/api/metadata/definitions/{self.often.id}/', {'choices': ['nie', 'täglich']}, format='json')
        self.assertEqual(answer.status_code, 200, answer.data)
        condition = MetaDataGroupDefinition.objects.get(group_id=self.group, definition=self.which).condition
        self.assertEqual(condition, {'question': self.often.id, 'values': ['täglich']})
        other = self.launch(self.group_b, self.intro).json()['id']
        self.save(other, often=['täglich'])
        rows = self.table()
        cells = {name.split('[')[1].rstrip(']'): (rows[old][name], rows[other][name]) for name in rows[old] if '[' in name}
        self.assertEqual(cells, {'nie': ('1', '0'), 'taeglich': ('0', ''), 'täglich': ('', '1')})

    def test_only_a_renamed_option_changes_the_condition(self):
        link = MetaDataGroupDefinition.objects.get(group_id=self.group, definition=self.which)
        link.condition = {'question': self.often.id, 'values': ['taeglich']}
        link.save()
        self.client.patch(f'/api/metadata/definitions/{self.often.id}/', {'choices': ['taeglich', 'nie']}, format='json')
        self.client.patch(f'/api/metadata/definitions/{self.often.id}/', {'choices': ['taeglich', 'nie', 'oft']}, format='json')
        link.refresh_from_db()
        self.assertEqual(link.condition['values'], ['taeglich'])

    def test_answers_that_are_not_sent_stay(self):
        session = self.session()
        self.save(session, often='nie', which='Laufen')
        self.assertEqual(self.save(session, often='taeglich').status_code, 200)
        self.assertEqual(self.stored(session), {'Sport': 'taeglich', 'Sportart': 'Laufen'})

    def test_a_required_answer_counts_when_it_is_already_stored(self):
        MetaDataGroupDefinition.objects.filter(group_id=self.group).update(is_required=True)
        session = self.session()
        self.assertEqual(self.save(session, often='nie').status_code, 400)
        self.assertEqual(self.save(session, often='nie', which='Laufen').status_code, 200)
        self.assertEqual(self.save(session, often='taeglich').status_code, 200)
        self.assertEqual(self.save(session, which='').status_code, 400)

    def test_a_question_deleted_meanwhile_does_not_stop_the_page(self):
        MetaDataGroupDefinition.objects.filter(group_id=self.group).update(is_required=True)
        session = self.session()
        gone = self.which.id
        MetaDataDefinition.objects.get(pk=gone).delete()
        answer = self.client.post(f'/api/sessions/{session}/save_metadata/', {
            'group_id': self.group, 'component_id': self.form_part.id,
            'values': [{'definition_id': self.often.id, 'value': 'nie'}, {'definition_id': gone, 'value': 'Laufen'}]}, format='json')
        self.assertEqual((answer.status_code, list(answer.data['values'])), (400, [str(gone)]), 'the lost answer has to be named')
        self.assertEqual(self.stored(session), {'Sport': 'nie'})
        self.assertEqual(self.save_values(session, {self.often.id: 'taeglich', gone: ''}).status_code, 200)
        shown = self.client.get(f'/api/sessions/{session}/blueprint/').data['pages'][0]['components'][0]['form']['definitions']
        self.assertEqual([question['id'] for question in shown], [self.often.id])

    def test_questions_that_hung_on_a_deleted_one_do_not_stop_the_page_either(self):
        links = MetaDataGroupDefinition.objects.filter(group_id=self.group)
        links.update(is_required=True)
        links.filter(definition=self.which).update(condition={'question': self.often.id, 'values': ['taeglich']})
        session = self.session()
        self.often.delete()
        self.assertEqual(self.save_values(session, {self.which.id: ''}).status_code, 200)
        self.assertEqual(self.save_values(session, {self.which.id: 'Laufen'}).status_code, 200)
        self.assertEqual(self.stored(session), {'Sportart': 'Laufen'})
        self.assertEqual(self.client.get('/api/sessions/status/').json()[str(session)]['state'], 'complete')

    def test_the_position_of_the_appointment_is_the_one_of_the_day(self):
        session = self.session()
        self.phase_a_intro.order = 9
        self.phase_a_intro.save()
        self.assertEqual(self.table()[session]['phase_order'], '1')

    def test_an_appointment_that_moved_stays_one_column_of_the_analysis(self):
        old = self.session()
        self.save(old, often='nie')
        self.client.patch(f'/api/event-management/groups/{self.group_a.id}/',
                          {'page_groups': [self.recording_a.id, self.intro.id]}, format='json')
        self.subject = SubjectProfile.objects.create(identifier='S002')
        EventSubjectAssignment.objects.create(event=self.event, subject=self.subject, group=self.group_a)
        self.save(self.session(), often='taeglich')
        data = self.client.get('/api/analysis/study/', {'event': self.event.id}).data['questions']
        self.assertEqual([(cell['phase_order'], cell['n']) for cell in data['questions'][0]['cells']], [(2, 2)])
        self.assertEqual([row['phase_order'] for row in answers_table(Session.objects.all())['rows']], [2, 2])


class WholeNumberTests(TestCase):

    def test_a_thousands_separator_is_refused_instead_of_making_one_out_of_a_thousand(self):
        question = MetaDataDefinition(name='Schritte', expected_data_type='INTEGER')
        for text in ('1.000', '1,000', '-12.500', '1.000.000', ' 7.500 '):
            with self.assertRaises(ValueError, msg=text):
                normalize_metadata_value(question, text)
        for text, value in (('1000', '1000'), ('7.0', '7'), ('1000.0', '1000'), (12.0, '12'), ('7,00', '7')):
            self.assertEqual(normalize_metadata_value(question, text), value)
