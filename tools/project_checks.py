import ast
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(os.environ.get('EEG_CHECK_ROOT') or Path(__file__).resolve().parent.parent).resolve()
SKIP_DIRS = {
    'node_modules', 'venv', '.venv', '__pycache__', '.git', 'dist', 'test-results', 'media', 'backups', 'outbox',
    'lsl_recordings', 'cache', 'python-paket', 'logs', 'report', 'results', '.data', '.auth', 'coverage', 'htmlcov',
    'Claude outputs',
    'LabRecorder', 'build',
}
CODE_SUFFIXES = {'.py', '.js', '.mjs', '.vue', '.json', '.bat', '.css', '.html'}
TEXT_SUFFIXES = CODE_SUFFIXES | {'.md', '.txt', '.cfg'}
NO_BOM_SUFFIXES = {'.json', '.bat', '.js', '.mjs', '.vue', '.css', '.html'}
SELF = {'tools/project_checks.py', 'tools/sabotage.py'}
DJANGO_COMMANDS = {
    'check', 'compilemessages', 'createcachetable', 'dbshell', 'diffsettings', 'dumpdata', 'flush', 'inspectdb',
    'loaddata', 'makemessages', 'makemigrations', 'migrate', 'optimizemigration', 'runserver', 'sendtestemail', 'shell',
    'showmigrations', 'sqlflush', 'sqlmigrate', 'sqlsequencereset', 'squashmigrations', 'startapp', 'startproject',
    'test', 'testserver', 'changepassword', 'createsuperuser', 'remove_stale_contenttypes', 'clearsessions',
    'collectstatic', 'findstatic',
}
GERMAN_NAME_WORDS = set("""
    ablauf alles analyse anleitung anleitungen anmeldung antwort antworten aufbau aufgabe aufnahme aufnahmen auswerten auswertung
    baukasten beispiel beispiele bereich bereiche bericht berichte bild bilder datei dateien daten datenbank datenschutz eigene
    einrichten einrichtung einstellung einstellungen entfernen entpacken entwicklung ergebnis erste fehler fenster fertig
    frage fragebogen fragen fragetypen funktionen geraet geraete gemeinsam gruppe gruppen handbuch hilfe hilfen
    hilfepaket kennung klick klicktests labornetz lokal lokalseite marke messen messung netz neu notizen ordner paket planung
    praesentation proband probanden probe proben protokoll puls rechner rechte regie reiz reize rolle rollen schluessel schnell
    seite seiten selbsttest sicherung sicherungen sitzung sitzungen sprache starten startseite studie studien symbole
    tabelle termin termine testen testfenster testseite testzahlen uhr verlauf vorlage vorlagen wegweiser werkzeug werkzeuge
    werkzeugtests zahlen zeit zugang zusammenfassung zusatzangaben
""".split())
MAX_LISTED = 40
MAX_LINE = 130
MAX_BRANCHES = 20
MAX_FUNCTION_LINES = 90
BRANCHES = (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.BoolOp, ast.IfExp, ast.comprehension)


def files(*suffixes, under=None):
    found = []
    for folder, dirs, names in os.walk(under or ROOT):
        dirs[:] = sorted(name for name in dirs if name not in SKIP_DIRS and not name.startswith(('media_before_restore', '.')))
        for name in names:
            path = Path(folder) / name
            if not suffixes or path.suffix.lower() in suffixes:
                found.append(path)
    return sorted(found)


def rel(path):
    return Path(path).relative_to(ROOT).as_posix()


def text_of(path):
    return Path(path).read_text(encoding='utf-8', errors='replace')


def line_of(match):
    return match.string.count('\n', 0, match.start()) + 1


def listing(problems):
    shown = '\n'.join(f'  - {problem}' for problem in problems[:MAX_LISTED])
    return shown + (f'\n  ... and {len(problems) - MAX_LISTED} more' if len(problems) > MAX_LISTED else '')


def bat_files():
    return sorted(path for folder in (ROOT, ROOT / 'scripts', ROOT / 'tools') for path in folder.glob('*.bat'))


class BatchFileTests(unittest.TestCase):

    def test_batch_files_are_readable_for_cmd(self):
        problems = []
        for path in bat_files():
            data = path.read_bytes()
            if data.startswith(b'\xef\xbb\xbf'):
                problems.append(f'{rel(path)}: starts with a BOM (saved as UTF-8 "with BOM"). '
                                'The first line is not recognised then')
            if re.search(rb'(?<!\r)\n', data):
                problems.append(f'{rel(path)}: line ends with LF only (Unix). cmd.exe then loses jump labels. '
                                'Please save it with Windows line ends (CRLF)')
            if any(byte > 127 for byte in data):
                problems.append(f'{rel(path)}: holds umlauts or special characters. The console window shows them wrongly '
                                '(write ae, oe, ue, ss)')
        self.assertEqual(problems, [], 'Batch files that do not run reliably like this:\n' + listing(problems))

    def test_jump_labels_exist(self):
        problems = []
        for path in bat_files():
            text = text_of(path)
            labels = {match.group(1).lower() for match in re.finditer(r'^\s*:(\w+)', text, re.M)}
            for m in re.finditer(r'\b(?:goto|call)\s+:?(\w+)', text, re.I):
                target = m.group(1).lower()
                if target == 'eof' or (m.group(0).lower().startswith('call') and ':' not in m.group(0)):
                    continue
                if target not in labels:
                    line = line_of(m)
                    problems.append(f'{rel(path)}:{line} jumps to ":{m.group(1)}", the label does not exist')
        self.assertEqual(problems, [], 'Jump labels are missing (goto/call):\n' + listing(problems))

    def test_files_named_in_batch_files_exist(self):
        bases = [ROOT, ROOT / 'backend', ROOT / 'frontend', ROOT / 'engine']
        problems = []
        for path in bat_files():
            text = text_of(path).replace('%~dp0', ' ')
            for m in re.finditer(r'(?<![\w%~])([\w.\\/-]+\.(?:py|mjs|bat))\b', text):
                name = m.group(1).replace('\\', '/').lstrip('./')
                if not name or name.startswith('%'):
                    continue
                if not any((base / name).exists() for base in bases):
                    line = line_of(m)
                    problems.append(f'{rel(path)}:{line} names "{m.group(1)}", the file does not exist')
        self.assertEqual(problems, [], 'Batch files call files that do not exist (any more):\n' + listing(problems))

    def test_the_project_folder_may_have_an_ampersand_in_its_name(self):
        problems = []
        for path in bat_files():
            for number, line in enumerate(text_of(path).splitlines(), start=1):
                problems += [f'{rel(path)}:{number} names the folder outside the quotation marks'
                             for place in re.finditer('%~dp0', line) if line[:place.start()].count('"') % 2 == 0]
        self.assertEqual(problems, [], 'In a folder like "Research & Teaching" the command falls apart:\n' + listing(problems))

    def test_every_start_brings_the_database_up_to_date(self):
        path = ROOT / 'start.bat'
        if not path.is_file():
            self.skipTest('start.bat is missing')
        problems = []
        for number, line in enumerate(text_of(path).splitlines(), start=1):
            if line.strip().lower().startswith('rem'):
                continue
            starts_server = re.search(r'manage\.py\s+runserver|\bserve\.py\b', line)
            if starts_server and not re.search(r'manage\.py\s+migrate\b', line[:starts_server.start()]):
                problems.append(f'start.bat:{number} starts the server without "manage.py migrate --no-input" before it')
        self.assertEqual(problems, [], 'Otherwise the database misses columns after an update (server errors):\n'
                         + listing(problems))


class GitHookTests(unittest.TestCase):

    def test_git_hooks_can_be_started(self):
        problems = []
        for path in sorted((ROOT / 'tools' / 'githooks').glob('*')):
            data = path.read_bytes()
            if b'\r\n' in data:
                problems.append(f'{rel(path)}: Windows line ends (CRLF). git cannot start the hook then '
                                '("bad interpreter"); save it with Unix line ends (LF)')
            if not data.startswith(b'#!/bin/sh'):
                problems.append(f'{rel(path)}: the first line has to be #!/bin/sh')
        self.assertEqual(problems, [], 'The git hook does not run like this:\n' + listing(problems))

    def test_hook_keeps_its_line_ends_in_git(self):
        if not (ROOT / 'tools' / 'githooks').exists():
            self.skipTest('no git hook')
        attributes = ROOT / '.gitattributes'
        text = attributes.read_text(encoding='utf-8') if attributes.exists() else ''
        self.assertIn('tools/githooks/* text eol=lf', text, '.gitattributes has to contain "tools/githooks/* text eol=lf". '
                      'Otherwise git on Windows turns it into CRLF at checkout and the hook does not start.')


class InstructionTests(unittest.TestCase):

    def test_no_pip_launcher(self):
        pattern = re.compile(r'Scripts[\\/]+pip3?(?:\.exe)?(?=[\s`"\')]|$)', re.I | re.M)
        problems = []
        for path in files('.bat', '.md', '.txt', '.py', '.mjs', '.js', '.json', '.vue'):
            if rel(path) in SELF:
                continue
            text = text_of(path)
            for m in pattern.finditer(text):
                problems.append(f'{rel(path)}:{line_of(m)}')
        self.assertEqual(problems, [], 'Here pip is called through the pip.exe of the venv:\n' + listing(problems)
                         + '\nThis pip.exe remembers the folder in which the venv was made; after moving or renaming '
                           'the project folder it says "Fatal error in launcher". Always write it like this:  '
                           'venv\\Scripts\\python.exe -m pip install ...')

    def test_management_commands_exist(self):
        own = {path.stem for path in (ROOT / 'backend' / 'eeg_api' / 'management' / 'commands').glob('*.py')}
        problems = []
        for path in files('.bat', '.md', '.txt', '.mjs'):
            text = text_of(path)
            for m in re.finditer(r'manage\.py\s+([a-z_]+)', text):
                if m.group(1) not in own | DJANGO_COMMANDS:
                    problems.append(f'{rel(path)}:{line_of(m)} manage.py {m.group(1)}')
        self.assertEqual(problems, [], 'These manage.py commands do not exist (typing error or renamed?):\n'
                         + listing(problems))

    def test_npm_scripts_exist(self):
        scripts = json.loads((ROOT / 'frontend' / 'package.json').read_text(encoding='utf-8')).get('scripts', {})
        problems = []
        for path in files('.bat', '.md', '.txt', '.mjs'):
            text = text_of(path)
            for m in re.finditer(r'\bnpm\s+(?:run\s+([\w:.-]+)|(test)\b)', text):
                name = m.group(1) or m.group(2)
                if name not in scripts:
                    problems.append(f'{rel(path)}:{line_of(m)} npm run {name}')
        self.assertEqual(problems, [], f'These npm commands are missing in frontend/package.json ({", ".join(scripts)}):\n'
                         + listing(problems))

    def test_links_in_the_documentation_exist(self):
        problems = []
        for path in [ROOT / 'README.md', ROOT / 'README.de.md', *sorted((ROOT / 'docs').glob('*.md')),
                     *sorted((ROOT / 'docs' / 'guides').glob('*.md')),
                     *(ROOT / part / name for part in ('backend', 'engine', 'frontend', 'tools')
                       for name in ('README.md', 'README.de.md'))]:
            if not path.exists():
                continue
            text = text_of(path)
            for m in re.finditer(r'\[[^\]]*\]\(([^)\s]+)\)', text):
                target = m.group(1).split('#', 1)[0]
                if not target or re.match(r'^(https?:|mailto:|computer:)', target):
                    continue
                if not (path.parent / target).exists():
                    problems.append(f'{rel(path)}:{line_of(m)} -> {m.group(1)}')
        self.assertEqual(problems, [], 'Links in the documentation point to files that do not exist:\n'
                         + listing(problems))


class SourceFileTests(unittest.TestCase):

    def test_python_files_compile(self):
        problems = []
        for folder in ('backend', 'engine', 'tools'):
            for path in files('.py', under=ROOT / folder):
                try:
                    compile(path.read_text(encoding='utf-8'), str(path), 'exec')
                except SyntaxError as exc:
                    problems.append(f'{rel(path)}:{exc.lineno} {exc.msg}')
                except (UnicodeDecodeError, ValueError) as exc:
                    problems.append(f'{rel(path)}: {exc}')
        self.assertEqual(problems, [], 'Python files with a syntax error (bracket, colon, indentation?):\n'
                         + listing(problems))

    def test_json_files_are_valid(self):
        candidates = files('.json', under=ROOT / 'frontend' / 'src') + files('.json', under=ROOT / 'backend' / 'eeg_api')
        candidates.append(ROOT / 'frontend' / 'package.json')
        problems = []
        for path in candidates:
            data = path.read_bytes()
            if data.startswith(b'\xef\xbb\xbf'):
                problems.append(f'{rel(path)}: saved with a BOM (save it as UTF-8 without BOM)')
                continue
            try:
                json.loads(data.decode('utf-8'))
            except UnicodeDecodeError as exc:
                problems.append(f'{rel(path)}: no UTF-8 file ({exc})')
            except json.JSONDecodeError as exc:
                problems.append(f'{rel(path)}:{exc.lineno} column {exc.colno}: {exc.msg}')
        self.assertEqual(problems, [], 'These JSON files are no valid JSON:\n' + listing(problems)
                         + '\nUsually a comma is missing at the end of a line, or there is one too many after the last '
                           'entry; check the line before the named one, too.')

    def test_text_files_are_utf8(self):
        problems = []
        for path in files(*TEXT_SUFFIXES):
            data = path.read_bytes()
            try:
                data.decode('utf-8')
            except UnicodeDecodeError as exc:
                problems.append(f'{rel(path)}: not UTF-8 (byte {exc.start}), for example saved as "ANSI"')
                continue
            if path.suffix.lower() in NO_BOM_SUFFIXES and data.startswith(b'\xef\xbb\xbf'):
                problems.append(f'{rel(path)}: saved with a BOM')
        self.assertEqual(problems, [], 'Files in the wrong encoding (umlauts would break):\n'
                         + listing(problems) + '\nIn the editor choose "Save as" -> encoding "UTF-8" (without BOM).')

    def test_no_merge_conflict_markers(self):
        problems = []
        for path in files(*CODE_SUFFIXES):
            text = text_of(path)
            for m in re.finditer(r'^(<{7}|>{7})( |$)', text, re.M):
                problems.append(f'{rel(path)}:{line_of(m)}')
        self.assertEqual(problems, [], 'Leftovers of a merge (<<<<<<< / >>>>>>>) in the code:\n' + listing(problems))

    def test_no_forgotten_debugging_stops(self):
        problems = []
        for path in files('.js', '.mjs', '.vue', under=ROOT / 'frontend' / 'src'):
            text = text_of(path)
            for m in re.finditer(r'^\s*debugger\s*;?\s*$', text, re.M):
                problems.append(f'{rel(path)}:{line_of(m)} debugger')
        for folder in ('backend', 'engine'):
            for path in files('.py', under=ROOT / folder):
                if rel(path) in SELF:
                    continue
                text = text_of(path)
                for m in re.finditer(r'^\s*(breakpoint\(\)|import pdb\b|pdb\.set_trace\(\))', text, re.M):
                    problems.append(f'{rel(path)}:{line_of(m)} {m.group(1)}')
        self.assertEqual(problems, [], 'Forgotten breakpoints (the program would stop there):\n' + listing(problems))


class ConfigurationTests(unittest.TestCase):

    def test_requirements_are_valid_and_consistent(self):
        line_pattern = re.compile(r'^([A-Za-z0-9][A-Za-z0-9_.\-]*)(\[[\w,\s-]+\])?\s*'
                                  r'((?:===|==|>=|<=|~=|!=|>|<)\s*[\w.*+!-]+(?:\s*,\s*(?:==|>=|<=|~=|!=|>|<)\s*[\w.*+!-]+)*)?$')
        pins = {}
        problems = []
        for name in ('backend/requirements.txt', 'backend/requirements-test.txt', 'engine/requirements.txt'):
            path = ROOT / name
            if not path.exists():
                continue
            seen = set()
            for number, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), start=1):
                line = raw.split('#', 1)[0].strip()
                if not line:
                    continue
                m = line_pattern.match(line)
                if not m:
                    problems.append(f'{name}:{number} "{raw.strip()}" is no valid package line (for example package==1.2.3)')
                    continue
                package = re.sub(r'[-_.]+', '-', m.group(1)).lower()
                if package in seen:
                    problems.append(f'{name}:{number} {m.group(1)} is in the file twice')
                seen.add(package)
                pins.setdefault(package, {})[name] = (m.group(3) or '').replace(' ', '')
        for package, where in pins.items():
            versions = {v for v in where.values() if v}
            if len(versions) > 1:
                problems.append(f'{package}: different versions {where} (backend and engine should be the same)')
        self.assertEqual(problems, [], 'Problems in the requirements files (setup.bat would fail):\n'
                         + listing(problems))

    def test_the_licence_list_names_the_packages_in_use(self):
        path, lock = ROOT / 'THIRD-PARTY-NOTICES.md', ROOT / 'frontend' / 'package-lock.json'
        if not path.is_file() or not lock.is_file():
            self.skipTest('The licence list or package-lock.json is missing')
        listed = set(re.findall(r'^\| ([^\s|]+) \| ([^\s|]+) \|', path.read_text(encoding='utf-8'), re.M))
        used = set()
        for name in ('backend', 'engine'):
            used |= set(re.findall(r'^([\w.-]+)(?:\[[^\]]*\])?==([^\s;]+)',
                                   (ROOT / name / 'requirements.txt').read_text(encoding='utf-8'), re.M))
        for place, entry in json.loads(lock.read_text(encoding='utf-8'))['packages'].items():
            if 'node_modules/' in place and not entry.get('dev'):
                used.add((place.split('node_modules/', 1)[1].replace('/node_modules/', '/'), entry['version']))
        problems = [f'{name} {version} is missing in the list' for name, version in sorted(used - listed)]
        self.assertEqual(problems, [], 'THIRD-PARTY-NOTICES.md does not match the packages:\n' + listing(problems))

    def test_numbers_in_tests_md_are_current(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import count_tests
        path = ROOT / 'docs' / 'TESTS.md'
        if not path.is_file():
            self.skipTest('docs/TESTS.md is missing')
        text = path.read_bytes().decode('utf-8', errors='replace')
        self.assertGreater(len(count_tests.MARKER.findall(text)), 10, 'docs/TESTS.md: the marks <!--n:...--> are missing')
        problems = [f'{name}: written {written}, counted {counted}'
                    for name, written, counted in count_tests.stale(text, count_tests.counts(ROOT))]
        self.assertEqual(problems, [], 'Numbers in docs/TESTS.md are outdated:\n' + listing(problems)
                         + f'\nUpdate: {count_tests.COMMAND}')

    def test_both_languages_have_the_same_texts(self):
        def flat(data, prefix=''):
            out = {}
            for key, value in data.items():
                if isinstance(value, dict):
                    out.update(flat(value, f'{prefix}{key}.'))
                else:
                    out[f'{prefix}{key}'] = value
            return out
        try:
            de, en = (flat(json.loads((ROOT / 'frontend' / 'src' / 'locales' / f'{lang}.json').read_text(encoding='utf-8')))
                      for lang in ('de', 'en'))
        except (ValueError, OSError):
            self.skipTest('A text file is invalid, see test_json_files_are_valid')
        problems = [f'missing in en.json: {k}' for k in sorted(set(de) - set(en))]
        problems += [f'missing in de.json: {k}' for k in sorted(set(en) - set(de))]
        self.assertEqual(problems, [], 'German and English do not have the same texts:\n' + listing(problems))

    def test_research_data_and_secrets_stay_out_of_git(self):
        path = ROOT / '.gitignore'
        if not path.exists():
            self.skipTest('no .gitignore (project without git)')
        entries = {line.strip() for line in path.read_text(encoding='utf-8').splitlines()}
        needed = ['db.sqlite3', 'media/', 'backups/', '.env', 'backend/.secret_key', 'outbox/', 'lsl_recordings/',
                  'python-paket/', 'engine/recording.json',
                  'backend/db_unpacked_*', 'media_before_restore_*/', 'media_restore_*/',
                  'test-results/', 'frontend/e2e/.data/', 'frontend/e2e/.auth/', 'frontend/e2e/report/',
                  'frontend/e2e/results/', 'frontend/coverage/', '/build/', '/logs/', 'backend/logs/', 'engine/logs/',
                  '/EEG-Framework-Offline-Installer.exe', '/EEG-Framework-Installer.exe',
                  '/EEG-Framework-Dev-Installer.exe', '*.bundle']
        missing = [entry for entry in needed if entry not in entries]
        self.assertEqual(missing, [], f'.gitignore no longer protects this data: {missing}. Otherwise study data, '
                                      'backups, passwords or results of test runs end up in git with the next commit.')

    def names_for_git(self):
        try:
            result = subprocess.run(['git', '-c', 'core.quotePath=false', 'ls-files', '--cached', '--others',
                                     '--exclude-standard'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8',
                                    errors='replace', timeout=60)
        except (OSError, subprocess.SubprocessError):
            self.skipTest('git not found')
        if result.returncode != 0:
            self.skipTest('no git project')
        return result.stdout.splitlines()

    def test_file_and_folder_names_are_english(self):
        def words(name):
            return set(re.findall('[a-z]+', re.sub('([A-Z])', r' \1', name).lower()))
        found = [name for name in self.names_for_git() if not name.isascii() or GERMAN_NAME_WORDS & words(name)]
        self.assertEqual(found, [], 'These names are German. Files and folders have English names, only the ending .de '
                                    'marks a German text (GERMAN_NAME_WORDS in tools/project_checks.py):\n' + listing(found))

    def test_nothing_from_test_runs_or_builds_can_be_committed(self):
        generated = re.compile(r'(^|/)(test-results|build|coverage|media|backups|logs|outbox|lsl_recordings|python-paket|'
                               r'__pycache__|node_modules|venv)/|^frontend/e2e/(report|results|\.data|\.auth)/|'
                               r'\.(sqlite3|log|exe|zip|xdf|pyc|bundle)$')
        found = [line for line in self.names_for_git() if generated.search(line)]
        self.assertEqual(found, [], 'These files come from test runs, builds or daily use and "git add -A" would '
                                    'put them into the repository. Add them to .gitignore or take them out with '
                                    '"git rm --cached":\n' + listing(found))


class ReadableCodeTests(unittest.TestCase):

    @staticmethod
    def python_files():
        found = [path for name in ('backend', 'engine', 'tools') for path in files('.py', under=ROOT / name)]
        return [path for path in found if not {'tests', 'tool_tests', 'migrations'} & set(path.relative_to(ROOT).parts)]

    def test_lines_stay_short(self):
        problems = [f'{rel(path)}:{number} ({len(line)} characters)' for path in self.python_files()
                    for number, line in enumerate(text_of(path).splitlines(), start=1) if len(line) > MAX_LINE]
        self.assertEqual(problems, [], f'Lines over {MAX_LINE} characters are hard to read. Please wrap them:\n'
                                       + listing(problems))

    def test_functions_stay_small(self):
        problems = []
        for path in self.python_files():
            for node in ast.walk(ast.parse(text_of(path))):
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                lines = node.end_lineno - node.lineno + 1
                branches = sum(isinstance(part, BRANCHES) for part in ast.walk(node))
                if lines > MAX_FUNCTION_LINES or branches > MAX_BRANCHES:
                    problems.append(f'{rel(path)}: {node.name} ({lines} lines, {branches} branches)')
        self.assertEqual(problems, [], f'At most {MAX_FUNCTION_LINES} lines and {MAX_BRANCHES} branches per function. '
                                       'Please split it into small steps with speaking names:\n' + listing(problems))


class ImportDirectionTests(unittest.TestCase):

    BACKEND_LAYERS = ('models', 'services', 'serializers', 'views')
    WEB_LAYERS = (('utils', 'config'), ('services',), ('composables',), ('components',), ('layouts', 'views'), ('router',))
    MESSAGES_FOR_SERVICES = {'composables/useToast', 'composables/useGlobalModal'}

    def test_the_server_imports_only_downwards(self):
        app = ROOT / 'backend' / 'eeg_api'
        problems = []
        for level, layer in enumerate(self.BACKEND_LAYERS):
            above = tuple(f'eeg_api.{name}' for name in self.BACKEND_LAYERS[level + 1:])
            for path in files('.py', under=app / layer):
                modules = [node.module or '' for node in ast.walk(ast.parse(text_of(path))) if isinstance(node, ast.ImportFrom)]
                problems += [f'{rel(path)} -> {module}' for module in modules if above and module.startswith(above)]
        self.assertEqual(problems, [], 'Direction in the server: views -> serializers -> services -> models. '
                                       'Please move down what both need:\n' + listing(problems))

    def test_the_web_app_imports_only_downwards(self):
        source = ROOT / 'frontend' / 'src'
        level_of = {name: level for level, names in enumerate(self.WEB_LAYERS) for name in names}
        problems = []
        for path in files('.js', '.vue', under=source):
            own = level_of.get(path.relative_to(source).parts[0])
            for target in re.findall(r"from '@/([\w./-]+)'", text_of(path)):
                other = level_of.get(target.split('/')[0])
                messages = path.relative_to(source).parts[0] == 'services' and target in self.MESSAGES_FOR_SERVICES
                if None not in (own, other) and other > own and not messages:
                    problems.append(f'{rel(path)} -> {target}')
        self.assertEqual(problems, [], 'Direction in the web app: views -> components -> composables -> services -> utils. '
                                       'Please move down what both need:\n' + listing(problems))


def load_tests(loader, standard_tests, pattern):
    folder = ROOT / 'tools' / 'tool_tests'
    if not folder.is_dir() or os.environ.get('EEG_SKIP_TOOL_TESTS') == '1':
        return standard_tests
    try:
        standard_tests.addTests(loader.discover(str(folder), pattern='test_*.py', top_level_dir=str(folder.parent)))
    except Exception as exc:
        message = f'The tests of the tools (tools/tool_tests) cannot be loaded: {exc!r}'

        class ToolTests(unittest.TestCase):
            def test_the_tool_tests_can_be_loaded(self):
                self.fail(message)
        standard_tests.addTests(loader.loadTestsFromTestCase(ToolTests))
    return standard_tests


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
        sys.stderr.reconfigure(errors='replace')
    print(f'Project checks for {ROOT}')
    unittest.main(verbosity=2)
