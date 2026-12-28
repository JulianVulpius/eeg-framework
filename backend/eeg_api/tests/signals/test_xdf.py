import importlib.util
import io
import json
import shutil
import struct
import tempfile
import zipfile
from contextlib import redirect_stdout
from io import StringIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from eeg_api.models import PresentationRun, Recording, TriggerEvent
from eeg_api.services.exports.session_export import ANALYSIS_DIR
from eeg_api.services.signals.xdf import XdfError, read_xdf, summary_text
from eeg_api.services.signals.xdf_data import stream_overview
from eeg_api.services.signals.xdf_writer import XdfWriter, chunk, demo_recording
from eeg_api.tests.fixture_files import upload_xdf, write
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin


class XdfReaderTests(SimpleTestCase):

    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix='xdf_test_')
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)

    def test_streams_counts_and_markers_of_a_complete_file(self):
        path = write(self.folder, 'a.xdf', demo_recording(seconds=30, start=500.0))
        meta = read_xdf(path)
        self.assertEqual(meta['version'], '1.0')
        self.assertEqual(meta['warnings'], [])
        eeg, markers, hr = meta['streams']
        self.assertEqual((eeg['name'], eeg['type'], eeg['channel_count'], eeg['nominal_srate']),
                         ('UN-2021.05.36', 'EEG', 8, 250.0))
        self.assertEqual(eeg['channels'][:3], ['Fz', 'C3', 'Cz'])
        self.assertEqual(eeg['sample_count'], 7500)
        self.assertEqual(eeg['effective_srate'], 250.0)
        self.assertTrue(eeg['footer'])
        self.assertEqual(eeg['clock_offsets'], 30)
        self.assertEqual(markers['marker_count'], 3)
        self.assertEqual([m['value'] for m in markers['markers']], ['1', '2', '3'])
        self.assertEqual(markers['markers'][0]['rel'], 5.0)
        self.assertEqual(hr['sample_count'], 30)
        self.assertAlmostEqual(meta['duration_s'], 29.996, places=3)
        self.assertIn('Markers EEGFramework-Markers (3 markers)', summary_text(meta))

    def test_missing_footers_are_counted_from_the_samples(self):
        path = write(self.folder, 'b.xdf', demo_recording(seconds=10, start=0.5, with_footers=False))
        meta = read_xdf(path)
        eeg = meta['streams'][0]
        self.assertFalse(eeg['footer'])
        self.assertEqual(eeg['sample_count'], 2500)
        self.assertAlmostEqual(eeg['last_timestamp'], 0.5 + 2499 / 250, places=6)
        self.assertEqual(len([w for w in meta['warnings'] if 'footer' in w]), 3)

    def test_interrupted_file_is_read_up_to_the_damage(self):
        data = demo_recording(seconds=20)
        meta = read_xdf(write(self.folder, 'c.xdf', data[:len(data) // 2]))
        self.assertTrue(meta['truncated'])
        self.assertGreater(meta['streams'][0]['sample_count'], 0)
        self.assertTrue(any('incomplete' in w for w in meta['warnings']))

    def written(self, header, samples=b'', footer=''):
        parts = [(2, f'<info><name>Cap</name><type>EEG</type><channel_format>int8</channel_format>{header}</info>'.encode()),
                 (3, samples), *([(6, f'<info>{footer}</info>'.encode())] if footer else [])]
        path = write(self.folder, 'd.xdf', b'XDF:' + b''.join(chunk(tag, struct.pack('<I', 1) + part) for tag, part in parts))
        meta = read_xdf(path)
        json.dumps(meta, allow_nan=False)
        return path, meta, meta['streams'][0]

    def test_a_header_that_lies_neither_hangs_nor_fills_the_memory(self):
        endless = struct.pack('<BQ', 8, 10 ** 7) + bytes(50)
        for channels in (-1, 10 ** 12):
            path, meta, stream = self.written(f'<channel_count>{channels}</channel_count><nominal_srate>1e12</nominal_srate>', endless)
            self.assertEqual((stream['channel_count'], stream['nominal_srate']), (0, 0.0))
            with self.assertRaises(XdfError):
                stream_overview(path, meta, 1)

    def test_numbers_that_are_none_are_damage(self):
        header, nan = '<channel_count>1</channel_count>', struct.pack('<BBBdB', 1, 1, 8, float('nan'), 5)
        _path, meta, stream = self.written(header, nan)
        self.assertEqual((stream['first_timestamp'], meta['warnings'][0]), (None, 'Cap: damaged samples (invalid timestamp field (nan))'))
        path, meta, stream = self.written(header, nan, '<first_timestamp>nan</first_timestamp><last_timestamp>inf</last_timestamp>')
        self.assertEqual((stream['first_timestamp'], stream['last_timestamp']), (None, None))
        self.assertEqual(set(stream_overview(path, meta, 1)['series'][0]['mean']), {None})

    def test_a_header_with_entities_is_not_read(self):
        root = '<!DOCTYPE info [<!ENTITY a "aaa">]><info><name>&a;</name></info>'
        path = write(self.folder, 'e.xdf', b'XDF:' + chunk(2, struct.pack('<I', 1) + root.encode()))
        self.assertEqual(read_xdf(path)['streams'][0]['name'], '')

    def test_a_stream_without_values_does_not_move_the_beginning_of_the_file(self):
        for first, last in ((0, 0), (-1, -1)):
            writer = XdfWriter()
            for stream_id, name, kind, form in ((1, 'Cap', 'EEG', 'float32'), (2, 'Codes', 'Markers', 'string'), (3, 'Watch', 'HeartRate', 'float32')):
                writer.stream(stream_id, name, kind, ['a'], 0.0 if stream_id > 1 else 100.0, form)
                writer.streams[stream_id].update(first=first, last=last)
            writer.streams[1].update(first=None)
            writer.samples(1, [[1.0]] * 500, [431000.0] + [None] * 499)
            for stream_id in (1, 2, 3):
                writer.footer(stream_id)
            path = write(self.folder, 'f.xdf', writer.bytes())
            meta = read_xdf(path)
            with self.subTest(first):
                self.assertEqual((meta['duration_s'], meta['streams'][0]['starts_at_s'], meta['streams'][1]['duration_s']), (4.99, 0.0, None))
                self.assertEqual([stream_overview(path, meta, stream_id)['start_s'] for stream_id in (1, 3)], [0.0, 0.0])

    def test_not_an_xdf_file(self):
        with self.assertRaises(XdfError):
            read_xdf(write(self.folder, 'd.xdf', b'Hello, this is CSV'))

    def test_clock_offsets_and_multi_channel_strings(self):
        writer = XdfWriter()
        writer.stream(1, 'Remote', 'EEG', ['a'], 100.0, 'int16')
        writer.stream(2, 'Words', 'Markers', ['word', 'code'], 0.0, 'string')
        writer.samples(1, [[1], [2], [3]], [10.0, None, None])
        writer.clock_offset(1, 10.0, 2.0)
        writer.clock_offset(1, 11.0, 2.0)
        writer.samples(2, [['Ä', '1'], ['b', '2']], [12.5, 13.0])
        writer.footer(1)
        writer.footer(2)
        meta = read_xdf(write(self.folder, 'e.xdf', writer.bytes()))
        remote, words = meta['streams']
        self.assertEqual(remote['clock_offset_mean'], 2.0)
        self.assertEqual(remote['last_timestamp'], 10.02)
        self.assertEqual(remote['starts_at_s'], 0.0)
        self.assertEqual(words['starts_at_s'], 0.5)
        self.assertEqual(words['markers'][0]['value'], 'Ä | 1')


class XdfViewerTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.session = self.make_session()

    def upload_xdf(self, seconds=30):
        upload = SimpleUploadedFile('rec.xdf', demo_recording(seconds=seconds, start=1000.0),
                                    content_type='application/octet-stream')
        response = self.client.post('/api/recordings/', {'session': self.session.id, 'recording_type': 'LSL',
                                                         'file': upload}, format='multipart')
        self.assertEqual(response.status_code, 201, response.data)
        return response.data['id']

    def test_stream_overview_with_segment_means_and_labels(self):
        rec_id = self.upload_xdf()
        run = PresentationRun.objects.create(session=self.session, playlist_name='Faces', started_at=timezone.now())
        TriggerEvent.objects.create(run=run, sequence=1, kind='trigger', trigger_value='1', message='Bild A',
                                    status='confirmed', client_time=timezone.now(), lsl_time=1005.0)
        url = f'/api/recordings/{rec_id}/xdf-stream/'

        hr = self.client.get(url, {'stream': 3})
        self.assertEqual(hr.status_code, 200, hr.data)
        self.assertEqual(hr.data['series'][0]['label'], 'heart_rate')
        self.assertEqual(hr.data['marker_stream']['name'], 'EEGFramework-Markers')
        self.assertEqual([m['label'] for m in hr.data['markers']], ['Bild A', '', ''])
        segments = hr.data['segments']
        self.assertEqual(len(segments), 4)
        self.assertEqual((segments[1]['marker'], segments[1]['label'], segments[1]['start_s'], segments[1]['end_s']),
                         ('1', 'Bild A', 5.0, 15.0))
        self.assertEqual(segments[1]['samples'], 10)
        self.assertEqual(segments[1]['mean'], [72.0])

        eeg = self.client.get(url, {'stream': 1, 'channels': '0,2', 'buckets': 50}).data
        self.assertEqual(eeg['picked'], [0, 2])
        self.assertEqual([s['label'] for s in eeg['series']], ['Fz', 'Cz'])
        self.assertEqual(len(eeg['t']), 50)
        self.assertEqual(eeg['missing_samples'], 0)
        self.assertLessEqual(max(eeg['series'][0]['max']), 10.0)

        for params in ({'stream': 2}, {'stream': 9}, {'stream': 1, 'channels': '0,99'}, {}):
            bad = self.client.get(url, params)
            self.assertEqual(bad.status_code, 400, params)
            self.assertEqual(bad.data['error_code'], 'XDF_STREAM')

        download = self.client.get(url, {'stream': 3, 'download': 1})
        self.assertIn('attachment; filename="segments_', download['Content-Disposition'])
        lines = download.content.decode('utf-8-sig').strip().splitlines()
        self.assertEqual(lines[0], 'segment;marker;label;start_s;end_s;samples;mean_heart_rate')
        self.assertEqual(lines[2], '1;1;Bild A;5,0;15,0;10;72,0')

        Recording.objects.filter(pk=rec_id).update(metadata={})
        self.assertEqual(self.client.get(url, {'stream': 3}).status_code, 200)

        csv_upload = SimpleUploadedFile('eeg.csv', b'a,b\n1,2\n', content_type='text/csv')
        other = self.client.post('/api/recordings/', {'session': self.session.id, 'recording_type': 'EEG',
                                                      'file': csv_upload}, format='multipart').data['id']
        self.assertEqual(self.client.get(f'/api/recordings/{other}/xdf-stream/', {'stream': 1}).data['error_code'],
                         'NOT_XDF')

    def test_zip_export_contains_the_analysis_script_only_with_xdf_files(self):
        def names():
            response = self.client.get('/api/export/sessions/', {'layout': 'zip', 'event': self.event.id})
            return zipfile.ZipFile(io.BytesIO(b''.join(response.streaming_content))).namelist()
        self.assertNotIn('analysis/xdf_analysis.py', names())
        self.upload_xdf(seconds=5)
        listed = names()
        self.assertIn('analysis/xdf_analysis.py', listed)
        self.assertIn('analysis/README.txt', listed)

    def test_analysis_script_segment_means(self):
        spec = importlib.util.spec_from_file_location('xdf_analysis', ANALYSIS_DIR / 'xdf_analysis.py')
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        segments = script.segment_means([0.0, 1.0, 2.0, 3.0, 4.0], [[1.0], [3.0], [10.0], [float('nan')], [20.0]],
                                        [2.0])
        self.assertEqual([(s['samples'], s['mean']) for s in segments], [(2, [2.0]), (3, [15.0])])
        late = script.segment_means([0.0, 1.0, 2.0, 2.5, 3.0, 1.5], [[60.0], [60.0], [120.0], [120.0], [120.0], [90.0]], [2.0])
        self.assertEqual([(s['samples'], s['mean']) for s in late], [(3, [67.5]), (3, [120.0])])
        regular = script.segment_means([0.0, 0.1, 0.4], [[1.0], [2.0], [6.0]], [], 5.0)
        self.assertEqual(regular[0]['mean'], [3.0])
        with redirect_stdout(StringIO()):
            self.assertEqual(script.main(['--out', tempfile.gettempdir(), str(ANALYSIS_DIR / 'missing')]), 1)

    def test_analysis_script_reads_volts_and_skips_a_pulse_of_zero(self):
        spec = importlib.util.spec_from_file_location('xdf_analysis', ANALYSIS_DIR / 'xdf_analysis.py')
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)

        def stream(kind, unit, values):
            channel = {'label': ['a'], 'unit': [unit]}
            return {'info': {'type': [kind], 'channel_count': ['1'], 'desc': [{'channels': [{'channel': [channel]}]}]},
                    'time_stamps': list(range(len(values))), 'time_series': [[value] for value in values]}
        self.assertEqual(script.values_of(stream('EEG', 'V', [50e-6])).tolist(), [[50.0]])
        pulse = script.segment_means([0, 1, 2], script.values_of(stream('HeartRate', 'bpm', [70, 0, 72])), [])
        self.assertEqual(pulse[0]['mean'], [71.0])

    def test_a_pulse_of_zero_is_no_measurement(self):
        writer = XdfWriter()
        writer.stream(1, 'Watch', 'HeartRate', ['heart_rate'], 0.0)
        writer.samples(1, [[70], [0], [72]], [0.0, 1.0, 2.0])
        writer.footer(1)
        with tempfile.TemporaryDirectory() as folder:
            path = write(folder, 'a.xdf', writer.bytes())
            overview = stream_overview(path, read_xdf(path), 1)
        self.assertEqual((overview['segments'][0]['mean'], overview['segments'][0]['samples']), ([71.0], 2))
        self.assertEqual(min(value for value in overview['series'][0]['min'] if value is not None), 0.0)

    def test_only_the_pulse_of_a_watch_loses_its_zeros(self):
        writer = XdfWriter()
        writer.stream(1, 'Watch', 'HeartRate', ['heart_rate', 'acc_x', 'contact'], 0.0)
        writer.samples(1, [[70, -2, 0], [0, 2, 1], [72, -3, 0], [71, 1, 1]], [0.0, 1.0, 2.0, 3.0])
        writer.footer(1)
        with tempfile.TemporaryDirectory() as folder:
            path = write(folder, 'a.xdf', writer.bytes())
            overview = stream_overview(path, read_xdf(path), 1)
        self.assertEqual(overview['segments'][0]['mean'], [71.0, -0.5, 0.5])

    def test_the_pulse_is_found_under_the_names_labs_give_it(self):
        for pulse in ('Herzfrequenz', 'hr_bpm', 'HR (bpm)', 'Polar HR', ''):
            writer = XdfWriter()
            writer.stream(1, 'Watch', 'HeartRate', [pulse, 'Kontakt' if pulse else ''], 0.0)
            writer.samples(1, [[70, 1], [0, 0], [72, 1], [71, 0]], [0.0, 1.0, 2.0, 3.0])
            writer.footer(1)
            with self.subTest(pulse), tempfile.TemporaryDirectory() as folder:
                path = write(folder, 'a.xdf', writer.bytes())
                self.assertEqual(stream_overview(path, read_xdf(path), 1)['segments'][0]['mean'], [71.0, 0.5])


class XdfZoomTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def test_time_window_keeps_the_segment_means(self):
        session = self.make_session()
        url = f'/api/recordings/{upload_xdf(self.client, session)}/xdf-stream/'
        full = self.client.get(url, {'stream': 1, 'channels': '0'}).data
        self.assertEqual(full['window'], {'start_s': 0.0, 'end_s': 29.996, 'zoomed': False})

        zoom = self.client.get(url, {'stream': 1, 'channels': '0', 'start': 5, 'end': 7})
        self.assertEqual(zoom.status_code, 200, zoom.data)
        self.assertEqual(zoom.data['window'], {'start_s': 5.0, 'end_s': 7.0, 'zoomed': True})
        self.assertEqual(len(zoom.data['t']), 500)
        self.assertTrue(all(v is not None for v in zoom.data['series'][0]['mean']))
        self.assertEqual((zoom.data['start_s'], zoom.data['end_s']), (full['start_s'], full['end_s']))
        self.assertEqual(zoom.data['segments'], full['segments'])

        hr = self.client.get(url, {'stream': 3, 'start': 10, 'end': 20}).data
        self.assertEqual(len(hr['t']), 20)
        clamped = self.client.get(url, {'stream': 1, 'start': -50, 'end': 0.01}).data
        self.assertEqual(clamped['window']['start_s'], 0.0)
        self.assertAlmostEqual(clamped['window']['end_s'], 0.1)

        for params in ({'start': 7, 'end': 5}, {'start': 'abc'}):
            bad = self.client.get(url, {'stream': 1, **params})
            self.assertEqual(bad.status_code, 400, params)
            self.assertEqual(bad.data['error_code'], 'XDF_STREAM')
