import csv
import io
import os
import shutil
import tempfile
import time
import zipfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from eeg_api.models import PresentationRun, Recording, TriggerEvent
from eeg_api.services.xdf import XdfError, read_xdf, summary_text
from eeg_api.services.xdf_writer import XdfWriter, demo_recording
from .fixtures import StudyFixtureMixin, TempMediaMixin
from .test_auth import login, make_user


def write(folder, name, data, age_s=60):
    path = os.path.join(folder, name)
    with open(path, 'wb') as handle:
        handle.write(data)
    past = time.time() - age_s
    os.utime(path, (past, past))
    return path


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


class LslImportTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.incoming = tempfile.mkdtemp(prefix='lsl_incoming_')
        self.addCleanup(shutil.rmtree, self.incoming, ignore_errors=True)
        override = override_settings(EEG_LSL_INCOMING_DIR=self.incoming)
        override.enable()
        self.addCleanup(override.disable)
        self.session = self.make_session()

    def triggers(self, values_and_times):
        run = PresentationRun.objects.create(session=self.session, playlist_name='Music', started_at=timezone.now())
        for i, (value, lsl_time) in enumerate(values_and_times, start=1):
            TriggerEvent.objects.create(run=run, sequence=i, kind='trigger', trigger_value=value,
                                        status='confirmed', client_time=timezone.now(), lsl_time=lsl_time)

    def test_incoming_list(self):
        write(self.incoming, 'S001_session1_20261115-103000.xdf', demo_recording(seconds=10))
        write(self.incoming, 'running.xdf', demo_recording(seconds=2), age_s=0)
        write(self.incoming, 'notes.txt', b'x')
        os.mkdir(os.path.join(self.incoming, 'imported'))
        response = self.client.get('/api/lsl/incoming/')
        self.assertEqual(response.status_code, 200)
        files = {f['name']: f for f in response.data['files']}
        self.assertEqual(set(files), {'S001_session1_20261115-103000.xdf', 'running.xdf'})
        self.assertEqual([s['type'] for s in files['S001_session1_20261115-103000.xdf']['streams']],
                         ['EEG', 'Markers', 'HeartRate'])
        self.assertTrue(files['running.xdf']['in_use'])
        self.assertNotIn('streams', files['running.xdf'])

    def test_import_creates_an_lsl_recording_and_moves_the_original(self):
        write(self.incoming, 'rec.xdf', demo_recording(seconds=10))
        response = self.client.post('/api/lsl/import/', {'session': self.session.id, 'file': 'rec.xdf',
                                                         'description': 'run 1'}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        recording = Recording.objects.get(pk=response.data['recording']['id'])
        self.assertEqual(recording.recording_type, 'LSL')
        self.assertTrue(recording.file.name.startswith('recordings/lsl/Test_Study/'))
        self.assertEqual(len(recording.metadata['streams']), 3)
        self.assertEqual(response.data['recording']['metadata']['streams'][0]['name'], 'UN-2021.05.36')
        self.assertFalse(os.path.exists(os.path.join(self.incoming, 'rec.xdf')))
        self.assertTrue(os.path.exists(os.path.join(self.incoming, 'imported', 'rec.xdf')))
        self.assertTrue(os.path.exists(recording.file.path))
        report = self.client.get(f'/api/sessions/{self.session.id}/report/').data
        lsl = [f for f in report['uploaded_files'] if f['recording_type'] == 'LSL'][0]['lsl']
        self.assertEqual([s['type'] for s in lsl['streams']], ['EEG', 'Markers', 'HeartRate'])

    def test_only_files_directly_in_the_folder(self):
        write(self.incoming, 'ok.xdf', demo_recording(seconds=2))
        for name, code in [('../ok.xdf', 'INVALID_FILE_NAME'), ('sub/ok.xdf', 'INVALID_FILE_NAME'),
                           ('..\\ok.xdf', 'INVALID_FILE_NAME'), ('.hidden.xdf', 'INVALID_FILE_NAME'),
                           ('ok.txt', 'NOT_XDF'), ('', 'INVALID_FILE_NAME')]:
            response = self.client.post('/api/lsl/import/', {'session': self.session.id, 'file': name}, format='json')
            self.assertEqual(response.status_code, 400, name)
            self.assertEqual(response.data['error_code'], code, name)
        missing = self.client.post('/api/lsl/import/', {'session': self.session.id, 'file': 'nope.xdf'}, format='json')
        self.assertEqual(missing.status_code, 404)
        no_session = self.client.post('/api/lsl/import/', {'file': 'ok.xdf'}, format='json')
        self.assertEqual(no_session.status_code, 400)
        self.assertEqual(Recording.objects.count(), 0)

    def test_file_still_being_written_or_broken_is_refused(self):
        write(self.incoming, 'busy.xdf', demo_recording(seconds=2), age_s=0)
        busy = self.client.post('/api/lsl/import/', {'session': self.session.id, 'file': 'busy.xdf'}, format='json')
        self.assertEqual(busy.status_code, 409)
        self.assertEqual(busy.data['error_code'], 'FILE_IN_USE')
        write(self.incoming, 'broken.xdf', b'not xdf at all')
        broken = self.client.post('/api/lsl/import/', {'session': self.session.id, 'file': 'broken.xdf'}, format='json')
        self.assertEqual(broken.data['error_code'], 'NOT_XDF')
        self.assertEqual(Recording.objects.count(), 0)
        self.assertTrue(os.path.exists(os.path.join(self.incoming, 'broken.xdf')))

    def test_sync_check_finds_every_trigger_with_its_lsl_time(self):
        markers = [(1005.0, '1'), (1015.0, '2'), (1025.0, '3')]
        write(self.incoming, 'sync.xdf', demo_recording(seconds=30, start=1000.0, markers=markers))
        self.triggers([('1', 1005.0), ('2', 1015.0002), ('3', 1025.5), ('4', None), ('9', 5000.0)])
        response = self.client.post('/api/lsl/import/', {'session': self.session.id, 'file': 'sync.xdf'}, format='json')
        check = response.data['recording']['metadata']['trigger_check']
        self.assertEqual(check['marker_stream'], 'EEGFramework-Markers')
        self.assertEqual(check['markers'], 3)
        self.assertEqual(check['triggers_total'], 5)
        self.assertEqual(check['triggers_without_lsl_time'], 1)
        self.assertEqual(check['triggers_in_file_window'], 3)
        self.assertEqual(check['matched'], 2)
        self.assertEqual(check['max_deviation_ms'], 0.2)

    def test_rights(self):
        write(self.incoming, 'r.xdf', demo_recording(seconds=2))
        analyst = login(make_user('ana', ['analyst']))
        denied = analyst.post('/api/lsl/import/', {'session': self.session.id, 'file': 'r.xdf'}, format='json')
        self.assertEqual(denied.status_code, 403)
        experimenter = login(make_user('eric', ['experimenter']))
        allowed = experimenter.post('/api/lsl/import/', {'session': self.session.id, 'file': 'r.xdf'}, format='json')
        self.assertEqual(allowed.status_code, 201)

    def test_uploaded_xdf_is_read_and_can_be_read_again(self):
        upload = SimpleUploadedFile('upload.xdf', demo_recording(seconds=5, markers=[(1003.0, '1')]),
                                    content_type='application/octet-stream')
        response = self.client.post('/api/recordings/', {'session': self.session.id, 'recording_type': 'LSL',
                                                         'file': upload}, format='multipart')
        self.assertEqual(response.status_code, 201, response.data)
        recording = Recording.objects.get(pk=response.data['id'])
        self.assertEqual(recording.metadata['streams'][0]['sample_count'], 1250)
        Recording.objects.filter(pk=recording.pk).update(metadata={})
        self.triggers([('1', 1003.0)])
        again = self.client.post(f'/api/recordings/{recording.pk}/xdf/')
        self.assertEqual(again.status_code, 200)
        self.assertEqual(again.data['metadata']['trigger_check']['matched'], 1)
        csv_upload = SimpleUploadedFile('eeg.csv', b'a,b\n1,2\n', content_type='text/csv')
        other = self.client.post('/api/recordings/', {'session': self.session.id, 'recording_type': 'EEG',
                                                      'file': csv_upload}, format='multipart')
        self.assertEqual(other.data['metadata'], {'format': 'csv'})
        self.assertEqual(self.client.post(f"/api/recordings/{other.data['id']}/xdf/").status_code, 400)

    def test_export_lists_the_streams_and_lsl_times(self):
        write(self.incoming, 'exp.xdf', demo_recording(seconds=10))
        self.client.post('/api/lsl/import/', {'session': self.session.id, 'file': 'exp.xdf'}, format='json')
        self.triggers([('1', 1005.0)])
        response = self.client.get('/api/export/sessions/', {'layout': 'zip', 'event': self.event.id})
        archive = zipfile.ZipFile(io.BytesIO(b''.join(response.streaming_content)))
        read = lambda name: list(csv.reader(io.StringIO(archive.read(name).decode('utf-8-sig')), delimiter=';'))
        files = read('files.csv')
        self.assertIn('EEG UN-2021.05.36 (8 ch, 250 Hz', files[1][files[0].index('lsl_streams')])
        markers = read('markers.csv')
        self.assertEqual(markers[1][markers[0].index('lsl_time')], '1005,0')


class TriggerLslTimeTests(StudyFixtureMixin, TestCase):

    def test_presentation_log_keeps_the_lsl_time(self):
        session = self.make_session()
        run = self.client.post('/api/presentation-runs/', {'session': session.id, 'playlist_name': 'M'}, format='json').data
        entry = {'sequence': 1, 'kind': 'trigger', 'trigger_value': '3', 'status': 'confirmed',
                 'client_time': timezone.now().isoformat(), 'lsl_time': 4321.123456}
        no_lsl = dict(entry, sequence=2, lsl_time=None)
        saved = self.client.post(f"/api/presentation-runs/{run['id']}/events/", [entry, no_lsl], format='json')
        self.assertEqual(saved.status_code, 200, saved.data)
        self.assertEqual(TriggerEvent.objects.get(run_id=run['id'], sequence=1).lsl_time, 4321.123456)
        self.assertIsNone(TriggerEvent.objects.get(run_id=run['id'], sequence=2).lsl_time)
        lines = self.client.get(f"/api/presentation-runs/{run['id']}/export/").content.decode().splitlines()
        self.assertIn('lsl_time', lines[1])
        self.assertIn('4321,123456', lines[2])
