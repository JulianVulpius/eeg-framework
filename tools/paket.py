import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = ('backend', 'engine')
RUNNING_MARK = 'EEGFrameworkLaeuft'
LANGUAGES = ('de', 'en')
LANGUAGE_FILE = 'sprache.ini'
VERSION_NOTE = 'version.json'
SERVER_NOTE = 'server.json'
SERVER_ORDER = 'server_pending.json'
_held = []


def language(root=ROOT, env=None):
    env = os.environ if env is None else env
    wanted = str(env.get('EEG_LANGUAGE') or '').strip().lower()
    if wanted in LANGUAGES:
        return wanted
    try:
        text = (Path(root) / LANGUAGE_FILE).read_bytes().decode('utf-8', errors='replace').replace('\0', '')
    except OSError:
        return ''
    for line in text.splitlines():
        name, _, value = line.partition('=')
        if name.strip().lstrip('\ufeff').lower() == 'sprache' and value.strip().lower() in LANGUAGES:
            return value.strip().lower()
    return ''


def german(env=None, root=ROOT):
    env = os.environ if env is None else env
    chosen = language(root=root, env=env)
    if chosen:
        return chosen == 'de'
    if os.name == 'nt':
        try:
            import ctypes
            return ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3ff == 0x07
        except Exception:
            pass
    return (env.get('LC_ALL') or env.get('LC_MESSAGES') or env.get('LANG') or 'de').lower().startswith('de')


def tr(de, en, env=None):
    return de if german(env) else en


def program_version(root=ROOT):
    try:
        return (Path(root) / 'VERSION').read_text(encoding='utf-8').strip()
    except OSError:
        return ''


def version_key(text):
    parts = str(text or '').strip().split('.')
    if not 1 <= len(parts) <= 4 or not all(part.isdigit() for part in parts):
        return None
    return tuple(int(part) for part in parts) + (0,) * (4 - len(parts))


def data_version(folder):
    try:
        note = json.loads((Path(folder) / VERSION_NOTE).read_text(encoding='utf-8'))
        return str(note.get('version') or '').strip()
    except (OSError, ValueError, AttributeError):
        return ''


def write_data_version(folder, version, now=None):
    try:
        Path(folder).mkdir(parents=True, exist_ok=True)
        note = {'version': version, 'noted': (now or datetime.now()).strftime('%Y-%m-%d %H:%M')}
        (Path(folder) / VERSION_NOTE).write_text(json.dumps(note, indent=2) + '\n', encoding='utf-8')
        return True
    except OSError:
        return False


def server_folder(folder=None, root=ROOT):
    return Path(folder) if folder is not None else Path(root) / 'backend'


def server_active(folder=None, env=None, root=ROOT):
    env = os.environ if env is None else env
    if str(env.get('EEG_DB_PATH') or '').strip():
        return False
    if str(env.get('EEG_DB_HOST') or '').strip():
        return True
    try:
        note = json.loads((server_folder(folder, root) / SERVER_NOTE).read_text(encoding='utf-8'))
        return bool(note.get('enabled') and str(note.get('host') or '').strip())
    except (OSError, ValueError, AttributeError):
        return False


def server_ordered(folder=None, root=ROOT):
    return (server_folder(folder, root) / SERVER_ORDER).is_file()


def version_state(program, noted, has_database):
    if not has_database:
        return 'neu'
    mine, theirs = version_key(program), version_key(noted)
    if mine is None:
        return 'gleich'
    if theirs is None:
        return 'update'
    if mine == theirs:
        return 'gleich'
    return 'update' if mine > theirs else 'aelter'


def older_program_lines(program, noted):
    german = [f'Diese Daten wurden zuletzt mit Version {noted} benutzt. Installiert ist die ältere Version {program}.',
              'Ein älteres Programm könnte die Daten beschädigen. Deshalb startet es nicht.',
              f'Bitte Version {noted} (oder neuer) installieren. An den Daten wurde nichts verändert.']
    english = [f'This data was last used by version {noted}; the installed program is the older version {program}.',
               'An older program could damage the data. That is why it does not start.',
               f'Please install version {noted} or newer. Nothing was changed.']
    return english + german if language() == 'en' else german + english


def python_dir(root=ROOT):
    return Path(root) / 'python'


def venv_config(root, part, version=''):
    home = python_dir(root)
    lines = [f'home = {home}', 'include-system-site-packages = false']
    if version:
        lines.append(f'version = {version}')
    lines += [f'executable = {home / "python.exe"}', f'command = {home / "python.exe"} -m venv {Path(root) / part / "venv"}']
    return '\n'.join(lines) + '\n'


def read_config(path):
    try:
        text = Path(path).read_text(encoding='utf-8-sig')
    except (OSError, UnicodeDecodeError):
        return {}
    pairs = (line.split('=', 1) for line in text.splitlines() if '=' in line)
    return {key.strip().lower(): value.strip() for key, value in pairs}


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as file:
        for block in iter(lambda: file.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def same_folder(one, other):
    return os.path.normcase(os.path.normpath(str(one))) == os.path.normcase(os.path.normpath(str(other)))


def repair(root=ROOT):
    root = Path(root)
    if not python_dir(root).is_dir():
        return []
    changed = []
    for part in PARTS:
        path = root / part / 'venv' / 'pyvenv.cfg'
        if not path.parent.is_dir():
            continue
        old = read_config(path)
        if old.get('home') and same_folder(old['home'], python_dir(root)):
            continue
        path.write_text(venv_config(root, part, old.get('version', '')), encoding='utf-8')
        changed.append(path)
    return changed


def hold_running_mark():
    if os.name != 'nt' or _held:
        return
    try:
        import ctypes
        handle = ctypes.windll.kernel32.CreateMutexW(None, False, RUNNING_MARK)
        if handle:
            _held.append(handle)
    except Exception:
        pass


def main():
    changed = repair()
    for path in changed:
        print(f'angepasst: {path}')
    if not changed:
        print('nichts anzupassen')
    return 0


if __name__ == '__main__':
    sys.exit(main())
