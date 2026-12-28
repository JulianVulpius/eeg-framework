import os
import re
import sys
import tempfile
import textwrap
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from .hilfen import ROOT, free_port, make_files
import fenster            # noqa: E402
import hilfepaket         # noqa: E402
import installer_bauen    # noqa: E402
import paket              # noqa: E402
import starten            # noqa: E402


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
GERMAN_WORDS = ('läuft', 'nicht', 'wurde', 'Bitte', 'Fenster', 'schließen', 'Protokolle', 'geklappt', 'Sekunden', 'Sicherung',
                'Datenbank', 'bestanden', 'Beenden', 'geöffnet', 'Sprache', 'FEHLER')


class LanguageTests(unittest.TestCase):

    def test_the_language_is_read_from_the_note_of_the_setup_program(self):
        with tempfile.TemporaryDirectory() as folder:
            root, note = Path(folder), Path(folder) / paket.LANGUAGE_FILE
            self.assertEqual(paket.language(root, {}), '', 'ein Projektordner hat keine Meinung')
            for text, expected in (('[Setup]\nSprache=en\n', 'en'), ('[Setup]\r\nSprache=de\r\n', 'de'),
                                   ('﻿[Setup]\r\n Sprache = EN \r\n', 'en'), ('[Setup]\nSprache=fr\n', ''),
                                   ('[Setup]\nSprache=\n', ''), ('irgendetwas', ''), ('', '')):
                note.write_text(text, encoding='utf-8')
                self.assertEqual(paket.language(root, {}), expected, repr(text))
            note.write_bytes('[Setup]\r\nSprache=en\r\n'.encode('utf-16-le'))
            self.assertEqual(paket.language(root, {}), 'en')
            note.write_text('[Setup]\nSprache=en\n', encoding='utf-8')
            self.assertEqual(paket.language(root, {'EEG_LANGUAGE': 'de'}), 'de')
            self.assertEqual(paket.language(root, {'EEG_LANGUAGE': 'xx'}), 'en', 'eine unbekannte Sprache zählt nicht')

    def test_the_setup_program_asks_for_the_language_and_notes_it(self):
        script = installer_bauen.script_text()
        self.assertIn('ShowLanguageDialog=yes', script, 'ohne die Frage entscheidet die Sprache von Windows')
        self.assertIn('Name: "de"; MessagesFile: "compiler:Languages\\German.isl"', script)
        self.assertIn('Name: "en"; MessagesFile: "compiler:Default.isl"', script)
        self.assertIn('Filename: "{app}\\' + paket.LANGUAGE_FILE + '"; Section: "Setup"; Key: "Sprache"; String: "{language}"', script)
        self.assertEqual(paket.LANGUAGES, ('de', 'en'), 'die Namen der Sprachen im Setup-Skript ([Languages])')
        names = dict(re.findall(r'^#define (\w+(?:De|En)) (.+)$', script, re.M))
        self.assertEqual(sorted(names), ['DataDe', 'DataEn', 'HelpDe', 'HelpEn', 'LabDe', 'LabEn', 'RemoveDe', 'RemoveEn'])
        for name in names:
            self.assertIn('Type: files; Name: "{group}\\{#' + name + '}.lnk"', script,
                          f'der Startmenüeintrag {name} bliebe nach einem Setup in der anderen Sprache doppelt stehen')
            self.assertIn(f'{name[-2:].lower()}.' + {'Lab': 'LabNetwork', 'Data': 'DataFolder', 'Help': 'HelpPackage',
                                                    'Remove': 'Remove'}[name[:-2]] + '={#' + name + '}', script)
        for message in ('LabNetwork', 'DataFolder', 'HelpPackage', 'Remove'):
            self.assertIn('Name: "{group}\\{cm:' + message + '}"', script)
        self.assertNotIn('Name: "{group}"', script, 'nie den ganzen Startmenüordner löschen')
        self.assertNotIn('{cm:UninstallProgram', script, 'der Name des Eintrags zum Entfernen steht im Skript selbst (RemoveDe/RemoveEn)')
        build = (ROOT / 'tools' / 'installer_bauen.py').read_text(encoding='utf-8')
        self.assertIn("'/LANG=en'", build)
        self.assertIn("'/LANG=de'", build)
        self.assertIn('self.language_probe()', build)
        self.assertFalse(installer_bauen.wanted(paket.LANGUAGE_FILE), 'die Notiz schreibt das Setup, sie kommt nicht aus dem Projektordner')

    def test_the_start_passes_the_language_on_to_the_login_page(self):
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(starten.rt, 'child_env', lambda: {'EEG_LANGUAGE': 'en'}):
                self.assertEqual(starten.Launcher(parts=[], prepare=[]).env.get('EEG_DEFAULT_LANGUAGE'), 'en')
            with mock.patch.object(starten.rt, 'child_env', lambda: {'EEG_LANGUAGE': 'en', 'EEG_DEFAULT_LANGUAGE': 'de'}):
                self.assertEqual(starten.Launcher(parts=[], prepare=[]).env.get('EEG_DEFAULT_LANGUAGE'), 'de',
                                 'wer die Sprache der Anmeldeseite selbst setzt, behält sie')
            with mock.patch.object(starten.rt, 'child_env', lambda: {}), mock.patch.object(paket, 'language', lambda root=None, env=None: ''):
                self.assertNotIn('EEG_DEFAULT_LANGUAGE', starten.Launcher(parts=[], prepare=[]).env, 'Projektordner: keine Vorgabe')
            script = Path(folder) / 'backend.py'
            script.write_text(FAKE_BACKEND, encoding='utf-8')
            for told, good in (('en', True), ('', False)):
                port, said = free_port(), []
                part = starten.Service('backend', 'Server mit App und Daten', [sys.executable, str(script), str(port), told], folder, port)
                launcher = starten.Launcher(parts=[part], prepare=[], out=said.append, logs=Path(folder) / 'logs',
                                            env={**os.environ, 'EEG_DEFAULT_LANGUAGE': 'en'})
                self.addCleanup(launcher.stop_all)
                launcher.start_all()
                self.assertTrue(launcher.wait_ready(), '\n'.join(said))
                self.assertEqual(launcher.check_answers(), good, '\n'.join(said))
                launcher.stop_all()
                line = [text for text in said if 'Sprache der Installation (en)' in text]
                self.assertEqual(len(line), 1, '\n'.join(said))
                self.assertIn('[OK]' if good else '[FEHLER]', line[0])
        self.assertTrue(paket.german({'EEG_LANGUAGE': 'de', 'LANG': 'en_US.UTF-8'}))
        self.assertFalse(paket.german({'EEG_LANGUAGE': 'en', 'LANG': 'de_DE.UTF-8'}))
        self.assertIn("(f'?lang={chosen}' if chosen else '')", (ROOT / 'tools' / 'fenster.py').read_text(encoding='utf-8'))
        page = fenster.PAGE.read_text(encoding='utf-8')
        self.assertIn("var chosen = (/[?&]lang=(de|en)(&|$)/.exec(window.location.search) || [])[1]", page)
        self.assertIn("var german = chosen ? chosen === 'de' :", page, 'die gewählte Sprache geht der des Browsers vor')

    def test_an_english_installation_speaks_english_in_its_console(self):
        self.assertIs(starten.speaker('de', print), print)
        self.assertIs(starten.speaker('', print), print, 'ohne gewählte Sprache bleibt alles, wie es war')
        with tempfile.TemporaryDirectory() as folder:
            said = []
            out = starten.speaker('en', said.append)
            port = free_port()
            good = starten.Service('a', 'Server mit App und Daten', [sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], folder, port)
            broken = starten.Service('kaputt', 'Engine (Marker und Geräte)', [sys.executable, '-c', "print('boom'); raise SystemExit(3)"], folder, free_port())
            steps = [('Datenbank auf Stand bringen', [sys.executable, '-c', 'print(1)'], folder, True),
                     ('Protokolle und Papierkorb aufräumen', [sys.executable, '-c', 'raise SystemExit(2)'], folder, False)]
            launcher = starten.Launcher(parts=[good], prepare=steps, out=out, logs=Path(folder) / 'logs', open_browser=lambda url: None)
            self.addCleanup(launcher.stop_all)
            self.assertTrue(launcher.prepare_all(), '\n'.join(said))
            launcher.start_all()
            self.assertTrue(launcher.wait_ready(), '\n'.join(said))
            self.assertTrue(launcher.check_answers())
            launcher.stop_all()
            failing = starten.Launcher(parts=[broken], prepare=[], out=out, logs=Path(folder) / 'logs2', timeout=20)
            self.addCleanup(failing.stop_all)
            failing.start_all()
            self.assertFalse(failing.wait_ready())
            for line in (' EEG Framework - Startprobe (Labornetz)', ' Das EEG Framework läuft bereits. Die App wird im Browser geöffnet: x',
                         ' Ein Teil läuft schon oder ein Port ist belegt: 8000.', ' Bitte diese Fenster schließen und dann erneut starten.',
                         ' Vermutlich ist noch ein altes Fenster offen (Backend, Engine, Frontend oder "EEG Framework").',
                         ' Die Teile starten (das dauert einige Sekunden) ...', ' Startprobe bestanden.', ' Startprobe NICHT bestanden, siehe oben.',
                         ' [OK]     Nach dem Beenden sind alle Ports wieder frei', ' [FEHLER] Nach dem Beenden ist noch ein Port belegt. Ein Teil läuft weiter.',
                         ' Die App ist im Browser geöffnet: x', ' Dieses Fenster offen lassen, solange Sie arbeiten.', ' Beenden: dieses Fenster schließen.',
                         ' Protokolle der Teile: x', ' Beendet.', '          Zum Neustart dieses Fenster schließen und das EEG Framework erneut starten.',
                         ' [OK]     Sprache der Installation (en): die Anmeldeseite beginnt in ihr',
                         ' [FEHLER]     Sprache der Installation (en): das Backend nennt der Anmeldeseite ""'):
                out(line)
            text = '\n'.join(said)
            left = sorted({word for word in GERMAN_WORDS if word in text})
            self.assertEqual(left, [], f'deutsche Wörter in der englischen Konsole (starten.CONSOLE_ENGLISH ergänzen):\n{text}')
            for expected in ('Bring the database up to date', 'Tidy up logs and trash', 'Server with app and data', 'is running (port',
                             'Engine (markers and devices) has ended (code 3)', 'Start probe passed.', '[ERROR]'):
                self.assertIn(expected, text)
        for mode in ('lokal', 'netz', 'paket'):
            for title in [title for title, *_ in starten.preparation(mode)] + [part.title for part in starten.services(mode)]:
                self.assertNotEqual(starten.in_english(title), title, title)
        with mock.patch.object(paket, 'language', lambda root=None, env=None: 'en'):
            self.assertTrue(paket.older_program_lines('0.24.0', '0.25.0')[0].startswith('This data was last used by version 0.25.0'))
        with mock.patch.object(paket, 'language', lambda root=None, env=None: ''):
            self.assertTrue(paket.older_program_lines('0.24.0', '0.25.0')[0].startswith('Diese Daten wurden zuletzt mit Version 0.25.0'))

    def test_the_help_package_speaks_the_language_of_the_installation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'Programm'
            make_files(root, ['backend/manage.py'])
            (root / 'VERSION').write_text('0.25.0\n', encoding='utf-8')
            env = {'USERPROFILE': str(Path(folder) / 'Benutzer'), 'HOME': str(Path(folder) / 'Benutzer')}
            now = __import__('datetime').datetime(2026, 11, 17, 9, 5)

            def package(target):
                path = hilfepaket.build(root, env, target=Path(folder) / target, out=lambda text: None, with_programs=False, now=now)
                with zipfile.ZipFile(path) as archive:
                    return {name: archive.read(name).decode('utf-8') for name in archive.namelist()}

            german = package('de')
            self.assertIn('LIESMICH.txt', german)
            self.assertNotIn('README.txt', german)
            self.assertLess(german['LIESMICH.txt'].index('Hilfepaket'), german['LIESMICH.txt'].index('help package'))
            self.assertIn('Sprache laut Setup:      (keine gewählt)', german['uebersicht.txt'])
            (root / paket.LANGUAGE_FILE).write_text('[Setup]\nSprache=en\n', encoding='utf-8')
            english = package('en')
            self.assertIn('README.txt', english)
            self.assertNotIn('LIESMICH.txt', english)
            self.assertLess(english['README.txt'].index('help package'), english['README.txt'].index('Hilfepaket'))
            self.assertIn('NICHT drin', english['README.txt'], 'beide Sprachen stehen in jeder Fassung')
            self.assertIn('Sprache laut Setup:      en', english['uebersicht.txt'])
        self.assertIn("SetConsoleTitleW('EEG Framework - help package')", (ROOT / 'tools' / 'hilfepaket.py').read_text(encoding='utf-8'))

    def test_the_package_brings_manual_and_guide_in_both_languages(self):
        self.assertEqual(installer_bauen.DOCS, ('docs/HANDBUCH.md', 'docs/MANUAL.md', 'docs/INSTALLATION.md', 'docs/INSTALLATION.en.md'))
        for name in installer_bauen.DOCS:
            self.assertTrue((ROOT / name).is_file(), name)
            self.assertTrue(installer_bauen.wanted(name), name)
        self.assertFalse(installer_bauen.wanted('docs/TESTS.md'), 'Unterlagen für die Entwicklung bleiben im Projektordner')
        build = (ROOT / 'frontend' / 'scripts' / 'build-if-needed.mjs').read_text(encoding='utf-8')
        for name in ('HANDBUCH.md', 'MANUAL.md'):
            self.assertIn(f"'../docs/{name}'", build)
        self.assertIn('(INSTALLATION.en.md)', (ROOT / 'docs' / 'INSTALLATION.md').read_text(encoding='utf-8'))
        self.assertIn('(INSTALLATION.md)', (ROOT / 'docs' / 'INSTALLATION.en.md').read_text(encoding='utf-8'))
        self.assertIn('(INSTALLATION.en.md)', (ROOT / 'docs' / 'MANUAL.md').read_text(encoding='utf-8'))
        self.assertIn('(INSTALLATION.md)', (ROOT / 'docs' / 'HANDBUCH.md').read_text(encoding='utf-8'))


class ToolLanguageTests(unittest.TestCase):
    def test_the_tools_follow_the_installation_else_windows(self):
        self.assertTrue(paket.german({'EEG_LANGUAGE': 'de', 'LANG': 'en_US.UTF-8'}))
        self.assertFalse(paket.german({'EEG_LANGUAGE': 'en', 'LANG': 'de_DE.UTF-8'}))
        self.assertEqual(paket.tr('Ja', 'Yes', {'EEG_LANGUAGE': 'en'}), 'Yes')

    def test_the_test_page_speaks_both_languages(self):
        import testfenster
        english = testfenster.suites_for_page(german=False)
        german = testfenster.suites_for_page(german=True)
        self.assertEqual([group['title'] for group in english], ['Recommended', 'Single parts', 'Special checks'])
        self.assertEqual([s['key'] for g in english for s in g['suites']], [s['key'] for g in german for s in g['suites']])
        self.assertTrue(all(suite['description'] for group in english for suite in group['suites']))
        page = (ROOT / 'tools' / 'testfenster.html').read_text(encoding='utf-8')
        self.assertIn("const LANG = '__LANG__' === 'en' ? 'en' : 'de'", page)
        setup_page = (ROOT / 'tools' / 'einrichtfenster.html').read_text(encoding='utf-8')
        for word in ("page: 'EEG Framework: Einrichten'", "page: 'EEG Framework: Setup'"):
            self.assertIn(word, setup_page)


if __name__ == '__main__':
    unittest.main()
