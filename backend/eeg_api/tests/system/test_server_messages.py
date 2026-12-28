import ast
import gettext
import json
import re
from collections import defaultdict
from pathlib import Path

import django
from django.test import TestCase
import rest_framework

from eeg_api import server_messages
from eeg_api.models import MetaDataGroup, SubjectProfile
from eeg_api.tests.fixtures import logged_in_client, login, make_user

SOURCES = Path(__file__).resolve().parents[2]
LIBRARY_TEXTS = [Path(django.__file__).parent / 'conf' / 'locale', Path(rest_framework.__file__).parent / 'locale']
WEB_TEXTS = SOURCES.parents[1] / 'frontend' / 'src' / 'locales' / 'de.json'
CODE_TRANSLATED = {
    'addons.py': ('addons',), 'addon_manifest.py': ('addons',), 'analysis_addons.py': ('builder', 'addons'),
    'answer_files.py': ('take_home',), 'take_home.py': ('take_home',), 'take_home_answers.py': ('take_home',),
    'server_link.py': ('server',), 'portable.py': ('server',), 'xlsx_reader.py': ('data_import',),
    'import_answers.py': ('data_import',), 'import_csv.py': ('data_import',), 'import_forms.py': ('data_import',),
    'import_result.py': ('data_import',), 'import_sessions.py': ('data_import',), 'import_subjects.py': ('data_import',),
    'import_templates.py': ('data_import',), 'table_forms.py': ('data_import',),
}
ONLY_READABLE_AS_F_STRING = 'bitte als f-String schreiben, damit diese Prüfung den Text lesen kann:'
EXPLAINED_BY_THE_WEB_APP = ('PERMISSION_DENIED', 'KIOSK_ACTIVE', 'PASSWORD_CHANGE_REQUIRED')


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


def _is_filled_in_later(node):
    uses_percent = isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod)
    return uses_percent or isinstance(node, ast.Call) and ast.unparse(node.func).endswith('.format')


def _parts(node, given):
    if isinstance(node, ast.Dict):
        return [value for key, value in zip(node.keys, node.values)
                if not (isinstance(key, ast.Constant) and key.value in server_messages.NOT_TEXT)]
    if isinstance(node, (ast.List, ast.Tuple)):
        return node.elts
    if isinstance(node, ast.IfExp):
        return [node.body, node.orelse]
    if isinstance(node, ast.BoolOp):
        return node.values
    return [node.value] if isinstance(node, ast.Subscript) else given.get(ast.unparse(node), [])


def _texts(node, given):
    found = _template(node)
    if found is not None:
        yield found[0]
    elif _is_filled_in_later(node):
        yield f'{ONLY_READABLE_AS_F_STRING} {ast.unparse(node)}'
    else:
        for part in _parts(node, given):
            yield from _texts(part, {**given, ast.unparse(node): []})


def _given_to_names(tree):
    given = defaultdict(list)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                given[ast.unparse(target).split('[')[0]].append(node.value)
        elif isinstance(node, ast.Call) and ast.unparse(node.func).endswith('.append'):
            given[ast.unparse(node.func).removesuffix('.append')] += node.args
    return given


def _reaches_the_reader(node, name):
    if name == 'forbidden':
        return not (isinstance(node.args[0], ast.Constant) and node.args[0].value in EXPLAINED_BY_THE_WEB_APP)
    return name.endswith(('Error', 'Exception')) or name in ('Response', 'PermissionDenied', 'NotFound', 'SlotFileLocked')


def server_messages_in_sources():
    found = {}
    trees = {path: ast.parse(path.read_text(encoding='utf-8')) for path in sorted(SOURCES.rglob('*.py'))}
    constants = {name: values for tree in trees.values() for name, values in _given_to_names(tree).items() if name.isupper()}
    for path, tree in trees.items():
        rel = path.relative_to(SOURCES)
        given = {**constants, **_given_to_names(tree)}
        if rel.parts[0] in ('tests', 'migrations', 'management') or (rel.parts[0] == 'services' and rel.name in CODE_TRANSLATED):
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = ast.unparse(node.func).split('.')[-1]
            if _reaches_the_reader(node, name):
                for argument in (node.args[:1] if name == 'Response' else node.args):
                    for text in _texts(argument, given):
                        if len(text) > 3 and ' ' in text:
                            found.setdefault(text, f'eeg_api/{rel.as_posix()}:{node.lineno}')
    return found


def _names_below(texts):
    for name, text in texts.items():
        yield name
        if isinstance(text, dict):
            yield from _names_below(text)


def _code_and_message(node):
    is_problem = isinstance(node, ast.Call) and ast.unparse(node.func).endswith(('Error', 'RowProblem', 'issue'))
    if not is_problem or len(node.args) < 2 or not isinstance(node.args[0], ast.Constant):
        return None, None
    message = _template(node.args[1])
    return node.args[0].value, message[0] if message else None


def coded_messages():
    for path in sorted((SOURCES / 'services').rglob('*.py')):
        if path.name not in CODE_TRANSLATED:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            code, message = _code_and_message(node)
            if message and re.search('[a-z]{2}', message):
                yield path.name, code, message


class ServerMessageTests(TestCase):

    def test_a_code_the_web_app_has_no_text_for_has_a_german_message(self):
        if not WEB_TEXTS.is_file():
            self.skipTest('ohne Projektordner (installierte Fassung) gibt es die Texte der Oberfläche nicht')
        texts, found = json.loads(WEB_TEXTS.read_text(encoding='utf-8')), list(coded_messages())
        self.assertGreater(len(found), 80)
        missing = [f'{name}: {code} ({message})' for name, code, message in found
                   if message not in server_messages.GERMAN
                   and code not in {known for group in CODE_TRANSLATED[name] for known in _names_below(texts[group])}]
        self.assertEqual(missing, [], 'Weder in de.json noch in server_messages.py gibt es einen deutschen Text für:\n'
                                      + '\n'.join(missing))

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

    def test_the_texts_of_the_libraries_say_sie_too(self):
        client = logged_in_client()
        long = client.post('/api/metadata/groups/', {'name': 'x' * 500}, format='json', HTTP_ACCEPT_LANGUAGE='de')
        self.assertTrue(long.data['name'][0].startswith('Stellen Sie sicher, dass'), long.data)
        self.assertEqual(server_messages.german_text('Gib eine gültige URL ein.'), 'Geben Sie eine gültige URL ein.')
        spoken = [text for path in LIBRARY_TEXTS for text in gettext.translation('django', path, ['de'])._catalog.values()]
        self.assertGreater(len(spoken), 300)
        informal = re.compile(r'\b(Stelle|Gib|Wähle|Lade|Prüfe|Nutze|Benutze|Verwende|dein\w*|du|dir|dich)\b')
        self.assertEqual([text for text in map(server_messages.german_text, spoken) if text and informal.search(text)], [])

    def test_a_message_is_translated_with_the_parts_that_change(self):
        text = server_messages.german_text
        self.assertEqual(text('This subject already has an account.'), 'Dieser Proband hat schon ein Konto.')
        self.assertEqual(text("'Alter' expects a whole number from 18 to 99, got '12'."),
                         '„Alter“ erwartet eine ganze Zahl von 18 bis 99, eingegeben: „12“.')
        self.assertEqual(text('The file cannot be read as XDF: truncated samples chunk'),
                         'Die Datei lässt sich nicht als XDF lesen: Abgeschnittene Messwerte (Datei unvollständig).')
        self.assertEqual(text('Expected {area: level}.'), 'Erwartet wird {Bereich: Stufe}.')
        self.assertEqual(text("'{0} x' must be at least 3."), '„{0} x“ muss mindestens 3 sein.')
        self.assertEqual(text('"study" must be the number of a record, not "abc".'),
                         '„study“ muss die Nummer eines Eintrags sein, nicht „abc“.')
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
