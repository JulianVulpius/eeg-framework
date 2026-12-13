import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import paket
import run_tests as rt

MIN_PYTHON = (3, 12)
STAMP = '.eeg-setup-stamp'
OK, MISSING, FAILED, NOTE, WAITING = 'OK', 'FEHLT', 'FEHLER', 'HINWEIS', 'OFFEN'
RUNNING = 'LAEUFT'
STATUS_WORDS = {OK: ('OK', 'OK'), MISSING: ('FEHLT', 'MISSING'), FAILED: ('FEHLER', 'FAILED'),
                NOTE: ('HINWEIS', 'NOTE'), WAITING: ('OFFEN', 'WAITING'), RUNNING: ('LÄUFT', 'RUNNING')}
APP_WINDOW = 'tools/fenster.py'
APP_ICON = 'tools/symbole/app.ico'
SETUP_WINDOW = 'tools/einrichtfenster.py'
OLD_SHORTCUTS = ('EEG Framework starten', 'EEG Framework testen', 'EEG Framework einrichten')
SHORTCUT_NAME = 'EEG Framework'
SHORTCUT_NAMES = (SHORTCUT_NAME, 'EEG Framework (Projektordner)', 'EEG Framework (project folder)',
                  'EEG Framework (Entwicklerkopie)', 'EEG Framework (development copy)')
SHORTCUT_SCRIPT = (
    "$shell = New-Object -ComObject WScript.Shell; "
    "$link = $shell.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) ($env:EEG_LNK_NAME + '.lnk'))); "
    "$link.TargetPath = $env:EEG_LNK_TARGET; $link.Arguments = $env:EEG_LNK_ARGS; "
    "$link.WorkingDirectory = $env:EEG_LNK_FOLDER; "
    "$link.IconLocation = $env:EEG_LNK_ICON + ',0'; $link.Description = $env:EEG_LNK_TEXT; $link.Save()"
)
REMOVE_SCRIPT = (
    "$shell = New-Object -ComObject WScript.Shell; $desktop = [Environment]::GetFolderPath('Desktop'); "
    "foreach ($name in $env:EEG_LNK_NAMES.Split('|')) { $path = Join-Path $desktop ($name + '.lnk'); "
    "if (Test-Path $path) { $link = $shell.CreateShortcut($path); "
    "if (($link.TargetPath + ' ' + $link.Arguments + ' ' + $link.WorkingDirectory).ToLower().Contains("
    "$env:EEG_LNK_FOLDER.ToLower())) { Remove-Item -LiteralPath $path } } }"
)
TARGETS_SCRIPT = (
    "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
    "$shell = New-Object -ComObject WScript.Shell; $desktop = [Environment]::GetFolderPath('Desktop'); "
    "foreach ($name in $env:EEG_LNK_NAMES.Split('|')) { $path = Join-Path $desktop ($name + '.lnk'); "
    "if (Test-Path $path) { $link = $shell.CreateShortcut($path); "
    "Write-Output ($name + '|' + $link.TargetPath + '|' + $link.Arguments + '|' + $link.IconLocation) } }"
)


def tr(de, en):
    return paket.tr(de, en)


def word(status):
    de, en = STATUS_WORDS.get(status, (status, status))
    return tr(de, en)


def quick_missing(root=None):
    setup = Setup(root=root, shortcuts=False, test_browser=False)
    missing = []
    for folder in (setup.backend, setup.engine):
        if not (setup.venv_python(folder).exists() and setup.stamp_ok(folder / 'venv' / STAMP, folder / 'requirements.txt')):
            missing.append(folder.name)
    modules = setup.frontend / 'node_modules'
    if not ((modules / 'vite').is_dir()
            and setup.stamp_ok(modules / STAMP, setup.frontend / 'package.json', setup.frontend / 'package-lock.json')):
        missing.append('frontend')
    return missing


def node_version_ok(text):
    found = re.match(r'v?(\d+)\.(\d+)', text or '')
    if not found:
        return False
    major, minor = int(found.group(1)), int(found.group(2))
    return (major == 20 and minor >= 19) or (major == 22 and minor >= 12) or major >= 23


def digest(*paths):
    sha = hashlib.sha256()
    for path in paths:
        sha.update(Path(path).name.encode())
        try:
            sha.update(Path(path).read_bytes().replace(b'\r\n', b'\n'))
        except OSError:
            pass
    return sha.hexdigest()


class Step:
    def __init__(self, key, title, done, action=None, required=True, needs=(), hint='', soft=None):
        self.key, self.title, self.done, self.action, self.required = key, title, done, action, required
        self.needs, self.hint, self.soft = needs, hint, soft
        self.status, self.detail, self.seconds = WAITING, '', 0


class Setup:

    def __init__(self, root=None, out=print, ask=None, windows=None, python=None, shortcuts=True, test_browser=True,
                 echo=True, notify=None):
        self.root = Path(root or rt.ROOT)
        self.backend, self.engine, self.frontend = self.root / 'backend', self.root / 'engine', self.root / 'frontend'
        self.out, self.ask = out, ask or (lambda question: False)
        self.windows = rt.WINDOWS if windows is None else windows
        self.python = python or sys.executable
        self.with_shortcuts, self.with_test_browser = shortcuts, test_browser
        self.log = self.root / 'test-results' / 'einrichtung.log'
        self.restart_needed = False
        self.echo, self.notify = echo, notify or (lambda steps: None)


    def run(self, command, cwd, env=None):
        self.log.parent.mkdir(exist_ok=True)
        code, _ = rt.run_command(command, cwd, rt.child_env(**(env or {})), self.log, 3600, echo=self.echo)
        return code == 0

    def probe(self, command, cwd=None):
        return rt.quiet(command, cwd=cwd, timeout=120)

    def capture(self, command, env=None):
        try:
            result = subprocess.run(command, capture_output=True, encoding='utf-8', errors='replace', timeout=60,
                                    env=env)
        except (OSError, subprocess.SubprocessError):
            return None
        return result.stdout.strip() if result.returncode == 0 else None

    def chromium(self):
        return rt.chromium_installed()

    def which(self, name):
        return shutil.which(name)


    def venv_python(self, folder):
        return folder / 'venv' / ('Scripts/python.exe' if self.windows else 'bin/python')

    def stamp_ok(self, stamp, *paths):
        try:
            return stamp.read_text(encoding='utf-8').strip() == digest(*paths)
        except OSError:
            return False

    def write_stamp(self, stamp, *paths):
        stamp.write_text(digest(*paths) + '\n', encoding='utf-8')

    def npm(self, *args):
        return ([os.environ.get('COMSPEC', 'cmd.exe'), '/c', 'npm', *args] if self.windows else ['npm', *args])

    def npx(self, *args):
        return ([os.environ.get('COMSPEC', 'cmd.exe'), '/c', 'npx', *args] if self.windows else ['npx', *args])


    def node_version(self):
        return self.capture(['node', '--version']) if self.which('node') else None

    def install_node(self):
        if not self.windows or not self.which('winget'):
            return False
        if not self.ask(tr('Node.js jetzt automatisch installieren (winget, kostenlos, braucht Internet)?',
                           'Install Node.js automatically now (winget, free, needs the internet)?')):
            return False
        installed = self.run(['winget', 'install', '-e', '--id', 'OpenJS.NodeJS.LTS', '--accept-package-agreements',
                              '--accept-source-agreements'], self.root)
        self.restart_needed = installed
        return False

    def python_packages(self, folder, modules):
        python, requirements = self.venv_python(folder), folder / 'requirements.txt'
        stamp = folder / 'venv' / STAMP

        def done():
            return (python.exists() and self.stamp_ok(stamp, requirements)
                    and self.probe([str(python), '-c', f'import {modules}']))

        def action():
            good = self.run([str(python), '-m', 'pip', 'install', '--disable-pip-version-check', '-r',
                             'requirements.txt'], folder)
            if good:
                self.write_stamp(stamp, requirements)
            return good
        return done, action

    def frontend_packages(self):
        modules = self.frontend / 'node_modules'
        sources = (self.frontend / 'package.json', self.frontend / 'package-lock.json')

        def done():
            return (modules / 'vite').is_dir() and self.stamp_ok(modules / STAMP, *sources)

        def action():
            good = self.run(self.npm('install'), self.frontend)
            if good:
                self.write_stamp(modules / STAMP, *sources)
            return good
        return done, action

    def windowless_python(self):
        if not self.windows:
            return None
        own = Path(self.python).with_name('pythonw.exe')
        candidates = [Path(sys.base_prefix) / 'pythonw.exe', own] if Path(self.python) == Path(sys.executable) else [own]
        return next((candidate for candidate in candidates if candidate.is_file()), None)

    def shortcut_name(self):
        if getattr(self, '_shortcut_name', None) is None:
            found = self.shortcut_targets([SHORTCUT_NAME]).get(SHORTCUT_NAME)
            other_program = found and os.path.normcase(str(self.root)) not in os.path.normcase(' '.join(found))
            self._shortcut_name = (paket.tr('EEG Framework (Projektordner)', 'EEG Framework (project folder)')
                                   if other_program else SHORTCUT_NAME)
        return self._shortcut_name

    def shortcut_list(self):
        name = self.shortcut_name()
        text = paket.tr('Öffnet das EEG Framework aus diesem Projektordner; richtet vorher ein, was fehlt',
                        'Opens the EEG Framework from this project folder; sets up what is missing first')
        pythonw = self.windowless_python()
        if pythonw is not None:
            return [(name, str(pythonw), (APP_WINDOW,), APP_ICON, text)]
        return [(name, 'tools/fenster.bat', (), APP_ICON, text)]

    def old_shortcut_names(self):
        mine = {name for name, *_ in self.shortcut_list()}
        return [*OLD_SHORTCUTS, *sorted(set(SHORTCUT_NAMES) - mine)]

    def database_in_use(self):
        text = self.capture([str(self.venv_python(self.backend)), str(self.backend / 'manage.py'), 'showmigrations',
                             'eeg_api'])
        return bool(text) and '[X]' in text

    def database_note(self):
        if not self.database_in_use():
            return ''
        return paket.tr('Neue Version: Die Datenbank wird beim nächsten Start automatisch auf Stand gebracht '
                        '(oder jetzt mit setup.bat).',
                        'New version: the database is brought up to date at the next start by itself '
                        '(or now with setup.bat).')

    def shortcut_targets(self, names=None):
        names = '|'.join(names if names is not None else [name for name, *_ in self.shortcut_list()])
        text = self.capture(['powershell', '-NoProfile', '-NonInteractive', '-Command', TARGETS_SCRIPT],
                            env={**os.environ, 'EEG_LNK_NAMES': names})
        found = {}
        for line in (text or '').splitlines():
            name, _, rest = line.partition('|')
            if rest:
                target, _, rest = rest.partition('|')
                arguments, _, icon = rest.partition('|')
                found[name] = (target, arguments, icon)
        return found

    def shortcut_arguments(self, files):
        return ' '.join(f'"{self.root / Path(file)}"' for file in files)

    def target_path(self, target):
        return str(Path(target) if Path(target).is_absolute() else self.root / Path(target))

    def shortcuts_done(self):
        found = self.shortcut_targets([*[name for name, *_ in self.shortcut_list()], *self.old_shortcut_names()])
        for name, target, files, icon, _ in self.shortcut_list():
            is_target, is_arguments, is_icon = found.get(name, ('', '', ''))
            if os.path.normcase(is_target) != os.path.normcase(self.target_path(target)):
                return False
            if os.path.normcase(is_arguments.strip()) != os.path.normcase(self.shortcut_arguments(files)):
                return False
            if is_icon and not os.path.normcase(is_icon).startswith(os.path.normcase(self.target_path(icon))):
                return False
        root = os.path.normcase(str(self.root))
        return not any(root in os.path.normcase(' '.join(found[name])) for name in self.old_shortcut_names()
                       if name in found)

    def shortcut_env(self, name, target, files, icon, text):
        return {'EEG_LNK_NAME': name, 'EEG_LNK_TARGET': self.target_path(target),
                'EEG_LNK_ARGS': self.shortcut_arguments(files), 'EEG_LNK_FOLDER': str(self.root),
                'EEG_LNK_ICON': str(self.root / Path(icon)), 'EEG_LNK_TEXT': text}

    def create_shortcuts(self):
        good = self.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', REMOVE_SCRIPT], self.root,
                        env={'EEG_LNK_NAMES': '|'.join(self.old_shortcut_names()), 'EEG_LNK_FOLDER': str(self.root)})
        for name, target, files, icon, text in self.shortcut_list():
            good = self.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', SHORTCUT_SCRIPT], self.root,
                            env=self.shortcut_env(name, target, files, icon, text)) and good
        return good

    def steps(self):
        backend_py, engine_py = self.venv_python(self.backend), self.venv_python(self.engine)
        backend_done, backend_action = self.python_packages(self.backend, 'django, rest_framework, corsheaders, waitress')
        engine_done, engine_action = self.python_packages(self.engine, 'fastapi, uvicorn')
        frontend_done, frontend_action = self.frontend_packages()
        version = '.'.join(str(part) for part in sys.version_info[:3])
        steps = [
            Step('python', tr(f'Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} oder neuer (hier: {version})',
                              f'Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer (here: {version})'),
                 lambda: sys.version_info >= MIN_PYTHON,
                 hint=tr('Bitte ein neueres Python von https://www.python.org/downloads/ installieren '
                         '("Add python.exe to PATH" ankreuzen) und setup.bat noch einmal starten.',
                         'Please install a newer Python from https://www.python.org/downloads/ '
                         '(tick "Add python.exe to PATH") and start setup.bat again.')),
            Step('node', tr('Node.js 20.19 oder neuer (22.12 oder neuer bei Version 22)',
                            'Node.js 20.19 or newer (22.12 or newer for version 22)'),
                 lambda: node_version_ok(self.node_version()), self.install_node,
                 hint=tr('Bitte Node.js (LTS) von https://nodejs.org installieren und setup.bat noch einmal starten.',
                         'Please install Node.js (LTS) from https://nodejs.org and start setup.bat again.')),
            Step('backend-venv', tr('Backend: eigene Python-Umgebung', 'Backend: its own Python environment'),
                 backend_py.exists,
                 lambda: self.run([self.python, '-m', 'venv', 'venv'], self.backend), needs=('python',)),
            Step('backend-packages', tr('Backend: Pakete (Django und weitere)', 'Backend: packages (Django and more)'),
                 backend_done, backend_action, needs=('backend-venv',)),
            Step('database', tr('Datenbank anlegen und auf Stand bringen', 'Create the database and bring it up to date'),
                 lambda: self.probe([str(backend_py), 'manage.py', 'migrate', '--check'], self.backend),
                 lambda: self.run([str(backend_py), 'manage.py', 'migrate', '--no-input'], self.backend),
                 needs=('backend-packages',), soft=self.database_note),
            Step('engine-venv', tr('Engine: eigene Python-Umgebung', 'Engine: its own Python environment'),
                 engine_py.exists,
                 lambda: self.run([self.python, '-m', 'venv', 'venv'], self.engine), needs=('python',)),
            Step('engine-packages', tr('Engine: Pakete (FastAPI und weitere)', 'Engine: packages (FastAPI and more)'),
                 engine_done, engine_action, needs=('engine-venv',)),
            Step('frontend-packages', tr('Oberfläche: Pakete (npm install)', 'Web app: packages (npm install)'),
                 frontend_done, frontend_action, needs=('node',)),
        ]
        if self.with_test_browser:
            steps.append(Step('test-browser', tr('Testbrowser für die Klicktests (einmalig, ca. 150 MB)',
                                                 'Test browser for the click tests (once, about 150 MB)'), self.chromium,
                              lambda: self.run(self.npx('playwright', 'install', 'chromium'), self.frontend),
                              required=False, needs=('frontend-packages',),
                              hint=tr('Nur für die Klicktests nötig; die App läuft auch ohne.',
                                      'Only needed for the click tests; the app runs without it.')))
        if self.with_shortcuts and self.windows:
            steps.append(Step('shortcuts', tr('Symbol auf dem Desktop', 'Symbol on the desktop'), self.shortcuts_done,
                              self.create_shortcuts, required=False,
                              hint=tr('Ohne Symbol: start.bat im Projektordner doppelklicken.',
                                      'Without the symbol: double-click start.bat in the project folder.')))
        return steps


    def execute(self, check_only=False):
        steps = self.steps()
        by_key = {step.key: step for step in steps}
        self.out('')
        self.out(' EEG Framework ' + (tr('- ist alles eingerichtet?', '- is everything set up?') if check_only
                                      else tr('einrichten', 'setup')))
        self.out(' ' + '=' * 60)
        self.out(tr(f' Ordner: {self.root}', f' Folder: {self.root}'))
        self.notify(steps)
        for number, step in enumerate(steps, start=1):
            self.out('')
            self.out(f' [{number}/{len(steps)}] {step.title}')
            blocked = [by_key[key].title for key in step.needs if key in by_key and by_key[key].status != OK]
            if blocked:
                step.status, step.detail = WAITING, tr(f'wartet auf: {blocked[0]}', f'waits for: {blocked[0]}')
            elif step.done():
                step.status = OK
            elif check_only or step.action is None:
                note = step.soft() if (check_only and step.soft) else ''
                step.status, step.detail = (NOTE if note or not step.required else MISSING), note or step.hint
            else:
                step.status = RUNNING
                self.notify(steps)
                started = time.time()
                good = step.action()
                step.seconds = time.time() - started
                if good and step.done():
                    step.status = OK
                else:
                    step.status, step.detail = (FAILED if step.required else NOTE), step.hint
            self.out(f'     -> {word(step.status)}' + (f' ({step.seconds:.0f} s)' if step.seconds >= 1 else '')
                     + (f': {step.detail}' if step.detail else ''))
            self.notify(steps)
            if self.restart_needed:
                break
        return self.finish(steps, check_only), steps

    def finish(self, steps, check_only):
        bad = [step for step in steps if step.required and step.status not in (OK, NOTE)]
        notes = [step for step in steps if step.status != OK and step not in bad]
        lines = ['', ' ' + '=' * 60, tr(' Ergebnis', ' Result') + f'   ({datetime.now():%d.%m.%Y %H:%M})', ' ' + '=' * 60]
        lines += [f'  {word(step.status):<8} {step.title}' for step in steps]
        lines.append(' ' + '-' * 60)
        if self.restart_needed:
            lines += tr([' Node.js wurde installiert. Windows findet es erst in einem neuen Fenster:',
                         ' Bitte dieses Fenster schließen und setup.bat noch einmal doppelklicken.'],
                        [' Node.js was installed. Windows finds it only in a new window:',
                         ' Please close this window and double-click setup.bat again.'])
            code = 3
        elif bad:
            lines.append(tr(f' {len(bad)} Punkt(e) fehlen noch:', f' {len(bad)} item(s) are still missing:') if check_only
                         else tr(f' {len(bad)} Punkt(e) haben nicht geklappt:', f' {len(bad)} item(s) did not work:'))
            lines += [f'  - {step.title}' + (f'\n    {step.detail}' if step.detail else '') for step in bad]
            lines.append(tr(' Abhilfe: setup.bat doppelklicken (richtet alles Fehlende ein).',
                            ' Remedy: double-click setup.bat (sets up everything missing).') if check_only else
                         tr(' Die Meldung dazu steht weiter oben. Hilfe: docs\\DEVELOPER.md, Abschnitt 9.',
                            ' The message stands further up. Help: docs\\DEVELOPER.md, section 9.'))
            code = 1
        else:
            lines.append(tr(' Alles Nötige ist eingerichtet.', ' Everything needed is set up.'))
            lines += [tr(f'   Hinweis: {step.title} - {step.detail or "fehlt"}',
                         f'   Note: {step.title} - {step.detail or "missing"}') for step in notes]
            if not check_only:
                name = self.shortcut_list()[0][0]
                lines.append(tr(f' Starten: Symbol "{name}" auf dem Desktop (oder start.bat).',
                                f' Start: symbol "{name}" on the desktop (or start.bat).')
                             if self.windows and self.with_shortcuts else
                             tr(' Starten: start.bat doppelklicken.', ' Start: double-click start.bat.'))
            code = 0
        lines.append(' ' + '=' * 60)
        for line in lines:
            self.out(line)
        try:
            with open(self.log, 'a', encoding='utf-8') as log:
                log.write('\n'.join(lines) + '\n')
        except OSError:
            pass
        return code


def ask_on_console(question):
    try:
        return input(f'     {question} ' + tr('[j/N]', '[y/N]') + ' ').strip().lower() in ('j', 'ja', 'y', 'yes')
    except EOFError:
        return False


def main(argv):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    words = {word.lower().lstrip('-') for word in argv}
    check_only = bool(words & {'pruefen', 'check'})
    quiet = check_only or 'ja' in words or not sys.stdin.isatty()
    setup = Setup(ask=(lambda question: False) if quiet else ask_on_console,
                  shortcuts='ohne-symbole' not in words, test_browser='ohne-testbrowser' not in words)
    if not check_only:
        try:
            setup.log.parent.mkdir(exist_ok=True)
            setup.log.write_text(tr('Einrichtung', 'Setup') + f' {datetime.now():%d.%m.%Y %H:%M}\n', encoding='utf-8')
        except OSError:
            pass
    code, _ = setup.execute(check_only=check_only)
    if code == 0 and not quiet and setup.windows and ask_on_console(tr('Das EEG Framework jetzt starten?',
                                                                        'Start the EEG Framework now?')):
        os.startfile(str(setup.root / 'tools' / 'fenster.bat'))
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
