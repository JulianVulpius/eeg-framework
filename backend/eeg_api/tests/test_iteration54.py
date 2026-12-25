import os
import shutil
import tempfile
from pathlib import Path
from unittest import skipIf

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from eeg_api.models import (
    Component, ComponentType, MetaDataDefinition, MetaDataGroup, Page, PageGroup, PresentationRun, TriggerEvent, TriggerGroup,
)
from eeg_api.services import eeg_bands, signal_markers, templates, xdf_data
from eeg_api.services.answer_values import normalize_metadata_value
from eeg_api.services.xdf import XdfError, read_xdf
from eeg_api.services.xdf_writer import demo_recording

from .test_auth import login, make_user
from .test_iteration11 import ImportFixture

NEEDS_NUMPY = skipIf(eeg_bands.np is None, 'numpy is not installed (backend: venv\\Scripts\\python.exe -m pip install -r requirements.txt)')

START = 1000.0
MARKERS = [(START + 5.0, '1'), (START + 12.0, '91'), (START + 15.0, '99'), (START + 25.0, '2')]
EVENTS = [{'lsl_time': START + 5.0, 'trigger_value': '1', 'message': 'Start: Bild A'},
          {'lsl_time': START + 12.0, 'trigger_value': '91', 'message': 'Manual: Störung: Bewegung'},
          {'lsl_time': START + 15.0, 'trigger_value': '99', 'message': 'Manual: Störung Ende'},
          {'lsl_time': START + 25.0, 'trigger_value': '2', 'message': 'Start: Bild B'}]


class BlockTests(TestCase):
    def test_a_recipe_with_the_new_blocks_is_saved(self):
        client = login(make_user('anna', role_keys=['analyst']))
        steps = [{'id': 'a', 'type': 'source', 'kind': 'eeg', 'band': '__all', 'exclude': 'Störung', 'exclude_buffer': 1},
                 {'id': 'b', 'type': 'reshape', 'kind': 'wide', 'by': ['subject'], 'names': 'label', 'value': 'value'},
                 {'id': 'c', 'type': 'compute', 'kind': 'baseline', 'columns': ['value'], 'condition': 'label', 'reference': 'Ruhe'},
                 {'id': 'd', 'type': 'test', 'kind': 'wilcoxon', 'first': 'w_b_ruhe', 'second': 'w_b_lied_a'},
                 {'id': 'e', 'type': 'chart', 'kind': 'means', 'x': 'label', 'y': 'value', 'error': 'ci'}]
        response = client.post('/api/analysis/recipes/', {'name': 'Reize vergleichen', 'steps': steps}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual([step['type'] for step in response.data['steps']], ['source', 'reshape', 'compute', 'test', 'chart'])
        unknown = client.post('/api/analysis/recipes/', {'name': 'x', 'steps': [steps[0], {'id': 'z', 'type': 'pivot'}]}, format='json')
        self.assertEqual(unknown.status_code, 400)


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
        self.assertTrue(header.endswith(';measure;value;band_delta;band_theta;band_alpha;band_beta;band_gamma'), header)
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


class WideScaleTests(TestCase):

    def test_a_scale_may_run_from_0_to_100_but_not_further(self):
        client = login(make_user('leitung', role_keys=['study_lead']))
        wide = client.post('/api/metadata/definitions/', {'name': 'Anspannung', 'expected_data_type': 'SCALE', 'min_value': 0,
                                                          'max_value': 100, 'scale_min_label': 'gar nicht', 'scale_max_label': 'extrem'},
                           format='json')
        self.assertEqual(wide.status_code, 201, wide.data)
        self.assertEqual((wide.data['min_value'], wide.data['max_value']), (0, 100))
        too_wide = client.post('/api/metadata/definitions/', {'name': 'Zu breit', 'expected_data_type': 'SCALE', 'min_value': 0,
                                                              'max_value': 101}, format='json')
        self.assertEqual(too_wide.status_code, 400)
        self.assertIn('max_value', too_wide.data)
        question = MetaDataDefinition.objects.get(pk=wide.data['id'])
        self.assertEqual(normalize_metadata_value(question, '100'), '100')
        self.assertEqual(normalize_metadata_value(question, 37), '37')
        for wrong in ('101', '-1', '36.5'):
            with self.assertRaises(ValueError):
                normalize_metadata_value(question, wrong)


class NewTemplateTests(TestCase):
    def setUp(self):
        self.client = login(make_user('leitung', role_keys=['study_lead']))

    def test_three_more_forms(self):
        answer = self.client.post('/api/templates/', {'packs': ['eeg_conditions', 'sleep', 'mood']}, format='json')
        self.assertEqual(answer.status_code, 201, answer.data)
        self.assertEqual(set(answer.data['created']), {'eeg_conditions', 'sleep', 'mood'})
        mood = MetaDataGroup.objects.get(name='Vorlage: Befinden jetzt (kurz)')
        questions = list(MetaDataDefinition.objects.filter(metadatagroupdefinition__group=mood).order_by('metadatagroupdefinition__order'))
        self.assertEqual([q.name for q in questions], ['Entspannt (jetzt)', 'Wohl (jetzt)', 'Müde (jetzt)'])
        self.assertEqual({(q.expected_data_type, q.min_value, q.max_value, q.scale_min_label, q.scale_max_label) for q in questions},
                         {('SCALE', 1, 10, 'gar nicht', 'sehr')})
        eeg = MetaDataGroup.objects.get(name='Vorlage: EEG-Vorbedingungen')
        self.assertEqual(MetaDataDefinition.objects.filter(metadatagroupdefinition__group=eeg).count(), 10)
        self.assertTrue(MetaDataDefinition.objects.filter(name='Schlafqualität', expected_data_type='SCALE').exists())
        listing = {pack['id']: pack for pack in self.client.get('/api/templates/').data}
        self.assertEqual({pack_id: listing[pack_id]['count'] for pack_id in ('eeg_conditions', 'sleep', 'mood', 'disturbance_markers')},
                         {'eeg_conditions': 10, 'sleep': 6, 'mood': 3, 'disturbance_markers': 12})
        self.assertTrue(listing['mood']['added'])
        self.assertFalse(listing['disturbance_markers']['added'])

    def test_markers_with_keys_for_disturbances(self):
        answer = self.client.post('/api/templates/', {'packs': ['disturbance_markers', 'markers']}, format='json')
        self.assertEqual(answer.status_code, 201, answer.data)
        group = TriggerGroup.objects.get(name='Vorlage: Marker mit Störungen')
        self.assertEqual(set(group.default_roles), set(TriggerGroup.ROLE_KEYS))
        keys = {mapping.key_code: mapping.definition.name for mapping in group.hotkey_mappings.all()}
        self.assertEqual(keys, {'m': 'Manuelle Markierung', 'b': 'Störung: Bewegung', 'g': 'Störung: Geräusch', 'v': 'Störung: Visuell',
                                's': 'Störung: Sonstiges', 'e': 'Störung Ende'})
        self.assertEqual(group.triggers.filter(name='Stimulus Start').count(), 1)
        self.assertEqual(TriggerGroup.objects.get(name='Vorlage: Standardmarker').triggers.get(name='Stimulus Start'),
                         group.triggers.get(name='Stimulus Start'))
        self.assertEqual(TriggerGroup.objects.get(name='Vorlage: Standardmarker').hotkey_mappings.get().key_code, 'm')

    def test_the_names_of_the_markers_are_what_the_analysis_looks_for(self):
        for lang in ('de', 'en'):
            word = templates.DISTURBANCE_WORD[lang]
            position = 1 if lang == 'de' else 2
            names = [trigger[position] for trigger in templates.DISTURBANCE_MARKERS['triggers'][len(templates.MARKERS['triggers']):]]
            markers = [{'rel': float(i), 'value': str(90 + i), 'label': f'Manual: {name}'} for i, name in enumerate(names)]
            markers.insert(0, {'rel': -5.0, 'value': '1', 'label': 'Start: Bild A'})
            kept, windows = signal_markers.split_disturbances(markers, signal_markers.exclusion(word, 0))
            self.assertEqual([m['label'] for m in kept], ['Start: Bild A'], lang)
            self.assertEqual(windows, [(0.0, 0.0), (1.0, 1.0), (2.0, 2.0), (3.0, 4.0)], lang)


TASKS = Path(__file__).resolve().parents[3] / 'frontend' / 'src' / 'addons' / 'tasks'


class ExperimentTemplateTests(TestCase):

    def setUp(self):
        self.client = login(make_user('leitung', role_keys=['study_lead']))
        self.rest = {'rest_eeg': {'name': 'Vorlage: Ruhe-EEG (Augen auf / Augen zu)', 'html': (TASKS / 'rest-eeg.html').read_text(encoding='utf-8')}}
        self.block = {'stimulus_block': {'name': 'Vorlage: Reize bewerten und ordnen',
                                         'html': (TASKS / 'stimulus-block.html').read_text(encoding='utf-8')}}

    def post(self, experiment, tasks, client=None):
        return (client or self.client).post('/api/templates/experiments/', {'experiment': experiment, 'tasks': tasks}, format='json')

    def test_alpha_with_eyes_closed(self):
        listing = self.client.get('/api/templates/experiments/').data
        self.assertEqual([(e['id'], e['added'], e['allowed'], e['tasks']) for e in listing],
                         [('alpha_eyes', False, True, ['rest_eeg']), ('stimuli_compare', False, True, ['stimulus_block'])])
        answer = self.post('alpha_eyes', self.rest)
        self.assertEqual(answer.status_code, 201, answer.data)
        appointment = PageGroup.objects.get(name='Vorlage: Experiment Alpha bei geschlossenen Augen')
        pages = list(Page.objects.filter(pagegrouppage__page_group=appointment).order_by('pagegrouppage__order'))
        self.assertEqual([(page.name.split(' (', 1)[0], page.scope) for page in pages],
                         [('Begrüßung', 'ALL'), ('Befinden', 'ALL'), ('Geräte-Setup', 'ALL'), ('Aufgabe', 'ALL'), ('Aufnahme', 'ADMIN')])
        kinds = [page.components.get().component_type.identifier for page in pages]
        self.assertEqual(kinds, ['TEXT_BLOCK', 'METADATA_FORM', 'DEVICE_SETUP', 'ADDON', 'RECORDING_UPLOAD'])
        task = pages[3].components.get()
        self.assertEqual(task.name, 'Vorlage: Ruhe-EEG (Augen auf / Augen zu)')
        self.assertEqual([t['code'] for t in task.parameter['manifest']['triggers']], ['21', '22', '29'])
        self.assertEqual(task.parameter['settings']['seconds'], 60)
        self.assertEqual(task.parameter['warnings'], [])
        self.assertTrue(MetaDataGroup.objects.filter(pk=task.parameter['metadata_group_id']).exists())
        mood = MetaDataGroup.objects.get(name='Vorlage: Befinden jetzt (kurz)')
        self.assertEqual(pages[1].components.get().parameter['metadata_group_id'], mood.id)
        self.assertEqual(pages[0].name, 'Begrüßung (Alpha bei geschlossenen Augen)')
        self.assertEqual({question.description or '' for question in mood.definitions.all()}, {''})
        self.assertIn(appointment.name, answer.data['created'])
        self.assertTrue(answer.data['templates'][0]['added'])
        again = self.post('alpha_eyes', self.rest)
        self.assertEqual((again.status_code, again.data['created']), (200, []))
        self.assertEqual(PageGroup.objects.filter(name=appointment.name).count(), 1)
        listed = [entry['name'] for entry in self.client.get('/api/page-groups/').data]
        self.assertIn(appointment.name, listed, 'the ready appointment is on the page Appointments')

    def test_comparing_stimuli_uses_what_is_there_and_asks_the_mood_twice(self):
        self.client.post('/api/templates/', {'packs': ['mood']}, format='json')
        existing = self.client.post('/api/components/', {
            'name': 'Vorlage: Reize bewerten und ordnen', 'component_type': ComponentType.objects.get(identifier='ADDON').id,
            'parameter': {'html': self.block['stimulus_block']['html'], 'settings': {'rest_seconds': 30}}}, format='json')
        self.assertEqual(existing.status_code, 201, existing.data)
        answer = self.post('stimuli_compare', self.block)
        self.assertEqual(answer.status_code, 201, answer.data)
        appointment = PageGroup.objects.get(name='Vorlage: Experiment Reize vergleichen')
        pages = list(Page.objects.filter(pagegrouppage__page_group=appointment).order_by('pagegrouppage__order'))
        self.assertEqual([page.name.split(' (', 1)[0] for page in pages],
                         ['Begrüßung', 'Befinden', 'Geräte-Setup', 'Aufgabe', 'Befinden danach', 'Aufnahme'])
        self.assertEqual(pages[3].components.get().id, existing.data['id'])
        self.assertEqual(pages[3].components.get().parameter['settings']['rest_seconds'], 30)
        self.assertEqual(MetaDataGroup.objects.filter(name='Vorlage: Befinden jetzt (kurz)').count(), 1)
        before, after = pages[1].components.get(), pages[4].components.get()
        self.assertNotEqual(before.id, after.id)
        self.assertEqual(before.parameter['metadata_group_id'], after.parameter['metadata_group_id'])

    def test_a_new_task_of_an_experiment_gets_the_settings_of_the_experiment(self):
        self.post('stimuli_compare', self.block)
        task = Component.objects.get(name='Vorlage: Reize bewerten und ordnen')
        self.assertEqual((task.parameter['settings']['rest_seconds'], task.parameter['settings']['points']), (60, 10))

    def test_what_is_refused(self):
        self.assertEqual(self.post('nonsense', {}).status_code, 400)
        missing = self.post('alpha_eyes', {})
        self.assertEqual((missing.status_code, missing.data['error_code']), (400, 'TASK_MISSING'))
        broken = self.post('alpha_eyes', {'rest_eeg': {'name': 'Vorlage: Ruhe', 'html': '<p>kein Add-on</p>'}})
        self.assertEqual((broken.status_code, broken.data['error_code']), (400, 'TASK_INVALID'))
        self.assertFalse(PageGroup.objects.filter(name__startswith='Vorlage: Experiment').exists())
        self.assertFalse(MetaDataGroup.objects.filter(name='Vorlage: Befinden jetzt (kurz)').exists())
        reader = login(make_user('lesen', role_keys=['analyst']))
        self.assertEqual(self.post('alpha_eyes', self.rest, client=reader).status_code, 403)
