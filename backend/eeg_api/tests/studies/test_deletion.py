from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (
    Component, ComponentType, Location, MetaDataGroup, MetaDataGroupInstance, PageComponent, Playlist, PlaylistStimulus,
    PresentationRun, Recording, Role, Session, Stimulus, TriggerGroup,
)
from eeg_api.tests.fixtures import PlanMixin, StudyFixtureMixin, TempMediaMixin, WorkflowFixture, logged_in_client, login, make_user


def by_model(entries):
    return {entry['model']: entry['count'] for entry in entries}


class DeletePreviewTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def test_session_preview_lists_research_data_and_asks_for_the_identifier(self):
        session = self.make_session()
        MetaDataGroupInstance.objects.create(
            group=MetaDataGroup.objects.create(name='Form'),
            content_type=ContentType.objects.get_for_model(Session), object_id=session.id)
        Recording.objects.create(session=session, recording_type='EEG',
                                 file=SimpleUploadedFile('eeg.csv', b'12345'))

        preview = self.client.get(f'/api/sessions/{session.id}/delete-preview/').data

        self.assertTrue(preview['can_delete'])
        self.assertEqual(preview['severity'], 'high')
        self.assertEqual(preview['confirm_phrase'], 'S001')
        deleted = by_model(preview['will_delete'])
        self.assertEqual(deleted['recording'], 1)
        self.assertEqual(deleted['metadatagroupinstance'], 1)
        self.assertEqual(preview['files'], {'count': 1, 'bytes': 5})
        self.assertTrue(Session.objects.filter(pk=session.pk).exists())

    def test_protected_rows_block_the_delete(self):
        self.make_session()
        preview = self.client.get(f'/api/event-management/groups/{self.group_a.id}/delete-preview/').data
        self.assertFalse(preview['can_delete'])
        self.assertEqual(by_model(preview['blocked_by']), {'session': 1})

    def test_stimulus_preview_lists_playlist_entries(self):
        stimulus = Stimulus.objects.create(name='Beep', type='CUSTOM')
        playlist = Playlist.objects.create(name='List')
        PlaylistStimulus.objects.create(playlist=playlist, stimulus=stimulus, order=1)
        preview = self.client.get(f'/api/stimuli/{stimulus.id}/delete-preview/').data
        self.assertTrue(preview['can_delete'])
        self.assertEqual(preview['severity'], 'normal')
        self.assertEqual(by_model(preview['will_delete']), {'playliststimulus': 1})

    def test_unlinked_rows_are_listed(self):
        session = self.make_session()
        session.location = self.location
        session.save()
        preview = self.client.get(f'/api/locations/{self.location.id}/delete-preview/').data
        self.assertTrue(preview['can_delete'])
        self.assertEqual(by_model(preview['will_unlink']), {'session': 1})

    def test_form_used_by_a_component_cannot_be_deleted(self):
        form = MetaDataGroup.objects.create(name='Questionnaire')
        form_type = ComponentType.objects.get_or_create(identifier='METADATA_FORM', defaults={'name': 'Form'})[0]
        Component.objects.create(name='Uses the form', component_type=form_type, parameter={'metadata_group_id': form.id})

        preview = self.client.get(f'/api/metadata/groups/{form.id}/delete-preview/').data
        self.assertFalse(preview['can_delete'])
        self.assertEqual(by_model(preview['blocked_by']), {'component': 1})

        response = self.client.delete(f'/api/metadata/groups/{form.id}/')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error_code'], 'PROTECTED_ERROR')
        self.assertTrue(MetaDataGroup.objects.filter(pk=form.pk).exists())

    def test_category_endpoint_has_a_preview(self):
        response = self.client.get('/api/category/location/')
        self.assertEqual(response.status_code, 200)
        Location.objects.create(name='Lab 2')
        from eeg_api.models import LocationCategory
        category = LocationCategory.objects.create(name='Labs')
        preview = self.client.get(f'/api/category/location/{category.id}/delete-preview/')
        self.assertEqual(preview.status_code, 200)
        self.assertTrue(preview.data['can_delete'])


class UnusedFormPreviewTests(TestCase):

    def test_unused_form_can_be_deleted_in_the_preview(self):
        client = logged_in_client()
        form = MetaDataGroup.objects.create(name='Unused questionnaire')
        preview = client.get(f'/api/metadata/groups/{form.id}/delete-preview/').data
        self.assertTrue(preview['can_delete'])
        self.assertEqual(preview['blocked_by'], [])


class DeletionLinkTests(WorkflowFixture, TestCase):

    def test_the_question_before_deleting_names_what_is_affected_and_where_it_is(self):
        self.make_session()
        preview = self.client.get(f'/api/subjects/{self.subject.id}/delete-preview/').data
        found = next(entry for entry in [*preview['blocked_by'], *preview['will_delete']] if entry['model'] == 'session')
        self.assertIn('S001', found['examples'][0])
        self.assertIn('Test Study', found['examples'][0])
        self.assertTrue(found['links'][0].startswith('/sessions/list?'))
        self.assertEqual(len(found['examples']), len(found['links']))


class OpenSessionTests(TempMediaMixin, PlanMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.optional = self.question('Notiz', 'STRING')
        self.form_id = self.form('Alltag', self.optional, required=False).id
        self.playlist, self.markers = Playlist.objects.create(name='Gesichter'), TriggerGroup.objects.create(name='Codes')
        self.part = self.component('METADATA_FORM', 'Alltag', {'metadata_group_id': self.form_id})
        self.upload = self.component('RECORDING_UPLOAD', 'EEG')
        self.show = self.component('PRESENTATION', 'Gesichter', {'playlist': self.playlist.id, 'trigger_group': self.markers.id})
        self.page('Seite', self.part, self.upload, self.show)
        self.session = self.launch(self.group_a, self.intro).json()['id']
        Component.objects.filter(pk__in=[self.part.pk, self.show.pk]).delete()
        PageComponent.objects.all().delete()
        self.kept = [f'/api/metadata/definitions/{self.optional.id}/', f'/api/metadata/groups/{self.form_id}/',
                     f'/api/components/{self.upload.id}/', f'/api/playlists/{self.playlist.id}/',
                     f'/api/triggers/groups/{self.markers.id}/']

    def assertKept(self, url):
        preview = self.client.get(f'{url}delete-preview/').data
        self.assertEqual((by_model(preview['blocked_by']), preview['waits_for_sessions']), ({'session': 1}, True), url)
        self.assertIn('S001', preview['blocked_by'][0]['examples'][0])
        self.assertEqual(self.client.delete(url).status_code, 400, url)

    def assertFree(self, url):
        preview = self.client.get(f'{url}delete-preview/').data
        self.assertEqual((preview['can_delete'], preview['waits_for_sessions']), (True, False), url)
        self.assertEqual(self.client.delete(url).status_code, 204, url)

    def test_what_an_open_session_shows_stays_until_the_session_is_deleted_or_started_over(self):
        for url in self.kept:
            self.assertKept(url)
        self.client.delete(f'/api/sessions/{self.session}/discard/')
        for url in self.kept:
            self.assertFree(url)

    def test_who_may_not_see_sessions_learns_how_many_keep_an_entry_but_not_which(self):
        tidy = login(make_user('ina', roles=[Role.objects.create(name='Formulare', permissions={'metadata': 'delete'})]))
        kept = tidy.get(f'{self.kept[0]}delete-preview/').data['blocked_by']
        self.assertEqual([(entry['count'], entry['examples'], entry['links']) for entry in kept], [(1, [], [])])

    def test_a_session_that_was_broken_off_and_finished_waits_only_for_its_file(self):
        self.client.post(f'/api/sessions/{self.session}/finish/')
        waiting_for_the_file = self.kept.pop(2)
        for url in self.kept:
            self.assertFree(url)
        self.assertKept(waiting_for_the_file)

    def test_a_finished_session_neither_shows_nor_waits_for_a_form_that_was_deleted_since(self):
        self.client.post(f'/api/sessions/{self.session}/finish/')
        self.assertFree(self.kept[1])
        blocks = self.client.get(f'/api/sessions/{self.session}/blueprint/').data['pages'][0]['components']
        self.assertEqual([block['type'] for block in blocks], ['RECORDING_UPLOAD', 'PRESENTATION'])
        self.client.post('/api/recordings/', {'session': self.session, 'component': self.upload.id, 'recording_type': 'EEG',
                                              'file': SimpleUploadedFile('eeg.csv', b'1')}, format='multipart')
        PresentationRun.objects.create(session_id=self.session, playlist=self.playlist, component_id=self.show.id,
                                       status=PresentationRun.Status.COMPLETED, started_at=timezone.now())
        states = self.client.get('/api/sessions/status/', {'ids': self.session}).data
        self.assertEqual(states[str(self.session)]['state'], 'complete')

    def test_a_session_with_everything_filled_in_keeps_nothing_back(self):
        self.client.post(f'/api/sessions/{self.session}/save_metadata/', {
            'group_id': self.form_id, 'component_id': self.part.id, 'values': []}, format='json')
        self.client.post('/api/recordings/', {'session': self.session, 'component': self.upload.id, 'recording_type': 'EEG',
                                              'file': SimpleUploadedFile('eeg.csv', b'1')}, format='multipart')
        self.assertKept(self.kept[0])
        PresentationRun.objects.create(session_id=self.session, playlist=self.playlist, component_id=self.show.id,
                                       status=PresentationRun.Status.COMPLETED, started_at=timezone.now())
        for url in (self.kept[0], *self.kept[2:]):
            self.assertFree(url)
