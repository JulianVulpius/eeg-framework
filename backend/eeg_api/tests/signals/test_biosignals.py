import csv
import io
import zipfile
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (
    BiosignalSample, BiosignalStream, DeviceInstance, Modality, PresentationRun, Session, TriggerEvent,
)
from eeg_api.tests.fixtures import StudyFixtureMixin


class BiosignalTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.session = self.make_session()
        self.hr, _ = Modality.objects.get_or_create(identifier='HR', defaults={'name': 'Heart rate', 'unit': 'bpm'})
        self.start = timezone.now() - timedelta(minutes=5)

    def start_stream(self, **extra):
        payload = {'session': self.session.id, 'modality': self.hr.id, 'source': 'Smartwatch (live)',
                   'started_at': self.start.isoformat(), **extra}
        return self.client.post('/api/biosignal-streams/', payload, format='json')

    def samples(self, count, offset_s=0, step_s=1.0):
        return [{'timestamp': (self.start + timedelta(seconds=offset_s + i * step_s)).isoformat(),
                 'value': 60 + (i % 10)} for i in range(count)]

    def test_recording_lifecycle(self):
        response = self.start_stream()
        self.assertEqual(response.status_code, 201, response.data)
        stream_id = response.data['id']
        self.assertEqual(response.data['unit'], self.hr.unit)

        saved = self.client.post(f'/api/biosignal-streams/{stream_id}/samples/', self.samples(20), format='json')
        self.assertEqual(saved.status_code, 201, saved.data)
        self.assertEqual(saved.data['saved'], 20)

        detail = self.client.get(f'/api/biosignal-streams/{stream_id}/').data
        self.assertEqual(detail['summary']['count'], 20)
        self.assertEqual(detail['summary']['min'], 60)
        self.assertEqual(detail['summary']['max'], 69)
        self.assertEqual(detail['summary']['duration_s'], 19.0)

        stopped = self.client.post(f'/api/biosignal-streams/{stream_id}/stop/')
        self.assertIsNotNone(stopped.data['ended_at'])
        late = self.client.post(f'/api/biosignal-streams/{stream_id}/samples/', self.samples(1), format='json')
        self.assertEqual(late.status_code, 400)

        listed = self.client.get('/api/biosignal-streams/', {'session': self.session.id}).data
        self.assertEqual(len(listed), 1)

    def test_the_mean_pulse_goes_over_the_time(self):
        stream_id = self.start_stream().data['id']
        address = f'/api/biosignal-streams/{stream_id}/'
        self.client.post(f'{address}samples/', self.samples(20), format='json')
        self.assertEqual(self.client.get(address).data['summary']['mean'], 64.5)
        beats = [(20 + i / 2, 120.0) for i in range(40)] + [(40, 0.0)]
        self.client.post(f'{address}samples/', [{'timestamp': (self.start + timedelta(seconds=at)).isoformat(), 'value': value}
                                                for at, value in beats], format='json')
        self.assertEqual(self.client.get(address).data['summary']['mean'], 92.25)

    def test_invalid_samples_are_rejected(self):
        stream_id = self.start_stream().data['id']
        bad = self.client.post(f'/api/biosignal-streams/{stream_id}/samples/',
                               [{'timestamp': self.start.isoformat(), 'value': 'abc'}], format='json')
        self.assertEqual(bad.status_code, 400)
        too_many = self.client.post(f'/api/biosignal-streams/{stream_id}/samples/', self.samples(5001), format='json')
        self.assertEqual(too_many.status_code, 400)
        self.assertEqual(BiosignalSample.objects.count(), 0)

    def test_device_setup_of_other_session_is_rejected(self):
        other = self.make_session(phase=self.phase_b_intro)
        setup = DeviceInstance.objects.create(session=other)
        response = self.start_stream(device_instance=setup.id)
        self.assertEqual(response.status_code, 400)
        self.assertIn('device_instance', response.data)

    def test_data_contains_markers_and_is_reduced(self):
        stream_id = self.start_stream().data['id']
        self.client.post(f'/api/biosignal-streams/{stream_id}/samples/', self.samples(50), format='json')
        run = PresentationRun.objects.create(session=self.session, playlist_name='Music', started_at=self.start)
        TriggerEvent.objects.create(run=run, sequence=1, kind='trigger', trigger_value='10', message='Stimulus A',
                                    client_time=self.start + timedelta(seconds=10), status='confirmed')
        for sequence, message, seconds in ((2, 'End', 52), (3, 'Later', 7200)):
            TriggerEvent.objects.create(run=run, sequence=sequence, kind='event', message=message,
                                        client_time=self.start + timedelta(seconds=seconds))

        data = self.client.get(f'/api/biosignal-streams/{stream_id}/data/', {'max_points': 10}).data
        self.assertEqual(data['total_samples'], 50)
        self.assertTrue(data['downsampled'])
        self.assertLessEqual(len(data['points']), 10)
        self.assertGreater(data['points'][-1]['s'], 45, 'the curve goes on to the end')
        self.assertEqual([marker['message'] for marker in data['markers']], ['Stimulus A', 'End'])
        self.assertAlmostEqual(data['markers'][0]['s'], 10.0, places=2)

    def test_used_modality_cannot_be_deleted(self):
        self.start_stream()
        self.assertEqual(self.client.delete(f'/api/modalities/{self.hr.id}/').status_code, 400)
        unused = Modality.objects.create(name='Test signal', identifier='TST', unit='au')
        self.assertEqual(self.client.delete(f'/api/modalities/{unused.id}/').status_code, 204)

    def test_deleting_session_deletes_streams(self):
        stream_id = self.start_stream().data['id']
        self.client.post(f'/api/biosignal-streams/{stream_id}/samples/', self.samples(3), format='json')
        preview = self.client.get(f'/api/sessions/{self.session.id}/delete-preview/')
        said = {entry['model']: (entry['count'], len(entry['examples'])) for entry in preview.data['will_delete']}
        self.assertEqual(said, {'biosignalsample': (3, 0), 'biosignalstream': (1, 1)}, 'single values have no name')
        stream_preview = self.client.get(f'/api/biosignal-streams/{stream_id}/delete-preview/')
        self.assertEqual(stream_preview.data['severity'], 'high')
        self.session.delete()
        self.assertFalse(BiosignalStream.objects.exists())
        self.assertFalse(BiosignalSample.objects.exists())

    def test_report_and_export(self):
        self.session.delete()
        session_id = self.launch(self.group_a, self.intro).data['id']
        self.session = Session.objects.get(id=session_id)
        stream_id = self.start_stream().data['id']
        self.client.post(f'/api/biosignal-streams/{stream_id}/samples/', self.samples(5), format='json')
        run = PresentationRun.objects.create(session_id=session_id, playlist_name='Music', started_at=self.start)
        TriggerEvent.objects.create(run=run, sequence=1, kind='trigger', trigger_value='10', message='Stimulus A',
                                    client_time=self.start + timedelta(seconds=2), status='confirmed')

        report = self.client.get(f'/api/sessions/{session_id}/report/').data
        self.assertEqual(len(report['biosignals']), 1)
        self.assertEqual(report['biosignals'][0]['summary']['count'], 5)

        response = self.client.get('/api/export/sessions/', {'layout': 'zip', 'event': self.event.id})
        self.assertEqual(response.status_code, 200)
        archive = zipfile.ZipFile(io.BytesIO(b''.join(response.streaming_content)))
        read = lambda name: list(csv.reader(io.StringIO(archive.read(name).decode('utf-8-sig')), delimiter=';'))
        biosignals = read('biosignals.csv')
        self.assertEqual(len(biosignals), 6)
        self.assertEqual(biosignals[1][biosignals[0].index('modality')], self.hr.name)
        markers = read('markers.csv')
        self.assertEqual(len(markers), 2)
        self.assertEqual(markers[1][markers[0].index('message')], 'Stimulus A')
