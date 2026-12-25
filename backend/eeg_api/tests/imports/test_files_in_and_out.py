import csv
import io
import os
import tempfile
import zipfile

from django.test import TestCase, override_settings

from eeg_api.models import (
    Component, ComponentType, Page, PageComponent, PageGroupPage, Recording, Session, SubjectProfile,
)
from eeg_api.services.signals.xdf_writer import demo_recording
from eeg_api.tests.fixture_files import write
from eeg_api.tests.fixture_studies import ImportFixture, TakeHomeFixture
from eeg_api.tests.fixtures import StudyFixtureMixin


class ExportOfAListTests(StudyFixtureMixin, TestCase):

    def exported(self, **params):
        response = self.client.get('/api/export/sessions/', {'layout': 'wide', 'delimiter': 'comma', **params})
        text = response.content.decode('utf-8-sig')
        return [int(row['session_id']) for row in csv.DictReader(io.StringIO(text))]

    def test_only_the_listed_sessions_are_exported(self):
        sessions = [self.make_session(phase=phase) for phase in (self.phase_a_intro, self.phase_b_intro, self.phase_a_rec)]
        wanted = [sessions[0].id, sessions[2].id]
        self.assertEqual(sorted(self.exported(sessions=','.join(map(str, wanted)))), sorted(wanted))
        preview = self.client.get('/api/export/sessions/', {'preview': 1, 'sessions': wanted[0]}).data
        self.assertEqual(preview['sessions'], 1)
        self.assertEqual(len(self.exported()), 3)

    def test_a_list_and_a_filter_both_count(self):
        first, second = self.make_session(phase=self.phase_a_intro), self.make_session(phase=self.phase_b_intro)
        chosen = f'{first.id},{second.id}'
        self.assertEqual(self.exported(sessions=chosen, group=self.group_b.id), [second.id])

    def test_a_list_of_nothing_known_exports_nothing(self):
        self.make_session()
        self.assertEqual(self.exported(sessions='999999'), [])


class AnswerImportMessageTests(ImportFixture, TestCase):

    def test_a_table_without_a_known_question_is_refused(self):
        response = self.post('answers', f'session_id;Alter in Jahren\n{self.session.id};31\n')
        self.assertEqual((response.status_code, response.data['code']), (400, 'no_answer_column'))

    def test_a_table_with_only_notes_or_only_wrong_rows_is_read(self):
        notes = self.post('answers', f'session_id;notes;Fremd\n{self.session.id};Fenster offen;1\n', dry_run=0)
        self.assertEqual(notes.status_code, 200, notes.data)
        self.assertEqual(Session.objects.get(pk=self.session.id).notes, 'Fenster offen')
        wrong = self.post('answers', 'session_id;Fremd\n999999;1\n')
        self.assertEqual((wrong.status_code, wrong.data['summary']['error']), (200, 1))

    def test_a_wrong_value_is_explained_in_the_language_of_the_app(self):
        text = f'session_id;Fragebogen - Alter\n{self.session.id};alt\n'
        for language, words in (('de', 'erwartet eine'), ('en', 'expects a')):
            row = self.post('answers', text, client=self.speaking(language)).data['rows'][0]
            self.assertIn(words, row['errors'][0]['params']['message'], language)

    def speaking(self, language):
        self.client.credentials(HTTP_ACCEPT_LANGUAGE=language)
        return self.client


class NewestAnswerTests(TakeHomeFixture, TestCase):

    def two(self, **later):
        session, data = self.made()
        old = self.answer(data, Alter='31')
        new = {**self.answer(data, Alter='32', **later), 'filled_at': '2026-11-18T08:00:00.000Z'}
        return session, old, new

    def test_the_newer_of_two_answers_counts_whatever_the_order(self):
        session, old, new = self.two()
        for files, places in (((old, new), ['skipped', 'ok']), ((new, old), ['ok', 'skipped'])):
            check = self.read(*files).data
            self.assertEqual([row['status'] for row in check['rows']], places)
            self.assertEqual({row['code'] for row in check['rows']}, {'', 'older'})
            self.assertEqual((check['summary']['save'], check['summary']['skipped'], check['summary']['error']), (3, 1, 0))
        self.read(old, new, dry_run=0)
        self.assertEqual(self.stored(session)['Alter'], '32')
        session.refresh_from_db()
        self.assertEqual(session.take_home['answered_at'], '2026-11-18T08:00:00+00:00')

    def test_the_same_file_twice_counts_once(self):
        _session, old, _new = self.two()
        rows = self.read(old, old).data['rows']
        self.assertEqual([(row['status'], row['code']) for row in rows], [('ok', ''), ('skipped', 'twice')])

    def test_a_newer_file_with_problems_does_not_push_out_a_good_one(self):
        _session, old, new = self.two(Stimmung='')
        rows = self.read(old, new).data['rows']
        self.assertEqual([(row['status'], row['code']) for row in rows], [('ok', ''), ('error', 'answers_missing')])

    def test_the_time_of_the_answer_stays_when_nothing_is_saved(self):
        session, old, new = self.two()
        self.read(old, dry_run=0)
        self.read({**new, 'answers': old['answers']}, dry_run=0)
        session.refresh_from_db()
        self.assertEqual(session.take_home['answered_at'], '2026-11-17T09:30:00+00:00')


class RecordingPlaceTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        folders = [tempfile.TemporaryDirectory() for _ in range(2)]
        for folder in folders:
            self.addCleanup(folder.cleanup)
        self.incoming, media = folders[0].name, folders[1].name
        override = override_settings(EEG_LSL_INCOMING_DIR=self.incoming, MEDIA_ROOT=media)
        override.enable()
        self.addCleanup(override.disable)

    def places(self, number):
        upload, _ = ComponentType.objects.get_or_create(identifier='RECORDING_UPLOAD', defaults={'name': 'Upload'})
        page = Page.objects.create(name='Dateien', scope='ALL')
        found = []
        for order in range(1, number + 1):
            component = Component.objects.create(name=f'Aufnahme {order}', component_type=upload, parameter={})
            PageComponent.objects.create(page=page, component=component, order=order)
            found.append(component)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=1)
        return found

    def load(self, session, name):
        write(self.incoming, name, demo_recording(seconds=2))
        response = self.client.post('/api/lsl/import/', {'session': session.id, 'file': name}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        return Recording.objects.get(pk=response.data['recording']['id'])

    def test_the_only_free_place_is_filled_and_the_session_is_complete(self):
        component = self.places(1)[0]
        session = self.make_session()
        first, second = self.load(session, 'eins.xdf'), self.load(session, 'zwei.xdf')
        self.assertEqual((first.component_id, first.repeat, first.slot_label), (component.id, 0, 'Aufnahme 1'))
        self.assertEqual((second.component_id, second.slot_label), (None, ''))
        status = self.client.get('/api/sessions/status/', {'event': self.event.id}).data[str(session.id)]
        self.assertEqual(status['state'], 'complete')

    def test_with_two_free_places_none_is_guessed(self):
        self.places(2)
        self.assertIsNone(self.load(self.make_session(), 'eins.xdf').component_id)

    def test_the_originals_of_a_bids_export_carry_no_name(self):
        SubjectProfile.objects.filter(pk=self.subject.pk).update(firstname='Anna', lastname='Becker')
        self.load(self.make_session(), 'Anna_Becker_Messung.xdf')
        response = self.client.get('/api/export/sessions/', {'layout': 'bids', 'event': self.event.id})
        names = zipfile.ZipFile(io.BytesIO(b''.join(response.streaming_content))).namelist()
        self.assertEqual([name for name in names if 'Anna' in name or 'Becker' in name], [])
        self.assertEqual([os.path.basename(name) for name in names if name.startswith('sourcedata/')],
                         ['sub-S001_ses-Intro_original.xdf'])
