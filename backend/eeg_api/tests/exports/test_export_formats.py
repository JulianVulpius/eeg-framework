import csv
import io
import re
import zipfile
from datetime import date, datetime, timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase

from eeg_api.models import (
    AuditLogEntry, Event, EventGroup, EventGroupPageGroup, EventSubjectAssignment, MetaDataDefinition, MetaDataValue,
    PageGroup, PageGroupPage, Recording, Session, SubjectProfile,
)
from eeg_api.services.exports.bids import BidsExport
from eeg_api.services.exports.session_export import SessionExport
from eeg_api.services.exports.xlsx_output import column_letters, xlsx_file
from eeg_api.services.imports.xlsx_reader import read_xlsx
from eeg_api.services.signals.xdf_writer import demo_recording
from eeg_api.tests.exports.test_export_rows import ExportCase, local


class ExcelFileTests(SimpleTestCase):

    def read(self, header, rows):
        return [cells for _line, cells in read_xlsx(xlsx_file([('Daten', header, rows)]).read())]

    def test_every_value_comes_back_as_it_was(self):
        texts = ['=1+1', "'=x", '007', '- nichts', 'a & b < c > "d"', 'zwei\nZeilen', ' Rand ', 'Größe µV', '1,5']
        self.assertEqual(self.read(['Text'], [[text] for text in texts])[1:], [[text if text != "'=x" else "''=x"] for text in texts])
        values = [3, 72.125, date(2026, 3, 4), datetime(2026, 3, 5, 10, 0), datetime(2026, 7, 6, 14, 30, 15), date(1890, 1, 2)]
        self.assertEqual(self.read(['a', 'b', 'c', 'd', 'e', 'f'], [values])[1],
                         ['3', '72.125', '2026-03-04', '2026-03-05 10:00', '2026-07-06 14:30:15', '1890-01-02'])

    def test_numbers_are_numbers_and_text_stays_text_even_when_somebody_corrects_it(self):
        with zipfile.ZipFile(xlsx_file([('Daten', ['x'], [[5], ['=1+1'], ['1-2'], ['a' * 256]])])) as archive:
            sheet, styles = (archive.read(f'xl/{name}.xml').decode() for name in ('worksheets/sheet1', 'styles'))
        self.assertIn('<c r="A2"><v>5</v></c>', sheet)
        self.assertNotIn('<f>', sheet)
        formats = re.findall(r'<xf numFmtId="(\d+)"', styles.split('<cellXfs')[1])
        cells = re.findall(r'<c r="A[345]"(?: s="(\d)")? t="inlineStr">', sheet)
        self.assertEqual([formats[int(style or 0)] for style in cells], ['49', '49', '0'])

    def test_control_characters_and_endless_texts_do_not_break_the_file(self):
        header, first, second = self.read(['x', 'y'], [['a\x00b\x1f\ufffe', 'ok'], ['z' * 40_000, None]])
        self.assertEqual((header, first), (['x', 'y'], ['ab', 'ok']))
        self.assertEqual(len(second[0]), 32_767)

    def test_the_header_stays_in_view_and_sheets_have_different_names(self):
        with zipfile.ZipFile(xlsx_file([('A/B: C?', ['x'], []), ('a b  c ', ['y'], []), ('Q' * 40, ['z'], [])])) as archive:
            book, sheet = archive.read('xl/workbook.xml').decode(), archive.read('xl/worksheets/sheet1.xml').decode()
        self.assertIn('state="frozen"', sheet)
        names = [part.split('"')[0] for part in book.split('<sheet name="')[1:]]
        self.assertEqual((len(set(name.casefold() for name in names)), max(map(len, names))), (3, 31))
        self.assertEqual([column_letters(index) for index in (0, 25, 26, 701, 702)], ['A', 'Z', 'AA', 'ZZ', 'AAA'])


class FormatCase(ExportCase):

    def fetch(self, language='de', **params):
        answer = self.client.get('/api/export/sessions/', {'event': self.event.id, **params}, HTTP_ACCEPT_LANGUAGE=language)
        self.assertEqual(answer.status_code, 200, getattr(answer, 'data', ''))
        self.name = answer['Content-Disposition'].split('"')[1]
        return b''.join(answer.streaming_content) if answer.streaming else answer.content

    def table(self, **params):
        if params.get('file_type') == 'xlsx':
            rows = [cells for _line, cells in read_xlsx(self.fetch(**params))]
        else:
            rows = list(csv.reader(io.StringIO(self.fetch(**params).decode('utf-8-sig'), newline=''), delimiter=';'))
        return [dict(zip(rows[0], [*row, *[''] * (len(rows[0]) - len(row))])) for row in rows[1:]]

    def preview(self, **params):
        return self.client.get('/api/export/sessions/', {'event': self.event.id, 'preview': 1, **params}).data


class OneRowPerSubjectTests(FormatCase):

    def setUp(self):
        super().setUp()
        self.calm = self.question('Ruhig', 'SCALE', min_value=1, max_value=5, scale_min_label='gar nicht', scale_max_label='sehr')
        form, component = self.stimmung = self.place('Stimmung', self.calm)
        page = component.pages.first()
        for page_group in (self.recording_a, self.recording_b):
            PageGroupPage.objects.create(page_group=page_group, page=page, order=1)
        EventGroupPageGroup.objects.create(event_group=self.group_b, page_group=self.recording_a, order=3)

    def session(self, phase, moment, value=None, subject=None):
        session = Session.objects.create(subject=subject or self.subject, phase=phase, start_datetime=moment)
        self.client.get(f'/api/sessions/{session.id}/blueprint/')
        if value is not None:
            self.answer(session, self.stimmung, (self.calm, value))
        return session

    def test_the_answers_of_all_appointments_stand_side_by_side_in_the_order_of_the_plan(self):
        self.session(self.phase_a_rec, local(2026, 3, 8, 9, 0), '4')
        self.session(self.phase_a_intro, local(2026, 3, 4, 10, 0), '2')
        row, = self.table(layout='subject')
        self.assertEqual(row, {
            'subject': 'S001', 'study': 'Test Study', 'group': 'Placebo', 'gender': 'F', 'age_at_first_session': '25', 'sessions': '2',
            'Intro - start': '2026-03-04 10:00', 'Intro - Stimmung - Ruhig': '2',
            'Recording A - start': '2026-03-08 09:00', 'Recording A - Stimmung - Ruhig': '4'})
        self.assertEqual(list(row)[6::2], ['Intro - start', 'Recording A - start'])
        self.assertNotIn('session_id', row)

    def test_the_same_appointment_shares_a_column_even_if_the_groups_have_another_order(self):
        other = SubjectProfile.objects.create(identifier='A002')
        self.session(self.phase_a_rec, local(2026, 3, 4, 10, 0), '4')
        self.session(EventGroupPageGroup.objects.get(event_group=self.group_b, page_group=self.recording_a), local(2026, 3, 9, 10, 0), '1', other)
        rows = self.table(layout='subject')
        self.assertEqual([(row['subject'], row['group'], row['Recording A - Stimmung - Ruhig']) for row in rows],
                         [('S001', 'Placebo', '4'), ('A002', 'Standard', '1')])

    def test_two_groups_of_one_subject_are_two_rows_and_missing_sessions_stay_empty(self):
        self.session(self.phase_a_intro, local(2026, 3, 4, 10, 0), '2')
        self.session(self.phase_b_rec, local(2026, 3, 5, 10, 0), '3')
        first, second = self.table(layout='subject')
        self.assertEqual((first['group'], first['Recording B - Stimmung - Ruhig'], first['Recording B - start']), ('Placebo', '', ''))
        self.assertEqual((second['group'], second['Intro - Stimmung - Ruhig'], second['sessions']), ('Standard', '', '1'))
        numbers = self.preview(layout='subject')
        self.assertEqual((numbers['subjects'], numbers['subject_rows'], numbers['subject_columns'], numbers['answer_columns']), (1, 2, 2, 1))

    def test_two_appointments_with_the_same_name_keep_their_own_columns(self):
        twin = PageGroup.objects.create(name='intro')
        PageGroupPage.objects.create(page_group=twin, page=self.stimmung[1].pages.first(), order=1)
        phase = EventGroupPageGroup.objects.create(event_group=self.group_a, page_group=twin, order=5)
        self.session(self.phase_a_intro, local(2026, 3, 4, 10, 0), '2')
        self.session(phase, local(2026, 3, 9, 10, 0), '5')
        row, = self.table(layout='subject')
        self.assertEqual((row['Intro - Stimmung - Ruhig'], row['intro (2) - Stimmung - Ruhig']), ('2', '5'))


class ExplanationTests(FormatCase):

    def setUp(self):
        super().setUp()
        self.calm = self.question('Ruhig', 'SCALE', min_value=1, max_value=5, scale_min_label='gar nicht', scale_max_label='sehr',
                                  description='Wie ruhig waren Sie?')
        self.drinks = self.question('Getränk', 'MULTI_CHOICE', choices=['Tee', 'Kaffee'])
        self.pair = self.question('Reihe', 'RANKING', choices=['Rot', 'Blau'])
        self.awake = self.question('Wach', 'BOOLEAN')
        self.hand = self.question('Hand', 'CHOICE', choices=['1', '2'])
        self.alpha, self.number = self.question('Alpha', 'FLOAT'), self.question('Nummer', 'INTEGER')
        self.stage = self.place('Fragen', self.calm, self.drinks, self.pair, self.awake, self.hand, self.alpha, self.number)
        self.session = self.started(self.intro, local(2026, 3, 4, 10, 0))
        self.answer(self.session, self.stage, (self.calm, '4'), (self.drinks, ['Tee']), (self.hand, '2'),
                    (self.alpha, '0.1234567890123456'), (self.number, '12345678901234567'))

    def explained(self, column='Spalte', **params):
        return {row[column]: row for row in self.table(codebook=1, **params)}

    def test_every_column_of_every_table_is_explained(self):
        for layout in ('wide', 'subject', 'long'):
            for language, column in (('de', 'Spalte'), ('en', 'Column')):
                data = self.table(layout=layout, language=language)[0]
                rows = self.explained(column, layout=layout, language=language)
                self.assertEqual(set(data) - set(rows), set(), (layout, language))
                self.assertEqual([name for name, row in rows.items() if not row['Bedeutung' if language == 'de' else 'Meaning']], [])

    def test_the_direction_of_a_scale_and_the_meaning_of_the_numbers(self):
        rows = self.explained()
        calm = rows['Fragen - Ruhig']
        self.assertEqual((calm['Bedeutung'], calm['Formular'], calm['Frage'], calm['Art der Antwort'], calm['Mögliche Werte']),
                         ('Wie ruhig waren Sie?', 'Fragen', 'Ruhig', 'Skala', '1 bis 5 (1 = gar nicht, 5 = sehr)'))
        self.assertEqual(calm['Leeres Feld'], 'Nicht beantwortet oder in dieser Sitzung nicht gefragt')
        self.assertEqual((rows['Fragen - Getränk [Tee]']['Mögliche Werte'], rows['Fragen - Reihe [Rot]']['Mögliche Werte']),
                         ('1 = angekreuzt, 0 = nicht angekreuzt', '1 bis 2 (1 = erster Platz)'))
        self.assertEqual((rows['Fragen - Wach']['Mögliche Werte'], rows['Fragen - Hand']['Mögliche Werte']), ('true = ja, false = nein', '1; 2'))
        self.assertEqual(self.explained('Column', language='en')['Fragen - Ruhig']['Possible values'], '1 to 5 (1 = gar nicht, 5 = sehr)')

    def test_a_scale_that_was_changed_between_two_sessions_shows_both(self):
        MetaDataDefinition.objects.filter(pk=self.calm.pk).update(max_value=7)
        PageGroupPage.objects.create(page_group=self.recording_a, page=self.stage[1].pages.first(), order=1)
        later = self.started(self.recording_a, local(2026, 3, 9, 10, 0))
        self.answer(later, self.stage, (self.calm, '7'))
        self.assertEqual(self.explained()['Fragen - Ruhig']['Mögliche Werte'], '1 bis 5 (1 = gar nicht, 5 = sehr) / 1 bis 7 (1 = gar nicht, 7 = sehr)')

    def test_the_explanation_holds_no_answers_and_is_no_export_in_the_log(self):
        before = AuditLogEntry.objects.filter(action='export').count()
        text = self.fetch(codebook=1).decode('utf-8-sig')
        self.assertNotIn('S001', text)
        self.assertEqual((AuditLogEntry.objects.filter(action='export').count(), self.name[:29]), (before, 'Test_Study_Sitzungen_Erklaeru'))

    def test_the_excel_file_brings_it_along_and_can_be_read_back_unchanged(self):
        content = self.fetch(file_type='xlsx')
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            self.assertIn('name="Erklärung der Spalten"', archive.read('xl/workbook.xml').decode())
        row, = self.table(file_type='xlsx')
        self.assertEqual((row['Fragen - Ruhig'], row['Fragen - Hand'], row['start']), ('4', '2', '2026-03-04 10:00'))
        self.assertEqual(row['Fragen - Nummer'], '12345678901234567')
        (wide, sessions), (long, answers) = (SessionExport([self.session]).table(layout, typed=True) for layout in ('wide', 'long'))
        numbers = dict(zip(wide, next(sessions)))
        scales = [row[long.index('value')] for row in answers if row[long.index('data_type')] == 'SCALE']
        self.assertEqual((numbers['Fragen - Ruhig'], numbers['Fragen - Hand'], scales), (4, 2, [4]))
        before = list(MetaDataValue.objects.order_by('pk').values_list('pk', 'value'))
        for mode in ('fill', 'overwrite'):
            result = self.client.post('/api/import/answers/', {
                'file': SimpleUploadedFile('export.xlsx', content), 'dry_run': '0', 'mode': mode}, format='multipart').data
            self.assertEqual((result['summary']['unchanged'], result['summary']['changes'], result['summary']['error']), (1, 0, 0), mode)
        self.assertEqual(list(MetaDataValue.objects.order_by('pk').values_list('pk', 'value')), before)

    def test_the_zip_holds_every_table_with_its_explanation_in_the_chosen_kind_of_file(self):
        for file_type, ending in (('semicolon', 'csv'), ('xlsx', 'xlsx')):
            with zipfile.ZipFile(io.BytesIO(self.fetch(layout='zip', file_type=file_type))) as archive:
                self.assertEqual(set(archive.namelist()), {
                    'README.txt', 'biosignals.csv', 'markers.csv',
                    *(f'{name}.{ending}' for name in ('sessions_wide', 'subjects_wide', 'answers_long', 'devices', 'files', 'codebook'))})
                self.assertIn(f'codebook.{ending} erklärt jede Spalte', archive.read('README.txt').decode())
                content = archive.read(f'codebook.{ending}')
            rows = [cells for _line, cells in read_xlsx(content)] if ending == 'xlsx' else list(
                csv.reader(io.StringIO(content.decode('utf-8-sig'), newline=''), delimiter=';'))
            self.assertEqual({row[0] for row in rows[1:]}, {'sessions_wide', 'subjects_wide', 'answers_long', 'devices', 'files', 'biosignals', 'markers'})


class ChoiceOfSessionsAndFormsTests(FormatCase):

    def setUp(self):
        super().setUp()
        self.first, self.second = self.question('Eins', 'INTEGER'), self.question('Zwei', 'INTEGER')
        self.one, self.two = self.place('Bogen A', self.first), self.place('Bogen B', self.second)
        for form, _component in (self.one, self.two):
            form.metadatagroupdefinition_set.update(is_required=True)
        self.done, self.open = self.started(self.intro, local(2026, 3, 4, 10, 0)), None
        self.answer(self.done, self.one, (self.first, '1'))
        self.answer(self.done, self.two, (self.second, '2'))
        other = SubjectProfile.objects.create(identifier='S002')
        EventSubjectAssignment.objects.create(event=self.event, subject=other, group=self.group_a)
        self.open = Session.objects.create(subject=other, phase=self.phase_a_intro, start_datetime=local(2026, 3, 5, 10, 0))
        self.answer(self.open, self.one, (self.first, '3'))

    def test_only_completed_sessions(self):
        self.assertEqual([row['session_id'] for row in self.table()], [str(self.done.pk), str(self.open.pk)])
        self.assertEqual([row['session_id'] for row in self.table(complete=1)], [str(self.done.pk)])
        self.assertEqual((self.preview()['sessions'], self.preview(complete=1)['sessions'], self.preview(complete=0)['sessions']), (2, 1, 2))
        listed = f'{self.done.pk},{self.open.pk}'
        self.assertEqual(self.preview(complete=1, sessions=listed)['sessions'], 1)
        self.assertEqual(self.preview(complete=1, sessions=self.open.pk)['sessions'], 0)

    def test_only_the_chosen_forms_in_every_table_and_in_the_explanation(self):
        chosen = self.two[0].pk
        rows = self.table(forms=chosen)
        self.assertEqual(len(rows), 2)
        self.assertEqual([column for column in rows[0] if ' - ' in column], ['Bogen B - Zwei'])
        self.assertEqual({row['form'] for row in self.table(layout='long', forms=chosen)}, {'Bogen B'})
        self.assertEqual([column for column in self.table(layout='subject', forms=chosen)[0] if 'Bogen' in column], ['Intro - Bogen B - Zwei'])
        self.assertNotIn('Bogen A', self.fetch(codebook=1, forms=chosen).decode())

    def test_the_forms_on_offer_do_not_depend_on_the_choice(self):
        offer = [{'id': self.one[0].pk, 'name': 'Bogen A'}, {'id': self.two[0].pk, 'name': 'Bogen B'}]
        self.assertEqual((self.preview()['forms'], self.preview(forms=self.two[0].pk)['forms']), (offer, offer))
        self.assertEqual((self.preview()['answer_columns'], self.preview(forms=self.two[0].pk)['answer_columns']), (2, 1))


class FileNameTests(FormatCase):

    def test_the_file_is_named_after_the_study(self):
        Event.objects.filter(pk=self.event.pk).update(name='Größe: Müsik & "Stimmung" 2026/27')
        self.started(self.intro, local(2026, 3, 4, 10, 0))
        for params, start, ending in (
                ({}, 'Groesse_Muesik_Stimmung_2026_27_Sitzungen_', 'csv'), ({'layout': 'subject', 'file_type': 'xlsx'}, 'Groesse_Muesik_Stimmung_2026_27_Probanden_', 'xlsx'),
                ({'layout': 'long', 'language': 'en'}, 'Groesse_Muesik_Stimmung_2026_27_Answers_', 'csv'), ({'layout': 'zip'}, 'Groesse_Muesik_Stimmung_2026_27_alles_', 'zip')):
            self.fetch(**params)
            self.assertRegex(self.name, f'^{start}\\d{{4}}-\\d\\d-\\d\\d_\\d{{4}}\\.{ending}$')

    def test_two_studies_or_letters_without_a_latin_form_leave_the_name_out(self):
        self.started(self.intro, local(2026, 3, 4, 10, 0))
        Event.objects.filter(pk=self.event.pk).update(name='Музыка')
        self.fetch()
        self.assertRegex(self.name, r'^Sitzungen_\d')
        Event.objects.filter(pk=self.event.pk).update(name='A')
        other = Event.objects.create(name='B')
        group = EventGroup.objects.create(event=other, name='G')
        phase = EventGroupPageGroup.objects.create(event_group=group, page_group=self.intro, order=1)
        Session.objects.create(subject=self.subject, phase=phase, start_datetime=local(2026, 3, 5, 10, 0))
        answer = self.client.get('/api/export/sessions/')
        self.assertRegex(answer['Content-Disposition'], r'filename="Sessions_\d')


class WithoutOriginalsTests(FormatCase):

    def setUp(self):
        super().setUp()
        self.session = self.started(self.intro, local(2026, 3, 4, 10, 0))
        recording = Recording(session=self.session, recording_type='LSL')
        recording.file.save('Anna_Becker.xdf', SimpleUploadedFile('Anna_Becker.xdf', demo_recording(seconds=5)), save=True)

    def package(self, **params):
        with zipfile.ZipFile(io.BytesIO(self.fetch(layout='bids', **params))) as archive:
            return {name: archive.read(name) for name in archive.namelist()}

    def test_the_originals_are_in_the_package_unless_they_are_left_out(self):
        full, lean = self.package(), self.package(originals=0)
        self.assertEqual([name for name in full if name.startswith('sourcedata/')], ['sourcedata/sub-S001/ses-Intro/sub-S001_ses-Intro_original.xdf'])
        self.assertEqual(set(full) - set(lean), {name for name in full if name.startswith('sourcedata/')})
        self.assertIn(b'`sourcedata/`', full['README.md'])
        self.assertIn(b'left out of this package', lean['README.md'])
        self.assertEqual([name for name, content in lean.items() if b'sourcedata' in content or b'Becker' in content], [])

    def test_a_damaged_file_is_named_without_its_old_name(self):
        broken = Recording(session=self.session, recording_type='LSL')
        broken.file.save('Anna_Becker_2.xdf', SimpleUploadedFile('Anna_Becker_2.xdf', b'XDF:kaputt'), save=True)
        export = BidsExport([self.session])
        content = zipfile.ZipFile(export.zip_file()).read('README.md').decode()
        self.assertIn('the .xdf file could not be read', content)
        self.assertNotIn('Becker', content)


class TooMuchForExcelTests(FormatCase):

    def setUp(self):
        super().setUp()
        self.trials = self.question('Einzelwerte', 'STRING')
        self.task = self.place('Aufgabe', self.trials)
        self.session = self.started(self.intro, local(2026, 3, 4, 10, 0) + timedelta(days=1))

    def refused(self):
        answer = self.client.get('/api/export/sessions/', {'file_type': 'xlsx'}, HTTP_ACCEPT_LANGUAGE='de')
        return answer.status_code == 400 and answer.data['detail'] == 'Dieser Export passt nicht in eine Excel-Datei. Wählen Sie CSV.'

    def test_a_table_beyond_the_limits_of_excel_is_refused_with_a_way_out(self):
        from unittest import mock
        with mock.patch('eeg_api.services.exports.session_export.MAX_COLUMNS', 5):
            self.assertTrue(self.refused())
            self.assertEqual(self.client.get('/api/export/sessions/').status_code, 200)

    def test_an_answer_longer_than_a_cell_of_excel_is_never_cut_off(self):
        self.answer(self.session, self.task, (self.trials, 'x' * 32_767))
        self.assertFalse(self.refused())
        self.answer(self.session, self.task, (self.trials, 'x' * 32_768))
        self.assertTrue(self.refused())
        self.assertEqual(self.table()[0]['Aufgabe - Einzelwerte'], 'x' * 32_768)
