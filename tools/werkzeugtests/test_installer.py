import json
import os
import subprocess
import sys
import tempfile
import unittest
import hashlib
import zipfile
from pathlib import Path
from unittest import mock

from .hilfen import ROOT, make_files
import fenster            # noqa: E402
import installer_bauen    # noqa: E402
import paket              # noqa: E402
import run_tests          # noqa: E402
import starten            # noqa: E402


class InstallerTests(unittest.TestCase):

    PROJECT = [
        'backend/manage.py', 'backend/serve.py', 'backend/core/settings.py', 'backend/eeg_api/views/session.py',
        'backend/eeg_api/resources/fragebogen.html', 'backend/eeg_api/migrations/0001_initial.py',
        'backend/requirements.txt', 'engine/main.py', 'engine/sources/unicorn.py', 'frontend/dist/index.html',
        'frontend/dist/assets/app.js', 'frontend/dist/licenses.md', 'tools/starten.py', 'tools/starten.bat', 'tools/fenster.py', 'tools/fenster.bat',
        'tools/startseite.html', 'tools/run_tests.py', 'tools/paket.py', 'tools/symbole/app.ico', 'docs/HANDBUCH.md',
        'docs/INSTALLATION.md', 'backup.bat', 'restore.bat', 'demo_data.bat', 'VERSION', 'LICENSE', 'THIRD-PARTY-NOTICES.md',
        'backend/venv/pyvenv.cfg', 'backend/venv/Scripts/python.exe', 'backend/venv/Scripts/pythonw.exe',
        'backend/venv/Lib/site-packages/django/__init__.py', 'backend/venv/Lib/site-packages/django/core/cache/__init__.py',
        'backend/venv/Lib/site-packages/Django-6.0.3.dist-info/METADATA', 'engine/venv/pyvenv.cfg',
        'engine/venv/Scripts/python.exe', 'engine/venv/Lib/site-packages/pylsl/lib/lsl.dll',
    ]
    NEVER = [
        'backend/db.sqlite3', 'backend/db.sqlite3-wal', 'backend/.secret_key', 'backend/.env', 'backend/logs/backend.log',
        'backend/db_before_restore_2026.sqlite3', 'backend/db_unpacked_2026.abandoned', 'backend/.coverage', 'backend/eeg_api/tests/test_auth.py',
        'backend/eeg_api/__pycache__/urls.cpython-313.pyc', 'media/stimuli/gesicht.png', 'media_before_restore_1/x.png',
        'backups/eeg_backup.zip', 'outbox/mail.eml', 'lsl_recordings/sub-P001.xdf', 'cache/analysis/a.json',
        'engine/logs/triggers_2026-10-30.csv', 'engine/lsl_settings.json', 'engine/lsl_api.cfg', 'engine/recording.json',
        'engine/tests/test_lsl.py',
        'frontend/src/main.js', 'frontend/node_modules/vite/index.js', 'frontend/e2e/.data/e2e.sqlite3',
        'frontend/package.json', 'tools/sabotage.py', 'tools/sabotage_proben.json', 'tools/einrichten.py', 'tools/installer/eeg_framework.iss',
        'tools/LabRecorder/LabRecorder.exe', 'test-results/letzter-lauf.txt', 'docs/TESTS.md', 'README.md', 'test.bat',
        'setup.bat', '.git/config', 'logs/start.log', 'build/paket/x',
        'backend/venv/Scripts/' + 'pip.exe', 'backend/venv/Scripts/activate.bat', 'backend/venv/Include/x.h',
        'backend/venv/Lib/site-packages/pip/__init__.py', 'backend/venv/Lib/site-packages/pip-25.1.dist-info/METADATA',
        'backend/venv/Lib/site-packages/setuptools/__init__.py', 'backend/venv/Lib/site-packages/coverage/control.py',
        'backend/venv/Lib/site-packages/django/__pycache__/x.cpython-313.pyc',
    ]

    def test_the_package_takes_the_program_and_never_the_data_of_this_computer(self):
        for name in self.PROJECT:
            self.assertTrue(installer_bauen.wanted(name), f'{name} fehlt im Paket')
        for name in self.NEVER:
            self.assertFalse(installer_bauen.wanted(name), f'{name} darf nicht ins Paket')
        self.assertTrue(installer_bauen.wanted('backend\\eeg_api\\views\\session.py'))
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder) / 'projekt', Path(folder) / 'paket'
            make_files(source, self.PROJECT + self.NEVER)
            build = installer_bauen.Build(out=lambda line: None, root=source)
            copied = 0
            for part in ('backend', 'engine', 'frontend/dist', 'tools', 'docs'):
                copied += build.copy_tree(source / part, target / part, installer_bauen.wanted, prefix=part + '/')[0]
            found = sorted(path.relative_to(target).as_posix() for path in target.rglob('*') if path.is_file())
            root_files = [name for name in self.PROJECT if '/' not in name]
            self.assertEqual(found, sorted(name for name in self.PROJECT if '/' in name))
            self.assertEqual(copied, len(self.PROJECT) - len(root_files))
            self.assertEqual(installer_bauen.data_in_package(target), [], 'ein sauberes Paket wird nicht beanstandet')
            make_files(target, ['backend/db.sqlite3', 'backend/.secret_key', 'media/bild.png', 'engine/lsl_settings.json'])
            self.assertEqual(installer_bauen.data_in_package(target),
                             ['backend/.secret_key', 'backend/db.sqlite3', 'engine/lsl_settings.json', 'media'],
                             'im Paket liegen Daten dieses Rechners - das muss der Bau melden')

    def test_every_tool_of_the_package_brings_what_it_imports(self):
        with tempfile.TemporaryDirectory() as folder:
            build = installer_bauen.Build(out=lambda line: None, root=ROOT)
            build.copy_tree(ROOT / 'tools', Path(folder), installer_bauen.wanted, prefix='tools/')
            for name in installer_bauen.TOOLS:
                if name.endswith('.py'):
                    done = subprocess.run([sys.executable, '-E', '-s', '-c', f'import {Path(name).stem}'], cwd=folder,
                                          capture_output=True, text=True, timeout=60)
                    self.assertEqual(done.returncode, 0, f'{name} startet in der installierten Fassung nicht:\n{done.stderr}')

    def test_the_own_python_has_what_runs_the_framework_and_not_more(self):
        keep = ['python.exe', 'pythonw.exe', 'python313.dll', 'python3.dll', 'vcruntime140.dll', 'vcruntime140_1.dll',
                'LICENSE.txt', 'Lib/os.py', 'Lib/json/__init__.py', 'Lib/encodings/utf_8.py', 'Lib/sqlite3/__init__.py',
                'Lib/ctypes/__init__.py', 'DLLs/_ssl.pyd', 'DLLs/_sqlite3.pyd', 'DLLs/sqlite3.dll', 'DLLs/libffi-8.dll']
        leave = ['NEWS.txt', 'Lib/site-packages/pip/__init__.py', 'Lib/test/test_os.py', 'Lib/idlelib/idle.py',
                 'Lib/tkinter/__init__.py', 'Lib/ensurepip/__init__.py', 'Lib/__pycache__/os.cpython-313.pyc',
                 'DLLs/_tkinter.pyd', 'DLLs/tcl86t.dll', 'Doc/python313.chm', 'tcl/tcl8.6/init.tcl', 'Scripts/' + 'pip.exe',
                 'include/Python.h', 'libs/python313.lib', 'Tools/scripts/x.py']
        for name in keep:
            self.assertTrue(installer_bauen.runtime_wanted(name), f'{name} fehlt im eigenen Python')
        for name in leave:
            self.assertFalse(installer_bauen.runtime_wanted(name), f'{name} gehört nicht ins eigene Python')

    def test_an_installed_copy_keeps_its_data_outside_the_program_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'EEG Framework'
            root.mkdir()
            self.assertIsNone(run_tests.installation(root), 'ein Projektordner ist keine Installation')
            self.assertIsNone(run_tests.data_dir({}, root), 'im Projektordner bleibt alles, wo es war')
            marker = installer_bauen.marker('1.2.3', built='2026-11-17T07:00:00')
            self.assertEqual((marker['version'], marker['data_dir']), ('1.2.3', '%LOCALAPPDATA%\\EEG Framework\\Daten'))
            (root / run_tests.MARKER).write_text(json.dumps({**marker, 'data_dir': str(Path(folder) / 'Daten')}), encoding='utf-8')
            self.assertEqual(run_tests.installation(root)['version'], '1.2.3')
            data = run_tests.data_dir({}, root)
            self.assertEqual(data, Path(folder) / 'Daten', 'eine installierte Fassung legt ihre Daten in den Datenordner')
            self.assertNotIn(root, [data, *data.parents], 'der Datenordner darf nicht im Programmordner liegen')
            self.assertEqual(run_tests.data_dir({'EEG_DATA_DIR': str(root.parent / 'woanders')}, root), root.parent / 'woanders')
            for account in ('labor$', '50%Stelle'):
                (root / run_tests.MARKER).write_text(json.dumps({'data_dir': '$EEG_PROFIL/Daten'}), encoding='utf-8')
                with mock.patch.dict(os.environ, {'EEG_PROFIL': f'{folder}/{account}'}):
                    self.assertEqual(run_tests.data_dir({}, root), Path(folder) / account / 'Daten')
            (root / run_tests.MARKER).write_text(json.dumps({'data_dir': '%GIBT_ES_NICHT_XYZ%\\Daten'}), encoding='utf-8')
            self.assertIsNone(run_tests.data_dir({}, root))
            (root / run_tests.MARKER).write_text('kaputt', encoding='utf-8')
            self.assertIsNone(run_tests.installation(root))
        env = run_tests.data_env('D:/Daten')
        self.assertEqual(set(env), {'EEG_DATA_DIR', 'TRIGGER_LOG_DIR', 'ENGINE_LSL_SETTINGS', 'ENGINE_LSL_CFG', 'LSL_RECORDING_DIR'})
        self.assertTrue(all(str(Path('D:/Daten')) in value for value in env.values()), 'Backend und Engine schreiben in den Datenordner')

    def test_an_installed_copy_starts_without_node_and_for_this_computer_only(self):
        parts = starten.services('paket')
        self.assertEqual([part.key for part in parts], ['backend', 'engine'])
        self.assertEqual(Path(parts[0].command[1]).name, 'serve.py', 'die installierte Fassung nutzt den stabilen Server')
        commands = ' '.join(str(word) for part in parts for word in part.command)
        commands += ' '.join(str(word) for _title, command, _cwd, _need in starten.preparation('paket') for word in command)
        for word in ('npm', 'node', 'build-if-needed', 'runserver'):
            self.assertNotIn(word, commands, 'die installierte Fassung braucht kein Node.js und keinen Entwicklungsserver')
        self.assertEqual(starten.app_url('paket'), 'http://localhost:8000')
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {'EEG_DATA_DIR': folder}):
            env = starten.Launcher('paket', parts=[], prepare=[]).child_env()
            self.assertEqual((env['EEG_LAN'], env['ENGINE_HOST']), ('0', '127.0.0.1'),
                             'nichts lauscht im Netz - sonst fragt die Windows-Firewall beim ersten Start')
            self.assertEqual(env['TRIGGER_LOG_DIR'], str(Path(folder) / 'trigger_logs'))
        with mock.patch.object(run_tests, 'installation', lambda root=None: {'version': '1'}):
            self.assertEqual(starten.default_mode(), 'paket')
            with mock.patch.dict(os.environ, {'PYTHONHOME': 'C:/Python39', 'PYTHONPATH': 'C:/meins', 'EEG_DATA_DIR': 'D:/Daten'}):
                env = starten.Launcher('paket', parts=[], prepare=[]).child_env()
                self.assertFalse({'PYTHONHOME', 'PYTHONPATH'} & set(env), 'fremde PYTHON*-Variablen stören das eigene Python')
            titles = [title for title, *_ in starten.preparation('netz')]
            self.assertNotIn('Oberfläche bauen (nur nach Änderungen)', titles, 'eine Installation bringt die Oberfläche mit')
            self.assertIn('Setup-Programm', starten.not_set_up_text()[0])
        with mock.patch.object(run_tests, 'installation', lambda root=None: None):
            self.assertEqual(starten.default_mode(), 'lokal')
            self.assertIn('setup.bat', starten.not_set_up_text()[0])

    def test_an_installed_copy_without_a_data_folder_does_not_start_and_says_why(self):
        said = []
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {'EEG_DATA_DIR': ''}), \
                mock.patch.multiple(run_tests, installation=lambda root=None: {'data_dir': '%GIBT_ES_NICHT_XYZ%\\Daten'},
                                    BACKEND_PY=Path(__file__), ENGINE_PY=Path(__file__), FRONTEND=Path(folder)), \
                mock.patch.multiple(paket, repair=mock.DEFAULT, hold_running_mark=mock.DEFAULT, language=lambda *a, **k: 'en'), \
                mock.patch.object(starten, 'speaker', lambda: said.append):
            make_files(Path(folder), ['dist/index.html'])
            self.assertFalse(starten.is_set_up())
            self.assertEqual((starten.main([]), fenster.run(notify=lambda text, kind: said.append(text))), (1, 1))
        self.assertEqual(sum('cannot find its data folder' in line for line in said), 2)

    def test_the_packages_follow_the_copy_wherever_it_is_installed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'Programme' / 'EEG Framework'
            old = 'home = C:\\Users\\entwicklung\\Python313\ninclude-system-site-packages = false\nversion = 3.13.5\n'
            make_files(root, ['backend/venv/pyvenv.cfg', 'engine/venv/pyvenv.cfg'], old)
            self.assertEqual(paket.repair(root), [], 'ein Projektordner (ohne eigenes Python) bleibt unberührt')
            (root / 'python').mkdir()
            self.assertEqual(len(paket.repair(root)), 2)
            for part in ('backend', 'engine'):
                config = paket.read_config(root / part / 'venv' / 'pyvenv.cfg')
                self.assertTrue(paket.same_folder(config['home'], root / 'python'), 'die Pakete finden ihr Python nicht')
                self.assertEqual((config['version'], config['include-system-site-packages']), ('3.13.5', 'false'))
                self.assertTrue(config['executable'].startswith(str(root / 'python')))
            self.assertEqual(paket.repair(root), [], 'ein zweiter Lauf ändert nichts mehr')
            moved = Path(folder) / 'USB' / 'EEG Framework'
            moved.parent.mkdir()
            root.rename(moved)
            self.assertEqual(len(paket.repair(moved)), 2, 'nach dem Verschieben zeigen die Pakete wieder auf die Kopie')
            self.assertTrue(paket.same_folder(paket.read_config(moved / 'backend/venv/pyvenv.cfg')['home'], moved / 'python'))

    @staticmethod
    def tiny_program(*libraries):
        import struct
        names = b''.join(name.encode() + b'\0' for name in libraries)
        table_size = 20 * (len(libraries) + 1)
        table, at = b'', 0x1000 + table_size
        for name in libraries:
            table += struct.pack('<IIIII', 0, 0, 0, at, 0)
            at += len(name) + 1
        body = table + bytes(20) + names
        optional = bytearray(240)
        struct.pack_into('<H', optional, 0, 0x20b)
        struct.pack_into('<I', optional, 108, 16)
        struct.pack_into('<II', optional, 112 + 8, 0x1000, table_size)
        section = struct.pack('<8sIIIIIIHHI', b'.rdata', len(body), 0x1000, len(body), 0x200, 0, 0, 0, 0, 0x40000040)
        head = bytearray(64)
        head[:2] = b'MZ'
        struct.pack_into('<I', head, 0x3c, 64)
        coff = struct.pack('<HHIIIHH', 0x8664, 1, 0, 0, 0, 240, 0x2022)
        file = bytes(head) + b'PE\0\0' + coff + bytes(optional) + section
        return file + bytes(0x200 - len(file)) + body

    def test_the_build_names_runtime_libraries_the_package_does_not_bring(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('python', 'engine/venv/Lib/site-packages/pylsl/lib', 'backend/venv/Lib/site-packages/numpy.libs'):
                (root / name).mkdir(parents=True)
            (root / 'python' / 'python.exe').write_bytes(self.tiny_program('KERNEL32.dll', 'VCRUNTIME140.dll'))
            (root / 'python' / 'vcruntime140.dll').write_bytes(self.tiny_program('KERNEL32.dll'))
            lsl = root / 'engine/venv/Lib/site-packages/pylsl/lib/lsl.dll'
            lsl.write_bytes(self.tiny_program('KERNEL32.dll', 'MSVCP140.dll', 'VCRUNTIME140_1.dll', 'api-ms-win-crt-heap-l1-1-0.dll'))
            libs = root / 'backend/venv/Lib/site-packages/numpy.libs'
            (libs.parent / 'numpy' / '_core').mkdir(parents=True)
            (libs.parent / 'numpy' / '_core' / 'core.pyd').write_bytes(self.tiny_program('msvcp140-abc.dll', 'python313.dll'))
            (libs / 'msvcp140-abc.dll').write_bytes(self.tiny_program('KERNEL32.dll'))
            (root / 'python' / 'notiz.dll').write_text('kein Programm', encoding='utf-8')
            self.assertEqual(installer_bauen.program_imports(lsl),
                             ['api-ms-win-crt-heap-l1-1-0.dll', 'kernel32.dll', 'msvcp140.dll', 'vcruntime140_1.dll'])
            self.assertEqual(installer_bauen.program_imports(root / 'python' / 'notiz.dll'), [])
            self.assertEqual(installer_bauen.program_imports(root / 'fehlt.dll'), [])
            self.assertEqual(installer_bauen.runtime_needs(root), {
                'msvcp140.dll': ['engine/venv/Lib/site-packages/pylsl/lib/lsl.dll'],
                'vcruntime140_1.dll': ['engine/venv/Lib/site-packages/pylsl/lib/lsl.dll']})
            (root / 'python' / 'vcruntime140_1.dll').write_bytes(self.tiny_program('KERNEL32.dll'))
            (lsl.parent / 'MSVCP140.dll').write_bytes(self.tiny_program('KERNEL32.dll'))
            self.assertEqual(installer_bauen.runtime_needs(root), {}, 'was daneben liegt oder beim eigenen Python, fehlt nicht')
            starter = root / 'backend/venv/Scripts/python.exe'
            starter.parent.mkdir(parents=True)
            starter.write_bytes(self.tiny_program('KERNEL32.dll', 'VCRUNTIME140.dll'))
            self.assertEqual(installer_bauen.runtime_needs(root), {'vcruntime140.dll': ['backend/venv/Scripts/python.exe']})
        if os.name == 'nt':
            self.assertIn('kernel32.dll', installer_bauen.program_imports(sys.executable))

    def test_the_setup_script_fits_the_program(self):
        raw = (ROOT / 'tools' / 'installer' / 'eeg_framework.iss').read_bytes()
        self.assertTrue(raw.startswith(b'\xef\xbb\xbf'), 'eeg_framework.iss braucht die UTF-8-Marke am Anfang (Umlaute im Setup)')
        script = installer_bauen.script_text()
        self.assertTrue((ROOT / 'tools' / 'installer' / 'gemeinsam.iss').read_bytes().startswith(b'\xef\xbb\xbf'))
        self.assertIn('PrivilegesRequired=lowest', script, 'das Setup darf keine Administratorrechte verlangen')
        self.assertIn(f'AppMutex={paket.RUNNING_MARK}', script, 'das Setup erkennt nicht, dass das EEG Framework läuft')
        self.assertEqual(installer_bauen.DATA_DIR, '%LOCALAPPDATA%\\EEG Framework\\Daten')
        self.assertIn('{localappdata}\\EEG Framework\\Daten', script, 'Setup und Programm nennen verschiedene Datenordner')
        self.assertIn('uninsneveruninstall', script, 'die Deinstallation darf den Datenordner nie von selbst entfernen')
        self.assertNotIn('Daten"; Flags: uninsalwaysuninstall', script)
        for language in ('de', 'en'):
            for message in ('DataFolder', 'Preparing', 'DataStays'):
                self.assertIn(f'{language}.{message}=', script, f'Text {message} fehlt auf {language}')
        self.assertIn('tools\\paket.py', script, 'nach der Installation müssen die Pakete ihr Python finden')
        starts = [line for line in script.splitlines() if 'python' in line and 'Parameters:' in line]
        self.assertEqual(len(starts), 6, 'Startmenü (App, Labornetz, Hilfepaket), Desktop, Start nach dem Setup und paket.py')
        options = ' '.join(installer_bauen.SHORTCUT_OPTIONS)
        for line in starts:
            self.assertIn(f'Parameters: "{options} ""{{app}}\\tools\\', line,
                          'die Symbole starten anders, als die Installationsprobe es prüft (SHORTCUT_OPTIONS)')
        for folder in ('backend', 'engine', 'frontend', 'tools', 'python', 'docs'):
            self.assertIn(f'Type: filesandordirs; Name: "{{app}}\\{folder}"', script,
                          f'bei einem Update blieben alte Dateien in {folder} liegen ([InstallDelete])')
        self.assertIn('{localappdata}\\' + fenster.PROFILE + '"', script)
        self.assertRegex(installer_bauen.PROBE_DIR.name, r' .*[äöüÄÖÜß]|[äöüÄÖÜß].* ',
                         'die Installationsprobe braucht einen Ordner mit Leerzeichen und Umlaut')
        base, outside = installer_bauen.own_python('x\n' + json.dumps(['/opt/paket/python', [
            '', '/opt/paket/python/Lib', '/opt/paket/backend/venv/Lib/site-packages', '/usr/lib/python3/Lib']]), '/opt/paket')
        self.assertEqual((base, outside), ('/opt/paket/python', ['/usr/lib/python3/Lib']))
        self.assertEqual(installer_bauen.own_python('kein json', '/opt/paket'), ('', []))
        self.assertRegex(installer_bauen.INNO['sha256'], r'^[0-9a-f]{64}$')
        self.assertTrue(installer_bauen.INNO['url'].startswith('https://github.com/jrsoftware/issrc/releases/download/'))
        self.assertIn(installer_bauen.INNO['file'], installer_bauen.INNO['url'])
        self.assertEqual(installer_bauen.read_version(ROOT).count('.'), 2, 'VERSION im Projektordner: drei Zahlen wie 0.23.0')

    def test_the_build_names_what_went_wrong_and_never_runs_a_file_it_did_not_expect(self):
        said = []
        build = installer_bauen.Build(out=said.append)
        self.assertTrue(build.say('OK', 'gut'))
        self.assertFalse(build.say('FEHLER', 'schlecht'))
        self.assertTrue(build.failed)
        with tempfile.TemporaryDirectory() as folder:
            ran = []
            with mock.patch.object(installer_bauen, 'TOOLBOX', Path(folder) / 'werkzeug'), \
                    mock.patch.object(installer_bauen, 'REPORT_DIR', Path(folder) / 'bericht'), \
                    mock.patch.object(run_tests, 'WINDOWS', True), \
                    mock.patch.object(installer_bauen.Build, 'compiler', lambda self: None), \
                    mock.patch.object(installer_bauen.Build, 'run', lambda self, command, *a, **k: ran.append(command) or (0, '')), \
                    mock.patch.object(installer_bauen.urllib.request, 'urlopen',
                                      lambda request, timeout=0: __import__('io').BytesIO(b'nicht das erwartete Programm')):
                build = installer_bauen.Build(out=said.append)
                self.assertFalse(build.fetch_tool())
                self.assertEqual(ran, [], 'eine Datei mit falscher Prüfsumme darf nie ausgeführt werden')
                self.assertFalse((Path(folder) / 'werkzeug' / installer_bauen.INNO['file']).exists(), 'sie wird gelöscht')
            self.assertIn('nicht die erwartete', ' '.join(said))


class CompleteInstallerTests(unittest.TestCase):

    def test_the_setup_has_an_icon_that_says_install(self):
        script = installer_bauen.script_text()
        self.assertIn('SetupIconFile=..\\symbole\\installer.ico', script)
        icon = (ROOT / 'tools' / 'symbole' / 'installer.ico').read_bytes()
        self.assertEqual(icon[:4], b'\x00\x00\x01\x00', 'installer.ico ist keine Symboldatei')
        self.assertGreaterEqual(int.from_bytes(icon[4:6], 'little'), 5, 'das Symbol braucht mehrere Größen (16 bis 256)')
        self.assertEqual(installer_bauen.ROOT_INSTALLER, 'EEG-Framework-Offline-Installer.exe')
        self.assertFalse(installer_bauen.wanted(installer_bauen.ROOT_INSTALLER), 'das Setup gehört nicht in sein eigenes Paket')
        self.assertFalse(installer_bauen.wanted('installer_bauen.bat'))
        ignore = (ROOT / '.gitignore').read_text(encoding='utf-8')
        self.assertIn('/' + installer_bauen.ROOT_INSTALLER, ignore, 'die Setup-Datei im Projektordner gehört nicht ins Git')
        wrapper = (ROOT / 'installer_bauen.bat').read_text(encoding='utf-8')
        self.assertIn('tools\\installer_bauen.bat', wrapper)

    def test_labrecorder_is_a_tick_box_of_the_setup_and_never_downloaded_unasked(self):
        script = installer_bauen.script_text()
        self.assertIn('#if DirExists(SourceDir + "\\tools\\LabRecorder")', script)
        self.assertIn('Excludes: "\\tools\\LabRecorder"', script, 'LabRecorder darf nur mit dem Haken installiert werden')
        self.assertIn('Tasks: labrecorder', script)
        for language in ('de', 'en'):
            self.assertIn(f'{language}.LabRecorderTask=', script)
        self.assertRegex(installer_bauen.LABRECORDER['sha256'], r'^[0-9a-f]{64}$')
        self.assertTrue(installer_bauen.LABRECORDER['url'].startswith(
            'https://github.com/labstreaminglayer/App-LabRecorder/releases/download/'))
        self.assertIn(installer_bauen.LABRECORDER['file'], installer_bauen.LABRECORDER['url'])

    def test_labrecorder_is_taken_from_the_project_or_from_the_fetched_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            root, toolbox = Path(folder) / 'projekt', Path(folder) / 'werkzeug'
            self.assertIsNone(installer_bauen.labrecorder_folder(root, toolbox))
            fetched = toolbox / f"LabRecorder-{installer_bauen.LABRECORDER['version']}" / 'LabRecorder'
            make_files(fetched, ['LabRecorder.exe', 'lsl.dll'])
            self.assertEqual(installer_bauen.labrecorder_folder(root, toolbox), fetched)
            make_files(root / 'tools' / 'LabRecorder', ['LabRecorder.exe'])
            self.assertEqual(installer_bauen.labrecorder_folder(root, toolbox), root / 'tools' / 'LabRecorder',
                             'eine von Hand entpackte Kopie im Projekt geht vor')

    def test_unzipping_never_writes_outside_its_folder(self):
        import zipfile
        with tempfile.TemporaryDirectory() as folder:
            good, bad = Path(folder) / 'gut.zip', Path(folder) / 'boese.zip'
            with zipfile.ZipFile(good, 'w') as zf:
                zf.writestr('LabRecorder/LabRecorder.exe', b'MZ')
                zf.writestr('LabRecorder/LabRecorder.cfg', b'RCSEnabled=1')
            with zipfile.ZipFile(bad, 'w') as zf:
                zf.writestr('../ausserhalb.txt', b'x')
            self.assertEqual(installer_bauen.safe_unzip(good, Path(folder) / 'ziel'), 2)
            self.assertTrue((Path(folder) / 'ziel' / 'LabRecorder' / 'LabRecorder.exe').is_file())
            with self.assertRaises(ValueError):
                installer_bauen.safe_unzip(bad, Path(folder) / 'ziel2')
            self.assertFalse((Path(folder) / 'ausserhalb.txt').exists())

    def test_a_wrong_labrecorder_download_is_deleted(self):
        said = []
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(installer_bauen, 'TOOLBOX', Path(folder) / 'werkzeug'), \
                    mock.patch.object(installer_bauen, 'REPORT_DIR', Path(folder) / 'bericht'), \
                    mock.patch.object(installer_bauen.urllib.request, 'urlopen',
                                      lambda request, timeout=0: __import__('io').BytesIO(b'nicht LabRecorder')):
                build = installer_bauen.Build(out=said.append, root=Path(folder) / 'projekt')
                self.assertFalse(build.fetch_labrecorder())
                self.assertFalse((Path(folder) / 'werkzeug' / installer_bauen.LABRECORDER['file']).exists())
        self.assertIn('nicht die erwartete', ' '.join(said))

    def test_the_finished_setup_lands_in_the_project_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            setup = Path(folder) / 'build' / 'EEG-Framework-Setup-0.29.0.exe'
            make_files(Path(folder), ['build/EEG-Framework-Setup-0.29.0.exe'], text='setup')
            build = installer_bauen.Build(out=lambda line: None, root=Path(folder))
            self.assertTrue(build.copy_to_root(setup))
            self.assertEqual((Path(folder) / installer_bauen.ROOT_INSTALLER).read_text(encoding='utf-8'), 'setup')

    def test_a_guide_file_is_a_complete_page_that_loads_nothing(self):
        page = '<!DOCTYPE html>\n<html lang="de"><head><style>p{}</style></head><body><h1 id="a">Erste Installation</h1></body></html>\n'
        with tempfile.TemporaryDirectory() as folder:
            good, cut, loads = (Path(folder) / name for name in ('gut.html', 'halb.html', 'laedt.html'))
            good.write_text(page, encoding='utf-8')
            cut.write_text(page[:60], encoding='utf-8')
            loads.write_text(page.replace('<h1', '<script src="x.js"></script><h1'), encoding='utf-8')
            self.assertEqual(installer_bauen.guide_problem([good]), '')
            self.assertIn('unvollständig', installer_bauen.guide_problem([good, cut]))
            self.assertIn('lädt etwas nach', installer_bauen.guide_problem([loads]))
            self.assertIn('fehlt', installer_bauen.guide_problem([Path(folder) / 'gibt-es-nicht.html']))

    def test_without_node_the_guide_is_left_out_with_a_hint_and_the_build_stays_good(self):
        said = []
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(run_tests, 'NODE', None):
            build = installer_bauen.Build(out=said.append, root=Path(folder))
            self.assertTrue(build.write_guides([Path(folder)]))
            self.assertFalse(build.failed)
            self.assertEqual(list(Path(folder).iterdir()), [])
        self.assertIn('HINWEIS', said[0])
        self.assertIn('Kurze Anleitungen', said[0])

    @unittest.skipUnless(run_tests.NODE, 'braucht Node.js')
    def test_the_guide_of_the_app_lands_next_to_the_setup_in_german_and_english(self):
        said = []
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(installer_bauen, 'REPORT_DIR', Path(folder) / 'bericht'):
                build = installer_bauen.Build(out=said.append, root=ROOT)
                self.assertTrue(build.write_guides([Path(folder) / 'setup', Path(folder) / 'projekt']))
            self.assertFalse(build.failed, said)
            for place in ('setup', 'projekt'):
                german, english = (Path(folder) / place / name for name in installer_bauen.ROOT_GUIDES)
                self.assertEqual(installer_bauen.guide_problem([german, english]), '')
                self.assertIn('<html lang="de">', german.read_text(encoding='utf-8'))
                self.assertIn('Erste Installation', german.read_text(encoding='utf-8'))
                self.assertIn('<html lang="en">', english.read_text(encoding='utf-8'))
                self.assertIn('First installation', english.read_text(encoding='utf-8'))
                self.assertIn(installer_bauen.read_version(ROOT), german.read_text(encoding='utf-8'))
        self.assertIn('[OK]', said[-1])


class ReleaseTests(unittest.TestCase):
    def test_the_package_is_zipped_with_its_checksum(self):
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / 'paket'
            (package / 'tools').mkdir(parents=True)
            (package / 'tools' / 'fenster.py').write_text('x = 1\n')
            (package / 'VERSION').write_text('0.70.0\n')
            target = Path(folder) / 'paket.zip'
            with mock.patch.object(installer_bauen, 'PACKAGE', package):
                digest, size = installer_bauen.Build(out=lambda text: None).zip_package(target)
            self.assertEqual(digest, hashlib.sha256(target.read_bytes()).hexdigest())
            self.assertEqual(size, target.stat().st_size)
            with zipfile.ZipFile(target) as archive:
                self.assertEqual(sorted(archive.namelist()), ['VERSION', 'tools/fenster.py'])

    def test_a_release_builds_three_setups_and_the_sums(self):
        made = []

        def inno(self, script, defines, target, log):
            made.append((Path(script).name, defines))
            target.write_bytes(b'MZ')
            return target
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = root / 'paket'
            (package / 'tools' / 'LabRecorder').mkdir(parents=True)
            (package / 'VERSION').write_text('0.70.0\n')
            setup = root / 'EEG-Framework-Setup-0.70.0.exe'
            setup.write_bytes(b'MZ offline')
            (root / 'VERSION').write_text('0.70.0\n')
            with mock.patch.object(installer_bauen, 'PACKAGE', package), \
                    mock.patch.object(installer_bauen, 'RELEASE_DIR', root / 'release'), \
                    mock.patch.object(installer_bauen.Build, 'inno', inno), \
                    mock.patch.object(installer_bauen.Build, 'write_guides', lambda self, folders: True):
                build = installer_bauen.Build(out=lambda text: None, root=root)
                self.assertTrue(build.release(setup))
            files = sorted(path.name for path in (root / 'release').iterdir())
            self.assertEqual(files, ['EEG-Framework-Dev-Installer.exe', 'EEG-Framework-Installer.exe',
                                     'EEG-Framework-Offline-Installer.exe', 'EEG-Framework-windows-x64.zip',
                                     'EEG-Framework-windows-x64.zip.sha256', 'SHA256SUMS.txt'])
            sums = (root / 'release' / 'SHA256SUMS.txt').read_text(encoding='utf-8')
            self.assertIn('EEG-Framework-windows-x64.zip', sums)
        web, dev = dict(made)['eeg_framework_web.iss'], dict(made)['eeg_framework_dev.iss']
        repo = f'https://github.com/{installer_bauen.REPO}'
        self.assertIn(f'/DPackageUrl={repo}/releases/download/v0.70.0/EEG-Framework-windows-x64.zip', web)
        self.assertTrue(any(item.startswith('/DPackageSha256=') and len(item) == len('/DPackageSha256=') + 64 for item in web))
        self.assertIn('/DWithLabRecorder=1', web)
        self.assertIn(f'/DRepoUrl={repo}.git', dev)

    def test_the_setup_that_downloads_checks_before_it_changes_anything(self):
        web = installer_bauen.script_text(installer_bauen.WEB_SCRIPT)
        offline = installer_bauen.script_text()
        self.assertTrue(installer_bauen.WEB_SCRIPT.read_bytes().startswith(b'\xef\xbb\xbf'))
        self.assertIn("DownloadPage.Add('{#PackageUrl}', 'paket.zip', '{#PackageSha256}')", web)
        self.assertIn('if CurPageID <> wpReady then', web, 'heruntergeladen und geprüft wird auf der Seite "Bereit"')
        self.assertIn('CurStep <> ssPostInstall', web)
        app_id = '{{C2A3F3B4-0F1E-4D6C-8B57-6A9D2E4F1B23}'
        self.assertIn(app_id, web, 'beide Setups haben dieselbe Identität (Update in beide Richtungen)')
        self.assertIn(app_id, offline)
        for part in ('[Languages]', 'uninsneveruninstall', '{cm:LabNetwork}', 'ShowLanguageDialog=yes', 'AppMutex='):
            self.assertIn(part, web, part)
        unpack = (ROOT / 'tools' / 'installer' / 'entpacken.ps1').read_text(encoding='utf-8-sig')
        self.assertIn('Unsafe entry', unpack, 'kein Eintrag des Zips darf außerhalb des Programmordners landen')
        self.assertIn('ExtractToFile($entry, $path, $true)', unpack)

    def test_removing_the_program_deletes_data_only_after_a_tick_and_a_second_question(self):
        part = ROOT / 'tools' / 'installer' / 'entfernen.iss'
        self.assertTrue(part.read_bytes().startswith(b'\xef\xbb\xbf'), 'entfernen.iss braucht die UTF-8-Marke (Umlaute)')
        text = installer_bauen.script_text(part)
        for script in (installer_bauen.script_text(), installer_bauen.script_text(installer_bauen.WEB_SCRIPT)):
            self.assertIn('[RemoveSure', script.replace("CustomMessage('", '['), 'beide Setups fragen nach den Daten')
            self.assertEqual(script.count('procedure CurUninstallStepChanged'), 1)
        self.assertIn('Box.Checked := False;', text, 'das Häkchen darf nie von selbst gesetzt sein')
        self.assertNotIn('Checked := True', text)
        self.assertIn('MB_YESNO or MB_DEFBUTTON2', text, 'die zweite Frage steht auf Nein')
        self.assertEqual(text.count('DelTree('), 1)
        self.assertIn('DelTree(DataFolder,', text, 'gelöscht wird nur der Datenordner dieses Rechners')
        self.assertIn("{localappdata}\\EEG Framework\\Daten", text)
        for name in ('InitializeUninstallProgressForm', 'CurUninstallStepChanged'):
            body = text.split(f'procedure {name}')[1].split('\nend;')[0]
            self.assertIn('UninstallSilent', body, f'{name}: ohne Fenster bleiben die Daten immer')
        for message in ('RemoveTitle', 'RemoveHeading', 'RemoveIntro', 'RemoveCheck', 'RemoveFolder', 'RemoveServer',
                        'RemoveNext', 'RemoveSure', 'DataGone', 'DataLeft'):
            for language in ('de', 'en'):
                self.assertIn(f'{language}.{message}=', text)

    def test_no_setup_takes_a_folder_with_other_files(self):
        self.assertTrue((ROOT / 'tools' / 'installer' / 'ordner.iss').read_bytes().startswith(b'\xef\xbb\xbf'))
        for name, own_file in ((installer_bauen.SCRIPT, 'sprache.ini'), (installer_bauen.WEB_SCRIPT, 'sprache.ini'),
                               (installer_bauen.DEV_SCRIPT, '.git')):
            script = installer_bauen.script_text(name)
            self.assertEqual(script[script.index('#define OwnFile'):].split('"')[1], own_file, name.name)
            for event in ('NextButtonClick', 'PrepareToInstall'):
                self.assertIn(f"<event('{event}')>", script, 'ohne Fenster und bei übersprungener Seite prüft nur PrepareToInstall')
            self.assertEqual(script.count('function FolderUsable'), 1)
            self.assertNotIn("Exec('powershell.exe'", script, 'eine Datei dieses Namens im Downloadordner käme zuerst dran')

    def test_the_developer_setup_installs_the_free_tools_and_runs_the_setup_of_the_project(self):
        dev = installer_bauen.script_text(installer_bauen.DEV_SCRIPT)
        self.assertIn('Uninstallable=no', dev)
        self.assertIn('PrivilegesRequired=lowest', dev)
        work = (ROOT / 'tools' / 'installer' / 'entwicklung.ps1').read_bytes()
        self.assertTrue(work.startswith(b'\xef\xbb\xbf'), 'PowerShell liest Umlaute nur mit der UTF-8-Marke')
        text = work.decode('utf-8-sig')
        for package in ('Git.Git', 'Python.Python.3.13', 'OpenJS.NodeJS.LTS'):
            self.assertIn(package, text)
        self.assertIn('pull --ff-only', text)
        self.assertIn("'danach-starten'", text)
        asked = text.index('print(sys.executable)')
        for utf8 in ("$env:PYTHONIOENCODING = 'utf-8'", '[Console]::OutputEncoding = [Text.Encoding]::UTF8'):
            self.assertLess(-1, text.find(utf8, 0, asked), 'sonst wird aus Jörg im Pfad von Python J÷rg')
        self.assertIn('WindowsApps', text, 'der Python-Platzhalter des Microsoft Store zählt nicht')

    def test_the_workflow_builds_a_release_for_a_tag_of_the_version(self):
        flow = (ROOT / '.github' / 'workflows' / 'release.yml').read_text(encoding='utf-8')
        self.assertIn("tags: ['v*']", flow)
        self.assertIn('installer_bauen.py release', flow)
        self.assertIn('gh release upload', flow)
        self.assertIn('EEG_REPO: ${{ github.repository }}', flow)

