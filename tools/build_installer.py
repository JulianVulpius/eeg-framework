import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath

import support_package
import installed_app
import run_tests as rt

ROOT = rt.ROOT
BUILD = ROOT / 'build'
PACKAGE = BUILD / 'package'
TOOLBOX = BUILD / 'toolbox'
SETUP_DIR = BUILD / 'setup'
PROBE_DIR = BUILD / 'Trial Installation Äöü'
REPORT_DIR = rt.RESULTS / 'installer'
SCRIPT = ROOT / 'tools' / 'installer' / 'eeg_framework.iss'
DATA_DIR = '%LOCALAPPDATA%\\EEG Framework\\Daten'
SETUP_NAME = 'EEG-Framework-Setup'
ROOT_INSTALLER = 'EEG-Framework-Offline-Installer.exe'
REPO = os.environ.get('EEG_REPO', 'JulianVulpius/eeg-framework')
RELEASE_DIR = BUILD / 'release'
WEB_SCRIPT = ROOT / 'tools' / 'installer' / 'eeg_framework_web.iss'
DEV_SCRIPT = ROOT / 'tools' / 'installer' / 'eeg_framework_dev.iss'
PACKAGE_ZIP = 'EEG-Framework-windows-x64.zip'
WEB_INSTALLER = 'EEG-Framework-Installer'
DEV_INSTALLER = 'EEG-Framework-Dev-Installer'
OFFLINE_INSTALLER = 'EEG-Framework-Offline-Installer'
SUMS = 'SHA256SUMS.txt'
GUIDE_ID = 'first-installation'
ROOT_GUIDES = ('EEG-Framework-Installation-Anleitung.html', 'EEG-Framework-Installation-Guide.html')

INNO = {
    'version': '7.1.1',
    'file': 'innosetup-7.1.1-x64.exe',
    'url': 'https://github.com/jrsoftware/issrc/releases/download/is-7_1_1/innosetup-7.1.1-x64.exe',
    'sha256': '8a5a6711c3766a6e5fb74f280ba0e3551e719ce94538d901fdbd1f8f9920b3f0',
    'megabytes': (10, 20),
    'signer': 'Pyrsys',
}

LABRECORDER = {
    'version': '1.18.0',
    'file': 'LabRecorder-1.18.0-Win_amd64.zip',
    'url': 'https://github.com/labstreaminglayer/App-LabRecorder/releases/download/v1.18.0/LabRecorder-1.18.0-Win_amd64.zip',
    'sha256': 'a78f9682f8aca77503b8589a14a169341b6bb7bc03fc094801457102d9f0f455',
    'megabytes': (11, 14),
}
LABRECORDER_EXE = 'LabRecorder.exe'


TOOLS = ('launch.py', 'launch.bat', 'app_window.py', 'app_window.bat', 'start_page.html', 'local_page.py', 'run_tests.py',
         'installed_app.py', 'support_package.py', 'support_package.bat')
SCRIPTS = ('backup.bat', 'restore.bat', 'demo_data.bat')
ROOT_FILES = ('VERSION', 'LICENSE', 'THIRD-PARTY-NOTICES.md')
DOCS = ('docs/MANUAL.de.md', 'docs/MANUAL.md', 'docs/INSTALLATION.de.md', 'docs/INSTALLATION.md')
NEEDED_FILES = ('backend/manage.py', 'backend/serve.py', 'engine/main.py', 'tools/app_window.py', 'tools/icons/app.ico',
                'frontend/dist/index.html', 'frontend/dist/licenses.md', 'backend/venv/pyvenv.cfg', 'engine/venv/pyvenv.cfg')
DATA_NAMES = {'db.sqlite3', '.secret_key', '.env', '.coverage', 'lsl_settings.json', 'lsl_api.cfg', 'recording.json',
              'version.json', 'server.json', 'server_pending.json', 'server_last.json'}
SKIP_DIRS = {'__pycache__', '.git', 'node_modules', 'logs', 'media', 'backups', 'outbox', 'lsl_recordings', 'cache',
             'python-paket', 'test-results', '.pytest_cache'}
DEV_PACKAGES = ('pip', 'setuptools', 'wheel', 'pkg_resources', '_distutils_hack', 'coverage')
WALK_SKIP = {'__pycache__', 'node_modules', '.git', 'LabRecorder', 'githooks', 'installer', 'e2e'}
RUNTIME_FILES = ('python.exe', 'pythonw.exe', 'license.txt')
RUNTIME_LIBRARIES = ('msvcp140', 'vcruntime140', 'concrt140', 'vcomp140', 'vccorlib140')
SHORTCUT_OPTIONS = ('-E', '-s')
PE32_PLUS = 0x20b
IMPORT_TABLE = (1, 20, 12)
DELAYED_IMPORT_TABLE = (13, 32, 4)
RUNTIME_SKIP = ('lib/site-packages', 'lib/test', 'lib/idlelib', 'lib/tkinter', 'lib/turtledemo', 'lib/ensurepip')
RUNTIME_SKIP_FILES = ('_tkinter.pyd', 'tcl86t.dll', 'tk86t.dll')


def script_text(script=SCRIPT):
    text = Path(script).read_bytes().decode('utf-8-sig')
    return re.sub(r'^#include "([^"]+)"\s*$', lambda m: script_text(Path(script).parent / m.group(1)), text, flags=re.M)


def is_data(name):
    lower = name.lower()
    return (lower in DATA_NAMES or lower.startswith(('db.sqlite3', 'db_before_restore_', 'db_unpacked_'))
            or lower.endswith(('.pyc', '.xdf', '.sqlite3', '.sqlite3-wal', '.sqlite3-shm')))


def dev_package(name):
    base = name.lower().split('-')[0].replace('.dist', '')
    return base in DEV_PACKAGES or name.lower() == 'distutils-precedence.pth'


def _venv_file_wanted(name, inside):
    if '__pycache__' in inside or inside[-1].endswith('.pyc'):
        return False
    if inside in (['pyvenv.cfg'], ['scripts', 'python.exe'], ['scripts', 'pythonw.exe']):
        return True
    return inside[:2] == ['lib', 'site-packages'] and len(inside) > 2 and not dev_package(name)


WANTED_IN = {
    'docs': lambda parts: '/'.join(parts) in DOCS,
    'tools': lambda parts: (parts[1] in TOOLS if len(parts) == 2 else len(parts) == 3 and parts[1] == 'icons'),
    'scripts': lambda parts: len(parts) == 2 and parts[1] in SCRIPTS,
    'frontend': lambda parts: len(parts) > 2 and parts[1] == 'dist',
    'backend': lambda parts: parts[1].lower() not in ('tests', 'venv') and parts[1:3] != ('eeg_api', 'tests'),
    'engine': lambda parts: parts[1].lower() not in ('tests', 'venv'),
}


def wanted(relative):
    parts = PurePosixPath(str(relative).replace('\\', '/')).parts
    if not parts:
        return False
    top = parts[0].lower()
    if top in ('backend', 'engine') and len(parts) > 2 and parts[1].lower() == 'venv':
        return _venv_file_wanted(parts[4] if len(parts) > 4 else '', [part.lower() for part in parts[2:]])
    if is_data(parts[-1]) or any(part.lower() in SKIP_DIRS for part in parts[:-1]):
        return False
    if len(parts) == 1:
        return parts[0] in ROOT_FILES
    return top in WANTED_IN and WANTED_IN[top](parts)


def runtime_wanted(relative):
    path = PurePosixPath(str(relative).replace('\\', '/'))
    lower = path.as_posix().lower()
    name = path.name.lower()
    if '__pycache__' in lower.split('/') or name.endswith('.pyc') or name in RUNTIME_SKIP_FILES:
        return False
    if len(path.parts) == 1:
        return name in RUNTIME_FILES or (name.endswith('.dll') and name.startswith(('python', 'vcruntime')))
    if any(lower == skip or lower.startswith(skip + '/') for skip in RUNTIME_SKIP):
        return False
    return path.parts[0].lower() in ('dlls', 'lib')


def marker(version, built=None):
    return {'name': 'EEG Framework', 'version': version, 'built': built or datetime.now().isoformat(timespec='seconds'),
            'data_dir': DATA_DIR, 'python': '.'.join(str(n) for n in sys.version_info[:3])}


def read_version(root=ROOT):
    try:
        text = (Path(root) / 'VERSION').read_text(encoding='utf-8').strip()
    except OSError:
        text = ''
    return text if text and all(part.isdigit() for part in text.split('.')) else '0.0.0'


def own_python(answer, folder):
    try:
        base, path = json.loads(answer.strip().splitlines()[-1])
    except (ValueError, IndexError, TypeError):
        return '', []
    home = os.path.normcase(os.path.normpath(str(folder)))
    outside = [entry for entry in path
               if entry and not os.path.normcase(os.path.normpath(entry)).startswith(home)]
    return str(base), outside


def program_imports(path):
    try:
        data = Path(path).read_bytes()
        if data[:2] != b'MZ':
            return []
        pe = struct.unpack_from('<I', data, 0x3c)[0]
        if data[pe:pe + 4] != b'PE\0\0':
            return []
        section_count, optional_size = struct.unpack_from('<H', data, pe + 6)[0], struct.unpack_from('<H', data, pe + 20)[0]
        optional = pe + 24
        directories = optional + (112 if struct.unpack_from('<H', data, optional)[0] == PE32_PLUS else 96)
        directory_count = struct.unpack_from('<I', data, directories - 4)[0]
        sections = []
        for index in range(section_count):
            size, address, raw_size, raw = struct.unpack_from('<IIII', data, optional + optional_size + 40 * index + 8)
            sections.append((address, max(size, raw_size), raw))

        def position(address):
            return next((raw + address - start for start, size, raw in sections if start <= address < start + size), None)

        names = set()
        for directory, step, name_at in (IMPORT_TABLE, DELAYED_IMPORT_TABLE):
            address = struct.unpack_from('<I', data, directories + 8 * directory)[0] if directory < directory_count else 0
            at = position(address) if address else None
            while at is not None and at + step <= len(data) and any(data[at:at + step]):
                name = position(struct.unpack_from('<I', data, at + name_at)[0])
                if name is not None:
                    names.add(data[name:data.find(b'\0', name)].decode('ascii', errors='replace').lower())
                at += step
        return sorted(names)
    except (OSError, struct.error, IndexError):
        return []


def runtime_needs(folder):
    folder = Path(folder)
    own = {path.name.lower() for path in (folder / 'python').glob('*.dll')}
    for base, _dirs, files in os.walk(folder):
        if Path(base).name.lower().endswith('.libs'):
            own |= {name.lower() for name in files}
    needs = {}
    for base, _dirs, files in os.walk(folder):
        here = {name.lower() for name in files}
        for name in sorted(files):
            if not name.lower().endswith(('.pyd', '.dll', '.exe')):
                continue
            found = here if name.lower().endswith('.exe') else here | own
            for wanted in program_imports(Path(base) / name):
                if wanted.startswith(RUNTIME_LIBRARIES) and wanted not in found:
                    needs.setdefault(wanted, []).append((Path(base) / name).relative_to(folder).as_posix())
    return needs


def labrecorder_folder(root=ROOT, toolbox=None):
    toolbox = TOOLBOX if toolbox is None else toolbox
    for base in (Path(root) / 'tools' / 'LabRecorder', Path(toolbox) / f"LabRecorder-{LABRECORDER['version']}"):
        if (base / LABRECORDER_EXE).is_file():
            return base
        if base.is_dir():
            found = sorted(base.glob(f'*/{LABRECORDER_EXE}')) + sorted(base.glob(f'*/*/{LABRECORDER_EXE}'))
            if found:
                return found[0].parent
    return None


def safe_unzip(archive, target):
    target = Path(target).resolve()
    count = 0
    with zipfile.ZipFile(archive) as zf:
        for item in zf.infolist():
            goal = (target / item.filename).resolve()
            if goal != target and target not in goal.parents:
                raise ValueError(f'unsafe name in the archive: {item.filename}')
            if item.is_dir():
                goal.mkdir(parents=True, exist_ok=True)
                continue
            goal.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(item) as source, open(goal, 'wb') as out:
                shutil.copyfileobj(source, out)
            count += 1
    return count


def data_in_package(folder):
    found = []
    for base, dirs, files in os.walk(folder):
        relative = Path(base).relative_to(folder).as_posix()
        if relative.startswith('python/') or relative == 'python' or '/site-packages' in '/' + relative:
            continue
        dirs[:] = [name for name in dirs if name != '__pycache__']
        found += [f'{relative}/{name}'.lstrip('./') for name in dirs
                  if name.lower() in SKIP_DIRS - {'__pycache__', 'cache', 'logs'}]
        found += [f'{relative}/{name}'.lstrip('./') for name in files if is_data(name) and not name.lower().endswith('.pyc')]
    return sorted(found)


def guide_problem(files):
    for file in files:
        try:
            text = Path(file).read_text(encoding='utf-8')
        except OSError:
            return f'{Path(file).name} is missing'
        low = text.lower()
        if not low.startswith('<!doctype html>') or '</html>' not in low or '<h1' not in low:
            return f'{Path(file).name} is incomplete'
        if '<script' in low or '<link' in low or '<img' in low or 'src="http' in low:
            return f'{Path(file).name} loads something from elsewhere'
    return ''


class Build:
    def __init__(self, out=print, root=ROOT):
        self.out, self.root = out, Path(root)
        self.lines, self.failed = [], False

    def say(self, state, text):
        line = f' [{state}]'.ljust(11) + text
        self.lines.append(line)
        self.out(line)
        if state == 'FAILED':
            self.failed = True
        return state != 'FAILED'

    def run(self, command, cwd=None, env=None, timeout=1800, log=None):
        try:
            done = subprocess.run([str(part) for part in command], cwd=cwd, env=env, capture_output=True, timeout=timeout,
                                  stdin=subprocess.DEVNULL, **rt.without_window())
            raw = done.stdout + done.stderr
            try:
                text = raw.decode('utf-8')
            except UnicodeDecodeError:
                text = raw.decode('mbcs' if rt.WINDOWS else 'latin-1', errors='replace')
            code = done.returncode
        except (OSError, subprocess.SubprocessError) as exc:
            code, text = -1, str(exc)
        if log:
            REPORT_DIR.mkdir(parents=True, exist_ok=True)
            (REPORT_DIR / log).write_text(text, encoding='utf-8')
        return code, text

    def tail(self, text, count=15):
        for line in rt.last_lines(text.splitlines(), count):
            self.out(f'            {line}')

    def build_web_app(self):
        if not rt.NODE:
            if (rt.FRONTEND / 'dist' / 'index.html').is_file():
                return self.say('NOTE', 'Node.js is missing. The web app that is already built is used (frontend/dist)')
            return self.say(
                'FAILED', 'Node.js is missing and the web app is not built (frontend/dist). Please run setup.bat'
            )
        code, text = self.run([rt.NODE, 'scripts/build-if-needed.mjs'], rt.FRONTEND, rt.child_env(), log='web_app.log')
        if code != 0 or not (rt.FRONTEND / 'dist' / 'index.html').is_file():
            self.say('FAILED', 'The web app could not be built (frontend: npm run build)')
            self.tail(text)
            return False
        return self.say('OK', 'Web app built (frontend/dist)')

    def copy_tree(self, source, target, accept, prefix=''):
        count = size = 0
        source = Path(source)
        for base, dirs, files in os.walk(source):
            relative = Path(base).relative_to(source)
            skip = {'__pycache__'} if 'site-packages' in relative.parts else WALK_SKIP
            dirs[:] = sorted(name for name in dirs if name not in skip)
            for name in files:
                rel = (relative / name).as_posix()
                if not accept(prefix + rel):
                    continue
                goal = Path(target) / relative / name
                goal.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(Path(base) / name, goal)
                count += 1
                size += goal.stat().st_size
        return count, size

    def fill_package(self):
        version = read_version(self.root)
        if PACKAGE.exists():
            shutil.rmtree(PACKAGE, ignore_errors=True)
        if PACKAGE.exists():
            return self.say('FAILED', f'{PACKAGE} cannot be emptied. Is the package still running? Please close it.')
        PACKAGE.mkdir(parents=True)
        if not self.copy_program() or not self.copy_python(version):
            return False
        self.copy_labrecorder()
        installed_app.repair(PACKAGE)
        if not self.package_is_whole():
            return False
        self.tell_runtime_needs()
        return self.say('OK', f'Package {version} is in {PACKAGE}, without database, media, keys and settings')

    def copy_program(self):
        for part in ('backend', 'engine'):
            if not rt.venv_python(self.root / part).exists():
                return self.say('FAILED', f'{part}/venv is missing. Please run setup.bat first')
        files = size = 0
        for folder in ('backend', 'engine', 'frontend/dist', 'scripts', 'tools', 'docs'):
            if (self.root / folder).is_dir():
                count, weight = self.copy_tree(self.root / folder, PACKAGE / folder, wanted, prefix=folder + '/')
                files, size = files + count, size + weight
        for name in ROOT_FILES:
            if (self.root / name).is_file():
                shutil.copy2(self.root / name, PACKAGE / name)
                files += 1
        return self.say('OK', f'Program and packages: {files} files, {size / 1e6:.0f} MB')

    def copy_python(self, version):
        home = Path(sys.base_prefix)
        if not (home / 'Lib' / 'os.py').is_file() or not any((home / name).is_file() for name in ('python.exe', 'python')):
            return self.say('FAILED', f'The Python of this computer cannot be copied ({home}): Lib/os.py is missing')
        files, size = self.copy_tree(home, PACKAGE / 'python', runtime_wanted)
        (PACKAGE / rt.MARKER).write_text(json.dumps(marker(version), indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        return self.say('OK', f'Own Python {marker(version)["python"]} from {home}: {files} files, {size / 1e6:.0f} MB')

    def copy_labrecorder(self):
        recorder = labrecorder_folder(self.root)
        if recorder is None:
            self.say('NOTE', 'LabRecorder is not included: scripts\\build_installer.bat labrecorder downloads it once '
                                f'({LABRECORDER["file"]}, MIT licence). Or unpack it yourself to tools\\LabRecorder')
            return
        goal = PACKAGE / 'tools' / 'LabRecorder'
        shutil.copytree(recorder, goal, dirs_exist_ok=True)
        size = sum(path.stat().st_size for path in goal.rglob('*') if path.is_file())
        self.say('OK', f'LabRecorder from {recorder}: {size / 1e6:.0f} MB (a tick in the setup, ticked)')

    def package_is_whole(self):
        needed = (*NEEDED_FILES, *DOCS, *ROOT_FILES, *(f'scripts/{name}' for name in SCRIPTS))
        missing = [name for name in needed if not (PACKAGE / name).is_file()]
        if missing:
            return self.say('FAILED', 'The package misses: ' + ', '.join(missing))
        leaked = data_in_package(PACKAGE)
        if leaked:
            return self.say('FAILED', 'The package holds data of this computer: ' + ', '.join(leaked[:8]))
        return True

    def tell_runtime_needs(self):
        needs = runtime_needs(PACKAGE)
        for name, users in sorted(needs.items()):
            self.say('NOTE', f'{name} (Microsoft Visual C++ runtime) is not part of the package; loaded by '
                                f'{", ".join(users[:3])}{" ..." if len(users) > 3 else ""}. Present on almost every '
                                'Windows. If a computer misses it: docs/INSTALLATION.md, "When something does not work"')
        if not needs:
            self.say('OK', 'Runtime libraries (Microsoft Visual C++): the package brings everything it loads')

    def clean_env(self, data):
        system = os.environ.get('SystemRoot') or r'C:\Windows'
        keep = ('SystemRoot', 'SystemDrive', 'windir', 'COMSPEC', 'TEMP', 'TMP', 'USERPROFILE', 'LOCALAPPDATA', 'APPDATA',
                'PROGRAMDATA', 'ProgramFiles', 'ProgramFiles(x86)', 'HOMEDRIVE', 'HOMEPATH', 'USERNAME', 'PATHEXT',
                'NUMBER_OF_PROCESSORS', 'PROCESSOR_ARCHITECTURE', 'HOME', 'LANG')
        env = {name: os.environ[name] for name in keep if name in os.environ}
        env['PATH'] = os.pathsep.join([str(Path(system) / 'System32'), system]) if rt.WINDOWS else os.environ.get('PATH', '')
        env.update(PYTHONIOENCODING='utf-8', PYTHONUTF8='1', EEG_DATA_DIR=str(data))
        return env

    def probe_copy(self, folder, label, window=False):
        folder = Path(folder)
        python = folder / 'python' / ('python.exe' if rt.WINDOWS else 'python')
        scratch = Path(tempfile.mkdtemp(prefix='eeg-probe-'))
        data = scratch / 'EEG Framework Äöü' / 'Daten'
        env = self.clean_env(data)
        try:
            for part, name, modules in (('backend', 'the backend', 'django, numpy, waitress'),
                                        ('engine', 'the engine', 'fastapi, uvicorn')):
                code, text = self.run([folder / part / 'venv' / ('Scripts' if rt.WINDOWS else 'bin') / python.name, '-c',
                                       f'import sys, json, {modules}; print(json.dumps([sys.base_prefix, sys.path]))'],
                                      folder, env, 120)
                base, foreign = own_python(text, folder)
                if code != 0 or not installed_app.same_folder(base, folder / 'python'):
                    self.say('FAILED', f'{label}: {name} does not run with its own Python ({base or "no start"})')
                    self.tail(text)
                    return False
                if foreign:
                    return self.say('FAILED', f'{label}: {name} loads modules from outside the package: {", ".join(foreign[:4])}')
            self.say('OK', f'{label}: backend and engine run with their own Python and load nothing from outside')
            code, text = self.run([python, folder / 'tools' / 'launch.py', 'probe'], folder, env, 900,
                                  log=f'start_probe_{label.split()[0].lower()}.log')
            if code != 0:
                self.say('FAILED', f'{label}: start probe not passed')
                self.tail(text, 25)
                return False
            self.say('OK', f'{label}: start probe passed (server with app, engine; all ports free afterwards)')
            if not (data / 'db.sqlite3').is_file():
                return self.say('FAILED', f'{label}: the database is not in the data folder ({data})')
            inside = [name for name in ('backend/db.sqlite3', 'backend/.secret_key', 'backend/logs', 'media', 'backups',
                                        'logs', 'outbox', 'lsl_recordings', 'python-paket', 'engine/logs',
                                        'engine/lsl_settings.json')
                      if (folder / name).exists()]
            if inside:
                return self.say('FAILED', f'{label}: the program folder now holds data: {", ".join(inside)}')
            self.say('OK', f'{label}: database, keys and logs are in the data folder, not in the program')
            if not window and not (self.help_probe(folder, python, scratch, env, label)
                                   and self.version_probe(folder, python, data, env, label)):
                return False
            if window:
                starter = python.with_name('pythonw.exe') if rt.WINDOWS else python
                code, text = self.run([starter, *SHORTCUT_OPTIONS, folder / 'tools' / 'app_window.py', 'probe'], folder, env, 900,
                                      log=f'window_probe_{label.split()[0].lower()}.log')
                if code != 0:
                    self.say('FAILED', f'{label}: window probe not passed (code {code})')
                    self.tail(text, 25)
                    return False
                self.say('OK', f'{label}: window probe passed, started like from the start menu (own window, app '
                               'loaded, closing it stops everything)')
            return True
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    def help_probe(self, folder, python, scratch, env, label):
        target = scratch / 'Help Package'
        code, text = self.run([python, *SHORTCUT_OPTIONS, folder / 'tools' / 'support_package.py', 'quiet', f'to={target}'],
                              folder, env, 300, log='help_package.log')
        found = sorted(target.glob('EEG-Framework-Help-Package_*.zip')) if target.is_dir() else []
        if code != 0 or not found:
            self.say('FAILED', f'{label}: the help package was not written (code {code})')
            self.tail(text)
            return False
        with zipfile.ZipFile(found[-1]) as archive:
            members = {name: archive.read(name) for name in archive.namelist()}
        database = members.get('database.txt', b'').decode('utf-8', errors='replace')
        packages = members.get('packages_backend.txt', b'').decode('utf-8', errors='replace')
        if 'Migrations:' not in database or 'Rows per table' not in database or 'django==' not in packages.lower():
            self.say('FAILED', f'{label}: the help package misses the state of the database or the list of the Python packages')
            self.tail(database or text)
            return False
        key = (Path(env['EEG_DATA_DIR']) / '.secret_key').read_text(encoding='utf-8', errors='replace').strip()
        leaked = [name for name, content in members.items()
                  if b'SQLite format 3' in content or (key and key.encode() in content) or not support_package.allowed(name)]
        if leaked:
            return self.say('FAILED', f'{label}: the help package holds data or the key: {", ".join(leaked)}')
        return self.say('OK', f'{label}: help package written ({len(members)} text files, state of the database in '
                              'numbers), without database and without key')

    def version_probe(self, folder, python, data, env, label):
        version, start = installed_app.program_version(folder), [python, folder / 'tools' / 'launch.py', 'probe']
        if not version or installed_app.data_version(data) != version:
            return self.say('FAILED', f'{label}: the data folder does not note the version of the program '
                                      f'({installed_app.VERSION_NOTE}: "{installed_app.data_version(data)}" '
                                      f'instead of "{version}")')
        installed_app.write_data_version(data, '0.0.1')
        code, text = self.run(start, folder, env, 900, log='start_probe_update.log')
        backups = sorted((data / 'backups').glob('eeg_backup_before_update_from_0.0.1_*.zip'))
        if code != 0 or not backups or installed_app.data_version(data) != version:
            self.say('FAILED', f'{label}: data of an older version: ' + (
                'the start failed' if code != 0 else
                'there is no backup before the update' if not backups else 'the new version was not noted'))
            self.tail(text, 20)
            return False
        with zipfile.ZipFile(backups[-1]) as archive:
            inside = archive.namelist()
        if not any(name.endswith('db.sqlite3') for name in inside):
            return self.say('FAILED', f'{label}: the backup before the update holds no database ({", ".join(inside[:5])})')
        self.say('OK', f'{label}: data of an older version: first the backup of the database ({backups[-1].name}), '
                       'then the start; the new version is noted')
        installed_app.write_data_version(data, '99.0.0')
        before = installed_app.sha256_of(data / 'db.sqlite3')
        code, text = self.run(start, folder, env, 300, log='start_probe_older_program.log')
        after = installed_app.sha256_of(data / 'db.sqlite3')
        if code == 0 or '99.0.0' not in text or before != after or installed_app.data_version(data) != '99.0.0':
            self.say('FAILED', f'{label}: an older program starts on data of a newer version'
                               + (' and changed the database' if before != after else ''))
            self.tail(text, 20)
            return False
        return self.say('OK', f'{label}: a program that is older than its data does not start and changes nothing')

    def compiler(self):
        places = [os.environ.get('EEG_ISCC', ''), TOOLBOX / 'innosetup' / 'ISCC.exe']
        for base in (os.environ.get('LOCALAPPDATA', ''), os.environ.get('ProgramFiles(x86)', ''),
                     os.environ.get('ProgramFiles', '')):
            if base:
                places += [Path(base) / 'Programs' / f'Inno Setup {n}' / 'ISCC.exe' for n in (7, 6)]
                places += [Path(base) / f'Inno Setup {n}' / 'ISCC.exe' for n in (7, 6)]
        return next((Path(place) for place in places if place and Path(place).is_file()), None)

    def download(self, wanted):
        TOOLBOX.mkdir(parents=True, exist_ok=True)
        target = TOOLBOX / wanted['file']
        self.out(f'            Downloading {wanted["file"]} from {wanted["url"]} ...')
        try:
            request = urllib.request.Request(wanted['url'], headers={'User-Agent': 'eeg-framework-installer-build'})
            with urllib.request.urlopen(request, timeout=120) as response, open(target, 'wb') as file:
                shutil.copyfileobj(response, file)
        except (OSError, ValueError) as exc:
            self.say('FAILED', f'The download did not work: {exc}')
            return None
        size, digest = target.stat().st_size / 1e6, installed_app.sha256_of(target)
        low, high = wanted['megabytes']
        if digest != wanted['sha256'] or not low <= size <= high:
            target.unlink(missing_ok=True)
            self.say('FAILED', f'The downloaded file is not the expected one (checksum {digest[:16]}…, {size:.1f} MB). '
                               'It was deleted and not used')
            return None
        self.say('OK', f'{wanted["file"]} downloaded: {size:.1f} MB, the checksum is right')
        return target

    def fetch_tool(self):
        if self.compiler():
            return self.say('OK', f'Inno Setup is already there: {self.compiler()}')
        if not rt.WINDOWS:
            return self.say('FAILED', 'Inno Setup exists for Windows only')
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        target = self.download(INNO)
        if target is None:
            return False
        code, text = self.run(['powershell', '-NoProfile', '-NonInteractive', '-Command',
                               "$s = Get-AuthenticodeSignature -LiteralPath $env:EEG_SIGNED_FILE; "
                               "Write-Output ($s.Status.ToString() + '|' + $s.SignerCertificate.Subject)"],
                              env={**os.environ, 'EEG_SIGNED_FILE': str(target)}, timeout=120)
        signature = text.strip().splitlines()[-1] if text.strip() else ''
        if code != 0 or not signature.startswith('Valid|') or INNO['signer'].lower() not in signature.lower():
            target.unlink(missing_ok=True)
            return self.say('FAILED', f'The signature of the file is not valid ({signature or "no answer"}). '
                                      'It was deleted and not run')
        self.say('OK', f'Valid signature: {signature.split("|", 1)[1][:70]}')
        goal = TOOLBOX / 'innosetup'
        code, text = self.run([target, '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/CURRENTUSER', '/PORTABLE=1',
                               '/NOICONS', f'/DIR={goal}', f'/LOG={REPORT_DIR / "innosetup_unpack.log"}'], timeout=600)
        if code != 0 or not (goal / 'ISCC.exe').is_file():
            self.say('FAILED', f'Inno Setup could not be unpacked to {goal} (code {code})')
            self.tail(text)
            return False
        if (goal / 'unins000.exe').is_file():
            return self.say('NOTE', f'Inno Setup {INNO["version"]} is installed to {goal} (with an entry in the '
                                     'list of the Windows apps; it can be removed there)')
        return self.say(
            'OK', f'Inno Setup {INNO["version"]} is in {goal} (only there: nothing in the start menu, no entry in Windows)'
        )

    def fetch_labrecorder(self):
        found = labrecorder_folder(self.root)
        if found:
            return self.say('OK', f'LabRecorder is already there: {found}')
        target = self.download(LABRECORDER)
        if target is None:
            return False
        goal = TOOLBOX / f"LabRecorder-{LABRECORDER['version']}"
        shutil.rmtree(goal, ignore_errors=True)
        try:
            count = safe_unzip(target, goal)
        except (OSError, ValueError, zipfile.BadZipFile) as exc:
            shutil.rmtree(goal, ignore_errors=True)
            return self.say('FAILED', f'LabRecorder could not be unpacked: {exc}')
        target.unlink(missing_ok=True)
        if labrecorder_folder(self.root) is None:
            return self.say('FAILED', f'The archive misses {LABRECORDER_EXE}')
        return self.say(
            'OK', f'LabRecorder {LABRECORDER["version"]} is in {goal} ({count} files). The next build takes it along'
        )

    def copy_to_root(self, setup):
        goal = self.root / ROOT_INSTALLER
        try:
            shutil.copy2(setup, goal)
        except OSError as exc:
            return self.say('NOTE', f'{ROOT_INSTALLER} could not be put into the project folder ({exc}): '
                                    f'the file is in {setup}')
        return self.say('OK', f'{ROOT_INSTALLER} is in the project folder: {goal}')

    def write_guides(self, folders):
        script = rt.FRONTEND / 'scripts' / 'guide-files.mjs'
        if not rt.NODE or not script.is_file():
            return self.say('NOTE', 'The guide “First installation” was not put next to the setup (Node.js is missing): '
                                    'it is in the app under ? -> Short guides')
        scratch = Path(tempfile.mkdtemp(prefix='eeg-guide-'))
        try:
            code, text = self.run([rt.NODE, script, GUIDE_ID, scratch, read_version(self.root), *ROOT_GUIDES], rt.FRONTEND,
                                  rt.child_env(), 120, log='guide.log')
            made = [scratch / name for name in ROOT_GUIDES]
            problem = guide_problem(made) if code == 0 else f'code {code}'
            if problem:
                self.say('NOTE', f'The guide “First installation” could not be made as a file ({problem}): '
                                 'it is in the app under ? -> Short guides')
                self.tail(text, 5)
                return True
            for folder in folders:
                try:
                    Path(folder).mkdir(parents=True, exist_ok=True)
                    for file in made:
                        shutil.copy2(file, Path(folder) / file.name)
                except OSError as exc:
                    self.say('NOTE', f'The guide could not be put into {folder} ({exc})')
            return self.say('OK', f'The guide “First installation” is next to the setup: {" and ".join(ROOT_GUIDES)} '
                                  '(German and English, one file each to pass on and to print)')
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    def inno(self, script, defines, target, log):
        compiler = self.compiler()
        if compiler is None:
            self.say('FAILED', 'Inno Setup is missing: scripts\\build_installer.bat tool downloads it once (13.7 MB)')
            return None
        target.unlink(missing_ok=True)
        started = time.time()
        code, text = self.run([compiler, '/Qp', *defines, script], self.root, timeout=3600, log=log)
        if code != 0 or not target.is_file():
            self.say('FAILED', f'Inno Setup could not build {target.name} (code {code})')
            self.tail(text, 25)
            return None
        self.say('OK', f'{target.name}: {target.stat().st_size / 1e6:.1f} MB in {time.time() - started:.0f} s -> {target}')
        return target

    def compile(self, probe=False):
        version = read_version(self.root)
        SETUP_DIR.mkdir(parents=True, exist_ok=True)
        name = f'{SETUP_NAME}-Trial' if probe else f'{SETUP_NAME}-{version}'
        defines = [f'/DAppVersion={version}', f'/DSourceDir={PACKAGE}', f'/DOutputDir={SETUP_DIR}', f'/DOutputName={name}',
                   *(['/DTrial=1'] if probe else [])]
        return self.inno(SCRIPT, defines, SETUP_DIR / f'{name}.exe', f'inno_{"probe" if probe else "setup"}.log')

    def zip_package(self, target):
        files = sorted(path for path in PACKAGE.rglob('*') if path.is_file())
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for path in files:
                archive.write(path, path.relative_to(PACKAGE).as_posix())
        return installed_app.sha256_of(target), target.stat().st_size

    def release(self, setup):
        version = read_version(self.root)
        shutil.rmtree(RELEASE_DIR, ignore_errors=True)
        RELEASE_DIR.mkdir(parents=True)
        archive = RELEASE_DIR / PACKAGE_ZIP
        digest, size = self.zip_package(archive)
        (RELEASE_DIR / f'{PACKAGE_ZIP}.sha256').write_text(f'{digest}  {PACKAGE_ZIP}\n', encoding='utf-8')
        self.say('OK', f'{PACKAGE_ZIP}: {size / 1e6:.0f} MB, SHA-256 {digest[:16]}…')
        shutil.copy2(setup, RELEASE_DIR / f'{OFFLINE_INSTALLER}.exe')
        self.say('OK', f'{OFFLINE_INSTALLER}.exe (the setup with everything, for computers without internet)')
        page = f'https://github.com/{REPO}'
        web = self.inno(WEB_SCRIPT, [f'/DAppVersion={version}', f'/DOutputDir={RELEASE_DIR}', f'/DOutputName={WEB_INSTALLER}',
                                     f'/DPackageUrl={page}/releases/download/v{version}/{PACKAGE_ZIP}',
                                     f'/DPackageSha256={digest}', f'/DPackageMegabytes={max(1, round(size / 1e6))}',
                                     f'/DOfflineUrl={page}/releases/latest',
                                     *(['/DWithLabRecorder=1'] if (PACKAGE / 'tools' / 'LabRecorder').is_dir() else [])],
                        RELEASE_DIR / f'{WEB_INSTALLER}.exe', 'inno_web.log')
        dev = self.inno(DEV_SCRIPT, [f'/DAppVersion={version}', f'/DOutputDir={RELEASE_DIR}', f'/DOutputName={DEV_INSTALLER}',
                                     f'/DRepoUrl={page}.git'], RELEASE_DIR / f'{DEV_INSTALLER}.exe', 'inno_dev.log')
        if not (web and dev):
            return False
        self.write_guides([RELEASE_DIR])
        lines = []
        for path in sorted(RELEASE_DIR.iterdir()):
            if path.is_file() and path.name != SUMS and not path.name.endswith('.sha256'):
                lines.append(f'{installed_app.sha256_of(path)}  {path.name}')
        (RELEASE_DIR / SUMS).write_text('\n'.join(lines) + '\n', encoding='utf-8')
        return self.say('OK', f'Release {version} is in {RELEASE_DIR}: upload it under the tag v{version} '
                              f'({page}/releases). The setup file that downloads fetches exactly this zip')

    def installation_probe(self, setup):
        if PROBE_DIR.exists():
            shutil.rmtree(PROBE_DIR, ignore_errors=True)
        log = REPORT_DIR / 'installation.log'
        code, text = self.run([setup, '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/CURRENTUSER', '/NOICONS', '/LANG=en',
                               f'/DIR={PROBE_DIR}', f'/LOG={log}'], timeout=1800)
        needed = ('installation.json', 'python/python.exe', 'backend/manage.py', 'frontend/dist/index.html', 'unins000.exe')
        missing = [name for name in needed if not (PROBE_DIR / name).is_file()]
        if code != 0 or missing:
            self.say(
                'FAILED', f'The installation without questions did not work (code {code}; missing: {", ".join(missing) or "-"})'
            )
            self.out(f'            Log: {log}')
            return False
        self.say('OK', f'Setup installed without questions and without administrator rights to {PROBE_DIR}')
        home = installed_app.read_config(PROBE_DIR / 'backend' / 'venv' / 'pyvenv.cfg').get('home', '')
        if not installed_app.same_folder(home, PROBE_DIR / 'python'):
            return self.say('FAILED', f'After the installation backend/venv does not point to the own Python ({home})')
        self.say('OK', 'The installation set the packages to its own Python')
        chosen = installed_app.language(PROBE_DIR, {})
        if chosen != 'en':
            return self.say('FAILED', f'The setup ran in English, but the installation notes '
                                      f'"{chosen or "nothing"}" ({installed_app.LANGUAGE_FILE})')
        self.say('OK', 'The language chosen in the setup (here English) is noted in the installation')
        code, text = self.run([PROBE_DIR / 'python' / 'python.exe', '-c',
                               'import sys; sys.path.insert(0, "tools"); import run_tests as rt; print(rt.data_dir({}))'],
                              PROBE_DIR, self.clean_env('x') | {'EEG_DATA_DIR': ''}, 60)
        default = text.strip().splitlines()[-1] if text.strip() else ''
        expected = os.path.expandvars(DATA_DIR)
        if code != 0 or not installed_app.same_folder(default, expected):
            return self.say('FAILED', f'The data folder of the installation would be "{default}" instead of "{expected}"')
        self.say('OK', f'Data folder of an installation: {expected} (not used in the trial)')
        good = self.probe_copy(PROBE_DIR, 'Installation', window=True)
        good = self.language_probe() and good
        good = self.update_probe(setup) and good
        good = self.uninstall_probe() and good
        good = self.foreign_folder_probe(setup) and good
        shutil.rmtree(PROBE_DIR, ignore_errors=True)
        return good

    def foreign_folder_probe(self, setup):
        own_file = PROBE_DIR / 'docs' / 'thesis.txt'
        own_file.parent.mkdir(parents=True, exist_ok=True)
        own_file.write_text('does not belong to the EEG Framework', encoding='utf-8')
        code, _text = self.run([setup, '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/CURRENTUSER', '/NOICONS',
                                f'/DIR={PROBE_DIR}'], timeout=900)
        if code == 0 or not own_file.is_file():
            return self.say('FAILED', f'The setup accepted a folder with foreign files (code {code})')
        return self.say('OK', 'A folder with foreign files is refused and stays as it is')

    def uninstall_probe(self):
        code, _text = self.run([PROBE_DIR / 'unins000.exe', '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART'], timeout=900)
        for _ in range(60):
            if not PROBE_DIR.exists():
                break
            time.sleep(0.5)
        files = [path for path in PROBE_DIR.rglob('*') if path.is_file()] if PROBE_DIR.exists() else []
        left = [path.relative_to(PROBE_DIR).as_posix() for path in files[:6]]
        if code != 0 or left:
            rest = ', '.join(left) or PROBE_DIR
            return self.say('FAILED', f'The uninstallation left something behind (code {code}): {rest}')
        return self.say('OK', 'Uninstallation without questions: the program folder is removed completely')

    def language_probe(self):
        try:
            text = (REPORT_DIR / 'start_probe_installation.log').read_text(encoding='utf-8')
        except OSError:
            text = ''
        missing = [line for line in ('Start probe passed.', 'Language of the installation (en): the login page starts in it')
                   if line not in text]
        if missing:
            return self.say('FAILED', 'The copy installed in English does not speak English. Missing: '
                                      + ' | '.join(missing) + ' (start_probe_installation.log)')
        return self.say('OK', 'Installed in English: the window of the start speaks English, and the login page '
                              'starts in English')

    def update_probe(self, setup):
        stale = PROBE_DIR / 'backend' / 'file_of_an_old_version.py'
        stale.write_text('# belongs to an older version and has to vanish with an update\n', encoding='utf-8')
        command = [setup, '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/CURRENTUSER', '/NOICONS', '/LANG=de',
                   f'/DIR={PROBE_DIR}']
        holder = subprocess.Popen(
            [sys.executable, '-c', 'import sys, time; sys.path.insert(0, sys.argv[1]); import installed_app; '
                                   'installed_app.hold_running_mark(); print("holds", flush=True); time.sleep(600)',
             str(ROOT / 'tools')], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, **rt.without_window())
        try:
            holder.stdout.readline()
            code, text = self.run([*command, f'/LOG={REPORT_DIR / "update_refused.log"}'], timeout=300)
        finally:
            holder.kill()
            holder.wait(timeout=10)
        if code == 0 or code == -1 or not stale.is_file():
            what = 'waits forever' if code == -1 else 'replaced the program'
            return self.say(
                'FAILED', f'The setup {what} while the EEG Framework was running (code {code}; mark {installed_app.RUNNING_MARK})'
            )
        self.say('OK', f'While the EEG Framework is running, the setup replaces nothing (it stops, code {code})')
        code, text = self.run([*command, f'/LOG={REPORT_DIR / "update.log"}'], timeout=1800)
        home = installed_app.read_config(PROBE_DIR / 'backend' / 'venv' / 'pyvenv.cfg').get('home', '')
        if code != 0 or stale.exists() or not installed_app.same_folder(home, PROBE_DIR / 'python'):
            return self.say('FAILED', f'Update over the installation (code {code}): '
                                      + ('a file of the old version stayed' if stale.exists() else
                                         f'the packages point to {home or "nothing"}'))
        if installed_app.language(PROBE_DIR, {}) != 'de':
            return self.say('FAILED', 'The update ran in German, but the installation does not note the language')
        code, text = self.run([PROBE_DIR / 'backend' / 'venv' / 'Scripts' / 'python.exe', '-c', 'import django, waitress'],
                              PROBE_DIR, self.clean_env('x'), 120)
        if code != 0:
            self.say('FAILED', 'After the update the backend of the installation does not start any more')
            self.tail(text)
            return False
        return self.say('OK', 'Update: a setup over the installation replaces the program completely. Files of the '
                              'old version are removed, the packages find their Python, the newly chosen language applies')

    def report(self, title):
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        text = '\n'.join([f' {title}   ({datetime.now():%Y-%m-%d %H:%M})', ' ' + '=' * 70, *self.lines, '',
                          ' NOT fine, see above.' if self.failed else ' Everything is fine.', ''])
        (REPORT_DIR / 'report.txt').write_text(text, encoding='utf-8')


def make_setup(build, out, with_probe, release):
    if with_probe:
        trial = build.compile(probe=True)
        if not trial:
            return
        good = build.installation_probe(trial)
        trial.unlink(missing_ok=True)
        if not good:
            return
    setup = build.compile()
    if not setup:
        return
    build.copy_to_root(setup)
    build.write_guides([setup.parent, build.root])
    if release:
        build.release(setup)
    out('')
    out(f' Done: {build.root / ROOT_INSTALLER}')
    out(' Pass this one file on. A double-click installs the EEG Framework.')
    out(f' The guide next to it goes with it: {ROOT_GUIDES[1]} (German: {ROOT_GUIDES[0]}).')


def main(argv, out=print):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    words = [word.lower().lstrip('-') for word in argv]
    build = Build(out)
    out('\n EEG Framework - build the setup program\n ' + '=' * 70)
    if 'tool' in words:
        build.fetch_tool()
        build.report('Fetch Inno Setup')
        return 1 if build.failed else 0
    if 'labrecorder' in words:
        build.fetch_labrecorder()
        build.report('Fetch LabRecorder')
        return 1 if build.failed else 0
    import launch
    busy = [str(part.port) for part in launch.services('installed') if launch.port_open(part.port)]
    if busy:
        build.say('FAILED', f'Port {", ".join(busy)} is in use. Is the EEG Framework running? The probes start it '
                            'themselves: please close it first.')
    good = not busy and build.build_web_app() and build.fill_package() and build.probe_copy(PACKAGE, 'Package')
    if good and 'package' not in words:
        make_setup(build, out, with_probe='no-probe' not in words, release='release' in words)
    build.report('Build the setup program')
    out('')
    out(' Everything is fine.' if not build.failed else ' NOT fine, see above.')
    return 1 if build.failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
