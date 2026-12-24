from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from eeg_api.models import Event, Role, SubjectProfile, TriggerDefinition, TriggerGroup, TriggerHotkeyMapping

from .fixtures import logged_in_client
from .test_auth import login, make_user


class StudyPeriodTests(TestCase):

    def setUp(self):
        self.client = logged_in_client()
        self.day = timezone.localtime().replace(hour=12, minute=0, second=0, microsecond=0)

    def test_a_study_cannot_end_before_it_begins(self):
        earlier, later = self.day - timedelta(days=1), self.day + timedelta(days=1)
        refused = self.client.post('/api/events/', {'name': 'Neu', 'event_start': self.day, 'event_end': earlier}, format='json')
        self.assertEqual((refused.status_code, list(refused.data)), (400, ['event_end']))
        self.assertFalse(Event.objects.filter(name='Neu').exists())
        same_day = {'name': 'Neu', 'event_start': self.day, 'event_end': self.day - timedelta(hours=2)}
        made = self.client.post('/api/events/', same_day, format='json')
        self.assertEqual(made.status_code, 201, made.data)
        url = f"/api/events/{made.data['id']}/"
        for body in ({'event_end': earlier}, {'event_start': later}):
            answer = self.client.patch(url, body, format='json')
            self.assertEqual((answer.status_code, list(answer.data)), (400, ['event_end']), body)
        for body in ({'event_end': later}, {'event_start': later}, {'event_end': None}, {'event_start': None, 'event_end': earlier}):
            self.assertEqual(self.client.patch(url, body, format='json').status_code, 200, body)

    def test_an_old_study_with_a_wrong_period_can_still_be_renamed(self):
        event = Event.objects.create(name='Alt', event_start=self.day, event_end=self.day - timedelta(days=3))
        self.assertEqual(self.client.patch(f'/api/events/{event.id}/', {'name': 'Umbenannt'}, format='json').status_code, 200)


class BirthdayTests(TestCase):

    def test_a_birthday_lies_in_the_past(self):
        client, today = logged_in_client(), timezone.localdate()
        refused = client.post('/api/subjects/', {'identifier': 'P1', 'birthday': today + timedelta(days=1)}, format='json')
        self.assertEqual((refused.status_code, list(refused.data)), (400, ['birthday']))
        made = client.post('/api/subjects/', {'identifier': 'P1', 'birthday': today}, format='json')
        self.assertEqual(made.status_code, 201, made.data)
        url = f"/api/subjects/{made.data['id']}/"
        self.assertEqual(client.patch(url, {'birthday': today + timedelta(days=1)}, format='json').status_code, 400)
        self.assertEqual(SubjectProfile.objects.get().birthday, today)
        self.assertEqual(client.patch(url, {'birthday': None}, format='json').status_code, 200)


class HotkeyTests(TestCase):

    def test_keys_are_removed_with_the_right_to_edit_and_markers_are_not(self):
        marker = TriggerDefinition.objects.create(name='Start', trigger_character='1')
        group = TriggerGroup.objects.create(name='Marker')
        group.triggers.add(marker)
        key = TriggerHotkeyMapping.objects.create(group=group, definition=marker, key_code='KeyA')
        people = {level: login(make_user(level, roles=[Role.objects.create(name=level, permissions={'triggers': level})]))
                  for level in ('view', 'edit')}
        url = f'/api/triggers/hotkeys/{key.id}/'
        self.assertEqual(people['view'].delete(url).status_code, 403)
        for path in (f'groups/{group.id}', f'definitions/{marker.id}'):
            self.assertEqual(people['edit'].delete(f'/api/triggers/{path}/').status_code, 403, path)
        self.assertEqual(people['edit'].delete(url).status_code, 204)
        self.assertEqual((TriggerHotkeyMapping.objects.count(), TriggerGroup.objects.count(), TriggerDefinition.objects.count()), (0, 1, 1))
