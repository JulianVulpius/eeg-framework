import http.client
import json
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from .helpers import wait_until
import run_tests          # noqa: E402
import test_runner_window        # noqa: E402


FAKE_RUNNER = textwrap.dedent('''
    import sys, time
    key = sys.argv[1]
    print('=== Trial: ' + key + ' ===')
    print('Logs: ' + sys.argv[2])
    print('[1/2] First step (as a trial)')
    print('    some output')
    print('    -> OK (3 s)')
    print('[2/2] Second step', flush=True)
    if key == 'clicks':
        time.sleep(120)
    if key == 'engine':
        print('    -> skipped: The packages are missing. To fix it: setup.bat')
        sys.exit(2)
    if key == 'frontend':
        print('    -> FAILED (1 s)')
        sys.exit(1)
    print('    -> OK (1 s)')
''')


class TestPageTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        runner = Path(self.folder.name) / 'fake_runner.py'
        runner.write_text(FAKE_RUNNER, encoding='utf-8')
        self.opened = []
        self.window = test_runner_window.TestWindow(
            command=lambda key: [sys.executable, '-u', str(runner), key, str(Path(self.folder.name) / 'run')],
            port=0, opener=lambda folder: self.opened.append(Path(folder)) or True, echo=None, cwd=self.folder.name)
        thread = threading.Thread(target=self.window.serve, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(self.window.quit)

    def ask(self, method, path, body=None, key=True, host=None, content_type='application/json', origin=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.window.port, timeout=10)
        headers = {'Host': host or f'127.0.0.1:{self.window.port}'}
        if key:
            headers['X-EEG-Key'] = self.window.key if key is True else key
        if origin:
            headers['Origin'] = origin
        data = None
        if body is not None:
            data = json.dumps(body).encode('utf-8')
            headers['Content-Type'] = content_type
        connection.request(method, path, body=data, headers=headers)
        response = connection.getresponse()
        text = response.read().decode('utf-8')
        connection.close()
        return response.status, (json.loads(text) if text.startswith('{') else text)

    def finished(self):
        self.assertTrue(wait_until(lambda: not self.ask('GET', '/api/state')[1]['running'], 30), 'the run does not end')
        return self.ask('GET', '/api/state')[1]

    def test_the_page_answers_this_computer_only_and_needs_the_key(self):
        port = self.window.port
        self.assertEqual(self.ask('GET', '/')[0], 200)
        self.assertEqual(self.ask('GET', '/', host=f'evil.example:{port}')[0], 403,
                         'a foreign name in the host header: that is how other websites lead their name to this computer')
        self.assertEqual(self.ask('GET', '/api/state', key=False)[0], 403, 'without the key nobody may read the state')
        self.assertEqual(self.ask('POST', '/api/run', {'suites': ['quick']}, key=False)[0], 403,
                         'without the key nobody may start tests')
        self.assertEqual(self.ask('POST', '/api/run', {'suites': ['quick']}, key='wrong')[0], 403)
        self.assertEqual(self.ask('POST', '/api/run', {'suites': ['quick']}, origin='http://evil.example')[0], 403)
        self.assertEqual(self.ask('POST', '/api/run', {'suites': ['quick']}, content_type='text/plain')[0], 415,
                         'JSON only: a form of a foreign website does not get through like this')
        self.assertEqual(self.ask('POST', '/api/quit', {}, key=False)[0], 403)
        self.assertEqual(self.ask('GET', '/api/state')[1]['results'], [], 'none of the refused attempts started anything')
        self.assertEqual(self.window.server.server_address[0], '127.0.0.1', 'the test page may listen on this computer only')

    def test_only_the_offered_suites_can_be_started(self):
        for suites in (['golden'], ['audit-fix'], ['quick', 'hook'], ['schnell & calc'], [], 'quick', None, [['quick']]):
            self.assertEqual(self.ask('POST', '/api/run', {'suites': suites})[0], 400, f'{suites!r} must not start')
        self.assertEqual(self.ask('GET', '/api/state')[1]['results'], [])
        for key in test_runner_window.offered_keys():
            self.assertIn(key, run_tests.SUITES, f'the test page offers "{key}", test.bat does not know it')
        for covered in test_runner_window.COVERS['all']:
            self.assertIn(covered, test_runner_window.offered_keys())

    def test_a_run_shows_every_step_and_the_result(self):
        status, answer = self.ask('POST', '/api/run', {'suites': ['engine', 'frontend', 'quick']})
        self.assertEqual((status, answer['started']), (200, ['quick', 'frontend', 'engine']), 'the same order as on the '
                                                                                                'page')
        state = self.finished()
        self.assertEqual([(result['key'], result['status']) for result in state['results']],
                         [('quick', 'ok'), ('frontend', 'failed'), ('engine', 'skipped')])
        steps = {result['key']: result['steps'] for result in state['results']}
        self.assertEqual([(step['title'], step['status'], step['seconds']) for step in steps['quick']],
                         [('First step (as a trial)', 'ok', 3), ('Second step', 'ok', 1)])
        self.assertEqual(steps['frontend'][1]['status'], 'failed')
        self.assertEqual((steps['engine'][1]['status'], steps['engine'][1]['why']),
                         ('skipped', 'The packages are missing. To fix it: setup.bat'))
        self.assertIn('    some output', state['lines'])
        self.assertEqual(self.ask('GET', f'/api/state?since={state["next"]}')[1]['lines'], [], 'only deliver new lines')

    def test_a_second_start_is_refused_and_cancel_stops_the_run(self):
        self.assertEqual(self.ask('POST', '/api/run', {'suites': ['coverage', 'clicks']})[0], 200)
        self.assertTrue(wait_until(lambda: any(step['title'] == 'Second step' for result in
                                               self.ask('GET', '/api/state')[1]['results'] for step in result['steps'])))
        with mock.patch.object(test_runner_window.installed_app, 'german', lambda: True):
            self.assertEqual(self.ask('POST', '/api/run', {'suites': ['quick']}), (409, {'error': 'Es läuft schon ein Test.'}),
                             'never two runs at the same time')
        began = time.time()
        self.assertEqual(self.ask('POST', '/api/cancel', {})[1], {'cancelled': True})
        state = self.finished()
        self.assertLess(time.time() - began, 20, 'cancelling has to stop the running test at once')
        self.assertEqual([(result['key'], result['status']) for result in state['results']],
                         [('clicks', 'cancelled'), ('coverage', 'cancelled')])
        self.assertEqual(state['results'][0]['steps'][1]['status'], 'cancelled')

    def test_the_window_has_its_own_symbol_in_the_taskbar(self):
        connection = http.client.HTTPConnection('127.0.0.1', self.window.port, timeout=10)
        connection.request('GET', '/favicon.ico', headers={'Host': f'127.0.0.1:{self.window.port}'})
        response = connection.getresponse()
        body = response.read()
        connection.close()
        self.assertEqual(response.status, 200, 'the icon needs no key')
        self.assertEqual(body, test_runner_window.ICON.read_bytes())
        self.assertEqual(body[:4], b'\x00\x00\x01\x00')
        self.assertIn('<link rel="icon" href="/favicon.ico">', test_runner_window.PAGE.read_text(encoding='utf-8'))
        view = Path(__file__).resolve().parents[2] / 'frontend' / 'src' / 'views' / 'admin' / 'TestCentreView.vue'
        self.assertIn('<AppIcon name="flask" />', view.read_text(encoding='utf-8'),
                      'the window shows the same flask as the button "Open the test page" (tests.ico)')

    def test_the_page_lists_the_suites_and_carries_the_key(self):
        for german, title in ((True, lambda key: test_runner_window.GERMAN_SUITES[key][0]),
                              (False, lambda key: run_tests.SUITES[key][0])):
            with mock.patch.object(test_runner_window.installed_app, 'german', lambda *args, **kwargs: german):
                status, page = self.ask('GET', '/')
            self.assertEqual(status, 200)
            self.assertNotIn('__KEY__', page)
            self.assertNotIn('__SUITES__', page)
            self.assertIn(self.window.key, page)
            self.assertIn(f"const LANG = '{'de' if german else 'en'}'", page)
            for key in test_runner_window.offered_keys():
                self.assertIn(json.dumps(title(key), ensure_ascii=False), page)
            self.assertNotIn('Golden', page, 'what changes something (golden files, audit-fix) stays with test.bat')

    def test_only_folders_of_the_results_are_opened(self):
        outside = Path(self.folder.name) / 'geheim'
        outside.mkdir()
        with self.window.runs.lock:
            self.window.runs.results.append({'key': 'x', 'title': 'x', 'status': 'ok', 'steps': [], 'run_dir': str(outside)})
        self.ask('POST', '/api/open', {'what': 'run'})
        self.ask('POST', '/api/open', {'what': '..\\..\\Windows'})
        self.assertTrue(all(folder.resolve() == run_tests.RESULTS.resolve() for folder in self.opened),
                        f'a folder outside test-results was opened: {self.opened}')

    def test_the_lines_of_the_self_test_become_steps(self):
        runs = test_runner_window.TestRuns(echo=None)
        result = {'steps': [], 'run_dir': ''}
        runs.read_line(result, '[3/36] A component is renamed ... found (4 s)')
        runs.read_line(result, '[4/36] A menu entry gets a typing error ... NOT found (2 s)')
        self.assertEqual([(step['title'], step['status'], step['seconds'], step['why']) for step in result['steps']],
                         [('A component is renamed', 'ok', 4, ''),
                          ('A menu entry gets a typing error', 'failed', 2, 'NOT found')])

    def test_the_summary_names_the_failed_test_before_the_details(self):
        lines = ['AxiosError: Network Error', '  isAxiosError: true,', ' FAIL  tests/unit/a.test.js > adds up',
                 'TypeError: object null is not iterable', 'TypeError: object null is not iterable', ' Tests  1 failed | 7 passed (8)']
        self.assertEqual(run_tests.most_important(lines),
                         [lines[2], lines[5], 'TypeError: object null is not iterable'])
        self.assertEqual(run_tests.most_important(['ValueError: no such study']), ['ValueError: no such study'])
