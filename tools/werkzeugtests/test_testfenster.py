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

from .hilfen import wait_until
import run_tests          # noqa: E402
import testfenster        # noqa: E402


FAKE_RUNNER = textwrap.dedent('''
    import sys, time
    key = sys.argv[1]
    print('=== Probe: ' + key + ' ===')
    print('Protokolle: ' + sys.argv[2])
    print('[1/2] Erster Schritt (zur Probe)')
    print('    irgendeine Ausgabe')
    print('    -> OK (3 s)')
    print('[2/2] Zweiter Schritt', flush=True)
    if key == 'klick':
        time.sleep(120)
    if key == 'engine':
        print('    -> \\u00fcbersprungen: Die Pakete fehlen. Abhilfe: setup.bat')
        sys.exit(2)
    if key == 'frontend':
        print('    -> FEHLER (1 s)')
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
        self.window = testfenster.TestWindow(
            command=lambda key: [sys.executable, '-u', str(runner), key, str(Path(self.folder.name) / 'lauf')],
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
        self.assertTrue(wait_until(lambda: not self.ask('GET', '/api/state')[1]['running'], 30), 'der Lauf endet nicht')
        return self.ask('GET', '/api/state')[1]

    def test_the_page_answers_this_computer_only_and_needs_the_key(self):
        port = self.window.port
        self.assertEqual(self.ask('GET', '/')[0], 200)
        self.assertEqual(self.ask('GET', '/', host=f'boese.example:{port}')[0], 403,
                         'ein fremder Name im Host-Kopf: so leiten andere Webseiten ihren Namen auf diesen Rechner um')
        self.assertEqual(self.ask('GET', '/api/state', key=False)[0], 403, 'ohne Schlüssel darf niemand den Stand lesen')
        self.assertEqual(self.ask('POST', '/api/run', {'suites': ['schnell']}, key=False)[0], 403,
                         'ohne Schlüssel darf niemand Tests starten')
        self.assertEqual(self.ask('POST', '/api/run', {'suites': ['schnell']}, key='falsch')[0], 403)
        self.assertEqual(self.ask('POST', '/api/run', {'suites': ['schnell']}, origin='http://boese.example')[0], 403)
        self.assertEqual(self.ask('POST', '/api/run', {'suites': ['schnell']}, content_type='text/plain')[0], 415,
                         'nur JSON: ein Formular einer fremden Webseite kommt so nicht durch')
        self.assertEqual(self.ask('POST', '/api/quit', {}, key=False)[0], 403)
        self.assertEqual(self.ask('GET', '/api/state')[1]['results'], [], 'keiner der abgewiesenen Versuche hat etwas gestartet')
        self.assertEqual(self.window.server.server_address[0], '127.0.0.1', 'die Testseite darf nur auf diesem Rechner lauschen')

    def test_only_the_offered_suites_can_be_started(self):
        for suites in (['golden'], ['audit-fix'], ['schnell', 'hook'], ['schnell & calc'], [], 'schnell', None, [['schnell']]):
            self.assertEqual(self.ask('POST', '/api/run', {'suites': suites})[0], 400, f'{suites!r} darf nicht starten')
        self.assertEqual(self.ask('GET', '/api/state')[1]['results'], [])
        for key in testfenster.offered_keys():
            self.assertIn(key, run_tests.SUITES, f'die Testseite bietet "{key}" an, test.bat kennt es nicht')
        for covered in testfenster.COVERS['alles']:
            self.assertIn(covered, testfenster.offered_keys())

    def test_a_run_shows_every_step_and_the_result(self):
        status, answer = self.ask('POST', '/api/run', {'suites': ['engine', 'frontend', 'schnell']})
        self.assertEqual((status, answer['started']), (200, ['schnell', 'frontend', 'engine']), 'Reihenfolge wie auf der Seite')
        state = self.finished()
        self.assertEqual([(result['key'], result['status']) for result in state['results']],
                         [('schnell', 'ok'), ('frontend', 'fehler'), ('engine', 'uebersprungen')])
        steps = {result['key']: result['steps'] for result in state['results']}
        self.assertEqual([(step['title'], step['status'], step['seconds']) for step in steps['schnell']],
                         [('Erster Schritt (zur Probe)', 'ok', 3), ('Zweiter Schritt', 'ok', 1)])
        self.assertEqual(steps['frontend'][1]['status'], 'fehler')
        self.assertEqual((steps['engine'][1]['status'], steps['engine'][1]['why']),
                         ('uebersprungen', 'Die Pakete fehlen. Abhilfe: setup.bat'))
        self.assertIn('    irgendeine Ausgabe', state['lines'])
        self.assertEqual(self.ask('GET', f'/api/state?since={state["next"]}')[1]['lines'], [], 'nur neue Zeilen nachliefern')

    def test_a_second_start_is_refused_and_cancel_stops_the_run(self):
        self.assertEqual(self.ask('POST', '/api/run', {'suites': ['abdeckung', 'klick']})[0], 200)
        self.assertTrue(wait_until(lambda: any(step['title'] == 'Zweiter Schritt' for result in
                                               self.ask('GET', '/api/state')[1]['results'] for step in result['steps'])))
        self.assertEqual(self.ask('POST', '/api/run', {'suites': ['schnell']})[0], 409, 'nie zwei Läufe gleichzeitig')
        began = time.time()
        self.assertEqual(self.ask('POST', '/api/cancel', {})[1], {'cancelled': True})
        state = self.finished()
        self.assertLess(time.time() - began, 20, 'Abbrechen muss den laufenden Test sofort beenden')
        self.assertEqual([(result['key'], result['status']) for result in state['results']],
                         [('klick', 'abgebrochen'), ('abdeckung', 'abgebrochen')])
        self.assertEqual(state['results'][0]['steps'][1]['status'], 'abgebrochen')

    def test_the_window_has_its_own_symbol_in_the_taskbar(self):
        connection = http.client.HTTPConnection('127.0.0.1', self.window.port, timeout=10)
        connection.request('GET', '/favicon.ico', headers={'Host': f'127.0.0.1:{self.window.port}'})
        response = connection.getresponse()
        body = response.read()
        connection.close()
        self.assertEqual(response.status, 200, 'das Symbol braucht keinen Schlüssel')
        self.assertEqual(body, testfenster.ICON.read_bytes())
        self.assertEqual(body[:4], b'\x00\x00\x01\x00')
        self.assertIn('<link rel="icon" href="/favicon.ico">', testfenster.PAGE.read_text(encoding='utf-8'))
        view = Path(__file__).resolve().parents[2] / 'frontend' / 'src' / 'views' / 'admin' / 'TestCentreView.vue'
        self.assertIn('<AppIcon name="flask" />', view.read_text(encoding='utf-8'),
                      'das Fenster zeigt denselben Kolben wie der Knopf "Testseite öffnen" (testen.ico)')

    def test_the_page_lists_the_suites_and_carries_the_key(self):
        for german, title in ((True, lambda key: run_tests.SUITES[key][0]),
                              (False, lambda key: testfenster.ENGLISH_SUITES[key][0])):
            with mock.patch.object(testfenster.paket, 'german', lambda *args, **kwargs: german):
                status, page = self.ask('GET', '/')
            self.assertEqual(status, 200)
            self.assertNotIn('__KEY__', page)
            self.assertNotIn('__SUITES__', page)
            self.assertIn(self.window.key, page)
            self.assertIn(f"const LANG = '{'de' if german else 'en'}'", page)
            for key in testfenster.offered_keys():
                self.assertIn(json.dumps(title(key), ensure_ascii=False), page)
            self.assertNotIn('Golden', page, 'was etwas ändert (Golden-Dateien, audit-fix), bleibt bei test.bat')

    def test_only_folders_of_the_results_are_opened(self):
        outside = Path(self.folder.name) / 'geheim'
        outside.mkdir()
        with self.window.runs.lock:
            self.window.runs.results.append({'key': 'x', 'title': 'x', 'status': 'ok', 'steps': [], 'run_dir': str(outside)})
        self.ask('POST', '/api/open', {'what': 'run'})
        self.ask('POST', '/api/open', {'what': '..\\..\\Windows'})
        self.assertTrue(all(folder.resolve() == run_tests.RESULTS.resolve() for folder in self.opened),
                        f'geöffnet wurde ein Ordner außerhalb von test-results: {self.opened}')

    def test_the_lines_of_the_self_test_become_steps(self):
        runs = testfenster.TestRuns(echo=None)
        result = {'steps': [], 'run_dir': ''}
        runs.read_line(result, '[3/36] Eine Komponente wird umbenannt ... erkannt (4 s)')
        runs.read_line(result, '[4/36] Ein Menüeintrag bekommt einen Tippfehler ... NICHT erkannt (2 s)')
        self.assertEqual([(step['title'], step['status'], step['seconds'], step['why']) for step in result['steps']],
                         [('Eine Komponente wird umbenannt', 'ok', 4, ''),
                          ('Ein Menüeintrag bekommt einen Tippfehler', 'fehler', 2, 'NICHT erkannt')])
