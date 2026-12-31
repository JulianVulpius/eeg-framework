import json
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from eeg_api.models import (
    ComponentType, MetaDataGroup, MetaDataGroupDefinition, Page, PageComponent, PageGroupPage, PresentationRun,
)
from eeg_api.services.addons import addons
from eeg_api.services.addons.addons import AddonError
from eeg_api.services.addons.analysis_addons import check_analysis_addon
from eeg_api.tests.fixture_files import ADDON, MINIMAL
from eeg_api.tests.fixtures import StudyFixtureMixin, login, make_user


class AddonCheckTests(SimpleTestCase):

    def test_an_ai_answer_is_cleaned_and_the_manifest_normalized(self):
        answer = 'Gern! Hier ist die Datei:\n```html\n' + ADDON.replace('"number"', '"float"') + '\n```\nViel Erfolg!'
        checked = addons.check_addon(answer)
        self.assertTrue(checked['code'].startswith('<!DOCTYPE html>'))
        self.assertTrue(checked['code'].endswith('</html>'))
        self.assertEqual([o['type'] for o in checked['manifest']['outputs']], ['number', 'integer'])
        self.assertEqual((checked['manifest']['settings'][0]['default'], checked['manifest']['height']), (10, 480))
        self.assertEqual([n['code'] for n in checked['notes']], ['cleaned'])
        self.assertEqual(addons.check_addon(ADDON)['notes'], [])

    def test_hints_for_what_the_sealed_frame_blocks(self):
        code = (ADDON.replace("eeg.trigger('1', 'Kreis');", "localStorage.x = 1; alert('x'); fetch('/api/'); eeg.trigger('7');")
                .replace('</head>', '<script src="https://cdn.example.org/lib.js"></script></head>'))
        notes = {n['code']: n['params'] for n in addons.check_addon(code)['notes']}
        self.assertEqual(set(notes), {'external_url', 'storage_used', 'dialog_used', 'network_used', 'trigger_undeclared'})
        self.assertEqual(notes['trigger_undeclared'], {'codes': '7'})
        no_end = addons.check_addon(ADDON.replace('eeg.complete', 'eeg.save'))['notes']
        self.assertEqual([n['code'] for n in no_end], ['no_complete_call'])

    def test_unusable_code_is_refused_with_a_code(self):
        manifest = '<script type="application/json" id="eeg-addon">{}</script>'
        cases = {
            '': 'code_empty',
            '<html><body>nur Text</body></html>': 'manifest_missing',
            manifest.format('{"name": "x",}'): 'manifest_json',
            manifest.format('["x"]'): 'manifest_not_object',
            manifest.format('{"outputs": []}'): 'name_missing',
            manifest.format('{"name": "x", "outputs": [{"key": "rt mean"}]}'): 'output_key_invalid',
            manifest.format('{"name": "x", "outputs": [{"key": "a"}, {"key": "A"}]}'): 'output_key_twice',
            manifest.format('{"name": "x", "outputs": [{"key": "a", "type": "date"}]}'): 'output_type_invalid',
            manifest.format('{"name": "x", "settings": [{"key": "c", "type": "choice"}]}'): 'setting_options_missing',
            manifest.format('{"name": "x", "triggers": [{"code": "a b"}]}'): 'trigger_code_invalid',
            ADDON.replace('<body>', '<body>' + 'x' * addons.MAX_HTML_BYTES): 'code_too_large',
        }
        for code, expected in cases.items():
            with self.assertRaises(addons.AddonError, msg=expected) as caught:
                addons.check_addon(code)
            self.assertEqual(caught.exception.code, expected)

    def test_settings_get_defaults_and_stay_in_range(self):
        manifest, notes = addons.normalize_manifest({'name': 'x', 'settings': [
            {'key': 'trials', 'type': 'integer', 'default': 500, 'min': 1, 'max': 100},
            {'key': 'mode', 'type': 'auswahl', 'options': ['leicht', 'schwer']},
            {'key': 'sound', 'type': 'bool', 'default': 'ja'}]})
        self.assertEqual([s['default'] for s in manifest['settings']], [100, 'leicht', True])
        self.assertEqual([n['code'] for n in notes], ['setting_default_fixed'])
        self.assertEqual(addons.clean_settings(manifest['settings'], {'trials': '0', 'mode': 'mittel', 'sound': 'nein'}),
                         {'trials': 1, 'mode': 'leicht', 'sound': False})


class AddonComponentTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.addon_type = ComponentType.objects.get(identifier='ADDON')

    def create(self, html=ADDON, name='Reaktionstest', **params):
        return self.client.post('/api/components/', {'name': name, 'component_type': self.addon_type.id,
                                                    'parameter': {'html': html, **params}}, format='json',
                                HTTP_ACCEPT_LANGUAGE='de')

    def test_saving_creates_the_results_form(self):
        response = self.create(settings={'trials': 99})
        self.assertEqual(response.status_code, 201, response.data)
        params = response.data['parameter']
        self.assertEqual((params['settings'], len(params['checksum']), params['require_complete']),
                         ({'trials': 50}, 12, True))
        group = MetaDataGroup.objects.get(pk=params['metadata_group_id'])
        self.assertEqual(group.name, 'Add-on: Reaktionstest')
        links = MetaDataGroupDefinition.objects.filter(group=group).select_related('definition').order_by('order')
        self.assertEqual([(l.definition.name, l.definition.expected_data_type, l.is_required) for l in links], [
            ('Mittlere Reaktionszeit (ms)', 'FLOAT', False), ('Verpasste Reize', 'INTEGER', False),
            ('Abgeschlossen um', 'STRING', False), ('Dauer (s)', 'FLOAT', False)])
        self.assertEqual(set(params['outputs_map']), {'rt_mean', 'misses', '_completed_at', '_duration_s'})
        self.assertEqual(self.create(html='<p>kein Add-on</p>').status_code, 400)
        self.assertEqual(self.create(media_asset_ids=[999999]).status_code, 400)
        self.assertFalse(self.client.get(f'/api/metadata/groups/{group.id}/delete-preview/').data['can_delete'])

    def test_changed_outputs_keep_the_form_and_old_answers(self):
        first = self.create().data
        params = first['parameter']
        changed = (ADDON.replace('"label": "Verpasste Reize", "type": "integer"', '"label": "Verpasste Reize", "type": "text"')
                   .replace('"outputs": [', '"outputs": [{"key": "hits", "label": "Treffer", "type": "integer"}, '))
        foreign = MetaDataGroup.objects.create(name='Fremd')
        response = self.client.put(f"/api/components/{first['id']}/", {
            'name': 'Reaktionstest', 'component_type': self.addon_type.id,
            'parameter': {**params, 'html': changed, 'metadata_group_id': foreign.id}}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        new = response.data['parameter']
        self.assertEqual(new['metadata_group_id'], params['metadata_group_id'])
        self.assertEqual(new['outputs_map']['rt_mean'], params['outputs_map']['rt_mean'])
        self.assertNotEqual(new['outputs_map']['misses'], params['outputs_map']['misses'])
        names = list(MetaDataGroupDefinition.objects.filter(group_id=new['metadata_group_id'])
                     .order_by('order').values_list('definition__name', flat=True))
        self.assertEqual(names, ['Mittlere Reaktionszeit (ms)', 'Verpasste Reize', 'Abgeschlossen um', 'Dauer (s)',
                                 'Treffer', 'Verpasste Reize'])

    def test_the_two_automatic_columns_keep_the_language_the_addon_was_added_in(self):
        for language, names in (('de', ['Abgeschlossen um', 'Dauer (s)']), ('en', ['Completed at', 'Duration (s)'])):
            with self.subTest(language):
                made = self.client.post('/api/components/', {
                    'name': f'Test {language}', 'component_type': self.addon_type.id, 'parameter': {'html': ADDON},
                }, format='json', HTTP_ACCEPT_LANGUAGE=language).data
                for later in ('de', 'en'):
                    saved = self.client.patch(f"/api/components/{made['id']}/", {'parameter': made['parameter']}, format='json',
                                              HTTP_ACCEPT_LANGUAGE=later)
                    self.assertEqual(saved.status_code, 200, saved.data)
                    kept = MetaDataGroupDefinition.objects.filter(
                        group_id=made['parameter']['metadata_group_id']).order_by('order').values_list('definition__name', flat=True)
                    self.assertEqual(list(kept)[2:], names)

    def launch_with_addon(self):
        component = self.create().data
        page = Page.objects.create(name='Aufgabe', scope='ALL')
        PageComponent.objects.create(page=page, component_id=component['id'], order=1)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=1)
        session_id = self.launch(self.group_a, self.intro).data['id']
        blueprint = self.client.get(f'/api/sessions/{session_id}/blueprint/').data
        return session_id, blueprint['pages'][0]['components'][0]

    def test_results_progress_and_export(self):
        session_id, comp = self.launch_with_addon()
        self.assertEqual((comp['type'], comp['form']['group_name']), ('ADDON', 'Add-on: Reaktionstest'))
        self.assertIn('eeg.complete', comp['parameters']['html'])
        self.assertEqual(comp['addon_media'], [])
        outputs = comp['parameters']['outputs_map']

        def save(values):
            return self.client.post(f'/api/sessions/{session_id}/save_metadata/', {
                'group_id': comp['form']['group_id'], 'component_id': comp['id'],
                'values': [{'definition_id': outputs[key], 'value': value} for key, value in values.items()]},
                format='json')

        self.assertEqual(save({'rt_mean': 312.5}).status_code, 200)
        self.assertEqual(self.client.get('/api/sessions/status/').data[str(session_id)]['state'], 'started')
        done = save({'misses': 1, '_completed_at': '2026-11-15 12:00:00', '_duration_s': 42.5})
        self.assertEqual(done.status_code, 200, done.data)
        self.assertEqual(self.client.get('/api/sessions/status/').data[str(session_id)]['state'], 'complete')

        export = self.client.get('/api/export/sessions/', {'event': self.event.id, 'layout': 'wide'})
        text = export.content.decode('utf-8-sig')
        self.assertIn('Add-on: Reaktionstest - Mittlere Reaktionszeit (ms)', text)
        self.assertIn('312,5', text)

    def test_triggers_are_logged_as_a_presentation_run(self):
        session_id, comp = self.launch_with_addon()
        url = f'/api/sessions/{session_id}/addon-events/'
        first = self.client.post(url, {'component_id': comp['id'], 'events': [
            {'sequence': 1, 'kind': 'trigger', 'trigger_value': '1', 'message': 'Kreis', 'status': 'confirmed',
             'client_time': timezone.now().isoformat(), 'lsl_time': 1005.0}]}, format='json')
        self.assertEqual(first.status_code, 200, first.data)
        done = self.client.post(url, {'component_id': comp['id'], 'run_id': first.data['run_id'], 'finish': 'COMPLETED',
                                      'events': [{'sequence': 2, 'kind': 'trigger', 'trigger_value': '1',
                                                  'message': 'Kreis', 'status': 'not_sent',
                                                  'client_time': timezone.now().isoformat()}]}, format='json')
        self.assertEqual(done.data['status'], 'COMPLETED')
        run = PresentationRun.objects.get(pk=first.data['run_id'])
        self.assertEqual((run.playlist_name, run.events.count(), run.settings['addon']['component_id']),
                         ('Add-on: Reaktionstest', 2, comp['id']))
        report = self.client.get(f'/api/sessions/{session_id}/report/').data
        self.assertEqual(report['presentation_runs'][0]['problem_count'], 1)
        self.assertEqual(self.client.post(url, {'component_id': 999999}, format='json').status_code, 400)
        stopped = self.client.post(url, {'component_id': comp['id'], 'finish': 'STOPPED'}, format='json').data
        self.assertEqual(PresentationRun.objects.get(pk=stopped['run_id']).status, 'STOPPED')
        foreign = PresentationRun.objects.create(session=self.make_session(phase=self.phase_b_intro), started_at=timezone.now())
        refused = self.client.post(url, {'component_id': comp['id'], 'run_id': foreign.pk}, format='json')
        self.assertEqual(refused.status_code, 404)
        analyst = login(make_user('ana', ['analyst']))
        self.assertEqual(analyst.post(url, {'component_id': comp['id']}, format='json').status_code, 403)


class AddonLoopHintTests(SimpleTestCase):
    BASE = ('<!DOCTYPE html><html><head><script type="application/json" id="eeg-addon">{{"name": "Test"}}</script>'
            '</head><body><script>{body} eeg.complete({{}});</script></body></html>')

    def notes(self, body):
        return [n['code'] for n in addons.check_addon(self.BASE.format(body=body))['notes']]

    def test_endless_loops_and_busy_waiting_are_named(self):
        self.assertEqual(self.notes('var n = 0;'), [])
        self.assertIn('endless_loop', self.notes('while (true) { n++; }'))
        self.assertIn('endless_loop', self.notes('for (;;) { }'))
        self.assertIn('busy_wait', self.notes('var end = performance.now() + 500; while (performance.now() < end) {}'))
        self.assertIn('busy_wait', self.notes('while (Date.now() - start < 1000);'))
        self.assertNotIn('busy_wait', self.notes('while (i < 10) { i++; }'))


ADDONS = Path(settings.BASE_DIR).parent / 'frontend' / 'src' / 'addons'
EXAMPLES = ADDONS / 'analysis'


class ReadyAddonsInEnglishTests(SimpleTestCase):

    def test_the_server_takes_the_english_texts_whole(self):
        words = json.loads((ADDONS / 'english.json').read_text(encoding='utf-8'))
        files = sorted(ADDONS.glob('*/*.html'))
        self.assertEqual(len(files), 16)
        for path in files:
            with self.subTest(path.name):
                code = path.read_text(encoding='utf-8')
                english = re.sub(r'"([^"\n]*)"', lambda text: f'"{words.get(text[1], text[1])}"', code)
                is_analysis = path.parent == EXAMPLES
                checked = (check_analysis_addon if is_analysis else addons.check_addon)(english)
                head = addons.parse_manifest(english, 'eeg-analysis' if is_analysis else 'eeg-addon')
                self.assertEqual(checked['notes'], [])
                self.assertIn(head['name'], words.values())
                for field in ('name', 'description'):
                    self.assertEqual(checked['manifest'][field], head[field])
                for part in ('outputs', 'settings', 'triggers'):
                    for entry, given in zip(checked['manifest'].get(part, []), head.get(part, []), strict=True):
                        taken_whole = {field: entry[field] for field in ('label', 'help', 'options') if field in given}
                        self.assertEqual(taken_whole, {field: given[field] for field in taken_whole})


class AnalysisAddonCheckTests(TestCase):

    def test_examples_pass_and_the_manifest_is_read(self):
        labchart = check_analysis_addon((EXAMPLES / 'labchart-text.html').read_text(encoding='utf-8'))
        self.assertEqual((labchart['manifest']['kind'], labchart['manifest']['accept']), ('source', '.txt'))
        self.assertEqual(labchart['notes'], [])
        percent = check_analysis_addon((EXAMPLES / 'percent-of-max.html').read_text(encoding='utf-8'))
        column = percent['manifest']['settings'][0]
        self.assertEqual((column['type'], column['numbers']), ('column', True))
        self.assertTrue(percent['manifest']['settings'][1]['optional'])

    def test_what_cannot_run_is_refused(self):
        for broken, code in ((MINIMAL.replace('eeg-analysis', 'eeg-addon'), 'manifest_missing'),
                             (MINIMAL.replace('"step"', '"magic"'), 'kind_invalid'),
                             (MINIMAL.replace('eeg.analysis(', 'eeg.complete('), 'no_analysis_call'),
                             (MINIMAL.replace('"Verdoppeln"', '""'), 'name_missing')):
            with self.assertRaises(AddonError) as caught:
                check_analysis_addon(broken)
            self.assertEqual(caught.exception.code, code)
        checked = check_analysis_addon(MINIMAL.replace('return input.table', 'fetch("x"); return input.table'))
        self.assertEqual([n['code'] for n in checked['notes']], ['network_used'])
        self.assertEqual(checked['manifest']['settings'][1]['default'], 2.0)


class AnalysisAddonApiTests(TestCase):

    def test_reading_rights_add_only_the_author_deletes(self):
        anna = login(make_user('anna', ['analyst']))
        made = anna.post('/api/analysis/addons/', {'html': MINIMAL}, format='json')
        self.assertEqual(made.status_code, 201, made.data)
        self.assertEqual((made.data['name'], made.data['kind'], made.data['mine']), ('Verdoppeln', 'step', True))
        self.assertEqual(len(made.data['checksum']), 12)
        refused = anna.post('/api/analysis/addons/', {'html': '<html>nichts</html>'}, format='json')
        self.assertEqual(refused.status_code, 400)
        self.assertIn('manifest_missing', str(refused.data))

        ben = login(make_user('ben', ['experimenter']))
        self.assertEqual(len(ben.get('/api/analysis/addons/').data), 1)
        self.assertEqual(ben.delete(f"/api/analysis/addons/{made.data['id']}/").status_code, 403)
        self.assertEqual(anna.delete(f"/api/analysis/addons/{made.data['id']}/").status_code, 204)
        self.assertEqual(login(make_user('carl')).get('/api/analysis/addons/').status_code, 403)
