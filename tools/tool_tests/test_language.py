import json
import os
import re
import sys
import tempfile
import textwrap
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from .helpers import ROOT, free_port, make_files
import app_window            # noqa: E402
import support_package         # noqa: E402
import build_installer    # noqa: E402
import installed_app              # noqa: E402
import launch            # noqa: E402


FAKE_BACKEND = textwrap.dedent("""
    import json, sys
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps({'default_language': sys.argv[2], 'needs_setup': True}).encode() if self.path == '/api/auth/state/' else b'ok'
            self.send_response(200)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    HTTPServer(('127.0.0.1', int(sys.argv[1])), Handler).serve_forever()
""")
ENGLISH_WORDS = ('running', 'did not', 'has ended', 'Please', 'window', 'close', 'Logs', 'seconds', 'Backup', 'database',
                 'passed', 'opens', 'Language', 'FAILED', 'answer', 'again')


class LanguageTests(unittest.TestCase):

    def test_the_language_is_read_from_the_note_of_the_setup_program(self):
        with tempfile.TemporaryDirectory() as folder:
            root, note = Path(folder), Path(folder) / installed_app.LANGUAGE_FILE
            self.assertEqual(installed_app.language(root, {}), '', 'a project folder has no opinion')
            for text, expected in (('[Setup]\nSprache=en\n', 'en'), ('[Setup]\r\nSprache=de\r\n', 'de'),
                                   ('﻿[Setup]\r\n Sprache = EN \r\n', 'en'), ('[Setup]\nSprache=fr\n', ''),
                                   ('[Setup]\nSprache=\n', ''), ('anything', ''), ('', '')):
                note.write_text(text, encoding='utf-8')
                self.assertEqual(installed_app.language(root, {}), expected, repr(text))
            note.write_bytes('[Setup]\r\nSprache=en\r\n'.encode('utf-16-le'))
            self.assertEqual(installed_app.language(root, {}), 'en')
            note.write_text('[Setup]\nSprache=en\n', encoding='utf-8')
            self.assertEqual(installed_app.language(root, {'EEG_LANGUAGE': 'de'}), 'de')
            self.assertEqual(installed_app.language(root, {'EEG_LANGUAGE': 'xx'}), 'en', 'an unknown language does not count')

    def test_the_setup_program_asks_for_the_language_and_notes_it(self):
        script = build_installer.script_text()
        self.assertIn('ShowLanguageDialog=yes', script, 'without the question the language of Windows decides')
        self.assertIn('Name: "de"; MessagesFile: "compiler:Languages\\German.isl"', script)
        self.assertIn('Name: "en"; MessagesFile: "compiler:Default.isl"', script)
        self.assertIn('Filename: "{app}\\' + installed_app.LANGUAGE_FILE + '"; Section: "Setup"; Key: "Sprache"; String: "{language}"', script)
        self.assertEqual(installed_app.LANGUAGES, ('de', 'en'), 'the names of the languages in the setup script '
                                                                '([Languages])')
        names = dict(re.findall(r'^#define (\w+(?:De|En)) (.+)$', script, re.M))
        self.assertEqual(sorted(names), ['DataDe', 'DataEn', 'HelpDe', 'HelpEn', 'LabDe', 'LabEn', 'RemoveDe', 'RemoveEn'])
        for name in names:
            self.assertIn('Type: files; Name: "{group}\\{#' + name + '}.lnk"', script,
                          f'the start menu entry {name} would be there twice after a setup in the other language')
            self.assertIn(f'{name[-2:].lower()}.' + {'Lab': 'LabNetwork', 'Data': 'DataFolder', 'Help': 'HelpPackage',
                                                    'Remove': 'Remove'}[name[:-2]] + '={#' + name + '}', script)
        for message in ('LabNetwork', 'DataFolder', 'HelpPackage', 'Remove'):
            self.assertIn('Name: "{group}\\{cm:' + message + '}"', script)
        self.assertNotIn('Name: "{group}"', script, 'never delete the whole start menu folder')
        self.assertNotIn('{cm:UninstallProgram', script, 'the name of the entry for removing is in the script itself '
                                                         '(RemoveDe/RemoveEn)')
        build = (ROOT / 'tools' / 'build_installer.py').read_text(encoding='utf-8')
        self.assertIn("'/LANG=en'", build)
        self.assertIn("'/LANG=de'", build)
        self.assertIn('self.language_probe()', build)
        self.assertFalse(build_installer.wanted(installed_app.LANGUAGE_FILE), 'the setup writes the note, it does not come '
                                                                              'from the project folder')

    def test_the_start_passes_the_language_on_to_the_login_page(self):
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(launch.rt, 'child_env', lambda: {'EEG_LANGUAGE': 'en'}):
                self.assertEqual(launch.Launcher(parts=[], prepare=[]).env.get('EEG_DEFAULT_LANGUAGE'), 'en')
            with mock.patch.object(launch.rt, 'child_env', lambda: {'EEG_LANGUAGE': 'en', 'EEG_DEFAULT_LANGUAGE': 'de'}):
                self.assertEqual(launch.Launcher(parts=[], prepare=[]).env.get('EEG_DEFAULT_LANGUAGE'), 'de',
                                 'whoever sets the language of the login page keeps it')
            with mock.patch.object(launch.rt, 'child_env', lambda: {}), mock.patch.object(installed_app, 'language', lambda root=None, env=None: ''):
                self.assertNotIn('EEG_DEFAULT_LANGUAGE', launch.Launcher(parts=[], prepare=[]).env, 'project folder: no '
                                                                                                    'default')
            script = Path(folder) / 'backend.py'
            script.write_text(FAKE_BACKEND, encoding='utf-8')
            for told, good in (('en', True), ('', False)):
                port, said = free_port(), []
                part = launch.Service('backend', 'Server with app and data', [sys.executable, str(script), str(port), told], folder, port)
                launcher = launch.Launcher(parts=[part], prepare=[], out=said.append, logs=Path(folder) / 'logs',
                                            env={**os.environ, 'EEG_DEFAULT_LANGUAGE': 'en'})
                self.addCleanup(launcher.stop_all)
                launcher.start_all()
                self.assertTrue(launcher.wait_ready(), '\n'.join(said))
                self.assertEqual(launcher.check_answers(), good, '\n'.join(said))
                launcher.stop_all()
                line = [text for text in said if 'Language of the installation (en)' in text]
                self.assertEqual(len(line), 1, '\n'.join(said))
                self.assertIn('[OK]' if good else '[FAILED]', line[0])
        self.assertTrue(installed_app.german({'EEG_LANGUAGE': 'de', 'LANG': 'en_US.UTF-8'}))
        self.assertFalse(installed_app.german({'EEG_LANGUAGE': 'en', 'LANG': 'de_DE.UTF-8'}))
        self.assertIn("(f'?lang={chosen}' if chosen else '')", (ROOT / 'tools' / 'app_window.py').read_text(encoding='utf-8'))
        page = app_window.PAGE.read_text(encoding='utf-8')
        self.assertIn("var chosen = (/[?&]lang=(de|en)(&|$)/.exec(window.location.search) || [])[1]", page)
        self.assertIn("var german = chosen ? chosen === 'de' :", page, 'the chosen language goes before the one of the '
                                                                       'browser')

    def test_a_german_installation_speaks_german_in_its_console(self):
        self.assertIs(launch.speaker('en', print), print)
        for language in ('de', ''):
            heard = []
            launch.speaker(language, heard.append)(' Closed.')
            self.assertEqual(heard, [' Beendet.'], 'without a chosen language the console speaks German')
        with tempfile.TemporaryDirectory() as folder:
            said = []
            out = launch.speaker('de', said.append)
            port = free_port()
            good = launch.Service('a', 'Server with app and data', [sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], folder, port)
            broken = launch.Service('broken', 'Engine (markers and devices)', [sys.executable, '-c', "print('boom'); raise SystemExit(3)"], folder, free_port())
            steps = [('Bring the database up to date', [sys.executable, '-c', 'print(1)'], folder, True),
                     ('Tidy up logs and trash', [sys.executable, '-c', 'raise SystemExit(2)'], folder, False)]
            launcher = launch.Launcher(parts=[good], prepare=steps, out=out, logs=Path(folder) / 'logs', open_browser=lambda url: None)
            self.addCleanup(launcher.stop_all)
            self.assertTrue(launcher.prepare_all(), '\n'.join(said))
            launcher.start_all()
            self.assertTrue(launcher.wait_ready(), '\n'.join(said))
            self.assertTrue(launcher.check_answers())
            launcher.stop_all()
            failing = launch.Launcher(parts=[broken], prepare=[], out=out, logs=Path(folder) / 'logs2', timeout=20)
            self.addCleanup(failing.stop_all)
            failing.start_all()
            self.assertFalse(failing.wait_ready())
            for line in (' EEG Framework - start probe (lab network)', ' The EEG Framework is already running. The app opens in the browser: x',
                         ' A part is already running or a port is in use: 8000.', ' Please close these windows and start again.',
                         ' Probably an old window is still open (backend, engine, frontend or "EEG Framework").',
                         ' The parts are starting (this takes a few seconds) ...', ' Start probe passed.', ' Start probe NOT passed, see above.',
                         ' [OK]     After closing all ports are free again', ' [FAILED] A port is still in use after closing. A part keeps running.',
                         ' The app is open in the browser: x', ' Keep this window open while you work.', ' To quit: close this window.',
                         ' Logs of the parts: x', ' Closed.', '          To restart, close this window and start the EEG Framework again.',
                         ' [OK]     Language of the installation (de): the login page starts in it',
                         ' [FAILED]     Language of the installation (de): the backend tells the login page ""'):
                out(line)
            text = '\n'.join(said)
            left = sorted({word for word in ENGLISH_WORDS if word in text})
            self.assertEqual(left, [], f'English words in the German console (add them to launch.CONSOLE_GERMAN):\n{text}')
            for expected in ('Datenbank auf Stand bringen', 'Protokolle und Papierkorb aufräumen', 'Server mit App und Daten',
                             'läuft (Port', 'Engine (Marker und Geräte) wurde beendet (Code 3)', 'Startprobe bestanden.', '[FEHLER]'):
                self.assertIn(expected, text)
        for mode in ('local', 'lan', 'installed'):
            for title in [title for title, *_ in launch.preparation(mode)] + [part.title for part in launch.services(mode)]:
                self.assertNotEqual(launch.in_german(title), title, title)
        with mock.patch.object(installed_app, 'language', lambda root=None, env=None: 'en'):
            self.assertTrue(installed_app.older_program_lines('0.24.0', '0.25.0')[0].startswith('This data was last used by version 0.25.0'))
        with mock.patch.object(installed_app, 'language', lambda root=None, env=None: ''):
            self.assertTrue(installed_app.older_program_lines('0.24.0', '0.25.0')[0].startswith('Diese Daten wurden zuletzt mit Version 0.25.0'))

    def test_the_help_package_speaks_the_language_of_the_installation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'Program'
            make_files(root, ['backend/manage.py'])
            (root / 'VERSION').write_text('0.25.0\n', encoding='utf-8')
            env = {'USERPROFILE': str(Path(folder) / 'Benutzer'), 'HOME': str(Path(folder) / 'Benutzer')}
            now = __import__('datetime').datetime(2026, 11, 17, 9, 5)

            def package(target):
                path = support_package.build(root, env, target=Path(folder) / target, out=lambda text: None, with_programs=False, now=now)
                with zipfile.ZipFile(path) as archive:
                    return {name: archive.read(name).decode('utf-8') for name in archive.namelist()}

            german = package('de')
            self.assertIn('LIESMICH.txt', german)
            self.assertNotIn('README.txt', german)
            self.assertLess(german['LIESMICH.txt'].index('Hilfepaket'), german['LIESMICH.txt'].index('help package'))
            self.assertIn('Language of the setup:    (none chosen)', german['overview.txt'])
            (root / installed_app.LANGUAGE_FILE).write_text('[Setup]\nSprache=en\n', encoding='utf-8')
            english = package('en')
            self.assertIn('README.txt', english)
            self.assertNotIn('LIESMICH.txt', english)
            self.assertLess(english['README.txt'].index('help package'), english['README.txt'].index('Hilfepaket'))
            self.assertIn('NICHT drin', english['README.txt'], 'both languages are in every copy')
            self.assertIn('Language of the setup:    en', english['overview.txt'])
        self.assertIn("SetConsoleTitleW('EEG Framework - help package')", (ROOT / 'tools' / 'support_package.py').read_text(encoding='utf-8'))

    def test_the_package_brings_manual_and_guide_in_both_languages(self):
        self.assertEqual(build_installer.DOCS, ('docs/MANUAL.de.md', 'docs/MANUAL.md', 'docs/INSTALLATION.de.md', 'docs/INSTALLATION.md'))
        for name in build_installer.DOCS:
            self.assertTrue((ROOT / name).is_file(), name)
            self.assertTrue(build_installer.wanted(name), name)
        self.assertFalse(build_installer.wanted('docs/TESTS.md'), 'documents for the development stay in the project folder')
        build = (ROOT / 'frontend' / 'scripts' / 'build-if-needed.mjs').read_text(encoding='utf-8')
        for name in ('MANUAL.de.md', 'MANUAL.md'):
            self.assertIn(f"'../docs/{name}'", build)
        self.assertIn('(INSTALLATION.md)', (ROOT / 'docs' / 'INSTALLATION.de.md').read_text(encoding='utf-8'))
        self.assertIn('(INSTALLATION.de.md)', (ROOT / 'docs' / 'INSTALLATION.md').read_text(encoding='utf-8'))
        self.assertIn('(INSTALLATION.md)', (ROOT / 'docs' / 'MANUAL.md').read_text(encoding='utf-8'))
        self.assertIn('(INSTALLATION.de.md)', (ROOT / 'docs' / 'MANUAL.de.md').read_text(encoding='utf-8'))


class ToolLanguageTests(unittest.TestCase):
    def test_the_tools_follow_the_installation_else_windows(self):
        self.assertTrue(installed_app.german({'EEG_LANGUAGE': 'de', 'LANG': 'en_US.UTF-8'}))
        self.assertFalse(installed_app.german({'EEG_LANGUAGE': 'en', 'LANG': 'de_DE.UTF-8'}))
        self.assertEqual(installed_app.tr('Ja', 'Yes', {'EEG_LANGUAGE': 'en'}), 'Yes')

    def test_the_test_page_speaks_both_languages(self):
        import test_runner_window
        english = test_runner_window.suites_for_page(german=False)
        german = test_runner_window.suites_for_page(german=True)
        self.assertEqual([group['title'] for group in english], ['Recommended', 'Single parts', 'Special checks'])
        self.assertEqual([s['key'] for g in english for s in g['suites']], [s['key'] for g in german for s in g['suites']])
        self.assertTrue(all(suite['description'] for group in english for suite in group['suites']))
        page = (ROOT / 'tools' / 'test_runner_window.html').read_text(encoding='utf-8')
        self.assertIn("const LANG = '__LANG__' === 'en' ? 'en' : 'de'", page)
        setup_page = (ROOT / 'tools' / 'setup_window.html').read_text(encoding='utf-8')
        for word in ("page: 'EEG Framework: Einrichten'", "page: 'EEG Framework: Setup'"):
            self.assertIn(word, setup_page)

    def test_every_step_of_a_run_has_its_name_in_the_test_centre(self):
        shorts = [step.short for *_, steps in launch.rt.SUITES.values() if steps for step in steps(ROOT, ())]
        keys = {re.sub('[^a-z0-9]+', '_', short[:52].strip().lower()) for short in shorts}
        for language in ('de', 'en'):
            texts = json.loads((ROOT / 'frontend' / 'src' / 'locales' / f'{language}.json').read_text(encoding='utf-8'))
            self.assertEqual(sorted(keys - set(texts['test_centre']['step_names'])), [], f'test_centre.step_names in {language}.json')


if __name__ == '__main__':
    unittest.main()
