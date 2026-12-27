import json
import os
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

from django.conf import settings
from django.db import DatabaseError, connection
from django.db.migrations.executor import MigrationExecutor

from eeg_api.management.commands.backup_data import backup_folder, free_space, list_backups
from eeg_api.models import MediaAsset, Recording, Stimulus
from eeg_api.network import WITHOUT_PROXY
from eeg_api.services.system.backups import reminder_days

GB = 1024 ** 3
FREE_WARN = 1 * GB
FREE_ERROR = 100 * 1024 ** 2
MAX_NAMES = 3


def _item(key, state, **params):
    return {'key': key, 'state': state, 'params': params}


def check_program():
    return _item('program', 'ok', version=settings.EEG_VERSION, installed=bool(settings.EEG_INSTALLED),
                 python='.'.join(str(part) for part in sys.version_info[:3]))


def check_server_database():
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT pg_database_size(current_database())')
            size_mb = round(cursor.fetchone()[0] / 1024 ** 2, 1)
    except Exception as error:
        return _item('database', 'error', size_mb=None, detail=str(error)[:200])
    return _item('database', 'ok', size_mb=size_mb, detail='')


def check_database():
    if connection.vendor != 'sqlite':
        return check_server_database()
    path = Path(str(connection.settings_dict.get('NAME') or ''))
    size_mb = round(path.stat().st_size / 1024 ** 2, 1) if path.is_file() else None
    try:
        with connection.cursor() as cursor:
            cursor.execute('PRAGMA quick_check')
            answer = cursor.fetchone()[0]
            cursor.execute('PRAGMA foreign_key_check')
            lost = cursor.fetchone()
            if answer == 'ok' and lost:
                answer = f'{lost[0]} #{lost[1]} -> {lost[2]}'
    except Exception as error:
        return _item('database', 'error', size_mb=size_mb, detail=str(error)[:200])
    return _item('database', 'ok' if answer == 'ok' else 'error', size_mb=size_mb,
                 detail='' if answer == 'ok' else str(answer)[:200])


def check_migrations():
    executor = MigrationExecutor(connection)
    plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
    return _item('migrations', 'ok' if not plan else 'warn', open=len(plan))


def _file_problem(name, size):
    try:
        found = (Path(settings.MEDIA_ROOT) / name).stat().st_size
    except OSError:
        return 'missing'
    return 'changed' if size is not None and found != size else None


def _stored_files():
    yield from Recording.objects.exclude(file='').values_list('file', 'metadata__file_size')
    for model in (Stimulus, MediaAsset):
        yield from ((name, None) for name in model.objects.values_list('file', flat=True) if name)


def check_files():
    problems, count = defaultdict(list), 0
    try:
        for name, size in _stored_files():
            count += 1
            problems[_file_problem(name, size)].append(name)
    except DatabaseError:
        return _item('files', 'note')
    lost = [*problems['missing'], *problems['changed']]
    return _item('files', 'error' if lost else 'ok', count=count, missing=len(problems['missing']),
                 changed=len(problems['changed']), names=', '.join(lost[:MAX_NAMES]))


def data_folder():
    return Path(settings.DATA_DIR or Path(settings.BASE_DIR).parent)


def check_data_folder(folder=None):
    folder = Path(folder) if folder else data_folder()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder, prefix='.eeg-systempruefung-', delete=True) as probe:
            probe.write(b'ok')
            probe.flush()
    except OSError as error:
        return _item('data_folder', 'error', path=str(folder), detail=str(error)[:200])
    return _item('data_folder', 'ok', path=str(folder))


def _space_state(free):
    if free < FREE_ERROR:
        return 'error'
    return 'warn' if free < FREE_WARN else 'ok'


def check_free_space(folder=None):
    free = free_space(Path(folder) if folder else data_folder())
    if free is None:
        return _item('free_space', 'note', gb=None)
    return _item('free_space', _space_state(free), gb=round(free / GB, 1))


def check_backups(folder=None, now=None):
    entries = list_backups(folder or backup_folder())
    if not entries:
        return _item('backups', 'warn', count=0, days=None, limit=reminder_days())
    days = int(((now or time.time()) - entries[0]['mtime']) // 86400)
    limit = reminder_days()
    return _item('backups', 'warn' if days > limit else 'ok', count=len(entries), days=days, limit=limit)


def engine_health(port=None, opener=None):
    port = port or settings.EEG_ENGINE_PORT
    try:
        with (opener or WITHOUT_PROXY).open(f'http://127.0.0.1:{port}/health', timeout=1.5) as response:
            return json.loads(response.read().decode('utf-8'))
    except (OSError, ValueError):
        return None


def check_engine(health):
    if not health or health.get('status') != 'ok':
        return _item('engine', 'error', port=settings.EEG_ENGINE_PORT)
    return _item('engine', 'ok', port=settings.EEG_ENGINE_PORT)


def check_lsl(health, hidden=False):
    if hidden:
        return _item('lsl', 'skipped')
    if not health:
        return _item('lsl', 'note')
    return _item('lsl', 'ok' if (health.get('lsl') or {}).get('available') else 'warn')


def labrecorder_paths(base=None):
    base = Path(base) if base else Path(settings.BASE_DIR).parent
    explicit = [os.environ.get(name, '') for name in ('ENGINE_LABRECORDER', 'LABRECORDER_EXE')]
    return [Path(path) for path in explicit if path] + [base / 'tools' / 'LabRecorder' / 'LabRecorder.exe']


def check_labrecorder(hidden=False, base=None):
    if hidden:
        return _item('labrecorder', 'skipped')
    found = next((path for path in labrecorder_paths(base) if path.is_file()), None)
    return _item('labrecorder', 'ok', path=str(found)) if found else _item('labrecorder', 'note')


def run(hidden_modules=()):
    hidden = 'biosignals' in (hidden_modules or ())
    health = engine_health()
    checks = [check_program(), check_database(), check_migrations(), check_files(), check_data_folder(), check_free_space(),
              check_backups(), check_engine(health), check_lsl(health, hidden), check_labrecorder(hidden)]
    states = {item['state'] for item in checks}
    worst = next((state for state in ('error', 'warn') if state in states), 'ok')
    return {'checks': checks, 'result': worst}
