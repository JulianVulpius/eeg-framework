from datetime import date, datetime
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import EventRole, EventStaffAssignment, Role

from .fixtures import StudyFixtureMixin, logged_in_client
from .test_auth import make_user


class LastDayTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.helper = make_user('assist', roles=[Role.objects.create(name='Lesen', key='read', permissions={'studies': 'view'})])
        lead = EventRole.objects.create(event=self.event, name='Leitung', permissions={'studies': 'edit'})
        EventStaffAssignment.objects.create(user=self.helper, role=lead, valid_until=date(2026, 3, 5))

    def rename(self, *moment):
        with mock.patch.object(timezone, 'now', return_value=timezone.make_aware(datetime(*moment))):
            client = logged_in_client(get_user_model().objects.get(pk=self.helper.pk))
            own = client.get('/api/events/mine/').data['own']
            return client.patch(f'/api/events/{self.event.id}/', {'description': 'neu'}, format='json').status_code, own

    def test_a_study_task_counts_until_the_end_of_its_last_day(self):
        self.assertEqual(self.rename(2026, 3, 5, 0, 30), (200, True))
        self.assertEqual(self.rename(2026, 3, 5, 23, 30), (200, True))
        self.assertEqual(self.rename(2026, 3, 6, 0, 30), (403, False))
