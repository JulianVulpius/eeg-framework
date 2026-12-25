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

OK, FAILED, SKIPPED, NOTE = 'OK', 'FEHLER', 'ÜBERSPRUNGEN', 'HINWEIS'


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
    folder = os.path.expandvars(str((marker or {}).get('data_dir') or '').strip())
    return Path(folder) if folder and '%' not in folder and '$' not in folder else None


def data_env(folder):
    folder = Path(folder)
    return {'EEG_DATA_DIR': str(folder), 'TRIGGER_LOG_DIR': str(folder / 'trigger_logs'),
            'ENGINE_LSL_SETTINGS': str(folder / 'lsl_settings.json'), 'ENGINE_LSL_CFG': str(folder / 'lsl_api.cfg'),
            'LSL_RECORDING_DIR': str(folder / 'lsl_recordings')}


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


def npx(*args):
    return [os.environ.get('COMSPEC', 'cmd.exe'), '/c', 'npx', *args] if WINDOWS else ['npx', *args]


def npm(*args):
    return [os.environ.get('COMSPEC', 'cmd.exe'), '/c', 'npm', *args] if WINDOWS else ['npm', *args]


def need_backend():
    if not BACKEND_PY.exists():
        return False, 'Die Python-Umgebung des Backends fehlt (backend\\venv). Zuerst setup.bat ausführen.', None
    if not quiet([str(BACKEND_PY), '-c', 'import django, rest_framework, corsheaders']):
        return False, 'Django-Pakete fehlen in backend\\venv.', pip_command('requirements.txt')
    return True, '', None


def need_engine():
    if not ENGINE_PY.exists():
        return False, 'Die Python-Umgebung der Engine fehlt (engine\\venv). Zuerst setup.bat ausführen.', None
    return True, '', None


def need_frontend():
    if not NODE:
        return False, 'Node.js ist nicht installiert (siehe docs\\DEVELOPER.md, Abschnitt 2).', None
    if not (NODE_MODULES / 'vitest').exists():
        return False, 'Die Pakete des Frontends fehlen (frontend\\node_modules).', (FRONTEND, npm('install'))
    return True, '', None


def chromium_installed():
    folders = []
    if os.environ.get('PLAYWRIGHT_BROWSERS_PATH'):
        folders.append(Path(os.environ['PLAYWRIGHT_BROWSERS_PATH']))
    if WINDOWS:
        folders.append(Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local')) / 'ms-playwright')
    else:
        folders += [Path.home() / '.cache' / 'ms-playwright', Path.home() / 'Library' / 'Caches' / 'ms-playwright']
    return any(entry.name.startswith('chromium') for folder in folders if folder.is_dir() for entry in folder.iterdir())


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
        return False, 'Das Paket waitress fehlt im Backend (Server der Klicktests und von start.bat lan).', \
            pip_command('requirements.txt')
    if not (NODE_MODULES / '@playwright' / 'test').exists():
        return False, 'Playwright fehlt in frontend\\node_modules.', (FRONTEND, npm('install'))
    if not chromium_installed():
        return False, 'Der Testbrowser von Playwright ist nicht installiert (einmalig, kostenlos, ca. 150 MB).', \
            (FRONTEND, npx('playwright', 'install', 'chromium'))
    for port in (E2E_PORT, E2E_EMPTY_PORT):
        if not port_free(port):
            return False, f'Port {port} ist belegt (läuft noch ein Klicktest-Server?). Bitte dessen Fenster schließen.', None
    return True, '', None


def need_coverage():
    ok, why, fix = need_backend()
    if not ok:
        return ok, why, fix
    if not quiet([str(BACKEND_PY), '-c', 'import coverage']):
        return False, 'Das Paket coverage fehlt (nur für den Abdeckungsbericht, kostenlos).', \
            pip_command('requirements-test.txt')
    return True, '', None


def vitest_version():
    try:
        import json
        return json.loads((NODE_MODULES / 'vitest' / 'package.json').read_text(encoding='utf-8'))['version']
    except (OSError, ValueError, KeyError):
        return None


def need_frontend_coverage():
    ok, why, fix = need_frontend()
    if not ok:
        return ok, why, fix
    if not (NODE_MODULES / '@vitest' / 'coverage-v8').exists():
        version = vitest_version() or 'latest'
        return False, 'Das Paket @vitest/coverage-v8 fehlt (nur für den Abdeckungsbericht, kostenlos).', \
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
    return Step('Projektprüfungen (Batch-Dateien, Texte, Anleitungen, Syntax)',
                [sys.executable, str(ROOT / 'tools' / 'project_checks.py')], ROOT, timeout=300)


def step_backend_safety():
    return Step('Backend-Sicherheitsnetz (Anmeldung, Rechte, Migrationen, Pakete, Exportspalten)',
                [str(BACKEND_PY), 'manage.py', 'test', 'eeg_api.tests.system.test_safety_net', '--noinput'], BACKEND,
                need=need_backend)


def step_backend_all(labels=()):
    return Step('Backend: alle Tests' if not labels else f'Backend: {" ".join(labels)}',
                [str(BACKEND_PY), 'manage.py', 'test', *(labels or ['eeg_api']), '--noinput'], BACKEND, need=need_backend)


def step_frontend_unit():
    return Step('Frontend: Logik- und Sicherheitstests (Texte, Komponenten, Menü, Touren, API-Adressen)',
                [NODE or 'node', node_script('vitest', 'vitest.mjs'), 'run'], FRONTEND, need=need_frontend)


def step_frontend_build(run_dir):
    out = run_dir / 'build-check'
    return Step('Frontend: Build (wie start.bat lan, in einen Testordner)',
                [NODE or 'node', node_script('vite', 'bin', 'vite.js'), 'build', '--outDir', str(out), '--emptyOutDir',
                 '--logLevel', 'warn'], FRONTEND, need=need_frontend, timeout=900,
                after=lambda: shutil.rmtree(out, ignore_errors=True))


def step_frontend_style():
    return Step('Frontend: Code-Stil (ESLint)',
                [NODE or 'node', node_script('eslint', 'bin', 'eslint.js'), '.'], FRONTEND, need=need_frontend,
                timeout=600)


def step_engine():
    return Step('Engine: Marker, LSL, Quellen (simuliert)',
                [str(ENGINE_PY), '-m', 'unittest', 'discover', '-s', 'tests'], ENGINE, need=need_engine, timeout=600)


def step_click():
    return Step('Klicktests im Browser (eigener Testserver, eigene Testdatenbank)',
                [NODE or 'node', node_script('@playwright', 'test', 'cli.js'), 'test'], FRONTEND, need=need_click_tests,
                timeout=3600)


def steps_coverage(run_dir):
    backend_html = run_dir / 'abdeckung-backend'
    frontend_dir = run_dir / 'abdeckung-frontend'
    data = run_dir / '.coverage'
    env = {'COVERAGE_FILE': data}
    return [
        Step('Abdeckung Backend: Tests mit Messung', [str(BACKEND_PY), '-m', 'coverage', 'run', '--source=eeg_api,core',
             '--omit=*/tests/*,*/migrations/*', 'manage.py', 'test', 'eeg_api', '--noinput'], BACKEND, need=need_coverage,
             env=env),
        Step('Abdeckung Backend: Bericht', [str(BACKEND_PY), '-m', 'coverage', 'html', '-d', str(backend_html)], BACKEND,
             need=need_coverage, env=env),
        Step('Abdeckung Backend: Übersicht', [str(BACKEND_PY), '-m', 'coverage', 'report', '--skip-covered',
             '--sort=cover'], BACKEND, need=need_coverage, env=env),
        Step('Abdeckung Frontend', [NODE or 'node', node_script('vitest', 'vitest.mjs'), 'run', '--coverage.enabled',
             '--coverage.provider=v8', f'--coverage.reportsDirectory={frontend_dir}', '--coverage.reporter=html',
             '--coverage.reporter=text-summary', '--coverage.include=src/**'], FRONTEND, need=need_frontend_coverage),
    ]


def step_pack():
    return Step('Backend-Pakete packen (test-results/backend-pakete.zip, für Tests auf einem zweiten Rechner)',
                [str(BACKEND_PY), str(ROOT / 'tools' / 'pakete_packen.py')], ROOT, need=need_backend, timeout=600)


def step_npm_audit():
    return Step('Frontend: gemeldete Schwachstellen der Pakete (npm audit, nur Hinweis, braucht Internet)',
                npm('audit', '--json'), FRONTEND, need=need_frontend, informational=True, timeout=300)


def step_npm_audit_fix():
    return Step('Frontend: gemeldete Schwachstellen beheben, soweit ohne Versionssprung möglich (npm audit fix, '
                'braucht Internet; was übrig bleibt, braucht eine neue Hauptversion)',
                npm('audit', 'fix'), FRONTEND, need=need_frontend, informational=True, timeout=900)


def need_git():
    if not shutil.which('git'):
        return False, 'git ist nicht installiert (kostenlos: https://git-scm.com).', None
    if not (ROOT / '.git').exists():
        return False, 'Der Projektordner ist kein git-Repository (es gibt keinen Ordner .git).', None
    return True, '', None


def step_hook(on=True):
    if on:
        return Step('Git-Hook einschalten (vor jedem Commit laufen die Projektprüfungen, tools/githooks)',
                    ['git', 'config', 'core.hooksPath', 'tools/githooks'], ROOT, need=need_git, timeout=60)
    return Step('Git-Hook ausschalten (git config --unset core.hooksPath)',
                ['git', 'config', '--unset', 'core.hooksPath'], ROOT, need=need_git, informational=True, timeout=60)


def step_setup_check():
    return Step('Einrichtung prüfen (Python, Node.js, Pakete, Datenbank, Testbrowser, Symbole)',
                [sys.executable, str(ROOT / 'tools' / 'einrichten.py'), 'pruefen'], ROOT, timeout=600)


def need_start_probe():
    for check in (need_backend, need_engine, need_frontend):
        ok, why, fix = check()
        if not ok:
            return ok, why, fix
    import starten
    busy = [str(part.port) for part in starten.services() if starten.port_open(part.port)]
    if busy:
        return False, (f'Port {", ".join(busy)} ist belegt. Läuft das EEG Framework gerade? Die Startprobe startet '
                       'es selbst: bitte erst beenden.'), None
    return True, '', None


def step_start_probe():
    return Step('Startprobe (Backend, Engine und Oberfläche starten, antworten lassen, beenden)',
                [str(BACKEND_PY), str(ROOT / 'tools' / 'starten.py'), 'probe'], ROOT, need=need_start_probe,
                timeout=600)


def step_window_probe():
    return Step('Fensterprobe (eigenes Fenster öffnen, App zeigen, Fenster schließen beendet alles)',
                [str(BACKEND_PY), str(ROOT / 'tools' / 'fenster.py'), 'probe'], ROOT, need=need_start_probe,
                timeout=600)


def step_installer(title, *words):
    return Step(title, [str(BACKEND_PY), str(ROOT / 'tools' / 'installer_bauen.py'), *words], ROOT, need=need_backend,
                timeout=5400)


def step_golden():
    return Step('Golden-Dateien neu schreiben (Exportspalten)',
                [str(BACKEND_PY), 'manage.py', 'test', 'eeg_api.tests.system.test_safety_net.GoldenFileTests', '--noinput'],
                BACKEND, need=need_backend, env={'EEG_UPDATE_GOLDEN': '1'})


SUITES = {
    'schnell': ('Schnelltest', 'ca. 1-2 Min.', 'Das Wichtigste nach jeder kleinen Änderung',
                lambda run, labels: [step_project(), step_backend_safety(), step_frontend_unit()]),
    'backend': ('Backend', 'ca. 3-5 Min.', 'Alle Server-Tests: Daten, Rechte, Export, Sicherung ...',
                lambda run, labels: [step_project(), step_backend_all(labels)]),
    'frontend': ('Frontend', 'ca. 2-3 Min.', 'Oberfläche: Logik, Texte, Komponenten, Build',
                 lambda run, labels: [step_project(), step_frontend_unit(), step_frontend_build(run), step_frontend_style()]),
    'klick': ('Klicktests', 'ca. 5-10 Min.', 'Ein echter Browser klickt durch die App (alle Seiten, alle Rollen)',
              lambda run, labels: [step_click()]),
    'engine': ('Engine', 'ca. 1 Min.', 'Marker, LSL, Smartwatch-Quellen (simuliert)',
               lambda run, labels: [step_engine()]),
    'alles': ('Alles', 'ca. 15-20 Min.', 'Alle Bereiche zusammen, vor einem Update im Labor',
              lambda run, labels: [step_project(), step_backend_all(), step_frontend_unit(), step_frontend_build(run),
                                   step_frontend_style(), step_engine(), step_click()]),
    'selbsttest': ('Selbsttest', 'ca. 40 Min.', 'Prüft die Tests: absichtlich eingebaute Fehler müssen auffallen',
                   None),
    'abdeckung': ('Abdeckung', 'ca. 5 Min.', 'Wie viel Programmcode die Tests ausführen (Bericht im Browser)',
                  lambda run, labels: steps_coverage(run)),
    'golden': ('Golden-Dateien aktualisieren', '', 'Nur nach einer GEWOLLTEN Änderung an Exportspalten',
               lambda run, labels: [step_golden()]),
    'pakete': ('Backend-Pakete packen', 'ca. 10 s', 'Django & Co. als Zip für Tests auf einem zweiten Rechner',
               lambda run, labels: [step_pack()]),
    'audit': ('Schwachstellenbericht', 'ca. 10 s', 'npm audit der Frontend-Pakete (braucht Internet)',
              lambda run, labels: [step_npm_audit()]),
    'audit-fix': ('Schwachstellen beheben', 'ca. 1-3 Min.', 'npm audit fix: kostenlose Updates ohne Versionssprung, '
                  'danach Frontend-Tests und Build; zum Schluss test.bat alles',
                  lambda run, labels: [step_npm_audit_fix(), step_frontend_unit(), step_frontend_build(run)]),
    'hook': ('Git-Hook einschalten', 'ca. 1 s', 'Vor jedem Commit laufen die Projektprüfungen',
             lambda run, labels: [step_hook(True)]),
    'hook-aus': ('Git-Hook ausschalten', 'ca. 1 s', 'Commits wieder ohne Prüfung',
                 lambda run, labels: [step_hook(False)]),
    'einrichtung': ('Einrichtung prüfen', 'ca. 10 s', 'Ist alles eingerichtet? Python, Node.js, Pakete, Datenbank, '
                    'Testbrowser, Symbole (ändert nichts)',
                    lambda run, labels: [step_setup_check()]),
    'startprobe': ('Startprobe', 'ca. 1 Min.', 'Startet das EEG Framework wie das Symbol auf dem Desktop, einmal im '
                   'Konsolenfenster und einmal im eigenen Fenster, prüft jede Antwort und beendet es wieder',
                   lambda run, labels: [step_start_probe(), step_window_probe()]),
    'paket': ('Paketprobe', 'ca. 2 Min.', 'Schnürt das Paket einer Installation (eigenes Python, gebaute Oberfläche) '
              'und startet es für sich allein',
              lambda run, labels: [step_installer('Paketprobe (Paket schnüren, allein starten, beenden)', 'paket')]),
    'installer': ('Setup-Programm bauen', 'ca. 5-10 Min.', 'Paket, Paketprobe, Setup-Datei und Installationsprobe '
                  '(installieren, starten, deinstallieren)',
                  lambda run, labels: [step_installer('Setup-Programm (Paket, Setup-Datei, Installationsprobe)')]),
    'installer-werkzeug': ('Inno Setup holen', 'ca. 1 Min.', 'Lädt Inno Setup einmal aus dem Internet (13,7 MB), prüft '
                           'es und legt es nach build\\werkzeug',
                           lambda run, labels: [step_installer('Inno Setup holen (einmaliger Download)', 'werkzeug')]),
    'installer-labrecorder': ('LabRecorder holen', 'ca. 1 Min.', 'Lädt LabRecorder einmal aus dem Internet (12 MB, '
                              'MIT-Lizenz), prüft die Prüfsumme und legt ihn nach build\\werkzeug. Der nächste Bau '
                              'des Setup-Programms nimmt ihn mit',
                              lambda run, labels: [step_installer('LabRecorder holen (einmaliger Download)', 'labrecorder')]),
}
MENU = ['schnell', 'backend', 'frontend', 'klick', 'engine', 'alles', 'selbsttest', 'abdeckung', 'golden']


HIGHLIGHT = re.compile(r'^(FAIL|ERROR):|AssertionError|^\s{2}- |^\s*(FAIL|×|✗)\s|Error: '
                       r'|^(Diese|Das|Die|Ein|Eine|Im|Mit|Spalten|Personen)\b'
                       r'|^\s*\d+\) |^\s+\d+ failed|Tests? +\d+ failed')


def slug(text):
    return re.sub(r'[^a-z0-9]+', '_', text.lower().replace('ä', 'ae').replace('ö', 'oe').replace('ü', 'ue'))[:40].strip('_')


def run_command(command, cwd, env, log_path, timeout, echo=True, popen=None):
    lines = []
    with open(log_path, 'a', encoding='utf-8', errors='replace') as log:
        log.write(f'$ {" ".join(map(str, command))}\n  (Ordner: {cwd}, Start: {datetime.now():%H:%M:%S})\n\n')
        try:
            process = subprocess.Popen([str(part) for part in command], cwd=cwd, env=env, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, **(popen or {}))
        except OSError as exc:
            log.write(f'Konnte nicht gestartet werden: {exc}\n')
            return 127, [f'Konnte nicht gestartet werden: {exc}']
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
            message = f'Abgebrochen: Zeitlimit von {timeout // 60} Minuten überschritten (hängt etwas?).'
            lines.append(message)
            log.write(f'\n{message}\n')
        log.write(f'\nExit-Code: {process.returncode}\n')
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
    answer = input(f'    Jetzt installieren?  (im Ordner {Path(fix[0]).name}: {shown_command(fix)})  [j/N] ').strip().lower()
    if answer not in ('j', 'ja', 'y', 'yes'):
        return False
    return subprocess.run(fix[1], cwd=fix[0]).returncode == 0


def fix_hint(fix):
    return f'Abhilfe: cd {Path(fix[0]).name}  und dann  {shown_command(fix)}' if fix else ''


def run_steps(steps, run_dir, interactive):
    for number, step in enumerate(steps, start=1):
        print(f'\n[{number}/{len(steps)}] {step.title}')
        if step.need:
            ok, why, fix = step.need()
            if not ok and offer_fix(fix, interactive):
                ok, why, fix = step.need()
            if not ok:
                step.status, step.why = SKIPPED, f'{why} {fix_hint(fix)}'.strip()
                print(f'    -> übersprungen: {step.why}')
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
            step.highlights = [line for line in lines if HIGHLIGHT.search(line)][:25]
        print(f'    -> {step.status} ({step.seconds:.0f} s)')
    return steps


def summary(title, steps, run_dir, extra=''):
    width = 78
    out = ['', '=' * width, f' Ergebnis: {title}   ({datetime.now():%d.%m.%Y %H:%M})', '=' * width]
    for step in steps:
        status = step.status or SKIPPED
        out.append(f' {status:<14} {step.short[:52]:<52} {step.seconds:>5.0f} s')
        if step.why:
            out.append(f'                {step.why}')
    out.append('-' * width)
    failed = [step for step in steps if step.status == FAILED]
    skipped = [step for step in steps if step.status in (SKIPPED, None)]
    if failed:
        out.append(f' {len(failed)} von {len(steps)} Prüfungen sind FEHLGESCHLAGEN. Wichtigste Meldungen:')
        for step in failed:
            out.append(f'  [{step.short}]  Protokoll: {step.log.name}')
            out += [f'    {line.strip()[:150]}' for line in step.highlights]
        out.append(' Was tun? docs\\TESTS.md, Abschnitt "Wenn ein Test rot ist".')
        out.append(' Ein roter Test heißt, dass etwas nicht mehr so funktioniert wie geprüft.')
    elif skipped:
        out.append(f' Keine Fehler, aber {len(skipped)} Prüfung(en) übersprungen (Voraussetzung fehlt, siehe oben).')
    else:
        out.append(' Alles in Ordnung.')
    if extra:
        out.append(extra)
    out.append(f' Protokolle: {run_dir}')
    out.append('=' * width)
    text = '\n'.join(out)
    print(text)
    (run_dir / 'zusammenfassung.txt').write_text(text + '\n', encoding='utf-8')
    try:
        (RESULTS / 'letzter-lauf.txt').write_text(text + '\n', encoding='utf-8')
    except OSError:
        pass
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
    print(f'Protokolle: {run_dir}')
    if key == 'golden':
        print('\nDie Golden-Datei backend\\eeg_api\\tests\\golden\\export_columns.json wird mit den JETZIGEN Spalten')
        print('überschrieben. Nur tun, wenn die Änderung der Spalten gewollt ist (und dokumentiert wird).')
        if interactive and input('Wirklich überschreiben? [j/N] ').strip().lower() not in ('j', 'ja'):
            print('Nichts geändert.')
            return 0
    if key == 'selbsttest':
        import sabotage
        return sabotage.run(run_dir, interactive=interactive, runner=sys.modules[__name__])
    steps = run_steps(factory(run_dir, labels), run_dir, interactive)
    extra = ''
    if key == 'abdeckung':
        extra = (f' Berichte zum Öffnen im Browser:\n   {run_dir / "abdeckung-backend" / "index.html"}\n'
                 f'   {run_dir / "abdeckung-frontend" / "index.html"}')
    if key in ('klick', 'alles') and any(step.status == FAILED and 'Klick' in step.title for step in steps):
        extra = ' Bericht der Klicktests mit Bildschirmfotos:  cd frontend   dann   npx playwright show-report e2e/report'
    return summary(title, steps, run_dir, extra)


def menu():
    print('\n EEG Framework - Tests')
    print(' =====================')
    print(' Was soll geprüft werden?  (Erklärung aller Tests: docs\\TESTS.md)\n')
    for number, key in enumerate(MENU, start=1):
        title, duration, description, _ = SUITES[key]
        print(f'  {number}  {title:<30} {duration:<14} {description}')
    print('  0  Beenden\n')
    choice = input(' Auswahl: ').strip()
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
    aliases = {'quick': 'schnell', 'all': 'alles', 'e2e': 'klick', 'click': 'klick', 'coverage': 'abdeckung',
               'selftest': 'selbsttest', 'self-test': 'selbsttest'}
    key = aliases.get(key, key)
    if key not in SUITES:
        print(f'Unbekannte Auswahl "{argv[0]}". Möglich: {", ".join(MENU)}')
        return 2
    return run_suite(key, labels=tuple(argv[1:]), interactive=False)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
