from importlib import import_module

from django.apps import apps
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from eeg_api.models import (
    Component, ComponentType, MetaDataDefinition, MetaDataGroup, Page, PageComponent, PageGroupPage, Playlist, PresentationRun, Session, TriggerGroup,
)

from .fixtures import StudyFixtureMixin
from .test_auth import PASSWORD


class WorkflowTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.playlist = Playlist.objects.create(name='Faces')
        self.markers = TriggerGroup.objects.create(name='Codes')

    def component(self, kind, name, parameter=None):
        return Component.objects.create(name=name, component_type=ComponentType.objects.get(identifier=kind), parameter=parameter or {})

    def page(self, component, scope='ALL'):
        page = Page.objects.create(name=component.name, scope=scope)
        PageComponent.objects.create(page=page, component=component, order=1)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=self.intro.pages.count() + 1)
        return page

    def presentation(self, **more):
        return self.component('PRESENTATION', 'Show faces', {
            'playlist': self.playlist.id, 'trigger_group': self.markers.id, 'required': True, **more})

    def state(self, session_id):
        return self.client.get('/api/sessions/status/').json()[str(session_id)]['state']


class FinishTests(WorkflowTests):

    def test_a_session_of_texts_is_finished_at_its_end_and_not_before(self):
        self.page(self.component('TEXT_BLOCK', 'Hello', {'text': 'Hello'}))
        session_id = self.launch(self.group_a, self.intro).data['id']
        self.assertNotEqual(self.state(session_id), 'complete')
        answer = self.client.post(f'/api/sessions/{session_id}/finish/')
        self.assertEqual((answer.status_code, answer.data['state']), (200, 'complete'))
        self.assertEqual(self.state(session_id), 'complete')
        first = Session.objects.get(id=session_id).finished_at
        self.client.post(f'/api/sessions/{session_id}/finish/')
        self.assertEqual(Session.objects.get(id=session_id).finished_at, first)

    def test_the_end_cannot_be_written_from_outside(self):
        session = self.make_session()
        self.client.patch(f'/api/sessions/{session.id}/', {'finished_at': '2020-01-01T00:00:00Z'}, format='json')
        session.refresh_from_db()
        self.assertIsNone(session.finished_at)


class PresentationComponentTests(WorkflowTests):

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


class DeletionLinkTests(WorkflowTests):

    def test_the_question_before_deleting_names_what_is_affected_and_where_it_is(self):
        self.make_session()
        preview = self.client.get(f'/api/subjects/{self.subject.id}/delete-preview/').data
        found = next(entry for entry in [*preview['blocked_by'], *preview['will_delete']] if entry['model'] == 'session')
        self.assertIn('S001', found['examples'][0])
        self.assertIn('Test Study', found['examples'][0])
        self.assertTrue(found['links'][0].startswith('/sessions/list?'))
        self.assertEqual(len(found['examples']), len(found['links']))


class TemplateNameTests(TestCase):

    def test_an_older_database_loses_the_name_of_the_template_under_each_question(self):
        form = MetaDataGroup.objects.create(name='Vorlage – Schlaf letzte Nacht')
        ours = MetaDataDefinition.objects.create(name='A', expected_data_type='STRING', description=form.name)
        theirs = MetaDataDefinition.objects.create(name='B', expected_data_type='STRING', description='Vorlage – von uns geändert')
        import_module('eeg_api.migrations.0006_workflow').clear_template_names(apps, None)
        ours.refresh_from_db()
        theirs.refresh_from_db()
        self.assertEqual((ours.description, theirs.description), ('', 'Vorlage – von uns geändert'))


class SubjectFinishTests(WorkflowTests):

    def test_a_subject_finishes_only_the_own_session(self):
        self.page(self.component('TEXT_BLOCK', 'Hello', {'text': 'Hello'}), scope='SUBJECT')
        mine = self.launch(self.group_a, self.intro, subject_entry=True).data['id']
        other = self.launch(self.group_b, self.intro).data['id']
        password = self.client.post(f'/api/subjects/{self.subject.id}/account/', {'mode': 'new'}, format='json').data['initial_password']
        subject = APIClient()
        subject.post('/api/auth/login/', {'username': 'S001', 'password': password}, format='json')
        subject.post('/api/auth/change-password/', {'old_password': password, 'new_password': PASSWORD}, format='json')
        self.assertEqual(subject.post(f'/api/sessions/{mine}/finish/').status_code, 200)
        self.assertIn(subject.post(f'/api/sessions/{other}/finish/').status_code, (403, 404))
