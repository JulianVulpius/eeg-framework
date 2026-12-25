import os
import tempfile
from datetime import datetime
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.db import connections
from django.utils import timezone

from core import server_mode

VERSION_TABLE = 'eeg_framework_server'
CONTENT_MODELS = {'sessions': 'Session', 'subjects': 'SubjectProfile', 'studies': 'Event', 'forms': 'MetaDataGroup',
                  'stimuli': 'Stimulus'}
ACTIONS = ('transfer', 'connect', 'local')


class ServerError(Exception):

    def __init__(self, code, message, **params):
        super().__init__(message)
        self.code = code
        self.params = params


def driver_available():
    try:
        import psycopg  # noqa: F401
    except ImportError:
        return False
    return True


def _driver():
    try:
        import psycopg
    except ImportError as exc:
        raise ServerError('driver', f'The PostgreSQL driver is missing: {exc}')
    return psycopg


def _reason(exc, connection):
    text = str(exc).strip()
    low = text.lower()
    state = getattr(exc, 'sqlstate', None) or ''
    is_refused = state in ('28P01', '28000') and 'pg_hba' not in low
    if is_refused or 'password authentication failed' in low or 'no password supplied' in low:
        code = 'password'
    elif 'pg_hba' in low:
        code = 'access'
    elif state == '3D000' or ('database "' in low and 'does not exist' in low):
        code = 'database'
    elif 'ssl' in low and connection['sslmode'] == 'require':
        code = 'ssl'
    elif 'role "' in low and 'does not exist' in low:
        code = 'password'
    else:
        code = 'host'
    return ServerError(code, text[:400], host=connection['host'], port=connection['port'], name=connection['name'],
                       user=connection['user'])


def connect(connection, **changes):
    psycopg = _driver()
    values = {**connection, **changes}
    try:
        return psycopg.connect(host=values['host'], port=values['port'], dbname=values['name'], user=values['user'],
                               password=values['password'], sslmode=values['sslmode'], connect_timeout=5, autocommit=True,
                               application_name=f'{server_mode.APP_NAME} (Prüfung)'.encode('ascii', 'replace').decode('ascii'))
    except psycopg.Error as exc:
        raise _reason(exc, values)


def table_of(model):
    return apps.get_model('eeg_api', model)._meta.db_table


def _exists(cursor, table):
    cursor.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public' AND table_name = %s", [table])
    return bool(cursor.fetchone()[0])


def _content(cursor):
    counts = {}
    for key, model in CONTENT_MODELS.items():
        cursor.execute(f'SELECT COUNT(*) FROM "{table_of(model)}"')
        counts[key] = cursor.fetchone()[0]
    return counts


def _version(cursor):
    if not _exists(cursor, VERSION_TABLE):
        return ''
    cursor.execute(f"SELECT value FROM {VERSION_TABLE} WHERE key = 'version'")
    row = cursor.fetchone()
    return row[0] if row else ''


def _computers(cursor, own=None):
    cursor.execute("SELECT application_name, COALESCE(host(client_addr), ''), MIN(backend_start) FROM pg_stat_activity "
                   "WHERE datname = current_database() AND application_name LIKE %s GROUP BY 1, 2 ORDER BY 1",
                   [f'{server_mode.APP_NAME} %'])
    rows = cursor.fetchall()
    cursor.execute("SELECT COALESCE(host(inet_client_addr()), '')")
    here = cursor.fetchone()[0]
    found = []
    for name, address, since in rows:
        parts = name[len(server_mode.APP_NAME):].strip().split(' ', 1)
        if len(parts) != 2 or parts[0].startswith('('):
            continue
        found.append({'version': parts[0], 'computer': parts[1], 'address': address,
                      'since': since.isoformat() if since else None, 'own': name == own and address == here})
    return found


def media_folder(path):
    path = str(path or '').strip()
    if not path:
        raise ServerError('folder_missing', 'The shared folder for files is missing.')
    folder = Path(path)
    if not folder.is_absolute():
        raise ServerError('folder_relative', 'The shared folder needs a full path.', path=path)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder, prefix='.eeg-check-') as probe:
            probe.write(b'ok')
    except OSError as exc:
        raise ServerError('folder', str(exc)[:300], path=path)
    return folder


def test(connection):
    if not connection['host']:
        raise ServerError('host_missing', 'The address of the server is missing.')
    with connect(connection) as link, link.cursor() as cursor:
        cursor.execute('SHOW server_version')
        server_version = cursor.fetchone()[0].split(' ')[0]
        cursor.execute('SELECT COALESCE((SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()), false)')
        encrypted = bool(cursor.fetchone()[0])
        cursor.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public'")
        tables = cursor.fetchone()[0]
        cursor.execute("SELECT has_schema_privilege(current_user, 'public', 'CREATE')")
        if not cursor.fetchone()[0]:
            raise ServerError('rights', 'The user may not create tables in this database.', user=connection['user'],
                              name=connection['name'])
        state, version, content = 'empty', '', None
        if tables:
            state = 'framework' if _exists(cursor, table_of('Session')) else 'other'
        if state == 'framework':
            version, content = _version(cursor), _content(cursor)
            if not any(content.values()):
                state = 'empty'
        computers = _computers(cursor)
    media_folder(connection['media_root'])
    return {'server_version': server_version, 'encrypted': encrypted, 'state': state, 'version': version,
            'content': content, 'computers': computers}


def prepare(connection, admin_user, admin_password):
    from psycopg import sql
    if not connection['password']:
        raise ServerError('password_empty', 'Choose a password for the database user first.')
    psycopg = _driver()
    done = {'user': False, 'database': False}
    name, user, password = connection['name'], connection['user'], connection['password']
    with connect(connection, name='postgres', user=admin_user, password=admin_password) as link, link.cursor() as cursor:
        try:
            cursor.execute('SELECT 1 FROM pg_roles WHERE rolname = %s', [user])
            verb = 'ALTER' if cursor.fetchone() else 'CREATE'
            if user == admin_user:
                raise ServerError(
                    'same_user', 'Choose a user of its own for the framework, not the administrator of the database.'
                )
            cursor.execute(sql.SQL(verb + ' ROLE {} LOGIN PASSWORD {}').format(sql.Identifier(user), sql.Literal(password)))
            done['user'] = True
            cursor.execute('SELECT 1 FROM pg_database WHERE datname = %s', [name])
            if not cursor.fetchone():
                cursor.execute(sql.SQL("CREATE DATABASE {} OWNER {} ENCODING 'UTF8' TEMPLATE template0").format(
                    sql.Identifier(name), sql.Identifier(user)))
                done['database'] = True
        except psycopg.Error as exc:
            raise ServerError('prepare', str(exc).strip()[:400])
    return done


def _own_name():
    return server_mode.application_name(settings.EEG_VERSION)


def computers():
    if not settings.EEG_SERVER:
        return []
    with connections['default'].cursor() as cursor:
        return _computers(cursor, _own_name())


def has_content():
    with connections['default'].cursor() as cursor:
        return any(_content(cursor).values())


def others_active():
    return [entry for entry in computers() if not entry['own']]


def stored_version():
    with connections['default'].cursor() as cursor:
        return _version(cursor)


def store_version(version):
    with connections['default'].cursor() as cursor:
        cursor.execute(f'CREATE TABLE IF NOT EXISTS {VERSION_TABLE} (key text PRIMARY KEY, value text NOT NULL)')
        for key, value in (('version', version), ('changed_by', server_mode.workstation()),
                           ('changed_at', timezone.now().isoformat())):
            cursor.execute(f'INSERT INTO {VERSION_TABLE} (key, value) VALUES (%s, %s) '
                           f'ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value', [key, value])


def version_key(text):
    parts = str(text or '').strip().split('.')
    if not 1 <= len(parts) <= 4 or not all(part.isdigit() for part in parts):
        return None
    return tuple(int(part) for part in parts) + (0,) * (4 - len(parts))


def version_state(program, stored):
    mine, theirs = version_key(program), version_key(stored)
    if mine is None or theirs is None:
        return 'new' if not stored else 'same'
    if mine == theirs:
        return 'same'
    return 'update' if mine > theirs else 'older'


def guard():
    try:
        with connections['default'].cursor() as cursor:
            stored, used = _version(cursor), _exists(cursor, table_of('Session'))
    except Exception as exc:
        connection = settings.EEG_SERVER or {}
        raise _reason(exc, {**server_mode.DEFAULTS, **connection})
    state = version_state(settings.EEG_VERSION, stored) if used else 'new'
    if state == 'older':
        raise ServerError('older', 'The server was used by a newer version.', stored=stored, program=settings.EEG_VERSION)
    if state == 'update':
        others = others_active()
        if others:
            raise ServerError('others', 'Other computers are still working with the server.', stored=stored,
                              program=settings.EEG_VERSION, computers=', '.join(sorted({entry['computer'] for entry in others})))
    return state, stored


def public(connection):
    shown = {key: value for key, value in connection.items() if key != 'password'}
    return {**shown, 'has_password': bool(connection.get('password'))}


def pending_file():
    return Path(settings.EEG_SERVER_FILE).with_name(server_mode.PENDING_NAME)


def last_file():
    return Path(settings.EEG_SERVER_FILE).with_name(server_mode.LAST_NAME)


def known_connection():
    if settings.EEG_SERVER:
        return dict(settings.EEG_SERVER)
    stored = server_mode.read_json(settings.EEG_SERVER_FILE)
    return server_mode.connection_of(stored) if stored else dict(server_mode.DEFAULTS)


def with_known_password(data):
    connection = server_mode.connection_of(data)
    known = known_connection()
    same = all(connection[key] == known[key] for key in ('host', 'port', 'user'))
    if not connection['password'] and same:
        connection['password'] = known['password']
    return connection


def overview():
    pending = server_mode.read_json(pending_file())
    if pending and isinstance(pending.get('connection'), dict):
        pending = {**pending, 'connection': public(server_mode.connection_of(pending['connection']))}
    return {
        'mode': 'server' if settings.EEG_SERVER else 'local',
        'fixed': server_mode.from_environment(os.environ) is not None,
        'driver': driver_available(),
        'computer': server_mode.workstation(),
        'version': settings.EEG_VERSION,
        'connection': public(known_connection()),
        'computers': computers(),
        'content': {key: apps.get_model('eeg_api', model).objects.count() for key, model in CONTENT_MODELS.items()},
        'local_database': Path(settings.EEG_LOCAL_DATABASE).is_file(),
        'pending': pending,
        'last': server_mode.read_json(last_file()),
    }


def order(action, connection, user_name, with_data=False):
    if action != 'local' and not connection['host']:
        raise ServerError('host_missing', 'The address of the server is missing.')
    if action not in ACTIONS:
        raise ServerError('action', 'Unknown action.')
    if action == 'local' and not settings.EEG_SERVER:
        raise ServerError('already_local', 'This computer already works with its own database.')
    result = None
    if action != 'local':
        result = test(connection)
        if result['state'] == 'other':
            raise ServerError('other_tables', 'This database belongs to another program.', name=connection['name'])
        if action == 'transfer' and settings.EEG_SERVER:
            raise ServerError('already_server', 'This computer already works with the server.')
        if action == 'transfer' and result['state'] == 'framework':
            raise ServerError('not_empty', 'The server already holds data.', **(result['content'] or {}))
        if action == 'connect' and version_state(settings.EEG_VERSION, result['version']) == 'older':
            raise ServerError('older', 'The server was used by a newer version.', stored=result['version'],
                              program=settings.EEG_VERSION)
    data = {'action': action, 'with_data': bool(with_data), 'connection': connection, 'requested_by': user_name,
            'requested_at': timezone.now().isoformat()}
    server_mode.write_json(pending_file(), data)
    return result


def cancel():
    target = pending_file()
    existed = target.exists()
    if existed:
        target.unlink()
    return existed


def _environment(connection):
    return {'EEG_DB_PATH': '', 'EEG_DB_HOST': connection['host'], 'EEG_DB_PORT': str(connection['port']),
            'EEG_DB_NAME': connection['name'], 'EEG_DB_USER': connection['user'], 'EEG_DB_PASSWORD': connection['password'],
            'EEG_DB_SSLMODE': connection['sslmode'], 'EEG_SERVER_MEDIA_ROOT': connection['media_root']}


def _enable(connection):
    server_mode.write_json(settings.EEG_SERVER_FILE, {'enabled': True, **connection})


def switch_off():
    stored = server_mode.read_json(settings.EEG_SERVER_FILE) or {}
    server_mode.write_json(settings.EEG_SERVER_FILE, {**stored, 'enabled': False})


def _transfer(connection, log):
    from eeg_api.management.commands.backup_data import SERVER_PREFIX, backup_folder, write_backup
    from eeg_api.services.portable import manage
    if test(connection)['state'] != 'empty':
        raise ServerError('not_empty', 'The server already holds data.')
    folder = backup_folder()
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder / f'{SERVER_PREFIX}{datetime.now():%Y-%m-%d_%H-%M-%S}.zip'
    if Path(settings.EEG_LOCAL_DATABASE).is_file():
        log('Data of this computer is being packed ...')
        write_backup(archive, settings.EEG_LOCAL_DATABASE, media_root=settings.EEG_LOCAL_MEDIA_ROOT)
    environment = _environment(connection)
    log('Tables are being created on the server ...')
    manage(['migrate', '--no-input'], environment)
    if archive.is_file():
        log('Data and files are being copied to the server ...')
        manage(['restore_backup', str(archive), '--yes', '--force'], environment, timeout=4 * 3600)
        return archive.name
    return ''


def _back_to_local(with_data, log):
    from eeg_api.management.commands.backup_data import SERVER_PREFIX, backup_folder, write_backup
    from eeg_api.services.portable import manage
    name = ''
    if with_data:
        folder = backup_folder()
        folder.mkdir(parents=True, exist_ok=True)
        archive = folder / f'{SERVER_PREFIX}{datetime.now():%Y-%m-%d_%H-%M-%S}.zip'
        log('Data of the server is being packed ...')
        write_backup(archive, None, media_root=settings.MEDIA_ROOT)
        log('Data is being restored on this computer ...')
        manage(['restore_backup', str(archive), '--yes', '--force'],
               {'EEG_DB_PATH': str(settings.EEG_LOCAL_DATABASE), 'EEG_DB_HOST': '',
                'EEG_MEDIA_ROOT': str(settings.EEG_LOCAL_MEDIA_ROOT)},
               timeout=4 * 3600)
        name = archive.name
    switch_off()
    return name


def carry_out_pending(log=print):
    order_file = pending_file()
    data = server_mode.read_json(order_file)
    if data is None:
        if order_file.exists():
            order_file.unlink()
        return None
    order_file.unlink()
    connection = server_mode.connection_of(data.get('connection') or {})
    action = data.get('action')
    result = {'action': action, 'with_data': bool(data.get('with_data')), 'connection': public(connection),
              'requested_by': data.get('requested_by') or '', 'done_at': timezone.now().isoformat(), 'ok': False}
    try:
        if action == 'transfer':
            result['backup'] = _transfer(connection, log)
            _enable(connection)
        elif action == 'connect':
            test(connection)
            _enable(connection)
        elif action == 'local':
            result['backup'] = _back_to_local(bool(data.get('with_data')), log)
        else:
            raise ServerError('action', 'Unknown action.')
        result['ok'] = True
        log(f'Server: {action} done.')
    except Exception as exc:
        result.update(error=str(exc)[:500], code=getattr(exc, 'code', 'failed'), params=getattr(exc, 'params', {}))
        log(f'Server: {action} did not work, nothing was switched: {exc}')
    server_mode.write_json(last_file(), result)
    return result
