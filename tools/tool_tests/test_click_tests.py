import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from .helpers import ROOT, make_files
import run_tests          # noqa: E402


class ClickTestServerTests(unittest.TestCase):

    FRONTEND = ROOT / 'frontend'

    def read(self, *parts):
        return self.FRONTEND.joinpath(*parts).read_text(encoding='utf-8')

    def test_the_runner_wants_both_ports_free_before_the_click_tests(self):
        self.assertNotEqual(run_tests.E2E_PORT, run_tests.E2E_EMPTY_PORT)
        busy = {run_tests.E2E_EMPTY_PORT}
        with mock.patch.object(run_tests, 'need_frontend', lambda: (True, '', None)), \
                mock.patch.object(run_tests, 'need_backend', lambda: (True, '', None)), \
                mock.patch.object(run_tests, 'quiet', lambda *a, **k: True), \
                mock.patch.object(run_tests, 'chromium_installed', lambda: True), \
                mock.patch.object(run_tests, 'NODE_MODULES', self.FRONTEND / 'tests'), \
                mock.patch.object(Path, 'exists', lambda self: True), \
                mock.patch.object(run_tests, 'port_free', lambda port: port not in busy):
            ok, why, _ = run_tests.need_click_tests()
            self.assertFalse(ok, 'a port of the second server that is in use has to be noticed before the run')
            self.assertIn(str(run_tests.E2E_EMPTY_PORT), why)
            busy.clear()
            self.assertEqual(run_tests.need_click_tests()[0], True)

    def test_a_browser_of_another_playwright_version_does_not_count(self):
        with tempfile.TemporaryDirectory() as folder:
            make_files(folder, ['browsers/chromium-1243/chrome'])
            places = dict.fromkeys(('PLAYWRIGHT_BROWSERS_PATH', 'LOCALAPPDATA', 'HOME', 'USERPROFILE'), str(Path(folder, 'browsers')))
            with mock.patch.dict(run_tests.os.environ, places), mock.patch.object(run_tests, 'NODE_MODULES', Path(folder)):
                self.assertTrue(run_tests.chromium_installed(), 'without the packages every version counts')
                for revision, expected in (('1255', False), ('1243', True)):
                    make_files(folder, ['playwright-core/browsers.json'],
                               json.dumps({'browsers': [{'name': 'chromium', 'revision': revision}]}))
                    self.assertEqual(run_tests.chromium_installed(), expected, revision)

    def test_config_helpers_and_runner_name_the_same_ports(self):
        config = self.read('playwright.config.js')
        self.assertIn(f'EEG_E2E_PORT || {run_tests.E2E_PORT})', config)
        self.assertIn(f'EEG_E2E_EMPTY_PORT || {run_tests.E2E_EMPTY_PORT})', config)
        self.assertIn(f'EEG_E2E_EMPTY_PORT || {run_tests.E2E_EMPTY_PORT})', self.read('e2e', 'helpers.mjs'))
        self.assertEqual(config.count("command: 'node e2e/start-server.mjs'"), 2)
        second = config[config.rindex("command: 'node e2e/start-server.mjs'"):]
        for setting in ("EEG_E2E_DEMO: '0'", "EEG_E2E_DATA: 'empty'", 'EEG_E2E_AFTER:', 'EEG_E2E_PORT: String(EMPTY_PORT)'):
            self.assertIn(setting, second, 'second server of the click tests (playwright.config.js)')

    def test_the_server_script_keeps_the_new_installation_empty_and_apart(self):
        script = self.read('e2e', 'start-server.mjs')
        self.assertIn("process.env.EEG_E2E_DEMO !== '0'", script)
        self.assertRegex(script, r"if \(withDemo\) \{\s+const demo = spawnSync\(python, \['manage.py', 'demo_data'\]")
        self.assertIn("path.join(here, '.data', sub)", script, 'the data of the second server is in e2e/.data/<name>')
        self.assertLess(script.index('await waitFor(after)'), script.index('fs.rmSync(data'))
        self.assertLess(script.index('fs.rmSync(data'), script.index("'migrate'"))
        self.assertIn('if (!after) {', script)

    def test_the_first_run_test_uses_the_empty_server_and_no_api_for_its_data(self):
        spec = self.read('e2e', 'first-start.spec.js')
        self.assertIn('baseURL: EMPTY_URL', spec)
        self.assertIn('storageState: { cookies: [], origins: [] }', spec, 'without the login of the other click tests')
        self.assertNotRegex(spec, r"\bapi\(page|request\.(post|put|patch)\(")
