from django.test import TestCase

from eeg_api.models import EventGroupPageGroup, EventPageGroup, PageGroup
from eeg_api.tests.fixtures import StudyFixtureMixin


class PhaseOrderTests(StudyFixtureMixin, TestCase):

    def put_group(self, group, page_groups):
        return self.client.put(f'/api/event-management/groups/{group.id}/', {
            'event': self.event.id, 'name': group.name, 'page_groups': [pg.id for pg in page_groups]
        }, format='json')

    def test_list_order_becomes_phase_order_and_keeps_the_rows(self):
        response = self.put_group(self.group_a, [self.recording_a, self.intro])
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['page_groups'], [self.recording_a.id, self.intro.id])
        phases = EventGroupPageGroup.objects.filter(event_group=self.group_a)
        self.assertEqual([(phase.pk, phase.order) for phase in phases], [(self.phase_a_rec.pk, 1), (self.phase_a_intro.pk, 2)])

    def test_phase_with_sessions_cannot_be_removed(self):
        self.make_session(phase=self.phase_a_rec)
        response = self.put_group(self.group_a, [self.intro])
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error_code'], 'PROTECTED_ERROR')
        self.assertTrue(EventGroupPageGroup.objects.filter(pk=self.phase_a_rec.pk).exists())

    def test_group_can_only_use_page_groups_of_the_study(self):
        foreign = PageGroup.objects.create(name='Not in study')
        response = self.put_group(self.group_a, [self.intro, foreign])
        self.assertEqual(response.status_code, 400)
        self.assertIn('page_groups', response.data)

    def test_new_group_gets_ordered_phases(self):
        response = self.client.post('/api/event-management/groups/', {
            'event': self.event.id, 'name': 'Group C', 'page_groups': [self.recording_b.id, self.intro.id]
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual([p['order'] for p in response.data['phases']], [1, 2])

    def test_page_group_with_sessions_cannot_leave_the_study(self):
        self.make_session(phase=self.phase_b_rec)
        response = self.client.patch(f'/api/events/{self.event.id}/', {
            'page_groups': [self.intro.id, self.recording_a.id]
        }, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertTrue(EventPageGroup.objects.filter(event=self.event, page_group=self.recording_b).exists())
