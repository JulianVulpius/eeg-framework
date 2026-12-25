from django.test import TestCase
from rest_framework.test import APIClient

from eeg_api.models import Session
from eeg_api.tests.fixtures import PASSWORD, WorkflowFixture


class FinishTests(WorkflowFixture, TestCase):

    def test_a_session_of_texts_is_finished_at_its_end_and_not_before(self):
        self.page(self.component('TEXT_BLOCK', 'Hello', {'text': 'Hello'}))
        session_id = self.launch(self.group_a, self.intro).data['id']
        self.assertNotEqual(self.state(session_id), 'complete')
        answer = self.client.post(f'/api/sessions/{session_id}/finish/')
        self.assertEqual((answer.status_code, answer.data['state']), (200, 'complete'))
        self.assertEqual(self.state(session_id), 'complete')
        first = Session.objects.get(id=session_id).finished_at
        self.client.post(f'/api/sessions/{session_id}/finish/')
        self.assertEqual(Session.objects.get(id=session_id).finished_at, first)

    def test_the_end_cannot_be_written_from_outside(self):
        session = self.make_session()
        self.client.patch(f'/api/sessions/{session.id}/', {'finished_at': '2020-01-01T00:00:00Z'}, format='json')
        session.refresh_from_db()
        self.assertIsNone(session.finished_at)


class SubjectFinishTests(WorkflowFixture, TestCase):

    def test_a_subject_finishes_only_the_own_session(self):
        self.page(self.component('TEXT_BLOCK', 'Hello', {'text': 'Hello'}), scope='SUBJECT')
        mine = self.launch(self.group_a, self.intro, subject_entry=True).data['id']
        other = self.launch(self.group_b, self.intro).data['id']
        password = self.client.post(f'/api/subjects/{self.subject.id}/account/', {'mode': 'new'}, format='json').data['initial_password']
        subject = APIClient()
        subject.post('/api/auth/login/', {'username': 'S001', 'password': password}, format='json')
        subject.post('/api/auth/change-password/', {'old_password': password, 'new_password': PASSWORD}, format='json')
        self.assertEqual(subject.post(f'/api/sessions/{mine}/finish/').status_code, 200)
        self.assertIn(subject.post(f'/api/sessions/{other}/finish/').status_code, (403, 404))
