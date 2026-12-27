import os
import socket
import sys
import threading
from pathlib import Path


def configure_environment(environ=os.environ):
    environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
    environ.setdefault('DJANGO_DEBUG', '0')
    environ.setdefault('EEG_LAN', '1')
    environ['EEG_SERVE'] = '1'


def participant_entrance():
    from django.db import DatabaseError
    from eeg_api.models import SystemSettings
    try:
        return SystemSettings.load().participant_entrance
    except DatabaseError:
        return False


def note_entrance(settings, port):
    from eeg_api.models import SystemSettings
    if settings.EEG_LAN_ADDRESSES:
        SystemSettings.objects.filter(pk=1).update(entrance_address=f'http://{settings.EEG_LAN_ADDRESSES[0]}:{port}')


def port_free(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        if os.name != 'nt':
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind((host, port))
        except OSError:
            return False
    return True


def open_entrance(serve, application, **options):
    threading.Thread(target=serve, args=(application,), kwargs={**options, 'threads': 4}, name='entrance', daemon=True).start()


def main():
    os.chdir(Path(__file__).resolve().parent)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    configure_environment()
    try:
        from waitress import serve
    except ImportError:
        print(
            'waitress is not installed. In the folder backend run:  venv\\Scripts\\python.exe -m pip install -r requirements.txt'
        )
        print('(or run setup.bat again; details: docs\\DEVELOPER.md, section 9)')
        sys.exit(1)
    import django
    django.setup()
    from django.conf import settings
    from django.core.wsgi import get_wsgi_application

    if not (Path(settings.FRONTEND_DIST) / 'index.html').is_file():
        print(f'The frontend is not built yet ({settings.FRONTEND_DIST}).')
        print('In the folder frontend run:  npm run build   (start.bat lan does this by itself)')
        sys.exit(1)
    port = int(os.environ.get('EEG_PORT', '8000') or 8000)
    lan = settings.EEG_LAN
    host = '0.0.0.0' if lan else '127.0.0.1'
    print(f'EEG Framework: http://localhost:{port}')
    for address in settings.EEG_LAN_ADDRESSES if lan else []:
        print(f'               http://{address}:{port}   (other computers and tablets in the network)')
    application = get_wsgi_application()
    options = {'ident': 'EEG Framework', 'channel_timeout': 300,
               'clear_untrusted_proxy_headers': not settings.EEG_PROXY_ADDRESSES}
    if lan and participant_entrance():
        entrance = settings.EEG_PARTICIPANT_PORT
        if port_free(host, entrance):
            settings.EEG_PARTICIPANT_OPEN = True
            note_entrance(settings, entrance)
            open_entrance(serve, application, listen=f'{host}:{entrance}',
                          max_request_body_size=settings.DATA_UPLOAD_MAX_MEMORY_SIZE, **options)
            for address in settings.EEG_LAN_ADDRESSES:
                print(f'               http://{address}:{entrance}   (entrance for participants)')
        else:
            print(f'The entrance for participants stays closed: port {entrance} is in use by another program.')
    print('Errors are written here and to backend/logs/backend.log. Close this window to stop the server.')
    serve(application, listen=f'{host}:{port}', threads=12, max_request_body_size=2 * 1024 ** 3, **options)


if __name__ == '__main__':
    main()
