import hmac
import json
import os
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import starten

LOCAL_ONLY = 'Diese Seite gibt es nur auf diesem Rechner.'
NO_KEY = 'Der Schlüssel dieser Sitzung fehlt.'
ONLY_JSON = 'Nur JSON.'
BAD_JSON = 'Kein gültiges JSON.'
UNKNOWN = 'Unbekannte Adresse.'
MAX_BODY = 10000
NO_STORE = {'Cache-Control': 'no-store'}
PAGE_HEADERS = {**NO_STORE, 'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY',
                'Content-Security-Policy': "default-src 'self' 'unsafe-inline'; frame-ancestors 'none'"}


class KeptLines:

    def __init__(self, limit):
        self.limit, self.lines, self.dropped = limit, [], 0

    def add(self, line):
        self.lines.append(line)
        too_many = len(self.lines) - self.limit
        if too_many > 0:
            self.dropped += too_many
            del self.lines[:too_many]

    def since(self, number):
        return {'lines': self.lines[max(0, number - self.dropped):], 'next': self.dropped + len(self.lines)}


class Handler(BaseHTTPRequestHandler):
    app_name = ''
    icon = None
    json_ascii = True

    def log_message(self, *args):
        pass

    @property
    def app(self):
        return self.server.app

    def get(self, path):
        return self.refuse(404, UNKNOWN)

    def post(self, path, data):
        return self.refuse(404, UNKNOWN)

    def asked_since(self):
        found = re.search(r'[?&]since=(\d+)', self.path)
        return int(found.group(1)) if found else 0

    def send(self, status, kind, body, headers):
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=self.json_ascii).encode('utf-8')
        self.send(status, 'application/json; charset=utf-8', body, NO_STORE)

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
            return self.send(200, 'text/html; charset=utf-8', self.app.page().encode('utf-8'), PAGE_HEADERS)
        if path == '/api/ping':
            return self.send_json(200, {'app': self.app_name})
        if path == '/favicon.ico' and self.icon is not None and self.icon.is_file():
            return self.send(200, 'image/x-icon', self.icon.read_bytes(), {})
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
