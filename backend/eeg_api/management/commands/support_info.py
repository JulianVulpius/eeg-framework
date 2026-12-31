import os
import sys

import django
from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from eeg_api.management.commands.backup_data import tree_size


def size_text(path):
    if not os.path.exists(path):
        return 'does not exist'
    size = os.path.getsize(path) if os.path.isfile(path) else tree_size(path)
    return f'{size / 1e6:.1f} MB'


class Command(BaseCommand):
    help = "Technical state of the installation (no personal data) for the help package."

    def handle(self, *args, **options):
        self._program()
        self.stdout.write('')
        try:
            self._database()
            self._migrations()
            self._rows()
        except Exception as exc:
            self.stdout.write(f'The database could not be read: {type(exc).__name__}: {exc}')

    def _program(self):
        out = self.stdout.write
        database = settings.DATABASES['default']
        out(f'Version of the program: {settings.EEG_VERSION or "?"}')
        out(f'Installed copy: {"yes" if settings.EEG_INSTALLED else "no (project folder)"}')
        out(f'Data folder: {settings.DATA_DIR or "(none, everything is in the project folder)"}')
        out(f'Python {sys.version.split()[0]}, Django {django.get_version()}')
        if connection.vendor == 'sqlite':
            out(f'Database: {database["NAME"]} ({size_text(database["NAME"])})')
        else:
            encryption = database['OPTIONS'].get('sslmode')
            out(f'Database: PostgreSQL server (port {database["PORT"]}, encrypted connection: {encryption})')
        out(f'Media: {size_text(settings.MEDIA_ROOT)}')
        out(f'Backups: {size_text(settings.EEG_BACKUP_DIR)}')
        out(f'LSL recordings: {size_text(settings.EEG_LSL_INCOMING_DIR)}')
        out(f'E-mail delivery: {settings.EEG_EMAIL_MODE}')
        out(f'Lab network (EEG_LAN): {"on" if settings.EEG_LAN else "off"}')

    def _database(self):
        with connection.cursor() as cursor:
            if connection.vendor == 'sqlite':
                cursor.execute('PRAGMA quick_check')
                check = ', '.join(str(row[0]) for row in cursor.fetchall()[:5])
                cursor.execute('PRAGMA journal_mode')
                journal = cursor.fetchone()[0]
                self.stdout.write(f'Check of the database (quick_check): {check}   journal: {journal}')
            else:
                cursor.execute('SHOW server_version')
                self.stdout.write(f'Version of the database server: {cursor.fetchone()[0]}')

    def _migrations(self):
        executor = MigrationExecutor(connection)
        pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
        self.stdout.write(f'Migrations: {len(executor.loader.applied_migrations)} applied, {len(pending)} open')
        for migration, _backwards in pending[:30]:
            self.stdout.write(f'  open: {migration.app_label}.{migration.name}')

    def _rows(self):
        self.stdout.write('')
        self.stdout.write('Rows per table (numbers only):')
        for model in sorted(apps.get_models(), key=lambda entry: entry._meta.label):
            try:
                count = model._default_manager.count()
            except Exception as exc:
                count = f'error: {type(exc).__name__}'
            self.stdout.write(f'  {model._meta.label}: {count}')
