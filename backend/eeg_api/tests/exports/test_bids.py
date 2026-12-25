import gzip
import io
import json
import struct
import zipfile

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from eeg_api.models import AuditLogEntry, DeviceInstance, PresentationRun, Recording, TriggerEvent
from eeg_api.services.exports import bids_writer as bw
from eeg_api.tests.fixture_files import upload_xdf
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin


class BidsExportTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.subject.gender = 'F'
        self.subject.save()
        self.first = self.make_session(phase=self.phase_a_intro)
        self.second = self.make_session(phase=self.phase_b_intro)
        self.without_xdf = self.make_session(phase=self.phase_a_rec)
        self.rec_first = upload_xdf(self.client, self.first, seconds=30)
        self.rec_second = upload_xdf(self.client, self.second, seconds=12, name='second.xdf')
        setup = DeviceInstance.objects.create(
            session=self.first,
            device_snapshot={'device_model': {'name': 'Unicorn Hybrid Black', 'manufacturer': 'g.tec'},
                             'channels': ['Fz', 'C3', 'Cz', 'C4', 'Pz', 'PO7', 'Oz', 'PO8']},
            final_channels={'Fz': 'GOOD', 'Cz': 'NOISY'})
        Recording.objects.filter(pk=self.rec_first).update(device_instance=setup)
        run = PresentationRun.objects.create(session=self.first, playlist_name='Faces', started_at=timezone.now())
        TriggerEvent.objects.create(run=run, sequence=1, kind='trigger', trigger_value='1', message='Bild A',
                                    status='confirmed', client_time=timezone.now(), lsl_time=1005.0)

    def get(self, **params):
        return self.client.get('/api/export/sessions/', {'layout': 'bids', 'event': self.event.id, **params})

    def test_preview_counts_sessions_with_xdf(self):
        data = self.get(preview=1).data
        self.assertEqual((data['sessions'], data['xdf_sessions'], data['xdf_files'], data['subjects']), (3, 2, 2, 1))
        self.assertGreater(data['files_bytes'], 0)

    def test_dataset_is_bids(self):
        response = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment; filename="Test_Study_BIDS_', response['Content-Disposition'])
        archive = zipfile.ZipFile(io.BytesIO(b''.join(response.streaming_content)))
        names = set(archive.namelist())
        second = f"Intro{self.phase_b_intro.pk}"
        base = 'sub-S001/ses-Intro/eeg/sub-S001_ses-Intro_task-TestStudy'
        for name in ('dataset_description.json', 'README.md', 'participants.tsv', 'participants.json',
                     'sub-S001/sub-S001_sessions.tsv', f'{base}_eeg.vhdr', f'{base}_eeg.vmrk', f'{base}_eeg.eeg',
                     f'{base}_eeg.json', f'{base}_channels.tsv', f'{base}_events.tsv', f'{base}_events.json',
                     f'{base}_recording-HeartRate_physio.tsv.gz', f'{base}_recording-HeartRate_physio.json',
                     f'sub-S001/ses-{second}/eeg/sub-S001_ses-{second}_task-TestStudy_eeg.vhdr',
                     'sourcedata/sub-S001/ses-Intro/sub-S001_ses-Intro_original.xdf'):
            self.assertIn(name, names)
        self.assertFalse(any('Recording' in n for n in names))

        description = json.loads(archive.read('dataset_description.json'))
        self.assertEqual((description['Name'], description['BIDSVersion']), ('Test Study', bw.BIDS_VERSION))
        self.assertEqual(archive.read('participants.tsv').decode(), 'participant_id\tsex\tage\nsub-S001\tF\tn/a\n')

        sidecar = json.loads(archive.read(f'{base}_eeg.json'))
        self.assertEqual((sidecar['TaskName'], sidecar['SamplingFrequency'], sidecar['PowerLineFrequency']),
                         ('Test Study', 250.0, 50))
        self.assertEqual((sidecar['EEGChannelCount'], sidecar['RecordingDuration']), (8, 30.0))
        self.assertEqual((sidecar['Manufacturer'], sidecar['DeviceSerialNumber']), ('g.tec', 'UN-2021.05.36'))

        channels = archive.read(f'{base}_channels.tsv').decode().splitlines()
        self.assertEqual(channels[0], 'name\ttype\tunits\tsampling_frequency\tstatus\tstatus_description')
        self.assertEqual(channels[1], 'Fz\tEEG\tuV\t250.0\tgood\tn/a')
        self.assertEqual(channels[3], 'Cz\tEEG\tuV\t250.0\tbad\tdevice setup: NOISY')

        events = archive.read(f'{base}_events.tsv').decode().splitlines()
        self.assertEqual(events[1], '5.000000\tn/a\tBild A\t1\t1250\tEEGFramework-Markers')
        self.assertEqual(len(events), 4)
        self.assertIn('Mk2=Stimulus,1,1251,1,0', archive.read(f'{base}_eeg.vmrk').decode())
        header = archive.read(f'{base}_eeg.vhdr').decode()
        self.assertIn('BinaryFormat=IEEE_FLOAT_32', header)
        self.assertIn('Ch1=Fz,,1,µV', header)

        data = archive.read(f'{base}_eeg.eeg')
        self.assertEqual(len(data), 7500 * 8 * 4)
        self.assertAlmostEqual(struct.unpack('<8f', data[:32])[1], 8.4147, places=3)

        physio = json.loads(archive.read(f'{base}_recording-HeartRate_physio.json'))
        self.assertEqual((physio['SamplingFrequency'], physio['Columns']), (1.0, ['heart_rate']))
        rows = gzip.decompress(archive.read(f'{base}_recording-HeartRate_physio.tsv.gz')).decode().split()
        self.assertEqual(rows[:3], ['70.0', '71.0', '72.0'])
        self.assertTrue(AuditLogEntry.objects.filter(action='export', target_label='Sessions (bids)').exists())

    def test_without_xdf_files_the_dataset_is_empty_but_valid(self):
        Recording.objects.all().delete()
        archive = zipfile.ZipFile(io.BytesIO(b''.join(self.get().streaming_content)))
        self.assertEqual(sorted(archive.namelist()),
                         ['README.md', 'dataset_description.json', 'participants.json', 'participants.tsv'])


class BidsWriterTests(SimpleTestCase):

    def test_labels_are_letters_and_digits_and_unique(self):
        self.assertEqual(bw.bids_label('P-01 (Pilot)'), 'P01Pilot')
        self.assertEqual(bw.bids_label('äöü', 'x'), 'x')
        used = set()
        self.assertEqual([bw.unique_label('Intro', used, 7), bw.unique_label('Intro', used, 9)], ['Intro', 'Intro9'])

    def test_channel_names_and_types_of_the_unicorn(self):
        labels = ['EEG 1', 'EEG 2', '', 'Fz'] + ['AccX', 'GyrZ', 'Battery', 'Counter', 'Validation']
        names = bw.channel_names(labels, 9, ['Cz', 'C3', 'C4'])
        self.assertEqual(names[:4], ['Cz', 'C3', 'C4', 'Fz'])
        self.assertEqual([bw.channel_kind(n) for n in names[4:]],
                         [('MISC', 'g'), ('MISC', 'deg/s'), ('MISC', '%'), ('MISC', 'n/a'), ('MISC', 'n/a')])
        self.assertEqual(bw.channel_names(['Fz', 'Fz'], 2), ['Fz', 'Fz_2'])
        self.assertEqual(bw.channel_status('Oz', {'Oz': 'BAD'}), ('bad', 'device setup: BAD'))
        self.assertEqual(bw.channel_status('Oz', {}), ('n/a', 'n/a'))

    def test_irregular_values_are_interpolated_onto_a_grid(self):
        grid = bw.resample([0.0, 2.0, 3.0], [[60.0], [80.0], [float('nan')]], 0.0, 3.0, 1.0)
        self.assertEqual(grid[:3], [[60.0], [70.0], [80.0]])
        self.assertTrue(grid[3][0] != grid[3][0])
