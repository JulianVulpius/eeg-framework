from django.test import TestCase

from eeg_api.models import Stimulus
from eeg_api.tests.fixtures import logged_in_client


class StimulusDurationTests(TestCase):

    def test_millisecond_duration_is_stored(self):
        response = logged_in_client().post('/api/stimuli/', {'name': 'Beep', 'type': 'CUSTOM', 'duration': 0.25}, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertAlmostEqual(Stimulus.objects.get().duration, 0.25)

    def test_negative_duration_is_rejected(self):
        response = logged_in_client().post('/api/stimuli/', {'name': 'Bad', 'type': 'CUSTOM', 'duration': -1}, format='json')
        self.assertEqual(response.status_code, 400)


class StimulusUpdateTests(TestCase):

    def test_category_description_and_duration_can_be_cleared(self):
        from eeg_api.models import StimulusCategory
        client = logged_in_client()
        category = StimulusCategory.objects.create(name='Faces')
        stimulus = Stimulus.objects.create(name='Img', type='CUSTOM', category=category, description='x', duration=2)
        response = client.patch(f'/api/stimuli/{stimulus.id}/',
                                {'name': 'Img', 'category': '', 'description': '', 'duration': ''}, format='multipart')
        self.assertEqual(response.status_code, 200, response.data)
        stimulus.refresh_from_db()
        self.assertIsNone(stimulus.category_id)
        self.assertEqual(stimulus.description or '', '')
        self.assertIsNone(stimulus.duration)


class PlaylistTests(TestCase):

    def test_playlist_needs_at_least_one_stimulus(self):
        client = logged_in_client()
        empty = client.post('/api/playlists/', {'name': 'Empty', 'stimuli': []}, format='json')
        self.assertEqual(empty.status_code, 400)
        self.assertIn('stimuli', empty.data)
        stimulus = Stimulus.objects.create(name='Beep', type='CUSTOM', duration=1)
        ok = client.post('/api/playlists/', {'name': 'One', 'stimuli': [stimulus.id]}, format='json')
        self.assertEqual(ok.status_code, 201, ok.data)
