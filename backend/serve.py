import os
import sys
from pathlib import Path


def configure_environment(environ=os.environ):
    environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
    environ.setdefault('DJANGO_DEBUG', '0')
    environ.setdefault('EEG_LAN', '1')
    environ['EEG_SERVE'] = '1'


def main():
    os.chdir(Path(__file__).resolve().parent)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    configure_environment()
    try:
        from waitress import serve
    except ImportError:
        print('waitress is not installed. In the folder backend run:  venv\\Scripts\\python.exe -m pip install -r requirements.txt')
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
    print('Errors are written here and to backend/logs/backend.log. Close this window to stop the server.')
    serve(get_wsgi_application(), host=host, port=port, threads=12, ident='EEG Framework',
          channel_timeout=300, max_request_body_size=2 * 1024 ** 3)


if __name__ == '__main__':
    main()
