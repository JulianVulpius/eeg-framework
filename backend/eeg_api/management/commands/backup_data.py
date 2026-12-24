import os
import shutil
import sqlite3
import tempfile
import time
import zipfile
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection

from eeg_api.services import portable
from eeg_api.services.utils import RECORDING_SUFFIXES


def database_source():
    return None if portable.is_server() else Path(settings.DATABASES['default']['NAME'])


def open_database(db_path):
    name = str(db_path)
    return sqlite3.connect(':memory:') if name.startswith('file:') else sqlite3.connect(name)


PART_SUFFIX = '.teil'


def write_backup(target, db_path, media_root=None, lsl_root=None):
    target = Path(target)
    part = target.with_name(target.name + PART_SUFFIX)
    for left_over in target.parent.glob(f'eeg_backup_*{PART_SUFFIX}'):
        try:
            if left_over.stat().st_mtime < time.time() - 6 * 3600:
                left_over.unlink()
        except OSError:
            pass
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        db_copy = Path(tmp) / 'db.sqlite3'
        if db_path is None:
            portable.export_sqlite(db_copy)
        else:
            source = open_database(db_path)
            destination = sqlite3.connect(db_copy)
            try:
                source.backup(destination)
            finally:
                destination.close()
                source.close()

        try:
            file_count, lsl_count = _fill(part, db_copy, media_root, lsl_root)
            os.replace(part, target)
        finally:
            part.unlink(missing_ok=True)
    return file_count, lsl_count


def _fill(part, db_copy, media_root, lsl_root):
    file_count = lsl_count = 0
    with zipfile.ZipFile(part, 'w', compression=zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
        archive.write(db_copy, 'backend/db.sqlite3')
        if media_root is not None and Path(media_root).is_dir():
            media_root = Path(media_root)
            for path in media_root.rglob('*'):
                if path.is_file():
                    archive.write(path, Path('media') / path.relative_to(media_root),
                                  compress_type=zipfile.ZIP_STORED)
                    file_count += 1
        if lsl_root is not None and Path(lsl_root).is_dir():
            lsl_root = Path(lsl_root)
            for path in lsl_root.rglob('*'):
                if path.is_file() and path.suffix.lower() in RECORDING_SUFFIXES:
                    archive.write(path, Path('lsl_recordings') / path.relative_to(lsl_root))
                    lsl_count += 1
    return file_count, lsl_count


AUTO_PREFIX = 'eeg_backup_auto_'
UPDATE_PREFIX = 'eeg_backup_vor_update_'
RESTORE_PREFIX = 'eeg_backup_vor_einspielen_'
SERVER_PREFIX = 'eeg_backup_serverwechsel_'
WRITE_ERRORS = (OSError, sqlite3.Error, DatabaseError, portable.PortableError)


def update_prefix(version):
    safe = ''.join(char for char in str(version) if char.isalnum() or char in '.-')[:20] or 'unbekannt'
    return f'{UPDATE_PREFIX}von_{safe}_'
RESERVE_BYTES = 500 * 1024 ** 2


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
        size += tree_size(media_root)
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
            f"Delete old backups there, switch off 'Medien und Aufnahmen mitsichern' "
            f"(Administration -> Einstellungen) or choose another folder (backup.bat --output <folder>).")


def backup_folder():
    return Path(getattr(settings, 'EEG_BACKUP_DIR', '') or Path(settings.BASE_DIR).parent / 'backups')


def list_backups(folder=None):
    folder = Path(folder or backup_folder())
    if not folder.is_dir():
        return []
    entries = []
    for path in folder.glob('eeg_backup_*.zip'):
        try:
            stat = path.stat()
        except OSError:
            continue
        entries.append({'name': path.name, 'size': stat.st_size, 'mtime': stat.st_mtime,
                        'auto': path.name.startswith(AUTO_PREFIX)})
    return sorted(entries, key=lambda e: e['mtime'], reverse=True)


def prune_auto_backups(folder, keep):
    removed = 0
    for entry in [e for e in list_backups(folder) if e['auto']][max(keep, 1):]:
        try:
            (Path(folder) / entry['name']).unlink()
            removed += 1
        except OSError:
            pass
    return removed


def auto_backup_due(folder, days, now=None):
    autos = [e for e in list_backups(folder) if e['auto']]
    if not autos:
        return True
    return (now or time.time()) - autos[0]['mtime'] >= days * 86400 - 60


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
        output_dir = Path(options['output']) if options['output'] else backup_folder()
        with_media = not options['no_media']
        prefix = 'eeg_backup_'
        keep = None
        if options.get('before_update'):
            if not (Path(db_path).is_file() if db_path else connection.introspection.table_names()):
                self.stdout.write("No database yet, so there is nothing to back up before the update.")
                return
            prefix, with_media = update_prefix(options['before_update']), False
            self.stdout.write("Backup of the database before the update ...")
        if options['auto']:
            from django.db.utils import OperationalError, ProgrammingError
            from eeg_api.models import SystemSettings
            try:
                system = SystemSettings.load()
            except (OperationalError, ProgrammingError):
                self.stdout.write("Automatic backup skipped: the database is not migrated yet.")
                return
            if not system.auto_backup:
                self.stdout.write("Automatic backup is switched off (Administration -> Einstellungen).")
                return
            if not auto_backup_due(output_dir, system.auto_backup_days):
                self.stdout.write(f"Automatic backup: the last one is younger than {system.auto_backup_days} days.")
                return
            prefix, keep, with_media = AUTO_PREFIX, system.auto_backup_keep, system.auto_backup_media
            self.stdout.write("Automatic backup is being written (this may take a moment) ...")
        lsl_setting = getattr(settings, 'EEG_LSL_INCOMING_DIR', '')
        media_root = Path(settings.MEDIA_ROOT) if with_media else None
        lsl_root = Path(lsl_setting) if with_media and lsl_setting else None
        problem = space_problem(output_dir, estimated_size(db_path, media_root, lsl_root))
        if problem:
            if options['auto']:
                self.stderr.write(f"Automatic backup skipped. {problem}")
                return
            raise CommandError(problem)

        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / f"{prefix}{datetime.now():%Y-%m-%d_%H-%M-%S}.zip"
        try:
            file_count, lsl_count = write_backup(target, db_path, media_root=media_root, lsl_root=lsl_root)
        except WRITE_ERRORS as exc:
            if target.exists():
                target.unlink()
            if options['auto']:
                self.stderr.write(f"Automatic backup failed: {exc}")
                return
            raise CommandError(f"Backup failed: {exc}")

        media_info = "without media" if not with_media else f"{file_count} media files, {lsl_count} recordings"
        self.stdout.write(self.style.SUCCESS(
            f"Backup written: {target} ({format_size(os.path.getsize(target))}, database + {media_info})"))
        if keep:
            removed = prune_auto_backups(output_dir, keep)
            if removed:
                self.stdout.write(f"{removed} older automatic backup(s) removed (the newest {keep} are kept).")
