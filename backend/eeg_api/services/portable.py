import os
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.management.color import no_style
from django.db import connections, models, transaction
from django.db.backends.base.operations import BaseDatabaseOperations
from django.db.migrations.loader import MigrationLoader
from django.db.models.sql import InsertQuery

BATCH = 1000
NO_WINDOW = 0x08000000
TEXT_FIELDS = (models.CharField, models.TextField, models.FileField, models.JSONField)


class PortableError(Exception):

    def __init__(self, code, message, **params):
        super().__init__(message)
        self.code = code
        self.params = params


def is_server():
    return connections['default'].vendor == 'postgresql'


def migration_targets(alias):
    loader = MigrationLoader(connections[alias])
    applied = {key for key in loader.applied_migrations if key in loader.graph.nodes}
    if set(loader.graph.leaf_nodes()) <= applied:
        return loader, None

    def has_successor(key):
        return any(child.key in applied and child.key[0] == key[0] for child in loader.graph.node_map[key].children)
    return loader, sorted(key for key in applied if not has_successor(key))


def all_models(alias=None):
    registry = apps
    if alias is not None:
        loader, targets = migration_targets(alias)
        if targets is not None:
            registry = loader.project_state(targets).apps
    chosen, seen = [], set()
    for model in registry.get_models(include_auto_created=True):
        meta = model._meta
        if meta.proxy or not meta.managed or meta.db_table in seen:
            continue
        seen.add(meta.db_table)
        chosen.append(model)
    return chosen


def manage(arguments, environment, timeout=600):
    command = [sys.executable, str(Path(settings.BASE_DIR) / 'manage.py'), *arguments]
    options = {'creationflags': NO_WINDOW} if os.name == 'nt' else {}
    result = subprocess.run(command, cwd=str(settings.BASE_DIR), env={**os.environ, 'PYTHONIOENCODING': 'utf-8', **environment},
                            capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL, **options)
    if result.returncode != 0:
        lines = (result.stdout + b'\n' + result.stderr).decode('utf-8', 'replace').strip().splitlines()
        raise PortableError('command', ' '.join(line.strip() for line in lines[-3:])[:500] or f'{arguments[0]} failed')
    return result.stdout.decode('utf-8', 'replace')


def migrate_sqlite(path, targets=None):
    environment = {'EEG_DB_PATH': str(path)}
    if targets is None:
        manage(['migrate', '--no-input'], environment)
        return
    for app, name in targets:
        manage(['migrate', app, name, '--no-input'], environment)


@contextmanager
def sqlite_alias(path, alias='portable'):
    connections.settings[alias] = {
        **connections.settings['default'], 'ENGINE': 'django.db.backends.sqlite3', 'NAME': str(path),
        'HOST': '', 'PORT': '', 'USER': '', 'PASSWORD': '', 'CONN_MAX_AGE': 0, 'CONN_HEALTH_CHECKS': False,
        'OPTIONS': {'timeout': 20},
    }
    try:
        yield alias
    finally:
        try:
            connections[alias].close()
            del connections[alias]
        except AttributeError:
            pass
        connections.settings.pop(alias, None)


def _columns(model):
    return [field for field in model._meta.local_concrete_fields if not field.generated]


def count_rows(alias, chosen=None):
    counts = {}
    with connections[alias].cursor() as cursor:
        quote = connections[alias].ops.quote_name
        for model in chosen or all_models():
            cursor.execute(f'SELECT COUNT(*) FROM {quote(model._meta.db_table)}')
            counts[model._meta.label] = cursor.fetchone()[0]
    return counts


def _find(cursor, model, field, condition):
    quote = connections['default'].ops.quote_name
    table, column = quote(model._meta.db_table), quote(field.column)
    cursor.execute(f'SELECT COUNT(*) FROM {table} WHERE {condition.format(column=column)}')
    return cursor.fetchone()[0]


def problems_for_server(alias):
    found = []
    ranges = BaseDatabaseOperations.integer_field_ranges
    with connections[alias].cursor() as cursor:
        for model in all_models():
            for field in _columns(model):
                kind = field.get_internal_type()
                if isinstance(field, TEXT_FIELDS):
                    limit = getattr(field, 'max_length', None)
                    if limit and not isinstance(field, models.TextField):
                        amount = _find(cursor, model, field, f'length({{column}}) > {int(limit)}')
                        if amount:
                            found.append({'table': model._meta.label, 'field': field.name, 'kind': 'too_long',
                                          'limit': limit, 'count': amount})
                    broken = 'instr({column}, char(0)) > 0'
                    if isinstance(field, models.JSONField):
                        broken = "instr({column}, '\\u0000') > 0"
                    amount = _find(cursor, model, field, broken)
                    if amount:
                        found.append({'table': model._meta.label, 'field': field.name, 'kind': 'null_character', 'count': amount})
                elif isinstance(field, models.IntegerField):
                    low, high = ranges.get(kind, (None, None))
                    if low is None:
                        continue
                    amount = _find(cursor, model, field, f'{{column}} < {int(low)} OR {{column}} > {int(high)}')
                    if amount:
                        found.append({'table': model._meta.label, 'field': field.name, 'kind': 'number', 'count': amount})
    return found


def describe_problems(found):
    return '; '.join(f"{entry['table']}.{entry['field']}: {entry['kind']} ({entry['count']})" for entry in found[:10])


def _empty(alias, chosen):
    connection = connections[alias]
    quote = connection.ops.quote_name
    tables = [quote(model._meta.db_table) for model in chosen]
    with connection.cursor() as cursor:
        if connection.vendor == 'postgresql':
            cursor.execute(f'TRUNCATE {", ".join(tables)} RESTART IDENTITY')
        else:
            for table in tables:
                cursor.execute(f'DELETE FROM {table}')


def _copy_table(model, source, target):
    fields = _columns(model)
    names = [field.attname for field in fields]
    copied = 0
    batch = []

    def write():
        query = InsertQuery(model)
        query.insert_values(fields, batch, raw=True)
        query.get_compiler(using=target).execute_sql()

    rows = model._base_manager.using(source).order_by(model._meta.pk.attname).values_list(*names)
    size = max(1, min(BATCH, connections[target].ops.bulk_batch_size(fields, range(BATCH)) or BATCH))
    for row in rows.iterator(chunk_size=BATCH):
        batch.append(model(**dict(zip(names, row))))
        if len(batch) >= size:
            write()
            copied += len(batch)
            batch.clear()
    if batch:
        write()
        copied += len(batch)
    return copied


def copy_all(source, target, log=lambda text: None):
    chosen = all_models(source)
    snapshot = connections[source].vendor == 'postgresql' and not connections[source].in_atomic_block
    with transaction.atomic(using=source), transaction.atomic(using=target):
        if snapshot:
            with connections[source].cursor() as cursor:
                cursor.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        expected = count_rows(source, chosen)
        _empty(target, chosen)
        for model in chosen:
            try:
                copied = _copy_table(model, source, target)
            except Exception as exc:
                raise PortableError('copy', f'{model._meta.label}: {exc}', table=model._meta.label)
            if copied > 10000:
                log(f'  {model._meta.label}: {copied}')
        with connections[target].cursor() as cursor:
            for statement in connections[target].ops.sequence_reset_sql(no_style(), chosen):
                cursor.execute(statement)
        connections[target].check_constraints()
        arrived = count_rows(target, chosen)
        different = [label for label, amount in expected.items() if arrived.get(label) != amount]
        if different:
            raise PortableError('count', f'Not every row arrived: {", ".join(different[:5])}', tables=different[:5])
    return expected


def export_sqlite(path, log=lambda text: None):
    path = Path(path)
    if path.exists():
        path.unlink()
    migrate_sqlite(path, migration_targets('default')[1])
    with sqlite_alias(path) as alias:
        with connections[alias].cursor() as cursor:
            cursor.execute('PRAGMA foreign_keys = OFF')
        counts = copy_all('default', alias, log=log)
        with connections[alias].cursor() as cursor:
            cursor.execute('PRAGMA journal_mode = DELETE')
    return counts


def import_sqlite(path, log=lambda text: None):
    with tempfile.TemporaryDirectory(prefix='eeg_portable_', ignore_cleanup_errors=True) as folder:
        import sqlite3
        copy = Path(folder) / 'db.sqlite3'
        source, target = sqlite3.connect(str(path)), sqlite3.connect(copy)
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()
        migrate_sqlite(copy)
        with sqlite_alias(copy) as alias:
            found = problems_for_server(alias)
            if found:
                text = f'Some values do not fit into the server database: {describe_problems(found)}'
                raise PortableError('does_not_fit', text, problems=found[:20])
            counts = copy_all(alias, 'default', log=log)
    ContentType.objects.clear_cache()
    return counts
