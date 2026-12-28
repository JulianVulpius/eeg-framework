import math
import os
import shutil
import tempfile
from unittest import mock, skipIf

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from eeg_api.models import FrequencyBand, PresentationRun, SystemSettings, TriggerEvent
from eeg_api.services.signals import eeg_bands, frequency_bands
from eeg_api.services.signals.xdf import read_xdf
from eeg_api.services.signals.xdf_writer import XdfWriter, demo_recording
from eeg_api.tests.fixture_files import write
from eeg_api.tests.fixture_studies import ImportFixture


np = eeg_bands.np
NEEDS_NUMPY = skipIf(np is None, 'numpy is not installed (backend: venv\\Scripts\\python.exe -m pip install -r requirements.txt)')
UNICORN = ["Fz", "C3", "Cz", "C4", "Pz", "PO7", "Oz", "PO8", "AccX", "AccY", "AccZ", "GyrX", "GyrY", "GyrZ",
           "Battery", "Counter", "Validation"]


@NEEDS_NUMPY
class BandPowerTests(SimpleTestCase):

    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix='eeg_test_bands_')
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.path = os.path.join(self.folder, 'demo.xdf')
        with open(self.path, 'wb') as handle:
            handle.write(demo_recording(seconds=60, start=1000.0))
        self.meta = read_xdf(self.path)

    def test_a_sine_wave_lands_in_its_band(self):
        srate = 250.0
        t = np.arange(int(30 * srate)) / srate
        masks = eeg_bands.band_masks(srate, 500)
        psd, windows = eeg_bands.welch(10 * np.sin(2 * math.pi * 10 * t), srate, 500)
        absolute, relative = eeg_bands.band_values(psd, masks, srate / 500)
        self.assertEqual(windows, 29)
        self.assertAlmostEqual(absolute[2], 50.0, delta=0.5)
        self.assertGreater(relative[2], 0.99)
        psd, _ = eeg_bands.welch(4 * np.sin(2 * math.pi * 20 * t), srate, 500)
        absolute, relative = eeg_bands.band_values(psd, masks, srate / 500)
        self.assertEqual(max(range(5), key=lambda i: relative[i]), 3)
        self.assertAlmostEqual(absolute[3], 8.0, delta=0.1)

    def test_windows_with_a_gap_are_left_out_and_short_segments_have_no_value(self):
        signal = np.sin(np.arange(7500) / 10.0)
        _, complete = eeg_bands.welch(signal, 250.0, 500)
        signal[1000:1010] = np.nan
        _, with_gap = eeg_bands.welch(signal, 250.0, 500)
        self.assertEqual((complete, with_gap), (29, 27))
        self.assertEqual(eeg_bands.welch(signal[:400], 250.0, 500), (None, 0))

    def test_blocks_with_shaky_time_stamps_keep_the_order_of_the_file(self):
        shaky = [0.004 * step for step in (0, 2, -1, 1, -2)]
        rows = [[50 * math.sin(2 * math.pi * 50 * i / 250) + 10 * math.sin(2 * math.pi * 10 * i / 250)] for i in range(5000)]
        writer = XdfWriter()
        writer.stream(1, 'Cap', 'EEG', ['Cz'], 250.0)
        for begin in range(0, 5000, 8):
            writer.samples(1, rows[begin:begin + 8], [100.0 + begin / 250 + shaky[begin // 8 % 5]] + [None] * 7)
        writer.footer(1)
        path = write(self.folder, 'shaky.xdf', writer.bytes())
        result = eeg_bands.band_power(path, read_xdf(path), 1)
        self.assertEqual((result['whole']['samples'], result['whole']['relative'][0][2]), (5000, 1.0))

    def test_segments_between_the_markers(self):
        events = [{'lsl_time': 1005.0, 'trigger_value': '1', 'message': 'Bild A'}]
        result = eeg_bands.band_power(self.path, self.meta, 1, events=events)
        self.assertEqual(result['labels'], UNICORN[:8])
        self.assertEqual(len(result['segments']), 7)
        first, second = result['segments'][0], result['segments'][1]
        self.assertEqual((first['marker'], first['start_s'], first['end_s']), (None, 0.0, 5.0))
        self.assertEqual((second['label'], second['samples'], second['windows']), ('Bild A', 2500, 9))
        self.assertEqual(second['relative'][0][2], 1.0)
        self.assertAlmostEqual(second['absolute'][0][2], 50.0, delta=0.5)
        self.assertEqual(result['whole']['windows'], 59)
        self.assertEqual((result['unit'], result['window_s'], result['resolution_hz']), ('µV²', 2.0, 0.5))
        one_second = eeg_bands.band_power(self.path, self.meta, 1, channels=['2'], window_s='1')
        self.assertEqual((one_second['labels'], one_second['resolution_hz']), (['Cz'], 1.0))

    def test_what_cannot_be_computed(self):
        cases = {'SRATE': {'stream_id': 3}, 'MARKERS': {'stream_id': 2}, 'WINDOW': {'stream_id': 1, 'window_s': 3}}
        for code, kwargs in cases.items():
            with self.assertRaises(eeg_bands.BandPowerError) as raised:
                eeg_bands.band_power(self.path, self.meta, **kwargs)
            self.assertEqual(raised.exception.code, code)
        stream = next(s for s in self.meta['streams'] if s['id'] == 1)
        with self.assertRaises(eeg_bands.BandPowerError) as raised:
            eeg_bands.read_channels(self.path, stream, [0], max_samples=100)
        self.assertEqual(raised.exception.code, 'TOO_LONG')
        with mock.patch.object(eeg_bands, 'np', None):
            with self.assertRaises(eeg_bands.BandPowerError) as raised:
                eeg_bands.band_power(self.path, self.meta, 1)
        self.assertEqual(raised.exception.code, 'NUMPY_MISSING')

    def test_csv_and_default_channels(self):
        result = eeg_bands.band_power(self.path, self.meta, 1)
        lines = eeg_bands.bands_csv(result).lstrip('﻿').splitlines()
        self.assertTrue(lines[0].startswith('segment;marker;label;start_s;end_s;samples;windows;channel;abs_delta'))
        self.assertEqual(len(lines), 1 + (len(result['segments']) + 1) * 8)
        self.assertTrue(lines[-1].startswith('all;;;'))
        self.assertEqual(eeg_bands.default_channels({'channel_count': 17, 'channels': UNICORN}), list(range(8)))
        self.assertEqual(eeg_bands.default_channels({'channel_count': 3, 'channels': []}), [0, 1, 2])


@NEEDS_NUMPY
class BandPowerFixture(ImportFixture):

    def setUp(self):
        super().setUp()
        run = PresentationRun.objects.create(session=self.session, playlist_name='Faces', started_at=timezone.now())
        TriggerEvent.objects.create(run=run, sequence=1, kind='trigger', trigger_value='1', message='Bild A',
                                    status='confirmed', client_time=timezone.now(), lsl_time=1005.0)
        upload = SimpleUploadedFile('rec.xdf', demo_recording(seconds=30, start=1000.0),
                                    content_type='application/octet-stream')
        response = self.client.post('/api/recordings/', {'session': self.session.id, 'recording_type': 'LSL',
                                                         'file': upload}, format='multipart')
        self.assertEqual(response.status_code, 201, response.data)
        self.recording_id = response.data['id']

    def bands(self, **params):
        return self.client.get(f'/api/recordings/{self.recording_id}/xdf-bands/', {'stream': 1, **params})


class BandPowerApiTests(BandPowerFixture, TestCase):

    def test_band_power_in_the_viewer(self):
        response = self.bands()
        self.assertEqual(response.status_code, 200, response.data)
        segment = next(s for s in response.data['segments'] if s['label'] == 'Bild A')
        self.assertEqual(segment['relative'][0][2], 1.0)
        self.assertEqual(len(response.data['labels']), 8)
        cached = os.listdir(os.path.join(settings.ANALYSIS_CACHE_DIR, 'bands'))
        self.assertEqual(len(cached), 1)
        self.assertEqual(self.bands().data, response.data)
        self.assertEqual(self.bands(window=3).data['error_code'], 'WINDOW')
        self.assertEqual(self.bands(stream=3).data['error_code'], 'SRATE')
        download = self.bands(download=1)
        self.assertIn('bandpower_rec', download['Content-Disposition'])
        self.assertIn('rel_alpha', download.content.decode('utf-8-sig'))
        with mock.patch.object(eeg_bands, 'np', None):
            self.assertEqual(self.bands(channels='1').data['error_code'], 'NUMPY_MISSING')

    def test_band_power_in_the_study_evaluation(self):
        params = {'event': self.event.id, 'stream_type': 'EEG', 'measure': 'band', 'band': 'alpha'}
        data = self.client.get('/api/analysis/biosignals/', params).data
        eeg = next(a for a in data['available'] if a['type'] == 'EEG')
        self.assertEqual(eeg['srate'], 250.0)
        bild = next(s for s in data['summary'] if s['label'] == 'Bild A')
        self.assertEqual((bild['n'], bild['mean'], data['measure_name']), (1, 1.0, 'alpha_rel'))
        absolute = self.client.get('/api/analysis/biosignals/', {**params, 'relative': 0}).data
        bild = next(s for s in absolute['summary'] if s['label'] == 'Bild A')
        self.assertAlmostEqual(bild['mean'], 50.0, delta=0.5)
        self.assertEqual(self.client.get('/api/analysis/biosignals/', {**params, 'band': 'kappa'}).status_code, 400)
        text = self.client.get('/api/analysis/biosignals/', {**params, 'download': 1}).content.decode('utf-8-sig')
        self.assertIn(';measure;value', text.splitlines()[0])
        self.assertIn('alpha_rel', text)
        heart = self.client.get('/api/analysis/biosignals/', {'event': self.event.id, 'stream_type': 'HeartRate'}).data
        self.assertEqual({row['measure'] for row in heart['rows']}, {'mean'})


class OwnBandsTests(SimpleTestCase):
    def test_keys_and_which_bands_can_be_used(self):
        self.assertEqual([frequency_bands.band_key(name) for name in ('Alpha', ' Low Beta ', 'SMR (12–15 Hz)', 'Müdigkeit', '', '---')],
                         ['alpha', 'low_beta', 'smr_12_15_hz', 'mudigkeit', '', ''])
        bands, left_out = frequency_bands.custom_bands([
            {'name': 'Beta', 'low_hz': 13, 'high_hz': 30}, {'name': 'Alpha', 'low_hz': 8, 'high_hz': 13},
            {'name': 'alpha', 'low_hz': 8, 'high_hz': 12},
            {'name': 'Verkehrt', 'low_hz': 30, 'high_hz': 13}, {'name': 'Zu hoch', 'low_hz': 100, 'high_hz': 900},
            {'name': '', 'low_hz': 1, 'high_hz': 4}, {'name': 'Ohne Zahl', 'low_hz': None, 'high_hz': 4},
        ])
        self.assertEqual(bands, [{'key': 'alpha', 'name': 'Alpha', 'low': 8.0, 'high': 13.0},
                                 {'key': 'beta', 'name': 'Beta', 'low': 13.0, 'high': 30.0}])
        self.assertEqual(left_out, ['alpha', 'Verkehrt', 'Zu hoch', '?', 'Ohne Zahl'])
        many = [{'name': f'B{i}', 'low_hz': i, 'high_hz': i + 1} for i in range(1, 20)]
        bands, left_out = frequency_bands.custom_bands(many)
        self.assertEqual((len(bands), len(left_out)), (frequency_bands.MAX_CUSTOM_BANDS, 19 - frequency_bands.MAX_CUSTOM_BANDS))
        self.assertEqual(frequency_bands.band_tuples(None), frequency_bands.BANDS)

    @NEEDS_NUMPY
    def test_own_bands_may_overlap_and_a_band_above_half_the_sampling_rate_has_no_value(self):
        srate, nperseg = 250.0, 500
        t = np.arange(int(30 * srate)) / srate
        psd, _ = eeg_bands.welch(10 * np.sin(2 * math.pi * 10 * t), srate, nperseg)
        bands = (('theta', 4.0, 8.0), ('alpha', 8.0, 13.0), ('low_alpha', 8.0, 11.0), ('ripple', 100.0, 200.0))
        masks = eeg_bands.band_masks(srate, nperseg, bands)
        self.assertIsNone(masks[3])
        whole = eeg_bands.range_mask(srate, nperseg, bands)
        absolute, relative = eeg_bands.band_values(psd, masks, srate / nperseg, whole)
        self.assertAlmostEqual(absolute[1], 50.0, delta=0.5)
        self.assertAlmostEqual(absolute[2], 50.0, delta=0.5)
        self.assertGreater(relative[1], 0.99)
        self.assertLessEqual(relative[1], 1.0)
        self.assertGreater(relative[2], 0.99)
        self.assertEqual((absolute[3], relative[3]), (None, None))
        self.assertIsNone(eeg_bands.range_mask(100.0, 200, (('ripple', 100.0, 200.0),)))
        classic, share = eeg_bands.band_values(psd, eeg_bands.band_masks(srate, nperseg), srate / nperseg)
        self.assertAlmostEqual(sum(share), 1.0, places=9)
        self.assertAlmostEqual(classic[2], 50.0, delta=0.5)


@NEEDS_NUMPY
class OwnBandsApiTests(BandPowerFixture, TestCase):

    def setUp(self):
        super().setUp()
        SystemSettings.objects.update_or_create(pk=1, defaults={'bands_from_masterdata': True})
        FrequencyBand.objects.create(name='Low Alpha', low_hz=8, high_hz=10.5)
        FrequencyBand.objects.create(name='Theta', low_hz=4, high_hz=8)
        FrequencyBand.objects.create(name='Ripple', low_hz=150, high_hz=250)

    def test_viewer_evaluation_and_csv_use_the_own_bands(self):
        response = self.bands()
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data['custom_bands'])
        self.assertEqual([(b['key'], b['name']) for b in response.data['bands']],
                         [('theta', 'Theta'), ('low_alpha', 'Low Alpha'), ('ripple', 'Ripple')])
        segment = next(s for s in response.data['segments'] if s['label'] == 'Bild A')
        theta, low_alpha, ripple = segment['relative'][0]
        self.assertGreater(low_alpha, 0.99)
        self.assertLess(theta, 0.01)
        self.assertIsNone(ripple)
        self.assertIn('rel_low_alpha', self.bands(download=1).content.decode('utf-8-sig'))

        params = {'event': self.event.id, 'stream_type': 'EEG', 'measure': 'band', 'band': 'low_alpha'}
        data = self.client.get('/api/analysis/biosignals/', params).data
        self.assertEqual((data['measure_name'], data['custom_bands'], len(data['bands'])), ('low_alpha_rel', True, 3))
        bild = next(s for s in data['summary'] if s['label'] == 'Bild A')
        self.assertGreater(bild['mean'], 0.99)
        gone = self.client.get('/api/analysis/biosignals/', {**params, 'band': 'alpha'}, HTTP_ACCEPT_LANGUAGE='de')
        self.assertEqual((gone.status_code, gone.data['error_code']), (400, 'UNKNOWN_BAND'))
        self.assertIn('Frequenzband', gone.data['detail'])

    def test_switched_off_again_the_classic_result_comes_back(self):
        own = self.bands().data
        SystemSettings.objects.filter(pk=1).update(bands_from_masterdata=False)
        classic = self.bands().data
        self.assertFalse(classic['custom_bands'])
        self.assertEqual([b['key'] for b in classic['bands']], ['delta', 'theta', 'alpha', 'beta', 'gamma'])
        self.assertNotEqual(own['segments'], classic['segments'])
