import io
import json
import re
import zipfile
from unittest import mock

from django.db import IntegrityError
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (
    AuditLogEntry, EventGroupPageGroup, EventGroupPageGroupDevice, EventRole, EventStaffAssignment, EventSubjectAssignment, Registration,
    Role, Session, SubjectProfile,
)
from eeg_api.services.participants import enrolment, invitations
from eeg_api.services.studies.deletion import is_untouched
from eeg_api.tests.accounts.test_own_entries import OWN, SESSION_DATA, TwoPeopleFixture
from eeg_api.tests.fixture_files import csv_file
from eeg_api.tests.fixture_studies import TakeHomeFixture
from eeg_api.tests.fixtures import login, make_user

OF_THE_PERSON = ('/api/subjects/', '/api/subject-profile-infos/', '/api/metadata-instances/',
                 '/api/event-management/subject-assignments/?event={event}')
OF_THE_SESSION = (*(address for address in SESSION_DATA if address not in OF_THE_PERSON),
                  '/api/analysis/study/?event={event}', '/api/export/sessions/?layout=subject', '/api/sessions/550055/report/',
                  '/api/sessions/770077/report/', '/api/sessions/550055/blueprint/')
EXCHANGED = {'eigen-kennung': 'fremd-kennung', 'eigenkennung': 'fremdkennung', '660066': '880088'}
EXCHANGED |= {there: here for here, there in EXCHANGED.items()}


def with_exchanged_people(text):
    return re.sub('|'.join(EXCHANGED), lambda found: EXCHANGED[found[0]], text)


def in_any_order(value):
    if isinstance(value, dict):
        return {name: in_any_order(entry) for name, entry in value.items()}
    return sorted(json.dumps(in_any_order(entry), sort_keys=True) for entry in value) if isinstance(value, list) else value


def content_of(response, change=str):
    content = b''.join(response.streaming_content) if getattr(response, 'streaming', False) else response.content
    if content[:2] == b'PK':
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            return {change(name): sorted(change(archive.read(name).decode('latin-1')).splitlines()) for name in archive.namelist()}
    text = change(content.decode('utf-8-sig'))
    return in_any_order(json.loads(text)) if text[0] in '[{' else sorted(text.splitlines())


class ReassignmentFixture(TwoPeopleFixture):

    def assign(self, session, subject, client=None, swap=None, **body):
        session = Session.objects.get(pk=session.pk)
        return (client or self.client).post(f'/api/sessions/{session.pk}/reassign/', {
            'to': subject.pk, 'from': session.subject_id, 'swap': swap and swap.pk, **body}, format='json')

    def problem(self, session, subject, client=None):
        answer = (client or self.client).get(f'/api/sessions/{session.pk}/reassign/', {'to': subject.pk})
        return answer.data['problem'] if answer.status_code == 200 else answer.status_code

    def newcomer(self, identifier, group):
        person = SubjectProfile.objects.create(identifier=identifier)
        EventSubjectAssignment.objects.create(event=self.event, subject=person, group=group)
        return person

    def owners(self):
        return dict(Session.objects.values_list('pk', 'subject__identifier'))


class SwapTests(ReassignmentFixture, TestCase):

    def shown(self, addresses, **more):
        return {address: content_of(self.client.get(address.format(event=self.event.id)), **more) for address in addresses}

    def test_two_sessions_change_places_with_all_they_hold_and_back(self):
        self.foreign['recording'].delete()
        people, sessions = self.shown(OF_THE_PERSON), self.shown(OF_THE_SESSION)
        found = self.client.get('/api/sessions/550055/reassign/', {'to': 880088}).data
        self.assertEqual((found['problem'], found['group'], found['swap']['id'], found['links_end']), (None, None, 770077, False))

        self.assertEqual(self.assign(self.own['session'], self.foreign['subject'], swap=self.foreign['session']).status_code, 200)
        self.assertEqual(self.owners(), {550055: 'fremd-kennung', 770077: 'eigen-kennung'})
        self.assertEqual(self.shown(OF_THE_PERSON), people)
        for address, content in self.shown(OF_THE_SESSION, change=with_exchanged_people).items():
            with self.subTest(address):
                self.assertEqual(content, sessions[address])
        log = AuditLogEntry.objects.filter(action='session_reassigned').order_by('pk')
        self.assertEqual([(entry.user.username, entry.target_id, entry.details) for entry in log], [
            ('test-admin', '550055', {'from': 'eigen-kennung', 'to': 'fremd-kennung'}),
            ('test-admin', '770077', {'from': 'fremd-kennung', 'to': 'eigen-kennung'})])

        self.assertEqual(self.assign(self.own['session'], self.own['subject'], swap=self.foreign['session']).status_code, 200)
        self.assertEqual(self.shown(OF_THE_SESSION), sessions)


class MoveTests(ReassignmentFixture, TestCase):

    def setUp(self):
        super().setUp()
        self.session = self.own['session']
        EventGroupPageGroup.objects.filter(pk=self.phase_b_intro.pk).update(order=2)
        self.planned_there = EventGroupPageGroupDevice.objects.create(phase=self.phase_b_intro, device_from_pool=self.planned.device_from_pool)
        self.other = self.newcomer('P11', self.group_b)

    def state(self):
        session = Session.objects.get(pk=self.session.pk)
        report = self.client.get(f'/api/sessions/{session.pk}/report/').data
        blueprint = self.client.get(f'/api/sessions/{session.pk}/blueprint/').data
        return {'phase': session.phase_id, 'setup': session.device_instances.get().phase_config_id,
                'plan': [entry['plan_id'] for entry in session.snapshot['devices']],
                'pages': session.snapshot['pages'], 'status': self.client.get('/api/sessions/status/').data[str(session.pk)],
                'shown': [(entry['subject_identifier'], entry['event_group_name'], entry['phase_order']) for entry in (report, blueprint)]}

    def test_the_same_appointment_of_another_group_takes_the_session_with_its_devices(self):
        before = self.state()
        self.assertEqual((before['phase'], before['setup'], before['plan']), (self.phase_a_intro.pk, self.planned.pk, [self.planned.pk]))
        found = self.client.get(f'/api/sessions/{self.session.pk}/reassign/', {'to': self.other.pk}).data
        self.assertEqual((found['group'], found['order'], found['swap']), ('Standard', 2, None))
        self.assertEqual(self.assign(self.session, self.other).status_code, 200)
        self.assertEqual(self.state(), {
            **before, 'phase': self.phase_b_intro.pk, 'setup': self.planned_there.pk, 'plan': [self.planned_there.pk],
            'shown': [('P11', 'Standard', 2)] * 2})
        self.assertEqual(self.assign(self.session, self.own['subject']).status_code, 200)
        self.assertEqual(self.state(), before)

    def test_what_is_not_possible_has_a_reason(self):
        EventGroupPageGroup.objects.filter(event_group=self.group_b, page_group=self.intro).delete()
        role = Role.objects.create(name='Alle sehen', permissions={name: level for name, level in OWN.items() if name != 'subjects.own'})
        reader = make_user('ida', roles=[role])
        Session.objects.filter(pk=self.session.pk).update(created_by=reader)
        reader = login(reader)
        cases = {'no_group': self.newcomer('P12', None), 'no_appointment': self.other, 'same': self.own['subject'],
                 'no_right': self.foreign['subject']}
        for reason, person in cases.items():
            with self.subTest(reason):
                self.assertEqual(self.problem(self.session, person, reader), reason)
                self.assertEqual(self.assign(self.session, person, reader, swap=self.foreign['session']).status_code, 409)
        self.assertEqual(self.owners(), {550055: 'eigen-kennung', 770077: 'fremd-kennung'})
        self.assertEqual(self.assign(self.session, self.newcomer('P13', self.group_a), reader).status_code, 200)

    def test_only_who_may_edit_both_places_assigns(self):
        helper = make_user('hilfe', roles=[Role.objects.create(name='Probanden', permissions={'subjects': 'view'})])
        role = EventRole.objects.create(event=self.event, name='Hilfe', permissions={'sessions': 'edit'})
        EventStaffAssignment.objects.create(user=helper, role=role, event_group=self.group_a)
        neighbour, client = self.newcomer('P12', self.group_a), login(helper)
        self.assertEqual([self.assign(self.session, person, login(make_user(name, [key]))).status_code
                          for person, name, key in ((neighbour, 'otto2', 'analyst'), (self.other, 'nina', 'experimenter'))], [403, 200])
        self.assertIn(self.problem(self.session, neighbour, client), (403, 404))
        self.assertEqual(self.assign(self.session, self.own['subject']).status_code, 200)
        self.assertEqual(self.problem(self.session, self.other, client), 'no_right')
        self.assertEqual(self.assign(self.session, neighbour, client).status_code, 200)
        self.assertEqual(self.assign(self.session, self.foreign['subject'], login(self.eva), swap=self.foreign['session']).status_code, 403)

    def test_of_two_clicks_at_once_the_second_changes_nothing(self):
        neighbour = self.newcomer('P12', self.group_a)
        first = {'from': self.own['subject'].pk}
        self.assertEqual(self.assign(self.session, self.other, **first).status_code, 200)
        self.assertEqual(self.assign(self.session, neighbour, **first).status_code, 409)
        later = self.make_session(subject=self.own['subject'])
        answer = self.assign(self.session, self.own['subject'])
        self.assertEqual((answer.status_code, answer.data['error_code']), (409, 'REASSIGNMENT_OUTDATED'))
        self.assertEqual(self.owners(), {550055: 'P11', 770077: 'fremd-kennung', later.pk: 'eigen-kennung'})

    def test_nothing_is_kept_when_the_second_half_of_a_swap_fails(self):
        with mock.patch('eeg_api.services.sessions.reassignment.log_action', side_effect=[None, IntegrityError]):
            answer = self.assign(self.session, self.foreign['subject'], swap=self.foreign['session'])
        self.assertEqual((answer.status_code, self.owners()), (409, {550055: 'eigen-kennung', 770077: 'fremd-kennung'}))


class OpenWindowTests(ReassignmentFixture, TestCase):

    def test_a_window_that_still_shows_the_former_subject_saves_nothing(self):
        session, neighbour = self.own['session'], self.newcomer('P12', self.group_a)
        shown = self.client.get(f'/api/sessions/{session.pk}/blueprint/').data['subject_id']
        self.assertEqual(self.assign(session, neighbour).status_code, 200)

        def save(subject):
            header = {'X-Session-Subject': f'{session.pk}:{subject}', 'Accept-Language': 'de'}
            answers = {'group_id': self.form_group.id, 'component_id': self.block.id, 'values': [{'definition_id': self.note.id, 'value': 'neu'}]}
            return [self.client.post(address, body, format=kind, headers=header) for address, body, kind in (
                (f'/api/sessions/{session.pk}/save_metadata/', answers, 'json'),
                ('/api/recordings/', {'session': session.pk, 'recording_type': 'EEG', 'file': csv_file('a,b\n1,2\n')}, 'multipart'),
                ('/api/device-instances/', {'session': session.pk, 'phase_config': self.planned.id}, 'json'),
                (f'/api/sessions/{session.pk}/finish/', {}, 'json'))]

        refused = save(shown)
        self.assertEqual({(answer.status_code, answer.data['error_code'], answer.data['identifier']) for answer in refused},
                         {(409, 'SESSION_REASSIGNED', 'P12')})
        self.assertIn('gehört jetzt', refused[0].data['detail'])
        stored = session.device_instances.count(), session.recordings.count(), self.own['forms'][0].values.get().value
        self.assertEqual((*stored, Session.objects.get(pk=session.pk).finished_at), (1, 1, 'eigen-antwort', None))
        self.assertEqual([answer.status_code for answer in save(neighbour.pk)], [200, 201, 201, 200])

    def test_subject_mode_cannot_assign_its_session(self):
        client = login(self.otto)
        client.post('/api/auth/kiosk/start/', {'session': self.foreign['session'].pk}, format='json')
        self.assertEqual(self.problem(self.foreign['session'], self.own['subject'], client), 403)


class HandedOutTests(TakeHomeFixture, TestCase):

    def setUp(self):
        super().setUp()
        self.other = SubjectProfile.objects.create(identifier='S002')
        EventSubjectAssignment.objects.create(event=self.event, subject=self.other, group=self.group_a)

    def give(self, session, former, subject):
        url = f'/api/sessions/{session.pk}/reassign/'
        found = self.client.get(url, {'to': subject.pk}).data
        self.assertEqual(self.client.post(url, {'to': subject.pk, 'from': former.pk}, format='json').status_code, 200)
        return found['links_end']

    def test_a_link_of_the_former_subject_ends(self):
        session = Session.objects.get(pk=self.launch(self.group_a, self.intro).data['id'])
        link = enrolment.create(self.event, self.group_a, 7, [], 'Text')
        Registration.objects.create(enrolment=link, number=1, token_hash=enrolment._hash('telefon'), state='accepted',
                                    accepted_at=timezone.now(), subject=self.subject, session=session)
        code = invitations.issue(session, None).code
        self.assertTrue(enrolment.progress('telefon')['code'])
        self.assertTrue(self.give(session, self.subject, self.other))
        with self.assertRaises(invitations.InvitationError):
            invitations.redeem(code)
        invitations.issue(session, None)
        self.assertEqual(enrolment.progress('telefon'), {
            'state': 'accepted', 'number': 1, 'study': 'Test Study', 'code': None, 'identifier': 'S001'})
        self.assertEqual(self.client.get(f'/api/enrolments/?event={self.event.pk}').data['accepted'][0]['session'], None)

    def test_a_file_for_home_counts_only_for_the_subject_it_was_made_for(self):
        session, data = self.made()
        self.assertTrue(self.give(session, self.subject, self.other))
        self.assertIsNone(self.client.get(f'/api/sessions/{session.pk}/').data['take_home'])
        refused = self.read(self.answer(data), dry_run=0).data['rows'][0]
        self.assertEqual((refused['code'], self.stored(session)), ('other_subject', {}))
        self.assertTrue(is_untouched(Session.objects.get(pk=session.pk)))
        self.give(session, self.other, self.subject)
        self.assertEqual(self.read(self.answer(data), dry_run=0).data['rows'][0]['status'], 'ok')
        self.assertEqual(self.stored(session)['Alter'], '31')

        self.assertFalse(self.give(session, self.subject, self.other))
        self.assertTrue(self.client.get(f'/api/sessions/{session.pk}/').data['take_home']['imported_at'])
        self.make(subject=self.other)
        self.assertEqual(self.read(self.answer(data), dry_run=0).data['rows'][0]['code'], 'key_wrong')
