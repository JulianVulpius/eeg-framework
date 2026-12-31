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
    'Claude outputs', 'LabRecorder', 'build', '*.sqlite3', '*.sqlite3-*', '.secret_key', '.env',
    'media_before_restore*', '*.zip', '*.xdf', '*.exe')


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
    Probe('A text is deleted in en.json', 'frontend', (EN,),
          remove_json_key(EN, 'settings.auto_backup'), 'settings.auto_backup'),
    Probe('A comma is missing in de.json', 'project', (DE,),
          replace_regex(DE, r'",\r?\n', '"\n'), 'de.json'),
    Probe('An HTML tag is not closed', 'frontend', ('frontend/src/views/NotFoundView.vue',),
          remove_last('frontend/src/views/NotFoundView.vue', '</div>'), 'NotFoundView.vue'),
    Probe('A component is renamed', 'frontend',
          ('frontend/src/components/ui/BaseInputError.vue', 'frontend/src/components/ui/BaseInputProblem.vue'),
          rename('frontend/src/components/ui/BaseInputError.vue', 'BaseInputProblem.vue'), 'BaseInputError'),
    Probe('A colon is missing in Python code', 'project', ('backend/eeg_api/services/analysis/stats.py',),
          append('backend/eeg_api/services/analysis/stats.py', '\n\ndef broken()\n    return 1\n'), 'stats.py'),
    Probe('A line of Python becomes too long to read', 'project', ('backend/eeg_api/services/analysis/stats.py',),
          append('backend/eeg_api/services/analysis/stats.py', '\n\nLONG_LIST = [' + '1, ' * 60 + ']\n'),
          'test_lines_stay_short'),
    Probe('A function gets 30 branches', 'project', ('backend/eeg_api/services/analysis/stats.py',),
          append('backend/eeg_api/services/analysis/stats.py',
                 '\n\ndef everything_at_once(value):\n' + '    if value:\n        value -= 1\n' * 30 + '    return value\n'),
          'test_functions_stay_small'),
    Probe('A guide uses the pip.exe of the venv', 'project', ('README.md',),
          append('README.md', f'\n{PIP_EXE}\n'), 'README.md'),
    Probe('start.bat is saved with Unix line ends', 'project', ('start.bat',),
          unix_line_ends('start.bat'), 'start.bat'),
    Probe('A jump label in start.bat is renamed', 'project', ('start.bat',),
          replace_regex('start.bat', r'^:serve\b', ':server'), ':serve'),
    Probe('The reports of the click tests are no longer kept out of git', 'project', ('.gitignore',),
          replace_regex('.gitignore', r'^frontend/e2e/report/\n', ''), 'frontend/e2e/report/'),
    Probe('A linked guide is renamed', 'project', ('docs/addons.md', 'docs/addon.md'),
          rename('docs/addons.md', 'addon.md'), 'addons.md'),
    Probe('An address opens without a login (public = True)', 'backend', ('backend/eeg_api/views/stimulus.py',),
          into_class('backend/eeg_api/views/stimulus.py', 'StimulusViewSet', '    public = True\n'), 'StimulusViewSet',
          (f'{SAFETY}.AccessRuleTests.test_only_the_login_addresses_work_without_login',
           f'{SAFETY}.AccessRuleTests.test_list_of_public_views_is_unchanged')),
    Probe('The rights check of a view is switched off', 'backend', ('backend/eeg_api/views/masterdata.py',),
          into_class('backend/eeg_api/views/masterdata.py', 'LocationViewSet', '    permission_classes = []\n'),
          'LocationViewSet', (f'{SAFETY}.AccessRuleTests.test_every_view_checks_login_and_rights',)),
    Probe('The role for analysis only gets a right to delete', 'backend',
          ('backend/eeg_api/migrations/0002_standard_data.py',),
          replace('backend/eeg_api/migrations/0002_standard_data.py',
                  "'studies': 'view', 'reports': 'view', 'export': 'view', 'subjects': 'view',",
                  "'studies': 'delete', 'reports': 'view', 'export': 'view', 'subjects': 'view',"), 'analyst',
          (f'{SAFETY}.DefaultRoleTests', f'{SAFETY}.AccessRuleTests.test_read_only_role_changes_nothing')),
    Probe('A model gets a field but no migration', 'backend', ('backend/eeg_api/models/masterdata.py',),
          into_class('backend/eeg_api/models/masterdata.py', 'Location',
                     "    probe_note = models.TextField(blank=True, default='')\n"),
          'makemigrations', (f'{SAFETY}.CodeHealthTests.test_no_model_change_without_migration',)),
    Probe('An e-mail template misses {% endif %}', 'backend',
          ('backend/eeg_api/templates/eeg_api/mail/de/test.body.txt',),
          append('backend/eeg_api/templates/eeg_api/mail/de/test.body.txt', '\n{% if recipient %}Hello\n'),
          'test.body.txt', (f'{SAFETY}.MailTemplateTests',)),
    Probe('A view crashes with real data', 'backend', ('backend/eeg_api/views/masterdata.py',),
          into_class('backend/eeg_api/views/masterdata.py', 'LocationViewSet',
                     "    def list(self, request, *args, **kwargs):\n        raise RuntimeError('crash for the test')\n"),
          'locations', (f'{SMOKE}.test_no_address_answers_with_a_server_error',)),
    Probe('The server of the new installation gets the demo study after all', 'project',
          ('frontend/playwright.config.js', 'tools/tool_tests/test_click_tests.py'),
          replace('frontend/playwright.config.js', "EEG_E2E_DEMO: '0', ", ''),
          'test_config_helpers_and_runner_name_the_same_ports'),
    Probe('A number in docs/TESTS.md is changed by hand', 'project', ('docs/TESTS.md',),
          replace_regex('docs/TESTS.md', r'<!--n:click_tests-->\d+<!--/n-->', '<!--n:click_tests-->999<!--/n-->'),
          'test_numbers_in_tests_md_are_current'),
    Probe('Every signed-in account gets the help package', 'backend', ('backend/eeg_api/views/support.py',),
          into_class('backend/eeg_api/views/support.py', 'HelpPackageView', '    auth_endpoint = True\n'),
          'test_a_role_without_the_administration_gets_no_package', ('eeg_api.tests.system.test_support.HelpPackageTests',)),
    Probe('The card of a tour may stand outside the window again', 'pages',
          ('frontend/src/utils/help/tours.js',),
          lambda root: (replace('frontend/src/utils/help/tours.js',
                                '    bottom: box.bottom + gap + pop.height <= view.height - margin && box.bottom + gap >= '
                                'margin,',
                                '    bottom: box.bottom + gap + pop.height <= view.height - margin,')(root)
                        and replace('frontend/src/utils/help/tours.js',
                                    '  const clampTop = (y) => Math.min(Math.max(margin, y), view.height - pop.height - '
                                    'margin)\n',
                                    '  const clampTop = (y) => y\n')(root)),
          'the card stays where its buttons can be clicked', ('tests/unit/help/tours.test.js',)),
]
LAYERS = ('project', 'frontend', 'backend', 'engine', 'pages')


def more_probes():
    entries = json.loads((ROOT / 'tools' / 'sabotage_probes.json').read_text(encoding='utf-8'))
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
    shutil.copytree(ROOT, target, ignore=COPY_IGNORE)


def restore(copy, files):
    for name in files:
        original, copied = ROOT / name, copy / name
        if original.exists():
            copied.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, copied)
        elif copied.exists():
            copied.unlink()


def command_for(probe, copy, runner):
    if probe.layer == 'project':
        tools = not probe.files or any(name.startswith('tools/') for name in probe.files)
        return ([sys.executable, str(ROOT / 'tools' / 'project_checks.py')], ROOT,
                {'EEG_CHECK_ROOT': copy, 'EEG_SKIP_TOOL_TESTS': '0' if tools else '1'})
    if probe.layer == 'frontend':
        return ([runner.NODE or 'node', runner.node_script('vitest', 'vitest.mjs'), 'run', 'tests/unit/safety'],
                runner.FRONTEND, {'EEG_CHECK_ROOT': copy})
    if probe.layer == 'pages':
        return ([runner.NODE or 'node', runner.node_script('vitest', 'vitest.mjs'), 'run', *probe.labels], copy / 'frontend', {})
    if probe.layer == 'engine':
        return ([str(runner.ENGINE_PY), '-m', 'unittest', *probe.labels], copy / 'engine',
                {'PYTHONPATH': copy / 'engine' / 'tests'})
    return [str(runner.BACKEND_PY), 'manage.py', 'test', *probe.labels, '--noinput'], copy / 'backend', {}


def available(layer, runner):
    if layer in ('frontend', 'pages'):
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
        return f'skipped: {why} {runner.fix_hint(fix)}'.strip(), set()
    labels = sorted({label for probe in PROBES if probe.layer == layer for label in probe.labels})
    print(f'\nStarting point {layer}: running ...')
    untouched = Probe('Starting point', layer, (), None, '', tuple(labels))
    code, lines = run_tests_in_copy(untouched, f'Starting point {layer}', copy, runner, log)
    if code == 0:
        print('  -> green')
        return '', set()
    state = 'red (even without a built-in error, repair the normal tests first)'
    print(f'  -> {state}')
    if layer != 'backend':
        return state, set()
    matches = (re.match(r'^(?:FAIL|ERROR): \S+ \(([\w.]+)\)', line) for line in lines)
    return state, {match.group(1) for match in matches if match}


def reason_to_skip(probe, state, red_tests):
    if state.startswith('skipped'):
        return state
    is_red = any(label.startswith(red) or red.startswith(label) for label in probe.labels for red in red_tests)
    if is_red or (probe.layer == 'backend' and state and not red_tests):
        return 'this test is red even without a built-in error'
    return ''


def try_probe(number, probe, copy, runner, log):
    try:
        applied = probe.mutate(copy)
    except (OSError, ValueError) as exc:
        applied, probe.detail = False, str(exc)
    if not applied:
        probe.status = 'not applicable'
        probe.detail = probe.detail or 'this place in the code no longer exists, adapt tools/sabotage.py'
        return probe.status
    started = time.time()
    code, lines = run_tests_in_copy(probe, f'Probe {number}: {probe.title}', copy, runner, log)
    probe.seconds = time.time() - started
    if code == 0:
        probe.status = 'NOT found'
        probe.detail = 'the test stayed green: nobody would notice this kind of error'
    elif probe.expect in '\n'.join(lines):
        probe.status = 'found'
    else:
        probe.status = 'red, other reason'
        probe.detail = f'The test failed but does not name "{probe.expect}", check the log'
    return f'{probe.status} ({probe.seconds:.0f} s)'


def run(run_dir, runner):
    log = run_dir / 'self-test.log'
    copy = run_dir / 'self-test-copy'
    print('\nSelf-test: typical errors are built into a COPY of the project one after the other. After each error')
    print('only the test runs that has to find it. The real project is not changed.\n')
    print(f'Making the copy: {copy}')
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
            probe.status = 'skipped'
            print(probe.status)
            continue
        restore(copy, probe.files)
        print(try_probe(number, probe, copy, runner, log))
        restore(copy, probe.files)

    remove_copy(copy)
    return report(run_dir, baseline, runner)


def report(run_dir, baseline, runner):
    width = 78
    caught = [probe for probe in PROBES if probe.status == 'found']
    blind = [probe for probe in PROBES if probe.status == 'NOT found']
    other = [probe for probe in PROBES if probe.status not in ('found', 'NOT found')]
    out = ['', '=' * width, ' Result: Self-test (errors built in on purpose)', '=' * width]
    for probe in PROBES:
        out.append(f' {probe.status:<20} {probe.layer:<9} {probe.title[:46]}')
        if probe.detail and probe.status != 'found':
            out.append(f'{"":31}{probe.detail}')
    out.append('-' * width)
    out.append(f' {len(caught)} of {len(PROBES)} built-in errors were found by the tests.')
    if blind:
        out.append(f' {len(blind)} errors stayed UNNOTICED: the safety net is blind there. Please add a test.')
    if other:
        out.append(f' Probes without a statement: {len(other)} (skipped / not applicable / other reason), see above.')
    for layer, state in baseline.items():
        if state:
            out.append(f' Starting point {layer}: {state}')
    out.append(f' Log: {run_dir / "self-test.log"}')
    out.append('=' * width)
    runner.show_and_keep(run_dir, out)
    if blind:
        return 1
    return 0 if len(caught) == len(PROBES) else 2
