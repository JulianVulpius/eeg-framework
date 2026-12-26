import os
import socket
import sys
from pathlib import Path
from urllib.parse import urlsplit

from core import server_mode

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_env_file(path):
    if not path.exists():
        return
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
            value = value[1:-1]
        elif ' #' in value:
            value = value.split(' #', 1)[0].rstrip()
        os.environ.setdefault(key.strip(), value)


def _env_flag(name, default='0'):
    return os.environ.get(name, default).strip().lower() in ('1', 'true', 'yes', 'on')


def _lan_addresses():
    addresses = []
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.connect(('10.255.255.255', 1))
        addresses.append(probe.getsockname()[0])
        probe.close()
    except OSError:
        pass
    try:
        addresses += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass
    return [a for i, a in enumerate(addresses) if a not in addresses[:i] and not a.startswith('127.')]


_load_env_file(BASE_DIR / '.env')


def language_of(env):
    wanted = str(env.get('EEG_DEFAULT_LANGUAGE') or '').strip().lower()
    return wanted if wanted in ('de', 'en') else ''


def data_dir_of(environ, marker_file):
    explicit = str(environ.get('EEG_DATA_DIR') or '').strip()
    if explicit:
        return Path(explicit)
    try:
        import json
        marker = json.loads(Path(marker_file).read_text(encoding='utf-8'))
        folder = os.path.expandvars(str(marker.get('data_dir') or '').strip())
    except (OSError, ValueError, AttributeError):
        return None
    return Path(folder) if folder and '%' not in folder and '$' not in folder else None


DATA_DIR = data_dir_of(os.environ, BASE_DIR.parent / 'installation.json')


def _program_version():
    try:
        return (BASE_DIR.parent / 'VERSION').read_text(encoding='utf-8').strip()
    except OSError:
        return ''


EEG_VERSION = _program_version()
EEG_INSTALLED = (BASE_DIR.parent / 'installation.json').is_file()
EEG_DEFAULT_LANGUAGE = language_of(os.environ)
if DATA_DIR is not None:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    _load_env_file(DATA_DIR / '.env')


def _place(name, in_project):
    return (DATA_DIR / name) if DATA_DIR is not None else in_project


def _secret_key():
    key = os.environ.get('DJANGO_SECRET_KEY', '').strip()
    if key:
        return key
    path = _place('.secret_key', BASE_DIR / '.secret_key')
    try:
        key = path.read_text(encoding='utf-8').strip()
    except OSError:
        key = ''
    if len(key) < 40:
        import secrets
        key = secrets.token_urlsafe(50)
        try:
            path.write_text(key, encoding='utf-8')
        except OSError:
            pass
    return key


SECRET_KEY = _secret_key()

EEG_SERVE = _env_flag('EEG_SERVE')
FRONTEND_DIST = Path(os.environ.get('EEG_FRONTEND_DIST', '').strip() or BASE_DIR.parent / 'frontend' / 'dist')

DEBUG = os.environ.get('DJANGO_DEBUG', '0' if EEG_SERVE else 'True').lower() in ('1', 'true', 'yes')

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')
    if host.strip()
]

EEG_LAN = _env_flag('EEG_LAN')
EEG_LAN_ADDRESSES = _lan_addresses() if EEG_LAN else []
if EEG_LAN:
    ALLOWED_HOSTS += EEG_LAN_ADDRESSES + [socket.gethostname(), socket.gethostname().lower()]

EEG_PARTICIPANT_PORT = int(os.environ.get('EEG_PARTICIPANT_PORT', '8002') or 8002)
EEG_PARTICIPANT_OPEN = False

EEG_PUBLIC_URL = os.environ.get('EEG_PUBLIC_URL', '').strip().rstrip('/')
EEG_PUBLIC_HOST = (urlsplit(EEG_PUBLIC_URL).hostname or '').lower() if EEG_PUBLIC_URL else ''
EEG_PROXY_ADDRESSES = [item.strip() for item in os.environ.get('EEG_PROXY_ADDRESSES', '').split(',') if item.strip()]
if EEG_PUBLIC_HOST:
    ALLOWED_HOSTS.append(EEG_PUBLIC_HOST)
if EEG_PROXY_ADDRESSES:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

_sso_header = os.environ.get('EEG_SSO_HEADER', '').strip()
EEG_SSO_HEADER = 'HTTP_' + _sso_header.upper().replace('-', '_') if _sso_header and EEG_PROXY_ADDRESSES else ''
EEG_SSO_LABEL = os.environ.get('EEG_SSO_LABEL', '').strip()
EEG_SSO_SECOND_FACTOR = _env_flag('EEG_SSO_SECOND_FACTOR')


INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'rest_framework',
    'corsheaders',
    'eeg_api',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.middleware.csp.ContentSecurityPolicyMiddleware',
    'eeg_api.entrance.SecureCookieMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'eeg_api.audit.CurrentUserMiddleware',
    'eeg_api.server_messages.ServerMessageMiddleware',
    'eeg_api.entrance.AccessMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

from django.utils.csp import CSP  # noqa: E402

EEG_ENGINE_PORT = int(os.environ.get('EEG_ENGINE_PORT', '8001') or 8001)
SECURE_CSP = {
    'default-src': [CSP.SELF],
    'script-src': [CSP.SELF, CSP.UNSAFE_INLINE],
    'style-src': [CSP.SELF, CSP.UNSAFE_INLINE],
    'img-src': [CSP.SELF, 'data:', 'blob:'],
    'font-src': [CSP.SELF, 'data:'],
    'media-src': [CSP.SELF, 'blob:'],
    'frame-src': [CSP.SELF, 'blob:'],
    'connect-src': [CSP.SELF, f'http://*:{EEG_ENGINE_PORT}', f'ws://*:{EEG_ENGINE_PORT}'],
    'object-src': [CSP.NONE],
    'base-uri': [CSP.SELF],
    'form-action': [CSP.SELF],
    'frame-ancestors': [CSP.SELF],
}

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'


EEG_LOCAL_DATABASE = Path(os.environ.get('EEG_DB_PATH', '').strip() or _place('db.sqlite3', BASE_DIR / 'db.sqlite3'))
EEG_SERVER_FILE = _place(server_mode.FILE_NAME, BASE_DIR / server_mode.FILE_NAME)
EEG_SERVER = server_mode.active(os.environ, EEG_SERVER_FILE)

DATABASES = {
    'default': server_mode.database(EEG_SERVER, EEG_VERSION,
                                    persistent=EEG_SERVE or sys.argv[1:2] == ['test']) if EEG_SERVER else {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': EEG_LOCAL_DATABASE,
        'OPTIONS': {
            'transaction_mode': 'IMMEDIATE',
            'timeout': 20,
            'init_command': 'PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;',
        },
    }
}


AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'eeg_api.password_policy.PolicyPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


LANGUAGE_CODE = 'en-us'
LANGUAGES = [('de', 'Deutsch'), ('en', 'English')]

TIME_ZONE = 'Europe/Berlin'

USE_I18N = True

USE_TZ = True


STATIC_URL = 'static/'

MEDIA_URL = '/media/'

EEG_LOCAL_MEDIA_ROOT = Path(os.environ.get('EEG_MEDIA_ROOT', '').strip() or _place('media', BASE_DIR.parent / 'media'))
MEDIA_ROOT = Path(EEG_SERVER['media_root']) if EEG_SERVER and EEG_SERVER['media_root'] else EEG_LOCAL_MEDIA_ROOT

CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS + ([EEG_PUBLIC_URL] if EEG_PUBLIC_HOST else [])

SESSION_ENGINE = 'eeg_api.session_store'
SESSION_COOKIE_AGE = 12 * 60 * 60
SESSION_SAVE_EVERY_REQUEST = True

REST_FRAMEWORK = {
    'EXCEPTION_HANDLER': 'eeg_api.api_errors.answer_for',
    'DEFAULT_AUTHENTICATION_CLASSES': ['rest_framework.authentication.SessionAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': ['eeg_api.permission_check.AreaPermission'],
    'DEFAULT_PARSER_CLASSES': ['eeg_api.parsers.BodyParser', 'rest_framework.parsers.FormParser',
                               'rest_framework.parsers.MultiPartParser'],
    'DEFAULT_PAGINATION_CLASS': 'eeg_api.pagination.OptionalPageNumberPagination',
}

_app_port = 8000 if EEG_SERVE else 5173
EEG_APP_PORT = _app_port
EEG_APP_URL = os.environ.get('EEG_APP_URL', '').strip().rstrip('/') or EEG_PUBLIC_URL or (
    f'http://{EEG_LAN_ADDRESSES[0]}:{_app_port}' if EEG_LAN_ADDRESSES else f'http://localhost:{_app_port}'
)

EEG_EMAIL_MODE = os.environ.get('EEG_EMAIL_MODE', 'file').strip().lower()
if EEG_EMAIL_MODE not in ('off', 'file', 'console', 'smtp'):
    EEG_EMAIL_MODE = 'file'
EMAIL_BACKEND = {
    'off': 'django.core.mail.backends.dummy.EmailBackend',
    'file': 'eeg_api.mail_backends.EmlFileBackend',
    'console': 'django.core.mail.backends.console.EmailBackend',
    'smtp': 'django.core.mail.backends.smtp.EmailBackend',
}[EEG_EMAIL_MODE]
EMAIL_FILE_PATH = os.environ.get('EEG_EMAIL_DIR', '').strip() or str(_place('outbox', BASE_DIR.parent / 'outbox'))
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'localhost')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '587') or 587)
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
EMAIL_USE_SSL = _env_flag('EMAIL_USE_SSL', '0')
EMAIL_USE_TLS = _env_flag('EMAIL_USE_TLS', '1') and not EMAIL_USE_SSL
EMAIL_TIMEOUT = 15
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'EEG Framework <noreply@localhost>')

DATA_UPLOAD_MAX_NUMBER_FILES = 200
DATA_UPLOAD_MAX_MEMORY_SIZE = 50_000_000

EEG_LSL_INCOMING_DIR = (os.environ.get('EEG_LSL_INCOMING_DIR', '').strip()
                        or str(_place('lsl_recordings', BASE_DIR.parent / 'lsl_recordings')))

_analysis_cache = os.environ.get('EEG_ANALYSIS_CACHE_DIR', '').strip()
ANALYSIS_CACHE_DIR = None if _analysis_cache.lower() == 'off' else (
    _analysis_cache or str(_place('cache', BASE_DIR.parent / 'cache') / 'analysis'))

EEG_PYTHON_DIR = os.environ.get('EEG_PYTHON_DIR', '').strip() or str(_place('python-paket', BASE_DIR.parent / 'python-paket'))

EEG_BACKUP_DIR = os.environ.get('EEG_BACKUP_DIR', '').strip() or str(_place('backups', BASE_DIR.parent / 'backups'))

_log_dir = Path(os.environ.get('EEG_LOG_DIR', '').strip() or _place('logs', BASE_DIR / 'logs'))
try:
    _log_dir.mkdir(parents=True, exist_ok=True)
    _log_handlers = ['console', 'file']
    _file_handler = {'file': {
        'class': 'logging.handlers.RotatingFileHandler', 'filename': str(_log_dir / 'backend.log'),
        'maxBytes': 2_000_000, 'backupCount': 3, 'encoding': 'utf-8', 'delay': True, 'level': 'WARNING',
        'formatter': 'plain',
    }}
except OSError:
    _log_handlers, _file_handler = ['console'], {}
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {'plain': {'format': '{asctime} {levelname} {name}: {message}', 'style': '{'}},
    'handlers': {'console': {'class': 'logging.StreamHandler'}, **_file_handler},
    'loggers': {
        'eeg_api': {'handlers': _log_handlers, 'level': 'INFO'},
        'django.request': {'handlers': _log_handlers, 'level': 'ERROR', 'propagate': False},
    },
}
