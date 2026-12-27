from datetime import timedelta
from unittest import mock

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (
    AuditLogEntry, Component, ComponentType, DeviceInstance, DeviceModel, DocumentConfirmation, Event, EventGroup, EventGroupPageGroup,
    EventSubjectAssignment, Invitation, MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition, MetaDataGroupInstance,
    Page, PageComponent, PageGroupPage, PresentationRun, Recording, Session, SubjectProfile,
)
from eeg_api.tests.fixtures import StudyFixtureMixin, login, make_user


class SessionLaunchTests(StudyFixtureMixin, TestCase):

    def test_crossover_creates_one_session_per_group(self):
        first = self.launch(self.group_a, self.intro, location=self.location.id)
        second = self.launch(self.group_b, self.intro)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual([first.data['location'], second.data['location']], [self.location.id, None])
        self.assertEqual(Session.objects.filter(subject=self.subject, phase__page_group=self.intro).count(), 2)
        self.assertEqual(first.data['event_group'], self.group_a.id)
        self.assertEqual(second.data['event_group'], self.group_b.id)
        self.assertEqual(first.data['phase'], self.phase_a_intro.id)
        self.assertEqual(first.data['event'], self.event.id)
        self.assertEqual(first.data['page_group'], self.intro.id)

    def test_launch_by_phase_id(self):
        response = self.client.post('/api/sessions/', {'subject': self.subject.id, 'phase': self.phase_b_rec.id}, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['phase_order'], 2)

    def test_launching_existing_session_does_not_change_start_time(self):
        original_start = timezone.now() - timedelta(days=1)
        created = self.launch(self.group_a, self.intro, start_datetime=original_start.isoformat())
        again = self.launch(self.group_a, self.intro, start_datetime=timezone.now().isoformat(), location=self.location.id)

        self.assertEqual(again.status_code, 200)
        self.assertEqual(again.data['id'], created.data['id'])
        session = Session.objects.get(id=created.data['id'])
        self.assertAlmostEqual(session.start_datetime.timestamp(), original_start.timestamp(), delta=1)
        self.assertIsNone(session.location)

    def test_subject_must_be_in_group(self):
        other_group = EventGroup.objects.create(event=self.event, name='Other')
        EventGroupPageGroup.objects.create(event_group=other_group, page_group=self.intro)
        response = self.launch(other_group, self.intro)
        self.assertEqual(response.status_code, 400)
        self.assertIn('subject', response.data)

    def test_phase_must_belong_to_group(self):
        response = self.launch(self.group_a, self.recording_b)
        self.assertEqual(response.status_code, 400)
        self.assertIn('page_group', response.data)

    def test_subject_and_phase_cannot_be_changed_afterwards(self):
        session_id = self.launch(self.group_a, self.intro).data['id']
        self.client.patch(f'/api/sessions/{session_id}/', {'phase': self.phase_b_rec.id}, format='json')
        self.assertEqual(Session.objects.get(id=session_id).phase_id, self.phase_a_intro.id)

    def test_blueprint_uses_stored_group(self):
        session_id = self.launch(self.group_b, self.intro).data['id']
        blueprint = self.client.get(f'/api/sessions/{session_id}/blueprint/').data
        self.assertEqual(blueprint['event_group_id'], self.group_b.id)
        self.assertEqual(blueprint['event_group_name'], 'Standard')
        self.assertEqual(blueprint['phase_order'], 1)

    def test_the_turn_counts_only_sessions_of_the_same_appointment(self):
        turns = []
        for number in range(3):
            person = SubjectProfile.objects.create(identifier=f'T{number}')
            EventSubjectAssignment.objects.create(event=self.event, group=self.group_a, subject=person)
            for phase in (self.phase_a_intro, self.phase_a_rec):
                session = self.client.post('/api/sessions/', {'subject': person.id, 'phase': phase.id}, format='json').data
                turns.append(self.client.get(f"/api/sessions/{session['id']}/blueprint/").data['turn'])
        self.assertEqual(turns, [1, 1, 2, 2, 3, 3])

    def test_reset_sets_new_start_time_location_and_clears_answers(self):
        session_id = self.launch(self.group_a, self.intro, start_datetime=(timezone.now() - timedelta(days=2)).isoformat()).data['id']
        group = MetaDataGroup.objects.create(name='Form')
        extra = MetaDataGroup.objects.create(name='Incident')
        session_ct = ContentType.objects.get_for_model(Session)
        MetaDataGroupInstance.objects.create(
            group=group, content_type=session_ct, object_id=session_id,
            creation_source=MetaDataGroupInstance.CreationSource.COMPONENT,
        )
        MetaDataGroupInstance.objects.create(
            group=extra, content_type=session_ct, object_id=session_id,
            creation_source=MetaDataGroupInstance.CreationSource.MANUAL,
        )

        response = self.client.post(f'/api/sessions/{session_id}/reset/', {'location': self.location.id}, format='json')

        self.assertEqual(response.status_code, 200)
        session = Session.objects.get(id=session_id)
        self.assertEqual(session.location, self.location)
        self.assertLess(timezone.now() - session.start_datetime, timedelta(minutes=1))
        self.assertFalse(MetaDataGroupInstance.objects.filter(object_id=session_id, group=group).exists())
        self.assertTrue(MetaDataGroupInstance.objects.filter(object_id=session_id, group=extra).exists())
        self.assertEqual(session.snapshot['location']['name'], 'Lab 1')

    def test_notes_can_be_edited_and_appear_in_the_report(self):
        session_id = self.launch(self.group_a, self.intro).data['id']
        response = self.client.patch(f'/api/sessions/{session_id}/', {'notes': 'Electrode Cz re-gelled'}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        report = self.client.get(f'/api/sessions/{session_id}/report/').data
        self.assertEqual(report['notes'], 'Electrode Cz re-gelled')

    def test_session_delete_needs_the_subject_identifier(self):
        session_id = self.launch(self.group_a, self.intro).data['id']
        self.assertEqual(self.client.delete(f'/api/sessions/{session_id}/').status_code, 400)
        self.assertEqual(self.client.delete(f'/api/sessions/{session_id}/?confirm=wrong').status_code, 400)
        self.assertTrue(Session.objects.filter(id=session_id).exists())
        self.assertEqual(self.client.delete(f'/api/sessions/{session_id}/?confirm=S001').status_code, 204)
        self.assertFalse(Session.objects.filter(id=session_id).exists())

    def test_filters_by_event_group_and_page_group(self):
        a = self.launch(self.group_a, self.intro).data['id']
        self.launch(self.group_b, self.intro)
        ids = [s['id'] for s in self.client.get('/api/sessions/', {'event_group': self.group_a.id}).data]
        self.assertEqual(ids, [a])
        self.assertEqual(len(self.client.get('/api/sessions/', {'page_group': self.intro.id, 'event': self.event.id}).data), 2)


    def test_an_appointment_counts_its_sessions_in_every_study(self):
        twice = EventGroup.objects.create(event=Event.objects.create(name='Pilot'), name='Everybody')
        phase = EventGroupPageGroup.objects.create(event_group=twice, page_group=self.intro)
        for launched in (self.phase_a_intro, self.phase_b_intro, phase):
            self.make_session(phase=launched)
        counted = {entry['name']: entry['session_count'] for entry in self.client.get('/api/page-groups/').data}
        self.assertEqual(counted, {'Intro': 3, 'Recording A': 0, 'Recording B': 0})
        changed = self.client.patch(f'/api/page-groups/{self.intro.pk}/', {'description': 'x', 'session_count': 9}, format='json')
        self.assertEqual(changed.data['session_count'], 3)
        self.assertEqual(self.client.post('/api/page-groups/', {'name': 'New'}, format='json').data['session_count'], 0)


class DiscardTests(StudyFixtureMixin, TestCase):

    def discard(self, client, session):
        return client.delete(f'/api/sessions/{session.pk}/discard/').status_code

    def test_who_may_edit_sessions_discards_one_that_is_still_empty(self):
        team = login(make_user('nina', ['experimenter']))
        session_id = self.launch(self.group_a, self.intro).data['id']
        self.assertEqual(team.delete(f'/api/sessions/{session_id}/?confirm=S001').status_code, 403)
        self.assertEqual(login(make_user('otto', ['analyst'])).delete(f'/api/sessions/{session_id}/discard/').status_code, 403)
        self.assertEqual(team.delete(f'/api/sessions/{session_id}/discard/').status_code, 204)
        self.assertFalse(Session.objects.filter(pk=session_id).exists())
        entry = AuditLogEntry.objects.get(action='deleted')
        self.assertEqual((entry.user.username, entry.target_type, entry.target_id), ('nina', 'Session', str(session_id)))
        self.assertEqual(self.launch(self.group_a, self.intro).status_code, 201)

    def test_nothing_that_was_stored_can_be_discarded(self):
        def attach(model, **values):
            return lambda session: model.objects.create(session=session, **values)

        def change(**values):
            return lambda session: Session.objects.filter(pk=session.pk).update(**values)

        def extra_form(session):
            MetaDataGroupInstance.objects.create(
                group=MetaDataGroup.objects.create(name='Incident'), content_type=ContentType.objects.get_for_model(Session),
                object_id=session.pk, creation_source=MetaDataGroupInstance.CreationSource.MANUAL)

        stored = {
            'notes': change(notes='Electrode Cz re-gelled'),
            'finished': change(finished_at=timezone.now()),
            'at home': change(take_home={'key': 'x'}),
            'own account': change(subject_entry=True),
            'form': extra_form,
            'device': attach(DeviceInstance, device_model=DeviceModel.objects.first()),
            'recording': attach(Recording, file='recordings/x.csv'),
            'run': attach(PresentationRun, playlist_name='Faces', started_at=timezone.now()),
            'document': attach(DocumentConfirmation, component_id=1, component_name='Consent'),
            'invitation': attach(Invitation, code='ABCDEFGHJK', valid_until=timezone.now()),
        }
        for name, store in stored.items():
            with self.subTest(name), transaction.atomic():
                session = self.make_session()
                store(session)
                response = self.client.delete(f'/api/sessions/{session.pk}/discard/', headers={'Accept-Language': 'de'})
                self.assertEqual(response.status_code, 400, response.data)
                self.assertIn('schon etwas gespeichert', str(response.data))
                transaction.set_rollback(True)
        self.assertEqual(self.discard(self.client, self.make_session()), 204)

    def test_answers_that_arrive_while_the_session_goes_are_refused(self):
        session, form = self.make_session(), MetaDataGroup.objects.create(name='Incident')

        def gone_meanwhile(*_args, **_kwargs):
            Session.objects.filter(pk=session.pk).delete()

        with mock.patch('eeg_api.views.session._require_open_place', side_effect=gone_meanwhile):
            response = self.client.post(f'/api/sessions/{session.pk}/save_metadata/', {'group_id': form.pk, 'values': []}, format='json',
                                        headers={'Accept-Language': 'de'})
        self.assertEqual((response.status_code, response.data['detail'][:35]), (404, 'Der Eintrag wurde nicht gefunden. V'))
        self.assertFalse(MetaDataGroupInstance.objects.exists())

    def test_subject_mode_cannot_discard_its_session(self):
        client = login(make_user('nina', ['experimenter']))
        session = self.make_session()
        client.post('/api/auth/kiosk/start/', {'session': session.pk}, format='json')
        self.assertEqual(self.discard(client, session), 403)
        self.assertTrue(Session.objects.filter(pk=session.pk).exists())


class SessionSnapshotTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        text_type = ComponentType.objects.get_or_create(identifier='TEXT_BLOCK', defaults={'name': 'Text'})[0]
        form_type = ComponentType.objects.get_or_create(identifier='METADATA_FORM', defaults={'name': 'Form'})[0]
        self.sleep = MetaDataDefinition.objects.create(name='Hours of sleep', expected_data_type='FLOAT')
        self.coffee = MetaDataDefinition.objects.create(name='Coffee', expected_data_type='BOOLEAN')
        self.form = MetaDataGroup.objects.create(name='Before the recording', description='Please answer honestly.')
        MetaDataGroupDefinition.objects.create(group=self.form, definition=self.coffee, order=1)
        MetaDataGroupDefinition.objects.create(group=self.form, definition=self.sleep, order=2)
        self.text = Component.objects.create(name='Welcome', component_type=text_type, parameter={'text': '<p>Hello</p>'})
        self.form_comp = Component.objects.create(name='Questionnaire', component_type=form_type,
                                                  parameter={'metadata_group_id': self.form.id})
        self.page = Page.objects.create(name='Start', scope='ALL')
        PageComponent.objects.create(page=self.page, component=self.text, order=1)
        PageComponent.objects.create(page=self.page, component=self.form_comp, order=2)
        self.admin_page = Page.objects.create(name='Staff only', scope='ADMIN')
        PageGroupPage.objects.create(page_group=self.intro, page=self.page, order=1)
        PageGroupPage.objects.create(page_group=self.intro, page=self.admin_page, order=2)
        self.session_id = self.launch(self.group_a, self.intro).data['id']

    def blueprint(self, scope='ALL'):
        return self.client.get(f'/api/sessions/{self.session_id}/blueprint/', {'scope': scope}).data

    def test_snapshot_is_taken_at_launch(self):
        snapshot = Session.objects.get(id=self.session_id).snapshot
        self.assertEqual(snapshot['schema_version'], 1)
        self.assertEqual([p['name'] for p in snapshot['pages']], ['Start', 'Staff only'])
        form = snapshot['pages'][0]['components'][1]['form']
        self.assertEqual([d['name'] for d in form['definitions']], ['Coffee', 'Hours of sleep'])
        self.assertEqual(form['group_description'], 'Please answer honestly.')

    def test_template_changes_do_not_change_the_running_session(self):
        self.text.parameter = {'text': '<p>Changed</p>'}
        self.text.save()
        self.admin_page.delete()
        self.page.name = 'Renamed'
        self.page.save()

        pages = self.blueprint()['pages']
        self.assertEqual([p['name'] for p in pages], ['Start', 'Staff only'])
        self.assertEqual(pages[0]['components'][0]['parameters'], {'text': '<p>Hello</p>'})

    def test_scope_filter_is_applied_to_the_snapshot(self):
        self.assertEqual([p['name'] for p in self.blueprint('SUBJECT')['pages']], ['Start'])
        self.assertEqual([p['name'] for p in self.blueprint('ADMIN')['pages']], ['Staff only'])

    def test_reset_takes_a_new_snapshot(self):
        self.page.name = 'Renamed'
        self.page.save()
        self.client.post(f'/api/sessions/{self.session_id}/reset/', {}, format='json')
        self.assertEqual(self.blueprint()['pages'][0]['name'], 'Renamed')

    def test_session_without_snapshot_gets_one_on_first_use(self):
        legacy = self.make_session(phase=self.phase_b_intro)
        self.assertEqual(legacy.snapshot, {})
        data = self.client.get(f'/api/sessions/{legacy.id}/blueprint/').data
        self.assertEqual(len(data['pages']), 2)
        self.assertTrue(Session.objects.get(id=legacy.id).snapshot)

    def test_report_answers_follow_the_form_order(self):
        self.client.post(f'/api/sessions/{self.session_id}/save_metadata/', {
            'group_id': self.form.id,
            'values': [{'definition_id': self.sleep.id, 'value': '7.5'}, {'definition_id': self.coffee.id, 'value': 'true'}],
        }, format='json')
        report = self.client.get(f'/api/sessions/{self.session_id}/report/').data
        self.assertEqual([a['question'] for a in report['metadata_groups'][0]['answers']], ['Coffee', 'Hours of sleep'])
        self.assertEqual(report['metadata_groups'][0]['group_name'], 'Before the recording')

    def _add_second_use_of_the_form(self):
        form_type = ComponentType.objects.get(identifier='METADATA_FORM')
        after = Component.objects.create(name='Questionnaire after', component_type=form_type,
                                         parameter={'metadata_group_id': self.form.id})
        page = Page.objects.create(name='End', scope='ALL')
        PageComponent.objects.create(page=page, component=after, order=1)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=3)
        self.client.post(f'/api/sessions/{self.session_id}/reset/', {}, format='json')
        return after

    def save(self, component, sleep='7', coffee='true'):
        return self.client.post(f'/api/sessions/{self.session_id}/save_metadata/', {
            'group_id': self.form.id, 'component_id': component.id,
            'values': [{'definition_id': self.sleep.id, 'value': sleep}, {'definition_id': self.coffee.id, 'value': coffee}],
        }, format='json')

    def test_same_form_twice_keeps_two_sets_of_answers(self):
        after = self._add_second_use_of_the_form()
        self.assertEqual(self.save(self.form_comp, sleep='7').status_code, 200)
        self.assertEqual(self.save(after, sleep='3').status_code, 200)
        before_answers = self.client.get(f'/api/sessions/{self.session_id}/saved_metadata/',
                                         {'group': self.form.id, 'component': self.form_comp.id}).data
        after_answers = self.client.get(f'/api/sessions/{self.session_id}/saved_metadata/',
                                        {'group': self.form.id, 'component': after.id}).data
        self.assertEqual(before_answers[self.sleep.id], '7.0')
        self.assertEqual(after_answers[self.sleep.id], '3.0')
        report = self.client.get(f'/api/sessions/{self.session_id}/report/').data
        self.assertEqual([g['group_name'] for g in report['metadata_groups']],
                         ['Before the recording · Questionnaire', 'Before the recording · Questionnaire after'])

    def test_component_must_belong_to_the_session(self):
        other = Component.objects.create(name='Elsewhere', component_type=ComponentType.objects.get(identifier='METADATA_FORM'),
                                         parameter={'metadata_group_id': self.form.id})
        self.assertEqual(self.save(other).status_code, 400)

    def test_optional_questions_may_stay_empty(self):
        MetaDataGroupDefinition.objects.filter(group=self.form, definition=self.sleep).update(is_required=False)
        self.client.post(f'/api/sessions/{self.session_id}/reset/', {}, format='json')
        self.assertEqual(self.save(self.form_comp, sleep='').status_code, 200)

    def test_answers_saved_before_per_component_storage_are_adopted(self):
        legacy = MetaDataGroupInstance.objects.create(
            group=self.form, content_type=ContentType.objects.get_for_model(Session), object_id=self.session_id,
            creation_source=MetaDataGroupInstance.CreationSource.COMPONENT)
        self.assertEqual(self.save(self.form_comp).status_code, 200)
        legacy.refresh_from_db()
        self.assertEqual(legacy.component_id, self.form_comp.id)
        self.assertEqual(MetaDataGroupInstance.objects.filter(object_id=self.session_id, group=self.form).count(), 1)

    def test_resume_starts_at_the_first_page_with_missing_answers(self):
        after = self._add_second_use_of_the_form()
        self.assertEqual(self.blueprint()['resume_page_index'], 0)
        self.save(self.form_comp)
        data = self.blueprint()
        self.assertEqual([p['name'] for p in data['pages']], ['Start', 'Staff only', 'End'])
        self.assertEqual(data['resume_page_index'], 2)
        self.assertEqual([p['complete'] for p in data['pages']], [True, True, False])
        self.save(after)
        self.assertEqual(self.blueprint()['resume_page_index'], 2)
