import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / 'backend'
FRONTEND = ROOT / 'frontend'
ENGINE = ROOT / 'engine'
RESULTS = ROOT / 'test-results'
WINDOWS = os.name == 'nt'
KEEP_RUNS = 20
E2E_PORT = 8010
E2E_EMPTY_PORT = 8011
NO_WINDOW = 0x08000000

OK, FAILED, SKIPPED, NOTE = 'OK', 'FAILED', 'SKIPPED', 'NOTE'


def venv_python(folder):
    return folder / 'venv' / ('Scripts/python.exe' if WINDOWS else 'bin/python')


BACKEND_PY = venv_python(BACKEND)
ENGINE_PY = venv_python(ENGINE)
NODE = shutil.which('node')
NODE_MODULES = FRONTEND / 'node_modules'
MARKER = 'installation.json'


def installation(root=ROOT):
    try:
        data = json.loads((Path(root) / MARKER).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def data_dir(env=None, root=ROOT):
    env = os.environ if env is None else env
    explicit = str(env.get('EEG_DATA_DIR') or '').strip()
    if explicit:
        return Path(explicit)
    marker = installation(root)
    written = str((marker or {}).get('data_dir') or '').strip()
    folder = os.path.expandvars(written)
    unresolved = folder == written and ('%' in folder or '$' in folder)
    return Path(folder) if folder and not unresolved else None


def data_env(folder):
    folder = Path(folder)
    return {'EEG_DATA_DIR': str(folder), 'TRIGGER_LOG_DIR': str(folder / 'trigger_logs'),
            'ENGINE_LSL_SETTINGS': str(folder / 'lsl_settings.json'), 'ENGINE_LSL_CFG': str(folder / 'lsl_api.cfg'),
            'LSL_RECORDING_DIR': str(folder / 'lsl_recordings')}


def without_window():
    return {'creationflags': NO_WINDOW} if WINDOWS else {}


def child_env(**extra):
    env = dict(os.environ)
    env.update(PYTHONIOENCODING='utf-8', PYTHONUTF8='1', FORCE_COLOR='0', NO_COLOR='1')
    env.update({k: str(v) for k, v in extra.items()})
    return env


def quiet(command, cwd=None, timeout=120):
    try:
        return subprocess.run(command, cwd=cwd, capture_output=True, timeout=timeout).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def pip_command(requirements):
    return (BACKEND, [str(BACKEND_PY), '-m', 'pip', 'install', '-r', requirements])


def node_program(name, *args, windows=WINDOWS):
    return [os.environ.get('COMSPEC', 'cmd.exe'), '/c', name, *args] if windows else [name, *args]


def npx(*args):
    return node_program('npx', *args)


def npm(*args):
    return node_program('npm', *args)


def last_lines(lines, count=12):
    return [line for line in lines if line.strip()][-count:]


def need_backend():
    if not BACKEND_PY.exists():
        return False, 'The Python environment of the backend is missing (backend\\venv). Run setup.bat first.', None
    if not quiet([str(BACKEND_PY), '-c', 'import django, rest_framework, corsheaders']):
        return False, 'The Django packages are missing in backend\\venv.', pip_command('requirements.txt')
    return True, '', None


def need_engine():
    if not ENGINE_PY.exists():
        return False, 'The Python environment of the engine is missing (engine\\venv). Run setup.bat first.', None
    return True, '', None


def need_frontend():
    if not NODE:
        return False, 'Node.js is not installed (see docs\\DEVELOPER.md, section 2).', None
    if not (NODE_MODULES / 'vitest').exists():
        return False, 'The packages of the frontend are missing (frontend\\node_modules).', (FRONTEND, npm('install'))
    return True, '', None


def browser_revision():
    try:
        browsers = json.loads((NODE_MODULES / 'playwright-core' / 'browsers.json').read_text(encoding='utf-8'))['browsers']
        return next(browser['revision'] for browser in browsers if browser['name'] == 'chromium')
    except (OSError, ValueError, KeyError, StopIteration):
        return ''


def chromium_installed():
    ending = f'-{browser_revision()}'.rstrip('-')
    folders = []
    if os.environ.get('PLAYWRIGHT_BROWSERS_PATH'):
        folders.append(Path(os.environ['PLAYWRIGHT_BROWSERS_PATH']))
    if WINDOWS:
        folders.append(Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local')) / 'ms-playwright')
    else:
        folders += [Path.home() / '.cache' / 'ms-playwright', Path.home() / 'Library' / 'Caches' / 'ms-playwright']
    return any(entry.name.startswith('chromium') and entry.name.endswith(ending)
               for folder in folders if folder.is_dir() for entry in folder.iterdir())


def port_free(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(('127.0.0.1', port)) != 0


def need_click_tests():
    for check in (need_backend, need_frontend):
        ok, why, fix = check()
        if not ok:
            return ok, why, fix
    if not quiet([str(BACKEND_PY), '-c', 'import waitress']):
        return False, 'The backend misses the package waitress (the server of the click tests and of start.bat lan).', \
            pip_command('requirements.txt')
    if not (NODE_MODULES / '@playwright' / 'test').exists():
        return False, 'Playwright is missing in frontend\\node_modules.', (FRONTEND, npm('install'))
    if not chromium_installed():
        return False, 'The test browser of Playwright is not installed (once, free, about 150 MB).', \
            (FRONTEND, npx('playwright', 'install', 'chromium'))
    for port in (E2E_PORT, E2E_EMPTY_PORT):
        if not port_free(port):
            return False, f'Port {port} is in use (is a server of the click tests still running?). Please close its window.', None
    return True, '', None


def need_coverage():
    ok, why, fix = need_backend()
    if not ok:
        return ok, why, fix
    if not quiet([str(BACKEND_PY), '-c', 'import coverage']):
        return False, 'The package coverage is missing (only for the coverage report, free).', \
            pip_command('requirements-test.txt')
    return True, '', None


def vitest_version():
    try:
        return json.loads((NODE_MODULES / 'vitest' / 'package.json').read_text(encoding='utf-8'))['version']
    except (OSError, ValueError, KeyError):
        return None


def need_frontend_coverage():
    ok, why, fix = need_frontend()
    if not ok:
        return ok, why, fix
    if not (NODE_MODULES / '@vitest' / 'coverage-v8').exists():
        version = vitest_version() or 'latest'
        return False, 'The package @vitest/coverage-v8 is missing (only for the coverage report, free).', \
            (FRONTEND, npm('install', '--no-save', f'@vitest/coverage-v8@{version}'))
    return True, '', None


class Step:
    def __init__(self, title, command, cwd, need=None, env=None, informational=False, timeout=1800, after=None):
        self.title, self.command, self.cwd = title, command, cwd
        self.short = title.split(' (')[0]
        self.need, self.env, self.informational, self.timeout, self.after = need, env or {}, informational, timeout, after
        self.status, self.seconds, self.log, self.why, self.highlights = None, 0, None, '', []


def node_script(*parts):
    return str(NODE_MODULES.joinpath(*parts))


def step_project():
    return Step('Project checks (batch files, texts, guides, syntax)',
                [sys.executable, str(ROOT / 'tools' / 'project_checks.py')], ROOT, timeout=300)


def step_backend_safety():
    return Step('Backend safety net (login, rights, migrations, packages, export columns)',
                [str(BACKEND_PY), 'manage.py', 'test', 'eeg_api.tests.system.test_safety_net', '--noinput'], BACKEND,
                need=need_backend)


def step_backend_all(labels=()):
    return Step('Backend: all tests' if not labels else f'Backend: {" ".join(labels)}',
                [str(BACKEND_PY), 'manage.py', 'test', *(labels or ['eeg_api']), '--noinput'], BACKEND, need=need_backend)


def step_frontend_unit():
    return Step('Frontend: logic and safety tests (texts, components, menu, tours, API addresses)',
                [NODE or 'node', node_script('vitest', 'vitest.mjs'), 'run'], FRONTEND, need=need_frontend)


def step_frontend_build(run_dir):
    out = run_dir / 'build-check'
    return Step('Frontend: build (like start.bat lan, into a test folder)',
                [NODE or 'node', node_script('vite', 'bin', 'vite.js'), 'build', '--outDir', str(out), '--emptyOutDir',
                 '--logLevel', 'warn'], FRONTEND, need=need_frontend, timeout=900,
                after=lambda: shutil.rmtree(out, ignore_errors=True))


def step_frontend_style():
    return Step('Frontend: code style (ESLint)',
                [NODE or 'node', node_script('eslint', 'bin', 'eslint.js'), '.'], FRONTEND, need=need_frontend,
                timeout=600)


def step_engine():
    return Step('Engine: markers, LSL, sources (simulated)',
                [str(ENGINE_PY), '-m', 'unittest', 'discover', '-s', 'tests'], ENGINE, need=need_engine, timeout=600)


def step_click():
    return Step('Click tests in the browser (own test server, own test database)',
                [NODE or 'node', node_script('@playwright', 'test', 'cli.js'), 'test'], FRONTEND, need=need_click_tests,
                timeout=3600)


def steps_coverage(run_dir):
    backend_html = run_dir / 'coverage-backend'
    frontend_dir = run_dir / 'coverage-frontend'
    data = run_dir / '.coverage'
    env = {'COVERAGE_FILE': data}
    return [
        Step('Coverage of the backend: tests with measurement', [str(BACKEND_PY), '-m', 'coverage', 'run',
             '--source=eeg_api,core', '--omit=*/tests/*,*/migrations/*', 'manage.py', 'test', 'eeg_api', '--noinput'],
             BACKEND, need=need_coverage, env=env),
        Step('Coverage of the backend: report', [str(BACKEND_PY), '-m', 'coverage', 'html', '-d', str(backend_html)], BACKEND,
             need=need_coverage, env=env),
        Step('Coverage of the backend: overview', [str(BACKEND_PY), '-m', 'coverage', 'report', '--skip-covered',
             '--sort=cover'], BACKEND, need=need_coverage, env=env),
        Step('Coverage of the frontend', [NODE or 'node', node_script('vitest', 'vitest.mjs'), 'run', '--coverage.enabled',
             '--coverage.provider=v8', f'--coverage.reportsDirectory={frontend_dir}', '--coverage.reporter=html',
             '--coverage.reporter=text-summary', '--coverage.include=src/**'], FRONTEND, need=need_frontend_coverage),
    ]


def step_npm_audit():
    return Step('Frontend: reported weaknesses of the packages (npm audit, a note only, needs the internet)',
                npm('audit', '--json'), FRONTEND, need=need_frontend, informational=True, timeout=300)


def step_npm_audit_fix():
    return Step('Frontend: fix reported weaknesses where no new major version is needed (npm audit fix, '
                'needs the internet; what is left needs a new major version)',
                npm('audit', 'fix'), FRONTEND, need=need_frontend, informational=True, timeout=900)


def need_git():
    if not shutil.which('git'):
        return False, 'git is not installed (free: https://git-scm.com).', None
    if not (ROOT / '.git').exists():
        return False, 'The project folder is no git repository (there is no folder .git).', None
    return True, '', None


def step_hook(on=True):
    if on:
        return Step('Switch the git hook on (the project checks run before every commit, tools/githooks)',
                    ['git', 'config', 'core.hooksPath', 'tools/githooks'], ROOT, need=need_git, timeout=60)
    return Step('Switch the git hook off (git config --unset core.hooksPath)',
                ['git', 'config', '--unset', 'core.hooksPath'], ROOT, need=need_git, informational=True, timeout=60)


def step_setup_check():
    return Step('Check the setup (Python, Node.js, packages, database, test browser, icons)',
                [sys.executable, str(ROOT / 'tools' / 'project_setup.py'), 'check'], ROOT, timeout=600)


def need_start_probe():
    for check in (need_backend, need_engine, need_frontend):
        ok, why, fix = check()
        if not ok:
            return ok, why, fix
    import launch
    busy = [str(part.port) for part in launch.services() if launch.port_open(part.port)]
    if busy:
        return False, (f'Port {", ".join(busy)} is in use. Is the EEG Framework running? The start probe starts '
                       'it itself: please close it first.'), None
    return True, '', None


def step_start_probe():
    return Step('Start probe (start backend, engine and web app, let them answer, stop them)',
                [str(BACKEND_PY), str(ROOT / 'tools' / 'launch.py'), 'probe'], ROOT, need=need_start_probe,
                timeout=600)


def step_window_probe():
    return Step('Window probe (open the own window, show the app, closing the window stops everything)',
                [str(BACKEND_PY), str(ROOT / 'tools' / 'app_window.py'), 'probe'], ROOT, need=need_start_probe,
                timeout=600)


def step_installer(title, *words):
    return Step(title, [str(BACKEND_PY), str(ROOT / 'tools' / 'build_installer.py'), *words], ROOT, need=need_backend,
                timeout=5400)


def step_golden():
    return Step('Write the golden files again (export columns)',
                [str(BACKEND_PY), 'manage.py', 'test', 'eeg_api.tests.system.test_safety_net.GoldenFileTests', '--noinput'],
                BACKEND, need=need_backend, env={'EEG_UPDATE_GOLDEN': '1'})


SUITES = {
    'quick': ('Quick test', 'about 1-2 min', 'The most important after every small change',
              lambda run, labels: [step_project(), step_backend_safety(), step_frontend_unit()]),
    'backend': ('Backend', 'about 1-2 min', 'All server tests: data, rights, export, backup ...',
                lambda run, labels: [step_project(), step_backend_all(labels)]),
    'frontend': ('Frontend', 'about 2-3 min', 'Web app: logic, texts, components, build',
                 lambda run, labels: [step_project(), step_frontend_unit(), step_frontend_build(run), step_frontend_style()]),
    'clicks': ('Click tests', 'about 5-10 min', 'A real browser clicks through the app (all pages, all roles)',
               lambda run, labels: [step_click()]),
    'engine': ('Engine', 'about 1 min', 'Markers, LSL, smartwatch sources (simulated)',
               lambda run, labels: [step_engine()]),
    'all': ('Everything', 'about 10-15 min', 'All parts together, before an update in the lab',
            lambda run, labels: [step_project(), step_backend_all(), step_frontend_unit(), step_frontend_build(run),
                                 step_frontend_style(), step_engine(), step_click()]),
    'self-test': ('Self-test', 'about 30 min', 'Checks the tests: errors built in on purpose have to be found',
                  None),
    'coverage': ('Coverage', 'about 5 min', 'How much program code the tests run (report in the browser)',
                 lambda run, labels: steps_coverage(run)),
    'golden': ('Update the golden files', '', 'Only after a change of the export columns that is WANTED',
               lambda run, labels: [step_golden()]),
    'audit': ('Report of weaknesses', 'about 10 s', 'npm audit of the frontend packages (needs the internet)',
              lambda run, labels: [step_npm_audit()]),
    'audit-fix': ('Fix weaknesses', 'about 1-3 min', 'npm audit fix: free updates without a new major version, '
                  'then the frontend tests and the build; finally run test.bat all',
                  lambda run, labels: [step_npm_audit_fix(), step_frontend_unit(), step_frontend_build(run)]),
    'hook': ('Switch the git hook on', 'about 1 s', 'The project checks run before every commit',
             lambda run, labels: [step_hook(True)]),
    'hook-off': ('Switch the git hook off', 'about 1 s', 'Commits without a check again',
                 lambda run, labels: [step_hook(False)]),
    'setup': ('Check the setup', 'about 10 s', 'Is everything set up? Python, Node.js, packages, database, '
              'test browser, icon (changes nothing)',
              lambda run, labels: [step_setup_check()]),
    'start-probe': ('Start probe', 'about 1 min', 'Starts the EEG Framework like the icon on the desktop, in the console '
                    'window and in its own window, checks every answer and stops it again',
                    lambda run, labels: [step_start_probe(), step_window_probe()]),
    'package': ('Package probe', 'about 2 min', 'Packs the package of an installation (own Python, built web app) '
                'and starts it on its own',
                lambda run, labels: [step_installer('Package probe (pack it, start it on its own, stop it)', 'package')]),
    'installer': ('Build the setup program', 'about 5-10 min', 'Package, package probe, setup file and installation probe '
                  '(install, start, uninstall)',
                  lambda run, labels: [step_installer('Setup program (package, setup file, installation probe)')]),
    'installer-tool': ('Fetch Inno Setup', 'about 1 min', 'Downloads Inno Setup once from the internet (13.7 MB), checks '
                       'it and puts it into build\\toolbox',
                       lambda run, labels: [step_installer('Fetch Inno Setup (download once)', 'tool')]),
    'installer-labrecorder': ('Fetch LabRecorder', 'about 1 min', 'Downloads LabRecorder once from the internet (12 MB, '
                              'MIT licence), checks its checksum and puts it into build\\toolbox. The next build '
                              'of the setup program takes it along',
                              lambda run, labels: [step_installer('Fetch LabRecorder (download once)', 'labrecorder')]),
}
MENU = ['quick', 'backend', 'frontend', 'clicks', 'engine', 'all', 'self-test', 'coverage', 'golden']


FAILED_TEST = re.compile(r'^(FAIL|ERROR):|^\s*(FAIL|×|✗)\s|^\s*\d+\) |^\s+\d+ failed|Tests? +\d+ failed')
DETAIL = re.compile(r'AssertionError|^\s{2}- |(?<![a-z])[A-Z]\w*Error: |\bError: |^(These|This|The|An?|In|With|Columns|People)\b')
MESSAGES_SHOWN = 25


def most_important(lines):
    named = [number for number, line in enumerate(lines) if FAILED_TEST.search(line)]
    details = [line for line in lines[named[0] if named else 0:] if DETAIL.search(line)]
    return list(dict.fromkeys([lines[number] for number in named] + details))[:MESSAGES_SHOWN]


def slug(text):
    return re.sub(r'[^a-z0-9]+', '_', text.lower())[:40].strip('_')


def run_command(command, cwd, env, log_path, timeout, echo=True, popen=None):
    lines = []
    with open(log_path, 'a', encoding='utf-8', errors='replace') as log:
        log.write(f'$ {" ".join(map(str, command))}\n  (folder: {cwd}, start: {datetime.now():%H:%M:%S})\n\n')
        try:
            process = subprocess.Popen([str(part) for part in command], cwd=cwd, env=env, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, **(popen or {}))
        except OSError as exc:
            log.write(f'Could not be started: {exc}\n')
            return 127, [f'Could not be started: {exc}']
        timed_out = threading.Event()

        def stop():
            timed_out.set()
            process.kill()
        timer = threading.Timer(timeout, stop)
        timer.start()
        try:
            for raw in iter(process.stdout.readline, b''):
                line = raw.decode('utf-8', errors='replace').rstrip('\r\n')
                lines.append(line)
                log.write(line + '\n')
                if callable(echo):
                    echo(line)
                elif echo:
                    print('    ' + line)
            process.wait()
        finally:
            timer.cancel()
            process.stdout.close()
        if timed_out.is_set():
            message = f'Stopped: the time limit of {timeout // 60} minutes was exceeded (does something hang?).'
            lines.append(message)
            log.write(f'\n{message}\n')
        log.write(f'\nExit code: {process.returncode}\n')
    return process.returncode, lines


def shown_command(fix):
    cwd, command = fix
    if WINDOWS and len(command) > 2 and command[1] == '/c':
        command = command[2:]
    text = ' '.join(str(part) for part in command)
    return text.replace(str(BACKEND_PY), 'venv\\Scripts\\python.exe' if WINDOWS else 'venv/bin/python')


def offer_fix(fix, interactive):
    if not fix or not interactive:
        return False
    answer = input(f'    Install now?  (in the folder {Path(fix[0]).name}: {shown_command(fix)})  [y/N] ').strip().lower()
    if answer not in ('y', 'yes'):
        return False
    return subprocess.run(fix[1], cwd=fix[0]).returncode == 0


def fix_hint(fix):
    return f'To fix it: cd {Path(fix[0]).name}  and then  {shown_command(fix)}' if fix else ''


def run_steps(steps, run_dir, interactive):
    for number, step in enumerate(steps, start=1):
        print(f'\n[{number}/{len(steps)}] {step.title}')
        if step.need:
            ok, why, fix = step.need()
            if not ok and offer_fix(fix, interactive):
                ok, why, fix = step.need()
            if not ok:
                step.status, step.why = SKIPPED, f'{why} {fix_hint(fix)}'.strip()
                print(f'    -> skipped: {step.why}')
                continue
        step.log = run_dir / f'{number:02d}_{slug(step.title)}.log'
        started = time.time()
        code, lines = run_command(step.command, step.cwd, child_env(**step.env), step.log, step.timeout)
        step.seconds = time.time() - started
        if step.after:
            step.after()
        if code == 0:
            step.status = OK
        else:
            step.status = NOTE if step.informational else FAILED
            step.highlights = most_important(lines)
        print(f'    -> {step.status} ({step.seconds:.0f} s)')
    return steps


def show_and_keep(run_dir, lines):
    text = '\n'.join(lines)
    print(text)
    (run_dir / 'summary.txt').write_text(text + '\n', encoding='utf-8')
    try:
        (run_dir.parent / 'last-run.txt').write_text(text + '\n', encoding='utf-8')
    except OSError:
        pass


def summary(title, steps, run_dir, extra=''):
    width = 78
    out = ['', '=' * width, f' Result: {title}   ({datetime.now():%Y-%m-%d %H:%M})', '=' * width]
    for step in steps:
        status = step.status or SKIPPED
        out.append(f' {status:<14} {step.short[:52]:<52} {step.seconds:>5.0f} s')
        if step.why:
            out.append(f'                {step.why}')
    out.append('-' * width)
    failed = [step for step in steps if step.status == FAILED]
    skipped = [step for step in steps if step.status in (SKIPPED, None)]
    if failed:
        out.append(f' {len(failed)} of {len(steps)} checks FAILED. The most important messages:')
        for step in failed:
            out.append(f'  [{step.short}]  log: {step.log.name}')
            out += [f'    {line.strip()[:150]}' for line in step.highlights]
        out.append(' What to do? docs\\TESTS.md, section "When a test is red".')
        out.append(' A red test means that something no longer works as checked.')
    elif skipped:
        out.append(f' No failures, but skipped: {len(skipped)} (something they need is missing, see above).')
    else:
        out.append(' Everything is fine.')
    if extra:
        out.append(extra)
    out.append(f' Logs: {run_dir}')
    out.append('=' * width)
    show_and_keep(run_dir, out)
    if failed:
        return 1
    return 2 if skipped else 0


def new_run_dir(key):
    RESULTS.mkdir(exist_ok=True)
    run_dir = RESULTS / f'{datetime.now():%Y-%m-%d_%H-%M-%S}_{key}'
    run_dir.mkdir()
    runs = sorted(path for path in RESULTS.iterdir() if path.is_dir() and re.match(r'\d{4}-\d{2}-\d{2}_', path.name))
    for old in runs[:-KEEP_RUNS]:
        shutil.rmtree(old, ignore_errors=True)
    return run_dir


def run_suite(key, labels=(), interactive=False):
    title, duration, description, factory = SUITES[key]
    run_dir = new_run_dir(key)
    print(f'\n=== {title}: {description} ===')
    print(f'Logs: {run_dir}')
    if key == 'golden':
        print('\nThe golden file backend\\eeg_api\\tests\\golden\\export_columns.json is overwritten with the columns of NOW.')
        print('Only do this when the change of the columns is wanted (and gets documented).')
        if interactive and input('Really overwrite it? [y/N] ').strip().lower() not in ('y', 'yes'):
            print('Nothing changed.')
            return 0
    if key == 'self-test':
        import sabotage
        return sabotage.run(run_dir, runner=sys.modules[__name__])
    steps = run_steps(factory(run_dir, labels), run_dir, interactive)
    extra = ''
    if key == 'coverage':
        extra = (f' Reports to open in the browser:\n   {run_dir / "coverage-backend" / "index.html"}\n'
                 f'   {run_dir / "coverage-frontend" / "index.html"}')
    if key in ('clicks', 'all') and any(step.status == FAILED and 'Click' in step.title for step in steps):
        extra = ' Report of the click tests with screenshots:  cd frontend   then   npx playwright show-report e2e/report'
    return summary(title, steps, run_dir, extra)


def menu():
    print('\n EEG Framework - Tests')
    print(' =====================')
    print(' What should be checked?  (All tests explained: docs\\TESTS.md)\n')
    for number, key in enumerate(MENU, start=1):
        title, duration, description, _ = SUITES[key]
        print(f'  {number}  {title:<30} {duration:<14} {description}')
    print('  0  Quit\n')
    choice = input(' Choice: ').strip()
    if not choice.isdigit() or not 0 < int(choice) <= len(MENU):
        return None
    return MENU[int(choice) - 1]


def main(argv):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if not argv:
        key = menu()
        if key is None:
            return 0
        return run_suite(key, interactive=True)
    key = argv[0].lower()
    if key not in SUITES:
        print(f'Unknown choice "{argv[0]}". Possible: {", ".join(MENU)}')
        return 2
    return run_suite(key, labels=tuple(argv[1:]), interactive=False)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
