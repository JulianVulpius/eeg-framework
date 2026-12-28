import os
import shutil
import tempfile
import time

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from eeg_api.models import PresentationRun, TriggerEvent
from eeg_api.services.analysis import analysis_cache, stats
from eeg_api.services.signals.xdf_writer import demo_recording
from eeg_api.tests.fixture_studies import ImportFixture


class StudyAnalysisTests(ImportFixture, TestCase):

    def test_progress_questions_and_status(self):
        planned = self.client.get('/api/analysis/study/', {'event': self.event.id, 'download': 'progress'})
        self.assertIn(';0 of 1;', planned.content.decode('utf-8-sig'))
        self.post('answers', f'session_id;Fragebogen - Alter;Fragebogen - Stimmung\n{self.session.id};30;gut\n',
                  dry_run=0)
        data = self.client.get('/api/analysis/study/', {'event': self.event.id}).data
        placebo = next(g for g in data['progress']['groups'] if g['name'] == 'Placebo')
        cells = placebo['subjects'][0]['cells']
        self.assertEqual([c['state'] for c in cells], ['complete', 'missing'])
        self.assertEqual(data['progress']['totals'], {'complete': 1, 'missing': 3, 'empty': 0, 'started': 0, 'planned': 4})
        self.assertEqual((placebo['phases'][0]['counts'], data['questions']['sessions']), ({'complete': 1}, 1))
        age = next(q for q in data['questions']['questions'] if q['question'] == 'Alter')
        self.assertEqual((age['cells'][0]['group'], age['cells'][0]['mean']), ('Placebo', 30.0))
        mood = next(q for q in data['questions']['questions'] if q['question'] == 'Stimmung')
        self.assertEqual(mood['total']['counts'], {'gut': 1, 'mittel': 0, 'schlecht': 0})

        csv_text = self.client.get('/api/analysis/study/', {'event': self.event.id, 'download': 'questions'})
        self.assertIn('Fragebogen;Alter;INTEGER;Placebo', csv_text.content.decode('utf-8-sig'))
        self.assertEqual(self.client.get('/api/analysis/study/').status_code, 400)

        states = self.client.get('/api/sessions/status/', {'event': self.event.id}).data
        self.assertEqual(states[str(self.session.id)]['state'], 'complete')
        self.assertEqual(states[str(self.session.id)]['recordings'], 0)

    def test_biosignal_means_per_stimulus(self):
        run = PresentationRun.objects.create(session=self.session, playlist_name='Faces', started_at=timezone.now())
        TriggerEvent.objects.create(run=run, sequence=1, kind='trigger', trigger_value='1', message='Bild A',
                                    status='confirmed', client_time=timezone.now(), lsl_time=1005.0)
        upload = SimpleUploadedFile('rec.xdf', demo_recording(seconds=30, start=1000.0),
                                    content_type='application/octet-stream')
        response = self.client.post('/api/recordings/', {'session': self.session.id, 'recording_type': 'LSL',
                                                         'file': upload}, format='multipart')
        self.assertEqual(response.status_code, 201, response.data)
        data = self.client.get('/api/analysis/biosignals/', {'event': self.event.id, 'stream_type': 'HeartRate'}).data
        self.assertIn('HeartRate', [a['type'] for a in data['available']])
        bild = next(s for s in data['summary'] if s['label'] == 'Bild A')
        self.assertEqual((bild['n'], bild['mean'], bild['group']), (1, 72.0, 'Placebo'))
        states = self.client.get('/api/sessions/status/').data[str(self.session.id)]
        self.assertEqual((states['xdf'], states['trigger_check']), (1, 'ok'))
        download = self.client.get('/api/analysis/biosignals/', {'event': self.event.id, 'stream_type': 'HeartRate',
                                                                  'download': 1})
        self.assertIn('Bild A', download.content.decode('utf-8-sig'))


class StatsTests(SimpleTestCase):

    def test_description(self):
        self.assertEqual(stats.describe(['1', '2', '3', '4', '2,5', 'x'])['sd'], 1.118)
        self.assertEqual(stats.summarize('CHOICE', ['a', 'b', 'a'], ['a', 'b', 'c'])['counts'], {'a': 2, 'b': 1, 'c': 0})
        self.assertEqual(stats.mean_ranks(['["A","B"]', '["B","A"]'])['ranks'], {'A': 1.5, 'B': 1.5})


class AnalysisCacheTests(SimpleTestCase):

    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix='eeg_test_cache_')
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.file = os.path.join(self.folder, 'rec.xdf')
        with open(self.file, 'wb') as handle:
            handle.write(b'XDF:data')
        self.calls = []

    def compute(self):
        self.calls.append(1)
        return {'value': len(self.calls), 'list': [1, None]}

    def test_a_result_is_reused_until_file_or_parameters_change(self):
        cache = os.path.join(self.folder, 'cache')
        first = analysis_cache.cached(cache, 'bands', self.file, {'a': 1}, self.compute)
        again = analysis_cache.cached(cache, 'bands', self.file, {'a': 1}, self.compute)
        self.assertEqual((first, again, len(self.calls)), ({'value': 1, 'list': [1, None]}, first, 1))
        analysis_cache.cached(cache, 'bands', self.file, {'a': 2}, self.compute)
        later = time.time() + 10
        os.utime(self.file, (later, later))
        analysis_cache.cached(cache, 'bands', self.file, {'a': 1}, self.compute)
        self.assertEqual(len(self.calls), 3)
        analysis_cache.cached(None, 'bands', self.file, {'a': 1}, self.compute)
        self.assertEqual(len(self.calls), 4)
        self.assertEqual(analysis_cache.clear(cache), 3)

    def test_errors_are_not_cached_and_old_entries_are_removed(self):
        cache = os.path.join(self.folder, 'cache')

        def broken():
            raise ValueError('no')
        with self.assertRaises(ValueError):
            analysis_cache.cached(cache, 'bands', self.file, {}, broken)
        self.assertFalse(os.path.isdir(os.path.join(cache, 'bands')))
        folder = os.path.join(cache, 'segments')
        os.makedirs(folder)
        for i in range(5):
            with open(os.path.join(folder, f'{i}.json'), 'w') as handle:
                handle.write('{}')
            os.utime(os.path.join(folder, f'{i}.json'), (time.time() - i, time.time() - i))
        old = time.time() - 100 * 86400
        os.utime(os.path.join(folder, '1.json'), (old, old))
        self.assertEqual(analysis_cache.prune(folder, max_entries=3), 2)
        self.assertEqual(sorted(os.listdir(folder)), ['0.json', '2.json', '3.json'])
