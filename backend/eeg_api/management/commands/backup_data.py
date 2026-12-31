import os
import shutil
import sqlite3
import tempfile
import time
import zipfile
from contextlib import closing, suppress
from datetime import date, datetime
from pathlib import Path
from typing import NamedTuple

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, OperationalError, ProgrammingError, connection

from eeg_api.models import SystemSettings
from eeg_api.services.file_kinds import RECORDING_SUFFIXES
from eeg_api.services.system import portable
from eeg_api.trash import TRASH_DIR_NAME


MANUAL_PREFIX = 'eeg_backup_'
AUTO_PREFIX = 'eeg_backup_auto_'
UPDATE_PREFIX = 'eeg_backup_before_update_'
RESTORE_PREFIX = 'eeg_backup_before_restore_'
SERVER_PREFIX = 'eeg_backup_server_change_'
PREFIXES_OF_VERSION_1_0 = {'eeg_backup_vor_update_': 'update', 'eeg_backup_vor_einspielen_': 'restore',
                           'eeg_backup_serverwechsel_': 'server'}
PART_SUFFIX = '.part'
PART_SUFFIX_OF_VERSION_1_0 = '.teil'
KEEP_PARTS_SECONDS = 6 * 3600
RESERVE_BYTES = 500 * 1024 ** 2
WRITE_ERRORS = (OSError, sqlite3.Error, DatabaseError, portable.PortableError)


def database_source():
    return None if portable.is_server() else Path(settings.DATABASES['default']['NAME'])


def leave_out_sign_ins_and_deleted_rows(db_copy):
    with closing(sqlite3.connect(db_copy)) as database:
        with suppress(sqlite3.DatabaseError), database:
            database.execute('PRAGMA secure_delete = ON')
            database.execute('DELETE FROM django_session')
        with suppress(sqlite3.DatabaseError):
            database.execute('VACUUM')


def media_files(media_root):
    for path in Path(media_root).rglob('*'):
        if path.is_file() and path.relative_to(media_root).parts[0] != TRASH_DIR_NAME:
            yield path


def _unfinished_backups(folder):
    return [path for suffix in (PART_SUFFIX, PART_SUFFIX_OF_VERSION_1_0) for path in folder.glob(f'{MANUAL_PREFIX}*{suffix}')]


def write_backup(target, db_path, media_root=None, lsl_root=None):
    target = Path(target)
    part = target.with_name(target.name + PART_SUFFIX)
    for left_over in _unfinished_backups(target.parent):
        try:
            if left_over.stat().st_mtime < time.time() - KEEP_PARTS_SECONDS:
                left_over.unlink()
        except OSError:
            pass
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        db_copy = Path(tmp) / 'db.sqlite3'
        if db_path is None:
            portable.export_sqlite(db_copy)
        else:
            is_in_memory = str(db_path).startswith('file:')
            portable.copy_sqlite(':memory:' if is_in_memory else db_path, db_copy)
        leave_out_sign_ins_and_deleted_rows(db_copy)
        try:
            file_count, lsl_count = _fill(part, db_copy, media_root, lsl_root)
            os.replace(part, target)
        finally:
            part.unlink(missing_ok=True)
    return file_count, lsl_count


def _fill(part, db_copy, media_root, lsl_root):
    file_count = lsl_count = 0
    with zipfile.ZipFile(part, 'w', compression=zipfile.ZIP_DEFLATED, strict_timestamps=False) as archive:
        archive.write(db_copy, 'backend/db.sqlite3')
        if media_root is not None and Path(media_root).is_dir():
            for path in media_files(media_root):
                archive.write(path, Path('media') / path.relative_to(media_root), compress_type=zipfile.ZIP_STORED)
                file_count += 1
        if lsl_root is not None and Path(lsl_root).is_dir():
            lsl_root = Path(lsl_root)
            for path in lsl_root.rglob('*'):
                if path.is_file() and path.suffix.lower() in RECORDING_SUFFIXES:
                    archive.write(path, Path('lsl_recordings') / path.relative_to(lsl_root),
                                  compress_type=zipfile.ZIP_STORED)
                    lsl_count += 1
    return file_count, lsl_count


def update_prefix(version):
    safe = ''.join(char for char in str(version) if char.isalnum() or char in '.-')[:20] or 'unknown'
    return f'{UPDATE_PREFIX}from_{safe}_'


def format_size(size):
    if size is None:
        return '?'
    if size >= 1024 ** 3:
        return f"{size / 1024 ** 3:.1f} GB"
    return f"{size / 1024 ** 2:.1f} MB"


def tree_size(folder, suffixes=None):
    folder = Path(folder)
    if not folder.is_dir():
        return 0
    total = 0
    for path in folder.rglob('*'):
        try:
            if path.is_file() and (suffixes is None or path.suffix.lower() in suffixes):
                total += path.stat().st_size
        except OSError:
            pass
    return total


def server_size():
    with connection.cursor() as cursor:
        cursor.execute('SELECT pg_database_size(current_database())')
        return cursor.fetchone()[0]


def estimated_size(db_path, media_root=None, lsl_root=None):
    size = 0
    if db_path is None:
        size += server_size()
    else:
        for suffix in ('', '-wal'):
            try:
                size += Path(f'{db_path}{suffix}').stat().st_size
            except OSError:
                pass
    if media_root is not None:
        size += tree_size(media_root) - tree_size(Path(media_root) / TRASH_DIR_NAME)
    if lsl_root is not None:
        size += tree_size(lsl_root, RECORDING_SUFFIXES)
    return size


def free_space(folder):
    path = Path(folder).absolute()
    while not path.exists() and path.parent != path:
        path = path.parent
    try:
        return shutil.disk_usage(path).free
    except OSError:
        return None


def space_problem(folder, needed, reserve=RESERVE_BYTES):
    free = free_space(folder)
    if free is None or free >= needed + reserve:
        return None
    return (f"Not enough free disk space for the backup: about {format_size(needed)} are needed plus "
            f"{format_size(reserve)} reserve, but only {format_size(free)} are free on the drive of {folder}. "
            f"Delete old backups there, switch off 'Include media and recordings' "
            f"(Administration -> Backups) or choose another folder (scripts\\backup.bat --output <folder>).")


def backup_folder():
    return Path(settings.EEG_BACKUP_DIR)


def recordings_folder():
    return Path(settings.EEG_LSL_INCOMING_DIR) if settings.EEG_LSL_INCOMING_DIR else None


def list_backups(folder=None):
    folder = Path(folder or backup_folder())
    if not folder.is_dir():
        return []
    entries = []
    for path in folder.glob(f'{MANUAL_PREFIX}*.zip'):
        try:
            stat = path.stat()
        except OSError:
            continue
        entries.append({'name': path.name, 'size': stat.st_size, 'mtime': stat.st_mtime,
                        'auto': path.name.startswith(AUTO_PREFIX)})
    return sorted(entries, key=lambda entry: entry['mtime'], reverse=True)


def prune_auto_backups(folder, keep, just_written=None):
    removed = 0
    earlier = [backup for backup in list_backups(folder) if backup['auto'] and backup['name'] != just_written]
    for entry in earlier[max(keep, 1) - (1 if just_written else 0):]:
        try:
            (Path(folder) / entry['name']).unlink()
            removed += 1
        except OSError:
            pass
    return removed


def auto_backup_due(folder, days, now=None):
    now = now or time.time()
    made = [backup['mtime'] for backup in list_backups(folder) if backup['auto'] and backup['mtime'] <= now]
    return not made or (date.fromtimestamp(now) - date.fromtimestamp(max(made))).days >= days


class _Plan(NamedTuple):
    prefix: str
    media_root: Path | None
    lsl_root: Path | None
    keep: int | None

    @classmethod
    def of(cls, prefix, with_media, keep=None):
        return cls(prefix, Path(settings.MEDIA_ROOT) if with_media else None,
                   recordings_folder() if with_media else None, keep)


class Command(BaseCommand):
    help = "Backs up the database and the media folder into a zip file."

    def add_arguments(self, parser):
        parser.add_argument('--no-media', action='store_true', help="Only back up the database.")
        parser.add_argument('--output', default=None, help="Target folder (default: <project>/backups).")
        parser.add_argument('--auto', action='store_true',
                            help="Automatic backup (start.bat): only when switched on in the settings and due.")
        parser.add_argument('--before-update', default='', metavar='VERSION',
                            help="Backup of the database before a newer program version changes it (the start does "
                                 "this by itself; VERSION = the version that used the data last). Database only - "
                                 "fast, kept for good; a missing database is no error.")

    def handle(self, *args, **options):
        db_path = database_source()
        folder = Path(options['output']) if options['output'] else backup_folder()
        plan = self._plan(options, db_path, folder)
        if plan is None:
            return
        problem = space_problem(folder, estimated_size(db_path, plan.media_root, plan.lsl_root))
        if problem:
            raise CommandError(problem)
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"{plan.prefix}{datetime.now():%Y-%m-%d_%H-%M-%S}.zip"
        try:
            file_count, lsl_count = write_backup(target, db_path, media_root=plan.media_root, lsl_root=plan.lsl_root)
        except WRITE_ERRORS as exc:
            target.unlink(missing_ok=True)
            raise CommandError(f"Backup failed: {exc}")
        contents = f"{file_count} media files, {lsl_count} recordings" if plan.media_root else "without media"
        self.stdout.write(self.style.SUCCESS(
            f"Backup written: {target} ({format_size(os.path.getsize(target))}, database + {contents})"))
        removed = prune_auto_backups(folder, plan.keep, target.name) if plan.keep else 0
        if removed:
            self.stdout.write(f"{removed} older automatic backup(s) removed (the newest {plan.keep} are kept).")

    def _plan(self, options, db_path, folder):
        if options.get('before_update'):
            if not (Path(db_path).is_file() if db_path else connection.introspection.table_names()):
                self.stdout.write("No database yet, so there is nothing to back up before the update.")
                return None
            self.stdout.write("Backup of the database before the update ...")
            return _Plan.of(update_prefix(options['before_update']), with_media=False)
        if options['auto']:
            return self._automatic_plan(folder)
        return _Plan.of(MANUAL_PREFIX, with_media=not options['no_media'])

    def _automatic_plan(self, folder):
        try:
            system = SystemSettings.load()
        except (OperationalError, ProgrammingError):
            self.stdout.write("Automatic backup skipped: the database is not migrated yet.")
            return None
        if not system.auto_backup:
            self.stdout.write("Automatic backup is switched off (Administration -> Backups).")
            return None
        if not auto_backup_due(folder, system.auto_backup_days):
            self.stdout.write(f"Automatic backup: the last one is younger than {system.auto_backup_days} days.")
            return None
        self.stdout.write("Automatic backup is being written (this may take a moment) ...")
        return _Plan.of(AUTO_PREFIX, with_media=system.auto_backup_media, keep=system.auto_backup_keep)
