from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (
    AnalysisAddon, Component, EntityMetaDataRegistry, Event, EventGroup, EventGroupPageGroup, EventStaffAssignment,
    LabGuide, Location,
    MetaDataDefinition, MetaDataGroup, MetaDataGroupCategory, MetaDataGroupInstance, MetaDataValue, PageGroup,
    Playlist, PlaylistStimulus, PresentationRun, Role, Session, Stimulus, SubjectProfile, UserProfile,
)
from eeg_api.services.studies import learning, templates
from eeg_api.tests.fixture_files import MINIMAL
from eeg_api.tests.fixtures import logged_in_client, login, make_user
from eeg_api.views.lab_guides import MAX_TEXT


class TutorialTests(TestCase):

    def setUp(self):
        self.experimenter = make_user('anna', role_keys=['experimenter'])
        self.client = login(self.experimenter)

    def test_progress_is_merged_and_part_of_the_account(self):
        response = self.client.patch('/api/tutorial/', {'done': ['basics'], 'welcome_seen': True}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.client.patch('/api/tutorial/', {'done': ['session', 'basics']}, format='json')
        me = self.client.get('/api/auth/me/').data
        self.assertEqual(me['tutorial']['done'], ['basics', 'session'])
        self.assertTrue(me['tutorial']['welcome_seen'])
        self.assertEqual(self.client.patch('/api/tutorial/', {'done': ['<script>']}, format='json').status_code, 400)
        reset = self.client.patch('/api/tutorial/', {'reset': True, 'done': []}, format='json')
        self.assertEqual(reset.data['tutorial']['done'], [])

    def test_practice_study_is_created_once_hidden_from_others_and_deleted_completely(self):
        created = self.client.post('/api/tutorial/practice/')
        self.assertEqual(created.status_code, 201, created.data)
        practice = created.data['practice']
        event = Event.objects.get(pk=practice['event']['id'])
        self.assertTrue(event.is_practice)
        self.assertEqual(len(practice['subjects']), 2)
        self.assertEqual(Session.objects.filter(phase__event_group__event=event).count(), 1)
        self.assertTrue(EventStaffAssignment.objects.filter(user=self.experimenter, role__event=event).exists())
        self.assertEqual(self.client.post('/api/tutorial/practice/').status_code, 200)
        self.assertIn(event.id, [e['id'] for e in self.client.get('/api/events/').data])

        other = login(make_user('ben', role_keys=['experimenter']))
        self.assertNotIn(event.id, [e['id'] for e in other.get('/api/events/').data])
        self.assertIn(event.id, [e['id'] for e in logged_in_client().get('/api/events/').data])

        subject = SubjectProfile.objects.get(pk=practice['subjects'][0]['id'])
        phase_group = PageGroup.objects.get(pk=practice['page_group'])
        launched = self.client.post('/api/sessions/', {'event': event.id, 'event_group': practice['group'],
                                                       'subject': subject.id, 'page_group': phase_group.id}, format='json')
        self.assertEqual(launched.status_code, 201, launched.data)

        deleted = self.client.delete('/api/tutorial/practice/')
        self.assertEqual((deleted.status_code, deleted.data['kept']), (200, []))
        self.assertFalse(Event.objects.filter(pk=event.id).exists())
        self.assertFalse(SubjectProfile.objects.filter(identifier__startswith='UEB-').exists())
        self.assertFalse(MetaDataGroup.objects.filter(name__startswith='Übung').exists())
        self.assertFalse(MetaDataDefinition.objects.filter(name__startswith='Übung').exists())
        self.assertFalse(PageGroup.objects.filter(name__startswith='Übung').exists())
        self.assertIsNone(self.client.get('/api/tutorial/').data['practice'])

    def test_subject_accounts_have_no_practice_study(self):
        account = make_user('s002')
        SubjectProfile.objects.create(identifier='S002', user=account)
        client = login(account)
        self.assertEqual(client.patch('/api/tutorial/', {'done': ['subject']}, format='json').status_code, 200)
        self.assertEqual(client.post('/api/tutorial/practice/').status_code, 403)


class TutorialStateTests(TestCase):
    def setUp(self):
        self.user = make_user('anna', role_keys=['study_lead'])
        self.client = login(self.user)

    def test_the_hint_is_kept_per_account(self):
        state = self.client.get('/api/tutorial/').data['tutorial']
        self.assertEqual(sorted(state), ['dismissed', 'done', 'help_hint_seen', 'welcome_seen'])
        self.assertFalse(state['help_hint_seen'])
        answer = self.client.patch('/api/tutorial/', {'help_hint_seen': True}, format='json')
        self.assertEqual(answer.status_code, 200)
        self.assertTrue(self.client.get('/api/auth/me/').data['tutorial']['help_hint_seen'])

    def test_the_old_way_and_version_are_ignored(self):
        answer = self.client.patch('/api/tutorial/', {'mode': 'guided', 'seen_version': '0.29.0'}, format='json')
        self.assertEqual(answer.status_code, 200)
        self.assertNotIn('mode', answer.data['tutorial'])
        self.assertNotIn('seen_version', answer.data['tutorial'])

    def test_nonsense_is_refused(self):
        self.assertEqual(self.client.patch('/api/tutorial/', {'done': ['Nicht erlaubt!']}, format='json').status_code, 400)


class LearningPathTests(TestCase):

    def setUp(self):
        self.anna = make_user('anna', role_keys=['study_lead'])
        self.bert = make_user('bert', role_keys=['study_lead'])

    def make(self, user, prefix):
        client = login(user)
        definition = client.post('/api/metadata/definitions/', {'name': f'{prefix}: Müdigkeit', 'expected_data_type': 'STRING'},
                                 format='json')
        self.assertEqual(definition.status_code, 201, definition.data)
        page = client.post('/api/pages/', {'name': f'{prefix}: Seite 1', 'scope': 'ALL'}, format='json')
        self.assertIn(page.status_code, (200, 201), page.data)
        subject = client.post('/api/subjects/', {'identifier': f'LP-{user.username}'}, format='json')
        self.assertEqual(subject.status_code, 201, subject.data)
        return client

    def test_only_own_entries_with_the_prefix_go(self):
        client = self.make(self.anna, 'Lernpfad')
        self.make(self.bert, 'Lernpfad')
        login(self.anna).post('/api/metadata/definitions/', {'name': 'Echte Frage', 'expected_data_type': 'STRING'}, format='json')
        preview = client.get('/api/tutorial/learning/').data
        self.assertEqual(preview['counts']['questions'], 1)
        self.assertEqual(preview['counts']['pages'], 1)
        self.assertEqual(preview['counts']['subjects'], 1)
        self.assertEqual(preview['counts']['roles'], 0)
        answer = client.delete('/api/tutorial/learning/')
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(answer.data['deleted'], 3)
        self.assertEqual(answer.data['total'], 0)
        self.assertTrue(MetaDataDefinition.objects.filter(name='Echte Frage').exists())
        self.assertTrue(MetaDataDefinition.objects.filter(name='Lernpfad: Müdigkeit', created_by=self.bert).exists())
        self.assertTrue(SubjectProfile.objects.filter(identifier='LP-bert').exists())
        self.assertFalse(SubjectProfile.objects.filter(identifier='LP-anna').exists())

    def test_a_session_of_somebody_else_stays_with_its_subject(self):
        client = self.make(self.anna, 'Lernpfad')
        subject, visits = SubjectProfile.objects.get(identifier='LP-anna'), PageGroup.objects.create(name='Termin')
        group = EventGroup.objects.create(event=Event.objects.create(name='Echte Studie'), name='A')
        phase = EventGroupPageGroup.objects.create(event_group=group, page_group=visits, order=1)
        session = Session.objects.create(subject=subject, phase=phase, start_datetime=timezone.now(), created_by=self.bert)
        self.assertEqual(client.get('/api/tutorial/learning/').data['counts']['sessions'], 0)
        kept = client.delete('/api/tutorial/learning/').data['kept']
        self.assertEqual((len(kept), Session.objects.filter(pk=session.pk).exists()), (1, True))
        self.assertIn('LP-anna', kept[0])

    def test_english_names_count_as_well_and_roles_go_for_administrators(self):
        admin = make_user('chefin', role_keys=['admin'])
        client = login(admin)
        client.post('/api/metadata/definitions/', {'name': 'Learning path: tiredness', 'expected_data_type': 'STRING'}, format='json')
        Role.objects.create(name='Lernpfad: Hilfskraft', permissions={'sessions': 'edit'})
        counts = learning.preview(admin)['counts']
        self.assertEqual((counts['questions'], counts['roles']), (1, 1))
        learning.remove(admin)
        self.assertFalse(Role.objects.filter(name='Lernpfad: Hilfskraft').exists())

    def test_a_form_still_used_elsewhere_is_kept_and_named(self):
        client = login(self.anna)
        form = client.post('/api/metadata/groups/', {'name': 'Lernpfad: Tagesform'}, format='json')
        self.assertEqual(form.status_code, 201, form.data)
        text_type = templates._component_type('METADATA_FORM')
        Component.objects.create(name='Echter Fragebogen', component_type=text_type, parameter={'metadata_group_id': form.data['id']})
        deleted, kept = learning.remove(self.anna)
        self.assertEqual(deleted, 0)
        self.assertEqual(len(kept), 1)
        self.assertTrue(MetaDataGroup.objects.filter(name='Lernpfad: Tagesform').exists())


class PracticeCaffeineTests(TestCase):
    def test_the_practice_study_asks_for_caffeine_as_a_multiple_choice_in_the_language_of_the_account(self):
        for language, name, study, tea, coffee in (('de', 'Übung: Koffein heute', 'Übung: Studie (anna-de)', 'Grüner Tee', 'Kaffee'),
                                                   ('en', 'Practice: Caffeine today', 'Practice: Study (anna-en)', 'Green tea', 'Coffee')):
            with self.subTest(language=language):
                user = make_user(f'anna-{language}', role_keys=['experimenter'])
                UserProfile.objects.filter(user=user).update(language=language)
                client = login(user)
                answer = client.post('/api/tutorial/practice/', {}, format='json')
                self.assertEqual((answer.status_code, answer.data['practice']['event']['name']), (201, study))
                question = MetaDataDefinition.objects.get(name__startswith=name)
                self.assertEqual(question.expected_data_type, 'MULTI_CHOICE')
                self.assertIn(tea, question.choices)
                self.assertIn(coffee, MetaDataValue.objects.get(definition=question).value)
                self.assertEqual(client.delete('/api/tutorial/practice/').data['kept'], [])
                self.assertFalse(MetaDataDefinition.objects.filter(pk=question.pk).exists())


class LearningPathMoreTests(TestCase):
    def setUp(self):
        self.anna = make_user('anna', role_keys=['admin'])
        self.client = login(self.anna)
        self.stimulus = Stimulus.objects.create(name='Lernpfad: Entspannen', type='CUSTOM', duration=5,
                                                description='Bitte entspannen', created_by=self.anna)
        self.playlist = Playlist.objects.create(name='Lernpfad: Playlist', created_by=self.anna)
        PlaylistStimulus.objects.create(playlist=self.playlist, stimulus=self.stimulus, order=1)
        PresentationRun.objects.create(playlist=self.playlist, playlist_name=self.playlist.name, created_by=self.anna,
                                       started_at=timezone.now())
        self.category = MetaDataGroupCategory.objects.create(name='Lernpfad: Persönliches')
        self.form = MetaDataGroup.objects.create(name='Lernpfad: Tagesform', category=self.category, created_by=self.anna)
        subject_type = ContentType.objects.get_for_model(SubjectProfile)
        EntityMetaDataRegistry.objects.create(target_table=subject_type, allowed_category=self.category, created_by=self.anna)
        self.subject = SubjectProfile.objects.create(identifier='LP-001', created_by=self.anna)
        MetaDataGroupInstance.objects.create(group=self.form, content_type=subject_type, object_id=self.subject.id,
                                             created_by=self.anna)
        self.location = Location.objects.create(name='Lernpfad: Labor 1')

    def test_the_whole_way_is_cleaned_up(self):
        counts = self.client.get('/api/tutorial/learning/').data['counts']
        for kind in ('stimuli', 'playlists', 'runs', 'additional', 'registry', 'form_categories', 'locations', 'forms', 'subjects'):
            self.assertEqual(counts[kind], 1, kind)
        answer = self.client.delete('/api/tutorial/learning/')
        self.assertEqual(answer.status_code, 200, answer.data)
        for model in (Stimulus, Playlist, PresentationRun, MetaDataGroupCategory, EntityMetaDataRegistry,
                      MetaDataGroupInstance, MetaDataGroup, Location, SubjectProfile):
            self.assertFalse(model.objects.exists(), model.__name__)

    def test_what_real_work_still_uses_stays(self):
        real_playlist = Playlist.objects.create(name='Echte Playlist', created_by=self.anna)
        PlaylistStimulus.objects.create(playlist=real_playlist, stimulus=self.stimulus, order=1)
        MetaDataGroup.objects.create(name='Echtes Formular', category=self.category, created_by=self.anna)
        Event.objects.create(name='Echte Studie', location=self.location)
        deleted, kept = learning.remove(self.anna)
        self.assertTrue(Stimulus.objects.filter(pk=self.stimulus.pk).exists())
        self.assertTrue(MetaDataGroupCategory.objects.filter(pk=self.category.pk).exists())
        self.assertTrue(Location.objects.filter(pk=self.location.pk).exists())
        self.assertFalse(Playlist.objects.filter(pk=self.playlist.pk).exists())
        self.assertEqual(learning.preview(self.anna)['counts']['locations'], 0)
        self.assertTrue(any('Entspannen' in entry for entry in kept))

    def test_without_the_right_categories_and_locations_stay(self):
        lead = make_user('lena', role_keys=['experimenter'])
        counts = learning.preview(lead)['counts']
        self.assertEqual(counts['form_categories'], 0)
        self.assertEqual(counts['locations'], 0)


class LearningAddonTests(TestCase):
    def test_the_practice_addon_goes_the_examples_stay(self):
        anna = make_user('anna', role_keys=['analyst'])
        client = login(anna)
        client.post('/api/analysis/addons/', {'html': MINIMAL}, format='json')
        client.post('/api/analysis/addons/', {'html': MINIMAL.replace('"Verdoppeln"', '"Lernpfad: Verdoppeln"')}, format='json')
        self.assertEqual(learning.preview(anna)['counts']['addons'], 1)
        learning.remove(anna)
        self.assertEqual(list(AnalysisAddon.objects.values_list('name', flat=True)), ['Verdoppeln'])


class LabGuideTests(TestCase):
    TEXT = '## Wofür ist das?\n\nDie Hauben liegen im Schrank **B 2**.\n\n1. Schrank aufschließen\n2. Haube nehmen\n'

    def setUp(self):
        self.admin = login(make_user('chef', role_keys=['admin']))
        self.analyst = login(make_user('anna', role_keys=['analyst']))
        self.lead = login(make_user('lea', role_keys=['study_lead']))

    def test_the_administration_writes_everybody_reads(self):
        made = self.admin.post('/api/lab-guides/', {'title': ' Wo die Hauben liegen ', 'summary': 'Schrank B 2', 'text': self.TEXT}, format='json')
        self.assertEqual(made.status_code, 201, made.data)
        self.assertEqual(made.data['title'], 'Wo die Hauben liegen')
        self.assertTrue(made.data['published'])
        self.assertEqual(made.data['changed_by_name'], 'chef')
        listed = self.analyst.get('/api/lab-guides/')
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([guide['title'] for guide in listed.data], ['Wo die Hauben liegen'])
        self.assertEqual(listed.data[0]['text'], self.TEXT.strip())
        guide = f"/api/lab-guides/{made.data['id']}/"
        self.assertEqual(self.analyst.get(guide).status_code, 200)
        self.assertEqual(self.analyst.post('/api/lab-guides/', {'title': 'x', 'text': 'y'}, format='json').status_code, 403)
        self.assertEqual(self.analyst.patch(guide, {'title': 'x'}, format='json').status_code, 403)
        self.assertEqual(self.analyst.delete(guide).status_code, 403)
        refused = self.analyst.post('/api/lab-guides/', {'title': 'x', 'text': 'y'}, format='json')
        self.assertEqual(refused.data.get('error_code'), 'PERMISSION_DENIED', refused.data)
        changed = self.admin.patch(guide, {'summary': 'Schrank B 2, zweites Fach'}, format='json')
        self.assertEqual(changed.status_code, 200, changed.data)
        self.assertEqual(self.admin.get(f'{guide}delete-preview/').status_code, 200)
        self.assertEqual(self.admin.delete(guide).status_code, 204)
        self.assertEqual(LabGuide.objects.count(), 0)

    def test_a_draft_is_only_seen_by_those_who_write(self):
        draft = self.admin.post('/api/lab-guides/', {'title': 'Entwurf', 'text': self.TEXT, 'published': False}, format='json')
        self.assertEqual(draft.status_code, 201, draft.data)
        self.assertEqual(len(self.admin.get('/api/lab-guides/').data), 1)
        self.assertEqual(self.analyst.get('/api/lab-guides/').data, [])
        self.assertEqual(len(self.lead.get('/api/lab-guides/').data), 1)
        self.assertEqual(self.analyst.get(f"/api/lab-guides/{draft.data['id']}/").status_code, 404)

    def test_who_writes_is_a_right_every_lab_sets_in_its_roles(self):
        self.assertEqual(Role.objects.get(key='study_lead').permissions.get('guides'), 'edit')
        made = self.lead.post('/api/lab-guides/', {'title': 'Messraum', 'text': self.TEXT}, format='json')
        self.assertEqual(made.status_code, 201, made.data)
        guide = f"/api/lab-guides/{made.data['id']}/"
        self.assertEqual(self.lead.patch(guide, {'summary': 'Raum 2.14'}, format='json').status_code, 200)
        self.assertEqual(self.lead.delete(guide).status_code, 403)
        role = Role.objects.get(key='study_lead')
        role.permissions = {**role.permissions, 'guides': 'none'}
        role.save()
        self.assertEqual(self.lead.patch(guide, {'summary': 'x'}, format='json').status_code, 403)
        self.assertEqual(self.lead.get(guide).status_code, 200)
        keeper = Role.objects.create(name='Laborpflege', permissions={'guides': 'delete'})
        client = login(make_user('lars', roles=[keeper]))
        self.assertEqual(client.patch(guide, {'summary': 'Raum 2.15'}, format='json').status_code, 200)
        self.assertEqual(client.delete(guide).status_code, 204)
        saved = self.admin.patch(f'/api/roles/{keeper.id}/', {'permissions': {'guides': 'edit'}}, format='json')
        self.assertEqual(saved.status_code, 200, saved.data)
        self.assertEqual(self.admin.patch(f'/api/roles/{keeper.id}/', {'permissions': {'handbuch': 'edit'}}, format='json').status_code, 400)

    def test_what_is_refused_is_said_in_words(self):
        empty = self.admin.post('/api/lab-guides/', {'title': '  ', 'text': '   '}, format='json', HTTP_ACCEPT_LANGUAGE='de')
        self.assertEqual(empty.status_code, 400)
        self.assertEqual(set(empty.data), {'title', 'text'})
        long = self.admin.post('/api/lab-guides/', {'title': 'Lang', 'text': 'x' * (MAX_TEXT + 1)}, format='json')
        self.assertEqual(long.status_code, 400)
        self.assertIn('text', long.data)
        fits = self.admin.post('/api/lab-guides/', {'title': 'Lang', 'text': 'x' * MAX_TEXT}, format='json')
        self.assertEqual(fits.status_code, 201)
        risky = self.admin.post('/api/lab-guides/', {'title': 'HTML', 'text': '<script>alert(1)</script>\r\n**fett**'}, format='json')
        self.assertEqual(risky.status_code, 201)
        self.assertEqual(risky.data['text'], '<script>alert(1)</script>\n**fett**')

    def test_no_account_and_subject_accounts_read_nothing(self):
        from rest_framework.test import APIClient
        self.admin.post('/api/lab-guides/', {'title': 'Intern', 'text': self.TEXT}, format='json')
        self.assertIn(APIClient().get('/api/lab-guides/').status_code, (401, 403))
        subject_user = make_user('proband')
        SubjectProfile.objects.create(identifier='P-001', user=subject_user)
        self.assertEqual(login(subject_user).get('/api/lab-guides/').status_code, 403)
        self.assertEqual(login(make_user('neu')).get('/api/lab-guides/').status_code, 200)
