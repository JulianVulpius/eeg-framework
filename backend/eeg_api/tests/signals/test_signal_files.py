import io
import json
import math
import os
import tempfile
import zipfile
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import PresentationRun, Recording, TriggerEvent
from eeg_api.services.signals import signal_files
from eeg_api.tests.fixture_files import bdf
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin


def unicorn_csv(seconds=20, rate=250, markers=((5, 1), (10, 2), (15, 3)), lost=None, comma=False):
    codes = {int(at * rate) + step: code for at, code in markers for step in range(5)}
    lines = [[*(f'EEG {n}' for n in range(1, 9)), 'Accelerometer X', 'CNT', 'BAT', 'VALID', 'DT', 'TRIG']]
    for i in range(seconds * rate):
        if lost and lost[0] <= i < lost[1]:
            continue
        lines.append([*(f'{20 * math.sin(2 * math.pi * 10 * i / rate + n):.4f}' for n in range(8)), '0.5', i + 700, 88, 1, '4.0', codes.get(i, 0)])
    text = '\n'.join((';' if comma else ',').join(str(cell).replace('.', ',') if comma else str(cell) for cell in line) for line in lines)
    return text.encode()


class SignalFileTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.session = self.make_session()

    def upload(self, name, content, kind='EEG', **more):
        answer = self.client.post('/api/recordings/', {
            'file': SimpleUploadedFile(name, content), 'session': self.session.id, 'recording_type': kind, **more}, format='multipart')
        self.assertEqual(answer.status_code, 201, answer.data)
        return Recording.objects.get(id=answer.data['id'])

    def bands(self, recording):
        answer = self.client.get(f'/api/recordings/{recording.id}/xdf-bands/', {'stream': 1, 'channels': '0'})
        self.assertEqual(answer.status_code, 200, answer.data)
        return answer.data

    def test_a_file_of_the_unicorn_recorder_is_read_like_an_lsl_recording(self):
        recording = self.upload('u.csv', unicorn_csv())
        eeg, motion, markers = recording.metadata['streams']
        self.assertEqual((eeg['type'], eeg['channel_count'], eeg['nominal_srate'], eeg['sample_count']), ('EEG', 8, 250.0, 5000))
        self.assertEqual((motion['channel_count'], [(marker['rel'], marker['value']) for marker in markers['markers']]),
                         (1, [(5.0, '1'), (10.0, '2'), (15.0, '3')]))
        self.assertGreater(self.bands(recording)['segments'][1]['relative'][0][2], 0.95)
        self.assertEqual(self.client.get(f'/api/recordings/{recording.id}/xdf-stream/', {'stream': 1}).status_code, 200)

    def test_lost_samples_leave_a_gap_and_german_numbers_work(self):
        recording = self.upload('u.csv', unicorn_csv(lost=(1300, 1800), comma=True) + b'\n1,5;2')
        eeg = recording.metadata['streams'][0]
        self.assertEqual((eeg['sample_count'], eeg['duration_s']), (4500, 19.996))
        self.assertEqual([marker['rel'] for marker in recording.metadata['streams'][2]['markers']], [5.0, 10.0, 15.0])

    def test_a_time_column_gives_the_rate(self):
        for factor, name in ((1, 'Time'), (1000, 'timestamp (ms)')):
            rows = [f'{name},Fz,Cz'] + [f'{(3 + i / 500) * factor:.6f},{i % 7},{i % 5}' for i in range(2000)]
            eeg = self.upload('t.csv', '\n'.join(rows).encode()).metadata['streams'][0]
            self.assertEqual((eeg['nominal_srate'], eeg['channels'], eeg['duration_s']), (500.0, ['Fz', 'Cz'], 3.998), name)

    def test_rounded_and_bundled_times_give_the_right_rate(self):
        rounded = [f'{round(i * 1000 / 256)}' for i in range(5120)]
        bundled = [f'{(i // 12 * 12 + 11) / 256:.4f}' for i in range(5120)]
        trembling = [f'{i / 256 + (i * 7 % 13 - 6) / 1000:.4f}' for i in range(5120)]
        stamped_on_arrival = [f'{(i // 12 * 12 + 11) / 256 + i % 12 / 100000:.5f}' for i in range(5120)]
        in_large_bundles = [f'{i // 40 * 40 / 256 + i % 40 / 100000:.5f}' for i in range(1, 5121)]
        for times in (rounded, bundled, trembling, stamped_on_arrival, in_large_bundles):
            rows = ['time,Fz'] + [f'{moment},{20 * math.sin(2 * math.pi * 10 * i / 256):.3f}' for i, moment in enumerate(times)]
            recording = self.upload('t.csv', '\n'.join(rows).encode())
            eeg = recording.metadata['streams'][0]
            self.assertEqual((eeg['nominal_srate'], eeg['sample_count']), (256.0, 5120))
            self.assertAlmostEqual(eeg['duration_s'], 20, delta=0.1)
            self.assertGreater(self.bands(recording)['segments'][0]['relative'][0][2], 0.95)

    def test_frequent_pauses_do_not_slow_the_rate_down(self):
        rows = ['time,Fz'] + [f'{i / 250 + i // 75 * 2:.4f},{i % 9}' for i in range(6000)]
        self.assertEqual(self.upload('t.csv', '\n'.join(rows).encode()).metadata['streams'][0]['nominal_srate'], 250.0)

    def test_a_clock_that_runs_a_little_off_stays_in_step(self):
        rows = ['time;Fz;TRIG'] + [f'{i / 249.2:.5f};{i % 9};{7 if i == 45000 else 0}'.replace('.', ',') for i in range(50000)]
        eeg, markers = self.upload('t.csv', '\n'.join(rows).encode()).metadata['streams']
        self.assertEqual((eeg['nominal_srate'], eeg['sample_count']), (249.0, 50000))
        self.assertAlmostEqual(eeg['duration_s'], 49999 / 249.2, delta=0.01)
        self.assertAlmostEqual(markers['markers'][0]['rel'], 45000 / 249.2, delta=0.01)

    def test_a_dead_channel_does_not_cost_the_others(self):
        rows = ['Time\tFz\tCz\tPz'] + [f'{i / 250:.3f}\t{i % 7},5\t\t{"" if i < 100 else i % 5}' for i in range(2500)]
        recording = self.upload('t.csv', '\n'.join(rows).encode())
        eeg = recording.metadata['streams'][0]
        self.assertEqual((eeg['channels'], eeg['sample_count']), (['Fz', 'Pz'], 2500))
        overview = self.client.get(f'/api/recordings/{recording.id}/xdf-stream/', {'stream': 1})
        self.assertEqual(overview.status_code, 200)
        json.loads(json.dumps(json.loads(overview.content), allow_nan=False))
        self.assertEqual(max(overview.data['series'][0]['max']), 6.5)

    def test_the_converted_copy_goes_with_the_recording(self):
        with tempfile.TemporaryDirectory() as folder, self.settings(ANALYSIS_CACHE_DIR=folder):
            recording, other = self.upload('u.csv', unicorn_csv()), self.upload('v.csv', unicorn_csv(seconds=5))
            copies = Path(folder) / 'signals'
            self.assertEqual(len(list(copies.iterdir())), 2)
            with self.captureOnCommitCallbacks(execute=True):
                self.assertEqual(self.client.delete(f'/api/recordings/{recording.id}/').status_code, 204)
            self.assertEqual([entry.name for entry in copies.iterdir()], [Path(signal_files.signal_path(other)).name])
            old = next(copies.iterdir())
            os.utime(old, (0, 0))
            signal_files._prune(copies)
            self.assertEqual(list(copies.iterdir()), [])

    def test_the_report_reads_files_from_before(self):
        recording = self.upload('u.csv', unicorn_csv(seconds=5))
        Recording.objects.filter(id=recording.id).update(metadata={})
        files = self.client.get(f'/api/sessions/{self.session.id}/report/').json()['uploaded_files']
        self.assertEqual(len(files[0]['lsl']['streams']), 3)

    def test_bdf_and_edf(self):
        for name, width in (('u.bdf', 3), ('u.edf', 2)):
            recording = self.upload(name, bdf(width=width))
            eeg, markers = recording.metadata['streams']
            self.assertEqual((eeg['channels'], eeg['nominal_srate'], eeg['sample_count']), (['EEG 1', 'EEG 2'], 250.0, 5000), name)
            self.assertEqual([(marker['rel'], marker['value']) for marker in markers['markers']], [(5.0, '7'), (8.5, 'Eyes closed')])
            overview = self.client.get(f'/api/recordings/{recording.id}/xdf-stream/', {'stream': 1}).data
            for series in overview['series']:
                self.assertAlmostEqual(max(series['max']), 20, delta=0.1 if width == 3 or series['channel'] == 0 else 35)
            self.assertGreater(self.bands(recording)['segments'][1]['relative'][0][2], 0.9)

    def test_a_record_without_end_is_a_damaged_file(self):
        content = bytearray(bdf(seconds=2))
        content[244:252] = b'inf     '
        self.assertEqual(self.upload('u.bdf', bytes(content)).metadata['error'], 'the file has no values')

    def test_a_file_whose_clock_does_not_begin_at_zero(self):
        eeg, markers = self.upload('u.edf', bdf(width=2, begin=100)).metadata['streams']
        self.assertEqual(([marker['rel'] for marker in markers['markers']], eeg['sample_count']), ([5.0, 8.5], 5000))

    def test_other_files_stay_plain_files(self):
        table = self.upload('list.csv', b'name,age\nA,3\n')
        self.assertEqual(table.metadata, {'format': 'csv'})
        self.assertEqual(self.client.get(f'/api/recordings/{table.id}/xdf-stream/', {'stream': 1}).status_code, 400)
        self.assertFalse(signal_files.has_signal(self.upload('notes.pdf', b'x')))
        broken = self.upload('b.bdf', b'\xffBIOSEMI')
        self.assertIn('damaged', broken.metadata['error'])
        no_rate = self.upload('n.csv', b'Fz,Cz\n1,2\n3,4\n')
        self.assertIn('per second', no_rate.metadata['error'])
        report = self.client.get(f'/api/sessions/{self.session.id}/report/')
        self.assertEqual(report.status_code, 200)

    def test_markers_get_their_names_from_the_presentation(self):
        run = PresentationRun.objects.create(session=self.session, playlist_name='P', started_at=timezone.now(), status='COMPLETED')
        start = timezone.now().timestamp()
        for number, (at, code) in enumerate(((5, 1), (10, 2), (15, 3)), start=1):
            TriggerEvent.objects.create(run=run, sequence=number, kind='trigger', trigger_value=str(code), message=f'Start: Picture {code}',
                                        status='confirmed', client_time=timezone.now(), engine_wall_ns=str(int((start + at + 0.01) * 1e9)))
        for name, content in (('u.csv', unicorn_csv()),):
            recording = self.upload(name, content)
            self.assertEqual([marker.get('label') for marker in recording.metadata['streams'][2]['markers']],
                             ['Start: Picture 1', 'Start: Picture 2', 'Start: Picture 3'])
            check = recording.metadata['trigger_check']
            self.assertEqual((check['matched'], check['triggers_total']), (3, 3))
        self.assertEqual(self.client.get('/api/sessions/status/').json()[str(self.session.id)]['trigger_check'], 'ok')

    def test_the_marker_check_reads_bdf_too(self):
        recording = self.upload('u.bdf', bdf())
        answer = self.client.get(f'/api/recordings/{recording.id}/trigger-analysis/', {'sampling_rate': 100})
        self.assertEqual((answer.status_code, answer.data['summary']['file_triggers'], answer.data['summary']['sampling_rate']), (200, 2, 250.0))

    def test_files_from_before_are_read_when_they_are_needed(self):
        recording = self.upload('u.csv', unicorn_csv())
        Recording.objects.filter(id=recording.id).update(metadata={})
        listed = self.client.get('/api/analysis/recordings/', {'signal': 'eeg', 'event': self.event.id})
        self.assertEqual(listed.status_code, 200, listed.data)
        self.assertEqual([entry['file'].endswith('.csv') for entry in listed.data['recordings']], [True])

    def test_the_bids_export_takes_them(self):
        self.upload('u.csv', unicorn_csv())
        answer = self.client.get('/api/export/sessions/', {'layout': 'bids'})
        body = b''.join(answer.streaming_content) if answer.streaming else answer.content
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            names = archive.namelist()
            sidecar = json.loads(archive.read(next(name for name in names if name.endswith('_eeg.json'))))
        self.assertTrue(any(name.startswith('sourcedata/') and name.endswith('.csv') for name in names), names)
        self.assertEqual(sidecar['SoftwareVersions'], 'CSV file, converted by the EEG Framework')

    def test_the_original_file_is_untouched(self):
        content = unicorn_csv()
        recording = self.upload('u.csv', content)
        self.bands(recording)
        with recording.file.open() as handle:
            self.assertEqual(handle.read(), content)
