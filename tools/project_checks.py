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
    return shown + (f'\n  ... und {len(problems) - MAX_LISTED} weitere' if len(problems) > MAX_LISTED else '')


def bat_files():
    return sorted(set(ROOT.glob('*.bat')) | set((ROOT / 'tools').glob('*.bat')))


class BatchFileTests(unittest.TestCase):

    def test_batch_files_are_readable_for_cmd(self):
        problems = []
        for path in bat_files():
            data = path.read_bytes()
            if data.startswith(b'\xef\xbb\xbf'):
                problems.append(f'{rel(path)}: beginnt mit einer BOM-Markierung (in UTF-8 "mit BOM" gespeichert). '
                                'Die erste Zeile wird dann nicht erkannt')
            if re.search(rb'(?<!\r)\n', data):
                problems.append(f'{rel(path)}: Zeilenenden nur mit LF (Unix). cmd.exe verliert dann Sprungmarken. '
                                'Bitte mit Windows-Zeilenenden (CRLF) speichern')
            if any(byte > 127 for byte in data):
                problems.append(f'{rel(path)}: enthält Umlaute oder Sonderzeichen. Das Konsolenfenster zeigt sie falsch an '
                                '(ae, oe, ue, ss schreiben)')
        self.assertEqual(problems, [], 'Batch-Dateien, die so nicht zuverlässig laufen:\n' + listing(problems))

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
                    problems.append(f'{rel(path)}:{line} springt zu ":{m.group(1)}", die Marke gibt es nicht')
        self.assertEqual(problems, [], 'Sprungmarken fehlen (goto/call):\n' + listing(problems))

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
                    problems.append(f'{rel(path)}:{line} nennt "{m.group(1)}", die Datei gibt es nicht')
        self.assertEqual(problems, [], 'Batch-Dateien rufen Dateien auf, die es nicht (mehr) gibt:\n' + listing(problems))

    def test_the_project_folder_may_have_an_ampersand_in_its_name(self):
        problems = []
        for path in bat_files():
            for number, line in enumerate(text_of(path).splitlines(), start=1):
                problems += [f'{rel(path)}:{number} nennt den Ordner außerhalb der Anführungszeichen'
                             for place in re.finditer('%~dp0', line) if line[:place.start()].count('"') % 2 == 0]
        self.assertEqual(problems, [], 'In einem Ordner wie "Forschung & Lehre" zerfällt der Befehl:\n' + listing(problems))

    def test_every_start_brings_the_database_up_to_date(self):
        path = ROOT / 'start.bat'
        if not path.is_file():
            self.skipTest('start.bat fehlt')
        problems = []
        for number, line in enumerate(text_of(path).splitlines(), start=1):
            if line.strip().lower().startswith('rem'):
                continue
            starts_server = re.search(r'manage\.py\s+runserver|\bserve\.py\b', line)
            if starts_server and not re.search(r'manage\.py\s+migrate\b', line[:starts_server.start()]):
                problems.append(f'start.bat:{number} startet den Server ohne "manage.py migrate --no-input" davor')
        self.assertEqual(problems, [], 'Nach einem Update fehlen der Datenbank sonst Spalten (Serverfehler):\n'
                         + listing(problems))


class GitHookTests(unittest.TestCase):

    def test_git_hooks_can_be_started(self):
        problems = []
        for path in sorted((ROOT / 'tools' / 'githooks').glob('*')):
            data = path.read_bytes()
            if b'\r\n' in data:
                problems.append(f'{rel(path)}: Windows-Zeilenenden (CRLF). git kann den Hook dann nicht starten '
                                '("bad interpreter"); mit Unix-Zeilenenden (LF) speichern')
            if not data.startswith(b'#!/bin/sh'):
                problems.append(f'{rel(path)}: die erste Zeile muss #!/bin/sh sein')
        self.assertEqual(problems, [], 'Der git-Hook läuft so nicht:\n' + listing(problems))

    def test_hook_keeps_its_line_ends_in_git(self):
        if not (ROOT / 'tools' / 'githooks').exists():
            self.skipTest('kein git-Hook')
        attributes = ROOT / '.gitattributes'
        text = attributes.read_text(encoding='utf-8') if attributes.exists() else ''
        self.assertIn('tools/githooks/* text eol=lf', text, '.gitattributes muss "tools/githooks/* text eol=lf" '
                      'enthalten. Sonst macht git auf Windows beim Auschecken CRLF daraus und der Hook startet nicht.')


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
        self.assertEqual(problems, [], 'Hier wird pip über die pip.exe des venv aufgerufen:\n' + listing(problems)
                         + '\nDiese pip.exe merkt sich den Ordner, in dem das venv angelegt wurde; nach dem Verschieben '
                           'oder Umbenennen des Projektordners kommt "Fatal error in launcher". Immer so schreiben:  '
                           'venv\\Scripts\\python.exe -m pip install ...')

    def test_management_commands_exist(self):
        own = {path.stem for path in (ROOT / 'backend' / 'eeg_api' / 'management' / 'commands').glob('*.py')}
        problems = []
        for path in files('.bat', '.md', '.txt', '.mjs'):
            text = text_of(path)
            for m in re.finditer(r'manage\.py\s+([a-z_]+)', text):
                if m.group(1) not in own | DJANGO_COMMANDS:
                    problems.append(f'{rel(path)}:{line_of(m)} manage.py {m.group(1)}')
        self.assertEqual(problems, [], 'Diese manage.py-Befehle gibt es nicht (Tippfehler oder umbenannt?):\n'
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
        self.assertEqual(problems, [], f'Diese npm-Befehle fehlen in frontend/package.json ({", ".join(scripts)}):\n'
                         + listing(problems))

    def test_links_in_the_documentation_exist(self):
        problems = []
        for path in [ROOT / 'README.md', ROOT / 'README.de.md', *sorted((ROOT / 'docs').glob('*.md')),
                     *sorted((ROOT / 'docs' / 'anleitungen').glob('*.md')),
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
        self.assertEqual(problems, [], 'Links in der Dokumentation zeigen auf Dateien, die es nicht gibt:\n'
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
        self.assertEqual(problems, [], 'Python-Dateien mit Syntaxfehler (Klammer, Doppelpunkt, Einrückung?):\n'
                         + listing(problems))

    def test_json_files_are_valid(self):
        candidates = files('.json', under=ROOT / 'frontend' / 'src') + files('.json', under=ROOT / 'backend' / 'eeg_api')
        candidates.append(ROOT / 'frontend' / 'package.json')
        problems = []
        for path in candidates:
            data = path.read_bytes()
            if data.startswith(b'\xef\xbb\xbf'):
                problems.append(f'{rel(path)}: mit BOM gespeichert (in UTF-8 ohne BOM speichern)')
                continue
            try:
                json.loads(data.decode('utf-8'))
            except UnicodeDecodeError as exc:
                problems.append(f'{rel(path)}: keine UTF-8-Datei ({exc})')
            except json.JSONDecodeError as exc:
                problems.append(f'{rel(path)}:{exc.lineno} Spalte {exc.colno}: {exc.msg}')
        self.assertEqual(problems, [], 'Diese JSON-Dateien sind kein gültiges JSON:\n' + listing(problems)
                         + '\nMeist fehlt ein Komma am Zeilenende oder nach dem letzten Eintrag steht eins zu viel; '
                           'auch die Zeile vor der genannten prüfen.')

    def test_text_files_are_utf8(self):
        problems = []
        for path in files(*TEXT_SUFFIXES):
            data = path.read_bytes()
            try:
                data.decode('utf-8')
            except UnicodeDecodeError as exc:
                problems.append(f'{rel(path)}: nicht UTF-8 (Byte {exc.start}), z. B. als "ANSI" gespeichert')
                continue
            if path.suffix.lower() in NO_BOM_SUFFIXES and data.startswith(b'\xef\xbb\xbf'):
                problems.append(f'{rel(path)}: mit BOM gespeichert')
        self.assertEqual(problems, [], 'Dateien in der falschen Kodierung (Umlaute würden kaputtgehen):\n'
                         + listing(problems) + '\nIm Editor "Speichern unter" -> Kodierung "UTF-8" (ohne BOM) wählen.')

    def test_no_merge_conflict_markers(self):
        problems = []
        for path in files(*CODE_SUFFIXES):
            text = text_of(path)
            for m in re.finditer(r'^(<{7}|>{7})( |$)', text, re.M):
                problems.append(f'{rel(path)}:{line_of(m)}')
        self.assertEqual(problems, [], 'Reste eines Zusammenführens (<<<<<<< / >>>>>>>) im Code:\n' + listing(problems))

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
        self.assertEqual(problems, [], 'Vergessene Haltepunkte (das Programm bliebe dort stehen):\n' + listing(problems))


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
                    problems.append(f'{name}:{number} "{raw.strip()}" ist keine gültige Paketangabe (z. B. paket==1.2.3)')
                    continue
                package = re.sub(r'[-_.]+', '-', m.group(1)).lower()
                if package in seen:
                    problems.append(f'{name}:{number} {m.group(1)} steht doppelt in der Datei')
                seen.add(package)
                pins.setdefault(package, {})[name] = (m.group(3) or '').replace(' ', '')
        for package, where in pins.items():
            versions = {v for v in where.values() if v}
            if len(versions) > 1:
                problems.append(f'{package}: verschiedene Versionen {where} (Backend und Engine sollten gleich sein)')
        self.assertEqual(problems, [], 'Probleme in den requirements-Dateien (setup.bat würde scheitern):\n'
                         + listing(problems))

    def test_the_licence_list_names_the_packages_in_use(self):
        path, lock = ROOT / 'THIRD-PARTY-NOTICES.md', ROOT / 'frontend' / 'package-lock.json'
        if not path.is_file() or not lock.is_file():
            self.skipTest('Lizenzliste oder package-lock.json fehlt')
        listed = set(re.findall(r'^\| ([^\s|]+) \| ([^\s|]+) \|', path.read_text(encoding='utf-8'), re.M))
        used = set()
        for name in ('backend', 'engine'):
            used |= set(re.findall(r'^([\w.-]+)(?:\[[^\]]*\])?==([^\s;]+)',
                                   (ROOT / name / 'requirements.txt').read_text(encoding='utf-8'), re.M))
        for place, entry in json.loads(lock.read_text(encoding='utf-8'))['packages'].items():
            if 'node_modules/' in place and not entry.get('dev'):
                used.add((place.split('node_modules/', 1)[1].replace('/node_modules/', '/'), entry['version']))
        problems = [f'{name} {version} fehlt in der Liste' for name, version in sorted(used - listed)]
        self.assertEqual(problems, [], 'THIRD-PARTY-NOTICES.md passt nicht zu den Paketen:\n' + listing(problems))

    def test_numbers_in_tests_md_are_current(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import testzahlen
        path = ROOT / 'docs' / 'TESTS.md'
        if not path.is_file():
            self.skipTest('docs/TESTS.md fehlt')
        text = path.read_bytes().decode('utf-8', errors='replace')
        self.assertGreater(len(testzahlen.MARKER.findall(text)), 10, 'docs/TESTS.md: die Marken <!--n:...--> fehlen')
        problems = [f'{name}: steht mit {written} da, gezählt {counted}'
                    for name, written, counted in testzahlen.stale(text, testzahlen.counts(ROOT))]
        self.assertEqual(problems, [], 'Zahlen in docs/TESTS.md veraltet:\n' + listing(problems)
                         + f'\nAktualisieren: {testzahlen.COMMAND}')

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
            self.skipTest('Textdatei ungültig, siehe test_json_files_are_valid')
        problems = [f'fehlt in en.json: {k}' for k in sorted(set(de) - set(en))]
        problems += [f'fehlt in de.json: {k}' for k in sorted(set(en) - set(de))]
        self.assertEqual(problems, [], 'Deutsch und Englisch haben nicht dieselben Texte:\n' + listing(problems))

    def test_research_data_and_secrets_stay_out_of_git(self):
        path = ROOT / '.gitignore'
        if not path.exists():
            self.skipTest('kein .gitignore (Projekt ohne git)')
        entries = {line.strip() for line in path.read_text(encoding='utf-8').splitlines()}
        needed = ['db.sqlite3', 'media/', 'backups/', '.env', 'backend/.secret_key', 'outbox/', 'lsl_recordings/',
                  'python-paket/', 'engine/recording.json',
                  'backend/db_unpacked_*', 'media_before_restore_*/', 'media_restore_*/',
                  'test-results/', 'frontend/e2e/.data/', 'frontend/e2e/.auth/', 'frontend/e2e/report/',
                  'frontend/e2e/results/', 'frontend/coverage/', '/build/', '/logs/', 'backend/logs/', 'engine/logs/',
                  '/EEG-Framework-Offline-Installer.exe', '/EEG-Framework-Installer.exe',
                  '/EEG-Framework-Dev-Installer.exe', '*.bundle']
        missing = [entry for entry in needed if entry not in entries]
        self.assertEqual(missing, [], f'.gitignore schützt diese Daten nicht mehr: {missing}. Sonst landen Studiendaten, '
                                      'Sicherungen, Passwörter oder Ergebnisse von Testläufen beim nächsten Commit in git.')

    def test_nothing_from_test_runs_or_builds_can_be_committed(self):
        try:
            result = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard'], cwd=ROOT,
                                    capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
        except (OSError, subprocess.SubprocessError):
            self.skipTest('git nicht gefunden')
        if result.returncode != 0:
            self.skipTest('kein git-Projekt')
        generated = re.compile(r'(^|/)(test-results|build|coverage|media|backups|logs|outbox|lsl_recordings|python-paket|'
                               r'__pycache__|node_modules|venv)/|^frontend/e2e/(report|results|\.data|\.auth)/|'
                               r'\.(sqlite3|log|exe|zip|xdf|pyc|bundle)$')
        found = [line for line in result.stdout.splitlines() if generated.search(line)]
        self.assertEqual(found, [], 'Diese Dateien entstehen bei Testläufen, Builds oder im Betrieb und würden mit '
                                    '"git add -A" ins Repository kommen. In .gitignore aufnehmen oder mit '
                                    '"git rm --cached" aus git nehmen:\n' + listing(found))


class ReadableCodeTests(unittest.TestCase):

    @staticmethod
    def python_files():
        found = [path for name in ('backend', 'engine', 'tools') for path in files('.py', under=ROOT / name)]
        return [path for path in found if not {'tests', 'werkzeugtests', 'migrations'} & set(path.relative_to(ROOT).parts)]

    def test_lines_stay_short(self):
        problems = [f'{rel(path)}:{number} ({len(line)} Zeichen)' for path in self.python_files()
                    for number, line in enumerate(text_of(path).splitlines(), start=1) if len(line) > MAX_LINE]
        self.assertEqual(problems, [], f'Zeilen über {MAX_LINE} Zeichen sind schwer zu lesen. Bitte umbrechen:\n'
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
                    problems.append(f'{rel(path)}: {node.name} ({lines} Zeilen, {branches} Verzweigungen)')
        self.assertEqual(problems, [], f'Höchstens {MAX_FUNCTION_LINES} Zeilen und {MAX_BRANCHES} Verzweigungen je Funktion. '
                                       'Bitte in kleine Schritte mit sprechenden Namen aufteilen:\n' + listing(problems))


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
        self.assertEqual(problems, [], 'Richtung im Server: views -> serializers -> services -> models. '
                                       'Bitte nach unten verschieben, was beide brauchen:\n' + listing(problems))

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
        self.assertEqual(problems, [], 'Richtung in der Oberfläche: views -> components -> composables -> services -> utils. '
                                       'Bitte nach unten verschieben, was beide brauchen:\n' + listing(problems))


def load_tests(loader, standard_tests, pattern):
    folder = ROOT / 'tools' / 'werkzeugtests'
    if not folder.is_dir() or os.environ.get('EEG_SKIP_TOOL_TESTS') == '1':
        return standard_tests
    try:
        standard_tests.addTests(loader.discover(str(folder), pattern='test_*.py', top_level_dir=str(folder.parent)))
    except Exception as exc:
        message = f'Die Tests der Werkzeuge (tools/werkzeugtests) lassen sich nicht laden: {exc!r}'

        class ToolTests(unittest.TestCase):
            def test_the_tool_tests_can_be_loaded(self):
                self.fail(message)
        standard_tests.addTests(loader.loadTestsFromTestCase(ToolTests))
    return standard_tests


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
        sys.stderr.reconfigure(errors='replace')
    print(f'Projektprüfungen für {ROOT}')
    unittest.main(verbosity=2)
