from django.test import TestCase

from eeg_api.models import MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition, Session
from eeg_api.services.take_home import home_content

from .fixtures import TempMediaMixin
from .test_iteration77 import PlanMixin

NOT_A_SETTING = {'id', 'category', 'created_at', 'changed_at', 'created_by', 'changed_by'}
NOT_IN_THE_FORM = {'id', 'group', 'definition', 'order'}
OWN = [field for field in MetaDataDefinition._meta.concrete_fields if field.name not in NOT_A_SETTING]
IN_FORM = [field for field in MetaDataGroupDefinition._meta.concrete_fields if field.name not in NOT_IN_THE_FORM]
QUESTIONS = [
    {'name': 'Wie wach?', 'description': 'Jetzt gerade', 'expected_data_type': 'SCALE', 'min_value': 1, 'max_value': 9,
     'scale_min_label': 'gar nicht', 'scale_max_label': 'sehr'},
    {'name': 'Schlaf in Stunden', 'expected_data_type': 'FLOAT', 'min_value': 0.5, 'max_value': 23.5},
    {'name': 'Bemerkung', 'expected_data_type': 'STRING', 'max_length': 40},
    {'name': 'Koffein', 'description': 'Seit dem Aufstehen', 'expected_data_type': 'MULTI_CHOICE',
     'choices': ['Tee', 'Kaffee', 'Nichts davon'], 'exclusive_choices': ['Nichts davon']},
    {'name': 'Reihenfolge', 'expected_data_type': 'RANKING', 'choices': ['Rot', 'Grün', 'Blau']},
]
HOME_NAMES = {
    'expected_data_type': 'type', 'is_required': 'required', 'min_value': 'min', 'max_value': 'max', 'exclusive_choices': 'exclusive',
    'scale_min_label': 'min_label', 'scale_max_label': 'max_label'}


def settings_of(row, fields):
    values = {field.name: getattr(row, field.name) for field in fields}
    return {field.name: '' if values[field.name] is None and field.empty_strings_allowed else values[field.name] for field in fields}


class QuestionSnapshotTests(TempMediaMixin, PlanMixin, TestCase):

    def setUp(self):
        super().setUp()
        ids = [self.post('definitions', question)['id'] for question in QUESTIONS]
        form = self.post('groups', {'name': 'Befinden', 'definitions': ids, 'optional_definitions': [ids[2]],
                                    'conditions': {str(ids[1]): {'question': ids[0], 'min': 3}}})
        self.page('Fragen', self.component('METADATA_FORM', 'Befinden', {'metadata_group_id': form['id']}))
        links = MetaDataGroupDefinition.objects.filter(group=form['id']).select_related('definition').order_by('order')
        self.expected = [{'id': link.definition_id, **settings_of(link.definition, OWN), **settings_of(link, IN_FORM)} for link in links]
        self.session = Session.objects.get(pk=self.launch(self.group_a, self.intro).data['id'])

    def post(self, kind, data):
        answer = self.client.post(f'/api/metadata/{kind}/', data, format='json')
        self.assertEqual(answer.status_code, 201, answer.data)
        return answer.data

    def asked(self):
        page, = self.client.get(f'/api/sessions/{self.session.pk}/blueprint/').json()['pages']
        return page['components'][0]['form']['definitions']

    def test_every_setting_of_a_question_has_an_example_here(self):
        for field in (*OWN, *IN_FORM):
            values = [question[field.name] for question in self.expected]
            self.assertTrue([value for value in values if value not in (field.get_default(), '')], f'add a question that uses {field.name}')

    def test_the_session_asks_with_every_setting(self):
        for shown, expected in zip(self.asked(), self.expected, strict=True):
            self.assertEqual({name: shown.get(name, 'missing') for name in expected}, expected)

    def test_the_questionnaire_for_home_asks_with_every_setting(self):
        page, = home_content(self.session.snapshot)['pages']
        for shown, expected in zip(page['components'][0]['questions'], self.expected, strict=True):
            self.assertEqual({name: shown.get(HOME_NAMES.get(name, name), 'missing') for name in expected}, expected)

    def test_a_later_change_does_not_reach_the_started_session(self):
        MetaDataDefinition.objects.update(name='anders', description='', min_value=None, max_value=None, max_length=None, choices=[],
                                          exclusive_choices=[], scale_min_label='', scale_max_label='')
        MetaDataGroupDefinition.objects.update(condition=None, is_required=True)
        MetaDataGroup.objects.update(name='Neu')
        self.test_the_session_asks_with_every_setting()
