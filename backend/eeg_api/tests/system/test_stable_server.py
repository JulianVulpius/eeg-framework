import contextlib
import importlib.util
import io
import mimetypes
import os
import queue
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.signals import request_finished
from django.http import Http404
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings

from eeg_api.tests.fixtures import logged_in_client, login, make_user

BACKEND = Path(settings.BASE_DIR)


class StableServerTests(SimpleTestCase):

    def test_built_frontend_and_app_addresses(self):
        from core.urls import frontend
        dist = Path(tempfile.mkdtemp(prefix='eeg_dist_'))
        self.addCleanup(shutil.rmtree, dist, ignore_errors=True)
        factory = RequestFactory()
        with override_settings(FRONTEND_DIST=str(dist)):
            with self.assertRaises(Http404):
                frontend(factory.get('/'), '')
            (dist / 'assets').mkdir()
            (dist / 'index.html').write_text('<div id="app"></div>', encoding='utf-8')
            (dist / 'assets' / 'app.js').write_text('console.log(1)', encoding='utf-8')
            page = frontend(factory.get('/sessions/list'), 'sessions/list')
            self.assertEqual(b''.join(page.streaming_content), b'<div id="app"></div>')
            self.assertEqual(page['Cache-Control'], 'no-cache')
            page.close()
            script = frontend(factory.get('/assets/app.js'), 'assets/app.js')
            self.assertEqual(b''.join(script.streaming_content), b'console.log(1)')
            script.close()
            with self.assertRaises(Http404):
                frontend(factory.get('/../secret'), '../secret')


class EntranceServerTests(SimpleTestCase):

    def start(self, **configured):
        folder = Path(tempfile.mkdtemp(prefix='eeg_serve_'))
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        (folder / 'index.html').write_text('', encoding='utf-8')
        spec = importlib.util.spec_from_file_location('eeg_serve_entrance', BACKEND / 'serve.py')
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        started = queue.Queue()
        with mock.patch('waitress.serve', side_effect=lambda _app, **options: started.put(options)), \
                mock.patch.multiple(script, participant_entrance=lambda: True, port_free=lambda *_: True, note_entrance=mock.DEFAULT), \
                mock.patch.dict(os.environ, {'EEG_PORT': '8000'}), mock.patch.object(sys, 'path', list(sys.path)), \
                contextlib.redirect_stdout(io.StringIO()), \
                override_settings(EEG_LAN=True, EEG_LAN_ADDRESSES=[], EEG_PARTICIPANT_PORT=8002, EEG_PARTICIPANT_OPEN=False,
                                  FRONTEND_DIST=str(folder), **configured):
            script.main()
            return {options.pop('listen'): options for options in (started.get(timeout=5) for _ in range(2))}

    def test_guests_send_no_huge_files_and_do_not_block_the_team(self):
        servers = self.start()
        self.assertEqual({address: (options['max_request_body_size'], options['threads']) for address, options in servers.items()},
                         {'0.0.0.0:8000': (2 * 1024 ** 3, 12), '0.0.0.0:8002': (settings.DATA_UPLOAD_MAX_MEMORY_SIZE, 4)})

    def test_forwarded_headers_are_dropped_at_both_addresses_unless_a_web_server_is_named(self):
        for named, dropped in (([], True), (['127.0.0.1'], False)):
            servers = self.start(EEG_PROXY_ADDRESSES=named)
            self.assertEqual({options['clear_untrusted_proxy_headers'] for options in servers.values()}, {dropped}, named)


class ContentSecurityPolicyTests(TestCase):

    def setUp(self):
        self.media = Path(tempfile.mkdtemp(prefix='eeg_csp_media_'))
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        patcher = override_settings(MEDIA_ROOT=str(self.media))
        patcher.enable()
        self.addCleanup(patcher.disable)
        self.client = logged_in_client()

    def policy(self, response):
        header = response.get('Content-Security-Policy', '')
        return {part.split(' ', 1)[0]: part.split(' ', 1)[1] if ' ' in part else '' for part in
                (piece.strip() for piece in header.split(';')) if part}

    def test_the_policy_of_the_app(self):
        policy = self.policy(self.client.get('/api/auth/state/'))
        self.assertEqual(policy['default-src'], "'self'")
        self.assertNotIn('unsafe-eval', ' '.join(policy.values()), 'eval stays forbidden (vue-i18n is built with JIT)')
        self.assertEqual(policy['object-src'], "'none'")
        self.assertEqual((policy['base-uri'], policy['form-action'], policy['frame-ancestors']), ("'self'",) * 3)
        self.assertEqual(policy['connect-src'].split(), ["'self'", 'http://*:8001', 'ws://*:8001'])
        for directive in ('script-src', 'style-src', 'img-src', 'font-src', 'media-src', 'frame-src'):
            sources = policy[directive].split()
            self.assertIn("'self'", sources, directive)
            self.assertFalse([s for s in sources if s.startswith(('http', 'https')) or s == '*'], directive)

    def test_vue_i18n_is_built_without_eval(self):
        from django.conf import settings
        config = (Path(settings.BASE_DIR).parent / 'frontend' / 'vite.config.js').read_text(encoding='utf-8')
        self.assertIn('__INTLIFY_JIT_COMPILATION__: true', config)

    def test_a_player_gets_the_part_of_a_film_it_asks_for(self):
        (self.media / 'film.mp4').write_bytes(b'0123456789')
        client = login(make_user('mia', role_keys=['admin']))

        def part(wanted, **headers):
            answer = client.get('/media/film.mp4', headers={'Range': wanted, **headers})
            body = b''.join(answer.streaming_content) if answer.streaming else answer.content
            self.assertEqual(len(body), int(answer['Content-Length']))
            return answer.status_code, body, answer.get('Content-Range')
        for wanted, body, place in (('bytes=0-', b'0123456789', '0-9'), ('bytes=7-', b'789', '7-9'), ('bytes=2-4', b'234', '2-4'),
                                    ('bytes=8-99', b'89', '8-9'), ('bytes=-3', b'789', '7-9'), ('bytes=-99', b'0123456789', '0-9')):
            self.assertEqual(part(wanted), (206, body, f'bytes {place}/10'), wanted)
        for wanted in ('bytes=10-', 'bytes=4-2', 'bytes=-0'):
            self.assertEqual(part(wanted), (416, b'', 'bytes */10'), wanted)
        for wanted in ('bytes=-', 'bytes=0-1,4-5', 'zeilen=0-1', 'bytes=' + '9' * 5000 + '-'):
            self.assertEqual(part(wanted), (200, b'0123456789', None), wanted[:20])
        self.assertEqual(part('bytes=2-4', **{'If-Range': 'Thu, 01 Jan 2015 00:00:00 GMT'})[0], 200, 'the file is another one by now')
        self.assertEqual(self.client.get('/media/film.mp4', headers={'Range': 'bytes=0-'}).status_code, 403)

    def test_a_part_that_does_not_exist_ends_the_request_only_once(self):
        (self.media / 'film.mp4').write_bytes(b'0123456789')
        client, ended = login(make_user('mia', role_keys=['admin'])), mock.Mock()
        request_finished.connect(ended)
        self.addCleanup(request_finished.disconnect, ended)
        self.assertEqual(client.get('/media/film.mp4', headers={'Range': 'bytes=10-'}).status_code, 416)
        ended.assert_called_once()

    def test_uploaded_files_a_browser_would_run_open_in_a_sandbox(self):
        (self.media / 'probe.pdf').write_bytes(b'%PDF-1.4')
        (self.media / 'probe.html').write_text('<script>alert(1)</script>', encoding='utf-8')
        for ending in ('svg', 'xhtml', 'xml', 'xsl', 'rdf'):
            (self.media / f'probe.{ending}').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding='utf-8')
        mimetypes.add_type('application/rdf+xml', '.rdf')
        self.client = login(make_user('mia', role_keys=['admin']))
        pdf = self.client.get('/media/probe.pdf')
        self.assertEqual(pdf.status_code, 200)
        self.assertNotIn('Content-Security-Policy', pdf, 'the PDF viewer of the browser must keep working')
        for name in ('probe.html', 'probe.svg', 'probe.xhtml', 'probe.xml', 'probe.xsl', 'probe.rdf'):
            policy = self.policy(self.client.get(f'/media/{name}'))
            self.assertIn('sandbox', policy, name)
            self.assertEqual(policy['default-src'], "'none'", name)
