import os
import tempfile
from datetime import datetime, timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from eeg_api.models import (
    Component, ComponentType, EventRole, EventStaffAssignment, Page, PageComponent, PageGroupPage, Recording, Session,
    SubjectProfile,
)
from eeg_api.services.signals.recording_match import RecordingMatcher, day_of
from eeg_api.services.signals.xdf_writer import demo_recording
from eeg_api.tests.fixture_files import write
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin, logged_in_client, login, make_user

ROWS = '\r\n'.join(['Time,EEG 1,EEG 2,HR', *[f'{index / 250:.4f},{index % 7},{index % 5},70' for index in range(600)]]).encode()
PULSE = '\n'.join(['timestamp;Heart Rate', *[f'{index};{70 + index % 4}' for index in range(50)]]).encode()


class MatchFixture(TempMediaMixin, StudyFixtureMixin):

    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.incoming = folder.name
        override = override_settings(EEG_LSL_INCOMING_DIR=self.incoming)
        override.enable()
        self.addCleanup(override.disable)
        self.names = {name: SubjectProfile.objects.create(identifier=name) for name in ('VP1', 'VP12', 'P-001')}
        self.day = timezone.make_aware(datetime(2026, 3, 2, 9, 0))
        self.first = self.session_of('VP1', self.phase_a_intro, 0)
        self.second = self.session_of('VP1', self.phase_a_rec, 7)
        self.third = self.session_of('VP12', self.phase_a_intro, 0)

    def session_of(self, name, phase, days):
        return Session.objects.create(subject=self.names[name], phase=phase, start_datetime=self.day + timedelta(days=days))


class MatchTests(MatchFixture, TestCase):

    def match(self, name, day=None, user=None):
        user = user or logged_in_client().handler._force_user
        return RecordingMatcher(user).match(name, day_of(day))

    def test_identifier_and_appointment_or_day_name_exactly_one_session(self):
        cases = [
            ('VP1_Intro.csv', None, self.first), ('vp1-recording a.bdf', None, self.second), ('VP12_intro.xdf', None, self.third),
            ('VP1_Termin2.edf', None, self.second), ('VP1_T1.csv', None, self.first), ('VP1.csv', '2026-03-09', self.second),
            ('VP1.csv', '2026-03-02T09:30:00+01:00', self.first), (f'VP1_session{self.second.id}_20260302-101500.xdf', '2026-03-02', self.second),
        ]
        for name, day, expected in cases:
            self.assertEqual(self.match(name, day)['session'], expected.id, name)

    def test_anything_unclear_stays_open(self):
        cases = [('VP1.csv', None), ('VP1.csv', '2026-03-05'), ('VP1_VP12_Intro.csv', None), ('VP2_Intro.csv', None),
                 ('Intro.csv', '2026-03-02'), ('VP1_Recording B.csv', '2026-03-02'), ('VP1_Termin5.csv', '2026-03-02'),
                 (f'VP1_session{self.third.id}_20260302-101500.xdf', '2026-03-02'), ('', None)]
        for name, day in cases:
            self.assertIsNone(self.match(name, day)['session'], name)

    def test_only_whole_identifiers_are_named(self):
        self.assertEqual(self.match('VP12_Intro.csv')['named'], ['VP12'])
        for name in ('xVP1_Intro.csv', 'VP123_Intro.csv'):
            self.assertEqual(self.match(name)['named'], [], name)
        self.assertEqual(self.match('P001_x.csv')['named'], ['P-001'])
        for identifier in ('7', '15'):
            SubjectProfile.objects.create(identifier=identifier)
        self.assertEqual(self.match('Aufnahme 7 vom 15.03.csv')['named'], [])

    def test_a_session_without_the_right_to_change_it_is_not_offered(self):
        user = make_user('gina', ['analyst'])
        self.assertIsNone(self.match('VP1_Intro.csv', user=user)['session'])
        role = EventRole.objects.create(event=self.event, name='Führt B durch', permissions={'sessions': 'edit'})
        EventStaffAssignment.objects.create(user=user, role=role, event_group=self.group_b)
        self.assertIsNone(self.match('VP1_Intro.csv', user=user)['session'])
        self.assertEqual(login(make_user('ana', ['analyst'])).post('/api/lsl/match/', {'files': [{'name': 'x'}]}, format='json').status_code, 403)

    def test_the_folder_lists_all_kinds_with_their_session(self):
        header = bytearray(b' ' * 256)
        header[168:176] = b'09.03.26'
        for name, content in (('VP1_Intro.xdf', demo_recording(seconds=2)), ('VP12.csv', ROWS), ('VP1.bdf', bytes(header)), ('Notiz.txt', b'x')):
            write(self.incoming, name, content)
        files = {entry['name']: entry for entry in self.client.get('/api/lsl/incoming/').data['files']}
        self.assertEqual({name: entry['match']['session'] for name, entry in files.items()},
                         {'VP1_Intro.xdf': self.first.id, 'VP12.csv': None, 'VP1.bdf': self.second.id})
        self.assertEqual((files['VP12.csv']['match']['named'], files['VP1.bdf']['kind']), (['VP12'], 'BDF'))

    def test_an_empty_folder_does_not_load_the_sessions(self):
        with CaptureQueriesContext(connection) as queries:
            self.assertEqual(self.client.get('/api/lsl/incoming/').data['files'], [])
        self.assertEqual([entry['sql'] for entry in queries if 'FROM "Session"' in entry['sql']], [])

    def test_files_of_another_folder_are_matched_by_name_and_day(self):
        answer = self.client.post('/api/lsl/match/', {'files': [{'name': 'VP1.csv', 'day': '2026-03-09'}, {'name': 'VP12_Intro.csv'}, 'x']},
                                  format='json').data['files']
        self.assertEqual([entry['session'] for entry in answer], [self.second.id, self.third.id])


class ImportKindTests(MatchFixture, TestCase):

    def place(self):
        kind, _ = ComponentType.objects.get_or_create(identifier='RECORDING_UPLOAD', defaults={'name': 'Upload'})
        component = Component.objects.create(name='EEG-Datei', component_type=kind, parameter={})
        page = Page.objects.create(name='Dateien', scope='ALL')
        PageComponent.objects.create(page=page, component=component, order=1)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=1)
        return component

    def test_a_table_lands_in_the_free_place_as_eeg_and_leaves_the_folder(self):
        component = self.place()
        write(self.incoming, 'VP1_Intro.csv', ROWS)
        answer = self.client.post('/api/lsl/import/', {'session': self.first.id, 'file': 'VP1_Intro.csv'}, format='json')
        self.assertEqual(answer.status_code, 201, answer.data)
        recording = Recording.objects.get()
        self.assertEqual((recording.recording_type, recording.component_id, recording.slot_label), ('EEG', component.id, 'EEG-Datei'))
        self.assertEqual(recording.metadata['streams'][0]['type'], 'EEG')
        self.assertFalse(os.path.exists(os.path.join(self.incoming, 'VP1_Intro.csv')))
        self.assertTrue(os.path.exists(os.path.join(self.incoming, 'imported', 'VP1_Intro.csv')))

    def test_a_file_from_the_browser_is_checked_and_named_like_the_original(self):
        component = self.place()
        for name, content, kind in (('VP12_Intro.csv', PULSE, 'HEART_RATE'), ('VP12 Zweite.xdf', demo_recording(seconds=2), 'LSL')):
            answer = self.client.post('/api/lsl/import/', {'session': self.third.id, 'upload': SimpleUploadedFile(name, content)}, format='multipart')
            self.assertEqual(answer.status_code, 201, answer.data)
            recording = Recording.objects.get(pk=answer.data['recording']['id'])
            self.assertEqual(recording.recording_type, kind)
            self.assertIn(name.split('.')[0].split(' ')[0], recording.file.name)
            self.assertTrue(os.path.exists(recording.file.path))
        self.assertEqual(Recording.objects.exclude(component=None).get().component_id, component.id)

    def test_a_file_that_is_no_recording_is_refused_and_stays(self):
        for name, content, code in (('Liste.csv', b'identifier;gender\nS1;F\n', 'NOT_SIGNAL'), ('kaputt.bdf', b'x' * 300, 'NOT_SIGNAL'),
                                    ('kaputt.xdf', b'x', 'NOT_XDF')):
            write(self.incoming, name, content)
            refused = self.client.post('/api/lsl/import/', {'session': self.first.id, 'file': name}, format='json')
            self.assertEqual((refused.status_code, refused.data['error_code']), (400, code), name)
            self.assertTrue(os.path.exists(os.path.join(self.incoming, name)))
        upload = self.client.post('/api/lsl/import/', {'session': self.first.id, 'upload': SimpleUploadedFile('Bild.png', b'x')}, format='multipart')
        self.assertEqual((upload.status_code, Recording.objects.count()), (400, 0))
