from importlib import import_module

from django.apps import apps
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (
    Component, ComponentType, DocumentConfirmation, MediaAsset, MetaDataGroupInstance, Playlist, PresentationRun,
    Recording, Session,
)
from eeg_api.services.exports.export_rows import ExportRows
from eeg_api.services.participants.take_home import home_content
from eeg_api.services.participants.take_home_answers import answer_mark
from eeg_api.services.sessions.presentation_flow import flow_changes
from eeg_api.tests.fixtures import PlanMixin, TempMediaMixin, WorkflowFixture


class SameBlockTwiceTests(TempMediaMixin, PlanMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.mood = self.question('Mood')
        self.scale = self.form('Mood scale', self.mood)
        self.asked = self.component('METADATA_FORM', 'How are you', {'metadata_group_id': self.scale.id})
        self.slot = self.component('RECORDING_UPLOAD', 'EEG file')
        self.page('Before', self.asked, self.slot)
        self.page('After', self.asked, self.slot)
        self.session_id = self.launch(self.group_a, self.intro).data['id']
        self.url = f'/api/sessions/{self.session_id}/'

    def save(self, value, repeat=0):
        return self.client.post(f'{self.url}save_metadata/', {
            'group_id': self.scale.id, 'component_id': self.asked.id, 'repeat': repeat,
            'values': [{'definition_id': self.mood.id, 'value': value}]}, format='json')

    def saved(self, repeat):
        return self.client.get(f'{self.url}saved_metadata/', {'group': self.scale.id, 'component': self.asked.id, 'repeat': repeat}).data

    def session(self):
        return Session.objects.get(id=self.session_id)

    def test_both_answers_are_kept_and_told_apart_everywhere(self):
        self.assertEqual((self.save(3).status_code, self.saved(1)), (200, {}))
        self.assertEqual(self.save(8, repeat=1).status_code, 200)
        self.assertEqual((self.saved(0)[self.mood.id], self.saved(1)[self.mood.id]), ('3', '8'))
        report = self.client.get(f'{self.url}report/').json()
        self.assertEqual([(group['group_name'], group['answers'][0]['answer']) for group in report['metadata_groups']],
                         [('Mood scale · Before', '3'), ('Mood scale · After', '8')])
        export = ExportRows([self.session()])
        self.assertEqual(export.answer_columns, [('Mood scale · Before', 'Mood'), ('Mood scale · After', 'Mood')])
        self.assertEqual([row['value'] for row in export.long], ['3', '8'])

    def test_each_page_is_done_on_its_own(self):
        self.save(3)
        pages = self.client.get(f'{self.url}blueprint/').json()['pages']
        self.assertEqual([[comp['repeat'] for comp in page['components']] for page in pages], [[0, 0], [1, 1]])
        self.assertEqual([page['has_data'] for page in pages], [True, False])

    def test_a_block_that_is_not_there_a_third_time_is_refused(self):
        self.assertEqual(self.save(3, repeat=2).status_code, 400)

    def test_both_files_are_kept(self):
        for repeat, content in ((0, b'one'), (1, b'two'), (1, b'three')):
            answer = self.client.post('/api/recordings/', {
                'file': SimpleUploadedFile('x.dat', content), 'session': self.session_id, 'component': self.slot.id,
                'repeat': repeat, 'recording_type': 'EEG'}, format='multipart')
            self.assertEqual(answer.status_code, 201, answer.data)
        self.assertEqual(sorted(Recording.objects.values_list('repeat', 'slot_label')),
                         [(0, 'EEG file · Before'), (1, 'EEG file · After')])
        with Recording.objects.get(repeat=1).file.open() as handle:
            self.assertEqual(handle.read(), b'three')

    def test_the_import_finds_both_columns(self):
        table = f'session_id;Mood scale · Before - Mood;Mood scale · After - Mood\n{self.session_id};4;9\n'
        answer = self.client.post('/api/import/answers/', {
            'file': SimpleUploadedFile('a.csv', table.encode()), 'mode': 'fill', 'dry_run': 'false'}, format='multipart')
        self.assertEqual(answer.status_code, 200, answer.data)
        self.assertEqual((self.saved(0)[self.mood.id], self.saved(1)[self.mood.id]), ('4', '9'))

    def test_the_questionnaire_for_home_asks_twice(self):
        content = home_content(self.session().snapshot)
        self.assertEqual([form['component'] for form in content['forms']], [str(self.asked.id), f'{self.asked.id}.1'])
        self.assertEqual([form['name'] for form in content['forms']], ['Mood scale · Before', 'Mood scale · After'])
        self.save(5, repeat=1)
        Session.objects.filter(id=self.session_id).update(
            take_home={'home_answers': {f'{self.asked.id}.1': {str(self.mood.id): answer_mark('5')}}})
        self.assertEqual(ExportRows([self.session()]).long[0]['source'], 'home')

    def test_answers_from_before_belong_to_the_first_time(self):
        self.save(6)
        self.assertEqual(MetaDataGroupInstance.objects.get(component=self.asked).repeat, 0)
        report = self.client.get(f'{self.url}report/').json()
        self.assertEqual(report['metadata_groups'][0]['group_name'], 'Mood scale · Before')

    def test_a_document_is_confirmed_each_time(self):
        asset = MediaAsset.objects.create(file='x.pdf', original_filename='x.pdf', media_type='DOCUMENT')
        document = self.component('DOCUMENT', 'Info', {'media_asset_id': asset.id, 'require_confirm': True})
        self.page('One', document)
        self.page('Two', document)
        session_id = self.client.post(f'{self.url}reset/', {}, format='json') and self.session_id
        self.client.post(f'/api/sessions/{session_id}/confirm-document/', {'component_id': document.id}, format='json')
        self.assertEqual(self.client.get('/api/sessions/status/').json()[str(session_id)]['documents_open'], 1)
        self.client.post(f'/api/sessions/{session_id}/confirm-document/', {'component_id': document.id, 'repeat': 1}, format='json')
        self.assertEqual(self.client.get('/api/sessions/status/').json()[str(session_id)]['documents_open'], 0)
        self.assertEqual(DocumentConfirmation.objects.count(), 2)


class PlannedCourseTests(PlanMixin, TestCase):

    FLOW = {'autoTransition': True, 'transitionTimeS': 2, 'blackscreen': False, 'photodiode': True, 'pauseEnabled': False, 'shuffle': True}

    def setUp(self):
        super().setUp()
        self.playlist = Playlist.objects.create(name='Faces')

    def store(self, **parameter):
        return self.client.post('/api/components/', {
            'name': 'Show', 'component_type': ComponentType.objects.get(identifier='PRESENTATION').id,
            'parameter': {'playlist': self.playlist.id, **parameter}}, format='json')

    def run_through(self, session_id, component, repeat, settings, status='COMPLETED'):
        run = self.client.post('/api/presentation-runs/', {
            'session': session_id, 'component_id': component, 'repeat': repeat, 'playlist': self.playlist.id,
            'playlist_name': 'Faces', 'settings': settings}, format='json')
        self.assertEqual(run.status_code, 201, run.data)
        self.client.post(f"/api/presentation-runs/{run.data['id']}/finish/", {'status': status}, format='json')

    def test_the_course_is_kept_with_the_block_and_is_optional(self):
        self.assertIsNone(self.store().data['parameter']['flow'])
        self.assertEqual(self.store(flow=self.FLOW).data['parameter']['flow'], {**self.FLOW, 'transitionTimeS': 2.0})
        for wrong in ('x', {'transitionTimeS': -1}, {'transitionTimeS': 'long'}, {'transitionTimeS': 99999}):
            self.assertEqual(self.store(flow=wrong).status_code, 400, wrong)

    def test_two_showings_of_one_playlist_are_told_apart(self):
        block = Component.objects.get(id=self.store(flow=self.FLOW).data['id'])
        self.page('Before', block)
        self.page('After', block)
        session_id = self.launch(self.group_a, self.intro).data['id']
        self.run_through(session_id, block.id, 0, self.FLOW)
        planned = self.client.get(f'/api/sessions/{session_id}/presentation/').json()['planned']
        self.assertEqual([(entry['name'], entry['shown'], entry['flow']['shuffle']) for entry in planned],
                         [('Show · Before', True, True), ('Show · After', False, True)])
        blueprint = self.client.get(f'/api/sessions/{session_id}/blueprint/').json()
        self.assertEqual([page['components'][0]['shown'] for page in blueprint['pages']], [True, False])
        self.assertEqual(self.client.get(f'/api/sessions/{session_id}/report/').json()['presentation_runs'][0]['place'], 'Show · Before')
        PresentationRun.objects.create(session_id=session_id, playlist=self.playlist, status='COMPLETED', started_at=timezone.now())
        blueprint = self.client.get(f'/api/sessions/{session_id}/blueprint/').json()
        self.assertEqual([page['components'][0]['shown'] for page in blueprint['pages']], [True, True])

    def test_the_report_names_what_was_different_and_the_order(self):
        block = Component.objects.get(id=self.store(flow=self.FLOW).data['id'])
        self.page('Show', block)
        session_id = self.launch(self.group_a, self.intro).data['id']
        self.run_through(session_id, block.id, 0, {**self.FLOW, 'photodiode': False, 'transitionTimeS': 5,
                                                   'stimuli': [{'name': 'B'}, {'name': 'A'}]})
        run = self.client.get(f'/api/sessions/{session_id}/report/').json()['presentation_runs'][0]
        self.assertEqual(run['changes'], [{'name': 'photodiode', 'planned': True, 'used': False},
                                          {'name': 'transitionTimeS', 'planned': 2.0, 'used': 5.0}])
        self.assertEqual((run['shuffled'], run['order'], run['place']), (True, ['B', 'A'], ''))

    def test_nothing_planned_is_no_difference(self):
        self.assertEqual(flow_changes(None, self.FLOW), [])
        self.assertEqual(flow_changes(self.FLOW, self.FLOW), [])


class OneMediaBlockTests(PlanMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.images = [MediaAsset.objects.create(file=f'{n}.png', original_filename=f'{n}.png', media_type='IMAGE').id for n in range(3)]
        self.sound = MediaAsset.objects.create(file='a.mp3', original_filename='a.mp3', media_type='AUDIO').id
        self.media = ComponentType.objects.get(identifier='MEDIA')

    def store(self, **parameter):
        return self.client.post('/api/components/', {'name': 'Pictures', 'component_type': self.media.id, 'parameter': parameter}, format='json')

    def test_one_file_or_several_images(self):
        one = self.store(media_asset_ids=[self.sound], autoplay=True).data['parameter']
        self.assertEqual((one['media_asset_id'], one['autoplay']), (self.sound, True))
        many = self.store(media_asset_ids=self.images, layout='slideshow', auto_advance_seconds=5).data['parameter']
        self.assertEqual((many['media_asset_ids'], many['layout'], many['auto_advance_seconds']), (self.images, 'slideshow', 5))
        self.assertEqual(self.store(media_asset_ids=[self.images[0], self.sound]).status_code, 400)
        self.assertEqual(self.store(media_asset_ids=[]).status_code, 400)

    def test_an_image_of_a_block_cannot_be_deleted(self):
        self.store(media_asset_ids=self.images)
        self.assertEqual(self.client.delete(f'/api/media/assets/{self.images[1]}/').status_code, 400)

    def test_old_galleries_become_media_and_old_sessions_still_show_them(self):
        gallery = ComponentType.objects.create(identifier='GALLERY', name='Gallery')
        old = Component.objects.create(name='Old', component_type=gallery, parameter={'media_asset_ids': self.images, 'layout': 'grid'})
        self.page('Pictures', old)
        session_id = self.launch(self.group_a, self.intro).data['id']
        snapshot = Session.objects.get(id=session_id).snapshot
        self.assertEqual(snapshot['pages'][0]['components'][0]['type'], 'GALLERY')
        import_module('eeg_api.migrations.0008_one_media_block').merge_galleries(apps, None)
        old.refresh_from_db()
        self.assertEqual((old.component_type.identifier, ComponentType.objects.filter(identifier='GALLERY').count()), ('MEDIA', 0))
        shown = self.client.get(f'/api/sessions/{session_id}/blueprint/').json()['pages'][0]['components'][0]
        self.assertEqual((shown['type'], len(shown['gallery'])), ('MEDIA', 3))


class PresentationComponentTests(WorkflowFixture, TestCase):

    def test_the_component_needs_an_existing_playlist_and_drops_unknown_values(self):
        kind = ComponentType.objects.get(identifier='PRESENTATION').id
        refused = self.client.post('/api/components/', {'name': 'X', 'component_type': kind, 'parameter': {'playlist': 999}}, format='json')
        self.assertEqual(refused.status_code, 400)
        made = self.client.post('/api/components/', {'name': 'X', 'component_type': kind, 'parameter': {
            'playlist': self.playlist.id, 'trigger_group': 999, 'other': 1}}, format='json')
        self.assertEqual(made.status_code, 201)
        self.assertEqual(made.data['parameter'], {'playlist': self.playlist.id, 'trigger_group': None, 'required': True, 'flow': None})

    def test_the_page_is_complete_once_the_playlist_ran_to_its_end(self):
        self.page(self.presentation())
        session = Session.objects.get(id=self.launch(self.group_a, self.intro).data['id'])
        planned = self.client.get(f'/api/sessions/{session.id}/presentation/').data
        self.assertEqual([(entry['playlist'], entry['trigger_group']) for entry in planned['planned']], [(self.playlist.id, self.markers.id)])
        run = PresentationRun.objects.create(session=session, playlist=self.playlist, started_at=timezone.now(), status='STOPPED')
        page = self.client.get(f'/api/sessions/{session.id}/blueprint/').data['pages'][0]
        self.assertEqual((page['complete'], page['components'][0]['shown']), (False, False))
        self.assertEqual(page['components'][0]['presentation']['playlist']['name'], 'Faces')
        run.status = 'COMPLETED'
        run.save()
        page = self.client.get(f'/api/sessions/{session.id}/blueprint/').data['pages'][0]
        self.assertEqual((page['complete'], page['components'][0]['shown']), (True, True))

    def test_without_a_component_the_last_run_of_the_appointment_is_proposed(self):
        earlier, now = self.make_session(), self.make_session(phase=self.phase_b_intro)
        self.assertEqual(self.client.get(f'/api/sessions/{now.id}/presentation/').data, {'planned': [], 'last': None})
        PresentationRun.objects.create(session=earlier, playlist=self.playlist, trigger_group=self.markers, started_at=timezone.now(), status='COMPLETED')
        self.assertEqual(self.client.get(f'/api/sessions/{now.id}/presentation/').data['last'],
                         {'playlist': self.playlist.id, 'trigger_group': self.markers.id})

    def test_a_used_playlist_or_marker_group_cannot_be_deleted(self):
        component = self.presentation()
        for path in (f'/api/playlists/{self.playlist.id}/', f'/api/triggers/groups/{self.markers.id}/'):
            preview = self.client.get(f'{path}delete-preview/').data
            self.assertFalse(preview['can_delete'], path)
            self.assertEqual(self.client.delete(path).status_code, 400, path)
        component.delete()
        self.assertEqual(self.client.delete(f'/api/playlists/{self.playlist.id}/').status_code, 204)
