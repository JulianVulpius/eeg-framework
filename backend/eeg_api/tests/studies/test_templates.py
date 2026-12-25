from importlib import import_module
from pathlib import Path

from django.apps import apps
from django.test import TestCase
from rest_framework.test import APIClient

from eeg_api import preferences
from eeg_api.models import (
    Component, ComponentType, MetaDataDefinition, MetaDataGroup, Page, PageGroup, Role, SystemSettings, TriggerGroup,
)
from eeg_api.services.accounts.accounts import get_profile
from eeg_api.services.signals import signal_markers
from eeg_api.services.studies import templates
from eeg_api.tests.fixtures import login, make_user


class TemplateTests(TestCase):
    def setUp(self):
        self.lead = make_user('leitung', role_keys=['study_lead'])
        self.client = login(self.lead)

    def test_the_page_lists_the_packs_and_adds_them_once(self):
        listing = self.client.get('/api/templates/').data
        self.assertEqual({p['id'] for p in listing}, set(templates.PACKS))
        self.assertTrue(all(p['allowed'] and not p['added'] for p in listing))
        answer = self.client.post('/api/templates/', {'packs': ['demographics', 'day_form', 'consent', 'texts', 'markers']},
                                  format='json')
        self.assertEqual(answer.status_code, 201, answer.data)
        self.assertEqual(set(answer.data['created']), {'demographics', 'day_form', 'consent', 'texts', 'markers'})
        day = MetaDataGroup.objects.get(name='Vorlage: Tagesform vor der Messung')
        caffeine = day.definitions.get(name='Koffein heute') if hasattr(day, 'definitions') else \
            MetaDataDefinition.objects.get(name='Koffein heute')
        self.assertEqual(caffeine.expected_data_type, 'MULTI_CHOICE')
        self.assertIn('Energydrink', caffeine.choices)
        consent = Component.objects.get(name='Vorlage: Einverständnis (Zustimmung)')
        self.assertEqual(MetaDataGroup.objects.get(pk=consent.parameter['metadata_group_id']).name, 'Vorlage: Einverständnis')
        markers = TriggerGroup.objects.get(name='Vorlage: Standardmarker')
        self.assertEqual(set(markers.default_roles), set(TriggerGroup.ROLE_KEYS))
        self.assertEqual(markers.hotkey_mappings.get().key_code, 'm')
        again = self.client.post('/api/templates/', {'packs': ['demographics']}, format='json')
        self.assertEqual(again.status_code, 200)
        self.assertEqual(again.data['skipped'], {'demographics': 'exists'})
        self.assertEqual(MetaDataGroup.objects.filter(name='Vorlage: Soziodemografie').count(), 1)

    def test_names_come_in_the_language_of_the_account_and_existing_questions_are_not_touched(self):
        MetaDataDefinition.objects.create(name='Age (years)', expected_data_type='STRING')
        profile = get_profile(self.lead)
        profile.language = 'en'
        profile.save()
        self.client.post('/api/templates/', {'packs': ['demographics']}, format='json')
        self.assertTrue(MetaDataGroup.objects.filter(name='Template: Demographics').exists())
        self.assertEqual(MetaDataDefinition.objects.get(name='Age (years)').expected_data_type, 'STRING')
        self.assertTrue(MetaDataDefinition.objects.filter(name='Age (years) (2)', expected_data_type='INTEGER').exists())
        self.assertTrue(templates.is_added('demographics'))

    def test_rights_of_the_areas_decide(self):
        role = Role.objects.create(name='Nur Studien', permissions={'studies': 'edit', 'metadata': 'edit'})
        user = make_user('studien', roles=[role])
        answer = login(user).post('/api/templates/', {'packs': ['markers', 'after_form']}, format='json')
        self.assertEqual(answer.data['skipped'], {'markers': 'no_right'})
        self.assertIn('after_form', answer.data['created'])
        reader = make_user('leser', role_keys=['analyst'])
        self.assertEqual(login(reader).post('/api/templates/', {'packs': ['texts']}, format='json').status_code, 403)
        self.assertEqual(self.client.post('/api/templates/', {'packs': ['nonsense']}, format='json').status_code, 400)


class LabStandardTests(TestCase):
    def setUp(self):
        self.admin = make_user('chefin', role_keys=['admin'])
        self.anna = make_user('anna', role_keys=['experimenter'])

    def set_standard(self, **values):
        return login(self.admin).put('/api/admin/settings/', {'display_defaults': values}, format='json')

    def test_accounts_without_a_choice_follow_the_standard(self):
        answer = self.set_standard(toast_position='top-right', font_scale='large')
        self.assertEqual(answer.status_code, 200, answer.data)
        self.assertEqual(SystemSettings.load().display_defaults, {'toast_position': 'top-right', 'font_scale': 'large'})
        me = login(self.anna).get('/api/auth/me/').data
        self.assertEqual(me['preferences']['toast_position'], 'top-right')
        self.assertEqual(me['lab_preferences']['font_scale'], 'large')
        self.assertEqual(APIClient().get('/api/auth/state/').data['lab_preferences']['toast_position'], 'top-right')

    def test_a_personal_choice_wins_and_one_equal_to_the_standard_is_not_stored(self):
        self.set_standard(toast_position='top-right')
        client = login(self.anna)
        client.patch('/api/auth/me/', {'preferences': {'toast_position': 'bottom-center'}}, format='json')
        self.assertEqual(client.get('/api/auth/me/').data['preferences']['toast_position'], 'bottom-center')
        client.patch('/api/auth/me/', {'preferences': {'toast_position': 'top-right'}}, format='json')
        self.assertNotIn('toast_position', get_profile(self.anna).preferences)
        self.set_standard(toast_position='top-left')
        self.assertEqual(client.get('/api/auth/me/').data['preferences']['toast_position'], 'top-left')

    def test_unknown_values_are_refused_and_defaults_are_not_stored(self):
        answer = self.set_standard(toast_position='middle')
        self.assertEqual(answer.status_code, 400)
        self.assertIn('display_defaults', answer.data)
        self.set_standard(toast_position='bottom-center', density='compact')
        self.assertEqual(SystemSettings.load().display_defaults, {'density': 'compact'})
        self.assertEqual(preferences.merged({}, {'density': 'compact'})['density'], 'compact')

    def test_only_administrators_set_it(self):
        answer = login(self.anna).put('/api/admin/settings/', {'display_defaults': {'density': 'compact'}}, format='json')
        self.assertEqual(answer.status_code, 403)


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
        for lang, word in (('de', 'Störung'), ('en', 'Disturbance')):
            position = 1 if lang == 'de' else 2
            names = [trigger[position] for trigger in templates.DISTURBANCE_MARKERS['triggers'][len(templates.MARKERS['triggers']):]]
            markers = [{'rel': float(i), 'value': str(90 + i), 'label': f'Manual: {name}'} for i, name in enumerate(names)]
            markers.insert(0, {'rel': -5.0, 'value': '1', 'label': 'Start: Bild A'})
            kept, windows = signal_markers.split_disturbances(markers, signal_markers.exclusion(word, 0))
            self.assertEqual([m['label'] for m in kept], ['Start: Bild A'], lang)
            self.assertEqual(windows, [(0.0, 0.0), (1.0, 1.0), (2.0, 2.0), (3.0, 4.0)], lang)


TASKS = Path(__file__).resolve().parents[4] / 'frontend' / 'src' / 'addons' / 'tasks'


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


class ReadyContentInPlaceTests(TestCase):
    def test_a_form_editor_without_studies_sees_and_adds_the_questionnaires(self):
        role = Role.objects.create(name='Nur Formulare', permissions={'metadata': 'edit'})
        client = login(make_user('formulare', roles=[role]))
        listing = client.get('/api/templates/')
        self.assertEqual(listing.status_code, 200, listing.data)
        allowed = {pack['id']: pack['allowed'] for pack in listing.data}
        self.assertTrue(allowed['mood'])
        self.assertFalse(allowed['markers'])
        answer = client.post('/api/templates/', {'packs': ['mood']}, format='json')
        self.assertEqual(answer.status_code, 201, answer.data)
        self.assertTrue(MetaDataGroup.objects.filter(name__icontains='Befinden').exists())

    def test_reading_one_area_shows_the_list_but_adding_needs_edit(self):
        reader = login(make_user('leser', role_keys=['analyst']))
        self.assertEqual(reader.get('/api/templates/').status_code, 200)
        self.assertEqual(reader.post('/api/templates/', {'packs': ['markers']}, format='json').status_code, 403)
        nobody = login(make_user('niemand', roles=[Role.objects.create(name='Nichts', permissions={})]))
        self.assertEqual(nobody.get('/api/templates/').status_code, 403)

    def test_an_experiment_tells_the_assistant_its_appointment(self):
        client = login(make_user('lead', role_keys=['study_lead']))
        before = {entry['id']: entry for entry in client.get('/api/templates/experiments/').data}
        self.assertIsNone(before['alpha_eyes']['page_group'])
        answer = client.post('/api/templates/experiments/', {
            'experiment': 'alpha_eyes', 'tasks': {'rest_eeg': {'name': 'Vorlage: Ruhe-EEG', 'html': (TASKS / 'rest-eeg.html').read_text(encoding='utf-8')}}}, format='json')
        self.assertIn(answer.status_code, (200, 201), answer.data)
        after = {entry['id']: entry for entry in answer.data['templates']}
        appointment = PageGroup.objects.get(name__startswith='Vorlage: Experiment Alpha')
        self.assertEqual(after['alpha_eyes']['page_group'], appointment.id)
        self.assertTrue(after['alpha_eyes']['added'])


class TemplateNameTests(TestCase):

    def test_an_older_database_loses_the_name_of_the_template_under_each_question(self):
        form = MetaDataGroup.objects.create(name='Vorlage – Schlaf letzte Nacht')
        ours = MetaDataDefinition.objects.create(name='A', expected_data_type='STRING', description=form.name)
        theirs = MetaDataDefinition.objects.create(name='B', expected_data_type='STRING', description='Vorlage – von uns geändert')
        import_module('eeg_api.migrations.0006_workflow').clear_template_names(apps, None)
        ours.refresh_from_db()
        theirs.refresh_from_db()
        self.assertEqual((ours.description, theirs.description), ('', 'Vorlage – von uns geändert'))
