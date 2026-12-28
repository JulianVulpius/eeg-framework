import csv
import io
from unittest import mock

from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import translation

from eeg_api.audit import set_current_user
from eeg_api.models import (
    Component, ComponentType, EntityMetaDataRegistry, Event, Manufacturer, MediaAsset, MetaDataDefinition,
    MetaDataGroup, MetaDataGroupCategory, MetaDataGroupDefinition, MetaDataGroupInstance, MetaDataValue, Page,
    PageGroup, Playlist, Session, Stimulus, TriggerGroup,
)
from eeg_api.services.exports import session_export as export_service
from eeg_api.services.exports.export_columns import WIDE_COLUMNS
from eeg_api.services.participants.take_home import public_state
from eeg_api.services.participants.take_home_answers import answer_mark
from eeg_api.tests.fixture_studies import TakeHomeFixture
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin, logged_in_client, login, make_user


def rows_of(response):
    data = response.data
    return data['results'] if isinstance(data, dict) and 'results' in data else data


class CreatorColumnTests(TempMediaMixin, TestCase):

    LISTS = ['/api/events/', '/api/pages/', '/api/page-groups/', '/api/components/', '/api/metadata/definitions/',
             '/api/metadata/groups/', '/api/stimuli/', '/api/playlists/', '/api/triggers/groups/',
             '/api/media/assets/']

    def setUp(self):
        super().setUp()
        self.anna = User.objects.create_user('anna', first_name='Anna', last_name='Berg')
        self.ben = User.objects.create_user('ben')
        token = set_current_user(self.anna)
        try:
            form_type, _ = ComponentType.objects.get_or_create(identifier='TEXT_BLOCK', defaults={'name': 'Text'})
            Event.objects.create(name='Studie A')
            Page.objects.create(name='Seite A')
            PageGroup.objects.create(name='Termin A')
            Component.objects.create(name='Baustein A', component_type=form_type, parameter={})
            MetaDataDefinition.objects.create(name='Frage A', expected_data_type='STRING')
            MetaDataGroup.objects.create(name='Formular A')
            stimulus = Stimulus.objects.create(name='Bild A', type='IMAGE')
            playlist = Playlist.objects.create(name='Liste A')
            playlist.stimuli.add(stimulus, through_defaults={'order': 1})
            TriggerGroup.objects.create(name='Trigger A')
            MediaAsset.objects.create(file=SimpleUploadedFile('a.png', b'x'), original_filename='a.png')
        finally:
            from eeg_api.audit import _current_user
            _current_user.reset(token)
        self.client = logged_in_client()

    def test_every_list_names_who_created_an_entry(self):
        for url in self.LISTS:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
            rows = rows_of(response)
            self.assertTrue(rows, url)
            self.assertEqual({row.get('creator') for row in rows}, {'Anna Berg'}, url)

    def test_the_name_of_the_account_never_its_id_and_nothing_for_a_deleted_account(self):
        token = set_current_user(self.ben)
        try:
            Event.objects.create(name='Studie B')
        finally:
            from eeg_api.audit import _current_user
            _current_user.reset(token)
        by_name = {row['name']: row['creator'] for row in rows_of(self.client.get('/api/events/'))}
        self.assertEqual(by_name['Studie B'], 'ben')
        self.ben.delete()
        by_name = {row['name']: row['creator'] for row in rows_of(self.client.get('/api/events/'))}
        self.assertIsNone(by_name['Studie B'])
        self.assertEqual(by_name['Studie A'], 'Anna Berg')

    def test_nobody_can_claim_to_be_somebody_else(self):
        user = make_user('carla', role_keys=['admin'])
        client = login(user)
        created = client.post('/api/events/', {'name': 'Studie C', 'creator': 'Anna Berg'}, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(created.data['creator'], 'carla')
        stimulus = Stimulus.objects.get(name='Bild A')
        changed = client.patch(f'/api/stimuli/{stimulus.id}/', {'created_by': user.id, 'description': 'neu'},
                               format='json')
        self.assertEqual(changed.status_code, 200, changed.data)
        stimulus.refresh_from_db()
        self.assertEqual((stimulus.created_by, stimulus.description), (self.anna, 'neu'))
        self.assertEqual(changed.data['creator'], 'Anna Berg')

    def test_one_query_for_the_accounts_of_a_whole_list(self):
        token = set_current_user(self.ben)
        try:
            for number in range(15):
                Page.objects.create(name=f'Seite {number}')
        finally:
            from eeg_api.audit import _current_user
            _current_user.reset(token)
        for url in self.LISTS:
            with CaptureQueriesContext(connection) as queries:
                self.assertEqual(self.client.get(url).status_code, 200)
            separate = [q['sql'] for q in queries.captured_queries if 'FROM "auth_user"' in q['sql']]
            self.assertEqual(separate, [], url)


class TakeHomeExportTests(TakeHomeFixture, TestCase):

    def export(self, layout):
        text = self.client.get('/api/export/sessions/', {'layout': layout}).content.decode('utf-8-sig')
        return list(csv.DictReader(io.StringIO(text), delimiter=';'))

    def test_the_wide_file_says_when_the_questionnaire_was_filled_at_home(self):
        session, data = self.made()
        self.assertEqual(self.read(self.answer(data), dry_run=0).data['rows'][0]['status'], 'ok')
        header = self.client.get('/api/export/sessions/', {'layout': 'wide'}).content.decode('utf-8-sig').split('\n')[0]
        columns = header.strip().split(';')
        self.assertEqual(columns[len(WIDE_COLUMNS) - 1], 'filled_at_home')
        self.assertEqual(columns[:len(WIDE_COLUMNS) - 1], WIDE_COLUMNS[:-1])
        rows = {row['session_id']: row for row in self.export('wide')}
        self.assertEqual(rows[str(session.id)]['filled_at_home'][:10], '2026-11-17')
        others = [row for key, row in rows.items() if key != str(session.id)]
        self.assertTrue(all(row['filled_at_home'] == '' for row in others))

    def test_answers_from_home_have_their_own_source_until_somebody_changes_them(self):
        session, data = self.made()
        self.read(self.answer(data, Anmerkung='zu Hause'), dry_run=0)
        long = [row for row in self.export('long') if row['session_id'] == str(session.id)]
        self.assertEqual({row['question']: row['source'] for row in long},
                         {'Alter': 'home', 'Stimmung': 'home', 'Sport': 'home', 'Anmerkung': 'home'})
        value = MetaDataValue.objects.get(instance__object_id=session.id, definition=self.age)
        value.value = '32'
        value.save()
        long = {row['question']: row['source'] for row in self.export('long') if row['session_id'] == str(session.id)}
        self.assertEqual(long['Alter'], 'runner')
        self.assertEqual(long['Stimmung'], 'home')

    def test_an_answer_kept_from_the_lab_stays_an_answer_of_the_lab(self):
        session, data = self.made()
        self.read(self.answer(data, Anmerkung=''), dry_run=0)
        self.read(self.answer(data, Alter='44', Anmerkung='später'), dry_run=0)
        marks = session.__class__.objects.get(pk=session.pk).take_home['home_answers'][str(self.questions.id)]
        self.assertEqual(set(marks), {str(self.age.id), str(self.mood.id), str(self.sport.id), str(self.note.id)})
        self.assertEqual(marks[str(self.age.id)], answer_mark('31'))
        long = {row['question']: (row['value'], row['source']) for row in self.export('long')
                if row['session_id'] == str(session.id)}
        self.assertEqual(long['Alter'], ('31', 'home'))
        self.assertEqual(long['Anmerkung'], ('später', 'home'))

    def test_only_a_fingerprint_is_kept_and_it_never_leaves_the_server(self):
        session, data = self.made()
        self.read(self.answer(data, Anmerkung='geheim'), dry_run=0)
        session = Session.objects.get(pk=session.pk)
        stored = str(session.take_home)
        self.assertNotIn('geheim', stored)
        self.assertEqual(len(answer_mark('geheim')), 16)
        self.assertNotIn('home_answers', public_state(session))
        listed = self.client.get(f'/api/sessions/{session.id}/').data
        self.assertNotIn('home_answers', str(listed))

    def test_the_explanation_of_the_columns_covers_both(self):
        _header, rows = export_service.SessionExport([]).codebook('zip')
        explained = {(row[0], row[1]): ' '.join(row[2:]) for row in rows}
        self.assertIn('questionnaire for at home was filled in', explained['sessions_wide', 'filled_at_home'])
        self.assertIn('home = questionnaire for at home, read back and not changed since', explained['answers_long', 'source'])
        self.assertTrue(explained['sessions_wide', 'gender'].startswith('Gender '), explained['sessions_wide', 'gender'])
        with translation.override('de'):
            german = {(row[0], row[1]): row[2] for row in export_service.SessionExport([]).codebook('zip')[1]}
        self.assertEqual(german['sessions_wide', 'gender'], 'Geschlecht')


class MoreFormTablesTests(StudyFixtureMixin, TestCase):

    def test_hand_added_form_on_a_manufacturer(self):
        manufacturer = Manufacturer.objects.create(name='BrainCo')
        content_type = ContentType.objects.get_for_model(Manufacturer)
        category = MetaDataGroupCategory.objects.create(name='Supplier info')
        EntityMetaDataRegistry.objects.create(target_table=content_type, allowed_category=category)
        form = MetaDataGroup.objects.create(name='Support contract', category=category)
        definition = MetaDataDefinition.objects.create(name='Contract until', expected_data_type='STRING')
        MetaDataGroupDefinition.objects.create(group=form, definition=definition, order=1)

        response = self.client.post('/api/metadata-instances/save-manual-instance/', {
            'content_type': content_type.id, 'object_id': manufacturer.id, 'group': form.id,
            'values': [{'definition': definition.id, 'value': '2027-12'}],
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        manufacturer.delete()
        self.assertFalse(MetaDataGroupInstance.objects.filter(content_type=content_type).exists())


class QuestionAddedMeanwhileTests(StudyFixtureMixin, TestCase):

    def test_an_answer_stored_while_the_export_reads_does_not_stop_it(self):
        session = self.make_session()
        group = MetaDataGroup.objects.create(name='Fragebogen')
        instance = MetaDataGroupInstance.objects.create(
            group=group, content_type=ContentType.objects.get_for_model(Session), object_id=session.pk)
        read = MetaDataDefinition.objects.in_bulk

        def someone_else_adds_a_question():
            found = read()
            new = MetaDataDefinition.objects.create(name='Neu')
            MetaDataValue.objects.create(instance=instance, definition=new, value='1')
            return found
        with mock.patch.object(type(MetaDataDefinition.objects), 'in_bulk', lambda _manager: someone_else_adds_a_question()):
            response = self.client.get('/api/export/sessions/', {'layout': 'long'})
        self.assertEqual(response.status_code, 200)
