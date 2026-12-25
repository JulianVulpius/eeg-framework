from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from eeg_api.models import (
    Component, ComponentType, Location, MetaDataGroup, MetaDataGroupInstance, Playlist, PlaylistStimulus, Recording,
    Session, Stimulus,
)
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin, WorkflowFixture, logged_in_client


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
