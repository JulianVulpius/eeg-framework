from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.contenttypes.models import ContentType
from django.test import SimpleTestCase, TestCase
from rest_framework.exceptions import ValidationError

from eeg_api.models import (EventSubjectAssignment, MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition,
                            MetaDataGroupInstance, MetaDataValue, Session, SubjectProfile)
from eeg_api.permission_check import _target_area_from_request
from eeg_api.permissions import scope_from_data
from eeg_api.query_params import body_id, body_ids, body_text
from eeg_api.services.study_analysis import QUESTION_HEADER, condition_answers, question_rows, question_stats

from .fixtures import StudyFixtureMixin
from .test_auth import login, make_user


def form(name, *definitions):
    group = MetaDataGroup.objects.create(name=name)
    for order, definition in enumerate(definitions, start=1):
        MetaDataGroupDefinition.objects.create(group=group, definition=definition, order=order, is_required=False)
    return group


def answer(target, group, **values_by_definition):
    instance = MetaDataGroupInstance.objects.create(group=group, content_type=ContentType.objects.get_for_model(target),
                                                    object_id=target.id)
    for definition, value in values_by_definition['values'].items():
        MetaDataValue.objects.create(instance=instance, definition=definition, value=value)
    return instance


class ConditionFixture(StudyFixtureMixin):

    def setUp(self):
        super().setUp()
        self.points = MetaDataDefinition.objects.create(name='Punkte', expected_data_type='INTEGER')
        self.mood = MetaDataDefinition.objects.create(name='Stimmung', expected_data_type='CHOICE',
                                                      choices=['gut', 'schlecht'])
        self.hand = MetaDataDefinition.objects.create(name='Händigkeit', expected_data_type='CHOICE',
                                                      choices=['links', 'rechts'])
        self.condition = MetaDataDefinition.objects.create(name='Bedingung', expected_data_type='CHOICE',
                                                           choices=['A', 'B'])
        self.when = MetaDataDefinition.objects.create(name='Termin', expected_data_type='DATE')
        self.questionnaire = form('Fragebogen', self.points, self.mood)
        self.subject_form = form('Angaben', self.hand, self.when)
        self.session_form = form('Protokoll', self.condition)
        self.sessions = []
        hands = ['rechts', 'links', 'rechts', None]
        conditions = ['A', 'B', 'A', None]
        for number, (hand, condition) in enumerate(zip(hands, conditions), start=1):
            subject = self.subject if number == 1 else SubjectProfile.objects.create(identifier=f'S00{number}')
            if number > 1:
                EventSubjectAssignment.objects.create(event=self.event, subject=subject, group=self.group_a)
            session = self.make_session(phase=self.phase_a_intro, subject=subject)
            answer(session, self.questionnaire, values={self.points: str(number * 10), self.mood: 'gut'})
            if hand:
                answer(subject, self.subject_form, values={self.hand: hand, self.when: '2026-01-01'})
            if condition:
                answer(session, self.session_form, values={self.condition: condition})
            self.sessions.append(session)

    def stats(self, condition=None, subject_forms=True):
        return question_stats(Session.objects.filter(pk__in=[s.pk for s in self.sessions]).order_by('id'),
                              condition, subject_forms)


class QuestionConditionTests(ConditionFixture, TestCase):

    def cells(self, data, question):
        item = next(q for q in data['questions'] if q['question'] == question)
        return {cell['condition']: cell for cell in item['cells']}, item['total']

    def test_split_by_an_answer_of_the_subjects_forms(self):
        data = self.stats((self.hand.id, 'subject'))
        cells, total = self.cells(data, 'Punkte')
        self.assertEqual(list(cells), ['links', 'rechts', ''])
        self.assertEqual((cells['links']['n'], cells['links']['mean']), (1, 20.0))
        self.assertEqual((cells['rechts']['n'], cells['rechts']['mean']), (2, 20.0))
        self.assertEqual(cells['']['n'], 1)
        self.assertEqual(total['n'], 4)
        self.assertEqual(cells['rechts']['group'], '')
        self.assertEqual(data['grouped_by']['name'], 'Händigkeit')
        self.assertEqual((data['grouped_by']['answers'], data['grouped_by']['without_answer']), (2, 1))

    def test_split_by_an_answer_of_a_session_form(self):
        data = self.stats((self.condition.id, 'session'))
        cells, _ = self.cells(data, 'Stimmung')
        self.assertEqual(list(cells), ['A', 'B', ''])
        self.assertEqual(cells['A']['counts'], {'gut': 2, 'schlecht': 0})

    def test_without_condition_the_groups_stay(self):
        data = self.stats()
        cells, _ = self.cells(data, 'Punkte')
        self.assertEqual(list(cells), [None])
        item = next(q for q in data['questions'] if q['question'] == 'Punkte')
        self.assertEqual(item['cells'][0]['group'], 'Placebo')
        self.assertIsNone(data['grouped_by'])

    def test_offered_conditions(self):
        offered = {(q['name'], q['source']) for q in self.stats()['condition_questions']}
        self.assertIn(('Händigkeit', 'subject'), offered)
        self.assertIn(('Bedingung', 'session'), offered)
        self.assertIn(('Punkte', 'session'), offered)
        self.assertNotIn(('Termin', 'subject'), offered)
        hidden = {q['source'] for q in self.stats(subject_forms=False)['condition_questions']}
        self.assertEqual(hidden, {'session'})

    def test_a_newer_form_wins(self):
        answer(self.subject, self.subject_form, values={self.hand: 'links'})
        answers = condition_answers(self.sessions, self.hand.id, 'subject')
        self.assertEqual(answers[self.sessions[0].id], 'links')

    def test_csv_has_the_condition_as_last_column(self):
        self.assertEqual(QUESTION_HEADER[-1], 'condition')
        rows = list(question_rows(self.stats((self.hand.id, 'subject'))))
        conditions = {row[-1] for row in rows if row[1] == 'Punkte'}
        self.assertEqual(conditions, {'links', 'rechts', '(no answer)', ''})
        plain = {row[-1] for row in question_rows(self.stats())}
        self.assertEqual(plain, {''})


class QuestionConditionApiTests(ConditionFixture, TestCase):

    def get(self, client=None, **params):
        return (client or self.client).get('/api/analysis/study/', {'event': self.event.id, **params})

    def test_api_and_csv(self):
        data = self.get(condition_question=self.hand.id, condition_from='subject').data['questions']
        self.assertEqual(data['grouped_by']['source'], 'subject')
        csv_text = self.get(condition_question=self.hand.id, condition_from='subject', download='questions')
        self.assertIn(';rechts\r\n', csv_text.content.decode('utf-8-sig'))

    def test_nonsense_is_refused_politely(self):
        self.assertEqual(self.get(condition_question='abc').status_code, 400)
        response = self.get(condition_question=self.hand.id, condition_from='planet')
        self.assertEqual((response.status_code, response.data['parameter']), (400, 'condition_from'))

    def test_subject_forms_need_the_right_to_read_them(self):
        with patch('eeg_api.views.analysis.hidden_form_tables', return_value={'subjectprofile'}):
            refused = self.get(condition_question=self.hand.id, condition_from='subject')
            self.assertEqual(refused.status_code, 403)
            allowed = self.get(condition_question=self.condition.id, condition_from='session')
            self.assertEqual(allowed.status_code, 200, allowed.data)
            self.assertNotIn('subject', {q['source'] for q in allowed.data['questions']['condition_questions']})
        analyst = login(make_user('cond-analyst', ['analyst']))
        self.assertEqual(self.get(analyst, condition_question=self.hand.id, condition_from='subject').status_code, 200)


NONSENSE = ('undefined', '1.5', '-1', '\u00b2', '1e3', '99999999999999999999', ['x'], {'x': 1}, True, 7.5)


class BodyValueTests(SimpleTestCase):

    def test_record_numbers(self):
        self.assertEqual(body_id({'group_id': 7}, 'group_id'), 7)
        self.assertEqual(body_id({'group_id': ' 12 '}, 'group_id'), 12)
        self.assertIsNone(body_id({}, 'group_id'))
        self.assertIsNone(body_id({'group_id': ''}, 'group_id'))
        for value in NONSENSE:
            with self.assertRaises(ValidationError, msg=repr(value)) as refused:
                body_id({'group_id': value}, 'group_id')
            self.assertEqual(refused.exception.detail['parameter'], 'group_id')
        with self.assertRaises(ValidationError):
            body_id({}, 'group_id', required=True)

    def test_lists_of_record_numbers(self):
        self.assertEqual(body_ids({'object_ids': [3, '4']}, 'object_ids'), [3, 4])
        self.assertIsNone(body_ids({}, 'object_ids'))
        for value in ('3,4', {'a': 1}, [3, 'x'], [None], [[1]], [True]):
            with self.assertRaises(ValidationError, msg=repr(value)):
                body_ids({'object_ids': value}, 'object_ids')

    def test_texts(self):
        self.assertEqual(body_text({'to': 'a@b.de'}, 'to'), 'a@b.de')
        self.assertEqual(body_text({'to': 5}, 'to'), '5')
        self.assertEqual(body_text({}, 'to', default='x'), 'x')
        for value in (['x'], {'x': 1}):
            with self.assertRaises(ValidationError):
                body_text({'to': value}, 'to')
        self.assertEqual(body_text(None, 'to'), '')


class ScopeFromNonsenseTests(TestCase):

    def test_nonsense_finds_no_study(self):
        for value in NONSENSE:
            data = {key: value for key in ('session', 'content_type', 'object_id', 'phase', 'event_group',
                                           'event_group_id', 'group', 'role', 'event')}
            self.assertIsNone(scope_from_data(data), repr(value))
            request = SimpleNamespace(data={'content_type': value})
            self.assertIsNone(_target_area_from_request(request), repr(value))
        self.assertIsNone(scope_from_data(['not', 'a', 'dict']))
