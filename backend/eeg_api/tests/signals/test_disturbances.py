import os
import shutil
import tempfile
from unittest import skipIf

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from eeg_api.models import PresentationRun, TriggerEvent
from eeg_api.services.signals import eeg_bands, signal_markers, xdf_data
from eeg_api.services.signals.xdf import XdfError, read_xdf
from eeg_api.services.signals.xdf_writer import demo_recording
from eeg_api.tests.fixture_studies import ImportFixture

NEEDS_NUMPY = skipIf(eeg_bands.np is None, 'numpy is not installed (backend: venv\\Scripts\\python.exe -m pip install -r requirements.txt)')
START = 1000.0
MARKERS = [(START + 5.0, '1'), (START + 12.0, '91'), (START + 15.0, '99'), (START + 25.0, '2')]
EVENTS = [{'lsl_time': START + 5.0, 'trigger_value': '1', 'message': 'Start: Bild A'},
          {'lsl_time': START + 12.0, 'trigger_value': '91', 'message': 'Manual: Störung: Bewegung'},
          {'lsl_time': START + 15.0, 'trigger_value': '99', 'message': 'Manual: Störung Ende'},
          {'lsl_time': START + 25.0, 'trigger_value': '2', 'message': 'Start: Bild B'}]


class DisturbanceRuleTests(SimpleTestCase):

    def markers(self, *entries):
        return [{'rel': rel, 'value': value, 'label': label} for rel, value, label in entries]

    def test_what_a_request_asks_for(self):
        self.assertIsNone(signal_markers.exclusion(''))
        self.assertIsNone(signal_markers.exclusion(None, 3))
        self.assertEqual(signal_markers.exclusion(' Störung '), {'text': 'Störung', 'buffer': 1.0})
        self.assertEqual(signal_markers.exclusion('x', '2,5'), {'text': 'x', 'buffer': 2.5})
        self.assertEqual(signal_markers.exclusion('x', 0), {'text': 'x', 'buffer': 0.0})
        for wrong in ('viel', -1, 31, 'nan'):
            with self.assertRaises(XdfError):
                signal_markers.exclusion('x', wrong)

    def test_nothing_asked_changes_nothing(self):
        markers = self.markers((5.0, '1', 'Start: Bild A'), (12.0, '91', 'Manual: Störung: Bewegung'))
        self.assertEqual(signal_markers.split_disturbances(markers, None), (markers, []))

    def test_start_and_end_a_moment_and_overlaps(self):
        markers = self.markers(
            (5.0, '1', 'Start: Bild A'), (12.0, '91', 'Manual: Störung: Bewegung'), (15.0, '99', 'Manual: Störung Ende'),
            (25.0, '2', 'Start: Bild B'), (30.0, '92', 'Manual: STÖRUNG: Geräusch'),
            (31.5, '93', 'Manual: Störung: Visuell'), (40.0, '99', 'Manual: Störung Ende'),
            (50.0, '99', 'Manual: Störung Ende'))
        kept, windows = signal_markers.split_disturbances(markers, {'text': 'störung', 'buffer': 1.0})
        self.assertEqual([m['label'] for m in kept], ['Start: Bild A', 'Start: Bild B'])
        self.assertEqual(windows, [(11.0, 16.0), (29.0, 41.0), (49.0, 51.0)])
        self.assertEqual(signal_markers.excluded_seconds(windows, 5.0, 25.0), 5.0)
        self.assertEqual(signal_markers.excluded_seconds(windows, 25.0, 60.0), 14.0)
        bare = self.markers((5.0, '1', ''), (12.0, '91', ''), (25.0, '2', ''))
        kept, windows = signal_markers.split_disturbances(bare, {'text': '91', 'buffer': 0.5})
        self.assertEqual(([m['value'] for m in kept], windows), (['1', '2'], [(11.5, 12.5)]))
        other = self.markers((1.0, 'a', 'Störung Endspurt'), (4.0, 'b', 'Störung Stop'))
        self.assertEqual(signal_markers.split_disturbances(other, {'text': 'Störung', 'buffer': 0.0})[1], [(1.0, 4.0)])


class DisturbanceFileTests(SimpleTestCase):

    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix='eeg_test_disturbance_')
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.path = os.path.join(self.folder, 'demo.xdf')
        with open(self.path, 'wb') as handle:
            handle.write(demo_recording(seconds=40, start=START, markers=MARKERS))
        self.meta = read_xdf(self.path)
        self.exclude = {'text': 'Störung', 'buffer': 1.0}

    def test_segment_means_leave_the_disturbance_out(self):
        heart_rate = lambda seconds: [70 + (i % 5) for i in seconds]
        mean = lambda values: sum(values) / len(values)
        before = xdf_data.stream_overview(self.path, self.meta, 3, events=EVENTS)
        self.assertEqual([s['label'] for s in before['segments']],
                         ['', 'Start: Bild A', 'Manual: Störung: Bewegung', 'Manual: Störung Ende', 'Start: Bild B'])
        self.assertNotIn('excluded', before)
        self.assertNotIn('excluded_s', before['segments'][1])
        after = xdf_data.stream_overview(self.path, self.meta, 3, events=EVENTS, exclude=self.exclude)
        self.assertEqual([s['label'] for s in after['segments']], ['', 'Start: Bild A', 'Start: Bild B'])
        picture = after['segments'][1]
        self.assertEqual((picture['start_s'], picture['end_s'], picture['excluded_s']), (5.0, 25.0, 5.0))
        kept = [i for i in range(5, 25) if not 11 <= i <= 16]
        self.assertEqual(picture['samples'], len(kept))
        self.assertAlmostEqual(picture['mean'][0], mean(heart_rate(kept)), places=4)
        self.assertEqual((after['excluded'], after['disturbance_markers']), ([[11.0, 16.0]], 2))
        self.assertEqual(len(after['markers']), 4)
        self.assertEqual(after['segments'][2]['excluded_s'], 0.0)

    @NEEDS_NUMPY
    def test_band_power_leaves_the_disturbance_out(self):
        before = eeg_bands.band_power(self.path, self.meta, 1, channels=[0], events=EVENTS)
        self.assertEqual(len(before['segments']), 5)
        self.assertNotIn('excluded_s', before['segments'][1])
        after = eeg_bands.band_power(self.path, self.meta, 1, channels=[0], events=EVENTS, exclude=self.exclude)
        self.assertEqual([s['label'] for s in after['segments']], ['', 'Start: Bild A', 'Start: Bild B'])
        picture = after['segments'][1]
        self.assertEqual((picture['samples'], picture['excluded_s']), (5000 - 1251, 5.0))
        self.assertEqual(picture['windows'], 12)
        self.assertEqual(picture['relative'][0][2], 1.0)
        self.assertAlmostEqual(picture['absolute'][0][2], 50.0, delta=0.5)
        self.assertEqual(after['segments'][2]['absolute'], before['segments'][4]['absolute'])
        self.assertEqual(after['segments'][2]['windows'], before['segments'][4]['windows'])


@NEEDS_NUMPY
class BiosignalApiTests(ImportFixture, TestCase):

    def setUp(self):
        super().setUp()
        run = PresentationRun.objects.create(session=self.session, playlist_name='Bilder', started_at=timezone.now())
        for sequence, event in enumerate(EVENTS, start=1):
            TriggerEvent.objects.create(run=run, sequence=sequence, kind='trigger', trigger_value=event['trigger_value'],
                                        message=event['message'], status='confirmed', client_time=timezone.now(),
                                        lsl_time=event['lsl_time'])
        upload = SimpleUploadedFile('rec.xdf', demo_recording(seconds=40, start=START, markers=MARKERS),
                                    content_type='application/octet-stream')
        response = self.client.post('/api/recordings/', {'session': self.session.id, 'recording_type': 'LSL', 'file': upload},
                                    format='multipart')
        self.assertEqual(response.status_code, 201, response.data)
        self.params = {'event': self.event.id, 'stream_type': 'EEG', 'measure': 'bands', 'band': 'alpha'}

    def get(self, **params):
        return self.client.get('/api/analysis/biosignals/', {**self.params, **params})

    def test_every_band_as_a_column(self):
        data = self.get().data
        self.assertEqual(data['band_columns'], ['band_delta', 'band_theta', 'band_alpha', 'band_beta', 'band_gamma'])
        row = next(r for r in data['rows'] if r['label'] == 'Start: Bild A')
        self.assertEqual((row['value'], row['band_alpha'], row['band_beta'], row['measure']), (1.0, 1.0, 0.0, 'alpha_rel'))
        self.assertIsNone(data['excluded'])
        single = self.get(measure='band').data
        self.assertEqual(single['band_columns'], [])
        self.assertNotIn('band_alpha', single['rows'][0])
        header = self.get(download=1).content.decode('utf-8-sig').splitlines()[0]
        self.assertTrue(header.endswith(';measure;value;band_delta;band_theta;band_alpha;band_beta;band_gamma;channel'), header)
        self.assertEqual(self.get(measure='alle').status_code, 400)

    def test_disturbances_are_left_out(self):
        plain = self.get().data
        self.assertEqual(len(plain['rows']), 5)
        data = self.get(exclude='störung').data
        self.assertEqual([row['label'] for row in data['rows']], ['', 'Start: Bild A', 'Start: Bild B'])
        self.assertEqual(data['excluded'], {'text': 'störung', 'buffer_s': 1.0, 'seconds': 5.0})
        picture = data['rows'][1]
        self.assertEqual((picture['start_s'], picture['end_s'], picture['samples']), (5.0, 25.0, 3749))
        wider = self.get(exclude='störung', exclude_buffer='2').data
        self.assertEqual(wider['excluded']['seconds'], 7.0)
        self.assertEqual(self.get(exclude='störung', exclude_buffer='viel').status_code, 400)
        heart = self.client.get('/api/analysis/biosignals/', {'event': self.event.id, 'stream_type': 'HeartRate', 'exclude': 'Störung'}).data
        self.assertEqual([row['samples'] for row in heart['rows']], [5, 14, 15])
