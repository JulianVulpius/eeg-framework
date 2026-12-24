import json
import os
from datetime import datetime, timezone as dt_timezone
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from eeg_api.management.commands.backup_data import (AUTO_PREFIX, PART_SUFFIX, RESTORE_PREFIX, SERVER_PREFIX, UPDATE_PREFIX, WRITE_ERRORS,
                                                     backup_folder, database_source, estimated_size, free_space,
                                                     list_backups, space_problem, write_backup)
from eeg_api.services.utils import ZIP_PROBLEMS

PENDING = 'restore_pending.json'
LAST = 'restore_last.json'
MANUAL_PREFIX = 'eeg_backup_'


def database_path():
    return database_source()


class BackupError(Exception):

    def __init__(self, code, message, **params):
        super().__init__(message)
        self.code = code
        self.params = params


def kind_of(name):
    if name.startswith(AUTO_PREFIX):
        return 'auto'
    if name.startswith(UPDATE_PREFIX):
        return 'update'
    if name.startswith(RESTORE_PREFIX):
        return 'restore'
    if name.startswith(SERVER_PREFIX):
        return 'server'
    return 'manual'


def _iso(mtime):
    return datetime.fromtimestamp(mtime, tz=dt_timezone.utc).isoformat()


def _read_json(path):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def find(name, folder=None):
    folder = Path(folder or backup_folder())
    if not isinstance(name, str) or not name or Path(name).name != name:
        raise BackupError('unknown', 'There is no backup with this name.')
    if name not in {entry['name'] for entry in list_backups(folder)}:
        raise BackupError('unknown', 'There is no backup with this name.')
    return folder / name


def contains_media(path):
    import zipfile
    try:
        with zipfile.ZipFile(path) as archive:
            return any(name.startswith(('media/', 'lsl_recordings/')) and not name.endswith('/')
                       for name in archive.namelist())
    except (*ZIP_PROBLEMS, OSError):
        return False


def overview():
    folder = backup_folder()
    entries = list_backups(folder)
    return {
        'folder': str(folder),
        'free_space': free_space(folder),
        'total_size': sum(entry['size'] for entry in entries),
        'backups': [{'name': entry['name'], 'size': entry['size'], 'created_at': _iso(entry['mtime']),
                     'kind': kind_of(entry['name'])} for entry in entries],
        'pending': _read_json(folder / PENDING),
        'last_restore': _read_json(folder / LAST),
        'media_size': estimated_size(database_path(), Path(settings.MEDIA_ROOT)),
        'reminder_days': reminder_days(),
        'shared': database_path() is None,
    }


def reminder_days():
    from django.db.utils import OperationalError, ProgrammingError
    from eeg_api.models import SystemSettings
    try:
        current = SystemSettings.load()
    except (OperationalError, ProgrammingError):
        return 7
    if not current.auto_backup:
        return 7
    return max(7, 2 * int(current.auto_backup_days or 1))


def create(user_name, with_media):
    db_path = database_path()
    folder = backup_folder()
    lsl_setting = getattr(settings, 'EEG_LSL_INCOMING_DIR', '')
    media_root = Path(settings.MEDIA_ROOT) if with_media else None
    lsl_root = Path(lsl_setting) if with_media and lsl_setting else None
    needed = estimated_size(db_path, media_root, lsl_root)
    if space_problem(folder, needed):
        raise BackupError('no_space', 'Not enough free disk space for the backup.', needed=needed,
                          free=free_space(folder))
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f'{MANUAL_PREFIX}{datetime.now():%Y-%m-%d_%H-%M-%S}.zip'
    if target.exists() or target.with_name(target.name + PART_SUFFIX).exists():
        raise BackupError('busy', 'A backup is being written right now. Please wait a moment.')
    try:
        media_files, xdf_files = write_backup(target, db_path, media_root=media_root, lsl_root=lsl_root)
    except WRITE_ERRORS as exc:
        if target.exists():
            target.unlink()
        raise BackupError('failed', f'The backup could not be written: {exc}')
    stat = target.stat()
    return {'name': target.name, 'size': stat.st_size, 'created_at': _iso(stat.st_mtime), 'kind': 'manual',
            'media_files': media_files, 'xdf_files': xdf_files, 'with_media': bool(with_media), 'by': user_name}


def delete(name):
    path = find(name)
    if kind_of(name) != 'manual':
        raise BackupError('not_manual', 'Only backups made by hand can be deleted here.')
    pending = _read_json(path.parent / PENDING)
    if pending and pending.get('name') == name:
        raise BackupError('pending', 'This backup is ordered for restore. Cancel the order first.')
    path.unlink()


def order_restore(name, user_name):
    path = find(name)
    order = {'name': name, 'requested_by': user_name, 'requested_at': timezone.now().isoformat(),
             'with_media': contains_media(path), 'size': path.stat().st_size}
    target = path.parent / PENDING
    temporary = target.with_suffix('.tmp')
    temporary.write_text(json.dumps(order, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(temporary, target)
    return order


def cancel_restore():
    target = backup_folder() / PENDING
    existed = target.exists()
    if existed:
        target.unlink()
    return existed


def carry_out_pending(log=print):
    from eeg_api.management.commands.restore_backup import restore

    folder = backup_folder()
    order = _read_json(folder / PENDING)
    if order is None:
        if (folder / PENDING).exists():
            (folder / PENDING).unlink()
        return None
    (folder / PENDING).unlink()
    name = str(order.get('name') or '')
    result = {**order, 'restored_at': timezone.now().isoformat(), 'ok': False}
    try:
        path = find(name, folder)
        lsl_root = getattr(settings, 'EEG_LSL_INCOMING_DIR', '') or None
        done = restore(path, database_path(), settings.MEDIA_ROOT, lsl_root, log=log)
        result.update(ok=True, previous_database=Path(done['db_backup']).name if done['db_backup'] else '',
                      previous_media=Path(done['media_backup']).name if done['media_backup'] else '',
                      media_files=done['media_files'], xdf_files=done['xdf_files'])
        log(f'Restored on request of {order.get("requested_by") or "?"}: {name}')
    except Exception as exc:
        result['error'] = str(exc)[:500]
        log(f'The ordered restore of {name} did not work: {exc}')
    (folder / LAST).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return result
