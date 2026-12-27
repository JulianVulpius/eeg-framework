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
        return 'nicht vorhanden'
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
            self.stdout.write(f'Die Datenbank konnte nicht gelesen werden: {type(exc).__name__}: {exc}')

    def _program(self):
        out = self.stdout.write
        database = settings.DATABASES['default']
        out(f'Version des Programms: {settings.EEG_VERSION or "?"}')
        out(f'Installierte Fassung: {"ja" if settings.EEG_INSTALLED else "nein (Projektordner)"}')
        out(f'Datenordner: {settings.DATA_DIR or "(keiner, alles liegt im Projektordner)"}')
        out(f'Python {sys.version.split()[0]}, Django {django.get_version()}')
        if connection.vendor == 'sqlite':
            out(f'Datenbank: {database["NAME"]} ({size_text(database["NAME"])})')
        else:
            encryption = database['OPTIONS'].get('sslmode')
            out(f'Datenbank: PostgreSQL-Server (Port {database["PORT"]}, verschlüsselte Verbindung: {encryption})')
        out(f'Medien: {size_text(settings.MEDIA_ROOT)}')
        out(f'Sicherungen: {size_text(settings.EEG_BACKUP_DIR)}')
        out(f'LSL-Aufnahmen: {size_text(settings.EEG_LSL_INCOMING_DIR)}')
        out(f'E-Mail-Versand: {settings.EEG_EMAIL_MODE}')
        out(f'Labornetz (EEG_LAN): {"an" if settings.EEG_LAN else "aus"}')

    def _database(self):
        with connection.cursor() as cursor:
            if connection.vendor == 'sqlite':
                cursor.execute('PRAGMA quick_check')
                check = ', '.join(str(row[0]) for row in cursor.fetchall()[:5])
                cursor.execute('PRAGMA journal_mode')
                journal = cursor.fetchone()[0]
                self.stdout.write(f'Prüfung der Datenbank (quick_check): {check}   Journal: {journal}')
            else:
                cursor.execute('SHOW server_version')
                self.stdout.write(f'Version des Datenbankservers: {cursor.fetchone()[0]}')

    def _migrations(self):
        executor = MigrationExecutor(connection)
        pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
        self.stdout.write(f'Migrationen: {len(executor.loader.applied_migrations)} angewendet, {len(pending)} offen')
        for migration, _backwards in pending[:30]:
            self.stdout.write(f'  offen: {migration.app_label}.{migration.name}')

    def _rows(self):
        self.stdout.write('')
        self.stdout.write('Zeilen je Tabelle (nur Anzahlen):')
        for model in sorted(apps.get_models(), key=lambda entry: entry._meta.label):
            try:
                count = model._default_manager.count()
            except Exception as exc:
                count = f'Fehler: {type(exc).__name__}'
            self.stdout.write(f'  {model._meta.label}: {count}')
