import csv
import io
import zipfile
from datetime import date, datetime, timedelta

from django.contrib.contenttypes.models import ContentType
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from eeg_api.models import (
    BiosignalSample, BiosignalStream, DeviceInstance, DocumentConfirmation, EventSubjectAssignment, MetaDataGroupInstance,
    MetaDataValue, Modality, PresentationRun, Recording, Session, SubjectProfile, TriggerEvent,
)
from eeg_api.services.exports.csv_output import csv_text, unguarded
from eeg_api.services.exports.session_export import SessionExport
from eeg_api.services.imports.import_csv import read_table
from eeg_api.tests.fixtures import PlanMixin, TempMediaMixin

BASE = ['session_id', 'study', 'group', 'phase_order', 'page_group', 'subject', 'gender', 'age_at_session', 'start', 'location', 'notes',
        'device_setups', 'recordings', 'documents_confirmed', 'filled_at_home']


def local(*parts):
    return timezone.make_aware(datetime(*parts))


def lines_of(content):
    return list(csv.reader(io.StringIO(content.decode('utf-8-sig'), newline=''), delimiter=';'))


class ExportCase(TempMediaMixin, PlanMixin, TestCase):

    def setUp(self):
        super().setUp()
        SubjectProfile.objects.filter(pk=self.subject.pk).update(gender='F', birthday=date(2000, 3, 5))

    def place(self, name, *questions):
        form = self.form(name, *questions, required=False)
        component = self.component('METADATA_FORM', name, {'metadata_group_id': form.id})
        self.page(name, component)
        return form, component

    def answer(self, session, place, *values):
        form, component = place
        answer = self.client.post(f'/api/sessions/{session.id}/save_metadata/', {
            'group_id': form.id, 'component_id': component.id,
            'values': [{'definition_id': question.id, 'value': value} for question, value in values]}, format='json')
        self.assertEqual(answer.status_code, 200, answer.data)

    def started(self, page_group, moment, **values):
        session = Session.objects.get(pk=self.launch(self.group_a, page_group).data['id'])
        Session.objects.filter(pk=session.pk).update(start_datetime=moment, **values)
        session.refresh_from_db()
        return session


class WholeRowTests(ExportCase):

    def setUp(self):
        super().setUp()
        self.temperature, self.note = self.question('Temperatur', 'FLOAT'), self.question('Befinden', 'STRING')
        self.drinks = self.question('Getränk', 'MULTI_CHOICE', choices=['Tee', 'Kaffee'])
        self.winter_day, self.summer_day = local(2026, 3, 5, 10, 0), local(2026, 7, 6, 14, 30)
        place = self.place('Vorher', self.temperature, self.note, self.drinks)
        self.winter = self.started(self.intro, self.winter_day, notes='müde; später gestartet', location=self.location)
        self.summer = self.started(self.recording_a, self.summer_day)
        self.answer(self.winter, place, (self.temperature, '36.6'), (self.note, '- gut'), (self.drinks, ['Kaffee']))
        self.measure(self.winter, self.winter_day, 'winter.dat')
        self.measure(self.summer, self.summer_day, 'sommer.dat')
        DocumentConfirmation.objects.create(session=self.winter, component_id=1, document_name='Einwilligung',
                                            confirmed_at=self.winter_day - timedelta(minutes=5))
        Session.objects.filter(pk=self.summer.pk).update(take_home={'answered_at': '2026-07-06T18:15:00+00:00'})
        answer = self.client.get('/api/export/sessions/', {'event': self.event.id, 'layout': 'zip'})
        archive = zipfile.ZipFile(io.BytesIO(b''.join(answer.streaming_content)))
        self.files = {name: archive.read(name) for name in archive.namelist()}

    def measure(self, session, begin, file_name):
        setup = DeviceInstance.objects.create(
            session=session, final_channels={'Fz': 'GOOD', 'C3': 'NOISY', 'Cz': 'GOOD', 'Pz': 'BAD', 'Oz': 'GOOD'},
            device_snapshot={'device_model': {'name': 'Unicorn', 'manufacturer': 'g.tec'}, 'expected_channels': ['Fz', 'C3', 'Cz', 'Pz']})
        DeviceInstance.objects.filter(pk=setup.pk).update(created_at=begin + timedelta(minutes=1))
        recording = Recording(session=session, recording_type='EEG', slot_label='Ruhe-EEG', description='Augen zu', device_instance=setup,
                              metadata={'streams': [{'name': 'Cap', 'type': 'EEG', 'channel_count': 8, 'nominal_srate': 250.0,
                                                     'duration_s': 60.0}]})
        recording.file.save(file_name, ContentFile(file_name.encode()), save=True)
        stream = BiosignalStream.objects.create(session=session, modality=Modality.objects.get(identifier='HR'), unit='bpm', source='Uhr',
                                                started_at=begin, device_instance=setup)
        for seconds, value, device_time in ((1.25, 72.5, 801.5), (2.0, 80.0, None)):
            BiosignalSample.objects.create(stream=stream, timestamp=begin + timedelta(seconds=seconds), value=value,
                                           device_timestamp=device_time)
        run = PresentationRun.objects.create(session=session, playlist_name='Lieder', started_at=begin)
        for sequence, value, status, lsl_time in ((1, '11', 'confirmed', 1005.25), (2, '12', 'not_sent', None)):
            TriggerEvent.objects.create(run=run, sequence=sequence, kind='trigger', trigger_value=value, message=f'Start: Lied {sequence}',
                                        status=status, client_time=begin + timedelta(seconds=sequence, milliseconds=5),
                                        run_elapsed_s=sequence + 0.005, lsl_time=lsl_time)

    def ids(self, model, session):
        return str(model.objects.get(session=session).pk)

    def rows(self, name):
        return lines_of(self.files[name])

    def test_sessions(self):
        header, winter, summer = self.rows('sessions_wide.csv')
        self.assertEqual(header, BASE + [f'Vorher - {name}' for name in ('Temperatur', 'Befinden', 'Getränk [Tee]', 'Getränk [Kaffee]')])
        self.assertEqual(winter, [
            str(self.winter.pk), 'Test Study', 'Placebo', '1', 'Intro', 'S001', 'F', '26', '2026-03-05 10:00', 'Lab 1',
            'müde; später gestartet', '1', '1', 'Einwilligung (2026-03-05 09:55)', '', '36,6', "'- gut", '0', '1'])
        self.assertEqual(summer, [
            str(self.summer.pk), 'Test Study', 'Placebo', '2', 'Recording A', 'S001', 'F', '26', '2026-07-06 14:30', '',
            '', '1', '1', '', '2026-07-06 20:15', '', '', '', ''])

    def test_answers(self):
        base = [str(self.winter.pk), 'Test Study', 'Placebo', '1', 'Intro', 'S001', '2026-03-05 10:00', 'Vorher', 'Vorher']
        self.assertEqual(self.rows('answers_long.csv')[1:], [
            [*base, 'Temperatur', 'FLOAT', '36,6', 'runner'],
            [*base, 'Befinden', 'STRING', "'- gut", 'runner'],
            [*base, 'Getränk', 'MULTI_CHOICE', '["Kaffee"]', 'runner']])

    def test_devices(self):
        self.assertEqual(self.rows('devices.csv')[1:], [
            [str(session.pk), 'S001', 'Unicorn (g.tec)', moment, '4', '3', '2', 'C3, Pz', '']
            for session, moment in ((self.winter, '2026-03-05 10:01'), (self.summer, '2026-07-06 14:31'))])

    def test_files(self):
        expected = [[str(session.pk), 'S001', 'Ruhe-EEG', 'EEG', '', 'Unicorn (g.tec)', name, f'files/S001/{folder}/Ruhe-EEG_{name}',
                     'Augen zu', 'EEG Cap (8 ch, 250 Hz, 60.0 s)']
                    for session, folder, name in ((self.winter, '1_Intro', 'winter.dat'), (self.summer, '2_Recording_A', 'sommer.dat'))]
        self.assertEqual(self.rows('files.csv')[1:], expected)
        self.assertEqual([self.files[row[7]] for row in expected], [b'winter.dat', b'sommer.dat'])

    def test_biosignals_with_summer_and_winter_time(self):
        expected = []
        for session, first, second in ((self.winter, '2026-03-05T10:00:01.250+01:00', '2026-03-05T10:00:02.000+01:00'),
                                       (self.summer, '2026-07-06T14:30:01.250+02:00', '2026-07-06T14:30:02.000+02:00')):
            base = [str(session.pk), 'S001', self.ids(BiosignalStream, session), 'Heart rate', 'bpm', 'Uhr', 'Unicorn (g.tec)']
            expected += [[*base, first, '1,25', '72,5', '801,5'], [*base, second, '2,0', '80,0', '']]
        self.assertEqual(self.rows('biosignals.csv')[1:], expected)

    def test_markers_with_summer_and_winter_time(self):
        expected = []
        for session, first, second in ((self.winter, '2026-03-05T10:00:01.005+01:00', '2026-03-05T10:00:02.005+01:00'),
                                       (self.summer, '2026-07-06T14:30:01.005+02:00', '2026-07-06T14:30:02.005+02:00')):
            base = [str(session.pk), 'S001', self.ids(PresentationRun, session), 'Lieder']
            expected += [[*base, '1', first, '1,005', 'trigger', '11', 'Start: Lied 1', 'confirmed', '1005,25'],
                         [*base, '2', second, '2,005', 'trigger', '12', 'Start: Lied 2', 'not_sent', '']]
        self.assertEqual(self.rows('markers.csv')[1:], expected)


class FilterTests(ExportCase):

    def setUp(self):
        super().setUp()
        self.eve = self.started(self.intro, local(2026, 3, 4, 23, 30))
        self.birthday = self.started(self.recording_a, local(2026, 3, 5, 23, 30))

    def found(self, **params):
        answer = self.client.get('/api/export/sessions/', {'event': self.event.id, **params})
        header, *rows = lines_of(answer.content)
        return {int(row[0]): row[header.index('age_at_session')] for row in rows}

    def test_the_last_day_counts_until_midnight(self):
        self.assertEqual(set(self.found(date_to='2026-03-05')), {self.eve.pk, self.birthday.pk})
        self.assertEqual(set(self.found(date_to='2026-03-04')), {self.eve.pk})
        self.assertEqual(set(self.found(date_from='2026-03-05')), {self.birthday.pk})
        self.assertEqual(set(self.found(date_from='2026-03-05', date_to='2026-03-05')), {self.birthday.pk})
        self.assertEqual(self.found(date_from='2026-03-06'), {})

    def test_the_age_changes_on_the_birthday_and_both_limits_count(self):
        self.assertEqual(self.found(), {self.eve.pk: '25', self.birthday.pk: '26'})
        self.assertEqual(self.found(age_min=26, age_max=26), {self.birthday.pk: '26'})
        self.assertEqual(self.found(age_min=25, age_max=25), {self.eve.pk: '25'})
        self.assertEqual(self.found(age_min=27), {})
        SubjectProfile.objects.update(birthday=None)
        self.assertEqual(self.found(), {self.eve.pk: '', self.birthday.pk: ''})
        self.assertEqual(self.found(age_max=99), {})

    def test_more_than_five_hundred_sessions_keep_their_answers_and_files(self):
        amount = 503
        code = self.question('Code', 'STRING')
        form = self.form('Zusatz', code)
        people = SubjectProfile.objects.bulk_create(SubjectProfile(identifier=f'V{index:03}') for index in range(amount))
        sessions = Session.objects.bulk_create(
            Session(subject=person, phase=self.phase_b_intro, start_datetime=timezone.now(), snapshot={'pages': []}) for person in people)
        kind = ContentType.objects.get_for_model(Session)
        instances = MetaDataGroupInstance.objects.bulk_create(
            MetaDataGroupInstance(group=form, content_type=kind, object_id=session.pk) for session in sessions)
        MetaDataValue.objects.bulk_create(
            MetaDataValue(instance=instance, definition=code, value=f'c{instance.object_id}') for instance in instances)
        Recording.objects.bulk_create(Recording(session=session, file='recordings/x.dat') for session in sessions)
        export = SessionExport(sessions)
        self.assertEqual([row[('Zusatz', 'Code')] for row in export.rows.wide], [f'c{session.pk}' for session in sessions])
        self.assertEqual({row['recordings'] for row in export.rows.wide}, {1})


class SameFormTwiceTests(ExportCase):

    def setUp(self):
        super().setUp()
        self.stress = self.question('Stress')
        self.asked = self.place('Befinden', self.stress)

    def next_subject(self, identifier):
        self.subject = SubjectProfile.objects.create(identifier=identifier)
        EventSubjectAssignment.objects.create(event=self.event, subject=self.subject, group=self.group_a)

    def add_data(self, session, value):
        extra = MetaDataGroupInstance.objects.create(
            group=self.asked[0], content_type=ContentType.objects.get_for_model(Session), object_id=session.pk)
        MetaDataValue.objects.create(instance=extra, definition=self.stress, value=value)

    def test_additional_data_never_takes_the_column_of_the_page(self):
        first = self.started(self.intro, local(2026, 3, 5, 10, 0))
        self.answer(first, self.asked, (self.stress, '1'))
        self.add_data(first, '100')
        self.asked[0].name = 'Laune'
        self.asked[0].save()
        self.next_subject('S002')
        second = self.started(self.intro, local(2026, 3, 6, 10, 0))
        self.add_data(second, '200')
        self.answer(second, self.asked, (self.stress, '2'))
        self.next_subject('S003')
        self.add_data(self.started(self.intro, local(2026, 3, 7, 10, 0)), '300')
        content = self.client.get('/api/export/sessions/', {'event': self.event.id}).content
        header, *rows = lines_of(content)
        self.assertEqual([{name: cell for name, cell in zip(header[len(BASE):], row[len(BASE):]) if cell} for row in rows],
                         [{'Befinden - Stress': '1', 'Befinden (2) - Stress': '100'}, {'Laune - Stress': '2', 'Laune (2) - Stress': '200'},
                          {'Laune (2) - Stress': '300'}])
        data = self.client.get('/api/analysis/study/', {'event': self.event.id}).data['questions']['questions']
        self.assertEqual({entry['form']: entry['total']['mean'] for entry in data},
                         {'Befinden': 1, 'Befinden (2)': 100, 'Laune': 2, 'Laune (2)': 250})
        report = self.client.get(f'/api/sessions/{second.pk}/report/').data['metadata_groups']
        self.assertEqual([(form['group_name'], form['answers'][0]['answer']) for form in report], [('Laune', '2'), ('Laune (2)', '200')])
        back = self.client.post('/api/import/answers/', {
            'file': SimpleUploadedFile('export.csv', content), 'dry_run': '0', 'mode': 'overwrite'}, format='multipart').data
        self.assertEqual((back['summary']['unchanged'], back['summary']['changes']), (3, 0))

    def test_an_answer_of_the_first_release_keeps_the_column_of_its_page(self):
        session = self.started(self.intro, local(2026, 3, 5, 10, 0))
        self.add_data(session, '100')
        self.answer(session, self.asked, (self.stress, '1'))
        MetaDataGroupInstance.objects.exclude(component=None).update(component=None)
        header, row = lines_of(self.client.get('/api/export/sessions/', {'event': self.event.id}).content)
        self.assertEqual({name: row[header.index(name)] for name in header[len(BASE):]},
                         {'Befinden - Stress': '1', 'Befinden (2) - Stress': '100'})

    def test_an_answer_without_a_place_keeps_the_column_of_older_exports_after_its_form_was_renamed(self):
        session = self.started(self.intro, local(2026, 3, 5, 10, 0))
        self.answer(session, self.asked, (self.stress, '1'))
        MetaDataGroupInstance.objects.update(component=None)
        self.asked[0].name = 'Laune'
        self.asked[0].save()
        header = lines_of(self.client.get('/api/export/sessions/', {'event': self.event.id}).content)[0]
        report = self.client.get(f'/api/sessions/{session.pk}/report/').data['metadata_groups']
        self.assertEqual((header[len(BASE):], report[0]['group_name']), (['Laune - Stress'], 'Befinden'))


class TextInCellsTests(SimpleTestCase):

    ANSWERS = ['=1+1', '+49 170', '- nichts', '@home', "'=x", "'", "it's", '-5', '+1,5', '-', '1.5', '007', 'a;b', 'a,b', 'zwei\nZeilen',
               'Er sagte "ja"']

    def test_every_answer_comes_back_through_a_file_of_our_own(self):
        for delimiter in (';', ','):
            text = csv_text(['id', '=Frage', 'Zahl'], [[index, answer, 1.5] for index, answer in enumerate(self.ANSWERS)], delimiter)
            header, rows, found = read_table(text.encode('utf-8'))
            self.assertEqual((header, found), (['id', '=Frage', 'Zahl'], delimiter))
            self.assertEqual([values['=Frage'] for _line, values in rows], self.ANSWERS)
            self.assertEqual({values['Zahl'] for _line, values in rows}, {'1,5' if delimiter == ';' else '1.5'})

    def test_no_text_cell_can_start_a_formula(self):
        for start in ('=', '+', '-', '@', '\t', '\r'):
            for quotes in ('', "'", "''"):
                answer = f'{quotes}{start}HYPERLINK("http://x")'
                cell = next(csv.reader(io.StringIO(csv_text([answer]).lstrip('\ufeff'), newline=''), delimiter=';'))[0]
                self.assertEqual((cell[0], unguarded(cell)), ("'", answer))


class OwnFileBackTests(ExportCase):

    def setUp(self):
        super().setUp()
        self.weight, self.note = self.question('Gewicht', 'FLOAT'), self.question('Notiz', 'STRING')
        self.drinks = self.question('Getränk', 'MULTI_CHOICE', choices=['Tee', 'Kaffee', 'Sonstiges [bitte angeben]'])
        self.order = self.question('Rangfolge', 'RANKING', choices=['Rot', 'Grün', 'Blau'])
        self.when, self.yes = self.question('Wann', 'DATE'), self.question('Nüchtern', 'BOOLEAN')
        place = self.place('Fragen', self.weight, self.note, self.drinks, self.order, self.when, self.yes)
        self.session = self.started(self.intro, local(2026, 3, 5, 10, 0), notes='=später')
        self.answer(self.session, place, (self.weight, '72.125'), (self.note, '=1+1'), (self.drinks, ['Tee', 'Sonstiges [bitte angeben]']),
                    (self.order, ['Blau', 'Rot', 'Grün']), (self.when, '2026-03-04'), (self.yes, 'false'))

    def read(self, content, mode):
        answer = self.client.post('/api/import/answers/', {
            'file': SimpleUploadedFile('export.csv', content, content_type='text/csv'), 'dry_run': '0', 'mode': mode}, format='multipart')
        self.assertEqual(answer.status_code, 200, answer.data)
        return answer.data

    def test_an_unchanged_export_changes_nothing(self):
        before = list(MetaDataValue.objects.order_by('pk').values_list('pk', 'definition_id', 'value'))
        for delimiter in ('semicolon', 'comma'):
            content = self.client.get('/api/export/sessions/', {'event': self.event.id, 'delimiter': delimiter}).content
            for mode in ('fill', 'overwrite'):
                with self.subTest(delimiter=delimiter, mode=mode):
                    result = self.read(content, mode)
                    self.assertEqual((result['summary']['unchanged'], result['summary']['changes'], result['summary']['error']), (1, 0, 0))
                    self.assertEqual((result['ignored_columns'], result['rows'][0]['notes']), ([], []))
                    self.assertEqual(list(MetaDataValue.objects.order_by('pk').values_list('pk', 'definition_id', 'value')), before)
        self.assertEqual(Session.objects.get(pk=self.session.pk).notes, '=später')

    def test_one_corrected_cell_is_one_change(self):
        content = self.client.get('/api/export/sessions/', {'event': self.event.id}).content
        self.assertIn(b';72,125;', content)
        result = self.read(content.replace(b';72,125;', b';71,5;'), 'overwrite')
        self.assertEqual(result['summary']['changes'], 1)
        self.assertEqual(MetaDataValue.objects.get(definition=self.weight).value, '71.5')
