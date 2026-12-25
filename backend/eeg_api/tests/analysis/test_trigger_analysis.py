import io
from datetime import datetime, timedelta, timezone as dt_timezone

from django.core.files.base import ContentFile
from django.test import TestCase

from eeg_api.models import PresentationRun, Recording, TriggerEvent
from eeg_api.services.analysis.trigger_analysis import normalize_value, read_file_triggers
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin

RATE = 250
BASE = 1_790_000_000.0


def unicorn_csv(seconds, triggers):
    lines = ['EEG 1, EEG 2, CNT, VALID, DT, TRIG']
    for n in range(seconds * RATE):
        lines.append(f"1.000,2.000,{n + 1}.000,1.000,4.000,{triggers.get(n, 0)}.000")
    return ('\n'.join(lines) + '\n').encode()


class TriggerAnalysisTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.session = self.make_session()
        self.file_triggers = {500: 1, 1500: 10, 2500: 9, 2501: 1, 3500: 10, 4500: 9}
        self.recording = self.add_recording(unicorn_csv(20, self.file_triggers))
        run = PresentationRun.objects.create(session=self.session, playlist_name='Faces',
                                             started_at=datetime.fromtimestamp(BASE, tz=dt_timezone.utc))
        jitter = [0.004, -0.006, 0.002, 0.0, -0.003]
        sent = [(500, '1'), (1500, '10'), (2500, '9'), (2501, '1'), (3500, '10')]
        seq = 0
        for (sample, value), j in zip(sent, jitter):
            seq += 1
            self.add_trigger(run, seq, value, BASE + 7 + sample / RATE + j)
        seq += 1
        self.add_trigger(run, seq, '2', BASE + 7 + 15.0)
        seq += 1
        self.add_trigger(run, seq, '9', BASE + 7 + 17.0, status='udp_failed')

    def add_recording(self, content, name='subject.csv'):
        rec = Recording(session=self.session, recording_type='EEG', slot_label='EEG')
        rec.file.save(name, ContentFile(content), save=True)
        return rec

    def add_trigger(self, run, sequence, value, seconds, status='confirmed'):
        TriggerEvent.objects.create(
            run=run, sequence=sequence, kind='trigger', trigger_value=value, message=f'stim {sequence}',
            status=status, client_time=datetime.fromtimestamp(seconds, tz=dt_timezone.utc) + timedelta(milliseconds=3),
            engine_wall_ns=str(int(seconds * 1e9)),
        )

    def test_reader_finds_onsets(self):
        parsed = read_file_triggers(io.StringIO(unicorn_csv(20, self.file_triggers).decode()))
        self.assertEqual(parsed['trigger_column'], 'TRIG')
        self.assertEqual(parsed['samples'], 20 * RATE)
        self.assertEqual(parsed['estimated_rate'], 250.0)
        self.assertEqual(parsed['triggers'],
                         [(500, '1'), (1500, '10'), (2500, '9'), (2501, '1'), (3500, '10'), (4500, '9')])
        self.assertEqual(normalize_value('10.0'), '10')
        self.assertEqual(normalize_value(' S1 '), 'S1')

    def test_analysis_matches_log_and_file(self):
        response = self.client.get(f'/api/recordings/{self.recording.id}/trigger-analysis/')
        self.assertEqual(response.status_code, 200, response.data)
        summary = response.data['summary']
        self.assertEqual(summary['file_triggers'], 6)
        self.assertEqual(summary['matched'], 5)
        self.assertEqual(summary['missing'], 1)
        self.assertEqual(summary['not_sent'], 1)
        self.assertEqual(summary['extra'], 1)
        self.assertLess(summary['deviation_max_ms'], 10)
        results = {(r['result'], r['trigger_value']) for r in response.data['rows']}
        self.assertIn(('missing', '2'), results)
        self.assertIn(('not_sent', '9'), results)
        self.assertIn(('extra', '9'), results)

    def test_strict_tolerance_and_parameters(self):
        strict = self.client.get(f'/api/recordings/{self.recording.id}/trigger-analysis/', {'tolerance_ms': 1})
        self.assertLess(strict.data['summary']['matched'], 5)
        bad = self.client.get(f'/api/recordings/{self.recording.id}/trigger-analysis/', {'sampling_rate': 'abc'})
        self.assertEqual(bad.status_code, 400)

    def test_csv_download(self):
        response = self.client.get(f'/api/recordings/{self.recording.id}/trigger-analysis/', {'download': 1})
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/csv', response['Content-Type'])
        lines = response.content.decode('utf-8-sig').strip().splitlines()
        self.assertTrue(lines[0].startswith('result;trigger_value'))
        self.assertEqual(len(lines), 1 + 8)

    def test_file_without_trigger_column(self):
        rec = self.add_recording(b'Fp1,Fz,Counter\n1,2,1\n', name='plain.csv')
        response = self.client.get(f'/api/recordings/{rec.id}/trigger-analysis/')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data['error_code'], 'NO_TRIGGER_COLUMN')
        self.assertEqual(response.data['columns'], ['Fp1', 'Fz', 'Counter'])
