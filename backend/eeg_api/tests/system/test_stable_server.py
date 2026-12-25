import shutil
import tempfile
from pathlib import Path

from django.http import Http404
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings

from eeg_api.tests.fixtures import logged_in_client, login, make_user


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

    def test_uploaded_files_a_browser_would_run_open_in_a_sandbox(self):
        (self.media / 'probe.pdf').write_bytes(b'%PDF-1.4')
        (self.media / 'probe.html').write_text('<script>alert(1)</script>', encoding='utf-8')
        (self.media / 'probe.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding='utf-8')
        self.client = login(make_user('mia', role_keys=['admin']))
        pdf = self.client.get('/media/probe.pdf')
        self.assertEqual(pdf.status_code, 200)
        self.assertNotIn('Content-Security-Policy', pdf, 'the PDF viewer of the browser must keep working')
        for name in ('probe.html', 'probe.svg'):
            policy = self.policy(self.client.get(f'/media/{name}'))
            self.assertIn('sandbox', policy, name)
            self.assertEqual(policy['default-src'], "'none'", name)
