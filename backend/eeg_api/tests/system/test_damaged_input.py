import io
import json
import struct
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from rest_framework.exceptions import ValidationError

from eeg_api.file_names import safe_file, safe_name
from eeg_api.management.commands import backup_data
from eeg_api.management.commands.restore_backup import restore, safe_member
from eeg_api.models import (
    EntityMetaDataRegistry, Event, MetaDataGroupCategory, MetaDataGroupInstance, Recording, Session, SubjectProfile,
)
from eeg_api.permission_check import _target_area_from_request
from eeg_api.permissions import scope_from_data
from eeg_api.query_params import body_id, body_ids, body_text
from eeg_api.services.imports import xlsx_reader
from eeg_api.services.imports.answer_files import answer_sources
from eeg_api.services.imports.import_csv import ranking_from_ranks
from eeg_api.services.participants.take_home import TakeHomeError
from eeg_api.services.participants.take_home_answers import parse_answer
from eeg_api.services.signals.recording_match import day_of
from eeg_api.tests.fixture_studies import ImportFixture
from eeg_api.tests.fixtures import PlanMixin, StudyFixtureMixin, TempMediaMixin


class HalfCharacterTests(StudyFixtureMixin, TestCase):

    def test_half_an_emoji_is_left_out_and_the_list_still_opens(self):
        answer = self.client.post('/api/subjects/', '{"identifier": "S9 \\ud83d", "gender": "\\u0000F"}', content_type='application/json')
        self.assertEqual((answer.status_code, answer.data['identifier'], answer.data['gender']), (201, 'S9', 'F'), answer.data)
        whole = self.client.post('/api/subjects/', '{"identifier": "S10 \\ud83d\\ude00"}', content_type='application/json')
        self.assertEqual(whole.data['identifier'], 'S10 😀')
        self.assertEqual(self.client.get('/api/subjects/').status_code, 200)

    def test_a_body_with_thousands_of_levels_is_refused(self):
        answer = self.client.post('/api/subjects/', '[' * 100_000, content_type='application/json')
        self.assertEqual(answer.status_code, 400)

    def test_a_body_without_end_is_refused_before_it_is_read(self):
        self.assertEqual(settings.DATA_UPLOAD_MAX_MEMORY_SIZE, 50_000_000)
        with self.settings(DATA_UPLOAD_MAX_MEMORY_SIZE=2000):
            for address in ('/api/subjects/', '/api/auth/login/'):
                answer = self.client.post(address, json.dumps({'identifier': 'x' * 3000}), content_type='application/json',
                                          HTTP_ACCEPT_LANGUAGE='de')
                self.assertEqual((answer.status_code, answer.json()['detail']), (413, 'Die Anfrage ist zu groß.'), address)


class YearTests(StudyFixtureMixin, TestCase):

    def test_a_year_without_its_first_digits_is_refused(self):
        session = self.make_session()
        for path, field in ((f'/api/sessions/{session.id}/', 'start_datetime'), (f'/api/events/{self.event.id}/', 'event_start')):
            for value in ('0001-01-01T10:00:00Z', '0026-12-24T10:00', '2620-01-01T10:00'):
                answer = self.client.patch(path, {field: value}, format='json')
                self.assertEqual((answer.status_code, list(answer.data)), (400, [field]), f'{path} {value}')
        self.assertEqual(self.client.patch(f'/api/sessions/{session.id}/', {'start_datetime': '2026-12-24T10:00'}, format='json').status_code, 200)
        self.assertEqual(self.client.patch(f'/api/subjects/{self.subject.id}/', {'birthday': '0099-05-01'}, format='json').status_code, 400)
        launch = {'subject': self.subject.id, 'phase': self.phase_a_intro.id, 'start_datetime': '0001-01-01T00:00'}
        self.assertEqual(self.client.post('/api/sessions/', launch, format='json').status_code, 400)

    def test_a_file_date_at_the_edge_of_time_gives_no_day(self):
        self.assertIsNone(day_of('0001-01-01T00:00:00+14:00'))


class FormWithAnswersTests(PlanMixin, TestCase):

    def test_a_form_can_be_created_together_with_its_answers(self):
        note = self.question('Notiz', 'STRING')
        form = self.form('Zusatz', note)
        form.category = MetaDataGroupCategory.objects.create(name='Extra')
        form.save()
        kind = ContentType.objects.get_for_model(SubjectProfile)
        EntityMetaDataRegistry.objects.create(target_table=kind, allowed_category=form.category)
        body = {'group': form.id, 'content_type': kind.id, 'object_id': self.subject.id, 'values': [{'definition': note.id, 'value': 'da'}]}
        answer = self.client.post('/api/metadata-instances/', body, format='json')
        self.assertEqual(answer.status_code, 201, answer.data)
        self.assertEqual(MetaDataGroupInstance.objects.get(pk=answer.data['id']).values.get().value, 'da')


def damaged_zip(name, content, method):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', method) as archive:
        archive.writestr(name, content)
    raw = bytearray(buffer.getvalue())
    start = 30 + struct.unpack('<H', raw[26:28])[0] + struct.unpack('<H', raw[28:30])[0]
    for at in range(start + 4, min(start + 60, len(raw) - 80)):
        raw[at] ^= 0xFF
    return bytes(raw)


class DamagedArchiveTests(SimpleTestCase):

    METHODS = (zipfile.ZIP_DEFLATED, zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA)

    def test_a_damaged_answer_archive_is_named_whatever_packed_it(self):
        for method in self.METHODS:
            with self.subTest(method):
                upload = SimpleUploadedFile('antworten.zip', damaged_zip('a.json', b'eeg answer ' * 400, method))
                (name, problem), = answer_sources([upload])
                self.assertIsInstance(problem, TakeHomeError)
                self.assertEqual((name, problem.code), ('antworten.zip: a.json', 'zip_damaged'))

    def test_an_answer_with_thousands_of_levels_stops_only_itself(self):
        mail = '\r\n'.join(['MIME-Version: 1.0', *(line for level in range(3000) for line in (
            f'Content-Type: multipart/mixed; boundary="{level}"', '', f'--{level}'))])
        (name, problem), = answer_sources([SimpleUploadedFile('a.eml', mail.encode())])
        self.assertEqual((name, problem.code), ('a.eml', 'mail_empty'))
        with self.assertRaises(TakeHomeError) as caught:
            parse_answer(b'[' * 200_000)
        self.assertEqual(caught.exception.code, 'not_answer')

    def test_a_damaged_workbook_is_named_whatever_packed_it(self):
        for method in self.METHODS:
            with self.subTest(method), self.assertRaises(xlsx_reader.XlsxError) as caught:
                xlsx_reader.read_xlsx(damaged_zip('xl/workbook.xml', b'<workbook/>' * 400, method))
            self.assertEqual(caught.exception.code, 'xlsx_invalid')


class OddNumberTests(ImportFixture, TestCase):

    def test_numbers_that_are_none_stop_only_their_row(self):
        table = 'session_id;Fragebogen - Alter\n²;30\n' + '9' * 30 + ';31\n'
        answer = self.post('answers', table)
        self.assertEqual((answer.status_code, answer.data['summary']['error']), (200, 2), answer.data)

    def test_a_rank_with_decimals_is_no_rank(self):
        for wrong in ('1,5', 'inf', 'nan', '1e999'):
            with self.assertRaises(ValueError):
                ranking_from_ranks({'A': '2', 'B': wrong}, ['A', 'B'])
        self.assertEqual(ranking_from_ranks({'A': '2', 'B': '1.0'}, ['A', 'B']), ['B', 'A'])


class FileNameTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def test_names_that_windows_reserves_or_cuts_are_changed(self):
        self.assertEqual([safe_name(text, 'study') for text in ('Aux', 'com1.alt', 'Konzert', 'Studie 1.', '???', '', 'Müde & wach')],
                         ['Aux_', 'com1_.alt', 'Konzert', 'Studie_1', 'study', 'study', 'Müde__wach'])
        self.assertEqual([safe_file(name) for name in ('nul.csv', 'C:\\x\\Ruhe 1.xdf', '..', 'a.b.csv', 'x' * 300 + '.bdf')],
                         ['nul_.csv', 'Ruhe_1.xdf', 'file', 'a.b.csv', 'x' * 120 + '.bdf'])

    def test_a_study_with_an_odd_or_very_long_name_takes_recordings_and_exports_them(self):
        for name, folder in (('???', 'study'), ('Con', 'Con_'), ('L' * 150, 'L' * 50)):
            with self.subTest(name[:10]):
                Event.objects.filter(pk=self.event.pk).update(name=name)
                SubjectProfile.objects.filter(pk=self.subject.pk).update(identifier=f'#{name[:20]}#')
                session = Session.objects.filter(subject=self.subject).first() or self.make_session()
                answer = self.client.post('/api/recordings/', {'session': session.id, 'recording_type': 'EEG',
                                                               'file': SimpleUploadedFile('y' * 200 + '.csv', b'time;Fz\n0;1\n')}, format='multipart')
                self.assertEqual(answer.status_code, 201, answer.data)
                self.assertTrue(Recording.objects.get(pk=answer.data['id']).file.name.startswith(
                    f'recordings/eeg/{folder}/{session.id}/yyy'))
                export = self.client.get(f'/api/export/sessions/?layout=zip&event={self.event.id}')
                self.assertEqual(export.status_code, 200)
                b''.join(export.streaming_content)

    def test_an_import_counts_even_when_windows_still_holds_the_copy(self):
        rows = '\n'.join(['Time,EEG 1', *(f'{n / 250},{n}' for n in range(300))]).encode()
        session = Session.objects.filter(subject=self.subject).first() or self.make_session()
        with mock.patch('eeg_api.services.signals.lsl_import.os.unlink', side_effect=PermissionError('in use')):
            answer = self.client.post('/api/lsl/import/', {'session': session.id, 'upload': SimpleUploadedFile('a.csv', rows)})
        self.assertEqual((answer.status_code, session.recordings.count()), (201, 1), answer.data)

    def test_downloads_keep_letters_that_are_not_western(self):
        Event.objects.filter(pk=self.event.pk).update(name='Łódź')
        self.make_session()
        answer = self.client.get(f'/api/analysis/study/?event={self.event.id}&download=progress')
        self.assertIn("filename*=utf-8''progress_%C5%81%C3%B3d%C5%BA.csv", answer['Content-Disposition'])


class RecordingFolderBackupTests(TempMediaMixin, SimpleTestCase):

    def test_every_kind_of_recording_in_the_folder_is_saved_and_comes_back(self):
        folder = Path(self.media_root)
        source, target, live = folder / 'aufnahmen', folder / 'zurueck', folder / 'app'
        (source / 'imported').mkdir(parents=True)
        live.mkdir()
        names = ['a.xdf', 'b.csv', 'c.BDF', 'imported/d.edf']
        for name in (*names, 'notiz.docx'):
            (source / name).write_bytes(name.encode())
        import sqlite3
        connection = sqlite3.connect(live / 'db.sqlite3')
        connection.execute('CREATE TABLE t (n)')
        connection.commit()
        connection.close()
        _media, count = backup_data.write_backup(folder / 'eeg_backup_x.zip', live / 'db.sqlite3', lsl_root=source)
        self.assertEqual(count, 4)
        self.assertEqual(backup_data.tree_size(source, backup_data.RECORDING_SUFFIXES), sum(len(name) for name in names))
        restore(folder / 'eeg_backup_x.zip', live / 'db.sqlite3', live / 'media', target, stamp='T', log=lambda *_: None)
        self.assertEqual(sorted(path.relative_to(target).as_posix() for path in target.rglob('*') if path.is_file()), sorted(names))

    def test_a_backup_never_writes_outside_its_folders(self):
        for name in ('media/../x', 'media/C:/x', 'media/..\\x', '/media/x', 'anders/x', 'media/'):
            self.assertIsNone(safe_member(name, 'media'), name)
        self.assertEqual(safe_member('media/a/b.png', 'media'), Path('a/b.png'))


NONSENSE = ('undefined', '1.5', '-1', '\u00b2', '1e3', '99999999999999999999', ['x'], {'x': 1}, True, 7.5)


class BodyValueTests(SimpleTestCase):

    def test_record_numbers(self):
        self.assertEqual(body_id({'group_id': 7}, 'group_id'), 7)
        self.assertEqual(body_id({'group_id': ' 12 '}, 'group_id'), 12)
        self.assertIsNone(body_id({}, 'group_id'))
        self.assertIsNone(body_id({'group_id': ''}, 'group_id'))
        for value in NONSENSE:
            with self.assertRaises(ValidationError, msg=repr(value)) as refused:
                body_id({'group_id': value}, 'group_id')
            self.assertEqual(refused.exception.detail['parameter'], 'group_id')
        with self.assertRaises(ValidationError):
            body_id({}, 'group_id', required=True)

    def test_lists_of_record_numbers(self):
        self.assertEqual(body_ids({'object_ids': [3, '4']}, 'object_ids'), [3, 4])
        self.assertIsNone(body_ids({}, 'object_ids'))
        for value in ('3,4', {'a': 1}, [3, 'x'], [None], [[1]], [True]):
            with self.assertRaises(ValidationError, msg=repr(value)):
                body_ids({'object_ids': value}, 'object_ids')

    def test_texts(self):
        self.assertEqual(body_text({'to': 'a@b.de'}, 'to'), 'a@b.de')
        self.assertEqual(body_text({'to': 5}, 'to'), '5')
        self.assertEqual(body_text({}, 'to', default='x'), 'x')
        for value in (['x'], {'x': 1}):
            with self.assertRaises(ValidationError):
                body_text({'to': value}, 'to')
        self.assertEqual(body_text(None, 'to'), '')


class ScopeFromNonsenseTests(TestCase):

    def test_nonsense_finds_no_study(self):
        for value in NONSENSE:
            data = {key: value for key in ('session', 'content_type', 'object_id', 'phase', 'event_group',
                                           'event_group_id', 'group', 'role', 'event')}
            self.assertIsNone(scope_from_data(data), repr(value))
            request = SimpleNamespace(data={'content_type': value})
            self.assertIsNone(_target_area_from_request(request), repr(value))
        self.assertIsNone(scope_from_data(['not', 'a', 'dict']))
