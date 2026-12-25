from django.test import TestCase

from eeg_api.models import Event, EventGroup, EventSubjectAssignment, SubjectProfile
from eeg_api.tests.fixtures import StudyFixtureMixin, logged_in_client


class AssignmentTests(TestCase):

    def setUp(self):
        self.client = logged_in_client()
        self.event = Event.objects.create(name='Assign Study')
        self.group_a = EventGroup.objects.create(event=self.event, name='A')
        self.group_b = EventGroup.objects.create(event=self.event, name='B')
        self.subject = SubjectProfile.objects.create(identifier='S100')
        self.url = '/api/event-management/subject-assignments/'

    def post(self, group):
        return self.client.post(self.url, {
            'event': self.event.id, 'subject': self.subject.id, 'group': group.id if group else None
        }, format='json')

    def test_joining_a_group_removes_pool_row(self):
        self.assertEqual(self.post(None).status_code, 201)
        self.assertEqual(self.post(self.group_a).status_code, 201)
        rows = EventSubjectAssignment.objects.filter(event=self.event, subject=self.subject)
        self.assertEqual([r.group_id for r in rows], [self.group_a.id])

    def test_subject_can_be_in_two_groups(self):
        self.post(self.group_a)
        self.assertEqual(self.post(self.group_b).status_code, 201)
        self.assertEqual(EventSubjectAssignment.objects.filter(subject=self.subject).count(), 2)

    def test_duplicate_pool_row_is_rejected(self):
        self.post(None)
        self.assertEqual(self.post(None).status_code, 400)

    def test_pool_row_rejected_when_already_in_group(self):
        self.post(self.group_a)
        self.assertEqual(self.post(None).status_code, 400)

    def test_deleting_a_group_puts_its_only_members_back_into_the_pool(self):
        other = SubjectProfile.objects.create(identifier='S101')
        self.post(self.group_a)
        self.post(self.group_b)
        EventSubjectAssignment.objects.create(event=self.event, subject=other, group=self.group_a)

        response = self.client.delete(f'/api/event-management/groups/{self.group_a.id}/')

        self.assertEqual(response.status_code, 204)
        self.assertEqual(
            list(EventSubjectAssignment.objects.filter(subject=self.subject).values_list('group_id', flat=True)),
            [self.group_b.id]
        )
        self.assertEqual(
            list(EventSubjectAssignment.objects.filter(subject=other).values_list('group_id', flat=True)),
            [None]
        )

    def test_deleting_the_event_with_crossover_subjects_works(self):
        self.post(self.group_a)
        self.post(self.group_b)
        self.event.delete()
        self.assertFalse(EventSubjectAssignment.objects.exists())

    def test_same_group_twice_is_rejected(self):
        self.post(self.group_a)
        self.assertEqual(self.post(self.group_a).status_code, 400)


class AssignmentSessionCountTests(StudyFixtureMixin, TestCase):

    def test_session_count_per_group(self):
        self.make_session(phase=self.phase_a_intro)
        self.make_session(phase=self.phase_a_rec)
        rows = self.client.get('/api/event-management/subject-assignments/', {'event': self.event.id}).data
        counts = {row['group']: row['session_count'] for row in rows}
        self.assertEqual(counts, {self.group_a.id: 2, self.group_b.id: 0})

    def test_session_count_after_create(self):
        other = SubjectProfile.objects.create(identifier='S002')
        res = self.client.post('/api/event-management/subject-assignments/', {
            'event': self.event.id, 'subject': other.id, 'group': self.group_a.id
        }, format='json')
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data['session_count'], 0)
