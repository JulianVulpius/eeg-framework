import io
import os
import unicodedata
import zipfile
from pathlib import Path
from threading import Thread
from unittest import mock, skipUnless

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError, connection, connections, transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from eeg_api.management.commands.restore_backup import restore_server_database
from eeg_api.models import (
    AuditLogEntry, BiosignalStream, Component, ComponentType, DeviceInstance, EntityMetaDataRegistry, Event, EventGroup,
    EventGroupPageGroup, EventSubjectAssignment, Location, MediaAsset, MetaDataDefinition, MetaDataGroup,
    MetaDataGroupCategory, MetaDataGroupInstance, MetaDataValue, Modality, Page, PageComponent, PageGroupPage,
    PresentationRun, Recording, Role, Session, SubjectProfile,
)
from eeg_api.serializers.session import SessionSerializer
from eeg_api.services.imports.import_table import TableImport
from eeg_api.services.participants.take_home import build_file
from eeg_api.services.sessions.session_service import form_instance
from eeg_api.services.signals import biosignal
from eeg_api.services.signals.xdf_writer import demo_recording
from eeg_api.services.studies.copies import copy_event
from eeg_api.services.system import portable, server_link
from eeg_api.tests.fixture_files import file_data
from eeg_api.tests.fixture_studies import ImportFixture, TakeHomeFixture
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin, logged_in_client, make_user


class SlotFixture(TempMediaMixin, StudyFixtureMixin):

    def setUp(self):
        super().setUp()
        kind = ComponentType.objects.get_or_create(identifier='RECORDING_UPLOAD', defaults={'name': 'Upload'})[0]
        self.slot = Component.objects.create(name='Ruhemessung', component_type=kind)
        page = Page.objects.create(name='Uploads')
        PageComponent.objects.create(page=page, component=self.slot, order=1)
        for page_group in (self.intro, self.recording_a):
            PageGroupPage.objects.create(page_group=page_group, page=page, order=1)
        self.session = Session.objects.get(pk=self.launch(self.group_a, self.intro).data['id'])

    def upload(self, name, client=None, session=None):
        return (client or self.client).post('/api/recordings/', {
            'session': (session or self.session).pk, 'component': self.slot.pk, 'recording_type': 'EEG',
            'file': SimpleUploadedFile(name, name.encode())})

    def content(self):
        recording = Recording.objects.get()
        with open(recording.file.path, 'rb') as handle:
            return handle.read()


class RefusedUploadTests(SlotFixture, TransactionTestCase):
    serialized_rollback = True

    def test_a_refused_upload_leaves_the_recording_of_the_others_alone(self):
        self.assertEqual(self.upload('wichtig.csv').status_code, 201)
        role = Role.objects.create(name='Nur eigene', permissions={'sessions': 'edit', 'sessions.own': True})
        stranger = logged_in_client(make_user('fremd', roles=[role]))
        self.assertEqual(self.upload('falsch.csv', client=stranger).status_code, 403)
        self.assertEqual(self.content(), b'wichtig.csv')
        self.assertEqual(os.listdir(os.path.dirname(Recording.objects.get().file.path)), ['wichtig.csv'])

    def test_cleaning_up_puts_back_a_recording_that_was_set_aside(self):
        self.upload('wichtig.csv')
        path = Recording.objects.get().file.path
        os.rename(path, f'{path}.replaced-0a1b2c3d')
        with open(os.devnull, 'w') as nowhere:
            call_command('cleanup_orphans', '--delete', stdout=nowhere)
            self.assertEqual(self.content(), b'wichtig.csv')
            Path(f'{path}.replaced-0a1b2c3d').write_bytes(b'older')
            call_command('cleanup_orphans', '--delete', stdout=nowhere)
        self.assertEqual(self.content(), b'wichtig.csv')


class FixedPlaceTests(SlotFixture, TestCase):

    def test_what_was_recorded_stays_in_its_session(self):
        other = Session.objects.get(pk=self.launch(self.group_a, self.recording_a).data['id'])
        self.upload('eins.csv')
        self.upload('zwei.csv', session=other)
        modality = Modality.objects.get_or_create(identifier='HR', defaults={'name': 'Puls'})[0]
        now = timezone.now()
        rows = {
            'recordings': Recording.objects.get(session=self.session),
            'device-instances': DeviceInstance.objects.create(session=self.session),
            'presentation-runs': PresentationRun.objects.create(session=self.session, started_at=now),
            'biosignal-streams': BiosignalStream.objects.create(session=self.session, modality=modality, started_at=now),
        }
        for path, row in rows.items():
            with self.subTest(path):
                answer = self.client.patch(f'/api/{path}/{row.pk}/', {'session': other.pk}, format='json')
                self.assertEqual(answer.status_code, 403, answer.data)
                row.refresh_from_db()
                self.assertEqual(row.session_id, self.session.pk)
        self.assertEqual(Recording.objects.count(), 2)

    def test_a_replaced_recording_is_in_the_log(self):
        self.upload('eins.csv')
        self.assertFalse(AuditLogEntry.objects.filter(action='changed').exists())
        self.upload('zwei.csv')
        entry = AuditLogEntry.objects.get(action='changed')
        self.assertEqual((entry.target_type, entry.details), ('Recording', {'replaced': 'eins.csv'}))

    def test_a_file_shown_in_a_session_is_not_exchanged(self):
        asset = MediaAsset(original_filename='bild.png')
        asset.file.save('bild.png', ContentFile(b'alt'))

        def exchange():
            return self.client.patch(f'/api/media/assets/{asset.pk}/', {'file': SimpleUploadedFile('neu.png', b'neu')}).status_code
        Session.objects.filter(pk=self.session.pk).update(snapshot={'pages': [{'media': {'url': asset.file.url}}]})
        self.assertEqual(exchange(), 400)
        Session.objects.filter(pk=self.session.pk).update(snapshot={'pages': []})
        self.assertEqual(exchange(), 200)


class IdentifierTests(ImportFixture, TestCase):

    def create(self, identifier):
        return self.client.post('/api/subjects/', {'identifier': identifier}, format='json').status_code

    def test_two_subjects_never_look_the_same(self):
        self.assertEqual(self.create('Ü 01'), 201)
        for twin in ('s001', 'S001\u200b', 'ü 01', 'Ü  01', unicodedata.normalize('NFD', 'Ü 01')):
            self.assertEqual(self.create(twin), 400, ascii(twin))
        self.assertEqual(self.create('S0010'), 201)

    def test_an_existing_pair_can_still_be_edited(self):
        small = SubjectProfile.objects.create(identifier='s001')
        answer = self.client.patch(f'/api/subjects/{small.pk}/', {'identifier': 's001', 'gender': 'F'}, format='json')
        self.assertEqual(answer.status_code, 200, answer.data)

    def test_answers_go_to_the_subject_written_exactly_like_this(self):
        small = SubjectProfile.objects.create(identifier='s001')
        EventSubjectAssignment.objects.create(event=self.event, subject=small, group=self.group_a)
        text = 'subject;page_group;Fragebogen - Alter\ns001;Intro;7\n'
        answer = self.post('answers', text, dry_run=0, event=self.event.pk, create_sessions=1)
        self.assertEqual(answer.data['summary']['ok'], 1, answer.data)
        self.assertEqual(self.answers(), {})
        self.assertEqual(self.answers(Session.objects.get(subject=small)), {'Alter': '7'})

    def test_an_identifier_that_fits_two_subjects_is_refused(self):
        SubjectProfile.objects.create(identifier='S-001')
        SubjectProfile.objects.create(identifier='S 001')
        SubjectProfile.objects.filter(pk=self.subject.pk).update(identifier='X')
        answer = self.post('answers', 'subject;page_group;Fragebogen - Alter\nsub-S001;Intro;7\n', event=self.event.pk)
        self.assertEqual([error['code'] for error in answer.data['rows'][0]['errors']], ['subject_ambiguous'])

    def test_form_names_differ_on_every_database(self):
        self.assertEqual(self.client.post('/api/metadata/groups/', {'name': 'Müdigkeit'}, format='json').status_code, 201)
        self.assertEqual(self.client.post('/api/metadata/groups/', {'name': 'MÜDIGKEIT'}, format='json').status_code, 400)


class AssignmentImportTests(ImportFixture, TestCase):

    def groups(self, subject):
        return sorted(str(name) for name in subject.event_assignments.values_list('group__name', flat=True))

    def test_a_subject_in_a_group_is_not_added_without_one(self):
        self.post('subjects', 'identifier\nS001\n', dry_run=0, event=self.event.pk)
        self.assertEqual(self.groups(self.subject), ['Placebo', 'Standard'])

    def test_a_group_replaces_the_entry_without_one_and_undo_brings_it_back(self):
        subject = SubjectProfile.objects.create(identifier='S002')
        EventSubjectAssignment.objects.create(event=self.event, subject=subject)
        answer = self.post('subjects', 'identifier;group\nS002;Placebo\n', dry_run=0, event=self.event.pk)
        self.assertEqual(self.groups(subject), ['Placebo'])
        self.client.post('/api/import/subjects/undo/', {'undo': answer.data['undo']}, format='json')
        self.assertEqual(self.groups(subject), ['None'])


class ChangedAnswerTests(ImportFixture, TestCase):

    def setUp(self):
        super().setUp()
        self.anna = logged_in_client(make_user('anna', role_keys=['admin']))

    def save(self, client, value, question=None):
        return client.post(f'/api/sessions/{self.session.pk}/save_metadata/', {
            'group_id': self.form.pk, 'component_id': self.component.pk,
            'values': [{'definition_id': (question or self.age).pk, 'value': value}]}, format='json')

    def log(self):
        return [entry.details for entry in AuditLogEntry.objects.filter(action='changed').order_by('id')]

    def test_a_later_change_is_in_the_log_and_the_first_entry_is_not(self):
        self.save(self.client, '20')
        self.save(self.client, '21')
        self.assertEqual(self.log(), [])
        self.save(self.anna, '99')
        changed = {'forms': 'Fragebogen', 'questions': ['Alter']}
        self.assertEqual(self.log(), [changed])
        self.assertEqual(MetaDataGroupInstance.objects.get().changed_by.username, 'anna')
        self.save(self.anna, '99')
        self.save(self.anna, 'ja', self.smoker)
        self.assertEqual(self.log(), [changed])
        self.client.post(f'/api/sessions/{self.session.pk}/finish/')
        self.save(self.client, '')
        self.assertEqual(self.log(), [changed, changed])
        entry = AuditLogEntry.objects.filter(action='changed').first()
        self.assertEqual((entry.target_type, entry.target_id), ('Session', str(self.session.pk)))
        self.assertNotIn('99', str(entry.details))

    def test_changed_notes_subjects_and_groups_are_in_the_log(self):
        for text in ('Kappe verrutscht', 'Kappe saß gut'):
            self.client.patch(f'/api/sessions/{self.session.pk}/', {'notes': text}, format='json')
        self.assertEqual(self.log(), [{'fields': ['notes']}])
        for gender in ('F', 'F', 'M'):
            self.client.patch(f'/api/subjects/{self.subject.pk}/', {'gender': gender}, format='json')
        assignment = self.subject.event_assignments.get(group=self.group_a)
        other = EventGroup.objects.create(event=self.event, name='Dritte')
        self.client.patch(f'/api/event-management/subject-assignments/{assignment.pk}/', {'group': other.pk}, format='json')
        self.assertEqual(self.log()[1:], [{'fields': ['gender']}, {'fields': ['group']}])

    def test_an_answer_belongs_to_a_question_of_its_form(self):
        foreign = MetaDataDefinition.objects.create(name='Fremd')
        self.assertEqual(self.save(self.client, 'x', foreign).status_code, 400)
        category = MetaDataGroupCategory.objects.create(name='Zusatz')
        MetaDataGroup.objects.filter(pk=self.form.pk).update(category=category)
        kind = ContentType.objects.get_for_model(Session)
        EntityMetaDataRegistry.objects.create(target_table=kind, allowed_category=category)

        def add(question, value):
            return self.client.post('/api/metadata-instances/save-manual-instance/', {
                'content_type': kind.pk, 'object_id': self.session.pk, 'group': self.form.pk,
                'values': [{'definition': question.pk, 'value': value}]}, format='json')
        self.assertEqual(add(foreign, 'x').status_code, 400)
        form = add(self.age, '30')
        self.assertEqual(form.status_code, 201, form.data)
        self.assertEqual(add(self.age, '30').status_code, 400, 'the same form twice')
        self.form.metadatagroupdefinition_set.filter(definition=self.age).delete()
        changed = self.client.put(f"/api/metadata-instances/{form.data['id']}/update-manual-instance/", {
            'values': [{'definition': self.age.pk, 'value': '31'}, {'definition': foreign.pk, 'value': ''}]}, format='json')
        self.assertEqual(changed.status_code, 200, changed.data)
        self.assertEqual(list(MetaDataValue.objects.values_list('value', flat=True)), ['31'])
        moved = self.client.patch(f"/api/metadata-instances/{form.data['id']}/", {
            'object_id': self.make_session(self.phase_a_rec).pk}, format='json')
        self.assertEqual(moved.status_code, 403)

    def test_an_underscore_is_not_part_of_a_number(self):
        for question, value in ((self.age, '1_5'), (self.age, '1_000')):
            self.assertEqual(self.save(self.client, value, question).status_code, 400, value)


class OncePerPlaceTests(ImportFixture, TestCase):

    def fill(self, repeat=0, placed=True, source='COMPONENT', **answers):
        form = MetaDataGroupInstance.objects.create(
            group=self.form, content_type=ContentType.objects.get_for_model(Session), object_id=self.session.pk,
            component=self.component if placed else None, repeat=repeat, creation_source=source)
        for name, value in answers.items():
            MetaDataValue.objects.create(instance=form, definition=getattr(self, name), value=value)
        return form

    def test_the_database_keeps_one_form_per_place(self):
        first = self.fill()
        self.assertEqual(form_instance(self.session, self.form, self.component.pk, create=True), first)
        self.fill(repeat=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.fill()

    def shown(self):
        url = f'/api/sessions/{self.session.pk}/saved_metadata/'
        return self.client.get(url, {'group': self.form.pk, 'component': self.component.pk}).data

    def test_a_form_added_by_hand_is_never_taken_for_the_questionnaire(self):
        by_hand = self.fill(placed=False, source='MANUAL', age='99')
        self.assertEqual(self.shown(), {})
        self.post('answers', f'session_id;Fragebogen - Alter\n{self.session.pk};20\n', dry_run=0, mode='overwrite')
        self.assertEqual(self.shown(), {self.age.pk: '20'})
        by_hand.refresh_from_db()
        self.assertEqual((by_hand.component_id, by_hand.values.get().value), (None, '99'))
        report = self.client.get(f'/api/sessions/{self.session.pk}/report/').data['metadata_groups']
        self.assertEqual({(form['manual'], form['answers'][0]['answer']) for form in report}, {(False, '20'), (True, '99')})

    def test_answers_of_version_1_0_without_a_place_are_still_found(self):
        old = self.fill(placed=False, age='41')
        self.assertEqual(self.shown(), {self.age.pk: '41'})
        self.assertEqual(form_instance(self.session, self.form, self.component.pk, create=True), old)
        old.refresh_from_db()
        self.assertEqual(old.component_id, self.component.pk)


class NumberOfAppointmentTests(StudyFixtureMixin, TestCase):

    def numbers(self, group):
        return list(EventGroupPageGroup.objects.filter(event_group=group).values_list('page_group__name', 'order'))

    def test_the_numbers_have_no_gap_after_an_appointment_is_gone(self):
        pages = [self.recording_a.pk, self.recording_b.pk]
        self.assertEqual(self.client.patch(f'/api/events/{self.event.pk}/', {'page_groups': pages}, format='json').status_code, 200)
        self.assertEqual((self.numbers(self.group_a), self.numbers(self.group_b)), ([('Recording A', 1)], [('Recording B', 1)]))

    def test_deleting_an_appointment_everywhere_closes_the_gap_too(self):
        self.assertEqual(self.client.delete(f'/api/page-groups/{self.intro.pk}/').status_code, 204)
        self.assertEqual(self.numbers(self.group_a), [('Recording A', 1)])


class AllOrNothingTests(StudyFixtureMixin, TestCase):

    def test_a_copy_that_fails_leaves_nothing_behind(self):
        with mock.patch.object(EventGroupPageGroup.objects, 'create', side_effect=RuntimeError), self.assertRaises(RuntimeError):
            copy_event(self.event, name='Kopie')
        self.assertFalse(Event.objects.filter(name='Kopie').exists())
        self.assertEqual(EventGroup.objects.count(), 2)

    def test_files_that_cannot_be_moved_leave_the_database_of_the_server_as_it_was(self):
        def bring_to_the_server(_path, log=None):
            return {'eeg_api.Location': Location.objects.create(name='Aus der Sicherung').pk}

        archive = io.BytesIO()
        with zipfile.ZipFile(archive, 'w') as target:
            target.writestr('backend/db.sqlite3', b'')
        with zipfile.ZipFile(archive) as opened, mock.patch.object(portable, 'import_sqlite', bring_to_the_server), \
                mock.patch.object(server_link, 'has_content', return_value=False), self.assertRaises(OSError):
            restore_server_database(opened, 'T', print, forced=True, before_commit=mock.Mock(side_effect=OSError('gesperrt')))
        self.assertFalse(Location.objects.filter(name='Aus der Sicherung').exists())

    def test_a_run_ends_once(self):
        run = PresentationRun.objects.create(session=self.make_session(), started_at=timezone.now())
        ended = self.client.post(f'/api/presentation-runs/{run.pk}/finish/', {'status': 'COMPLETED'}, format='json').data['ended_at']
        again = self.client.post(f'/api/presentation-runs/{run.pk}/finish/', {'status': 'STOPPED'}, format='json').data
        self.assertEqual((again['status'], again['ended_at']), ('COMPLETED', ended))

    def test_a_band_ends_above_its_start(self):
        for low, high, status in ((30, 10, 400), (10, 10, 400), (-1, 4, 400), (0, 4, 201)):
            body = {'name': f'Band {low} {high}', 'low_hz': low, 'high_hz': high}
            self.assertEqual(self.client.post('/api/frequency-bands/', body, format='json').status_code, status, body)


class DamagedHeaderTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def test_impossible_numbers_in_a_recording_do_not_block_its_session(self):
        data = demo_recording(seconds=2, start=1000.0)
        session = self.make_session()
        for old, new in ((b'<nominal_srate>250.0<', b'<nominal_srate>nan  <'), (b'<first_timestamp>1000.0<', b'<first_timestamp>inf   <'),
                         (b'10', b'1\0')):
            self.assertIn(old, data)
            answer = self.client.post('/api/recordings/', {
                'session': session.pk, 'recording_type': 'LSL', 'file': SimpleUploadedFile('a.xdf', data.replace(old, new))})
            self.assertEqual(answer.status_code, 201, new)
        self.assertEqual(self.client.get(f'/api/sessions/{session.pk}/report/').status_code, 200)
        self.assertNotIn('\0', str([recording.metadata for recording in Recording.objects.all()]))


class SecondRequestTests(ImportFixture, TransactionTestCase):
    serialized_rollback = True

    def test_the_same_table_read_in_twice_at_once_makes_one_form(self):
        category = MetaDataGroupCategory.objects.create(name='Zusatz')
        MetaDataGroup.objects.filter(pk=self.form.pk).update(category=category)
        kind = ContentType.objects.get_for_model(Session)
        EntityMetaDataRegistry.objects.create(target_table=kind, allowed_category=category)
        save, waiting = TableImport._save, [True]

        def read_in():
            return self.post('session-forms', f'session_id;Alter\n{self.session.pk};7\n', dry_run=0, group_id=self.form.pk)

        def save_after_the_other(table_import):
            if waiting.pop() if waiting else False:
                self.assertEqual(read_in().status_code, 200)
            save(table_import)
        with mock.patch.object(TableImport, '_save', save_after_the_other):
            self.assertEqual(read_in().status_code, 200)
        self.assertEqual(MetaDataGroupInstance.objects.count(), 1)

    def test_samples_are_compared_and_saved_in_one_step(self):
        modality = Modality.objects.get_or_create(identifier='HR', defaults={'name': 'Puls'})[0]
        stream = BiosignalStream.objects.create(session=self.session, modality=modality, started_at=timezone.now())
        together, create = [], biosignal.BiosignalSample.objects.bulk_create

        def note(rows):
            together.append(connection.in_atomic_block)
            return create(rows)
        with mock.patch.object(biosignal.BiosignalSample.objects, 'bulk_create', note):
            biosignal.add_samples(stream, [{'timestamp': timezone.now(), 'value': 61.0}])
        self.assertEqual((together, stream.samples.count()), ([True], 1))


class TwoFilesForHomeTests(TakeHomeFixture, TestCase):

    def test_two_files_made_at_once_share_their_key(self):
        pk = self.launch(self.group_a, self.intro).data['id']
        keys = {file_data(build_file(session, None)[1])['key'] for session in [Session.objects.get(pk=pk), Session.objects.get(pk=pk)]}
        self.assertEqual(len(keys), 1)
        self.assertEqual(Session.objects.get(pk=pk).take_home['files'], 2)


@skipUnless(connection.vendor == 'postgresql', 'SQLite lets one request write at a time')
class TwoComputersTests(StudyFixtureMixin, TransactionTestCase):
    serialized_rollback = True

    def test_a_note_does_not_undo_the_end_of_the_session(self):
        session, save = self.make_session(), SessionSerializer.update
        user = get_user_model().objects.get(username='test-admin')

        def finish():
            try:
                logged_in_client(user).post(f'/api/sessions/{session.pk}/finish/')
            finally:
                connections.close_all()

        def save_while_the_other_finishes(serializer, instance, data):
            other.start()
            other.join(timeout=1)
            return save(serializer, instance, data)

        other = Thread(target=finish)
        with mock.patch.object(SessionSerializer, 'update', save_while_the_other_finishes):
            self.client.patch(f'/api/sessions/{session.pk}/', {'notes': 'müde'}, format='json')
        other.join()
        session.refresh_from_db()
        self.assertEqual((session.notes, session.finished_at is not None), ('müde', True))
