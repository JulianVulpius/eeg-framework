import json
from datetime import timedelta
from unittest import mock

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from eeg_api.models import (
    AuditLogEntry, EventRole, EventStaffAssignment, EventSubjectAssignment, MetaDataGroupInstance, MetaDataValue,
    Recording, Role, Session, SubjectProfile,
)
from eeg_api.services.imports.import_columns import friendly, options_in
from eeg_api.services.imports.import_csv import parse_gender
from eeg_api.tests.fixture_studies import ImportFixture
from eeg_api.tests.fixtures import login, make_user
from eeg_api.tests.imports.test_import_rules import codes


class WaysOfWritingTests(SimpleTestCase):

    def test_common_ways_of_writing_are_understood(self):
        yes_no = {'expected_data_type': 'BOOLEAN'}
        self.assertEqual([friendly(yes_no, text) for text in ('Y', 'j', 'N', 'Ja', 'nein', 'vielleicht')],
                         ['true', 'true', 'false', 'true', 'false', 'vielleicht'])
        side = {'expected_data_type': 'CHOICE', 'choices': ['rechts', 'links', 'Links']}
        self.assertEqual([friendly(side, text) for text in ('Rechts', 'RECHTS.', 'links', 'LINKS', 'oben')],
                         ['rechts', 'rechts', 'links', 'LINKS', 'oben'])
        self.assertEqual([parse_gender(text) for text in ('weibl.', 'männl.', 'W', 'divers')], ['F', 'M', 'F', 'O'])

    def test_several_options_in_one_cell_only_when_every_one_is_known(self):
        drinks = ['Kaffee', 'Kaffee, schwarz', 'Tee']
        self.assertEqual(options_in('kaffee, schwarz, Tee', drinks), ['Kaffee, schwarz', 'Tee'])
        self.assertEqual(options_in('Tee;Kaffee', drinks), ['Tee', 'Kaffee'])
        for text in ('Tee, Kakao', 'Tee Kaffee', 'Tee, Tee', 'Teekanne'):
            self.assertIsNone(options_in(text, drinks), text)
        self.assertEqual(friendly({'expected_data_type': 'MULTI_CHOICE', 'choices': drinks}, 'A1'), 'A1')


class MappingTests(ImportFixture, TestCase):

    def columns(self, response):
        return {entry['name']: entry for entry in response.data['columns']['columns']}

    def test_a_missing_column_names_the_choices_and_the_assignment_repairs_it(self):
        text = 'Laufnummer;Geschl.;Lieblingsfarbe\nP30;weibl.;blau\n'
        refused = self.post('subjects', text)
        self.assertEqual((refused.status_code, refused.data['code']), (400, 'need_subject_column'))
        self.assertEqual(set(self.columns(refused)), {'Laufnummer', 'Lieblingsfarbe'})
        self.assertEqual(self.columns(refused)['Laufnummer']['example'], 'P30')
        self.assertTrue(refused.data['columns']['missing'])
        mapped = self.post('subjects', text, columns=json.dumps({'Laufnummer': 'subject', 'Lieblingsfarbe': ''}), dry_run=0)
        self.assertEqual((mapped.status_code, mapped.data['summary']['create']), (200, 1), mapped.data)
        self.assertEqual(SubjectProfile.objects.get(identifier='P30').gender, 'F')

    def test_a_survey_with_the_same_wording_gets_a_proposal_and_one_appointment_for_all_rows(self):
        text = 'Ihr Code;Alter;Stimmung?;Zeitstempel\nS001;31;Gut;1.1.2026\n'
        first = self.post('answers', text, event=self.event.id)
        columns = self.columns(first)
        self.assertEqual({name: entry['target'] for name, entry in columns.items()},
                         {'Ihr Code': 'subject', 'Alter': 'Fragebogen - Alter', 'Stimmung?': 'Fragebogen - Stimmung', 'Zeitstempel': ''})
        self.assertEqual({name for name, entry in columns.items() if entry['suggested']}, {'Ihr Code', 'Alter', 'Stimmung?'})
        phases = first.data['columns']['phases']
        self.assertIn('Intro', [phase['name'] for phase in phases])
        mapping = json.dumps({name: entry['target'] for name, entry in columns.items()})
        done = self.post('answers', text, event=self.event.id, columns=mapping, page_group=self.intro.id, dry_run=0)
        self.assertEqual([codes(row) for row in done.data['rows']], [[]], done.data)
        self.assertEqual(self.answers(), {'Alter': '31', 'Stimmung': 'gut'})

    def test_two_columns_cannot_mean_the_same(self):
        response = self.post('subjects', 'a;b\nP1;P2\n', columns=json.dumps({'a': 'subject', 'b': 'subject'}))
        self.assertEqual((response.status_code, response.data['code'], response.data['params']), (400, 'column_twice', {'column': 'subject'}))
        broken = self.post('subjects', 'a\nP1\n', columns='[1')
        self.assertEqual((broken.status_code, broken.data['code']), (400, 'mapping_invalid'))

    def test_the_table_per_subject_is_refused_with_a_reason(self):
        text = self.client.get('/api/export/sessions/', {'layout': 'subject', 'event': self.event.id}).content.decode('utf-8-sig')
        response = self.post('answers', text, event=self.event.id)
        self.assertEqual((response.status_code, response.data['code'], response.data['columns']), (400, 'per_subject_table', {}))

    def test_known_files_ask_for_nothing(self):
        text = f'session_id;subject;page_group;start;phase_order;Fragebogen - Alter\n{self.session.id};S001;Intro;x;1;31\n'
        self.assertEqual(self.post('answers', text, event=self.event.id).data['columns']['columns'], [])

    def test_a_column_that_only_another_import_uses_is_named(self):
        check = self.post('subjects', 'Kennung;Geschlecht;Bemerkung;Datum\nP1;w;hört schlecht;24.12.2026\n').data
        self.assertEqual(check['ignored_columns'], ['Bemerkung', 'Datum'])
        self.assertEqual([column['name'] for column in check['columns']['columns']], ['Bemerkung', 'Datum'])

    def test_names_are_only_offered_with_the_right_to_personal_data(self):
        role = Role.objects.create(name='Listen', permissions={'import': 'edit', 'subjects': 'edit'})
        client = login(make_user('lea', [], roles=[role]))
        refused = self.post('subjects', 'x\nP1\n', client=client)
        self.assertEqual(refused.data['columns']['fields'], ['subject', 'gender', 'study', 'group'])

    def test_one_group_of_the_subject_is_enough_to_find_the_appointment(self):
        paper = SubjectProfile.objects.create(identifier='S009')
        EventSubjectAssignment.objects.create(event=self.event, subject=paper, group=self.group_b)
        text = 'subject;page_group;Fragebogen - Alter\nS009;Intro;31\nS009;Introo;31\n'
        rows = self.post('answers', text, event=self.event.id, create_sessions=1, dry_run=0).data['rows']
        self.assertEqual([codes(row) for row in rows], [[], ['phase_unknown']])
        self.assertIn('Intro', rows[1]['errors'][0]['params']['known'])
        self.assertEqual(Session.objects.get(subject=paper).phase, self.phase_b_intro)


class OldAndNewTests(ImportFixture, TestCase):

    TEXT = 'session_id;Fragebogen - Alter;Fragebogen - Stimmung;notes\n{id};{age};gut;{notes}\n'

    def fill(self, age, notes='', **options):
        return self.post('answers', self.TEXT.format(id=self.session.id, age=age, notes=notes), **options).data

    def test_every_change_is_named_with_both_values(self):
        self.fill(31, 'ruhig', dry_run=0)
        check = self.fill(32, 'laut', mode='overwrite')
        row = check['rows'][0]
        self.assertEqual(row['details'], [{'name': 'Fragebogen - Alter', 'old': '31', 'new': '32'},
                                          {'name': 'notes', 'field': True, 'old': 'ruhig', 'new': 'laut'}])
        self.assertEqual((row['replaced'], check['summary']['replaced'], check['summary']['changes']), (2, 2, 2))
        fresh = self.fill(31)
        self.assertEqual((fresh['rows'][0]['details'], fresh['summary']['replaced']), ([], 0))

    def test_subjects_show_the_old_field_too(self):
        SubjectProfile.objects.create(identifier='P40', gender='M')
        row = self.post('subjects', 'identifier;gender\nP40;f\nP41;f\n', mode='overwrite').data['rows']
        self.assertEqual([entry['details'] for entry in row],
                         [[{'name': 'gender', 'field': True, 'new': 'F', 'old': 'M'}], [{'name': 'gender', 'field': True, 'new': 'F', 'old': ''}]])

    def test_rows_with_mistakes_come_back_as_they_were(self):
        text = f'Nr;session_id;Fragebogen - Alter\nA;{self.session.id};alt\nB;999999;3\n'
        failed = self.post('answers', text, failed_rows=1, dry_run=0).data
        self.assertEqual(failed['header'], ['Nr', 'session_id', 'Fragebogen - Alter'])
        self.assertEqual([row['cells'] for row in failed['rows']], [['A', str(self.session.id), 'alt'], ['B', '999999', '3']])
        self.assertEqual([codes(row) for row in failed['rows']], [['value_invalid'], ['session_unknown']])
        self.assertFalse(MetaDataValue.objects.exists())
        again = self.post('answers', f'session_id;Fragebogen - Alter;Hinweis vom Import\n{self.session.id};31;Fehler\n', dry_run=0).data
        self.assertEqual((again['summary']['ok'], again['ignored_columns']), (1, []))

    def test_the_other_line_is_named(self):
        rows = self.post('subjects', 'identifier\nP1\nP2\np1\n').data['rows']
        self.assertEqual(rows[2]['errors'][0]['params'], {'line': '2'})


class UndoTests(ImportFixture, TestCase):

    def undo(self, kind, done, client=None):
        return (client or self.client).post(f'/api/import/{kind}/undo/', {'undo': done['undo']}, format='json')

    def fill(self, age, **options):
        text = f'session_id;Fragebogen - Alter;notes\n{self.session.id};{age};laut\n'
        return self.post('answers', text, dry_run=0, **options).data

    def test_new_and_replaced_answers_go_back(self):
        self.assertEqual(self.post('answers', f'session_id;Fragebogen - Alter\n{self.session.id};31\n').data['undo'], '')
        first = self.fill(31)
        second = self.fill(32, mode='overwrite')
        self.assertEqual(self.undo('answers', second).data, {'values': 1, 'sessions': 0, 'subjects': 0, 'assignments': 0, 'kept': 0, 'kept_names': []})
        self.assertEqual(self.answers(), {'Alter': '31'})
        self.assertEqual(self.undo('answers', first).data['values'], 2)
        self.session.refresh_from_db()
        self.assertEqual((self.answers(), self.session.notes, MetaDataGroupInstance.objects.count()), ({}, '', 0))
        entry = AuditLogEntry.objects.filter(action='import').first()
        self.assertEqual(entry.details['undone']['values'], 2)

    def test_what_somebody_changed_since_then_stays(self):
        done = self.fill(31)
        MetaDataValue.objects.filter(definition=self.age).update(value='40')
        result = self.undo('answers', done).data
        self.assertEqual((result['values'], result['kept'], result['kept_names']), (1, 1, ['Alter']))
        self.assertEqual(self.answers(), {'Alter': '40'})
        done = self.fill(32, mode='overwrite')
        Session.objects.filter(pk=self.session.pk).update(notes='sehr laut')
        result = self.undo('answers', done).data
        self.assertEqual((result['values'], result['kept_names']), (1, [f'#{self.session.pk}']))
        self.assertEqual((self.answers(), Session.objects.get(pk=self.session.pk).notes), ({'Alter': '40'}, 'sehr laut'))

    def test_created_sessions_go_only_while_nothing_was_added(self):
        text, names = 'subject;group;page_group;Fragebogen - Alter\n', ('S101', 'S102', 'S103', 'S104')
        for name in names:
            person = SubjectProfile.objects.create(identifier=name)
            EventSubjectAssignment.objects.create(event=self.event, subject=person, group=self.group_a)
            text += f'{name};Placebo;Intro;31\n'
        done = self.post('answers', text, dry_run=0, create_sessions=1).data
        created = Session.objects.filter(subject__identifier__in=names)
        Recording.objects.create(session=created.get(subject__identifier='S102'), recording_type='EEG', file='x.csv')
        created.filter(subject__identifier='S103').update(finished_at=timezone.now())
        created.filter(subject__identifier='S104').update(take_home={'key': 'x'})
        result = self.undo('answers', done).data
        self.assertEqual((result['sessions'], result['kept_names']), (1, ['S102 · Intro', 'S103 · Intro', 'S104 · Intro']))
        self.assertEqual(set(created.values_list('subject__identifier', flat=True)), {'S102', 'S103', 'S104'})

    def test_created_subjects_go_and_known_ones_get_their_old_values(self):
        for name, gender in (('P50', 'M'), ('P54', 'M'), ('P55', 'F')):
            SubjectProfile.objects.create(identifier=name, gender=gender)
        text = ('identifier;gender;birthday;study;group\nP50;f;;Test Study;Placebo\nP51;f;1.2.2000;Test Study;Placebo\nP52;f;;;\n'
                'P53;f;;;\nP54;f;;;\nP55;f;;Test Study;Placebo\n')
        done = self.post('subjects', text, dry_run=0, mode='overwrite').data
        people = SubjectProfile.objects.filter(identifier__startswith='P5')
        people.filter(identifier__in=('P52', 'P54')).update(gender='O')
        people.filter(identifier='P53').update(user=make_user('p53', []))
        self.make_session(subject=people.get(identifier='P55'))
        result = self.undo('subjects', done).data
        self.assertEqual((result['subjects'], result['values'], result['assignments'], result['kept_names']),
                         (1, 1, 1, ['P54', 'P55', 'P52', 'P53']))
        self.assertEqual(dict(people.values_list('identifier', 'gender')),
                         {'P50': 'M', 'P52': 'O', 'P53': 'F', 'P54': 'O', 'P55': 'F'})
        self.assertEqual([entry.subject.identifier for entry in EventSubjectAssignment.objects.filter(subject__in=people)], ['P55'])

    def test_only_the_same_person_and_only_for_a_day(self):
        done = self.fill(31)
        other = login(make_user('zoe', [], roles=[Role.objects.create(name='Alles', permissions={'import': 'edit', 'sessions': 'edit'})]))
        changed = {**done, 'undo': done['undo'][:-2] + 'xx'}
        for response in (self.undo('answers', done, other), self.undo('subjects', done), self.undo('answers', changed), self.undo('answers', {'undo': None})):
            self.assertEqual((response.status_code, response.data['code']), (400, 'undo_gone'))
        with mock.patch('time.time', return_value=(timezone.now() + timedelta(days=2)).timestamp()):
            self.assertEqual(self.undo('answers', done).status_code, 400)
        self.assertEqual(self.answers(), {'Alter': '31'})

    def test_a_right_lost_since_then_protects_the_sessions(self):
        importing = Role.objects.create(name='Importieren', permissions={'import': 'edit'})
        user = make_user('gina', ['analyst'], roles=[importing])
        role = EventRole.objects.create(event=self.event, name='Führt durch', permissions={'sessions': 'edit'})
        staff = EventStaffAssignment.objects.create(user=user, role=role)
        done = self.fill(31, client=login(user))
        staff.delete()
        result = self.undo('answers', done, login(user))
        self.assertIn(result.status_code, (200, 403))
        self.assertEqual(self.answers(), {'Alter': '31'})


class PaperTemplateTests(ImportFixture, TestCase):

    def rows(self, **params):
        response = self.client.get('/api/import/answers/template/', {'event': self.event.id, **params})
        lines = response.content.decode('utf-8-sig').splitlines()
        return lines[0].split(';'), [line.split(';')[:6] for line in lines[1:]]

    def test_missing_sessions_are_in_it_only_when_they_will_be_created(self):
        header, rows = self.rows()
        self.assertNotIn('start', header)
        self.assertEqual(len(rows), 1)
        header, rows = self.rows(create_sessions=1, group=self.group_a.id)
        self.assertEqual(header[:6], ['session_id', 'subject', 'study', 'group', 'page_group', 'start'])
        self.assertEqual([row[:5] for row in rows], [[str(self.session.id), 'S001', 'Test Study', 'Placebo', 'Intro'],
                                                     ['', 'S001', 'Test Study', 'Placebo', 'Recording A']])
        self.assertTrue(rows[0][5])
        self.assertEqual(rows[1][5], '')

    def test_filled_in_it_creates_the_sessions(self):
        response = self.client.get('/api/import/answers/template/', {'event': self.event.id, 'create_sessions': 1, 'group': self.group_b.id})
        lines = response.content.decode('utf-8-sig').splitlines()
        lines[1] = lines[1].replace(';Intro;;', ';Intro;24.12.2026;', 1)
        done = self.post('answers', '\n'.join(lines), dry_run=0, create_sessions=1, event=self.event.id).data
        self.assertEqual((done['summary']['create'], done['summary']['error'], done['summary']['unchanged']), (1, 0, 1), done)
        self.assertEqual(done['rows'][1]['notes'][0]['code'], 'row_empty')
        self.assertEqual([s.phase for s in Session.objects.filter(phase__event_group=self.group_b)], [self.phase_b_intro])
