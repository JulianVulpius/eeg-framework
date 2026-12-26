import hashlib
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

import hilfepaket
import paket
import run_tests as rt

ROOT = rt.ROOT
BUILD = ROOT / 'build'
PACKAGE = BUILD / 'paket'
TOOLBOX = BUILD / 'werkzeug'
SETUP_DIR = BUILD / 'setup'
PROBE_DIR = BUILD / 'Probe Installation Prüfstand'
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
GUIDE_ID = 'erste-installation'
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


TOOLS = ('starten.py', 'starten.bat', 'fenster.py', 'fenster.bat', 'startseite.html', 'run_tests.py', 'paket.py',
         'hilfepaket.py', 'hilfepaket.bat')
ROOT_FILES = ('backup.bat', 'restore.bat', 'demo_data.bat', 'VERSION')
DOCS = ('docs/HANDBUCH.md', 'docs/MANUAL.md', 'docs/INSTALLATION.md', 'docs/INSTALLATION.en.md')
NEEDED_FILES = ('backend/manage.py', 'backend/serve.py', 'engine/main.py', 'frontend/dist/index.html', 'tools/fenster.py',
                'tools/symbole/app.ico', 'backend/venv/pyvenv.cfg', 'engine/venv/pyvenv.cfg')
DATA_NAMES = {'db.sqlite3', '.secret_key', '.env', '.coverage', 'lsl_settings.json', 'lsl_api.cfg', 'version.json', 'server.json',
              'server_pending.json', 'server_last.json'}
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
    return (lower in DATA_NAMES or lower.startswith(('db.sqlite3', 'db_before_restore_')) or lower.endswith('.pyc')
            or lower.endswith(('.xdf', '.sqlite3', '.sqlite3-wal', '.sqlite3-shm')))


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
    'tools': lambda parts: (parts[1] in TOOLS if len(parts) == 2 else len(parts) == 3 and parts[1] == 'symbole'),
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
            return f'{Path(file).name} fehlt'
        low = text.lower()
        if not low.startswith('<!doctype html>') or '</html>' not in low or '<h1' not in low:
            return f'{Path(file).name} ist unvollständig'
        if '<script' in low or '<link' in low or '<img' in low or 'src="http' in low:
            return f'{Path(file).name} lädt etwas nach'
    return ''


class Build:
    def __init__(self, out=print, root=ROOT):
        self.out, self.root = out, Path(root)
        self.lines, self.failed = [], False

    def say(self, state, text):
        line = f' [{state}]'.ljust(11) + text
        self.lines.append(line)
        self.out(line)
        if state == 'FEHLER':
            self.failed = True
        return state != 'FEHLER'

    def run(self, command, cwd=None, env=None, timeout=1800, log=None):
        try:
            done = subprocess.run([str(part) for part in command], cwd=cwd, env=env, capture_output=True, timeout=timeout,
                                  stdin=subprocess.DEVNULL, **({'creationflags': 0x08000000} if rt.WINDOWS else {}))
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
        for line in [line for line in text.splitlines() if line.strip()][-count:]:
            self.out(f'            {line}')

    def build_web_app(self):
        if not rt.NODE:
            if (rt.FRONTEND / 'dist' / 'index.html').is_file():
                return self.say('HINWEIS', 'Node.js fehlt. Die vorhandene gebaute Oberfläche wird verwendet (frontend/dist)')
            return self.say(
                'FEHLER', 'Node.js fehlt und die Oberfläche ist nicht gebaut (frontend/dist). Bitte setup.bat ausführen'
            )
        code, text = self.run([rt.NODE, 'scripts/build-if-needed.mjs'], rt.FRONTEND, rt.child_env(), log='oberflaeche.log')
        if code != 0 or not (rt.FRONTEND / 'dist' / 'index.html').is_file():
            self.say('FEHLER', 'Die Oberfläche ließ sich nicht bauen (frontend: npm run build)')
            self.tail(text)
            return False
        return self.say('OK', 'Oberfläche gebaut (frontend/dist)')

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
            return self.say('FEHLER', f'{PACKAGE} lässt sich nicht leeren. Läuft das Paket noch? Bitte beenden.')
        PACKAGE.mkdir(parents=True)
        if not self.copy_program() or not self.copy_python(version):
            return False
        self.copy_labrecorder()
        paket.repair(PACKAGE)
        if not self.package_is_whole():
            return False
        self.tell_runtime_needs()
        return self.say('OK', f'Paket {version} liegt in {PACKAGE}, ohne Datenbank, Medien, Schlüssel und Einstellungen')

    def copy_program(self):
        for part in ('backend', 'engine'):
            if not rt.venv_python(self.root / part).exists():
                return self.say('FEHLER', f'{part}/venv fehlt. Bitte zuerst setup.bat ausführen')
        files = size = 0
        for folder in ('backend', 'engine', 'frontend/dist', 'tools', 'docs'):
            if (self.root / folder).is_dir():
                count, weight = self.copy_tree(self.root / folder, PACKAGE / folder, wanted, prefix=folder + '/')
                files, size = files + count, size + weight
        for name in ROOT_FILES:
            if (self.root / name).is_file():
                shutil.copy2(self.root / name, PACKAGE / name)
                files += 1
        return self.say('OK', f'Programm und Pakete: {files} Dateien, {size / 1e6:.0f} MB')

    def copy_python(self, version):
        home = Path(sys.base_prefix)
        if not (home / 'Lib' / 'os.py').is_file() or not any((home / name).is_file() for name in ('python.exe', 'python')):
            return self.say('FEHLER', f'Das Python dieses Rechners lässt sich nicht kopieren ({home}): Lib/os.py fehlt')
        files, size = self.copy_tree(home, PACKAGE / 'python', runtime_wanted)
        (PACKAGE / rt.MARKER).write_text(json.dumps(marker(version), indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        return self.say('OK', f'Eigenes Python {marker(version)["python"]} aus {home}: {files} Dateien, {size / 1e6:.0f} MB')

    def copy_labrecorder(self):
        recorder = labrecorder_folder(self.root)
        if recorder is None:
            self.say('HINWEIS', 'LabRecorder ist nicht dabei: tools\\installer_bauen.bat labrecorder lädt ihn einmal '
                                f'({LABRECORDER["file"]}, MIT-Lizenz). Oder Sie entpacken ihn selbst nach tools\\LabRecorder')
            return
        goal = PACKAGE / 'tools' / 'LabRecorder'
        shutil.copytree(recorder, goal, dirs_exist_ok=True)
        size = sum(path.stat().st_size for path in goal.rglob('*') if path.is_file())
        self.say('OK', f'LabRecorder aus {recorder}: {size / 1e6:.0f} MB (im Setup ein Haken, angehakt)')

    def package_is_whole(self):
        missing = [name for name in (*NEEDED_FILES, *DOCS) if not (PACKAGE / name).is_file()]
        if missing:
            return self.say('FEHLER', 'Im Paket fehlt: ' + ', '.join(missing))
        leaked = data_in_package(PACKAGE)
        if leaked:
            return self.say('FEHLER', 'Im Paket liegen Daten dieses Rechners: ' + ', '.join(leaked[:8]))
        return True

    def tell_runtime_needs(self):
        needs = runtime_needs(PACKAGE)
        for name, users in sorted(needs.items()):
            self.say('HINWEIS', f'{name} (Microsoft Visual C++ Laufzeit) bringt das Paket nicht mit; geladen von '
                                f'{", ".join(users[:3])}{" ..." if len(users) > 3 else ""}. Auf fast jedem Windows '
                                'vorhanden. Fehlt sie auf einem Rechner: docs/INSTALLATION.md, "Wenn etwas nicht klappt"')
        if not needs:
            self.say('OK', 'Laufzeitbibliotheken (Microsoft Visual C++): alles, was das Paket lädt, bringt es selbst mit')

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
        data = scratch / 'EEG Framework Prüfung' / 'Daten'
        env = self.clean_env(data)
        try:
            for part, name, modules in (('backend', 'das Backend', 'django, numpy, waitress'),
                                        ('engine', 'die Engine', 'fastapi, uvicorn')):
                code, text = self.run([folder / part / 'venv' / ('Scripts' if rt.WINDOWS else 'bin') / python.name, '-c',
                                       f'import sys, json, {modules}; print(json.dumps([sys.base_prefix, sys.path]))'],
                                      folder, env, 120)
                base, foreign = own_python(text, folder)
                if code != 0 or not paket.same_folder(base, folder / 'python'):
                    self.say('FEHLER', f'{label}: {name} läuft nicht mit dem eigenen Python ({base or "kein Start"})')
                    self.tail(text)
                    return False
                if foreign:
                    return self.say('FEHLER', f'{label}: {name} lädt Module von außerhalb des Pakets: {", ".join(foreign[:4])}')
            self.say('OK', f'{label}: Backend und Engine laufen mit dem eigenen Python und laden nichts von außerhalb')
            code, text = self.run([python, folder / 'tools' / 'starten.py', 'probe'], folder, env, 900,
                                  log=f'startprobe_{label.split()[0].lower()}.log')
            if code != 0:
                self.say('FEHLER', f'{label}: Startprobe nicht bestanden')
                self.tail(text, 25)
                return False
            self.say('OK', f'{label}: Startprobe bestanden (Server mit App, Engine; danach alle Ports frei)')
            if not (data / 'db.sqlite3').is_file():
                return self.say('FEHLER', f'{label}: die Datenbank liegt nicht im Datenordner ({data})')
            inside = [name for name in ('backend/db.sqlite3', 'backend/.secret_key', 'backend/logs', 'media', 'backups',
                                        'logs', 'outbox', 'lsl_recordings', 'python-paket', 'engine/logs',
                                        'engine/lsl_settings.json')
                      if (folder / name).exists()]
            if inside:
                return self.say('FEHLER', f'{label}: im Programmordner liegen jetzt Daten: {", ".join(inside)}')
            self.say('OK', f'{label}: Datenbank, Schlüssel und Protokolle liegen im Datenordner, nicht im Programm')
            if not window and not (self.help_probe(folder, python, scratch, env, label)
                                   and self.version_probe(folder, python, data, env, label)):
                return False
            if window:
                starter = python.with_name('pythonw.exe') if rt.WINDOWS else python
                code, text = self.run([starter, *SHORTCUT_OPTIONS, folder / 'tools' / 'fenster.py', 'probe'], folder, env, 900,
                                      log=f'fensterprobe_{label.split()[0].lower()}.log')
                if code != 0:
                    self.say('FEHLER', f'{label}: Fensterprobe nicht bestanden (Code {code})')
                    self.tail(text, 25)
                    return False
                self.say('OK', f'{label}: Fensterprobe bestanden, gestartet wie vom Startmenü (eigenes Fenster, App '
                               'geladen, Schließen beendet alles)')
            return True
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    def help_probe(self, folder, python, scratch, env, label):
        target = scratch / 'Hilfe Paket'
        code, text = self.run([python, *SHORTCUT_OPTIONS, folder / 'tools' / 'hilfepaket.py', 'still', f'nach={target}'],
                              folder, env, 300, log='hilfepaket.log')
        found = sorted(target.glob('EEG-Framework-Hilfepaket_*.zip')) if target.is_dir() else []
        if code != 0 or not found:
            self.say('FEHLER', f'{label}: das Hilfepaket wurde nicht geschrieben (Code {code})')
            self.tail(text)
            return False
        with zipfile.ZipFile(found[-1]) as archive:
            members = {name: archive.read(name) for name in archive.namelist()}
        database = members.get('datenbank.txt', b'').decode('utf-8', errors='replace')
        packages = members.get('pakete_backend.txt', b'').decode('utf-8', errors='replace')
        if 'Migrationen:' not in database or 'Zeilen je Tabelle' not in database or 'django==' not in packages.lower():
            self.say('FEHLER', f'{label}: dem Hilfepaket fehlt der Zustand der Datenbank oder die Liste der Python-Pakete')
            self.tail(database or text)
            return False
        key = (Path(env['EEG_DATA_DIR']) / '.secret_key').read_text(encoding='utf-8', errors='replace').strip()
        leaked = [name for name, content in members.items()
                  if b'SQLite format 3' in content or (key and key.encode() in content) or not hilfepaket.allowed(name)]
        if leaked:
            return self.say('FEHLER', f'{label}: das Hilfepaket enthält Daten oder den Schlüssel: {", ".join(leaked)}')
        return self.say('OK', f'{label}: Hilfepaket geschrieben ({len(members)} Textdateien, Zustand der Datenbank in '
                              'Zahlen), ohne Datenbank und ohne Schlüssel')

    def version_probe(self, folder, python, data, env, label):
        version, start = paket.program_version(folder), [python, folder / 'tools' / 'starten.py', 'probe']
        if not version or paket.data_version(data) != version:
            return self.say('FEHLER', f'{label}: der Datenordner merkt sich die Version des Programms nicht '
                                      f'({paket.VERSION_NOTE}: "{paket.data_version(data)}" statt "{version}")')
        paket.write_data_version(data, '0.0.1')
        code, text = self.run(start, folder, env, 900, log='startprobe_update.log')
        backups = sorted((data / 'backups').glob('eeg_backup_vor_update_von_0.0.1_*.zip'))
        if code != 0 or not backups or paket.data_version(data) != version:
            self.say('FEHLER', f'{label}: Daten einer älteren Version: ' + (
                'der Start ist gescheitert' if code != 0 else
                'es gibt keine Sicherung vor dem Update' if not backups else 'die neue Version wurde nicht gemerkt'))
            self.tail(text, 20)
            return False
        with zipfile.ZipFile(backups[-1]) as archive:
            inside = archive.namelist()
        if not any(name.endswith('db.sqlite3') for name in inside):
            return self.say('FEHLER', f'{label}: die Sicherung vor dem Update enthält keine Datenbank ({", ".join(inside[:5])})')
        self.say('OK', f'{label}: Daten einer älteren Version: erst die Sicherung der Datenbank ({backups[-1].name}), '
                       'dann der Start; die neue Version ist gemerkt')
        paket.write_data_version(data, '99.0.0')
        before = hashlib.sha256((data / 'db.sqlite3').read_bytes()).hexdigest()
        code, text = self.run(start, folder, env, 300, log='startprobe_aelteres_programm.log')
        after = hashlib.sha256((data / 'db.sqlite3').read_bytes()).hexdigest()
        if code == 0 or '99.0.0' not in text or before != after or paket.data_version(data) != '99.0.0':
            self.say('FEHLER', f'{label}: ein älteres Programm startet auf Daten einer neueren Version'
                               + (' und hat die Datenbank verändert' if before != after else ''))
            self.tail(text, 20)
            return False
        return self.say('OK', f'{label}: ein Programm, das älter ist als seine Daten, startet nicht und ändert nichts')

    def compiler(self):
        places = [os.environ.get('EEG_ISCC', ''), TOOLBOX / 'innosetup' / 'ISCC.exe']
        for base in (os.environ.get('LOCALAPPDATA', ''), os.environ.get('ProgramFiles(x86)', ''),
                     os.environ.get('ProgramFiles', '')):
            if base:
                places += [Path(base) / 'Programs' / f'Inno Setup {n}' / 'ISCC.exe' for n in (7, 6)]
                places += [Path(base) / f'Inno Setup {n}' / 'ISCC.exe' for n in (7, 6)]
        return next((Path(place) for place in places if place and Path(place).is_file()), None)

    def fetch_tool(self):
        if self.compiler():
            return self.say('OK', f'Inno Setup ist schon da: {self.compiler()}')
        if not rt.WINDOWS:
            return self.say('FEHLER', 'Inno Setup gibt es nur für Windows')
        TOOLBOX.mkdir(parents=True, exist_ok=True)
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        target = TOOLBOX / INNO['file']
        self.out(f'            Lade {INNO["file"]} von {INNO["url"]} ...')
        try:
            request = urllib.request.Request(INNO['url'], headers={'User-Agent': 'eeg-framework-installer-build'})
            with urllib.request.urlopen(request, timeout=120) as response, open(target, 'wb') as file:
                shutil.copyfileobj(response, file)
        except (OSError, ValueError) as exc:
            return self.say('FEHLER', f'Download nicht möglich: {exc}')
        size = target.stat().st_size / 1e6
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        low, high = INNO['megabytes']
        if digest != INNO['sha256'] or not low <= size <= high:
            target.unlink(missing_ok=True)
            return self.say('FEHLER', f'Die geladene Datei ist nicht die erwartete (Prüfsumme {digest[:16]}…, {size:.1f} MB). '
                                      'Sie wurde gelöscht und nicht ausgeführt')
        self.say('OK', f'{INNO["file"]} geladen: {size:.1f} MB, Prüfsumme stimmt')
        code, text = self.run(['powershell', '-NoProfile', '-NonInteractive', '-Command',
                               "$s = Get-AuthenticodeSignature -LiteralPath $env:EEG_SIGNED_FILE; "
                               "Write-Output ($s.Status.ToString() + '|' + $s.SignerCertificate.Subject)"],
                              env={**os.environ, 'EEG_SIGNED_FILE': str(target)}, timeout=120)
        signature = text.strip().splitlines()[-1] if text.strip() else ''
        if code != 0 or not signature.startswith('Valid|') or INNO['signer'].lower() not in signature.lower():
            target.unlink(missing_ok=True)
            return self.say('FEHLER', f'Die Signatur der Datei ist nicht gültig ({signature or "keine Antwort"}). '
                                      'Sie wurde gelöscht und nicht ausgeführt')
        self.say('OK', f'Signatur gültig: {signature.split("|", 1)[1][:70]}')
        goal = TOOLBOX / 'innosetup'
        code, text = self.run([target, '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/CURRENTUSER', '/PORTABLE=1',
                               '/NOICONS', f'/DIR={goal}', f'/LOG={REPORT_DIR / "innosetup_entpacken.log"}'], timeout=600)
        if code != 0 or not (goal / 'ISCC.exe').is_file():
            self.say('FEHLER', f'Inno Setup ließ sich nicht nach {goal} entpacken (Code {code})')
            self.tail(text)
            return False
        if (goal / 'unins000.exe').is_file():
            return self.say('HINWEIS', f'Inno Setup {INNO["version"]} ist nach {goal} installiert (mit Eintrag in der '
                                       'Liste der Windows-Apps; dort lässt es sich wieder entfernen)')
        return self.say(
            'OK', f'Inno Setup {INNO["version"]} liegt in {goal} (nur dort: nichts im Startmenü, kein Eintrag in Windows)'
        )

    def fetch_labrecorder(self):
        found = labrecorder_folder(self.root)
        if found:
            return self.say('OK', f'LabRecorder ist schon da: {found}')
        TOOLBOX.mkdir(parents=True, exist_ok=True)
        target = TOOLBOX / LABRECORDER['file']
        self.out(f'            Lade {LABRECORDER["file"]} von {LABRECORDER["url"]} ...')
        try:
            request = urllib.request.Request(LABRECORDER['url'], headers={'User-Agent': 'eeg-framework-installer-build'})
            with urllib.request.urlopen(request, timeout=120) as response, open(target, 'wb') as file:
                shutil.copyfileobj(response, file)
        except (OSError, ValueError) as exc:
            return self.say('FEHLER', f'Download nicht möglich: {exc}')
        size = target.stat().st_size / 1e6
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        low, high = LABRECORDER['megabytes']
        if digest != LABRECORDER['sha256'] or not low <= size <= high:
            target.unlink(missing_ok=True)
            return self.say('FEHLER', f'Die geladene Datei ist nicht die erwartete (Prüfsumme {digest[:16]}…, {size:.1f} MB). '
                                      'Sie wurde gelöscht')
        self.say('OK', f'{LABRECORDER["file"]} geladen: {size:.1f} MB, Prüfsumme stimmt')
        goal = TOOLBOX / f"LabRecorder-{LABRECORDER['version']}"
        shutil.rmtree(goal, ignore_errors=True)
        try:
            count = safe_unzip(target, goal)
        except (OSError, ValueError, zipfile.BadZipFile) as exc:
            shutil.rmtree(goal, ignore_errors=True)
            return self.say('FEHLER', f'LabRecorder ließ sich nicht entpacken: {exc}')
        target.unlink(missing_ok=True)
        if labrecorder_folder(self.root) is None:
            return self.say('FEHLER', f'Im Archiv fehlt {LABRECORDER_EXE}')
        return self.say(
            'OK', f'LabRecorder {LABRECORDER["version"]} liegt in {goal} ({count} Dateien). Der nächste Bau nimmt ihn mit'
        )

    def copy_to_root(self, setup):
        goal = self.root / ROOT_INSTALLER
        try:
            shutil.copy2(setup, goal)
        except OSError as exc:
            return self.say('HINWEIS', f'{ROOT_INSTALLER} ließ sich nicht in den Projektordner legen ({exc}): '
                                       f'die Datei liegt in {setup}')
        return self.say('OK', f'{ROOT_INSTALLER} liegt im Projektordner: {goal}')

    def write_guides(self, folders):
        script = rt.FRONTEND / 'scripts' / 'guide-files.mjs'
        if not rt.NODE or not script.is_file():
            return self.say('HINWEIS', 'Die Anleitung „Erste Installation“ wurde nicht neben das Setup gelegt (Node.js fehlt): '
                                       'sie steht in der App unter ? -> Kurze Anleitungen')
        scratch = Path(tempfile.mkdtemp(prefix='eeg-anleitung-'))
        try:
            code, text = self.run([rt.NODE, script, GUIDE_ID, scratch, read_version(self.root), *ROOT_GUIDES], rt.FRONTEND,
                                  rt.child_env(), 120, log='anleitung.log')
            made = [scratch / name for name in ROOT_GUIDES]
            problem = guide_problem(made) if code == 0 else f'Code {code}'
            if problem:
                self.say('HINWEIS', f'Die Anleitung „Erste Installation“ ließ sich nicht als Datei erzeugen ({problem}): '
                                    'sie steht in der App unter ? -> Kurze Anleitungen')
                self.tail(text, 5)
                return True
            for folder in folders:
                try:
                    Path(folder).mkdir(parents=True, exist_ok=True)
                    for file in made:
                        shutil.copy2(file, Path(folder) / file.name)
                except OSError as exc:
                    self.say('HINWEIS', f'Die Anleitung ließ sich nicht nach {folder} legen ({exc})')
            return self.say('OK', f'Anleitung „Erste Installation“ liegt neben dem Setup: {" und ".join(ROOT_GUIDES)} '
                                  '(Deutsch und Englisch, je eine Datei zum Weitergeben und Drucken)')
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    def inno(self, script, defines, target, log):
        compiler = self.compiler()
        if compiler is None:
            self.say('FEHLER', 'Inno Setup fehlt: tools\\installer_bauen.bat werkzeug lädt es einmal (13,7 MB)')
            return None
        target.unlink(missing_ok=True)
        started = time.time()
        code, text = self.run([compiler, '/Qp', *defines, script], self.root, timeout=3600, log=log)
        if code != 0 or not target.is_file():
            self.say('FEHLER', f'Inno Setup konnte {target.name} nicht bauen (Code {code})')
            self.tail(text, 25)
            return None
        self.say('OK', f'{target.name}: {target.stat().st_size / 1e6:.1f} MB in {time.time() - started:.0f} s -> {target}')
        return target

    def compile(self, probe=False):
        version = read_version(self.root)
        SETUP_DIR.mkdir(parents=True, exist_ok=True)
        name = f'{SETUP_NAME}-Probe' if probe else f'{SETUP_NAME}-{version}'
        defines = [f'/DAppVersion={version}', f'/DSourceDir={PACKAGE}', f'/DOutputDir={SETUP_DIR}', f'/DOutputName={name}',
                   *(['/DProbe=1'] if probe else [])]
        return self.inno(SCRIPT, defines, SETUP_DIR / f'{name}.exe', f'inno_{"probe" if probe else "setup"}.log')

    def zip_package(self, target):
        files = sorted(path for path in PACKAGE.rglob('*') if path.is_file())
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for path in files:
                archive.write(path, path.relative_to(PACKAGE).as_posix())
        sha = hashlib.sha256()
        with open(target, 'rb') as file:
            for block in iter(lambda: file.read(1 << 20), b''):
                sha.update(block)
        return sha.hexdigest(), target.stat().st_size

    def release(self, setup):
        version = read_version(self.root)
        shutil.rmtree(RELEASE_DIR, ignore_errors=True)
        RELEASE_DIR.mkdir(parents=True)
        archive = RELEASE_DIR / PACKAGE_ZIP
        digest, size = self.zip_package(archive)
        (RELEASE_DIR / f'{PACKAGE_ZIP}.sha256').write_text(f'{digest}  {PACKAGE_ZIP}\n', encoding='utf-8')
        self.say('OK', f'{PACKAGE_ZIP}: {size / 1e6:.0f} MB, SHA-256 {digest[:16]}…')
        shutil.copy2(setup, RELEASE_DIR / f'{OFFLINE_INSTALLER}.exe')
        self.say('OK', f'{OFFLINE_INSTALLER}.exe (das Setup mit allem, für Rechner ohne Internet)')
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
                lines.append(f'{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}')
        (RELEASE_DIR / SUMS).write_text('\n'.join(lines) + '\n', encoding='utf-8')
        return self.say('OK', f'Release {version} liegt in {RELEASE_DIR}: hochladen unter dem Tag v{version} '
                              f'({page}/releases). Die Setup-Datei, die herunterlädt, holt sich genau dieses Zip')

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
                'FEHLER', f'Die Installation ohne Rückfragen hat nicht geklappt (Code {code}; fehlt: {", ".join(missing) or "-"})'
            )
            self.out(f'            Protokoll: {log}')
            return False
        self.say('OK', f'Setup ohne Rückfragen und ohne Administratorrechte installiert nach {PROBE_DIR}')
        home = paket.read_config(PROBE_DIR / 'backend' / 'venv' / 'pyvenv.cfg').get('home', '')
        if not paket.same_folder(home, PROBE_DIR / 'python'):
            return self.say('FEHLER', f'Nach der Installation zeigt backend/venv nicht auf das eigene Python ({home})')
        self.say('OK', 'Die Installation hat die Pakete auf ihr eigenes Python eingestellt')
        chosen = paket.language(PROBE_DIR, {})
        if chosen != 'en':
            return self.say('FEHLER', f'Das Setup wurde auf Englisch ausgeführt, die Installation merkt sich aber '
                                      f'"{chosen or "nichts"}" ({paket.LANGUAGE_FILE})')
        self.say('OK', 'Die im Setup gewählte Sprache (hier Englisch) ist bei der Installation vermerkt')
        code, text = self.run([PROBE_DIR / 'python' / 'python.exe', '-c',
                               'import sys; sys.path.insert(0, "tools"); import run_tests as rt; print(rt.data_dir({}))'],
                              PROBE_DIR, self.clean_env('x') | {'EEG_DATA_DIR': ''}, 60)
        default = text.strip().splitlines()[-1] if text.strip() else ''
        expected = os.path.expandvars(DATA_DIR)
        if code != 0 or not paket.same_folder(default, expected):
            return self.say('FEHLER', f'Der Datenordner der Installation wäre "{default}" statt "{expected}"')
        self.say('OK', f'Datenordner einer Installation: {expected} (in der Probe nicht benutzt)')
        good = self.probe_copy(PROBE_DIR, 'Installation', window=True)
        good = self.language_probe() and good
        good = self.update_probe(setup) and good
        good = self.uninstall_probe() and good
        shutil.rmtree(PROBE_DIR, ignore_errors=True)
        return good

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
            return self.say('FEHLER', f'Die Deinstallation hat etwas zurückgelassen (Code {code}): {rest}')
        return self.say('OK', 'Deinstallation ohne Rückfragen: der Programmordner ist vollständig entfernt')

    def language_probe(self):
        try:
            text = (REPORT_DIR / 'startprobe_installation.log').read_text(encoding='utf-8')
        except OSError:
            text = ''
        missing = [line for line in ('Start probe passed.', 'Language of the installation (en): the login page starts in it')
                   if line not in text]
        if missing:
            return self.say('FEHLER', 'Die auf Englisch installierte Fassung meldet sich nicht auf Englisch. Es fehlt: '
                                      + ' | '.join(missing) + ' (startprobe_installation.log)')
        return self.say('OK', 'Auf Englisch installiert: das Fenster des Starts spricht Englisch, und die Anmeldeseite '
                              'beginnt auf Englisch')

    def update_probe(self, setup):
        stale = PROBE_DIR / 'backend' / 'datei_einer_alten_version.py'
        stale.write_text('# gehört zu einer älteren Version und muss bei einem Update verschwinden\n', encoding='utf-8')
        command = [setup, '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/CURRENTUSER', '/NOICONS', '/LANG=de',
                   f'/DIR={PROBE_DIR}']
        holder = subprocess.Popen(
            [sys.executable, '-c', 'import sys, time; sys.path.insert(0, sys.argv[1]); import paket; '
                                   'paket.hold_running_mark(); print("haelt", flush=True); time.sleep(600)',
             str(ROOT / 'tools')], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL,
            **({'creationflags': 0x08000000} if rt.WINDOWS else {}))
        try:
            holder.stdout.readline()
            code, text = self.run([*command, f'/LOG={REPORT_DIR / "update_abgelehnt.log"}'], timeout=300)
        finally:
            holder.kill()
            holder.wait(timeout=10)
        if code == 0 or code == -1 or not stale.is_file():
            what = 'wartet ohne Ende' if code == -1 else 'hat das Programm ersetzt'
            return self.say(
                'FEHLER', f'Das Setup {what}, während das EEG Framework lief (Code {code}; Marke {paket.RUNNING_MARK})'
            )
        self.say('OK', f'Solange das EEG Framework läuft, ersetzt das Setup nichts (es bricht ab, Code {code})')
        code, text = self.run([*command, f'/LOG={REPORT_DIR / "update.log"}'], timeout=1800)
        home = paket.read_config(PROBE_DIR / 'backend' / 'venv' / 'pyvenv.cfg').get('home', '')
        if code != 0 or stale.exists() or not paket.same_folder(home, PROBE_DIR / 'python'):
            return self.say('FEHLER', f'Update über die Installation (Code {code}): '
                                      + ('eine Datei der alten Version ist geblieben' if stale.exists() else
                                         f'die Pakete zeigen auf {home or "nichts"}'))
        if paket.language(PROBE_DIR, {}) != 'de':
            return self.say('FEHLER', 'Das Update lief auf Deutsch, die Installation merkt sich die Sprache aber nicht')
        code, text = self.run([PROBE_DIR / 'backend' / 'venv' / 'Scripts' / 'python.exe', '-c', 'import django, waitress'],
                              PROBE_DIR, self.clean_env('x'), 120)
        if code != 0:
            self.say('FEHLER', 'Nach dem Update startet das Backend der Installation nicht mehr')
            self.tail(text)
            return False
        return self.say('OK', 'Update: ein Setup über die Installation ersetzt das Programm vollständig. Dateien der '
                              'alten Version sind entfernt, die Pakete finden ihr Python, die neu gewählte Sprache gilt')

    def report(self, title):
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        text = '\n'.join([f' {title}   ({datetime.now():%d.%m.%Y %H:%M})', ' ' + '=' * 70, *self.lines, '',
                          ' NICHT in Ordnung, siehe oben.' if self.failed else ' Alles in Ordnung.', ''])
        (REPORT_DIR / 'bericht.txt').write_text(text, encoding='utf-8')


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
    out(f' Fertig: {build.root / ROOT_INSTALLER}')
    out(' Geben Sie diese eine Datei weiter. Ein Doppelklick installiert das EEG Framework.')
    out(f' Dazu passt die Anleitung daneben: {ROOT_GUIDES[0]} (Englisch: {ROOT_GUIDES[1]}).')


def main(argv, out=print):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    words = [word.lower().lstrip('-') for word in argv]
    build = Build(out)
    out('\n EEG Framework - Setup-Programm bauen\n ' + '=' * 70)
    if 'werkzeug' in words:
        build.fetch_tool()
        build.report('Inno Setup holen')
        return 1 if build.failed else 0
    if 'labrecorder' in words:
        build.fetch_labrecorder()
        build.report('LabRecorder holen')
        return 1 if build.failed else 0
    import starten
    busy = [str(part.port) for part in starten.services('paket') if starten.port_open(part.port)]
    if busy:
        build.say('FEHLER', f'Port {", ".join(busy)} ist belegt. Läuft das EEG Framework gerade? Die Proben starten es '
                            'selbst: bitte erst beenden.')
    good = not busy and build.build_web_app() and build.fill_package() and build.probe_copy(PACKAGE, 'Paket')
    if good and 'paket' not in words:
        make_setup(build, out, with_probe='ohne-probe' not in words, release='release' in words)
    build.report('Setup-Programm bauen')
    out('')
    out(' Alles in Ordnung.' if not build.failed else ' NICHT in Ordnung, siehe oben.')
    return 1 if build.failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
