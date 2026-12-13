import shutil
import socket
import sqlite3
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

DB_ENTRY = 'backend/db.sqlite3'


def server_running(port=8000):
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=0.5):
            return True
    except OSError:
        return False


def backups(folder):
    try:
        return sorted(Path(folder).glob('eeg_backup_*.zip'), key=lambda path: path.stat().st_mtime, reverse=True)
    except OSError:
        return []


def find_archive(name, folder):
    path = Path(name)
    if path.is_file():
        return path
    inside = Path(folder) / path.name
    return inside if path.parent == Path('.') and inside.is_file() else path


def safe_member(name: str, prefix: str):
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0] != prefix or name.endswith('/'):
        return None
    rest = path.parts[1:]
    return Path(*rest) if rest else None


def restore(archive_path, db_path, media_root, lsl_root, stamp=None, log=print):
    stamp = stamp or datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    db_path, media_root = Path(db_path), Path(media_root)
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        if DB_ENTRY not in names:
            raise CommandError('This zip is no backup of the app (backend/db.sqlite3 is missing).')
        media_members = [(n, safe_member(n, 'media')) for n in names]
        media_members = [(n, rel) for n, rel in media_members if rel is not None]
        lsl_members = [(n, safe_member(n, 'lsl_recordings')) for n in names]
        lsl_members = [(n, rel) for n, rel in lsl_members if rel is not None and rel.suffix.lower() == '.xdf']

        result = {'db_backup': None, 'media_backup': None, 'media_files': 0, 'xdf_files': 0}
        if db_path.exists():
            keep = db_path.with_name(f'db_before_restore_{stamp}.sqlite3')
            source, target = sqlite3.connect(db_path), sqlite3.connect(keep)
            try:
                source.backup(target)
            finally:
                target.close()
                source.close()
            result['db_backup'] = str(keep)
            log(f'Current database kept as {keep.name}')
        for suffix in ('', '-wal', '-shm'):
            candidate = Path(f'{db_path}{suffix}')
            if candidate.exists():
                candidate.unlink()
        with archive.open(DB_ENTRY) as source, open(db_path, 'wb') as target:
            shutil.copyfileobj(source, target)
        log(f'Database restored: {db_path}')
        if media_members:
            if media_root.exists():
                moved = media_root.with_name(f'{media_root.name}_before_restore_{stamp}')
                media_root.rename(moved)
                result['media_backup'] = str(moved)
                log(f'Current media folder kept as {moved.name}')
            for name, rel in media_members:
                target = media_root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(name) as source, open(target, 'wb') as out:
                    shutil.copyfileobj(source, out)
            result['media_files'] = len(media_members)
            log(f'{len(media_members)} media files restored')
        if lsl_members and lsl_root:
            for name, rel in lsl_members:
                target = Path(lsl_root) / rel
                if target.exists():
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(name) as source, open(target, 'wb') as out:
                    shutil.copyfileobj(source, out)
                result['xdf_files'] += 1
            log(f"{result['xdf_files']} XDF files added to the LSL folder")
    return result


class Command(BaseCommand):
    help = "Restores a backup zip of backup_data (database, media, XDF files); keeps the current state."

    def add_arguments(self, parser):
        parser.add_argument('archive', nargs='?', default='',
                            help='The backup zip: a path or the name of a backup in the backup folder. '
                                 'Without it the backups are listed.')
        parser.add_argument('--yes', action='store_true', help='Do not ask before restoring.')
        parser.add_argument('--force', action='store_true', help='Restore even if the backend seems to run.')
        parser.add_argument('--pending', action='store_true',
                            help='Carry out a restore ordered in the app (start of the app; nothing without an order).')

    def handle(self, *args, **options):
        db_settings = settings.DATABASES['default']
        if 'sqlite3' not in db_settings['ENGINE']:
            raise CommandError('restore_backup only supports the SQLite database.')
        folder = Path(settings.EEG_BACKUP_DIR)
        if options['pending']:
            from eeg_api.services.backups import PENDING, carry_out_pending
            if not (folder / PENDING).exists():
                return
            if server_running() and not options['force']:
                self.stdout.write('A restore is ordered, but the backend still runs (port 8000) - it waits for the '
                                  'next start.')
                return
            self.stdout.write('A restore was ordered in the app - it is carried out now ...')
            result = carry_out_pending(log=self.stdout.write)
            if result and result.get('ok'):
                self.stdout.write(self.style.SUCCESS('Backup restored. The app starts with it.'))
            elif result:
                self.stderr.write('The restore did not work; the app starts with the database it had. '
                                  'Details: Verwaltung -> Sicherungen.')
            return
        if not options['archive']:
            found = backups(folder)
            self.stdout.write(f'Backups in {folder}:')
            for path in found:
                self.stdout.write(f'  {path.name}   ({path.stat().st_size / 1e6:.1f} MB)')
            if not found:
                self.stdout.write('  (none yet - backup.bat makes one)')
            self.stdout.write('\nRestore one of them:  restore.bat <name of the backup>')
            return
        archive = find_archive(options['archive'], folder)
        if not archive.is_file():
            raise CommandError(f'File not found: {archive}')
        try:
            zipfile.ZipFile(archive).close()
        except zipfile.BadZipFile:
            raise CommandError(f'Not a zip file: {archive}')
        if server_running() and not options['force']:
            raise CommandError('The backend still seems to run (port 8000 answers). Close its window first '
                               '(or add --force if port 8000 belongs to another program).')
        if not options['yes']:
            answer = input(f'Restore {archive.name}? The current state is kept as a copy. [y/N] ')
            if answer.strip().lower() not in ('y', 'yes', 'j', 'ja'):
                self.stdout.write('Nothing changed.')
                return
        lsl_root = getattr(settings, 'EEG_LSL_INCOMING_DIR', '') or None
        result = restore(archive, db_settings['NAME'], settings.MEDIA_ROOT, lsl_root, log=self.stdout.write)
        self.stdout.write(self.style.SUCCESS(
            'Backup restored. Next: python manage.py migrate (if the backup is older than the program), then start.'))
        if result['db_backup'] or result['media_backup']:
            self.stdout.write('The previous state can be deleted once everything works: '
                              + ', '.join(Path(p).name for p in (result['db_backup'], result['media_backup']) if p))
