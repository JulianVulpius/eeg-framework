from django.test import TestCase
from django.utils import timezone

from eeg_api.models import PresentationRun, TriggerEvent
from eeg_api.tests.fixtures import StudyFixtureMixin


class PresentationRunTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.session = self.make_session()

    def entry(self, sequence, status='confirmed', kind='trigger'):
        return {
            'sequence': sequence, 'kind': kind, 'trigger_value': '1', 'message': f'entry {sequence}',
            'status': status, 'client_time': timezone.now().isoformat(), 'run_elapsed_s': sequence * 0.5,
            'roundtrip_ms': 1.25, 'engine_wall_ns': '1793252884741756200', 'error': None, 'is_warning': False,
        }

    def start_run(self, session=True):
        return self.client.post('/api/presentation-runs/', {
            'session': self.session.id if session else None,
            'playlist_name': 'Music', 'settings': {'photodiode': True}, 'udp_target': '127.0.0.1:1000',
        }, format='json')

    def test_run_lifecycle(self):
        response = self.start_run()
        self.assertEqual(response.status_code, 201)
        run_id = response.data['id']
        self.assertEqual(response.data['status'], 'RUNNING')

        saved = self.client.post(f'/api/presentation-runs/{run_id}/events/',
                                 [self.entry(1, 'pending'), self.entry(2), self.entry(3, kind='event', status='')],
                                 format='json')
        self.assertEqual(saved.status_code, 200)
        self.client.post(f'/api/presentation-runs/{run_id}/events/', [self.entry(1, 'confirmed')], format='json')
        self.assertEqual(TriggerEvent.objects.filter(run_id=run_id).count(), 3)
        self.assertEqual(TriggerEvent.objects.get(run_id=run_id, sequence=1).status, 'confirmed')

        finished = self.client.post(f'/api/presentation-runs/{run_id}/finish/', {'status': 'COMPLETED'}, format='json')
        self.assertEqual(finished.data['status'], 'COMPLETED')
        self.assertEqual(finished.data['trigger_count'], 2)
        self.assertEqual(finished.data['problem_count'], 0)
        self.assertIsNotNone(PresentationRun.objects.get(id=run_id).ended_at)

    def test_export_is_csv(self):
        run_id = self.start_run().data['id']
        self.client.post(f'/api/presentation-runs/{run_id}/events/', [self.entry(1)], format='json')
        response = self.client.get(f'/api/presentation-runs/{run_id}/export/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/csv', response['Content-Type'])
        lines = response.content.decode().strip().splitlines()
        self.assertTrue(lines[1].startswith('sequence;client_time'))
        self.assertEqual(len(lines), 3)
        self.assertRegex(lines[2], r'^1;\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}[+-]')

    def test_report_lists_runs(self):
        run_id = self.start_run().data['id']
        self.client.post(f'/api/presentation-runs/{run_id}/events/', [self.entry(1, 'not_sent')], format='json')
        report = self.client.get(f'/api/sessions/{self.session.id}/report/').data
        self.assertEqual(len(report['presentation_runs']), 1)
        self.assertEqual(report['presentation_runs'][0]['problem_count'], 1)

    def test_test_run_without_session(self):
        self.assertEqual(self.start_run(session=False).status_code, 201)

    def test_runs_are_deleted_with_their_session(self):
        self.start_run()
        self.session.delete()
        self.assertFalse(PresentationRun.objects.exists())
