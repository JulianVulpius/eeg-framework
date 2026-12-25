from django.test import TestCase

from eeg_api.models import TriggerDefinition, TriggerGroup, TriggerGroupDefinition
from eeg_api.tests.fixtures import logged_in_client


class TriggerValidationTests(TestCase):

    def setUp(self):
        self.client = logged_in_client()
        self.start = TriggerDefinition.objects.create(name='Start', trigger_character='1')
        self.end = TriggerDefinition.objects.create(name='End', trigger_character='2')
        self.song = TriggerDefinition.objects.create(name='Song start', trigger_character='1')

    def test_duplicate_value_in_a_group_is_rejected(self):
        response = self.client.post('/api/triggers/groups/', {
            'name': 'G', 'triggers': [self.start.id, self.song.id]
        }, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('triggers', response.data)

    def test_same_value_in_different_groups_is_fine(self):
        self.assertEqual(self.client.post('/api/triggers/groups/', {'name': 'A', 'triggers': [self.start.id, self.end.id]}, format='json').status_code, 201)
        self.assertEqual(self.client.post('/api/triggers/groups/', {'name': 'B', 'triggers': [self.song.id]}, format='json').status_code, 201)

    def test_changing_a_value_to_a_used_one_is_rejected(self):
        group = TriggerGroup.objects.create(name='G')
        TriggerGroupDefinition.objects.create(group=group, definition=self.start)
        TriggerGroupDefinition.objects.create(group=group, definition=self.end)
        response = self.client.patch(f'/api/triggers/definitions/{self.end.id}/', {'trigger_character': '1'}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_hotkey_needs_a_trigger_of_its_group(self):
        group = TriggerGroup.objects.create(name='G')
        TriggerGroupDefinition.objects.create(group=group, definition=self.start)
        ok = self.client.post('/api/triggers/hotkeys/', {'group': group.id, 'definition': self.start.id, 'key_code': 's'}, format='json')
        self.assertEqual(ok.status_code, 201)
        bad = self.client.post('/api/triggers/hotkeys/', {'group': group.id, 'definition': self.end.id, 'key_code': 'e'}, format='json')
        self.assertEqual(bad.status_code, 400)

    def test_stimulus_trigger_code_is_stored(self):
        response = self.client.post('/api/stimuli/', {'name': 'Happy', 'type': 'CUSTOM', 'trigger_code': ' 11 '}, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['trigger_code'], '11')

    def test_default_roles_must_use_triggers_of_the_group(self):
        ok = self.client.post('/api/triggers/groups/', {
            'name': 'Faces', 'triggers': [self.start.id, self.end.id],
            'default_roles': {'start': self.start.id, 'end': self.end.id}}, format='json')
        self.assertEqual(ok.status_code, 201, ok.data)
        self.assertEqual(ok.data['default_roles'], {'start': self.start.id, 'end': self.end.id})
        bad = self.client.post('/api/triggers/groups/', {
            'name': 'Other', 'triggers': [self.start.id], 'default_roles': {'end': self.end.id}}, format='json')
        self.assertEqual(bad.status_code, 400)
        unknown = self.client.post('/api/triggers/groups/', {
            'name': 'X', 'triggers': [self.start.id], 'default_roles': {'banana': self.start.id}}, format='json')
        self.assertEqual(unknown.status_code, 400)

    def test_removing_a_trigger_drops_its_default_role(self):
        group = self.client.post('/api/triggers/groups/', {
            'name': 'Faces', 'triggers': [self.start.id, self.end.id],
            'default_roles': {'start': self.start.id, 'end': self.end.id}}, format='json').data
        response = self.client.patch(f"/api/triggers/groups/{group['id']}/", {'triggers': [self.start.id]}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(TriggerGroup.objects.get(id=group['id']).default_roles, {'start': self.start.id})
