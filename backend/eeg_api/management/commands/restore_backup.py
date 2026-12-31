import os
import shutil
import socket
import sqlite3
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.migrations.loader import MigrationLoader

from eeg_api.services.file_kinds import RECORDING_SUFFIXES, ZIP_PROBLEMS
from eeg_api.services.system import portable, server_link
from eeg_api.services.system.backups import PENDING, carry_out_pending, take_back_unfinished
from eeg_api.management.commands import backup_data

DB_ENTRY = 'backend/db.sqlite3'
UNPACKED_PREFIX = 'db_unpacked_'
ABANDONED_SUFFIX = '.abandoned'


class RestoreRefused(CommandError):

    def __init__(self, code, text):
        super().__init__(text)
        self.code = code


def server_running(port=8000):
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=0.5):
            return True
    except OSError:
        return False


def find_archive(name, folder):
    path = Path(name)
    if path.is_file():
        return path
    inside = Path(folder) / path.name
    return inside if path.parent == Path('.') and inside.is_file() else path


def safe_member(name: str, prefix: str):
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0] != prefix \
            or name.endswith('/') or ':' in name or '\\' in name:
        return None
    rest = path.parts[1:]
    return Path(*rest) if rest else None


def keep_server_state(stamp, log):
    folder = backup_data.backup_folder()
    folder.mkdir(parents=True, exist_ok=True)
    keep = folder / f'{backup_data.RESTORE_PREFIX}{stamp}.zip'
    backup_data.write_backup(keep, None)
    log(f'Current database of the server kept as {keep.name}')
    return keep


def extract(archive, name, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    with archive.open(name) as source, open(target, 'wb') as out:
        shutil.copyfileobj(source, out)


def check_space(archive, members, folder, extra=0):
    needed = sum(archive.getinfo(name).file_size for name, _rel in members) + extra
    free = backup_data.free_space(folder)
    if free is not None and free < needed:
        raise CommandError(f'Not enough free disk space for the restore: {backup_data.format_size(needed)} are needed, '
                           f'{backup_data.format_size(free)} are free. Nothing was changed.')


def from_newer_program(database):
    if not database.execute("SELECT 1 FROM sqlite_master WHERE name = 'django_migrations'").fetchone():
        return False
    known = {name for app, name in MigrationLoader(None).disk_migrations if app == 'eeg_api'}
    applied = {name for (name,) in database.execute("SELECT name FROM django_migrations WHERE app = 'eeg_api'")}
    return not applied <= known


def unpack_database(archive, target):
    is_newer = False
    try:
        extract(archive, DB_ENTRY, target)
        connection = sqlite3.connect(target)
        try:
            state = connection.execute('PRAGMA quick_check(1)').fetchone()[0]
            if state == 'ok':
                is_newer = from_newer_program(connection)
        finally:
            connection.close()
    except (sqlite3.Error, *ZIP_PROBLEMS) as exc:
        raise CommandError(f'The database in this backup is damaged ({exc}). Nothing was changed.')
    if state != 'ok':
        raise CommandError(f'The database in this backup is damaged ({state}). Nothing was changed.')
    if is_newer:
        raise RestoreRefused('newer', 'This backup comes from a newer version of the program. Please update the program first. '
                                      'Nothing was changed.')


def keep_database_file(db_path, stamp, log):
    if not db_path.exists():
        return None
    keep = db_path.with_name(f'db_before_restore_{stamp}.sqlite3')
    portable.copy_sqlite(db_path, keep)
    log(f'Current database kept as {keep.name}')
    return str(keep)


def swap_database_file(unpacked, db_path, log):
    os.replace(unpacked, db_path)
    for suffix in ('-wal', '-shm'):
        Path(f'{db_path}{suffix}').unlink(missing_ok=True)
    log(f'Database restored: {db_path}')


def restore_server_database(archive, stamp, log, forced=False, before_commit=lambda: None):
    others = [] if forced else server_link.others_active()
    if others:
        raise CommandError('Other computers still work with the server: '
                           + ', '.join(sorted({entry['computer'] for entry in others})) + '. Close the program there first.')
    with tempfile.TemporaryDirectory(prefix='eeg_restore_', ignore_cleanup_errors=True) as folder:
        extracted = Path(folder) / 'db.sqlite3'
        unpack_database(archive, extracted)
        kept = str(keep_server_state(stamp, log)) if server_link.has_content() else None
        try:
            with transaction.atomic():
                counts = portable.import_sqlite(extracted, log=log)
                before_commit()
        except portable.PortableError as exc:
            raise CommandError(f'The backup could not be brought to the server; nothing was changed there. {exc}')
    log(f'Database restored on the server: {sum(counts.values())} rows in {len(counts)} tables, counted and complete')
    return kept


def restore(archive_path, db_path, media_root, lsl_root, stamp=None, log=print, forced=False):
    stamp = stamp or datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    db_path = Path(db_path) if db_path else None
    with zipfile.ZipFile(archive_path) as archive:
        if DB_ENTRY not in archive.namelist():
            raise CommandError('This zip is no backup of the app (backend/db.sqlite3 is missing).')
        media = _members(archive, 'media')
        recordings = _missing_recordings(archive, Path(lsl_root)) if lsl_root else []

        def unpack_recordings():
            if recordings:
                check_space(archive, recordings, Path(lsl_root))
                for name, place in recordings:
                    extract(archive, name, _unfinished(Path(lsl_root) / place))
        try:
            db_backup, media_backup = _swap_data(archive, media, db_path, Path(media_root), stamp, log, forced,
                                                 unpack_recordings)
        except BaseException:
            for _name, place in recordings:
                _unfinished(Path(lsl_root) / place).unlink(missing_ok=True)
            raise
        if media:
            log(f'{len(media)} media files restored')
        if recordings:
            _add_recordings(recordings, Path(lsl_root), log)
    return {'db_backup': db_backup, 'media_backup': media_backup, 'media_files': len(media), 'xdf_files': len(recordings)}


def _members(archive, folder):
    places = [(name, safe_member(name, folder)) for name in archive.namelist()]
    return [(name, place) for name, place in places if place is not None]


def _missing_recordings(archive, folder):
    return [(name, place) for name, place in _members(archive, 'lsl_recordings')
            if place.suffix.lower() in RECORDING_SUFFIXES and not (folder / place).exists()]


def _media_beside(media_root, stamp):
    return (media_root.with_name(f'{media_root.name}_restore_{stamp}'),
            media_root.with_name(f'{media_root.name}_before_restore_{stamp}'))


def _put_media_back(media_root, stamp):
    new_media, kept_media = _media_beside(media_root, stamp)
    if kept_media.exists():
        if media_root.exists():
            media_root.rename(new_media)
        kept_media.rename(media_root)


def take_back(unpacked_db, media_root):
    abandoned = unpacked_db.with_suffix(ABANDONED_SUFFIX)
    try:
        os.replace(unpacked_db, abandoned)
    except PermissionError:
        abandoned.touch()
        raise
    stamp = abandoned.stem.removeprefix(UNPACKED_PREFIX)
    shutil.rmtree(_media_beside(media_root, stamp)[0], ignore_errors=True)
    _put_media_back(media_root, stamp)
    abandoned.unlink(missing_ok=True)


def _swap_data(archive, media, db_path, media_root, stamp, log, forced, last_check):
    new_db = db_path.with_name(f'{UNPACKED_PREFIX}{stamp}.sqlite3') if db_path is not None else None
    abandoned = new_db and new_db.with_suffix(ABANDONED_SUFFIX)
    new_media, kept_media = _media_beside(media_root, stamp)

    def swap_media():
        last_check()
        if media and media_root.exists():
            media_root.rename(kept_media)
            log(f'Current media folder kept as {kept_media.name}')
        if media:
            new_media.rename(media_root)

    try:
        if new_db is not None:
            check_space(archive, [(DB_ENTRY, None)], db_path.parent, db_path.stat().st_size if db_path.exists() else 0)
            unpack_database(archive, new_db)
        check_space(archive, media, media_root.parent)
        for name, place in media:
            extract(archive, name, new_media / place)

        if new_db is None:
            db_backup = restore_server_database(archive, stamp, log, forced=forced, before_commit=swap_media)
        elif abandoned.exists() or not new_db.exists():
            raise RestoreRefused('interrupted', 'The app was started again meanwhile. Nothing was changed.')
        else:
            db_backup = keep_database_file(db_path, stamp, log)
            swap_media()
            swap_database_file(new_db, db_path, log)
        return db_backup, str(kept_media) if kept_media.exists() else None
    except BaseException:
        _put_media_back(media_root, stamp)
        raise
    finally:
        if new_db is not None:
            new_db.unlink(missing_ok=True)
            abandoned.unlink(missing_ok=True)
        shutil.rmtree(new_media, ignore_errors=True)


def _unfinished(target):
    return target.with_name(f'{target.name}{backup_data.PART_SUFFIX}')


def _add_recordings(recordings, folder, log):
    for _name, place in recordings:
        os.replace(_unfinished(folder / place), folder / place)
    log(f'{len(recordings)} recordings added to the LSL folder')


class Command(BaseCommand):
    help = "Restores a backup zip of backup_data (database, media, recordings); keeps the current state."

    def add_arguments(self, parser):
        parser.add_argument('archive', nargs='?', default='',
                            help='The backup zip: a path or the name of a backup in the backup folder. '
                                 'Without it the backups are listed.')
        parser.add_argument('--yes', action='store_true', help='Do not ask before restoring.')
        parser.add_argument('--force', action='store_true', help='Restore even if the backend seems to run.')
        parser.add_argument('--pending', action='store_true',
                            help='Carry out a restore scheduled in the app (the start of the app does this by itself).')

    def handle(self, *args, **options):
        folder = Path(settings.EEG_BACKUP_DIR)
        if options['pending']:
            self._carry_out_order(folder, forced=options['force'])
        elif options['archive']:
            self._restore(find_archive(options['archive'], folder), forced=options['force'], ask=not options['yes'])
        else:
            self._list(folder)

    def _carry_out_order(self, folder, forced):
        take_back_unfinished(log=self.stdout.write)
        if not (folder / PENDING).exists():
            return
        if server_running() and not forced:
            self.stdout.write('A restore is scheduled, but the backend still runs (port 8000). It waits for the next start.')
            return
        self.stdout.write('A restore was scheduled in the app. It is carried out now ...')
        result = carry_out_pending(log=self.stdout.write)
        if result and result.get('ok'):
            self.stdout.write(self.style.SUCCESS('Backup restored. The app starts with it.'))
        elif result:
            raise CommandError('The restore did not work; the app starts with the database it had. '
                               'Details: Administration -> Backups.')

    def _list(self, folder):
        found = backup_data.list_backups(folder)
        self.stdout.write(f'Backups in {folder}:')
        for entry in found:
            self.stdout.write(f"  {entry['name']}   ({entry['size'] / 1e6:.1f} MB)")
        if not found:
            self.stdout.write('  (none yet, scripts\\backup.bat makes one)')
        self.stdout.write('\nRestore one of them:  scripts\\restore.bat <name of the backup>')

    def _restore(self, archive, forced, ask):
        self._check(archive, forced)
        if ask:
            answer = input(f'Restore {archive.name}? The current state is kept as a copy. [y/N] ')
            if answer.strip().lower() not in ('y', 'yes'):
                self.stdout.write('Nothing changed.')
                return
        take_back_unfinished(log=self.stdout.write)
        result = restore(archive, backup_data.database_source(), settings.MEDIA_ROOT, settings.EEG_LSL_INCOMING_DIR,
                         log=self.stdout.write, forced=forced)
        self.stdout.write(self.style.SUCCESS(
            'Backup restored. Next: python manage.py migrate (if the backup is older than the program), then start.'))
        kept = [Path(path).name for path in (result['db_backup'], result['media_backup']) if path]
        if kept:
            self.stdout.write('The previous state can be deleted once everything works: ' + ', '.join(kept))

    @staticmethod
    def _check(archive, forced):
        if not archive.is_file():
            raise CommandError(f'File not found: {archive}')
        try:
            zipfile.ZipFile(archive).close()
        except zipfile.BadZipFile:
            raise CommandError(f'Not a zip file: {archive}')
        if server_running() and not forced:
            raise CommandError('The backend still seems to run (port 8000 answers). Close its window first '
                               '(or add --force if port 8000 belongs to another program).')
