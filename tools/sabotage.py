import json
import os
import re
import shutil
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COPY_IGNORE = shutil.ignore_patterns(
    'node_modules', 'venv', '.venv', '__pycache__', '.git', 'dist', 'test-results', 'media', 'backups', 'outbox',
    'lsl_recordings', 'cache', 'python-paket', 'logs', 'report', 'results', '.data', '.auth', 'coverage', 'htmlcov',
    'Claude outputs',
    'LabRecorder', 'build', '*.sqlite3', '*.sqlite3-*', '.secret_key', '.env', 'media_before_restore_*', '*.zip', '*.xdf')


def replace(path, old, new):
    def apply(root):
        file = root / path
        text = file.read_text(encoding='utf-8')
        if old not in text:
            return False
        file.write_text(text.replace(old, new, 1), encoding='utf-8')
        return True
    return apply


def replace_regex(path, pattern, new):
    def apply(root):
        file = root / path
        text = file.read_text(encoding='utf-8')
        changed, count = re.subn(pattern, new, text, count=1, flags=re.M)
        if not count:
            return False
        file.write_text(changed, encoding='utf-8')
        return True
    return apply


def remove_last(path, old):
    def apply(root):
        file = root / path
        text = file.read_text(encoding='utf-8')
        index = text.rfind(old)
        if index < 0:
            return False
        file.write_text(text[:index] + text[index + len(old):], encoding='utf-8')
        return True
    return apply


def append(path, extra):
    def apply(root):
        file = root / path
        if not file.exists():
            return False
        file.write_text(file.read_text(encoding='utf-8') + extra, encoding='utf-8')
        return True
    return apply


def remove_json_key(path, dotted):
    def apply(root):
        file = root / path
        data = json.loads(file.read_text(encoding='utf-8'))
        node = data
        *parents, leaf = dotted.split('.')
        for part in parents:
            node = node.get(part) if isinstance(node, dict) else None
            if node is None:
                return False
        if leaf not in node:
            return False
        del node[leaf]
        file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        return True
    return apply


def rename(path, new_name):
    def apply(root):
        file = root / path
        if not file.exists():
            return False
        file.rename(file.with_name(new_name))
        return True
    return apply


def unix_line_ends(path):
    def apply(root):
        file = root / path
        data = file.read_bytes()
        if b'\r\n' not in data:
            return False
        file.write_bytes(data.replace(b'\r\n', b'\n'))
        return True
    return apply


def into_class(path, class_name, lines):
    return replace_regex(path, rf'^(class {class_name}\(.*\):[ \t]*\r?\n)', lambda m: m.group(1) + lines)


@dataclass
class Probe:
    title: str
    layer: str
    files: tuple
    mutate: object
    expect: str
    labels: tuple = ()
    status: str = ''
    seconds: float = 0
    detail: str = field(default='')


SAFETY = 'eeg_api.tests.system.test_safety_net'
SMOKE = 'eeg_api.tests.system.test_smoke_api.DemoDataSmokeTests'
DE = 'frontend/src/locales/de.json'
EN = 'frontend/src/locales/en.json'
PIP_EXE = 'venv' + '\\Scripts\\' + 'pip install -r requirements.txt'

PROBES = [
    Probe('Ein Text wird in en.json gelöscht', 'frontend', (EN,),
          remove_json_key(EN, 'settings.auto_backup'), 'settings.auto_backup'),
    Probe('In de.json fehlt ein Komma', 'projekt', (DE,),
          replace_regex(DE, r'",\r?\n', '"\n'), 'de.json'),
    Probe('Ein HTML-Tag wird nicht geschlossen', 'frontend', ('frontend/src/views/NotFoundView.vue',),
          remove_last('frontend/src/views/NotFoundView.vue', '</div>'), 'NotFoundView.vue'),
    Probe('Eine Komponente wird umbenannt', 'frontend',
          ('frontend/src/components/ui/BaseInputError.vue', 'frontend/src/components/ui/BaseInputFehler.vue'),
          rename('frontend/src/components/ui/BaseInputError.vue', 'BaseInputFehler.vue'), 'BaseInputError'),
    Probe('In Python-Code fehlt ein Doppelpunkt', 'projekt', ('backend/eeg_api/services/analysis/stats.py',),
          append('backend/eeg_api/services/analysis/stats.py', '\n\ndef kaputt()\n    return 1\n'), 'stats.py'),
    Probe('Eine Zeile Python wird unlesbar lang', 'projekt', ('backend/eeg_api/services/analysis/stats.py',),
          append('backend/eeg_api/services/analysis/stats.py', '\n\nLANGE_LISTE = [' + '1, ' * 60 + ']\n'),
          'test_lines_stay_short'),
    Probe('Eine Funktion bekommt 30 Verzweigungen', 'projekt', ('backend/eeg_api/services/analysis/stats.py',),
          append('backend/eeg_api/services/analysis/stats.py',
                 '\n\ndef alles_auf_einmal(value):\n' + '    if value:\n        value -= 1\n' * 30 + '    return value\n'),
          'test_functions_stay_small'),
    Probe('Eine Anleitung nutzt die pip.exe des venv', 'projekt', ('README.md',),
          append('README.md', f'\n{PIP_EXE}\n'), 'README.md'),
    Probe('start.bat wird mit Unix-Zeilenenden gespeichert', 'projekt', ('start.bat',),
          unix_line_ends('start.bat'), 'start.bat'),
    Probe('Eine Sprungmarke in start.bat wird umbenannt', 'projekt', ('start.bat',),
          replace_regex('start.bat', r'^:serve\b', ':server'), ':serve'),
    Probe('Die Berichte der Klicktests sind nicht mehr von git ausgenommen', 'projekt', ('.gitignore',),
          replace_regex('.gitignore', r'^frontend/e2e/report/\n', ''), 'frontend/e2e/report/'),
    Probe('Eine verlinkte Anleitung wird umbenannt', 'projekt', ('docs/addons.md', 'docs/addon.md'),
          rename('docs/addons.md', 'addon.md'), 'addons.md'),
    Probe('Eine Adresse wird ohne Anmeldung geöffnet (public = True)', 'backend', ('backend/eeg_api/views/stimulus.py',),
          into_class('backend/eeg_api/views/stimulus.py', 'StimulusViewSet', '    public = True\n'), 'StimulusViewSet',
          (f'{SAFETY}.AccessRuleTests.test_only_the_login_addresses_work_without_login',
           f'{SAFETY}.AccessRuleTests.test_list_of_public_views_is_unchanged')),
    Probe('Die Rechteprüfung einer Ansicht wird abgeschaltet', 'backend', ('backend/eeg_api/views/masterdata.py',),
          into_class('backend/eeg_api/views/masterdata.py', 'LocationViewSet', '    permission_classes = []\n'),
          'LocationViewSet', (f'{SAFETY}.AccessRuleTests.test_every_view_checks_login_and_rights',)),
    Probe('Die Rolle "Nur Auswertung" bekommt ein Löschrecht', 'backend',
          ('backend/eeg_api/migrations/0002_standard_data.py',),
          replace('backend/eeg_api/migrations/0002_standard_data.py',
                  "'studies': 'view', 'reports': 'view', 'export': 'view', 'subjects': 'view',",
                  "'studies': 'delete', 'reports': 'view', 'export': 'view', 'subjects': 'view',"), 'analyst',
          (f'{SAFETY}.DefaultRoleTests', f'{SAFETY}.AccessRuleTests.test_read_only_role_changes_nothing')),
    Probe('Ein Modell bekommt ein Feld, aber keine Migration', 'backend', ('backend/eeg_api/models/masterdata.py',),
          into_class('backend/eeg_api/models/masterdata.py', 'Location',
                     "    probe_note = models.TextField(blank=True, default='')\n"),
          'makemigrations', (f'{SAFETY}.CodeHealthTests.test_no_model_change_without_migration',)),
    Probe('In einer E-Mail-Vorlage fehlt {% endif %}', 'backend',
          ('backend/eeg_api/templates/eeg_api/mail/de/test.body.txt',),
          append('backend/eeg_api/templates/eeg_api/mail/de/test.body.txt', '\n{% if empfaenger %}Hallo\n'),
          'test.body.txt', (f'{SAFETY}.MailTemplateTests',)),
    Probe('Eine Ansicht stürzt mit echten Daten ab', 'backend', ('backend/eeg_api/views/masterdata.py',),
          into_class('backend/eeg_api/views/masterdata.py', 'LocationViewSet',
                     "    def list(self, request, *args, **kwargs):\n        raise RuntimeError('Absturz zum Test')\n"),
          'locations', (f'{SMOKE}.test_no_address_answers_with_a_server_error',)),
    Probe('Der Server der neuen Installation bekommt doch die Demostudie', 'projekt',
          ('frontend/playwright.config.js', 'tools/werkzeugtests/test_klicktests.py'),
          replace('frontend/playwright.config.js', "EEG_E2E_DEMO: '0', ", ''),
          'test_config_helpers_and_runner_name_the_same_ports'),
    Probe('Eine Zahl in docs/TESTS.md wird von Hand geändert', 'projekt', ('docs/TESTS.md',),
          replace_regex('docs/TESTS.md', r'<!--n:klick_tests-->\d+<!--/n-->', '<!--n:klick_tests-->999<!--/n-->'),
          'test_numbers_in_tests_md_are_current'),
    Probe('Das Hilfepaket bekommt jedes angemeldete Konto', 'backend', ('backend/eeg_api/views/support.py',),
          into_class('backend/eeg_api/views/support.py', 'HelpPackageView', '    auth_endpoint = True\n'),
          'test_a_role_without_the_administration_gets_no_package', ('eeg_api.tests.system.test_support.HelpPackageTests',)),
    Probe('Die Karte eines Rundgangs darf wieder außerhalb des Fensters stehen', 'frontend',
          ('frontend/src/utils/help/tours.js',),
          lambda root: (replace('frontend/src/utils/help/tours.js',
                                '    bottom: box.bottom + gap + pop.height <= view.height - margin && box.bottom + gap >= '
                                'margin,',
                                '    bottom: box.bottom + gap + pop.height <= view.height - margin,')(root)
                        and replace('frontend/src/utils/help/tours.js',
                                    '  const clampTop = (y) => Math.min(Math.max(margin, y), view.height - pop.height - '
                                    'margin)\n',
                                    '  const clampTop = (y) => y\n')(root)),
          'the card of a tour stays inside the window'),
]
LAYERS = ('projekt', 'frontend', 'backend', 'engine', 'seiten')


def more_probes():
    entries = json.loads((ROOT / 'tools' / 'sabotage_proben.json').read_text(encoding='utf-8'))
    return [Probe(entry['title'], entry['layer'], (entry['file'],), replace(entry['file'], entry['old'], entry['new']),
                  entry['expect'], (entry['test'],) if 'test' in entry else ()) for entry in entries]


PROBES += more_probes()


def link_packages(copy, frontend):
    source, target = frontend / 'node_modules', copy / 'frontend' / 'node_modules'
    if not source.is_dir() or target.exists():
        return
    if os.name == 'nt':
        import _winapi
        _winapi.CreateJunction(str(source), str(target))
    else:
        target.symlink_to(source, target_is_directory=True)


def unlink_packages(copy):
    target = copy / 'frontend' / 'node_modules'
    if target.is_symlink():
        target.unlink()
    elif os.name == 'nt' and target.exists():
        try:
            os.rmdir(target)
        except OSError:
            pass


def remove_copy(copy):
    unlink_packages(copy)
    if not (copy / 'frontend' / 'node_modules').exists():
        shutil.rmtree(copy, ignore_errors=True)


def make_copy(target):
    if target.exists():
        remove_copy(target)
    target.mkdir(parents=True)
    for entry in ROOT.iterdir():
        if entry.name in ('test-results', 'node_modules', '.git', 'media', 'backups', 'outbox', 'lsl_recordings',
                          'python-paket', 'Claude outputs', 'cache', 'build') or entry.name.startswith('media_before_restore'):
            continue
        if entry.is_dir():
            shutil.copytree(entry, target / entry.name, ignore=COPY_IGNORE)
        elif entry.is_file() and not entry.name.endswith(('.zip', '.sqlite3', '.exe')):
            shutil.copy2(entry, target / entry.name)


def restore(copy, files):
    for name in files:
        original, copied = ROOT / name, copy / name
        if original.exists():
            copied.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, copied)
        elif copied.exists():
            copied.unlink()


def command_for(probe, copy, runner):
    if probe.layer == 'projekt':
        tools = not probe.files or any(name.startswith('tools/') for name in probe.files)
        return ([sys.executable, str(ROOT / 'tools' / 'project_checks.py')], ROOT,
                {'EEG_CHECK_ROOT': copy, 'EEG_SKIP_TOOL_TESTS': '0' if tools else '1'})
    if probe.layer == 'frontend':
        return ([runner.NODE or 'node', runner.node_script('vitest', 'vitest.mjs'), 'run', 'tests/unit/safety'],
                runner.FRONTEND, {'EEG_CHECK_ROOT': copy})
    if probe.layer == 'seiten':
        return ([runner.NODE or 'node', runner.node_script('vitest', 'vitest.mjs'), 'run', *probe.labels], copy / 'frontend', {})
    if probe.layer == 'engine':
        return ([str(runner.ENGINE_PY), '-m', 'unittest', *probe.labels], copy / 'engine',
                {'PYTHONPATH': copy / 'engine' / 'tests'})
    return [str(runner.BACKEND_PY), 'manage.py', 'test', *probe.labels, '--noinput'], copy / 'backend', {}


def available(layer, runner):
    if layer in ('frontend', 'seiten'):
        return runner.need_frontend()
    if layer == 'backend':
        return runner.need_backend()
    if layer == 'engine':
        return runner.need_engine()
    return True, '', None


def run_tests_in_copy(probe, heading, copy, runner, log):
    command, cwd, env = command_for(probe, copy, runner)
    with open(log, 'a', encoding='utf-8') as handle:
        handle.write(f'\n\n######## {heading} ########\n')
    return runner.run_command(command, cwd, runner.child_env(**env), log, 3600, echo=False)


def baseline_of(layer, copy, runner, log):
    ok, why, fix = available(layer, runner)
    if not ok:
        return f'übersprungen: {why} {runner.fix_hint(fix)}'.strip(), set()
    labels = sorted({label for probe in PROBES if probe.layer == layer for label in probe.labels})
    print(f'\nAusgangslage {layer}: läuft ...')
    untouched = Probe('Ausgangslage', layer, (), None, '', tuple(labels))
    code, lines = run_tests_in_copy(untouched, f'Ausgangslage {layer}', copy, runner, log)
    if code == 0:
        print('  -> grün')
        return '', set()
    state = 'rot (schon ohne eingebauten Fehler, erst die normalen Tests reparieren)'
    print(f'  -> {state}')
    if layer != 'backend':
        return state, set()
    matches = (re.match(r'^(?:FAIL|ERROR): \S+ \(([\w.]+)\)', line) for line in lines)
    return state, {match.group(1) for match in matches if match}


def reason_to_skip(probe, state, red_tests):
    if state.startswith('übersprungen'):
        return state
    is_red = any(label.startswith(red) or red.startswith(label) for label in probe.labels for red in red_tests)
    if is_red or (probe.layer == 'backend' and state and not red_tests):
        return 'dieser Test ist schon ohne eingebauten Fehler rot'
    return ''


def try_probe(number, probe, copy, runner, log):
    try:
        applied = probe.mutate(copy)
    except (OSError, ValueError) as exc:
        applied, probe.detail = False, str(exc)
    if not applied:
        probe.status = 'nicht anwendbar'
        probe.detail = probe.detail or 'die Stelle im Code gibt es nicht mehr, tools/sabotage.py anpassen'
        return probe.status
    started = time.time()
    code, lines = run_tests_in_copy(probe, f'Probe {number}: {probe.title}', copy, runner, log)
    probe.seconds = time.time() - started
    if code == 0:
        probe.status = 'NICHT erkannt'
        probe.detail = 'der Test blieb grün: diese Art Fehler würde niemand bemerken'
    elif probe.expect in '\n'.join(lines):
        probe.status = 'erkannt'
    else:
        probe.status = 'rot, anderer Grund'
        probe.detail = f'Test schlug fehl, nennt aber "{probe.expect}" nicht, Protokoll prüfen'
    return f'{probe.status} ({probe.seconds:.0f} s)'


def run(run_dir, interactive=False, runner=None):
    log = run_dir / 'selbsttest.log'
    copy = run_dir / 'selbsttest-kopie'
    print('\nSelbsttest: In eine KOPIE des Projekts werden nacheinander typische Fehler eingebaut. Nach jedem Fehler')
    print('läuft nur der Test, der ihn finden muss. Das echte Projekt wird nicht verändert.\n')
    print(f'Kopie anlegen: {copy}')
    make_copy(copy)
    link_packages(copy, runner.FRONTEND)

    baseline, red_tests = {}, set()
    for layer in LAYERS:
        baseline[layer], red = baseline_of(layer, copy, runner, log)
        red_tests |= red

    for number, probe in enumerate(PROBES, start=1):
        print(f'\n[{number}/{len(PROBES)}] {probe.title} ...', end=' ', flush=True)
        probe.detail = reason_to_skip(probe, baseline.get(probe.layer, ''), red_tests)
        if probe.detail:
            probe.status = 'übersprungen'
            print(probe.status)
            continue
        restore(copy, probe.files)
        print(try_probe(number, probe, copy, runner, log))
        restore(copy, probe.files)

    remove_copy(copy)
    return report(run_dir, baseline)


def report(run_dir, baseline):
    width = 78
    caught = [probe for probe in PROBES if probe.status == 'erkannt']
    blind = [probe for probe in PROBES if probe.status == 'NICHT erkannt']
    other = [probe for probe in PROBES if probe.status not in ('erkannt', 'NICHT erkannt')]
    out = ['', '=' * width, ' Ergebnis: Selbsttest (absichtlich eingebaute Fehler)', '=' * width]
    for probe in PROBES:
        out.append(f' {probe.status:<20} {probe.layer:<9} {probe.title[:46]}')
        if probe.detail and probe.status != 'erkannt':
            out.append(f'{"":31}{probe.detail}')
    out.append('-' * width)
    out.append(f' {len(caught)} von {len(PROBES)} eingebauten Fehlern wurden von den Tests gefunden.')
    if blind:
        out.append(f' {len(blind)} Fehler blieben UNBEMERKT: Dort ist das Sicherheitsnetz blind. Bitte einen Test ergänzen.')
    if other:
        out.append(f' {len(other)} Probe(n) ohne Aussage (übersprungen / nicht anwendbar / anderer Grund), siehe oben.')
    for layer, state in baseline.items():
        if state:
            out.append(f' Ausgangslage {layer}: {state}')
    out.append(f' Protokoll: {run_dir / "selbsttest.log"}')
    out.append('=' * width)
    text = '\n'.join(out)
    print(text)
    (run_dir / 'zusammenfassung.txt').write_text(text + '\n', encoding='utf-8')
    try:
        (run_dir.parent / 'letzter-lauf.txt').write_text(text + '\n', encoding='utf-8')
    except OSError:
        pass
    if blind:
        return 1
    return 0 if len(caught) == len(PROBES) else 2
