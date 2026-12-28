import json
import struct
import tempfile
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
import numpy as np

from eeg_api.models import AnalysisRecipe, BiosignalSample, BiosignalStream, Modality, Role
from eeg_api.services.addons.addons import AddonError
from eeg_api.services.addons.analysis_addons import check_analysis_addon
from eeg_api.services.analysis.analysis_recordings import (
    RecordingDataError, list_recordings, load_recording, marker_name, pack_recording, signal_of,
)
from eeg_api.services.signals.xdf_writer import XdfWriter, demo_recording
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin, logged_in_client, login, make_user

ROOT = Path(settings.BASE_DIR).parent
EXAMPLES = ROOT / 'frontend' / 'src' / 'addons' / 'analysis'
RECORDING = '''<!DOCTYPE html><html><head><script type="application/json" id="eeg-analysis">
{"name": "Mittel", "kind": "recording", "signal": "eeg", "settings": [{"key": "ziel", "label": "Marker", "type": "marker", "default": "Ziel"}]}
</script></head><body><script>eeg.analysis(function (input) { return { rows: [{ n: 1 }] } })</script></body></html>'''
PYTHON = '''<!DOCTYPE html><html><head><script type="application/json" id="eeg-analysis">
{"name": "Mit Python", "kind": "recording", "libraries": ["SciPy"]}
</script></head><body><script type="text/python">
import numpy as np, os
from sklearn.decomposition import PCA
import mne.io
def analyse(recording, settings):
    return {'n': 1}
</script></body></html>'''


def unpack(content):
    length = struct.unpack('<I', content[:4])[0]
    head = json.loads(content[4:4 + length].decode('utf-8'))
    start = 4 + length
    times = np.frombuffer(content, dtype='<f8', count=head['samples'], offset=start)
    values = np.frombuffer(content, dtype='<f4', offset=start + 8 * head['samples']).reshape(len(head['channels']), -1)
    return head, times, values


class AddonForRecordingsCheckTests(SimpleTestCase):

    def test_the_ready_made_addons_pass(self):
        for name, signal in (('response', 'eeg'), ('heart', 'pulse'), ('quality', 'eeg'), ('response-mne', 'eeg')):
            checked = check_analysis_addon((EXAMPLES / f'recording-{name}.html').read_text(encoding='utf-8'))
            self.assertEqual((checked['manifest']['kind'], checked['manifest']['signal'], checked['notes']), ('recording', signal, []), name)
        self.assertEqual(checked['manifest']['libraries'], ['numpy', 'matplotlib', 'mne'])

    def test_python_is_recognised_and_its_libraries_are_completed(self):
        manifest = check_analysis_addon(PYTHON)['manifest']
        self.assertEqual((manifest['language'], manifest['libraries']), ('python', ['scipy', 'numpy', 'scikit-learn', 'mne']))
        notes = check_analysis_addon(PYTHON.replace('import mne.io', 'import torch'))['notes']
        self.assertEqual([(n['code'], n['params'].get('name')) for n in notes], [('import_unknown', 'torch')])

    def test_what_cannot_work_is_refused(self):
        for broken, code in ((PYTHON.replace('SciPy', 'tensorflow'), 'library_unknown'),
                             (PYTHON.replace('def analyse', 'def rechne'), 'no_python_function'),
                             (RECORDING.replace('"signal": "eeg"', '"libraries": ["numpy"]'), 'library_needs_python'),
                             (RECORDING.replace('"recording"', '"step"'), 'setting_needs_recording')):
            with self.assertRaises(AddonError) as caught:
                check_analysis_addon(broken)
            self.assertEqual(caught.exception.code, code)

    def test_a_page_is_not_available_while_recordings_are_evaluated(self):
        notes = check_analysis_addon(RECORDING.replace('return {', 'document.title; return {'))['notes']
        self.assertEqual([n['code'] for n in notes], ['page_in_recording'])


class RecordingsForAddonsTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.session = self.make_session()
        self.event = self.session.phase.event_group.event_id
        upload = SimpleUploadedFile('rec.xdf', demo_recording(seconds=30, start=1000.0), content_type='application/octet-stream')
        made = self.client.post('/api/recordings/', {'session': self.session.id, 'file': upload, 'recording_type': 'LSL'}, format='multipart')
        self.assertEqual(made.status_code, 201, made.data)
        self.recording = made.data['id']

    def add_pulse(self):
        modality, _ = Modality.objects.get_or_create(identifier='HR', defaults={'name': 'Heart rate', 'unit': 'bpm'})
        start = timezone.now()
        stream = BiosignalStream.objects.create(session=self.session, modality=modality, unit='bpm', source='Smartwatch (live)', started_at=start)
        BiosignalSample.objects.bulk_create([BiosignalSample(stream=stream, timestamp=start + timedelta(seconds=i), value=60 + i) for i in range(5)])
        return stream

    def test_words(self):
        self.assertEqual([signal_of(t) for t in ('EEG', 'HeartRate', 'ECG', 'ACC')], ['eeg', 'pulse', 'pulse', 'other'])
        self.assertEqual(marker_name('3', '[Block 1] Start: Bild 7'), 'Bild 7')
        self.assertEqual(marker_name('3', ''), '3')

    def test_the_list_names_the_signals_and_markers(self):
        data = self.client.get('/api/analysis/recordings/', {'event': self.event, 'signal': 'eeg'}).data
        self.assertEqual([(r['key'], r['signal'], r['channels'][:2], r['srate']) for r in data['recordings']],
                         [(f'x{self.recording}-1', 'eeg', ['Fz', 'C3'], 250.0)])
        self.assertEqual(data['recordings'][0]['subject'], self.session.subject.identifier)
        self.assertEqual(sorted(data['markers']), ['1', '2', '3'])
        everything = self.client.get('/api/analysis/recordings/', {'event': self.event}).data['recordings']
        self.assertEqual([r['signal'] for r in everything], ['eeg', 'pulse'])
        self.assertEqual(self.client.get('/api/analysis/recordings/').status_code, 400)

    def test_the_values_arrive_without_a_name_and_with_the_right_times(self):
        answer = self.client.get(f'/api/analysis/recordings/x{self.recording}-1/')
        self.assertEqual((answer.status_code, answer['Cache-Control']), (200, 'no-store'))
        head, times, values = unpack(answer.content)
        self.assertEqual((head['signal'], head['unit'], head['srate'], head['samples']), ('eeg', 'µV', 250.0, 7500))
        self.assertEqual(values.shape, (8, 7500))
        self.assertAlmostEqual(times[0], 0.0, places=3)
        self.assertAlmostEqual(times[-1], 29.996, places=3)
        expected = 10 * np.sin(2 * np.pi * 10 * (np.arange(7500) / 250.0) + 1)
        self.assertLess(float(np.abs(values[1] - expected).max()), 1e-3)
        self.assertEqual([(m['time'], m['value']) for m in head['markers']], [(5.0, '1'), (15.0, '2'), (25.0, '3')])
        self.assertNotIn(self.session.subject.identifier, json.dumps(head))

    def test_shaky_blocks_of_an_eeg_keep_their_order_and_late_values_of_a_watch_move_to_their_time(self):
        for rate, stamps, expected in ((4.0, [0.0, 0.5], ([0, 0.25, 0.5, 0.75, 0.75, 0.75, 1, 1.25], list(range(8)))),
                                       (0.0, [0.0, 5.0, 3.0], ([0, 3, 5], [0, 2, 1]))):
            size, writer = 4 if rate else 1, XdfWriter()
            writer.stream(1, 'Cap', 'EEG' if rate else 'HeartRate', ['a'], rate)
            for block, stamp in enumerate(stamps):
                writer.samples(1, [[block * size + i] for i in range(size)], [stamp] + [None] * (size - 1))
            writer.footer(1)
            upload = SimpleUploadedFile('rec.xdf', writer.bytes(), content_type='application/octet-stream')
            made = self.client.post('/api/recordings/', {'session': self.session.id, 'file': upload, 'recording_type': 'LSL'}, format='multipart')
            _head, times, values = unpack(self.client.get(f"/api/analysis/recordings/x{made.data['id']}-1/").content)
            self.assertEqual((times.round(6).tolist(), values[0].tolist()), expected)

    def test_pulse_of_the_database_is_used_only_without_a_recorded_file(self):
        stream = self.add_pulse()
        entries = self.client.get('/api/analysis/recordings/', {'event': self.event, 'signal': 'pulse'}).data['recordings']
        self.assertEqual([r['key'] for r in entries], [f'x{self.recording}-3'])
        self.client.delete(f'/api/recordings/{self.recording}/')
        entries = self.client.get('/api/analysis/recordings/', {'event': self.event, 'signal': 'pulse'}).data['recordings']
        self.assertEqual([(r['key'], r['channels'], r['samples']) for r in entries], [(f'b{stream.id}', ['heart_rate'], 5)])
        head, times, values = unpack(self.client.get(f'/api/analysis/recordings/b{stream.id}/').content)
        self.assertEqual((head['channels'], head['srate'], head['unit']), (['heart_rate'], 0.0, 'bpm'))
        self.assertEqual((times.tolist(), values[0].tolist()), ([0.0, 1.0, 2.0, 3.0, 4.0], [60.0, 61.0, 62.0, 63.0, 64.0]))

    def test_unknown_recordings_and_other_sessions(self):
        for key in ('x999999-1', f'x{self.recording}-2', f'x{self.recording}-77', 'b999999', '../settings', 'x1'):
            self.assertEqual(self.client.get(f'/api/analysis/recordings/{key}/').status_code, 404, key)
        with self.assertRaises(RecordingDataError):
            load_recording(f'x{self.recording}-1', type(self.session).objects.none())
        german = self.client.get('/api/analysis/recordings/x999999-1/', headers={'accept-language': 'de'})
        self.assertEqual(german.json()['detail'], 'Diese Aufnahme gibt es nicht (mehr).')

    def test_the_packed_block_starts_on_a_border_of_eight_bytes(self):
        for name in ('a', 'ab', 'äöü', 'abcdefg'):
            raw = pack_recording({'channels': [name]}, np.arange(3.0), np.ones((3, 1)))
            self.assertEqual((4 + struct.unpack('<I', raw[:4])[0]) % 8, 0)
            self.assertEqual(unpack(raw)[0]['channels'], [name])

    def test_a_session_without_recordings_is_simply_missing(self):
        self.client.delete(f'/api/recordings/{self.recording}/')
        self.assertEqual(list_recordings([type(self.session).objects.get(pk=self.session.id)])['recordings'], [])


class RightForRecordingAddonsTests(TestCase):

    def test_the_right_follows_the_analysis_builder_and_can_be_set_apart(self):
        analyst = login(make_user('anna', ['analyst']))
        self.assertEqual(analyst.post('/api/analysis/addons/', {'html': RECORDING}, format='json').status_code, 201)
        role = Role.objects.create(name='Nur Tabellen', permissions={'analyses': 'edit', 'recording_addons': 'none'})
        ben = login(make_user('ben', roles=[role]))
        refused = ben.post('/api/analysis/addons/', {'html': RECORDING}, format='json')
        self.assertEqual((refused.status_code, refused.data['error_code']), (403, 'RECORDING_ADDONS_RIGHT'))
        self.assertEqual(ben.get('/api/analysis/recordings/', {'event': 1}).status_code, 403)
        self.assertEqual(ben.get('/api/analysis/recordings/x1-1/').status_code, 403)
        role = Role.objects.create(name='Nur auswerten', permissions={'analyses': 'edit', 'recording_addons': 'view'})
        carl = login(make_user('carl', roles=[role]))
        self.assertEqual(carl.post('/api/analysis/addons/', {'html': RECORDING}, format='json').status_code, 403)
        self.assertEqual(carl.get('/api/analysis/recordings/x1-1/').status_code, 404)

    def test_an_explicit_none_is_kept_in_the_role(self):
        admin = logged_in_client()
        made = admin.post('/api/roles/', {'name': 'R', 'permissions': {'analyses': 'edit', 'recording_addons': 'none', 'studies': 'none'}}, format='json')
        self.assertEqual(made.status_code, 201, made.data)
        self.assertEqual(Role.objects.get(name='R').permissions, {'analyses': 'edit', 'recording_addons': 'none'})


class PicturesOfAnAnalysisTests(TestCase):

    def test_pictures_are_kept_apart_from_the_list(self):
        client = logged_in_client()
        made = client.post('/api/analysis/recipes/', {'name': 'A', 'steps': []}, format='json').data
        picture = {'label': 'P-001', 'name': 'Kurve', 'src': 'data:image/png;base64,AAAA'}
        saved = client.patch(f"/api/analysis/recipes/{made['id']}/", {'pictures': {'s1': [picture]}}, format='json')
        self.assertEqual(saved.status_code, 200, saved.data)
        self.assertEqual(client.get(f"/api/analysis/recipes/{made['id']}/").data['pictures'], {'s1': [picture]})
        self.assertNotIn('pictures', client.get('/api/analysis/recipes/').data[0])
        for bad in ({'s1': 'x'}, {'s1': [{'src': 'https://example.org/a.png'}]}, {'s1': [{'src': 'data:text/html,<b>'}]}, []):
            self.assertEqual(client.patch(f"/api/analysis/recipes/{made['id']}/", {'pictures': bad}, format='json').status_code, 400, bad)
        self.assertEqual(AnalysisRecipe.objects.get().pictures, {'s1': [picture]})


class RunnerPageTests(SimpleTestCase):

    def test_the_page_for_addons_is_sealed_and_the_app_stays_without_eval(self):
        from django.test import RequestFactory
        from django.middleware.csp import ContentSecurityPolicyMiddleware
        from core.urls import frontend
        with tempfile.TemporaryDirectory() as folder:
            source = (ROOT / 'frontend' / 'public' / 'addon-runner.html').read_text(encoding='utf-8')
            (Path(folder) / 'addon-runner.html').write_text(source, encoding='utf-8')
            (Path(folder) / 'index.html').write_text('<html></html>', encoding='utf-8')
            with override_settings(FRONTEND_DIST=folder):
                answers = {path: ContentSecurityPolicyMiddleware(lambda request, path=path: frontend(request, path))(RequestFactory().get(f'/{path}'))
                           for path in ('addon-runner.html', '')}
                runner, app = (answers[path]['Content-Security-Policy'] for path in ('addon-runner.html', ''))
                self.assertEqual(answers['addon-runner.html']['X-Frame-Options'], 'SAMEORIGIN')
                for answer in answers.values():
                    answer.close()
        self.assertIn('sandbox allow-scripts;', runner)
        self.assertNotIn('allow-same-origin', runner)
        self.assertIn("connect-src 'none'", runner)
        self.assertIn("default-src 'none'", runner)
        self.assertNotIn('unsafe-eval', app)
        self.assertIn("connect-src 'none'", source)
