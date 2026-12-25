import hmac
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import starten

LOCAL_ONLY = 'Diese Seite gibt es nur auf diesem Rechner.'
NO_KEY = 'Der Schlüssel dieser Sitzung fehlt.'
ONLY_JSON = 'Nur JSON.'
BAD_JSON = 'Kein gültiges JSON.'
UNKNOWN = 'Unbekannte Adresse.'
MAX_BODY = 10000


class Handler(BaseHTTPRequestHandler):
    app_name = ''
    json_ascii = True

    def log_message(self, *args):
        pass

    @property
    def app(self):
        return self.server.app

    def icon(self):
        return None

    def get(self, path):
        return self.refuse(404, UNKNOWN)

    def post(self, path, data):
        return self.refuse(404, UNKNOWN)

    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=self.json_ascii).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def refuse(self, status, why):
        self.send_json(status, {'error': why})

    def quit_soon(self):
        self.send_json(200, {'quit': True})
        threading.Thread(target=self.app.quit, daemon=True).start()

    def host_ok(self):
        port = self.server.server_address[1]
        return self.headers.get('Host', '') in (f'127.0.0.1:{port}', f'localhost:{port}')

    def key_ok(self):
        return hmac.compare_digest(self.headers.get('X-EEG-Key', ''), self.app.key)

    def do_GET(self):
        if not self.host_ok():
            return self.refuse(403, LOCAL_ONLY)
        path = self.path.split('?', 1)[0]
        if path == '/':
            body = self.app.page().encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Content-Security-Policy', "default-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)
            return None
        if path == '/api/ping':
            return self.send_json(200, {'app': self.app_name})
        icon = self.icon()
        if path == '/favicon.ico' and icon is not None and icon.is_file():
            body = icon.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'image/x-icon')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return None
        if not self.key_ok():
            return self.refuse(403, NO_KEY)
        return self.get(path)

    def do_POST(self):
        port = self.server.server_address[1]
        origin = self.headers.get('Origin')
        if not self.host_ok() or (origin and origin not in (f'http://127.0.0.1:{port}', f'http://localhost:{port}')):
            return self.refuse(403, LOCAL_ONLY)
        if not self.key_ok():
            return self.refuse(403, NO_KEY)
        if not self.headers.get('Content-Type', '').startswith('application/json'):
            return self.refuse(415, ONLY_JSON)
        try:
            length = int(self.headers.get('Content-Length') or 0)
            data = json.loads(self.rfile.read(min(length, MAX_BODY)) or b'{}')
        except ValueError:
            return self.refuse(400, BAD_JSON)
        if not isinstance(data, dict):
            return self.refuse(400, BAD_JSON)
        return self.post(self.path.split('?', 1)[0], data)


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != 'nt'
    daemon_threads = True


def open_server(handler, ports, problem):
    for port in ports:
        try:
            return Server(('127.0.0.1', port), handler)
        except OSError:
            continue
    raise OSError(problem)


def running_page(app_name, ports):
    for port in ports:
        if not starten.port_open(port, host='127.0.0.1', timeout=0.2):
            continue
        address = f'http://127.0.0.1:{port}/'
        try:
            with starten.LOCAL.open(f'{address}api/ping', timeout=2) as response:
                if json.loads(response.read().decode('utf-8')).get('app') == app_name:
                    return address
        except (OSError, ValueError):
            continue
    return None
