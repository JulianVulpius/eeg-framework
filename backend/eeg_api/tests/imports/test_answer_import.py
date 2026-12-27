import json

from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (
    AuditLogEntry, EntityMetaDataRegistry, EventRole, EventStaffAssignment, EventSubjectAssignment,
    MetaDataDefinition, MetaDataGroup, MetaDataGroupCategory, MetaDataGroupDefinition, MetaDataGroupInstance, Role,
    Session, SubjectProfile,
)
from eeg_api.tests.fixture_studies import ImportFixture
from eeg_api.tests.fixtures import login, make_user


class AnswerImportTests(ImportFixture, TestCase):

    HEADER = ('session_id;subject;page_group;Fragebogen - Alter;Fragebogen - Raucher;Fragebogen - Stimmung;'
              'Fragebogen - Farben [Rot];Fragebogen - Farben [Blau];Fragebogen - Farben [Gruen];Unbekannt\n')

    def test_check_first_then_import_with_ranking_and_ignored_columns(self):
        text = self.HEADER + f'{self.session.id};S001;Intro;31;ja;gut;2;1;3;x\n'
        check = self.post('answers', text)
        self.assertEqual(check.status_code, 200, check.data)
        self.assertTrue(check.data['dry_run'])
        self.assertEqual((check.data['summary']['ok'], check.data['summary']['changes']), (1, 4))
        self.assertEqual(check.data['ignored_columns'], ['Unbekannt'])
        self.assertEqual(self.answers(), {})

        done = self.post('answers', text, dry_run=0)
        self.assertFalse(done.data['dry_run'])
        self.assertEqual(self.answers(), {'Alter': '31', 'Raucher': 'true', 'Stimmung': 'gut',
                                          'Farben': json.dumps(['Blau', 'Rot', 'Gruen'])})
        self.assertTrue(AuditLogEntry.objects.filter(action='import', target_label='Import (answers)').exists())

        again = self.post('answers', text)
        self.assertEqual(again.data['summary']['unchanged'], 1)

    def test_fill_keeps_answers_overwrite_replaces_them(self):
        self.post('answers', self.HEADER + f'{self.session.id};S001;Intro;31;;;;;;\n', dry_run=0)
        text = self.HEADER + f'{self.session.id};S001;Intro;40;nein;;;;;\n'
        self.post('answers', text, dry_run=0)
        self.assertEqual(self.answers(), {'Alter': '31', 'Raucher': 'false'})
        self.post('answers', text, dry_run=0, mode='overwrite')
        self.assertEqual(self.answers()['Alter'], '40')

    def test_rows_with_problems_are_skipped(self):
        text = (self.HEADER
                + f'{self.session.id};S001;Intro;31;ja;super;;;;\n'
                + '99999;S001;Intro;31;;;;;;\n'
                + ';S001;Intro;;;;1;1;3;\n')
        result = self.post('answers', text, dry_run=0).data
        self.assertEqual(result['summary']['error'], 3)
        self.assertEqual([r['line'] for r in result['rows']], [2, 3, 4])
        self.assertEqual(result['rows'][0]['errors'][0]['code'], 'value_invalid')
        self.assertIn('Stimmung', result['rows'][0]['errors'][0]['text'])
        self.assertEqual(self.answers(), {})

    def test_missing_sessions_can_be_created_from_paper_questionnaires(self):
        paper = SubjectProfile.objects.create(identifier='P20')
        EventSubjectAssignment.objects.create(event=self.event, subject=paper, group=self.group_b)
        text = 'subject;group;page_group;start;Fragebogen - Alter\nP20;Standard;Intro;10.11.2026 09:30;55\n'
        refused = self.post('answers', text, dry_run=0).data
        self.assertEqual(refused['summary']['error'], 1)
        self.assertEqual(refused['rows'][0]['errors'][0]['code'], 'session_not_found')
        created = self.post('answers', text, dry_run=0, create_sessions=1).data
        self.assertEqual((created['summary']['ok'], created['summary']['create']), (1, 1))
        session = Session.objects.get(subject=paper, phase=self.phase_b_intro)
        self.assertEqual(timezone.localtime(session.start_datetime).strftime('%Y-%m-%d %H:%M'), '2026-11-10 09:30')
        self.assertTrue(session.snapshot)
        self.assertEqual(self.answers(session), {'Alter': '55'})

    def test_template_lists_the_sessions_and_question_columns(self):
        response = self.client.get('/api/import/answers/template/', {'event': self.event.id})
        lines = response.content.decode('utf-8-sig').splitlines()
        self.assertTrue(lines[0].startswith('session_id;subject;study;group;page_group;Fragebogen - Alter'))
        self.assertIn('Fragebogen - Farben [Gruen]', lines[0])
        self.assertTrue(lines[1].startswith(f'{self.session.id};S001;Test Study;Placebo;Intro'))
        self.assertEqual(self.client.get('/api/import/answers/template/').status_code, 400)

    def test_rights(self):
        analyst = login(make_user('ana', ['analyst']))
        text = self.HEADER + f'{self.session.id};S001;Intro;31;;;;;;\n'
        self.assertEqual(self.post('answers', text, client=analyst).status_code, 403)
        missing = self.client.post('/api/import/answers/', {}, format='multipart').data
        self.assertEqual((missing['error_code'], missing['code']), ('IMPORT_FILE', 'file_missing'))

    def test_a_group_role_imports_only_into_its_group(self):
        role = EventRole.objects.create(event=self.event, name='Runs A', permissions={'sessions': 'edit'})
        importing = Role.objects.create(name='Importieren', permissions={'import': 'edit'})
        user = make_user('gina', ['analyst'], roles=[importing])
        EventStaffAssignment.objects.create(user=user, role=role, event_group=self.group_a)
        in_b = self.make_session(phase=self.phase_b_intro)
        text = f'session_id;Fragebogen - Alter\n{self.session.id};31\n{in_b.id};32\n'
        result = self.post('answers', text, client=login(user), dry_run=0)
        self.assertEqual(result.status_code, 200, result.data)
        self.assertEqual([r['status'] for r in result.data['rows']], ['ok', 'error'])
        self.assertEqual(result.data['rows'][1]['errors'][0]['code'], 'no_right_session')
        self.assertEqual(self.answers(), {'Alter': '31'})


class SessionFormImportTests(ImportFixture, TestCase):

    def setUp(self):
        super().setUp()
        category = MetaDataGroupCategory.objects.create(name='Auswertung')
        self.results = MetaDataGroup.objects.create(name='MNE', category=category)
        self.p300 = MetaDataDefinition.objects.create(name='P300', expected_data_type='FLOAT')
        MetaDataGroupDefinition.objects.create(group=self.results, definition=self.p300, order=1, is_required=False)
        self.category = category

    def test_needs_the_registry_and_reads_bids_labels(self):
        text = 'participant_id;session_id;P300;other;Bemerkung\nsub-S001;ses-Intro;4,5;x;y\n'
        refused = self.post('session-forms', text, group_id=self.results.id)
        self.assertEqual((refused.data['error_code'], refused.data['code']), ('IMPORT_OPTIONS', 'form_not_allowed'))
        EntityMetaDataRegistry.objects.create(target_table=ContentType.objects.get_for_model(Session),
                                              allowed_category=self.category, is_active=True)
        result = self.post('session-forms', text, dry_run=0, group_id=self.results.id).data
        self.assertEqual((result['summary']['ok'], result['ignored_columns']), (1, ['other', 'Bemerkung']))
        instance = MetaDataGroupInstance.objects.get(group=self.results, object_id=self.session.id)
        self.assertEqual(instance.creation_source, 'MANUAL')
        self.assertEqual(instance.values.get().value, '4.5')


class SubjectImportTests(ImportFixture, TestCase):

    def test_new_and_existing_subjects_with_assignment(self):
        text = ('Kennung;Geschlecht;Geburtsdatum;Vorname;study;group\n'
                'P10;w;01.05.1990;Anna;Test Study;Placebo\n'
                'P11;?;;;;\n'
                'S001;m;;;Test Study;Standard\n'
                'P10;w;;;;\n')
        result = self.post('subjects', text, dry_run=0).data
        self.assertEqual((result['summary']['ok'], result['summary']['error']), (2, 2))
        anna = SubjectProfile.objects.get(identifier='P10')
        self.assertEqual((anna.gender, str(anna.birthday), anna.firstname), ('F', '1990-05-01', 'Anna'))
        self.assertTrue(EventSubjectAssignment.objects.filter(subject=anna, group=self.group_a).exists())
        self.assertEqual(SubjectProfile.objects.get(identifier='S001').gender, 'M')
        self.assertFalse(SubjectProfile.objects.filter(identifier='P11').exists())

    def test_without_personal_data_right_names_are_ignored(self):
        role = Role.objects.create(name='Subjects without names', permissions={'subjects': 'edit', 'studies': 'view', 'import': 'edit'})
        recruiter = login(make_user('eva', roles=[role]))
        result = self.post('subjects', 'identifier;firstname;study\nP30;Max;\n', client=recruiter, dry_run=0).data
        self.assertIn('personal_data', result['warnings'])
        self.assertIsNone(SubjectProfile.objects.get(identifier='P30').firstname)
        refused = self.post('subjects', 'identifier;study\nP31;Test Study\n', client=recruiter).data
        self.assertEqual(refused['rows'][0]['errors'][0]['code'], 'no_right_assign')
        self.assertNotIn('personal_data', self.post('subjects', 'identifier;gender\nP32;f\n', client=recruiter).data['warnings'])
