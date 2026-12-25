from django.test import TestCase

from eeg_api.models import (
    Component, ComponentType, MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition, Page, PageComponent, PageGroupPage, Session,
)
from eeg_api.services.session_progress import session_status

from .fixtures import StudyFixtureMixin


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
