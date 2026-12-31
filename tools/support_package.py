import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import installed_app  # noqa: E402
import run_tests as rt  # noqa: E402

ROOT = rt.ROOT
LOG_LIMIT = 400_000
PORTS = (8000, 8001, 5173)
FORBIDDEN_NAMES = ('.env', '.secret_key', 'db.sqlite3', 'server.json', 'server_pending.json', 'server_last.json')
FORBIDDEN_SUFFIXES = ('.sqlite3', '.sqlite3-wal', '.sqlite3-shm', '.xdf', '.eml', '.zip', '.pem', '.key')
MAIL = re.compile(r'[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
SECRET = re.compile(r'(?i)((?:passwor[dt]|kennwort|secret|token|api[_-]?key|sessionid|csrftoken|authorization)'
                    r'(?:_\w{1,20})?["\']?\s*[=:]\s*)(?:(?:basic|bearer)\s+)?(?:"[^"\n]*"|\'[^\'\n]*\'|\S+)')
ADDRESS_PASSWORD = re.compile(r'(://[^\s/:@]*:)[^\s/@]+(?=@)')
DATABASE_ROW = re.compile(r'(DETAIL:)\s.{0,4000}?\.(?=\s*(?:\n|\Z))', re.S)
LONG_KEY = re.compile(r'[A-Za-z0-9_-]{32,}')
DATE = re.compile(r'\d{4}-\d{2}-\d{2}')

README_GERMAN = """EEG Framework - Hilfepaket
===========================

Dieses Paket hilft der Person, die das EEG Framework betreut, einen Fehler zu finden.
Es enthält nur Textdateien. Bitte sehen Sie einmal hinein, bevor Sie es verschicken.

Was drin ist
  overview.txt     Version, Ordner, Windows, freier Speicher, welche Teile gerade laufen
  database.txt     Zustand der Datenbank und wie viele Einträge jede Tabelle hat (nur Zahlen)
  packages_*.txt   Versionen der mitgelieferten Python-Pakete
  logs/            Protokolle der letzten Starts (jeweils das Ende), letzter Testlauf

Was NICHT drin ist
  die Datenbank, Antworten, Medien, Aufnahmen, Sicherungen, E-Mails aus dem Postausgang,
  Passwörter, der Schlüssel der Installation, die Werte der Einstellungen (.env).

Was drin sein KANN
  Protokolle nennen, was getan wurde. Darin können Kontonamen, Kennungen von Probanden
  (z. B. P-007), Namen von Studien und Adressen von Geräten im Labornetz vorkommen.
  E-Mail-Adressen wurden durch <E-Mail> ersetzt. Wer das nicht weitergeben möchte,
  löscht den Ordner logs aus dem Paket und schickt den Rest.
"""

README_ENGLISH = """EEG Framework - help package
============================

This package helps the person who looks after the EEG Framework to find an error. It holds text files
only: versions, folders, the state of the database (numbers only) and the logs of the last starts.
It never holds the database, answers, media, recordings, backups, e-mails, passwords or the values of
settings. Logs may mention account names, subject identifiers, study names and addresses of devices in
the lab network. E-mail addresses were replaced by <E-Mail>. Have a look before you send it.

What is inside
  overview.txt     version, folders, Windows, free space, which parts are running
  database.txt     state of the database and how many entries every table has (numbers only)
  packages_*.txt   versions of the Python packages
  logs/            logs of the last starts (the end of each), the last test run

If you do not want to pass on account names or subject identifiers, delete the folder
logs from the package and send the rest.
"""

SEPARATOR = "\n" + "-" * 87 + "\n"


def spoken(german, english):
    return english if installed_app.language() == 'en' else german


def readme(root=ROOT, env=None):
    if installed_app.language(root, env) == 'en':
        return 'README.txt', README_ENGLISH + SEPARATOR + README_GERMAN
    return 'LIESMICH.txt', README_GERMAN + SEPARATOR + README_ENGLISH


def _hide_key(match):
    text = match.group(0)
    if sum(char.isdigit() for char in text) < 5 or DATE.search(text):
        return text
    return '<...>'


def clean(text):
    text = DATABASE_ROW.sub(r'\1 <...>', text)
    text = ADDRESS_PASSWORD.sub(r'\1<...>', text)
    text = SECRET.sub(r'\1<...>', text)
    text = MAIL.sub('<E-Mail>', text)
    return LONG_KEY.sub(_hide_key, text)


def allowed(name):
    lower = Path(name).name.lower()
    return not (lower in FORBIDDEN_NAMES or lower.startswith('.env') or lower.endswith(FORBIDDEN_SUFFIXES))


def log_tail(path, limit=LOG_LIMIT):
    try:
        with open(path, 'rb') as file:
            file.seek(0, os.SEEK_END)
            size = file.tell()
            file.seek(max(0, size - limit))
            raw = file.read()
    except OSError:
        return ''
    text = raw.decode('utf-8', errors='replace')
    if size > limit:
        text = f'[... the beginning is missing: {size - limit} bytes ...]\n' + text.split('\n', 1)[-1]
    return clean(text)


def size_text(path):
    path = Path(path)
    try:
        if path.is_file():
            total = path.stat().st_size
        elif path.is_dir():
            total = sum(file.stat().st_size for file in path.rglob('*') if file.is_file())
        else:
            return '-'
    except OSError:
        return '?'
    return f'{total / 1e6:.1f} MB'


def setting_names(path):
    try:
        lines = Path(path).read_text(encoding='utf-8', errors='replace').splitlines()
    except OSError:
        return []
    return sorted({line.split('=', 1)[0].strip() for line in lines
                   if '=' in line and not line.lstrip().startswith('#') and line.split('=', 1)[0].strip()})


def port_answers(port):
    try:
        with socket.create_connection(('localhost', port), timeout=0.3):
            return True
    except OSError:
        return False


def program_lines(root, data, logs, env):
    kept = installed_app.data_version(data) or '(no note)' if data is not None else '-'
    return [f'Version of the program:   {installed_app.program_version(root) or "?"}',
            f'Installed copy:           {"yes" if rt.installation(root) else "no (project folder)"}',
            f'Program folder:           {root}',
            f'Data folder:              {data if data is not None else "(none, the data is in the project folder)"}',
            f'Version in the data folder: {kept}',
            f'Logs:                     {logs}', '',
            f'Windows / system:         {platform.platform()}',
            f'Kind of computer:         {platform.machine()}',
            f'Python of this tool:      {sys.version.split()[0]} ({sys.executable})',
            f'Language of the system:   {env.get("LANG") or env.get("LC_ALL") or "-"}',
            f'Language of the setup:    {installed_app.language(root, env) or "(none chosen)"}']


def space_line(folder):
    try:
        usage = shutil.disk_usage(folder)
    except OSError:
        return 'Free space:               ?'
    return f'Free space:               {usage.free / 1e9:.1f} GB of {usage.total / 1e9:.1f} GB'


def setting_lines(title, file):
    names = setting_names(file)
    return ['', title, '  ' + (', '.join(names) if names else '(none)')]


def folder_lines(data):
    lines = ['', 'What is in the data folder (name and size):']
    try:
        for entry in sorted(Path(data).iterdir(), key=lambda item: item.name.lower()):
            lines.append(f'  {entry.name}{"/" if entry.is_dir() else ""}   {size_text(entry)}')
    except OSError:
        lines.append('  (cannot be read)')
    return lines


def overview(root=ROOT, env=None, now=None):
    env = os.environ if env is None else env
    root = Path(root)
    data = rt.data_dir(env, root)
    place = Path(data if data is not None else root / 'backend')
    kept_in = data if data is not None else root
    lines = [f'EEG Framework - help package of {(now or datetime.now()):%Y-%m-%d %H:%M}', '',
             *program_lines(root, data, kept_in / 'logs', env),
             space_line(place if place.exists() else root), '',
             'Sizes (numbers only):',
             f'  Database:       {size_text(place / "db.sqlite3")}',
             f'  Media:          {size_text(place / "media")}',
             f'  Backups:        {size_text(kept_in / "backups")}',
             f'  LSL recordings: {size_text(place / "lsl_recordings")}', '',
             'Does something answer on the ports of the EEG Framework right now?',
             *(f'  Port {port}: {"yes" if port_answers(port) else "no"}' for port in PORTS)]
    if data is not None:
        lines += setting_lines('Settings in the data folder (.env), names only:', data / '.env')
    lines += setting_lines('Settings of the backend (backend/.env), names only:', root / 'backend' / '.env')
    if data is not None and Path(data).is_dir():
        lines += folder_lines(data)
    return '\n'.join(lines) + '\n'


def run_text(command, cwd, env, timeout=90):
    try:
        done = subprocess.run([str(part) for part in command], cwd=str(cwd), env=env, capture_output=True, timeout=timeout,
                              stdin=subprocess.DEVNULL, **rt.without_window())
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f'Could not be run: {type(exc).__name__}: {exc}\n'
    text = (done.stdout + done.stderr).decode('utf-8', errors='replace')
    return clean(text) + ('' if done.returncode == 0 else f'\n(ended with code {done.returncode})\n')


def package_versions(python, cwd, env):
    code = ("import importlib.metadata as m; "
            "print('\\n'.join(sorted({f'{d.metadata[\"Name\"]}=={d.version}' for d in m.distributions()}, key=str.lower)))")
    return run_text([python, '-c', code], cwd, env, 60)


def log_files(root=ROOT, env=None):
    root = Path(root)
    data = rt.data_dir(os.environ if env is None else env, root)
    found = []
    for label, folder in (('logs', (data / 'logs') if data is not None else root / 'logs'),
                          ('logs/backend', None if data is not None else root / 'backend' / 'logs')):
        if folder is not None and folder.is_dir():
            found += [(f'{label}/{file.name}', file) for file in sorted(folder.glob('*.log')) if allowed(file.name)]
    for name in ('last-run.txt', 'setup.log', 'installer/report.txt'):
        file = root / 'test-results' / name
        if file.is_file():
            found.append((f'logs/test-results/{name}', file))
    return found


def target_folder(env=None, wanted=''):
    env = os.environ if env is None else env
    if wanted:
        return Path(wanted)
    home = Path(env.get('USERPROFILE') or env.get('HOME') or Path.home())
    for folder in (home / 'Desktop', home / 'OneDrive' / 'Desktop', home / 'Schreibtisch'):
        if folder.is_dir():
            return folder
    return home


def build(root=ROOT, env=None, target=None, now=None, out=print, with_programs=True):
    env = dict(os.environ if env is None else env)
    root, now = Path(root), now or datetime.now()
    folder = Path(target) if target else target_folder(env)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f'EEG-Framework-Help-Package_{now:%Y-%m-%d_%H-%M}.zip'
    child = {**env, 'PYTHONIOENCODING': 'utf-8', 'PYTHONUTF8': '1'}
    data = rt.data_dir(env, root)
    if data is not None:
        child.update(rt.data_env(data))
    members = dict([readme(root, env), ('overview.txt', overview(root, env, now))])
    out(spoken(' [OK]  Übersicht', ' [OK]  Overview'))
    if with_programs:
        inside = Path('venv', 'Scripts', 'python.exe') if os.name == 'nt' else Path('venv', 'bin', 'python')
        backend_python = root / 'backend' / inside
        engine_python = root / 'engine' / inside
        members['database.txt'] = run_text([backend_python, 'manage.py', 'support_info'], root / 'backend', child)
        out(spoken(' [OK]  Zustand der Datenbank (nur Zahlen)', ' [OK]  State of the database (numbers only)'))
        members['packages_backend.txt'] = package_versions(backend_python, root / 'backend', child)
        members['packages_engine.txt'] = package_versions(engine_python, root / 'engine', child)
        out(spoken(' [OK]  Versionen der Python-Pakete', ' [OK]  Versions of the Python packages'))
    count = 0
    for name, file in log_files(root, env):
        text = log_tail(file)
        if text:
            members[name] = text
            count += 1
    out(spoken(f' [OK]  {count} Protokolle (ohne E-Mail-Adressen und Schlüssel)',
               f' [OK]  {count} logs (without e-mail addresses and keys)'))
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, text in members.items():
            archive.writestr(name, text)
    return path


def dialog(text, error=False, windows=None):
    if not (os.name == 'nt' if windows is None else windows):
        return False
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, 'EEG Framework', (0x10 if error else 0x40) | 0x10000 | 0x40000)
        return True
    except Exception:
        return False


def main(argv, show=dialog):
    no_console = sys.stdout is None
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    words = list(argv)
    target = next((word.split('=', 1)[1] for word in words if word.lower().startswith('to=')), '')
    quiet = any(word.lower().lstrip('-') == 'quiet' for word in words)
    if installed_app.language() == 'en' and os.name == 'nt':
        try:
            import ctypes
            ctypes.windll.kernel32.SetConsoleTitleW('EEG Framework - help package')
        except Exception:
            pass
    print(spoken('\n EEG Framework - Hilfepaket\n ', '\n EEG Framework - help package\n ') + '=' * 60)
    print(spoken(' Sammelt Protokolle und technische Angaben in einer Datei für die Person, die das EEG Framework betreut.',
                 ' Collects logs and technical details in one file for the person who looks after the EEG Framework.'))
    print(spoken(' Nicht dabei: Datenbank, Antworten, Medien, Aufnahmen, Passwörter, Einstellungen.\n',
                 ' Not included: database, answers, media, recordings, passwords, settings.\n'))
    try:
        path = build(target=target or None)
    except OSError as exc:
        print(spoken(f' [FEHLER] Das Paket konnte nicht geschrieben werden: {exc}',
                     f' [FAILED] The package could not be written: {exc}'))
        if no_console:
            show(spoken(f'Das Hilfepaket konnte nicht geschrieben werden:\n\n{exc}',
                        f'The help package could not be written:\n\n{exc}'), True)
        return 1
    print(spoken(f'\n Fertig: {path}  ({path.stat().st_size / 1000:.0f} KB)',
                 f'\n Done: {path}  ({path.stat().st_size / 1000:.0f} KB)'))
    print(spoken(' Bitte einmal hineinsehen (LIESMICH.txt) und die Datei dann der Person schicken, '
                 'die das EEG Framework betreut.',
                 ' Please have a look inside (README.txt), then send the file to the person '
                 'who looks after the EEG Framework.'))
    if not quiet and os.name == 'nt':
        subprocess.Popen(['explorer', f'/select,{path}'])
    if no_console:
        show(spoken(f'Das Hilfepaket ist fertig:\n{path}\n\nBitte einmal hineinsehen (LIESMICH.txt) und die Datei dann der '
                    'Person schicken, die das EEG Framework betreut.',
                    f'The help package is ready:\n{path}\n\nPlease have a look inside (README.txt), then send the file to the '
                    'person who looks after the EEG Framework.'), False)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
