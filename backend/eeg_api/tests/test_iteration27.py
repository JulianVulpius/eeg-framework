import ast
import csv
import io
import re
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from eeg_api import server_messages
from eeg_api.audit import set_current_user
from eeg_api.models import (ComponentType, Event, MediaAsset, MetaDataDefinition, MetaDataGroup, MetaDataValue, Page,
                            PageGroup, Playlist, Session, Stimulus, SubjectProfile, TriggerGroup, Component)
from eeg_api.services import export as export_service
from eeg_api.services.export_columns import BASE_COLUMNS
from eeg_api.services.take_home import public_state
from eeg_api.services.take_home_answers import answer_mark

from .fixtures import TempMediaMixin, logged_in_client
from .test_auth import login, make_user
from .test_iteration22 import TakeHomeFixture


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
        self.assertEqual(columns[len(BASE_COLUMNS) - 1], 'filled_at_home')
        self.assertEqual(columns[:len(BASE_COLUMNS) - 1], BASE_COLUMNS[:-1])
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


SOURCES = Path(__file__).resolve().parent.parent
CODE_TRANSLATED = {
    'addons.py', 'addon_manifest.py', 'analysis_addons.py', 'answer_files.py', 'take_home.py', 'take_home_answers.py', 'xlsx_reader.py', 'server_link.py', 'portable.py',
    'import_answers.py', 'import_csv.py', 'import_forms.py', 'import_result.py', 'import_sessions.py', 'import_subjects.py',
    'import_templates.py', 'table_forms.py',
}


def _template(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value.replace('{', '{{').replace('}', '}}'), 0
    if isinstance(node, ast.JoinedStr):
        text, count = '', 0
        for value in node.values:
            if isinstance(value, ast.Constant):
                text += value.value.replace('{', '{{').replace('}', '}}')
            else:
                text += '{%d}' % count
                count += 1
        return text, count
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = _template(node.left), _template(node.right)
        if left and right:
            shifted = re.sub(r'(?<!\{)\{(\d+)\}(?!\})', lambda m: '{%d}' % (int(m.group(1)) + left[1]), right[0])
            return left[0] + shifted, left[1] + right[1]
    return None


def _texts(node):
    found = _template(node)
    if found is not None:
        yield found[0]
    elif isinstance(node, ast.Dict):
        for key, value in zip(node.keys, node.values):
            if not (isinstance(key, ast.Constant) and key.value in server_messages.NOT_TEXT):
                yield from _texts(value)
    elif isinstance(node, (ast.List, ast.Tuple)):
        for item in node.elts:
            yield from _texts(item)


def server_messages_in_sources():
    found = {}
    for path in sorted(SOURCES.rglob('*.py')):
        rel = path.relative_to(SOURCES)
        if rel.parts[0] in ('tests', 'migrations', 'management') or (rel.parts[0] == 'services' and rel.name in CODE_TRANSLATED):
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if not isinstance(node, ast.Call):
                continue
            name = ast.unparse(node.func).split('.')[-1]
            if name.endswith(('Error', 'Exception')) or name in ('Response', 'PermissionDenied', 'NotFound', 'ParseError'):
                for argument in (node.args[:1] if name == 'Response' else node.args):
                    for text in _texts(argument):
                        if len(text) > 3 and ' ' in text:
                            found.setdefault(text, f'eeg_api/{rel.as_posix()}:{node.lineno}')
    return found


class ServerMessageTests(TestCase):

    def test_every_message_of_the_server_has_a_german_text(self):
        found = server_messages_in_sources()
        self.assertGreater(len(found), 150)
        missing = [f'{where}: {text}' for text, where in sorted(found.items(), key=lambda item: item[1])
                   if text not in server_messages.GERMAN]
        self.assertEqual(missing, [], 'Meldungen des Servers ohne deutschen Text (eeg_api/server_messages.py GERMAN):\n'
                         + '\n'.join(missing[:40]))

    def test_the_german_texts_keep_the_parts_that_change(self):
        problems = []
        placeholders = lambda text: sorted(re.findall(r'(?<!\{)\{(\d+)\}(?!\})', text))
        for english, german in server_messages.GERMAN.items():
            if placeholders(english) != placeholders(german):
                problems.append(f'{english} -> {german}')
            if german.strip() == english.strip():
                problems.append(f'nicht übersetzt: {english}')
            if re.search(r'\b(du|dich|dir|dein\w*)\b', german, re.IGNORECASE):
                problems.append(f'„du“ statt „Sie“: {german}')
        self.assertEqual(problems, [])

    def test_a_message_is_translated_with_the_parts_that_change(self):
        text = server_messages.german_text
        self.assertEqual(text('This subject already has an account.'), 'Dieser Proband hat schon ein Konto.')
        self.assertEqual(text("'Alter' expects a whole number from 18 to 99, got '12'."),
                         '„Alter“ erwartet eine ganze Zahl von 18 bis 99, eingegeben: „12“.')
        self.assertEqual(text('The file cannot be read as XDF: truncated samples chunk'),
                         'Die Datei lässt sich nicht als XDF lesen: Abgeschnittene Messwerte (Datei unvollständig).')
        self.assertEqual(text('Expected {area: level}.'), 'Erwartet wird {Bereich: Stufe}.')
        self.assertEqual(text("'{0} x' must be at least 3."), '„{0} x“ muss mindestens 3 sein.')
        self.assertEqual(text('Emotionsstudie 2026'), 'Emotionsstudie 2026')
        self.assertEqual(server_messages.translate({'error_code': 'Unknown role.', 'detail': 'Unknown role.',
                                                    'name': ['Unknown role.']}, 'de'),
                         {'error_code': 'Unknown role.', 'detail': 'Unbekannte Rolle.', 'name': ['Unbekannte Rolle.']})
        self.assertEqual(server_messages.translate({'detail': 'Unknown role.'}, 'en'), {'detail': 'Unknown role.'})

    def test_the_page_language_decides(self):
        client = logged_in_client()
        group = MetaDataGroup.objects.create(name='Vorab')
        german = client.post('/api/metadata/groups/', {'name': 'vorab'}, format='json', HTTP_ACCEPT_LANGUAGE='de')
        self.assertEqual(german.status_code, 400)
        self.assertEqual(german.data['name'], ['Ein Formular mit diesem Namen gibt es schon.'])
        english = client.post('/api/metadata/groups/', {'name': 'vorab'}, format='json', HTTP_ACCEPT_LANGUAGE='en')
        self.assertEqual(english.data['name'], ['A form with this name already exists.'])
        blank = client.post('/api/metadata/groups/', {'name': ''}, format='json', HTTP_ACCEPT_LANGUAGE='de')
        self.assertEqual(blank.status_code, 400)
        self.assertNotIn('may not be blank', str(blank.data))
        group.name = 'Unknown role.'
        group.save()
        listed = client.get(f'/api/metadata/groups/{group.id}/', HTTP_ACCEPT_LANGUAGE='de')
        self.assertEqual(listed.data['name'], 'Unknown role.')

    def test_an_error_with_a_code_keeps_its_code(self):
        user = make_user('proband-konto')
        SubjectProfile.objects.create(identifier='S-77', user=user)
        answer = login(user).post('/api/tutorial/practice/', {}, format='json', HTTP_ACCEPT_LANGUAGE='de-DE,de;q=0.9')
        self.assertEqual(answer.status_code, 403)
        self.assertEqual(answer.json(), {'error_code': 'SUBJECT_ACCOUNT',
                                         'detail': 'Konten von Probanden haben keine Übungsstudie.'})
