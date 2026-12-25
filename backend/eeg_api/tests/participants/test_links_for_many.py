import json
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone

from eeg_api.models import (
    AuditLogEntry, Component, ComponentType, EventRole, EventStaffAssignment, EventSubjectAssignment, Invitation,
    MetaDataValue, Page, PageComponent, Session, SubjectProfile, SystemSettings,
)
from eeg_api.services.participants import invitations
from eeg_api.services.sessions.session_service import form_instance
from eeg_api.tests.fixture_studies import TakeHomeFixture
from eeg_api.tests.fixtures import login, make_user


@override_settings(EEG_LAN_ADDRESSES=['192.168.10.5'], EEG_PUBLIC_URL='', EEG_SERVER=False, EEG_PARTICIPANT_OPEN=False, EEG_APP_PORT=8000)
class LinkTests(TakeHomeFixture, TestCase):

    def setUp(self):
        super().setUp()
        self.other = SubjectProfile.objects.create(identifier='S002')
        EventSubjectAssignment.objects.create(event=self.event, subject=self.other, group=self.group_a)

    def ask(self, *subjects, client=None, phase=None, **extra):
        items = [{'subject': subject.id, 'phase': (phase or self.phase_a_intro).id} for subject in subjects]
        return (client or self.client).post('/api/take-home/links/', {'items': items, **extra}, format='json')

    def test_each_subject_gets_a_link_and_the_log_only_a_number(self):
        answer = self.ask(self.subject, self.other, days=30)
        self.assertEqual(answer.status_code, 200, answer.data)
        rows = answer.data['rows']
        self.assertEqual([(row['identifier'], row['kept'], row['appointment']) for row in rows], [('S001', False, 1), ('S002', False, 1)])
        self.assertEqual(len({row['code'] for row in rows}), 2)
        for row in rows:
            self.assertEqual(row['addresses'], [f"http://192.168.10.5:8000/join/{row['code']}"])
            self.assertEqual(Invitation.objects.get(session=row['session']).session.subject.identifier, row['identifier'])
        self.assertTrue(answer.data['lab_network'])
        entry = AuditLogEntry.objects.get(action='invitation_created')
        self.assertEqual((entry.target_label, entry.details), ('Links (2)', {'entries': 2, 'days': 30}))

    def test_a_link_that_still_works_keeps_its_code_and_only_gets_longer(self):
        session = self.make_session()
        old = invitations.issue(session, None, 20)
        code, until = old.code, old.valid_until
        kept = self.ask(self.subject, days=7).data['rows'][0]
        self.assertEqual((kept['kept'], kept['code']), (True, invitations.shown(code)))
        self.assertEqual(Invitation.objects.get().valid_until, until)
        self.ask(self.subject, days=60)
        self.assertGreater(Invitation.objects.get().valid_until, until + timedelta(days=30))
        Invitation.objects.update(valid_until=timezone.now() - timedelta(minutes=1))
        renewed = self.ask(self.subject).data['rows'][0]
        self.assertFalse(renewed['kept'])
        self.assertNotEqual(renewed['code'], invitations.shown(code))

    def test_who_is_done_or_has_nothing_to_fill_in_is_left_out(self):
        invitations.issue(self.make_session(), None)
        self.client.post('/api/take-home/files/', {'items': [{'subject': self.subject.id, 'phase': self.phase_a_intro.id}]}, format='json')
        session = Session.objects.get(subject=self.subject)
        raw = json.dumps(self.answer({'session': session.id, 'key': session.take_home['key'], 'identifier': 'S001',
                                                    'study': '', 'appointment': 1})).encode()
        self.client.post('/api/take-home/answers/', {'files': [SimpleUploadedFile('a.json', raw)], 'dry_run': '0'}, format='multipart')
        answer = self.ask(self.subject, self.other).data
        self.assertEqual(answer['left_out'], [{'identifier': 'S001', 'reason': 'done'}])
        self.assertEqual([row['identifier'] for row in answer['rows']], ['S002'])
        empty = self.ask(self.other, phase=self.phase_a_rec).data
        self.assertEqual((empty['rows'], empty['left_out']), ([], [{'identifier': 'S002', 'reason': 'empty'}]))
        self.assertFalse(Session.objects.filter(subject=self.other, phase=self.phase_a_rec).exists())

    def test_the_overview_shows_the_state_of_a_link(self):
        self.ask(self.subject)
        rows = {row['identifier']: row for row in self.client.get('/api/take-home/overview/', {'event': self.event.id}).data['rows']
                if row['phase'] == self.phase_a_intro.id}
        self.assertEqual({key: rows['S001']['link'][key] for key in ('ended', 'done', 'opened_at')}, {'ended': False, 'done': False, 'opened_at': None})
        self.assertIsNone(rows['S002']['link'])

    def test_who_answered_everything_in_the_lab_is_not_waited_for(self):
        upload, _ = ComponentType.objects.get_or_create(identifier='RECORDING_UPLOAD', defaults={'name': 'Upload'})
        PageComponent.objects.create(page=Page.objects.get(name='Im Labor'), order=2,
                                     component=Component.objects.create(name='EEG', component_type=upload, parameter={}))
        session, _data = self.made()
        self.make(subject=self.other)
        instance = form_instance(session, self.form, self.questions.id, create=True)
        MetaDataValue.objects.create(instance=instance, definition=self.age, value='31')

        def filled():
            rows = self.client.get('/api/take-home/overview/', {'event': self.event.id}).data['rows']
            return {row['identifier']: (row['state'], row['filled']) for row in rows if row['phase'] == self.phase_a_intro.id}

        self.assertEqual(filled(), {'S001': ('started', False), 'S002': ('empty', False)})
        MetaDataValue.objects.create(instance=instance, definition=self.mood, value='5')
        self.assertEqual(filled(), {'S001': ('started', True), 'S002': ('empty', False)})

    def test_no_link_without_a_way_to_this_computer_or_the_right(self):
        with override_settings(EEG_LAN_ADDRESSES=[]):
            self.assertEqual(self.ask(self.subject).data['code'], 'not_reachable')
        self.assertEqual(self.ask(self.subject, days=91).data['code'], 'days_invalid')
        user = make_user('gina', ['analyst'])
        self.assertEqual(self.ask(self.subject, client=login(user)).status_code, 403)
        role = EventRole.objects.create(event=self.event, name='Führt A durch', permissions={'sessions': 'edit'})
        EventStaffAssignment.objects.create(user=user, role=role, event_group=self.group_b)
        refused = self.ask(self.subject, client=login(user))
        self.assertEqual((refused.status_code, Session.objects.count(), Invitation.objects.count()), (403, 0, 0))

    def test_a_public_address_is_not_called_lab_network(self):
        system = SystemSettings.load()
        system.invitation_address = 'https://studie.example.org'
        system.save()
        answer = self.ask(self.subject).data
        self.assertFalse(answer['lab_network'])
        self.assertFalse(self.client.get('/api/take-home/overview/', {'event': self.event.id}).data['links_lab_only'])
        self.assertTrue(answer['rows'][0]['addresses'][0].startswith('https://studie.example.org/join/'))
