from datetime import timedelta
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from eeg_api.models import (
    AuditLogEntry, Enrolment, EventGroupPageGroup, EventRole, EventStaffAssignment, EventSubjectAssignment, Page,
    Registration, Role, Session, SubjectProfile)
from eeg_api.services import enrolment
from .test_auth import login, make_user
from .test_iteration6 import SubjectAccountTests as SubjectFixture

LINKS, PEOPLE = '/api/enrolments/', '/api/registrations/'
JOIN, ENROL, STATUS = '/api/auth/join/', '/api/auth/enrol/', '/api/auth/enrol/status/'
TEXT = 'Ich nehme freiwillig teil.\nIch kann jederzeit aufhören.'


class EnrolmentFixture(SubjectFixture):

    def setUp(self):
        super().setUp()
        self.lead = login(make_user('leitung', ['study_lead']))

    def link(self, client=None, expected=201, **extra):
        answer = (client or self.lead).post(LINKS, {
            'event': self.event.pk, 'group': self.group_a.pk, 'consent_text': TEXT, **extra}, format='json')
        self.assertEqual(answer.status_code, expected, answer.data)
        return answer.data['links'][0] if expected == 201 else answer

    def enrol(self, link, expected=201, consent=True, **details):
        phone = APIClient()
        answer = phone.post(ENROL, {'code': link['code'], 'consent': consent, **details}, format='json')
        self.assertEqual(answer.status_code, expected, answer.data)
        return phone, answer.data

    def handle(self, action, *ids, client=None, expected=200, **extra):
        answer = (client or self.lead).post(PEOPLE, {'action': action, 'ids': list(ids), **extra}, format='json')
        self.assertEqual(answer.status_code, expected, answer.data)
        return answer.data

    def state(self, phone, token):
        return phone.post(STATUS, {'token': token}, format='json').data

    def overview(self, client=None):
        answer = (client or self.lead).get(LINKS, {'event': self.event.pk})
        self.assertEqual(answer.status_code, 200, answer.data)
        return answer.data


for _name in [name for name in dir(SubjectFixture) if name.startswith('test_')]:
    setattr(EnrolmentFixture, _name, None)


class EnrolmentTests(EnrolmentFixture):

    def test_from_the_code_on_the_wall_to_the_own_questionnaire(self):
        link = self.link(fields=['lastname', 'firstname'])
        self.assertEqual(link['fields'], ['firstname', 'lastname'])
        phone = APIClient()
        seen = phone.post(JOIN, {'code': link['code'].lower()}, format='json')
        self.assertEqual(seen.data, {'enrolment': {
            'study': self.event.name, 'fields': ['firstname', 'lastname'], 'consent_text': TEXT}})
        self.assertFalse(phone.get('/api/auth/state/').data['authenticated'])

        phone, mine = self.enrol(link, firstname=' Anna  Maria ', lastname='Müller')
        self.assertEqual(mine['number'], 1)
        self.assertEqual(self.state(phone, mine['token'])['state'], 'waiting')
        self.assertEqual(SubjectProfile.objects.filter(lastname='Müller').count(), 0)

        waiting = self.overview()['waiting']
        self.assertEqual([(row['number'], row['firstname'], row['lastname']) for row in waiting], [(1, 'Anna Maria', 'Müller')])
        after = self.handle('accept', waiting[0]['id'], identifier='P-100')
        self.assertEqual(after['waiting'], [])
        self.assertEqual([row['identifier'] for row in after['accepted']], ['P-100'])
        self.assertEqual(after['next_identifier'], 'P-101')

        subject = SubjectProfile.objects.get(identifier='P-100')
        self.assertEqual((subject.firstname, subject.lastname, subject.created_by.username), ('Anna Maria', 'Müller', 'leitung'))
        self.assertTrue(EventSubjectAssignment.objects.filter(
            event=self.event, subject=subject, group=self.group_a).exists())
        row = Registration.objects.get()
        self.assertEqual((row.firstname, row.lastname, row.subject), ('', '', subject))

        ready = self.state(phone, mine['token'])
        self.assertEqual((ready['state'], ready['identifier']), ('accepted', 'P-100'))
        joined = phone.post(JOIN, {'code': ready['code']}, format='json')
        self.assertEqual(joined.data['invitation']['session'], row.session_id)
        self.assertEqual(self.answer(phone, row.session_id, self.subject_comp).status_code, 200)

        actions = list(AuditLogEntry.objects.order_by('pk').values_list('action', flat=True))
        for name in ('enrolment_created', 'registration_received', 'registration_accepted'):
            self.assertIn(name, actions)
        self.assertNotIn('Müller', ' '.join(str(entry.details) + entry.target_label for entry in AuditLogEntry.objects.all()))

    def test_no_place_without_consent_and_valid_details(self):
        link = self.link(fields=['firstname', 'birthday', 'gender'])
        good = {'firstname': 'Anna', 'birthday': '2000-02-29', 'gender': 'F'}
        for wrong, field in (({'consent': False}, 'consent'), ({'consent': 'ja'}, 'consent'), ({'firstname': '  '}, 'firstname'),
                             ({'birthday': ''}, 'birthday'), ({'birthday': '2001-02-29'}, 'birthday'),
                             ({'birthday': (timezone.localdate() + timedelta(days=1)).isoformat()}, 'birthday'),
                             ({'birthday': '1800-01-01'}, 'birthday')):
            _phone, answer = self.enrol(link, expected=400, **{**good, **wrong})
            self.assertEqual(list(set(answer) - {'error_code', 'code'}), [field], wrong)
        self.assertEqual(Registration.objects.count(), 0)
        self.enrol(link, **{**good, 'gender': 'X', 'lastname': 'Nicht gefragt'})
        row = Registration.objects.get()
        self.assertEqual((row.firstname, row.gender, row.lastname, row.birthday.isoformat()), ('Anna', '', '', '2000-02-29'))

    def test_without_details_only_the_number_tells_people_apart(self):
        link = self.link()
        first, second = self.enrol(link)[1], self.enrol(link)[1]
        self.assertEqual((first['number'], second['number']), (1, 2))
        ids = [row['id'] for row in self.overview()['waiting']]
        self.handle('decline', ids[0])
        self.assertEqual(self.enrol(link)[1]['number'], 3)
        self.assertEqual(self.state(APIClient(), first['token']), {'state': 'gone'})
        self.assertEqual(self.state(APIClient(), 'unsinn'), {'state': 'gone'})
        self.assertEqual(self.state(APIClient(), ''), {'state': 'gone'})

    def test_several_at_once_get_following_identifiers(self):
        SubjectProfile.objects.filter(pk=self.subject.pk).update(identifier='VP07')
        link = self.link()
        for _n in range(3):
            self.enrol(link)
        data = self.overview()
        self.assertEqual(data['next_identifier'], 'VP08')
        ids = [row['id'] for row in data['waiting']]
        self.handle('accept', *ids, expected=400, identifier='X')
        self.assertEqual(Registration.objects.filter(state='waiting').count(), 3)
        after = self.handle('accept', *ids)
        self.assertEqual({row['number']: row['identifier'] for row in after['accepted']}, {1: 'VP08', 2: 'VP09', 3: 'VP10'})
        self.assertEqual(Session.objects.filter(subject__identifier__in=['VP08', 'VP09', 'VP10']).count(), 3)
        for _n in range(2):
            self.enrol(link)
        after = self.handle('accept', *[row['id'] for row in self.overview()['waiting']], identifier='Gruppe2-098')
        self.assertEqual([row['identifier'] for row in after['accepted'][:2]], ['Gruppe2-099', 'Gruppe2-098'])

    def test_taken_identifier_changes_nothing(self):
        phone, mine = self.enrol(self.link())
        row = self.overview()['waiting'][0]
        self.handle('accept', row['id'], identifier=self.subject.identifier.lower(), expected=400)
        self.assertEqual(self.state(phone, mine['token'])['state'], 'waiting')
        self.handle('accept', row['id'])
        self.handle('accept', row['id'], expected=400)
        self.assertEqual(Registration.objects.get().subject.registrations.count(), 1)

    def test_team_chooses_the_group_when_the_link_names_none(self):
        link = self.link(group=None)
        ids = [self.enrol(link) and self.overview()['waiting'][-1]['id'] for _n in range(2)]
        self.handle('accept', ids[0], group=self.group_a.pk)
        self.handle('accept', ids[1], group=None)
        rows = list(Registration.objects.order_by('number'))
        self.assertIsNotNone(rows[0].session)
        self.assertIsNone(rows[1].session)
        self.assertEqual([EventSubjectAssignment.objects.get(subject=row.subject).group for row in rows], [self.group_a, None])

    def test_first_appointment_without_a_page_for_the_subject(self):
        Page.objects.filter(name='For the subject').update(scope='ADMIN')
        Page.objects.exclude(scope='ADMIN').update(scope='ADMIN')
        phone, mine = self.enrol(self.link())
        self.handle('accept', self.overview()['waiting'][0]['id'])
        self.assertIsNone(Registration.objects.get().session)
        self.assertEqual(Session.objects.count(), 0)
        answer = self.state(phone, mine['token'])
        self.assertEqual((answer['state'], answer['code']), ('accepted', None))

    def test_study_without_appointments(self):
        EventGroupPageGroup.objects.filter(event_group=self.group_a).delete()
        self.enrol(self.link())
        self.handle('accept', self.overview()['waiting'][0]['id'])
        self.assertIsNone(Registration.objects.get().session)

    def test_ended_link_lets_nobody_in_but_keeps_the_waiting(self):
        link = self.link()
        phone, mine = self.enrol(link)
        self.assertEqual(self.lead.post(f"{LINKS}{link['id']}/end/").status_code, 200)
        self.assertEqual(self.lead.post(f"{LINKS}{link['id']}/end/").status_code, 400)
        self.enrol(link, expected=403)
        self.assertEqual(APIClient().post(JOIN, {'code': link['code']}, format='json').data['error_code'], 'INVITATION_ENDED')
        self.handle('accept', self.overview()['waiting'][0]['id'])
        self.assertTrue(self.state(phone, mine['token'])['code'])

    def test_full_waiting_room(self):
        link = self.link()
        with mock.patch.object(enrolment, 'MAX_WAITING', 1):
            self.enrol(link)
            self.assertEqual(self.enrol(link, expected=403)[1]['error_code'], 'ENROLMENT_FULL')
        self.assertEqual(self.enrol(link)[1]['number'], 2)

    def test_waiting_people_are_forgotten_after_the_link_ended(self):
        link = self.link(fields=['lastname'])
        self.enrol(link, lastname='Bleibt')
        self.handle('accept', self.overview()['waiting'][0]['id'])
        self.enrol(link, lastname='Vergessen')
        for days, left in ((29, 2), (31, 1)):
            Enrolment.objects.update(valid_until=timezone.now() - timedelta(days=days))
            call_command('cleanup_logs', verbosity=0)
            self.assertEqual(Registration.objects.count(), left, days)
        self.assertTrue(SubjectProfile.objects.filter(lastname='Bleibt').exists())

    def test_what_a_link_needs(self):
        for wrong in ({'consent_text': '  '}, {'days': 0}, {'days': 'x'}, {'fields': ['email']}, {'fields': 'firstname'},
                      {'group': 999999}):
            self.link(expected=400, **wrong)
        self.assertEqual(Enrolment.objects.count(), 0)


class EnrolmentRightsTests(EnrolmentFixture):

    def test_experimenter_accepts_but_does_not_write_the_consent(self):
        link = self.link()
        helper = login(make_user('hilfe', ['experimenter']))
        self.link(client=helper, expected=403)
        self.assertEqual(helper.post(f"{LINKS}{link['id']}/end/").status_code, 403)
        self.enrol(link)
        row = self.overview(helper)['waiting'][0]
        self.handle('accept', row['id'], client=helper)
        analyst = login(make_user('auswertung', ['analyst']))
        self.enrol(link)
        row = self.overview(analyst)['waiting'][0]
        for action in ('accept', 'decline'):
            self.handle(action, row['id'], client=analyst, expected=403)

    def test_names_need_the_right_to_see_personal_data(self):
        link = self.link(fields=['firstname', 'lastname', 'birthday'])
        self.enrol(link, firstname='Anna', lastname='Müller', birthday='1999-01-02')
        analyst = login(make_user('auswertung', ['analyst']))
        data = self.overview(analyst)
        self.assertTrue(data['names_hidden'])
        self.assertNotIn('Müller', str(data))
        self.assertNotIn('1999', str(data['waiting']))

    def test_a_role_in_the_study_is_enough_and_only_there(self):
        role = Role.objects.create(name='Nur lesen', permissions={'studies': 'view'})
        user = make_user('lokal', [])
        user.profile.roles.add(role)
        study_role = EventRole.objects.create(event=self.event, name='Leitung', permissions={'studies': 'edit', 'sessions': 'edit'})
        task = EventStaffAssignment.objects.create(role=study_role, user=user, event_group=self.group_b)
        client = login(user)
        self.link(client=client, expected=403)
        self.link(client=client, group=None, expected=403)
        link = self.link(client=client, group=self.group_b.pk)
        self.enrol(link)
        row = self.overview(client)['waiting'][0]
        self.handle('accept', row['id'], client=client, group=self.group_a.pk, expected=403)
        self.handle('accept', row['id'], client=client)
        task.delete()
        self.link(client=client, group=self.group_b.pk, expected=403)

    @override_settings(EEG_PARTICIPANT_PORT=8002)
    def test_entrance_for_participants_lets_people_enrol(self):
        link = self.link()
        with mock.patch('eeg_api.network.at_entrance', return_value=True):
            self.enrol(link)
            self.assertEqual(self.lead.get(LINKS, {'event': self.event.pk}).status_code, 403)

    def test_list_on_the_start_page_counts_the_waiting(self):
        link = self.link()
        self.enrol(link)
        rows = {row['id']: row['waiting'] for row in self.lead.get('/api/events/mine/').data['studies']}
        self.assertEqual(rows[self.event.pk], 1)
        self.handle('decline', self.overview()['waiting'][0]['id'])
        rows = {row['id']: row['waiting'] for row in self.lead.get('/api/events/mine/').data['studies']}
        self.assertEqual(rows[self.event.pk], 0)
