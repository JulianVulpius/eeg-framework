from datetime import date, timedelta

from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (
    Event, EventRole, EventStaffAssignment, EventSubjectAssignment, MetaDataGroupInstance, MetaDataValue, Role,
    Session, SubjectProfile,
)
from eeg_api.tests.fixture_files import csv_file
from eeg_api.tests.fixture_studies import ImportFixture, RegistryFixture
from eeg_api.tests.fixtures import login, make_user


def codes(row):
    return [entry['code'] for entry in row['errors']]


class SubjectRulesTests(ImportFixture, TestCase):

    HEADER = 'identifier;gender;birthday;firstname;lastname\n'
    FIELDS = ('gender', 'birthday', 'firstname', 'lastname')

    def setUp(self):
        super().setUp()
        self.known = {'gender': 'F', 'birthday': date(1990, 5, 1), 'firstname': 'Anna', 'lastname': 'Alt'}
        SubjectProfile.objects.create(identifier='P10', **self.known)

    def stored(self, identifier='P10'):
        return SubjectProfile.objects.filter(identifier=identifier).values(*self.FIELDS).get()

    def test_fill_keeps_what_is_known_and_overwrite_replaces_it(self):
        other = self.HEADER + 'P10;m;02.06.1991;Berta;Neu\n'
        row = self.post('subjects', other, dry_run=0).data['rows'][0]
        self.assertEqual((row['status'], [note['params']['field'] for note in row['notes']]), ('unchanged', list(self.FIELDS)))
        self.assertEqual({note['code'] for note in row['notes']}, {'field_kept'})
        self.assertEqual(self.stored(), self.known)
        done = self.post('subjects', other, dry_run=0, mode='overwrite').data
        self.assertEqual((done['summary']['update'], done['summary']['changes']), (1, 4))
        renewed = {'gender': 'M', 'birthday': date(1991, 6, 2), 'firstname': 'Berta', 'lastname': 'Neu'}
        self.assertEqual(self.stored(), renewed)
        self.post('subjects', self.HEADER + 'P10;;;;\n', dry_run=0, mode='overwrite')
        self.assertEqual(self.stored(), renewed)

    def test_fill_completes_only_the_empty_fields(self):
        SubjectProfile.objects.create(identifier='P11', gender='O', lastname='')
        self.post('subjects', self.HEADER + 'P11;m;02.06.1991;;Neu\n', dry_run=0)
        self.assertEqual(self.stored('P11'), {'gender': 'O', 'birthday': date(1991, 6, 2), 'firstname': None, 'lastname': 'Neu'})

    def test_upper_and_lower_case_name_the_same_subject(self):
        before = SubjectProfile.objects.count()
        result = self.post('subjects', 'identifier;gender\np10;m\nP10;o\nsub-P10;o\n', dry_run=0, mode='overwrite').data
        self.assertEqual([(row['status'], codes(row)) for row in result['rows']],
                         [('ok', []), ('error', ['identifier_twice']), ('error', ['identifier_twice'])])
        self.assertEqual((SubjectProfile.objects.count(), self.stored()['gender']), (before, 'M'))

    def test_a_birthday_in_the_future_is_refused(self):
        tomorrow, today = timezone.localdate() + timedelta(days=1), timezone.localdate()
        text = f'identifier;birthday\nP20;{tomorrow}\nP10;{tomorrow}\nP21;{today}\n'
        rows = self.post('subjects', text, dry_run=0, mode='overwrite').data['rows']
        self.assertEqual([codes(row) for row in rows], [['birthday_invalid'], ['birthday_invalid'], []])
        self.assertFalse(SubjectProfile.objects.filter(identifier='P20').exists())
        self.assertEqual((self.stored()['birthday'], self.stored('P21')['birthday']), (date(1990, 5, 1), today))


class AnswerRulesTests(ImportFixture, TestCase):

    def setUp(self):
        super().setUp()
        self.other = SubjectProfile.objects.create(identifier='S002')
        EventSubjectAssignment.objects.create(event=self.event, subject=self.other, group=self.group_a)

    def test_number_and_identifier_must_belong_together(self):
        text = f'session_id;subject;Fragebogen - Alter\n{self.session.id};S002;31\n{self.session.id};S999;32\n'
        rows = self.post('answers', text, dry_run=0, mode='overwrite').data['rows']
        self.assertEqual([codes(row) for row in rows], [['session_subject_mismatch']] * 2)
        self.assertEqual(rows[0]['errors'][0]['params'], {'id': str(self.session.id), 'owner': 'S001', 'subject': 'S002'})
        self.assertFalse(MetaDataValue.objects.exists())

    def test_the_first_of_two_rows_for_one_session_counts(self):
        text = ('session_id;subject;page_group;Fragebogen - Alter\n'
                f'{self.session.id};S001;;31\n{self.session.id};S001;;99\n;S001;Intro;98\n')
        rows = self.post('answers', text, dry_run=0, mode='overwrite').data['rows']
        self.assertEqual([codes(row) for row in rows], [[], ['session_twice'], ['session_twice']])
        self.assertEqual(self.answers(), {'Alter': '31'})

    def test_one_new_session_for_two_rows_of_the_same_subject(self):
        text = 'subject;group;page_group;Fragebogen - Alter\nS002;Placebo;Intro;31\nS002;Placebo;Intro;99\n'
        rows = self.post('answers', text, dry_run=0, create_sessions=1).data['rows']
        self.assertEqual([codes(row) for row in rows], [[], ['session_twice']])
        self.assertEqual(self.answers(Session.objects.get(subject=self.other)), {'Alter': '31'})


class ImportScopeTests(ImportFixture, TestCase):

    def test_new_sessions_only_where_the_study_role_allows_it(self):
        importing = Role.objects.create(name='Importieren', permissions={'import': 'edit'})
        user = make_user('gina', ['analyst'], roles=[importing])
        role = EventRole.objects.create(event=self.event, name='Führt A durch', permissions={'sessions': 'edit'})
        EventStaffAssignment.objects.create(user=user, role=role, event_group=self.group_a)
        paper = SubjectProfile.objects.create(identifier='P20')
        for group in (self.group_a, self.group_b):
            EventSubjectAssignment.objects.create(event=self.event, subject=paper, group=group)
        text = 'subject;group;page_group;Fragebogen - Alter\nP20;Placebo;Intro;55\nP20;Standard;Intro;56\n'
        result = self.post('answers', text, client=login(user), dry_run=0, create_sessions=1)
        self.assertEqual(result.status_code, 200, result.data)
        self.assertEqual([codes(row) for row in result.data['rows']], [[], ['no_right_create']])
        session = Session.objects.get(subject=paper)
        self.assertEqual((session.phase, self.answers(session)), (self.phase_a_intro, {'Alter': '55'}))


class TableRowRightsTests(RegistryFixture, TestCase):

    def setUp(self):
        super().setUp()
        self.kinds = {model: self.allow(model) for model in ('event', 'location')}
        self.other = Event.objects.create(name='Fremde Studie')
        self.role = Role.objects.create(name='Importieren', permissions={'import': 'edit', 'metadata': 'delete'})

    def send(self, client, model, text):
        return client.post('/api/import/table-forms/', {'file': csv_file(text), 'model': model, 'group_id': str(self.form.id),
                                                        'dry_run': '0'}, format='multipart')

    def test_a_table_without_the_right_stays_as_it_is(self):
        client = login(make_user('gina', roles=[self.role]))
        text = 'name;Valenz\nLab 1;positiv\n'
        self.assertEqual(self.send(client, 'location', text).status_code, 403)
        self.assertFalse(MetaDataGroupInstance.objects.exists())
        self.role.permissions = {**self.role.permissions, 'masterdata': 'edit'}
        self.role.save()
        self.assertEqual(self.send(client, 'location', text).data['summary']['ok'], 1)

    def test_a_study_role_changes_only_the_row_of_its_study(self):
        user = make_user('gina', roles=[self.role])
        role = EventRole.objects.create(event=self.event, name='Leitung', permissions={'studies': 'edit'})
        EventStaffAssignment.objects.create(user=user, role=role)
        result = self.send(login(user), 'event', 'name;Valenz\nTest Study;positiv\nFremde Studie;negativ\n')
        self.assertEqual(result.status_code, 200, result.data)
        self.assertEqual([codes(row) for row in result.data['rows']], [[], ['no_right_row']])
        saved = MetaDataGroupInstance.objects.filter(content_type=ContentType.objects.get_for_model(Event))
        self.assertEqual([(form.object_id, form.values.get().value) for form in saved], [(self.event.id, 'positiv')])
