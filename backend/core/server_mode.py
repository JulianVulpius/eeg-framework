import json
import os
import socket
import sys
from pathlib import Path

FILE_NAME = 'server.json'
PENDING_NAME = 'server_pending.json'
LAST_NAME = 'server_last.json'
FIELDS = ('host', 'port', 'name', 'user', 'password', 'sslmode', 'media_root')
SSL_MODES = ('prefer', 'require')
APP_NAME = 'EEG Framework'
DEFAULTS = {'host': '', 'port': 5432, 'name': 'eeg', 'user': 'eeg', 'password': '', 'sslmode': 'prefer', 'media_root': ''}


def read_json(path):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    try:
        os.chmod(temporary, 0o600)
    except OSError:
        pass
    os.replace(temporary, path)


def port_of(value):
    try:
        port = int(value)
    except (TypeError, ValueError):
        return DEFAULTS['port']
    return port if 1 <= port <= 65535 else DEFAULTS['port']


def connection_of(data):
    values = {**DEFAULTS, **{key: data[key] for key in FIELDS if data.get(key) not in (None, '')}}
    values['port'] = port_of(values['port'])
    if values['sslmode'] not in SSL_MODES:
        values['sslmode'] = DEFAULTS['sslmode']
    return {key: values[key] if key == 'port' else str(values[key]) for key in FIELDS}


def from_environment(environ):
    host = str(environ.get('EEG_DB_HOST') or '').strip()
    if not host:
        return None
    return connection_of({'host': host, 'port': environ.get('EEG_DB_PORT'), 'name': environ.get('EEG_DB_NAME'),
                          'user': environ.get('EEG_DB_USER'), 'password': environ.get('EEG_DB_PASSWORD'),
                          'sslmode': environ.get('EEG_DB_SSLMODE'), 'media_root': environ.get('EEG_SERVER_MEDIA_ROOT')})


def active(environ, path, argv=None):
    argv = sys.argv if argv is None else argv
    if str(environ.get('EEG_DB_PATH') or '').strip():
        return None
    given = from_environment(environ)
    if given is not None:
        return given
    if len(argv) > 1 and argv[1] == 'test':
        return None
    stored = read_json(path)
    if not stored or not stored.get('enabled') or not str(stored.get('host') or '').strip():
        return None
    return connection_of(stored)


def workstation():
    return socket.gethostname()


def application_name(version, computer=None):
    return f'{APP_NAME} {version or "?"} {computer or workstation()}'.encode('ascii', 'replace').decode('ascii')[:63]


def database(connection, version, persistent=False):
    return {
        'ENGINE': 'django.db.backends.postgresql',
        'HOST': connection['host'], 'PORT': connection['port'], 'NAME': connection['name'],
        'USER': connection['user'], 'PASSWORD': connection['password'],
        'CONN_MAX_AGE': None if persistent else 0,
        'CONN_HEALTH_CHECKS': True,
        'OPTIONS': {'connect_timeout': 3, 'sslmode': connection['sslmode'],
                    'application_name': application_name(version)},
    }
