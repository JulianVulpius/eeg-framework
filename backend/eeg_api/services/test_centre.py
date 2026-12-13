import json
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

from django.conf import settings

PORTS = range(8020, 8030)
APP_NAME = 'eeg-testfenster'
RUN_NAME = re.compile(r'^(\d{4}-\d{2}-\d{2})_(\d{2})-(\d{2})-(\d{2})_([a-z][a-z-]*)$')
STEP_LINE = re.compile(r'^ (OK|FEHLER|HINWEIS|übersprungen)\s{2,}(.+?)\s+(\d+) s$')
PROBES = re.compile(r'(\d+) von (\d+) eingebauten Fehlern')
STEP_STATES = {'OK': 'ok', 'FEHLER': 'failed', 'HINWEIS': 'note', 'übersprungen': 'skipped'}
_LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def root():
    return Path(settings.BASE_DIR).parent


def availability(base=None):
    base = Path(base) if base else root()
    if (base / 'installation.json').is_file():
        return False, 'installed'
    if not (base / 'tools' / 'testfenster.py').is_file() or not (base / 'tools' / 'run_tests.py').is_file():
        return False, 'missing'
    return True, ''


def read_run(folder):
    match = RUN_NAME.match(folder.name)
    if not match or not folder.is_dir():
        return None
    day, hour, minute, second, suite = match.groups()
    run = {'name': folder.name, 'suite': suite, 'started': f'{day}T{hour}:{minute}:{second}', 'state': 'unfinished',
           'steps': [], 'probes': None}
    summary = folder / 'zusammenfassung.txt'
    if not summary.is_file():
        return run
    text = summary.read_text(encoding='utf-8', errors='replace')
    for line in text.splitlines():
        step = STEP_LINE.match(line)
        if step:
            run['steps'].append({'state': STEP_STATES[step.group(1)], 'title': step.group(2).strip(), 'seconds': int(step.group(3))})
    probes = PROBES.search(text)
    if probes:
        found, total = int(probes.group(1)), int(probes.group(2))
        run['probes'] = {'found': found, 'total': total}
        run['state'] = 'ok' if found == total else 'failed'
    elif 'FEHLGESCHLAGEN' in text or any(step['state'] == 'failed' for step in run['steps']):
        run['state'] = 'failed'
    elif 'Alles in Ordnung.' in text:
        run['state'] = 'ok'
    elif 'übersprungen' in text:
        run['state'] = 'skipped'
    return run


def recent_runs(limit=15, base=None):
    results = (Path(base) if base else root()) / 'test-results'
    if not results.is_dir():
        return []
    runs = [read_run(folder) for folder in sorted(results.iterdir(), key=lambda item: item.name, reverse=True)]
    return [run for run in runs if run][:limit]


def page_url():
    for port in PORTS:
        try:
            with _LOCAL.open(f'http://127.0.0.1:{port}/api/ping', timeout=0.4) as response:
                if json.loads(response.read().decode('utf-8')).get('app') == APP_NAME:
                    return f'http://127.0.0.1:{port}/'
        except (OSError, ValueError):
            continue
    return None


BREAKAWAY = 0x01000000


def window_python(executable=None):
    if not sys.platform.startswith('win'):
        return None
    candidate = Path(executable or sys.executable).with_name('pythonw.exe')
    return candidate if candidate.is_file() else None


def open_page(wait=25.0, popen=subprocess.Popen):
    base = root()
    script = str(base / 'tools' / 'testfenster.py')
    options = {'cwd': str(base), 'stdin': subprocess.DEVNULL, 'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL}
    pythonw = window_python()
    url = page_url()
    if pythonw is not None:
        for flags in (BREAKAWAY, 0):
            try:
                popen([str(pythonw), script], creationflags=flags, **options)
                break
            except OSError:
                continue
        else:
            return None, False
    elif url:
        return url, False
    else:
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        popen([sys.executable, script, 'ohne-browser'], creationflags=flags, **options)
    end = time.time() + wait
    while not url and time.time() < end:
        time.sleep(0.4)
        url = page_url()
    return url, bool(url and pythonw is not None)


def is_this_computer(request):
    return request.META.get('REMOTE_ADDR') in ('127.0.0.1', '::1', '::ffff:127.0.0.1')


def state(request):
    available, reason = availability()
    return {'available': available, 'reason': reason, 'local': is_this_computer(request),
            'own_window': window_python() is not None,
            'page': page_url() if available else None, 'runs': recent_runs() if available else [],
            'now': datetime.now().isoformat(timespec='seconds')}
