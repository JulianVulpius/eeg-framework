import http.client
import json
import os
import socket
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

from .hilfen import ROOT, FakeSetup, free_port, wait_until
import fenster            # noqa: E402
import starten            # noqa: E402


FAKE_BROWSER = textwrap.dedent('''
    """A browser for the tests: writes down how it was started and stays until its "window" is closed (the file
    schliessen appears in its folder). EEG_FAKE_BROWSER: sofort = ends at once and leaves nothing (the window cannot
    be followed); neustart = like Edge on Windows it starts itself a second time and ends - the second process
    keeps the lock in the profile folder as long as the window is open."""
    import json, os, subprocess, sys, time
    from pathlib import Path
    folder, words = Path(sys.argv[1]), sys.argv[2:]
    kind = os.environ.get('EEG_FAKE_BROWSER', '')
    if kind == 'neustart':
        subprocess.Popen([sys.executable, __file__, str(folder), *words], env=dict(os.environ, EEG_FAKE_BROWSER='zweiter'),
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        sys.exit(0)
    (folder / 'aufruf.json').write_text(json.dumps(words))
    if kind == 'sofort':
        sys.exit(0)
    lock = None
    if kind == 'zweiter':
        profile = Path(next(word for word in words if word.startswith('--user-data-dir=')).split('=', 1)[1])
        profile.mkdir(parents=True, exist_ok=True)
        time.sleep(0.4)
        lock = profile / os.environ['EEG_FAKE_LOCK']
        lock.write_text('')
    while not (folder / 'schliessen').exists():
        time.sleep(0.05)
    if lock:
        lock.unlink()
''')


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.dir = Path(self.folder.name)
        (self.dir / 'browser.py').write_text(FAKE_BROWSER, encoding='utf-8')
        self.browser = [sys.executable, str(self.dir / 'browser.py'), str(self.dir)]
        self.said, self.notes, self.asked, self.classic, self.seen = [], [], [], [], {}
        self.addCleanup(self.close_window)
        early = mock.patch.object(fenster, 'EARLY_EXIT', 0.0)
        early.start()
        self.addCleanup(early.stop)

    def web_server(self, key, title, port=None):
        port = port or free_port()
        return starten.Service(key, title, [sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'],
                               str(self.dir), port)

    def launcher(self, parts, prepare=(), timeout=30):
        launcher = starten.Launcher(parts=parts, prepare=list(prepare), out=self.said.append, logs=self.dir / 'logs',
                                    timeout=timeout)
        self.addCleanup(launcher.stop_all)
        return launcher

    def start(self, launcher, **options):
        result = {}
        options.setdefault('browser', self.browser)

        def target():
            result['code'] = fenster.run(
                launcher=launcher, profile=self.dir / 'profil', env={}, set_up=lambda: True, poll=0.05,
                notify=lambda text, kind='info': self.notes.append(text), ask_stop=lambda: self.asked.append(True),
                classic=lambda: self.classic.append(True) or 7,
                on_window=lambda window, status, running: self.seen.update(window=window, status=status), **options)
        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        return thread, result

    def close_window(self):
        (self.dir / 'schliessen').write_text('')

    def call(self):
        self.assertTrue(wait_until((self.dir / 'aufruf.json').exists), 'der Browser wurde nicht gestartet')
        return json.loads((self.dir / 'aufruf.json').read_text())

    def state(self):
        return self.seen['status'].snapshot() if 'status' in self.seen else {'state': 'kein Fenster'}

    def test_the_window_shows_the_start_page_then_the_app_and_closing_it_stops_everything(self):
        parts = [self.web_server('backend', 'Backend (Daten)'), self.web_server('engine', 'Engine (Marker und Geräte)')]
        prepare = [('Datenbank auf Stand bringen', [sys.executable, '-c', 'pass'], str(self.dir), True),
                   ('Alte Protokolle aufräumen', [sys.executable, '-c', 'raise SystemExit(1)'], str(self.dir), False)]
        launcher = self.launcher(parts, prepare)
        thread, result = self.start(launcher, url='http://localhost:5173')
        self.assertTrue(wait_until(lambda: self.state()['state'] == 'bereit'), '\n'.join(self.said))
        words = self.call()
        page = words[0].removeprefix('--app=')
        self.assertRegex(page, r'^http://127\.0\.0\.1:803\d/$', 'das Fenster öffnet zuerst die Startseite dieses Rechners')
        self.assertIn(f'--user-data-dir={self.dir / "profil"}', words, 'eigenes Browser-Profil: nur so endet der Browser mit dem Fenster')
        self.assertIn('--start-maximized', words, 'beim allerersten Start groß')
        self.assertFalse([word for word in words if 'remote-debugging' in word], 'kein Fernsteuerport im normalen Betrieb')
        state = json.loads(urllib.request.urlopen(page + 'status', timeout=5).read())
        self.assertEqual((state['state'], state['url']), ('bereit', 'http://localhost:5173'))
        self.assertEqual([(step['title'], step['state']) for step in state['steps']],
                         [('Datenbank auf Stand bringen', 'ok'), ('Alte Protokolle aufräumen', 'uebersprungen'),
                          ('Backend (Daten)', 'ok'), ('Engine (Marker und Geräte)', 'ok')])
        self.assertEqual(state['steps'][0]['title_en'], 'Bring the database up to date')
        self.assertTrue(thread.is_alive(), 'solange das Fenster offen ist, läuft das EEG Framework')
        self.assertEqual(launcher.ports_state()[0], 'laeuft')

        self.close_window()
        thread.join(20)
        self.assertEqual(result.get('code'), 0, '\n'.join(map(str, self.said)))
        self.assertTrue(launcher.ports_closed(6), 'das Fenster ist zu, aber ein Teil läuft weiter')
        self.assertTrue(all(part.process.poll() is not None for part in parts))
        self.assertEqual((self.notes, self.asked, self.classic), ([], [], []), 'ein normaler Lauf braucht keinen Dialog')

    def test_a_failed_start_stands_on_the_start_page_and_nothing_keeps_running(self):
        part = self.web_server('backend', 'Backend (Daten)')
        broken = ('Datenbank auf Stand bringen',
                  [sys.executable, '-c', "print('OperationalError: database is locked'); raise SystemExit(1)"], str(self.dir), True)
        launcher = self.launcher([part], [broken])
        thread, result = self.start(launcher)
        self.assertTrue(wait_until(lambda: self.state()['state'] == 'fehler'), '\n'.join(self.said))
        error = self.state()['error']
        self.assertEqual((error['title'], error['title_en']), ('Datenbank auf Stand bringen', 'Bring the database up to date'))
        self.assertIn('OperationalError: database is locked', '\n'.join(error['lines']), 'der Grund fehlt auf der Startseite')
        self.assertTrue(error['log'].endswith('start.log'), 'die Startseite nennt das Protokoll')
        self.assertIsNone(part.process, 'nach einer gescheiterten Vorbereitung darf kein Teil starten')
        self.assertTrue(thread.is_alive(), 'das Fenster bleibt offen, bis die Meldung gelesen ist')
        self.close_window()
        thread.join(20)
        self.assertEqual(result.get('code'), 1)

    def test_closing_the_window_while_the_parts_start_stops_them(self):
        silent = starten.Service('still', 'Backend (Daten)', [sys.executable, '-c', 'import time; time.sleep(120)'],
                                 str(self.dir), free_port())
        launcher = self.launcher([silent], timeout=60)
        thread, result = self.start(launcher)
        self.assertTrue(wait_until(lambda: silent.process is not None))
        self.close_window()
        thread.join(20)
        self.assertEqual(result.get('code'), 0, 'kein Warten auf Teile, wenn das Fenster schon zu ist')
        self.assertIsNotNone(silent.process.poll(), 'der gerade gestartete Teil läuft weiter')

    def test_a_browser_that_hands_its_window_over_gets_a_dialog_to_stop(self):
        part = self.web_server('backend', 'Backend (Daten)')
        launcher = self.launcher([part])
        with mock.patch.dict(os.environ, {'EEG_FAKE_BROWSER': 'sofort'}), mock.patch.object(fenster, 'LOCK_WAIT', 1.0), \
                mock.patch.object(fenster, 'EARLY_EXIT', 4.0):
            thread, result = self.start(launcher)
            thread.join(30)
        self.assertEqual(result.get('code'), 0, '\n'.join(map(str, self.said)))
        self.assertEqual(self.asked, [True], 'lässt sich das Fenster nicht verfolgen, beendet ein Dialog das EEG Framework')
        self.assertEqual(self.seen['window'].followed_by, '')
        self.assertTrue(launcher.ports_closed(6), 'nach dem Dialog läuft noch ein Teil')

    def test_a_browser_that_starts_itself_again_is_followed_by_its_profile(self):
        part = self.web_server('backend', 'Backend (Daten)')
        launcher = self.launcher([part])
        lock = fenster.profile_locks(self.dir / 'profil')[0]
        with mock.patch.dict(os.environ, {'EEG_FAKE_BROWSER': 'neustart', 'EEG_FAKE_LOCK': lock.name}), \
                mock.patch.object(fenster, 'EARLY_EXIT', 4.0):
            thread, result = self.start(launcher)
            self.assertTrue(wait_until(lambda: self.state()['state'] == 'bereit'), '\n'.join(map(str, self.said)))
            self.assertTrue(wait_until(lock.exists), 'der zweite Browser-Prozess hält das Profil nicht')
            self.assertTrue(wait_until(lambda: self.seen['window'].followed_by == 'profil'), '\n'.join(map(str, self.said)))
        time.sleep(1.5)
        self.assertTrue(thread.is_alive(), 'der gestartete Prozess ist zu Ende, das Fenster aber offen: es muss weiterlaufen')
        self.assertEqual(launcher.ports_state()[0], 'laeuft')
        self.assertEqual(self.asked, [], 'kein Dialog, solange sich das Fenster über sein Profil verfolgen lässt')
        self.close_window()
        thread.join(20)
        self.assertEqual(result.get('code'), 0, '\n'.join(map(str, self.said)))
        self.assertTrue(launcher.ports_closed(6), 'das Fenster ist zu, aber ein Teil läuft weiter')

    def test_a_part_that_ends_later_is_reported_once_and_the_window_stays(self):
        parts = [self.web_server('backend', 'Backend (Daten)'), self.web_server('engine', 'Engine (Marker und Geräte)')]
        launcher = self.launcher(parts)
        thread, result = self.start(launcher)
        self.assertTrue(wait_until(lambda: self.state()['state'] == 'bereit'), '\n'.join(self.said))
        starten.kill_tree(parts[1].process)
        self.assertTrue(wait_until(lambda: self.notes), 'ein beendeter Teil muss gemeldet werden')
        time.sleep(0.4)
        self.assertEqual(len(self.notes), 1, 'nur eine Meldung je Teil')
        self.assertIn('Engine', self.notes[0])
        self.assertTrue(thread.is_alive())
        self.close_window()
        thread.join(20)
        self.assertEqual(result.get('code'), 0)

    def test_a_running_framework_only_gets_another_window(self):
        parts = [self.web_server('backend', 'Backend (Daten)')]
        first = self.launcher(parts)
        first.start_all()
        self.assertTrue(first.wait_ready())
        again = self.launcher([starten.Service('backend', 'Backend (Daten)', ['nie'], str(self.dir), parts[0].port)])
        thread, result = self.start(again, url='http://localhost:5173')
        thread.join(20)
        self.assertEqual(result.get('code'), 0)
        self.assertEqual(self.call()[0], '--app=http://localhost:5173', 'das zweite Fenster öffnet gleich die App')
        self.assertIsNone(again.parts[0].process, 'ein zweiter Start darf nichts noch einmal starten')
        self.assertEqual(first.ports_state()[0], 'laeuft', 'der zweite Start hat das laufende EEG Framework beendet')

    def test_a_half_running_framework_is_explained_in_a_dialog(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as taken:
            taken.bind(('127.0.0.1', 0))
            taken.listen(1)
            parts = [self.web_server('backend', 'Backend (Daten)', taken.getsockname()[1]),
                     self.web_server('engine', 'Engine (Marker und Geräte)')]
            thread, result = self.start(self.launcher(parts))
            thread.join(20)
        self.assertEqual(result.get('code'), 1)
        self.assertEqual(len(self.notes), 1)
        self.assertIn(str(parts[0].port), self.notes[0], 'der Dialog nennt den belegten Port')
        self.assertFalse((self.dir / 'aufruf.json').exists(), 'ohne Start kein Fenster')

    def test_without_setup_or_without_a_browser_nothing_is_started(self):
        launcher = self.launcher([self.web_server('backend', 'Backend (Daten)')])
        code = fenster.run(launcher=launcher, browser=self.browser, set_up=lambda: False, env={},
                           notify=lambda text, kind='info': self.notes.append(text))
        self.assertEqual((code, len(self.notes)), (1, 1))
        self.assertIn('setup.bat', self.notes[0])
        code = fenster.run(launcher=launcher, env={'EEG_APP_BROWSER': str(self.dir / 'gibt-es-nicht.exe')},
                           set_up=lambda: True, classic=lambda: self.classic.append(True) or 7)
        self.assertEqual((code, self.classic), (7, [True]))
        self.assertIsNone(launcher.parts[0].process)
        self.assertFalse((self.dir / 'aufruf.json').exists())

    def test_the_start_page_answers_this_computer_only(self):
        status = fenster.Status(['Datenbank auf Stand bringen'])
        page = fenster.StartPage(status, port=free_port())
        self.addCleanup(page.close)
        port = page.server.server_address[1]

        def ask(path, host=None, method='GET'):
            connection = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
            connection.request(method, path, headers={'Host': host or f'127.0.0.1:{port}'})
            response = connection.getresponse()
            body = response.read().decode('utf-8', errors='replace')
            connection.close()
            return response.status, body, response
        code, body, response = ask('/')
        self.assertEqual(code, 200)
        self.assertIn('<title>EEG Framework</title>', body)
        self.assertEqual(response.getheader('Cache-Control'), 'no-store')
        self.assertIn("default-src 'none'", response.getheader('Content-Security-Policy'))
        code, body, _ = ask('/status')
        self.assertEqual((code, json.loads(body)['steps'][0]['state']), (200, 'wartet'))
        self.assertEqual(ask('/status', host='boese.example')[0], 403, 'eine fremde Webseite darf den Stand nicht lesen')
        self.assertEqual(ask('/status', host=f'localhost:{port}')[0], 200)
        self.assertEqual(ask('/../starten.py')[0], 404, 'die Startseite gibt keine Dateien heraus')
        self.assertEqual(ask('/status', method='POST')[0], 501, 'die Startseite nimmt nichts entgegen')
        status.step('Datenbank auf Stand bringen', 'fehler', ['zu viel'] * 30, 'x.log')
        error = json.loads(ask('/status')[1])['error']
        self.assertEqual(len(error['lines']), 12, 'höchstens die letzten Zeilen')

    def test_the_start_page_is_bilingual_and_writes_no_markup_from_the_state(self):
        page = fenster.PAGE.read_text(encoding='utf-8')
        for text in ('wird gestartet', 'is starting', 'Der Start hat nicht geklappt', 'The start did not work',
                     'Wenn Sie dieses Fenster schließen, wird das EEG Framework beendet', 'Closing this window stops the EEG Framework'):
            self.assertIn(text, page)
        self.assertNotIn('innerHTML', page, 'Texte aus dem Stand kommen als Text auf die Seite, nie als HTML')
        self.assertIn('if (state.state === \'bereit\' && local(state.url))', page, 'geöffnet wird nur eine Adresse dieses Rechners')
        for file in (fenster.PAGE, ROOT / 'frontend' / 'index.html'):
            self.assertIn('<meta name="google" content="notranslate">', file.read_text(encoding='utf-8'),
                          f'{file.name}: sonst bietet der Browser an, die App zu übersetzen (sie hat ihre eigene Sprachwahl)')
        self.assertEqual(fenster.ICON.read_bytes()[:4], b'\x00\x00\x01\x00')
        self.assertEqual((ROOT / 'frontend' / 'public' / 'favicon.ico').read_bytes(), fenster.ICON.read_bytes(),
                         'das Fenster der App und die Startseite tragen dasselbe Symbol')

    def test_every_step_has_an_english_name(self):
        for mode in ('lokal', 'netz'):
            titles = [title for title, *_ in starten.preparation(mode)] + [part.title for part in starten.services(mode)]
            missing = [title for title in titles if title not in fenster.ENGLISH]
            self.assertEqual(missing, [], 'Schritte ohne englischen Namen (fenster.ENGLISH) - die Startseite zeigte sie deutsch')

    def test_the_browser_is_found_like_kiosk_bat_finds_it(self):
        env = {'ProgramFiles(x86)': str(self.dir / 'pf86'), 'ProgramFiles': str(self.dir / 'pf'),
               'LOCALAPPDATA': str(self.dir / 'lokal')}
        edge = str(Path(env['ProgramFiles(x86)'], 'Microsoft', 'Edge', 'Application', 'msedge.exe'))
        chrome = str(Path(env['LOCALAPPDATA'], 'Google', 'Chrome', 'Application', 'chrome.exe'))
        other = str(self.dir / 'vivaldi.exe')

        def find(there, env=env):
            return fenster.find_browser(env, exists=lambda path: path in there, which=lambda name: None, windows=True)
        self.assertEqual(find({edge, chrome}), edge, 'Edge zuerst: es gehört zu Windows 10 und 11')
        self.assertEqual(find({chrome}), chrome)
        self.assertIsNone(find(set()))
        self.assertEqual(find({other, edge}, {**env, 'EEG_APP_BROWSER': other}), other)
        self.assertIsNone(find({edge}, {**env, 'EEG_APP_BROWSER': str(self.dir / 'gibt-es-nicht.exe')}),
                          'ein genannter Browser, den es nicht gibt, wird nicht still ersetzt')
        self.assertEqual(fenster.find_browser({}, which=lambda name: f'/usr/bin/{name}' if name == 'chromium' else None,
                                              windows=False, platform='linux'), '/usr/bin/chromium')
        profile = fenster.profile_dir(env, windows=True)
        self.assertEqual(profile, Path(env['LOCALAPPDATA']) / 'eeg-framework-app')
        self.assertNotIn('kiosk', profile.name, 'der Probandenmodus (kiosk.bat) hat sein eigenes Profil')
        self.assertEqual(fenster.profile_dir({'EEG_APP_PROFILE': str(self.dir / 'anders')}), self.dir / 'anders')
        later = fenster.browser_command(edge, 'http://127.0.0.1:8030/', profile, first_start=False)
        self.assertEqual(later[:3], [edge, '--app=http://127.0.0.1:8030/', f'--user-data-dir={profile}'])
        self.assertNotIn('--start-maximized', later, 'später merkt sich der Browser, wo das Fenster lag')
        self.assertIn('--edge-skip-compat-layer-relaunch', later, 'Edge soll sich nicht selbst ein zweites Mal starten')
        self.assertEqual([path.name for path in fenster.profile_locks(profile, windows=True)], ['lockfile'])
        self.assertEqual([path.name for path in fenster.profile_locks(profile, windows=False)], ['SingletonLock'])
        self.assertIn('--remote-debugging-port=9333', fenster.browser_command(edge, 'x', profile, debug_port=9333))

    def test_the_symbol_starts_without_console_windows_and_children_end_with_it(self):
        self.assertEqual(starten.popen_kwargs(True), {'creationflags': starten.NO_WINDOW} if starten.WINDOWS
                         else {'start_new_session': True})
        source = (ROOT / 'tools' / 'fenster.py').read_text(encoding='utf-8')
        self.assertIn('starten.Launcher(mode, out=Log(starten.LOGS), hidden=True, job=Job(breakaway_ok=True))', source,
                      'das Symbol startet die Teile ohne eigene Fenster und in einem Job, der sie mit dem Programm beendet')
        batch = (ROOT / 'tools' / 'fenster.bat').read_text(encoding='utf-8')
        self.assertIn('start "" backend\\venv\\Scripts\\pythonw.exe tools\\fenster.py', batch)
        job = fenster.Job()
        if not starten.WINDOWS:
            self.assertIsNone(job.handle)
            return
        code = textwrap.dedent(f'''
            import os, subprocess, sys
            sys.path.insert(0, {str(ROOT / 'tools')!r})
            import fenster
            child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])
            print(child.pid if fenster.Job().add(child) else 'kein Job', flush=True)
            os._exit(0)
        ''')
        answer = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=60).stdout.strip()
        self.assertTrue(answer.isdigit(), f'der Job ließ sich nicht anlegen: {answer!r}')
        listed = lambda: answer in subprocess.run(['tasklist', '/FI', f'PID eq {answer}', '/NH'], capture_output=True,  # noqa: E731
                                                  text=True).stdout
        self.assertTrue(wait_until(lambda: not listed(), 15),
                        'das Kind lief weiter, obwohl sein Startprogramm beendet war (Job "kill on close" wirkt nicht)')

    def test_a_symbol_of_an_older_version_is_replaced(self):
        setup = FakeSetup(self.dir / 'projekt')
        setup.execute()
        self.assertTrue(setup.shortcuts_done())
        setup.links['EEG Framework starten'] = (str(setup.root / 'tools' / 'starten.bat'), '')
        setup.links['EEG Framework testen'] = (str(setup.root / 'backend' / 'venv' / 'Scripts' / 'pythonw.exe'), '')
        setup.links['EEG Framework einrichten'] = (r'C:\anderer Ordner\setup.bat', '')
        self.assertFalse(setup.shortcuts_done(), 'die drei früheren Symbole müssen als veraltet gelten')
        setup.execute()
        self.assertNotIn('EEG Framework starten', setup.links)
        self.assertNotIn('EEG Framework testen', setup.links)
        self.assertIn('EEG Framework einrichten', setup.links, 'ein Symbol eines anderen Ordners bleibt')
        target = setup.links[setup.shortcut_list()[0][0]][0]
        self.assertEqual(Path(target).name, 'fenster.bat')
        self.assertTrue(setup.shortcuts_done())
