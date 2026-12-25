import os
import sys

import django
from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


def size_of(path):
    try:
        if os.path.isfile(path):
            return os.path.getsize(path)
        if not os.path.isdir(path):
            return None
        total = 0
        for base, _dirs, files in os.walk(path):
            for name in files:
                try:
                    total += os.path.getsize(os.path.join(base, name))
                except OSError:
                    pass
        return total
    except OSError:
        return None


def megabytes(size):
    return 'nicht vorhanden' if size is None else f'{size / 1e6:.1f} MB'


class Command(BaseCommand):
    help = "Technical state of the installation (no personal data) for the help package."

    def handle(self, *args, **options):
        out = self.stdout.write
        database = settings.DATABASES['default']
        out(f'Version des Programms: {settings.EEG_VERSION or "?"}')
        out(f'Installierte Fassung: {"ja" if settings.EEG_INSTALLED else "nein (Projektordner)"}')
        out(f'Datenordner: {settings.DATA_DIR or "(keiner, alles liegt im Projektordner)"}')
        out(f'Python {sys.version.split()[0]}, Django {django.get_version()}')
        if connection.vendor == 'sqlite':
            out(f'Datenbank: {database["NAME"]} ({megabytes(size_of(str(database["NAME"])))})')
        else:
            encryption = database['OPTIONS'].get('sslmode')
            out(f'Datenbank: PostgreSQL-Server (Port {database["PORT"]}, verschlüsselte Verbindung: {encryption})')
        out(f'Medien: {megabytes(size_of(str(settings.MEDIA_ROOT)))}')
        out(f'Sicherungen: {megabytes(size_of(str(settings.EEG_BACKUP_DIR)))}')
        out(f'LSL-Aufnahmen: {megabytes(size_of(str(getattr(settings, "EEG_LSL_INCOMING_DIR", "") or "")))}')
        out(f'E-Mail-Versand: {getattr(settings, "EEG_EMAIL_MODE", "?")}')
        out(f'Labornetz (EEG_LAN): {"an" if getattr(settings, "EEG_LAN", False) else "aus"}')
        out('')
        try:
            with connection.cursor() as cursor:
                if connection.vendor == 'sqlite':
                    cursor.execute('PRAGMA quick_check')
                    check = ', '.join(str(row[0]) for row in cursor.fetchall()[:5])
                    cursor.execute('PRAGMA journal_mode')
                    journal = cursor.fetchone()[0]
                    out(f'Prüfung der Datenbank (quick_check): {check}   Journal: {journal}')
                else:
                    cursor.execute('SHOW server_version')
                    out(f'Version des Datenbankservers: {cursor.fetchone()[0]}')
            executor = MigrationExecutor(connection)
            applied = executor.loader.applied_migrations
            pending = [f'{migration.app_label}.{migration.name}'
                       for migration, _backwards in executor.migration_plan(executor.loader.graph.leaf_nodes())]
            out(f'Migrationen: {len(applied)} angewendet, {len(pending)} offen')
            for name in pending[:30]:
                out(f'  offen: {name}')
            out('')
            out('Zeilen je Tabelle (nur Anzahlen):')
            for model in sorted(apps.get_models(), key=lambda entry: entry._meta.label):
                try:
                    count = model._default_manager.count()
                except Exception as exc:
                    count = f'Fehler: {type(exc).__name__}'
                out(f'  {model._meta.label}: {count}')
        except Exception as exc:
            out(f'Die Datenbank konnte nicht gelesen werden: {type(exc).__name__}: {exc}')
