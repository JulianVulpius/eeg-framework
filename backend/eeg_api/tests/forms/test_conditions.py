import json
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase, TestCase

from eeg_api.models import MetaDataDefinition, MetaDataGroupDefinition, Session
from eeg_api.services.forms.conditions import ConditionError, check_circles, clean_condition, shown_questions
from eeg_api.services.participants.take_home_answers import plan_answer
from eeg_api.services.studies import templates
from eeg_api.tests.fixtures import PlanMixin

CASES = json.loads((Path(__file__).resolve().parents[1] / 'golden' / 'conditions.json').read_text(encoding='utf-8'))['cases']


def as_stored(answer):
    if isinstance(answer, str):
        return answer
    return json.dumps(answer, ensure_ascii=False)


class SharedConditionTests(SimpleTestCase):

    def test_the_server_asks_the_same_questions_as_app_and_file_for_home(self):
        self.assertGreater(len(CASES), 20)
        for case in CASES:
            answers = {'as entered': case['answers'], 'as stored': {key: as_stored(value) for key, value in case['answers'].items()}}
            for kind, given in answers.items():
                with self.subTest(case['name'], answers=kind):
                    self.assertEqual(sorted(shown_questions(case['questions'], given)), case['shown'])


class ConditionTests(PlanMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.smokes = self.question('Do you smoke?', 'BOOLEAN')
        self.amount = self.question('How many a day?')
        self.brand = self.question('Which brand?', 'STRING')
        self.habits = self.form('Habits', self.smokes, self.amount, self.brand)
        self.url = f'/api/metadata/groups/{self.habits.id}/'
        self.conditions = {str(self.amount.id): {'question': self.smokes.id, 'values': ['true']},
                           str(self.brand.id): {'question': self.amount.id, 'min': 10}}

    def test_the_rules(self):
        kinds = {1: 'CHOICE', 2: 'MULTI_CHOICE', 3: 'BOOLEAN', 4: 'SCALE', 5: 'STRING'}
        base = [{'id': key, 'expected_data_type': kind, 'choices': ['a', 'b', 'c']} for key, kind in kinds.items()]

        def asked(condition, answers):
            return 9 in shown_questions([*base, {'id': 9, 'expected_data_type': 'STRING', 'condition': condition}], answers)
        self.assertTrue(asked(None, {}))
        self.assertTrue(asked({'question': 1, 'values': ['a', 'b']}, {1: 'b'}))
        self.assertFalse(asked({'question': 1, 'values': ['a', 'b']}, {1: 'c'}))
        self.assertFalse(asked({'question': 1, 'values': ['a']}, {}))
        self.assertTrue(asked({'question': 2, 'values': ['a']}, {'2': '["c", "a"]'}))
        self.assertTrue(asked({'question': 2, 'values': ['a']}, {'2': ['a']}))
        self.assertFalse(asked({'question': 2, 'values': ['a']}, {'2': []}))
        self.assertTrue(asked({'question': 3, 'values': ['true']}, {3: True}))
        self.assertFalse(asked({'question': 3, 'values': ['true']}, {3: 'false'}))
        self.assertTrue(asked({'question': 4, 'min': 3}, {4: '3'}))
        self.assertFalse(asked({'question': 4, 'min': 3, 'max': 4}, {4: 5}))
        for void in ({'question': 1, 'values': ['gone']}, {'question': 77, 'values': ['a']}, {'question': 5, 'values': ['a']}, {'question': 4}):
            self.assertTrue(asked(void, {}), void)

    def test_a_hidden_question_hides_what_hangs_on_it(self):
        definitions = [{'id': 1, 'expected_data_type': 'BOOLEAN'},
                       {'id': 2, 'expected_data_type': 'INTEGER', 'condition': {'question': 1, 'values': ['true']}},
                       {'id': 3, 'expected_data_type': 'STRING', 'condition': {'question': 2, 'min': 10}}]
        self.assertEqual(shown_questions(definitions, {1: 'true', 2: '12'}), {1, 2, 3})
        self.assertEqual(shown_questions(definitions, {1: 'false', 2: '12'}), {1})
        circle = [{'id': 1, 'expected_data_type': 'BOOLEAN', 'condition': {'question': 2, 'values': ['true']}},
                  {'id': 2, 'expected_data_type': 'BOOLEAN', 'condition': {'question': 1, 'values': ['true']}}]
        self.assertEqual(shown_questions(circle, {}), set())

    def test_wrong_conditions_are_refused(self):
        by_id = {1: {'id': 1, 'expected_data_type': 'CHOICE', 'choices': ['a']}, 2: {'id': 2, 'expected_data_type': 'STRING'},
                 3: {'id': 3, 'expected_data_type': 'INTEGER'}}
        for wrong in ({'question': 9, 'values': ['a']}, {'question': 5}, {'question': 1, 'values': ['x']}, {'question': 2, 'values': ['a']},
                      {'question': 3}, {'question': 3, 'min': 5, 'max': 1}, {'question': [1], 'values': ['a']},
                      {'question': {}, 'values': ['a']}, {'question': 1, 'values': {'a': 1}}, 'x'):
            with self.assertRaises(ConditionError, msg=wrong):
                clean_condition(wrong, 5, by_id)
        with self.assertRaises(ConditionError):
            check_circles({1: {'question': 2}, 2: {'question': 1}})

    def test_the_form_keeps_them_while_it_changes(self):
        ids = [self.smokes.id, self.amount.id, self.brand.id]
        answer = self.client.patch(self.url, {'definitions': ids, 'conditions': self.conditions}, format='json')
        self.assertEqual([question['condition'] for question in answer.data['full_definitions']],
                         [None, self.conditions[str(self.amount.id)], self.conditions[str(self.brand.id)]])
        kept = self.client.patch(self.url, {'definitions': [ids[1], ids[0], ids[2]]}, format='json').data['full_definitions']
        self.assertEqual(kept[0]['condition'], self.conditions[str(self.amount.id)])
        gone = self.client.patch(self.url, {'definitions': ids[1:]}, format='json').data['full_definitions']
        self.assertEqual([question['condition'] for question in gone], [None, self.conditions[str(self.brand.id)]])
        circle = {**self.conditions, str(self.smokes.id): {'question': self.amount.id, 'min': 1}}
        self.assertEqual(self.client.patch(self.url, {'definitions': ids, 'conditions': circle}, format='json').status_code, 400)

    def test_a_session_asks_and_stores_only_what_fits(self):
        self.client.patch(self.url, {'conditions': self.conditions}, format='json')
        block = self.component('METADATA_FORM', 'Habits', {'metadata_group_id': self.habits.id})
        self.page('Start', block)
        session_id = self.launch(self.group_a, self.intro).data['id']

        def save(smokes, amount='', brand=''):
            return self.client.post(f'/api/sessions/{session_id}/save_metadata/', {
                'group_id': self.habits.id, 'component_id': block.id, 'values': [
                    {'definition_id': question.id, 'value': value}
                    for question, value in ((self.smokes, smokes), (self.amount, amount), (self.brand, brand))]}, format='json')

        def stored():
            return self.client.get(f'/api/sessions/{session_id}/saved_metadata/', {'group': self.habits.id, 'component': block.id}).data
        self.assertEqual(set(save('true').data['values']), {str(self.amount.id)})
        self.assertEqual(set(save('true', 12).data['values']), {str(self.brand.id)})
        self.assertEqual(save('true', 12, 'X').status_code, 200)
        self.assertEqual(len(stored()), 3)
        self.assertEqual(save('false', 12, 'X').status_code, 200)
        self.assertEqual(stored(), {self.smokes.id: 'false'})
        self.assertEqual(self.client.get('/api/sessions/status/').json()[str(session_id)]['state'], 'complete')

    def test_an_answer_from_home_clears_what_is_no_longer_asked(self):
        self.client.patch(self.url, {'conditions': self.conditions}, format='json')
        block = self.component('METADATA_FORM', 'Habits', {'metadata_group_id': self.habits.id})
        self.page('Start', block)
        session = Session.objects.get(id=self.launch(self.group_a, self.intro).data['id'])
        self.client.post(f'/api/sessions/{session.id}/save_metadata/', {
            'group_id': self.habits.id, 'component_id': block.id, 'values': [
                {'definition_id': self.smokes.id, 'value': 'true'}, {'definition_id': self.amount.id, 'value': 12},
                {'definition_id': self.brand.id, 'value': 'X'}]}, format='json')
        file = {'answers': {str(block.id): {str(self.smokes.id): 'false', str(self.amount.id): '', str(self.brand.id): ''}}}
        with mock.patch('eeg_api.services.participants.take_home_answers._session_of', return_value=session):
            kept = plan_answer(None, file)['summary']
            plan = plan_answer(None, file, 'overwrite')
        self.assertEqual((kept['kept'], kept['save']), (3, 0))
        self.assertEqual([(value['definition'], value['value']) for value in plan['_to_save'][0].values],
                         [(self.smokes.id, 'false'), (self.amount.id, ''), (self.brand.id, '')])

    def test_a_form_file_and_a_copy_carry_them(self):
        self.client.patch(self.url, {'conditions': self.conditions}, format='json')
        spec = self.client.get(f'{self.url}export/').json()
        self.assertEqual((spec['version'], spec['questions'][2]['condition']), (2, {'question': 2, 'min': 10}))
        copy = self.client.post(f'{self.url}duplicate/', {}, format='json')
        self.assertEqual(copy.status_code, 201, copy.data)
        links = list(MetaDataGroupDefinition.objects.exclude(group=self.habits).order_by('order'))
        self.assertEqual(links[1].condition, {'question': links[0].definition_id, 'values': ['true']})
        self.assertEqual(links[2].condition, {'question': links[1].definition_id, 'min': 10})

    def test_the_templates_use_them(self):
        templates.add_pack('day_form')
        link = MetaDataGroupDefinition.objects.get(definition__name='Welche Medikamente?')
        self.assertEqual(MetaDataDefinition.objects.get(id=link.condition['question']).name, 'Medikamente heute')

    def test_a_question_may_be_long(self):
        text = 'Wie sehr ' * 50
        answer = self.client.post('/api/metadata/definitions/', {'name': text.strip(), 'expected_data_type': 'STRING'}, format='json')
        self.assertEqual((answer.status_code, answer.data.get('name')), (201, text.strip()))
        self.assertEqual(self.client.post('/api/metadata/definitions/', {
            'name': 'x' * 501, 'expected_data_type': 'STRING'}, format='json').status_code, 400)
