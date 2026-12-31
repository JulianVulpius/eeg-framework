import json
import os
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import CommandError
from django.test import Client, SimpleTestCase, TestCase
from django.utils import timezone

from eeg_api.management.commands import backup_data, restore_backup
from eeg_api.management.commands.restore_backup import restore
from eeg_api.models import (
    AuditLogEntry, BiosignalSample, BiosignalStream, Component, Event, EventGroup, EventGroupPageGroup, EventRole,
    EventStaffAssignment, MediaAsset, MetaDataDefinition, MetaDataGroupInstance, MetaDataValue, Modality, Playlist,
    PresentationRun, Recording, Role, Session, Stimulus, SubjectProfile, UserProfile,
)
from eeg_api.services.accounts.accounts import get_profile, lock_remaining_seconds, register_failed_login
from eeg_api.services.exports.export_rows import ExportRows
from eeg_api.services.participants import invitations
from eeg_api.services.sessions.session_progress import session_status
from eeg_api.tests.fixtures import (
    PASSWORD, PlanMixin, StudyFixtureMixin, TempMediaMixin, logged_in_client, login, make_user,
)
from eeg_api.trash import trash_usage


User = get_user_model()


def helper(name, permissions, **study):
    user = make_user(name)
    role = Role.objects.create(name=f'Rolle {name}', permissions=permissions)
    get_profile(user).roles.set([role] if permissions else [])
    if study:
        group = EventRole.objects.create(event=study['event'], name=f'Studienrolle {name}', permissions=study['levels'])
        EventStaffAssignment.objects.create(user=user, role=group)
    return user


class KeptPlacesTests(TempMediaMixin, PlanMixin, TestCase):

    def test_deleted_blocks_keep_the_place_of_their_answers_and_files(self):
        mood = self.question('Stimmung')
        form = self.form('Befinden', mood)
        before, after = (self.component('METADATA_FORM', name, {'metadata_group_id': form.id}) for name in ('Vorher', 'Nachher'))
        slot = self.component('RECORDING_UPLOAD', 'Datei')
        self.page('Seite', before, after, slot)
        session_id = self.launch(self.group_a, self.intro).data['id']
        for component, value in ((before, 2), (after, 9)):
            self.client.post(f'/api/sessions/{session_id}/save_metadata/', {
                'group_id': form.id, 'component_id': component.id, 'values': [{'definition_id': mood.id, 'value': value}]}, format='json')
        upload = SimpleUploadedFile('eeg.csv', b'a,b\n1,2\n')
        self.client.post('/api/recordings/', {'session': session_id, 'component': slot.id, 'recording_type': 'EEG', 'file': upload},
                         format='multipart')
        state = session_status(Session.objects.get(pk=session_id))
        before_ids = [before.id, after.id]
        Component.objects.all().delete()
        session = Session.objects.get(pk=session_id)
        self.assertEqual(session_status(session)['state'], state['state'])
        self.assertEqual(sorted(MetaDataGroupInstance.objects.values_list('component_id', flat=True)), before_ids)
        row = ExportRows([session]).wide[0]
        self.assertEqual({row[('Befinden · Vorher', 'Stimmung')], row[('Befinden · Nachher', 'Stimmung')]}, {'2', '9'})
        recording = Recording.objects.get()
        self.assertEqual(self.client.get(f'/api/recordings/{recording.id}/').data['component'], recording.component_id)
        self.assertEqual(self.client.patch(f'/api/recordings/{recording.id}/', {'description': 'neu'}, format='json').status_code, 200)

    def test_an_open_appointment_accepts_the_option_it_shows(self):
        drink = self.question('Getränk', 'CHOICE', choices=['Kaffee', 'Tee'])
        form = self.form('Trinken', drink)
        block = self.component('METADATA_FORM', 'Trinken', {'metadata_group_id': form.id})
        self.page('Seite', block)
        session_id = self.launch(self.group_a, self.intro).data['id']
        MetaDataDefinition.objects.filter(pk=drink.pk).update(choices=['Filterkaffee', 'Tee'])
        answer = self.client.post(f'/api/sessions/{session_id}/save_metadata/', {
            'group_id': form.id, 'component_id': block.id, 'values': [{'definition_id': drink.id, 'value': 'Kaffee'}]}, format='json')
        self.assertEqual(answer.status_code, 200, answer.data)
        self.assertEqual(MetaDataValue.objects.get().value, 'Kaffee')

    def test_a_reset_is_logged_and_earlier_runs_no_longer_count(self):
        stimulus = Stimulus.objects.create(name='Bild', duration=1)
        playlist = Playlist.objects.create(name='Liste')
        playlist.playliststimulus_set.create(stimulus=stimulus, order=1)
        block = self.component('PRESENTATION', 'Zeigen', {'playlist': playlist.id})
        self.page('Seite', block)
        session_id = self.launch(self.group_a, self.intro).data['id']
        PresentationRun.objects.create(session_id=session_id, playlist=playlist, playlist_name='Liste', component_id=block.id,
                                       started_at=timezone.now(), status='COMPLETED')
        self.assertEqual(session_status(Session.objects.get(pk=session_id))['state'], 'complete')
        Playlist.objects.all().delete()
        self.assertEqual(session_status(Session.objects.get(pk=session_id))['state'], 'complete')
        self.assertEqual(self.client.post(f'/api/sessions/{session_id}/reset/', {}, format='json').status_code, 200)
        self.assertNotEqual(session_status(Session.objects.get(pk=session_id))['state'], 'complete')
        self.assertEqual(PresentationRun.objects.count(), 1)
        entry = AuditLogEntry.objects.filter(action='deleted', target_type='Session').latest('id')
        self.assertEqual((entry.target_id, entry.details['reset']), (str(session_id), True))


class StudyLimitTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.other = Event.objects.create(name='Fremde Studie')
        self.other_group = EventGroup.objects.create(event=self.other, name='Fremd')
        self.user = helper('leitung', {}, event=self.event, levels={'studies': 'delete', 'sessions': 'delete'})
        self.lead = login(self.user)

    def test_nothing_moves_into_another_study(self):
        role = EventRole.objects.get(event=self.event)
        moved = self.lead.patch(f'/api/event-management/roles/{role.id}/', {'event': self.other.id}, format='json')
        self.assertEqual(moved.status_code, 400)
        group = self.lead.patch(f'/api/event-management/groups/{self.group_a.id}/', {'event': self.other.id}, format='json')
        self.assertEqual(group.status_code, 400)
        self.assertEqual(set(EventRole.objects.values_list('event', flat=True)), {self.event.id})

    def test_an_extra_field_does_not_open_another_study(self):
        own = self.make_session()
        for body in ({'event': self.other.id, 'name': 'Neu'}, {'event': self.other.id, 'name': 'Neu', 'session': own.id}):
            answer = self.lead.post('/api/event-management/groups/', body, format='json')
            self.assertEqual(answer.status_code, 403, answer.data)
        self.assertFalse(EventGroup.objects.filter(name='Neu').exists())
        self.assertEqual(self.lead.post('/api/event-management/groups/', {'event': self.event.id, 'name': 'Neu'}, format='json').status_code, 201)
        self.assertEqual(self.lead.post('/api/events/', {'name': 'Eigene', 'event': self.event.id}, format='json').status_code, 403)

    def test_a_run_stays_in_its_study(self):
        foreign_phase = EventGroupPageGroup.objects.create(event_group=self.other_group, page_group=self.intro, order=1)
        foreign = self.make_session(phase=foreign_phase)
        run = PresentationRun.objects.create(session=self.make_session(), started_at=timezone.now())
        answer = self.lead.patch(f'/api/presentation-runs/{run.id}/', {'session': foreign.id}, format='json')
        self.assertEqual(answer.status_code, 403, answer.data)
        run.refresh_from_db()
        self.assertNotEqual(run.session_id, foreign.id)


class OwnEntriesTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.session = self.make_session()
        self.question = MetaDataDefinition.objects.create(name='Notiz', expected_data_type='STRING')
        form = PlanMixin.form(self, 'Intern', self.question)
        for model, pk in ((Session, self.session.id), (SubjectProfile, self.subject.id)):
            instance = MetaDataGroupInstance.objects.create(group=form, content_type=ContentType.objects.get_for_model(model), object_id=pk)
            MetaDataValue.objects.create(instance=instance, definition=self.question, value='geheim')
        PresentationRun.objects.create(session=self.session, started_at=timezone.now())
        self.own = {'sessions': 'delete', 'sessions.own': True, 'subjects': 'edit', 'subjects.own': True, 'metadata': 'view', 'biosignals': 'view'}

    def lists(self, client):
        kind = ContentType.objects.get_for_model(Session).id
        return {url: client.get(url).data for url in (
            '/api/sessions/', '/api/recordings/', '/api/presentation-runs/', '/api/device-instances/', '/api/metadata-instances/',
            '/api/subject-profile-infos/', '/api/biosignal-streams/')}, client.get(
                '/api/metadata-instances/used-ids/', {'content_type': kind}).data['definition_ids']

    def test_own_only_holds_in_every_list_and_for_an_existing_session(self):
        client = login(helper('eigen', self.own))
        found, used = self.lists(client)
        self.assertEqual({url: len(rows) for url, rows in found.items() if len(rows)}, {})
        self.assertEqual(used, [])
        again = client.post('/api/sessions/', {'event': self.event.id, 'event_group': self.group_a.id, 'subject': self.subject.id,
                                               'page_group': self.intro.id}, format='json')
        self.assertEqual(again.status_code, 403, again.data)
        self.assertEqual(client.post('/api/presentation-runs/', {'session': self.session.id}, format='json').status_code, 403)
        self.assertEqual(client.post('/api/auth/kiosk/start/', {'session': self.session.id}, format='json').status_code, 403)
        everything = self.lists(logged_in_client())[0]
        self.assertTrue(everything['/api/metadata-instances/'] and everything['/api/presentation-runs/'])

    def test_a_study_role_does_not_lift_own_only(self):
        other = Event.objects.create(name='Andere')
        client = login(helper('eigen', self.own, event=other, levels={'sessions': 'edit'}))
        self.assertEqual(client.get('/api/sessions/').data, [])

    def test_the_practice_study_opens_nothing_else(self):
        nobody = login(helper('niemand', {}))
        self.assertEqual(nobody.post('/api/tutorial/practice/').status_code, 403)
        self.assertEqual(nobody.get('/api/sessions/').status_code, 403)
        reader = login(helper('plan', {'studies': 'view'}))
        self.assertEqual(reader.post('/api/tutorial/practice/').status_code, 201)
        self.assertEqual(reader.get('/api/sessions/').status_code, 403)
        limited = login(helper('eigen', {**self.own, 'studies': 'view'}))
        self.assertEqual(limited.post('/api/tutorial/practice/').status_code, 201)
        shown = {row['subject_identifier'] for row in limited.get('/api/sessions/').data}
        self.assertTrue(shown and all(name.startswith('UEB-') for name in shown), shown)


class SingleRightTests(StudyFixtureMixin, TestCase):

    PARTS = ('/api/event-management/groups/', '/api/event-management/subject-assignments/')

    def codes(self, permissions):
        client = login(helper(f'r{User.objects.count()}', permissions))
        return [client.get(url).status_code for url in self.PARTS]

    def test_whoever_works_with_sessions_reads_the_structure_of_the_study(self):
        for area in ('sessions', 'reports', 'export', 'subjects', 'import'):
            self.assertEqual(self.codes({area: 'edit'}), [200, 200], area)
        self.assertEqual(self.codes({'guides': 'edit'}), [403, 403])
        self.assertEqual(self.codes({'studies': 'view', 'studies.groups': 'none'}), [403, 200])


class ParticipantTests(TempMediaMixin, PlanMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.note, self.mood = self.question('Teamnotiz', 'STRING'), self.question('Stimmung')
        self.team, self.asked = self.form('Team', self.note), self.form('Befinden', self.mood)
        self.team_block = self.component('METADATA_FORM', 'Team', {'metadata_group_id': self.team.id})
        self.own_block = self.component('METADATA_FORM', 'Befinden', {'metadata_group_id': self.asked.id})
        self.sheet = MediaAsset.objects.create(file=ContentFile(b'%PDF-1.4', name='ablauf.pdf'), original_filename='ablauf.pdf',
                                               media_type='DOCUMENT')
        self.team_sheet = self.component('DOCUMENT', 'Ablauf', {'media_asset_id': self.sheet.id})
        self.page('Für das Team', self.team_block, self.team_sheet, scope='ADMIN')
        self.page('Für Probanden', self.own_block, scope='SUBJECT')
        self.session_id = self.launch(self.group_a, self.intro).data['id']
        self.url = f'/api/sessions/{self.session_id}/'
        self.save(self.client, self.team, self.note, 'VERDACHT', component_id=self.team_block.id)

    def save(self, client, form, question, value, **more):
        return client.post(f'{self.url}save_metadata/', {'group_id': form.id, 'values': [{'definition_id': question.id, 'value': value}], **more},
                           format='json')

    def test_an_invited_person_sees_and_writes_only_own_places(self):
        session = Session.objects.get(pk=self.session_id)
        invitations.issue(session, User.objects.first(), 1)
        code = invitations.describe(session)['code']
        guest = logged_out()
        self.assertEqual(guest.post('/api/auth/join/', {'code': code}, format='json').status_code, 200)
        self.assertEqual(guest.get(f'{self.url}saved_metadata/').status_code, 400)
        team = guest.get(f'{self.url}saved_metadata/', {'group': self.team.id, 'component': self.team_block.id})
        self.assertEqual(team.status_code, 400)
        self.assertEqual(self.save(guest, self.team, self.note, 'x').status_code, 400)
        self.assertEqual(self.save(guest, self.asked, self.mood, 3, component_id=self.own_block.id).status_code, 200)
        own = guest.get(f'{self.url}saved_metadata/', {'group': self.asked.id, 'component': self.own_block.id})
        self.assertEqual(own.data, {self.mood.id: '3'})
        remark = self.question('Eindruck', 'STRING')
        extra = MetaDataGroupInstance.objects.create(group=self.extra_form(remark), content_type=ContentType.objects.get_for_model(Session),
                                                     object_id=session.id)
        extra.values.create(definition=remark, value='wirkt nervös')
        for asked in ({'group': extra.group_id}, {}):
            notes = guest.get(f'{self.url}saved_metadata/', {**asked, 'component': self.own_block.id})
            self.assertEqual(notes.status_code, 400, notes.data)
        self.assertEqual(self.forms_open_to(guest), [403, 403, 200, 403])

    def forms_open_to(self, client):
        return [client.get(f'/api/{url}').status_code for url in (
            'metadata/groups/', f'metadata/groups/{self.team.id}/', f'metadata/groups/{self.asked.id}/', 'content-types/')]

    def test_a_subject_account_reads_only_the_forms_of_the_own_pages(self):
        user = make_user('proband')
        SubjectProfile.objects.filter(pk=Session.objects.get(pk=self.session_id).subject_id).update(user=user)
        self.assertEqual(self.forms_open_to(login(user)), [403] * 4)
        Session.objects.filter(pk=self.session_id).update(subject_entry=True)
        self.assertEqual(self.forms_open_to(login(user)), [403, 403, 200, 403])

    def test_answers_of_a_page_leave_an_extra_form_of_the_same_kind_alone(self):
        extra = MetaDataGroupInstance.objects.create(group=self.asked, content_type=ContentType.objects.get_for_model(Session),
                                                     object_id=self.session_id)
        extra.values.create(definition=self.mood, value='1')
        shown = self.client.get(f'{self.url}saved_metadata/', {'group': self.asked.id, 'component': self.own_block.id})
        self.assertEqual(shown.data, {})
        self.assertEqual(self.save(self.client, self.asked, self.mood, 5, component_id=self.own_block.id).status_code, 200)
        self.assertEqual(set(MetaDataValue.objects.filter(definition=self.mood).values_list('instance__component', 'value')),
                         {(None, '1'), (self.own_block.id, '5')})

    def test_subject_mode_opens_only_the_running_session(self):
        other = self.make_session(phase=self.phase_b_intro)
        client = login(make_user('nina', ['experimenter']))
        client.post('/api/auth/kiosk/start/', {'session': self.session_id}, format='json')
        for url in ('/api/metadata-instances/', '/api/device-instances/', f'/api/device-instances/?session={other.id}',
                    f'{self.url}report/', self.url, f'{self.url}presentation/'):
            self.assertEqual(client.get(url).status_code, 403, url)
        self.assertEqual(client.get(f'/api/device-instances/?session={self.session_id}').status_code, 200)
        self.assertEqual(client.get('/api/event-management/phase-device-configs/').status_code, 200)
        for path, method in ((f'{self.url}reset/', client.post), (self.url, client.patch), ('/api/auth/me/', client.patch)):
            self.assertEqual(method(path, {'notes': 'x', 'first_name': 'x'}, format='json').status_code, 403, path)
        self.assertEqual(client.patch('/api/auth/me/', {'language': 'en'}, format='json').status_code, 200)
        self.assertEqual(self.save(client, self.asked, self.mood, 4, component_id=self.own_block.id).status_code, 200)

    def open_in_subject_mode(self, **start):
        client = login(make_user(f'nina{User.objects.count()}', ['experimenter']))
        client.post('/api/auth/kiosk/start/', {'session': self.session_id, **start}, format='json')
        shown = [page['name'] for page in client.get(f'{self.url}blueprint/', {'scope': 'ALL'}).data['pages']]
        team_form = MetaDataGroupInstance.objects.get(group=self.team, component=self.team_block)
        return shown, [
            client.get(f'{self.url}saved_metadata/', {'group': self.team.id, 'component': self.team_block.id}).status_code,
            client.get(f'{self.url}saved_metadata/').status_code,
            client.get(f'/api/metadata-instances/{team_form.id}/').status_code,
            client.get(self.sheet.file.url).status_code,
            self.save(client, self.team, self.note, 'x', component_id=self.team_block.id).status_code,
            self.save(client, self.team, self.note, 'x').status_code,
            client.post(f'{self.url}confirm-document/', {'component_id': self.team_sheet.id}, format='json').status_code]

    def test_subject_mode_opens_only_the_pages_it_was_started_with(self):
        for start in ({}, {'scope': 'SUBJECT'}, {'scope': 'EVERYTHING'}, {'scope': ['ALL']}):
            self.assertEqual(self.open_in_subject_mode(**start), (['Für Probanden'], [400, 400, 403, 403, 400, 400, 400]), start)
        self.assertEqual(MetaDataValue.objects.get(definition=self.note).value, 'VERDACHT')

    def test_subject_mode_opens_the_pages_of_the_team_when_the_team_chose_them(self):
        self.assertEqual(self.open_in_subject_mode(scope='ALL'), (['Für das Team', 'Für Probanden'], [200, 200, 200, 200, 200, 200, 201]))
        self.assertEqual(self.open_in_subject_mode(scope='ADMIN')[0], ['Für das Team'])

    def test_every_tab_learns_which_pages_subject_mode_opens(self):
        client = login(make_user('nina', ['experimenter']))
        for wanted, opened in ((None, 'SUBJECT'), ('EVERYTHING', 'SUBJECT'), ('ALL', 'ALL'), ('ADMIN', 'ADMIN')):
            started = client.post('/api/auth/kiosk/start/', {'session': self.session_id, 'scope': wanted}, format='json')
            other_tab = client.get('/api/auth/state/').data['user']
            self.assertEqual((started.data['kiosk_scope'], other_tab['kiosk_scope']), (opened, opened), wanted)
            left = client.post('/api/auth/kiosk/exit/', {'secret': PASSWORD}, format='json')
            self.assertIsNone(left.data['kiosk_scope'])

    def test_guessing_the_pin_locks_like_guessing_the_password(self):
        user = make_user('nina', ['experimenter'])
        client = login(user)
        client.post('/api/auth/kiosk/start/', {'session': self.session_id}, format='json')
        codes = [client.post('/api/auth/kiosk/exit/', {'secret': f'{n:04d}'}, format='json').data['error_code'] for n in range(6)]
        self.assertEqual((codes[0], codes[-1]), ('WRONG_SECRET', 'ACCOUNT_LOCKED'))
        profile = UserProfile.objects.get(user=user)
        UserProfile.objects.filter(pk=profile.pk).update(locked_until=None, failed_logins=0)
        stale = [UserProfile.objects.get(pk=profile.pk) for _ in range(5)]
        self.assertEqual([register_failed_login(entry) for entry in stale], [False] * 4 + [True])
        self.assertGreater(lock_remaining_seconds(UserProfile.objects.get(pk=profile.pk)), 0)


def logged_out():
    from rest_framework.test import APIClient
    return APIClient()


class AccountReachTests(StudyFixtureMixin, TestCase):

    def test_accounts_with_more_rights_are_out_of_reach(self):
        boss = login(helper('konten', {'users': 'edit'}))
        lead = make_user('leitung', ['experimenter'])
        for path, body in (('reset-password/', {}), ('reset-two-factor/', {})):
            self.assertEqual(boss.post(f'/api/users/{lead.pk}/{path}', body, format='json').status_code, 403)
        self.assertEqual(boss.patch(f'/api/users/{lead.pk}/', {'email': 'a@b.de'}, format='json').status_code, 403)
        plain = make_user('neu')
        self.assertEqual(boss.post(f'/api/users/{plain.pk}/reset-password/').status_code, 200)
        role = EventRole.objects.create(event=self.event, name='Leitung', permissions={'sessions': 'delete'})
        EventStaffAssignment.objects.create(user=plain, role=role)
        self.assertEqual(boss.post(f'/api/users/{plain.pk}/reset-password/').status_code, 403)
        self.assertEqual(logged_in_client().post(f'/api/users/{lead.pk}/reset-password/').status_code, 200)

    def test_deleting_a_subject_removes_the_account_that_has_nothing_else(self):
        alone, working = make_user('p1'), make_user('p2', ['experimenter'])
        first = SubjectProfile.objects.create(identifier='P1', user=alone)
        second = SubjectProfile.objects.create(identifier='P2', user=working)
        preview = self.client.get(f'/api/subjects/{first.id}/delete-preview/').data
        self.assertIn('user', [entry['model'] for entry in preview['will_delete']])
        for subject in (first, second):
            self.assertEqual(self.client.delete(f'/api/subjects/{subject.id}/').status_code, 204)
        self.assertEqual(sorted(User.objects.filter(username__in=('p1', 'p2')).values_list('username', flat=True)), ['p2'])

    def test_signing_in_needs_the_mark_of_the_own_page(self):
        browser = Client(enforce_csrf_checks=True)
        body = json.dumps({'username': 'x', 'password': 'y'})
        self.assertEqual(browser.post('/api/auth/login/', body, content_type='application/json').status_code, 403)
        browser.get('/api/auth/state/')
        token = browser.cookies['csrftoken'].value
        answer = browser.post('/api/auth/login/', body, content_type='application/json', headers={'X-CSRFToken': token})
        self.assertEqual(answer.json()['error_code'], 'LOGIN_FAILED')


class BodyTests(StudyFixtureMixin, TestCase):

    def test_only_objects_are_read_and_nul_disappears(self):
        for body in ('[]', '"x"', 'null', '7'):
            for url in ('/api/auth/join/', '/api/lsl/import/', '/api/subjects/'):
                answer = self.client.post(url, body, content_type='application/json')
                self.assertIn(answer.status_code, (400, 403), (url, body, answer.data))
        run = PresentationRun.objects.create(started_at=timezone.now())
        self.assertEqual(self.client.post(f'/api/presentation-runs/{run.id}/events/', [], format='json').status_code, 200)
        self.assertEqual(self.client.post(f'/api/presentation-runs/{run.id}/finish/', 'null', content_type='application/json').status_code, 200)
        made = self.client.post('/api/subjects/', {'identifier': 'A\x00B'}, format='json')
        self.assertEqual(made.data['identifier'], 'AB')
        self.assertEqual(self.client.get('/api/audit-log/?q=%00').status_code, 200)

    def test_numbers_must_be_finite(self):
        stimulus = Stimulus.objects.create(name='Bild', duration=1)
        self.assertEqual(self.client.patch(f'/api/stimuli/{stimulus.id}/', {'duration': 'Infinity'}, format='json').status_code, 400)
        question = MetaDataDefinition.objects.create(name='Alter', expected_data_type='INTEGER')
        self.assertEqual(self.client.patch(f'/api/metadata/definitions/{question.id}/', {'min_value': '-Infinity'}, format='json').status_code, 400)

    def test_blocks_take_only_settings_and_previews_only_numbers(self):
        kind = PlanMixin.component(self, 'PRESENTATION', 'Zeigen').component_type_id
        for parameter in ('NaN', '[1]', '{"a": Infinity}', '"x"', [1]):
            answer = self.client.post('/api/components/', {'name': 'Neu', 'component_type': kind, 'parameter': parameter}, format='json')
            self.assertEqual(answer.status_code, 400, parameter)
        self.assertEqual(self.client.get('/api/preview/', {'component': '9' * 5000}).status_code, 404)

    def test_a_repeated_batch_of_samples_is_saved_once(self):
        stream = BiosignalStream.objects.create(session=self.make_session(), modality=Modality.objects.first(), started_at=timezone.now())
        end_of_summer_time = datetime.fromisoformat('2026-10-25T00:59:59+00:00')
        address = f'/api/biosignal-streams/{stream.id}/samples/'
        for start, saved in ((timezone.now(), 4), (end_of_summer_time, 8)):
            batch = [{'timestamp': (start + timedelta(seconds=n)).isoformat(), 'value': 70 + n} for n in range(3)]
            for sent in (batch, batch, [{**batch[2], 'value': 99}]):
                self.assertEqual(self.client.post(address, sent, format='json').status_code, 201)
            self.assertEqual(BiosignalSample.objects.count(), saved)


class FormRightsTests(PlanMixin, TestCase):

    def test_who_may_add_a_form_may_also_correct_it(self):
        question = self.question('Notiz', 'STRING')
        form = self.extra_form(question)
        body = {'group': form.id, 'content_type': ContentType.objects.get_for_model(Session).id,
                'values': [{'definition': question.id, 'value': 'eins'}]}
        for client, phase in ((login(make_user('nina', ['experimenter'])), self.phase_a_intro),
                              (login(helper('studie', {}, event=self.event, levels={'sessions': 'delete'})), self.phase_a_rec)):
            body['object_id'] = self.make_session(phase).id
            made = client.post('/api/metadata-instances/save-manual-instance/', body, format='json')
            self.assertEqual(made.status_code, 201, made.data)
            changed = client.put(f"/api/metadata-instances/{made.data['id']}/update-manual-instance/",
                                 {'values': [{'definition': question.id, 'value': 'zwei'}]}, format='json')
            self.assertEqual(changed.status_code, 200, changed.data)


class MediaTests(TempMediaMixin, PlanMixin, TestCase):

    def test_a_document_shown_in_a_session_stays(self):
        asset = MediaAsset.objects.create(file=ContentFile(b'%PDF-1.4', name='aufklärung.pdf'), original_filename='aufklärung.pdf',
                                          media_type='DOCUMENT')
        block = self.component('DOCUMENT', 'Aufklärung', {'media_asset_id': asset.id})
        self.page('Seite', block)
        self.launch(self.group_a, self.intro)
        Component.objects.all().delete()
        preview = self.client.get(f'/api/media/assets/{asset.id}/delete-preview/').data
        self.assertFalse(preview['can_delete'])
        self.assertEqual(self.client.delete(f'/api/media/assets/{asset.id}/').status_code, 400)
        Session.objects.all().delete()
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.delete(f'/api/media/assets/{asset.id}/').status_code, 204)
        self.assertEqual(trash_usage()[0], 1)


class BrowserCacheTests(StudyFixtureMixin, TestCase):

    def test_the_browser_keeps_no_answer_with_data_on_the_disk(self):
        asked = [(self.client, '/api/subjects/'), (self.client, '/api/export/sessions/'), (self.client, '/api/unbekannt/'),
                 (logged_out(), '/api/auth/state/'), (logged_out(), '/api/subjects/')]
        answers = [client.get(url) for client, url in asked]
        self.assertEqual([(answer.status_code, answer.get('Cache-Control')) for answer in answers],
                         [(code, 'no-store') for code in (200, 200, 404, 200, 401)])


class FileAccessTests(TempMediaMixin, PlanMixin, TestCase):

    def setUp(self):
        super().setUp()
        file = ContentFile(b'%PDF-1.4', name='info.pdf')
        self.asset = MediaAsset.objects.create(file=file, original_filename='info.pdf', media_type='DOCUMENT')
        self.page('Seite', self.component('DOCUMENT', 'Info', {'media_asset_id': self.asset.id}))
        self.session_id = self.launch(self.group_a, self.intro).data['id']
        other = MediaAsset.objects.create(file=ContentFile(b'x', name='intern.txt'), original_filename='intern.txt', media_type='DOCUMENT')
        upload = SimpleUploadedFile('eeg.csv', b'a,b\n1,2\n')
        self.client.post('/api/recordings/', {'session': self.session_id, 'recording_type': 'EEG', 'file': upload}, format='multipart')
        self.shown, self.hidden = self.asset.file.url, other.file.url
        self.recorded = Recording.objects.get().file.url

    def codes(self, client):
        return tuple(client.get(url).status_code for url in (self.shown, self.hidden, self.recorded))

    def test_files_follow_the_same_rules_as_the_pages(self):
        User.objects.create_superuser('chef', password=PASSWORD)
        self.assertEqual(self.codes(login(User.objects.get(username='chef'))), (200, 200, 200))
        self.assertEqual(self.codes(login(helper('ohne', {}))), (403, 403, 403))
        self.assertEqual(self.codes(login(helper('plan', {'studies': 'edit'}))), (200, 200, 403))
        self.assertEqual(self.codes(login(helper('eigen', {'sessions': 'edit', 'sessions.own': True}))), (200, 200, 403))
        nina = make_user('nina', ['experimenter'])
        client = login(nina)
        self.assertEqual(self.codes(client), (200, 200, 200))
        client.post('/api/auth/kiosk/start/', {'session': self.session_id}, format='json')
        self.assertEqual(self.codes(client), (200, 403, 403))
        UserProfile.objects.filter(user=nina).update(must_change_password=True)
        self.assertEqual(self.codes(login(nina)), (403, 403, 403))


class BackupFileTests(SimpleTestCase):

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='eeg_restore_test_'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.db, self.media, self.recordings = self.root / 'db.sqlite3', self.root / 'media', self.root / 'lsl'
        self.media.mkdir()
        (self.media / 'jetzt.txt').write_text('jetzt', encoding='utf-8')
        self.fill(self.db, 'jetzt')

    @staticmethod
    def fill(path, text):
        connection = sqlite3.connect(path)
        connection.execute('create table t (x text)')
        connection.execute('insert into t values (?)', (text,))
        connection.commit()
        connection.close()

    def content(self):
        connection = sqlite3.connect(self.db)
        try:
            return connection.execute('select x from t').fetchone()[0]
        finally:
            connection.close()

    def archive(self, database):
        path = self.root / 'eeg_backup_x.zip'
        with zipfile.ZipFile(path, 'w') as target:
            target.writestr('backend/db.sqlite3', database)
            target.writestr('media/alt.txt', 'alt')
            target.writestr('lsl_recordings/alt.xdf', b'XDF:' * 100)
        return path

    def run_restore(self, path):
        return restore(path, self.db, self.media, self.recordings, stamp='T', log=lambda text: None)

    def assert_untouched(self):
        self.assertEqual(self.content(), 'jetzt')
        self.assertEqual([entry.name for entry in self.media.iterdir()], ['jetzt.txt'])
        self.assertEqual([entry.name for entry in self.root.iterdir() if 'restore_T' in entry.name and 'before' not in entry.name], [])

    def test_a_damaged_database_changes_nothing(self):
        with self.assertRaises(CommandError):
            self.run_restore(self.archive(b'SQLite format 3\x00' + b'kaputt' * 500))
        self.assert_untouched()

    def test_a_full_disk_changes_nothing(self):
        old = self.root / 'alt.sqlite3'
        self.fill(old, 'alt')
        path = self.archive(old.read_bytes())
        with mock.patch.object(backup_data, 'free_space', return_value=10), self.assertRaises(CommandError):
            self.run_restore(path)
        self.assert_untouched()
        only_there = {self.recordings: 10}
        with mock.patch.object(backup_data, 'free_space', only_there.get), self.assertRaises(CommandError):
            self.run_restore(path)
        self.assert_untouched()
        with mock.patch.object(restore_backup, 'swap_database_file', side_effect=OSError('voll')), self.assertRaises(OSError):
            self.run_restore(path)
        self.assert_untouched()

    def test_a_server_that_cannot_move_the_files_keeps_the_old_ones(self):
        old = self.root / 'alt.sqlite3'
        self.fill(old, 'alt')
        path, rename = self.archive(old.read_bytes()), Path.rename

        def refuse_new(source, target):
            if '_restore_' in source.name and 'before' not in source.name:
                raise OSError('gesperrt')
            return rename(source, target)

        def bring_to_the_server(*_args, before_commit, **_options):
            before_commit()

        with mock.patch.object(restore_backup, 'restore_server_database', bring_to_the_server), \
                mock.patch.object(Path, 'rename', refuse_new), self.assertRaises(OSError):
            restore(path, None, self.media, None, stamp='T', log=lambda text: None)
        self.assertEqual([entry.name for entry in self.media.iterdir()], ['jetzt.txt'])

    def test_an_interrupted_backup_never_looks_finished(self):
        target = self.root / 'eeg_backup_auto_1.zip'
        with mock.patch.object(backup_data, '_fill', side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            backup_data.write_backup(target, self.db)
        self.assertEqual(list(self.root.glob('eeg_backup_auto_*')), [])
        self.assertTrue(backup_data.auto_backup_due(self.root, 1))
        old, running, version_one = (self.root / f'eeg_backup_{name}' for name in (
            f'old.zip{backup_data.PART_SUFFIX}', f'running.zip{backup_data.PART_SUFFIX}', 'old.zip.teil'))
        for part in (old, running, version_one):
            part.write_bytes(b'')
        for part in (old, version_one):
            os.utime(part, (0, 0))
        backup_data.write_backup(target, self.db)
        self.assertFalse(backup_data.auto_backup_due(self.root, 1))
        self.assertEqual((old.exists(), running.exists(), version_one.exists()), (False, True, False))
