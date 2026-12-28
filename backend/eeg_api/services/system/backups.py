import zipfile
from datetime import datetime, timezone as dt_timezone
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.db.utils import OperationalError, ProgrammingError
from django.utils import timezone

from core.server_mode import read_json, write_json
from eeg_api.management.commands.backup_data import (
    AUTO_PREFIX, MANUAL_PREFIX, PART_SUFFIX, RESTORE_PREFIX, SERVER_PREFIX, UPDATE_PREFIX, WRITE_ERRORS, backup_folder,
    database_source, estimated_size, free_space, list_backups, recordings_folder, space_problem, write_backup,
)
from eeg_api.models import Event, SystemSettings
from eeg_api.services.coded_error import CodedError
from eeg_api.services.file_kinds import ZIP_PROBLEMS

PENDING = 'restore_pending.json'
LAST = 'restore_last.json'


class BackupError(CodedError):
    pass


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


def find(name, folder=None):
    folder = Path(folder or backup_folder())
    if not isinstance(name, str) or not name or Path(name).name != name:
        raise BackupError('unknown', 'There is no backup with this name.')
    if name not in {entry['name'] for entry in list_backups(folder)}:
        raise BackupError('unknown', 'There is no backup with this name.')
    return folder / name


def contains_media(path):
    try:
        with zipfile.ZipFile(path) as archive:
            return any(name.startswith(('media/', 'lsl_recordings/')) and not name.endswith('/')
                       for name in archive.namelist())
    except (*ZIP_PROBLEMS, OSError):
        return False


@lru_cache(maxsize=256)
def _holds_media(path, _size, _mtime):
    return contains_media(path)


def overview():
    folder = backup_folder()
    entries = list_backups(folder)
    return {
        'folder': str(folder),
        'free_space': free_space(folder),
        'total_size': sum(entry['size'] for entry in entries),
        'backups': [{'name': entry['name'], 'size': entry['size'], 'created_at': _iso(entry['mtime']),
                     'kind': kind_of(entry['name']),
                     'with_media': _holds_media(folder / entry['name'], entry['size'], entry['mtime'])} for entry in entries],
        'pending': read_json(folder / PENDING),
        'last_restore': read_json(folder / LAST),
        'media_size': estimated_size(database_source(), Path(settings.MEDIA_ROOT), recordings_folder()),
        'reminder_days': reminder_days(),
        'has_studies': Event.objects.filter(is_practice=False).exists(),
        'shared': database_source() is None,
    }


def reminder_days():
    try:
        current = SystemSettings.load()
    except (OperationalError, ProgrammingError):
        return 7
    if not current.auto_backup:
        return 7
    return max(7, 2 * int(current.auto_backup_days or 1))


def create(user_name, with_media):
    db_path = database_source()
    folder = backup_folder()
    media_root = Path(settings.MEDIA_ROOT) if with_media else None
    lsl_root = recordings_folder() if with_media else None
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
    pending = read_json(path.parent / PENDING)
    if pending and pending.get('name') == name:
        raise BackupError('pending', 'This backup is scheduled to be restored. Cancel the restore first.')
    path.unlink()


def order_restore(name, user_name):
    path = find(name)
    order = {'name': name, 'requested_by': user_name, 'requested_at': timezone.now().isoformat(),
             'with_media': contains_media(path), 'size': path.stat().st_size}
    write_json(path.parent / PENDING, order)
    return order


def cancel_restore():
    target = backup_folder() / PENDING
    existed = target.exists()
    if existed:
        target.unlink()
    return existed


def take_back_unfinished(log=print):
    from eeg_api.management.commands.restore_backup import UNPACKED_PREFIX, take_back

    database = database_source()
    for unpacked in sorted(database.parent.glob(f'{UNPACKED_PREFIX}*')) if database else ():
        take_back(unpacked, Path(settings.MEDIA_ROOT))
        log(f'An unfinished restore was taken back: {unpacked.name}')


def carry_out_pending(log=print):
    from eeg_api.management.commands.restore_backup import restore

    folder = backup_folder()
    order = read_json(folder / PENDING)
    if order is None:
        if (folder / PENDING).exists():
            (folder / PENDING).unlink()
        return None
    name = str(order.get('name') or '')
    result = {**order, 'restored_at': timezone.now().isoformat(), 'ok': False}
    write_json(folder / LAST, {**result, 'code': 'interrupted', 'error': 'The restore was interrupted.'})
    (folder / PENDING).unlink()
    try:
        path = find(name, folder)
        done = restore(path, database_source(), settings.MEDIA_ROOT, settings.EEG_LSL_INCOMING_DIR, log=log)
        result.update(ok=True, previous_database=Path(done['db_backup']).name if done['db_backup'] else '',
                      previous_media=Path(done['media_backup']).name if done['media_backup'] else '',
                      media_files=done['media_files'], xdf_files=done['xdf_files'])
        log(f'Restored on request of {order.get("requested_by") or "?"}: {name}')
    except Exception as exc:
        result.update(error=str(exc)[:500], code=getattr(exc, 'code', ''))
        log(f'The scheduled restore of {name} did not work: {exc}')
    write_json(folder / LAST, result)
    return result
