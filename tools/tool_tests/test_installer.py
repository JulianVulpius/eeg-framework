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

from .helpers import ROOT, make_files
import app_window            # noqa: E402
import build_installer    # noqa: E402
import installed_app              # noqa: E402
import run_tests          # noqa: E402
import launch            # noqa: E402


class InstallerTests(unittest.TestCase):

    PROJECT = [
        'backend/manage.py', 'backend/serve.py', 'backend/core/settings.py', 'backend/eeg_api/views/session.py',
        'backend/eeg_api/resources/questionnaire.html', 'backend/eeg_api/migrations/0001_initial.py',
        'backend/requirements.txt', 'engine/main.py', 'engine/sources/unicorn.py', 'frontend/dist/index.html',
        'frontend/dist/assets/app.js', 'frontend/dist/licenses.md', 'tools/launch.py', 'tools/launch.bat', 'tools/app_window.py', 'tools/app_window.bat',
        'tools/start_page.html', 'tools/run_tests.py', 'tools/installed_app.py', 'tools/icons/app.ico', 'docs/MANUAL.de.md',
        'docs/INSTALLATION.de.md', 'scripts/backup.bat', 'scripts/restore.bat', 'scripts/demo_data.bat', 'VERSION', 'LICENSE', 'THIRD-PARTY-NOTICES.md',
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
        'frontend/package.json', 'tools/sabotage.py', 'tools/sabotage_probes.json', 'tools/project_setup.py', 'tools/installer/eeg_framework.iss',
        'tools/LabRecorder/LabRecorder.exe', 'test-results/last-run.txt', 'docs/TESTS.md', 'README.md', 'test.bat',
        'setup.bat', '.git/config', 'logs/start.log', 'build/package/x',
        'backend/venv/Scripts/' + 'pip.exe', 'backend/venv/Scripts/activate.bat', 'backend/venv/Include/x.h',
        'backend/venv/Lib/site-packages/pip/__init__.py', 'backend/venv/Lib/site-packages/pip-25.1.dist-info/METADATA',
        'backend/venv/Lib/site-packages/setuptools/__init__.py', 'backend/venv/Lib/site-packages/coverage/control.py',
        'backend/venv/Lib/site-packages/django/__pycache__/x.cpython-313.pyc',
    ]

    def test_the_package_takes_the_program_and_never_the_data_of_this_computer(self):
        for name in self.PROJECT:
            self.assertTrue(build_installer.wanted(name), f'{name} is missing in the package')
        for name in self.NEVER:
            self.assertFalse(build_installer.wanted(name), f'{name} must not get into the package')
        self.assertTrue(build_installer.wanted('backend\\eeg_api\\views\\session.py'))
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder) / 'project', Path(folder) / 'package'
            make_files(source, self.PROJECT + self.NEVER)
            build = build_installer.Build(out=lambda line: None, root=source)
            copied = 0
            for part in ('backend', 'engine', 'frontend/dist', 'scripts', 'tools', 'docs'):
                copied += build.copy_tree(source / part, target / part, build_installer.wanted, prefix=part + '/')[0]
            found = sorted(path.relative_to(target).as_posix() for path in target.rglob('*') if path.is_file())
            root_files = [name for name in self.PROJECT if '/' not in name]
            self.assertEqual(found, sorted(name for name in self.PROJECT if '/' in name))
            self.assertEqual(copied, len(self.PROJECT) - len(root_files))
            self.assertEqual(build_installer.data_in_package(target), [], 'a clean package is not complained about')
            make_files(target, ['backend/db.sqlite3', 'backend/.secret_key', 'media/picture.png', 'engine/lsl_settings.json'])
            self.assertEqual(build_installer.data_in_package(target),
                             ['backend/.secret_key', 'backend/db.sqlite3', 'engine/lsl_settings.json', 'media'],
                             'the package holds data of this computer - the build has to report it')

    def test_every_tool_of_the_package_brings_what_it_imports(self):
        with tempfile.TemporaryDirectory() as folder:
            build = build_installer.Build(out=lambda line: None, root=ROOT)
            build.copy_tree(ROOT / 'tools', Path(folder), build_installer.wanted, prefix='tools/')
            for name in build_installer.TOOLS:
                if name.endswith('.py'):
                    done = subprocess.run([sys.executable, '-E', '-s', '-c', f'import {Path(name).stem}'], cwd=folder,
                                          capture_output=True, text=True, timeout=60)
                    self.assertEqual(done.returncode, 0, f'{name} does not start in the installed copy:\n{done.stderr}')

    def test_the_own_python_has_what_runs_the_framework_and_not_more(self):
        keep = ['python.exe', 'pythonw.exe', 'python313.dll', 'python3.dll', 'vcruntime140.dll', 'vcruntime140_1.dll',
                'LICENSE.txt', 'Lib/os.py', 'Lib/json/__init__.py', 'Lib/encodings/utf_8.py', 'Lib/sqlite3/__init__.py',
                'Lib/ctypes/__init__.py', 'DLLs/_ssl.pyd', 'DLLs/_sqlite3.pyd', 'DLLs/sqlite3.dll', 'DLLs/libffi-8.dll']
        leave = ['NEWS.txt', 'Lib/site-packages/pip/__init__.py', 'Lib/test/test_os.py', 'Lib/idlelib/idle.py',
                 'Lib/tkinter/__init__.py', 'Lib/ensurepip/__init__.py', 'Lib/__pycache__/os.cpython-313.pyc',
                 'DLLs/_tkinter.pyd', 'DLLs/tcl86t.dll', 'Doc/python313.chm', 'tcl/tcl8.6/init.tcl', 'Scripts/' + 'pip.exe',
                 'include/Python.h', 'libs/python313.lib', 'Tools/scripts/x.py']
        for name in keep:
            self.assertTrue(build_installer.runtime_wanted(name), f'{name} is missing in the own Python')
        for name in leave:
            self.assertFalse(build_installer.runtime_wanted(name), f'{name} does not belong into the own Python')

    def test_an_installed_copy_keeps_its_data_outside_the_program_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'EEG Framework'
            root.mkdir()
            self.assertIsNone(run_tests.installation(root), 'a project folder is no installation')
            self.assertIsNone(run_tests.data_dir({}, root), 'in the project folder everything stays where it was')
            marker = build_installer.marker('1.2.3', built='2026-11-17T07:00:00')
            self.assertEqual((marker['version'], marker['data_dir']), ('1.2.3', '%LOCALAPPDATA%\\EEG Framework\\Daten'))
            (root / run_tests.MARKER).write_text(json.dumps({**marker, 'data_dir': str(Path(folder) / 'Daten')}), encoding='utf-8')
            self.assertEqual(run_tests.installation(root)['version'], '1.2.3')
            data = run_tests.data_dir({}, root)
            self.assertEqual(data, Path(folder) / 'Daten', 'an installed copy puts its data into the data folder')
            self.assertNotIn(root, [data, *data.parents], 'the data folder must not be in the program folder')
            self.assertEqual(run_tests.data_dir({'EEG_DATA_DIR': str(root.parent / 'woanders')}, root), root.parent / 'woanders')
            for account in ('labor$', '50%Stelle'):
                (root / run_tests.MARKER).write_text(json.dumps({'data_dir': '$EEG_PROFIL/Daten'}), encoding='utf-8')
                with mock.patch.dict(os.environ, {'EEG_PROFIL': f'{folder}/{account}'}):
                    self.assertEqual(run_tests.data_dir({}, root), Path(folder) / account / 'Daten')
            (root / run_tests.MARKER).write_text(json.dumps({'data_dir': '%GIBT_ES_NICHT_XYZ%\\Daten'}), encoding='utf-8')
            self.assertIsNone(run_tests.data_dir({}, root))
            (root / run_tests.MARKER).write_text('broken', encoding='utf-8')
            self.assertIsNone(run_tests.installation(root))
        env = run_tests.data_env('D:/Daten')
        self.assertEqual(set(env), {'EEG_DATA_DIR', 'TRIGGER_LOG_DIR', 'ENGINE_LSL_SETTINGS', 'ENGINE_LSL_CFG', 'LSL_RECORDING_DIR'})
        self.assertTrue(all(str(Path('D:/Daten')) in value for value in env.values()), 'backend and engine write into the '
                                                                                       'data folder')

    def test_an_installed_copy_starts_without_node_and_for_this_computer_only(self):
        parts = launch.services('installed')
        self.assertEqual([part.key for part in parts], ['backend', 'engine'])
        self.assertEqual(Path(parts[0].command[1]).name, 'serve.py', 'the installed copy uses the stable server')
        commands = ' '.join(str(word) for part in parts for word in part.command)
        commands += ' '.join(str(word) for _title, command, _cwd, _need in launch.preparation('installed') for word in command)
        for word in ('npm', 'node', 'build-if-needed', 'runserver'):
            self.assertNotIn(word, commands, 'the installed copy needs no Node.js and no development server')
        self.assertEqual(launch.app_url('installed'), 'http://localhost:8000')
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {'EEG_DATA_DIR': folder}):
            env = launch.Launcher('installed', parts=[], prepare=[]).child_env()
            self.assertEqual((env['EEG_LAN'], env['ENGINE_HOST']), ('0', '127.0.0.1'),
                             'nothing listens on the network - otherwise the Windows firewall asks at the first start')
            self.assertEqual(env['TRIGGER_LOG_DIR'], str(Path(folder) / 'trigger_logs'))
        with mock.patch.object(run_tests, 'installation', lambda root=None: {'version': '1'}):
            self.assertEqual(launch.default_mode(), 'installed')
            with mock.patch.dict(os.environ, {'PYTHONHOME': 'C:/Python39', 'PYTHONPATH': 'C:/meins', 'EEG_DATA_DIR': 'D:/Daten'}):
                env = launch.Launcher('installed', parts=[], prepare=[]).child_env()
                self.assertFalse({'PYTHONHOME', 'PYTHONPATH'} & set(env), 'foreign PYTHON* variables disturb the own Python')
            titles = [title for title, *_ in launch.preparation('lan')]
            self.assertNotIn('Build the interface (only after changes)', titles, 'an installation brings the web app along')
            self.assertIn('Setup-Programm', launch.not_set_up_text()[0])
        with mock.patch.object(run_tests, 'installation', lambda root=None: None):
            self.assertEqual(launch.default_mode(), 'local')
            self.assertIn('setup.bat', launch.not_set_up_text()[0])

    def test_an_installed_copy_without_a_data_folder_does_not_start_and_says_why(self):
        said = []
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {'EEG_DATA_DIR': ''}), \
                mock.patch.multiple(run_tests, installation=lambda root=None: {'data_dir': '%GIBT_ES_NICHT_XYZ%\\Daten'},
                                    BACKEND_PY=Path(__file__), ENGINE_PY=Path(__file__), FRONTEND=Path(folder)), \
                mock.patch.multiple(installed_app, repair=mock.DEFAULT, hold_running_mark=mock.DEFAULT, language=lambda *a, **k: 'en'), \
                mock.patch.object(launch, 'speaker', lambda: said.append):
            make_files(Path(folder), ['dist/index.html'])
            self.assertFalse(launch.is_set_up())
            self.assertEqual((launch.main([]), app_window.run(notify=lambda text, kind: said.append(text))), (1, 1))
        self.assertEqual(sum('cannot find its data folder' in line for line in said), 2)

    def test_the_packages_follow_the_copy_wherever_it_is_installed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'Programme' / 'EEG Framework'
            old = 'home = C:\\Users\\entwicklung\\Python313\ninclude-system-site-packages = false\nversion = 3.13.5\n'
            make_files(root, ['backend/venv/pyvenv.cfg', 'engine/venv/pyvenv.cfg'], old)
            self.assertEqual(installed_app.repair(root), [], 'a project folder (without its own Python) stays untouched')
            (root / 'python').mkdir()
            self.assertEqual(len(installed_app.repair(root)), 2)
            for part in ('backend', 'engine'):
                config = installed_app.read_config(root / part / 'venv' / 'pyvenv.cfg')
                self.assertTrue(installed_app.same_folder(config['home'], root / 'python'), 'the packages do not find their '
                                                                                            'Python')
                self.assertEqual((config['version'], config['include-system-site-packages']), ('3.13.5', 'false'))
                self.assertTrue(config['executable'].startswith(str(root / 'python')))
            self.assertEqual(installed_app.repair(root), [], 'a second run changes nothing more')
            moved = Path(folder) / 'USB' / 'EEG Framework'
            moved.parent.mkdir()
            root.rename(moved)
            self.assertEqual(len(installed_app.repair(moved)), 2, 'after moving, the packages point to the copy again')
            self.assertTrue(installed_app.same_folder(installed_app.read_config(moved / 'backend/venv/pyvenv.cfg')['home'], moved / 'python'))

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
            (root / 'python' / 'note.dll').write_text('no program', encoding='utf-8')
            self.assertEqual(build_installer.program_imports(lsl),
                             ['api-ms-win-crt-heap-l1-1-0.dll', 'kernel32.dll', 'msvcp140.dll', 'vcruntime140_1.dll'])
            self.assertEqual(build_installer.program_imports(root / 'python' / 'note.dll'), [])
            self.assertEqual(build_installer.program_imports(root / 'fehlt.dll'), [])
            self.assertEqual(build_installer.runtime_needs(root), {
                'msvcp140.dll': ['engine/venv/Lib/site-packages/pylsl/lib/lsl.dll'],
                'vcruntime140_1.dll': ['engine/venv/Lib/site-packages/pylsl/lib/lsl.dll']})
            (root / 'python' / 'vcruntime140_1.dll').write_bytes(self.tiny_program('KERNEL32.dll'))
            (lsl.parent / 'MSVCP140.dll').write_bytes(self.tiny_program('KERNEL32.dll'))
            self.assertEqual(build_installer.runtime_needs(root), {}, 'what lies next to it or with the own Python is not '
                                                                      'missing')
            starter = root / 'backend/venv/Scripts/python.exe'
            starter.parent.mkdir(parents=True)
            starter.write_bytes(self.tiny_program('KERNEL32.dll', 'VCRUNTIME140.dll'))
            self.assertEqual(build_installer.runtime_needs(root), {'vcruntime140.dll': ['backend/venv/Scripts/python.exe']})
        if os.name == 'nt':
            self.assertIn('kernel32.dll', build_installer.program_imports(sys.executable))

    def test_the_setup_script_fits_the_program(self):
        raw = (ROOT / 'tools' / 'installer' / 'eeg_framework.iss').read_bytes()
        self.assertTrue(raw.startswith(b'\xef\xbb\xbf'), 'eeg_framework.iss needs the UTF-8 mark at the start (umlauts in '
                                                         'the setup)')
        script = build_installer.script_text()
        self.assertTrue((ROOT / 'tools' / 'installer' / 'common.iss').read_bytes().startswith(b'\xef\xbb\xbf'))
        self.assertIn('PrivilegesRequired=lowest', script, 'the setup must not ask for administrator rights')
        self.assertIn(f'AppMutex={installed_app.RUNNING_MARK}', script, 'the setup does not notice that the EEG Framework '
                                                                        'is running')
        self.assertEqual(build_installer.DATA_DIR, '%LOCALAPPDATA%\\EEG Framework\\Daten')
        self.assertIn('{localappdata}\\EEG Framework\\Daten', script, 'setup and program name different data folders')
        self.assertIn('uninsneveruninstall', script, 'the uninstaller must never remove the data folder by itself')
        self.assertNotIn('Daten"; Flags: uninsalwaysuninstall', script)
        for language in ('de', 'en'):
            for message in ('DataFolder', 'Preparing', 'DataStays'):
                self.assertIn(f'{language}.{message}=', script, f'text {message} is missing in {language}')
        self.assertIn('tools\\installed_app.py', script, 'after the installation the packages have to find their Python')
        starts = [line for line in script.splitlines() if 'python' in line and 'Parameters:' in line]
        self.assertEqual(len(starts), 8, 'start menu (app, lab network, help package), desktop, icons of version 1.0.0 on '
                                         'the desktop and in the taskbar, start after the setup and installed_app.py')
        for name in ('backup.bat', 'restore.bat', 'demo_data.bat'):
            self.assertIn('Type: files; Name: "{app}\\' + name + '"', script, 'version 1.0.0 had it in the program folder')
        self.assertIn("'{app}\\tools\\fenster.py'", script, 'the icons of version 1.0.0 have to start the new program')
        options = ' '.join(build_installer.SHORTCUT_OPTIONS)
        for line in starts:
            self.assertIn(f'Parameters: "{options} ""{{app}}\\tools\\', line,
                          'the icons start differently from what the installation probe checks (SHORTCUT_OPTIONS)')
        for folder in ('backend', 'engine', 'frontend', 'tools', 'python', 'docs'):
            self.assertIn(f'Type: filesandordirs; Name: "{{app}}\\{folder}"', script,
                          f'after an update old files would stay in {folder} ([InstallDelete])')
        self.assertIn('{localappdata}\\' + app_window.PROFILE + '"', script)
        self.assertRegex(build_installer.PROBE_DIR.name, r' .*[äöüÄÖÜß]|[äöüÄÖÜß].* ',
                         'the installation probe needs a folder with a space and an umlaut')
        base, outside = build_installer.own_python('x\n' + json.dumps(['/opt/package/python', [
            '', '/opt/package/python/Lib', '/opt/package/backend/venv/Lib/site-packages', '/usr/lib/python3/Lib']]), '/opt/package')
        self.assertEqual((base, outside), ('/opt/package/python', ['/usr/lib/python3/Lib']))
        self.assertEqual(build_installer.own_python('no json', '/opt/package'), ('', []))
        self.assertRegex(build_installer.INNO['sha256'], r'^[0-9a-f]{64}$')
        self.assertTrue(build_installer.INNO['url'].startswith('https://github.com/jrsoftware/issrc/releases/download/'))
        self.assertIn(build_installer.INNO['file'], build_installer.INNO['url'])
        self.assertEqual(build_installer.read_version(ROOT).count('.'), 2, 'VERSION in the project folder: three numbers '
                                                                           'like 0.23.0')

    def test_the_build_names_what_went_wrong_and_never_runs_a_file_it_did_not_expect(self):
        said = []
        build = build_installer.Build(out=said.append)
        self.assertTrue(build.say('OK', 'good'))
        self.assertFalse(build.say('FAILED', 'bad'))
        self.assertTrue(build.failed)
        with tempfile.TemporaryDirectory() as folder:
            ran = []
            with mock.patch.object(build_installer, 'TOOLBOX', Path(folder) / 'toolbox'), \
                    mock.patch.object(build_installer, 'REPORT_DIR', Path(folder) / 'report'), \
                    mock.patch.object(run_tests, 'WINDOWS', True), \
                    mock.patch.object(build_installer.Build, 'compiler', lambda self: None), \
                    mock.patch.object(build_installer.Build, 'run', lambda self, command, *a, **k: ran.append(command) or (0, '')), \
                    mock.patch.object(build_installer.urllib.request, 'urlopen',
                                      lambda request, timeout=0: __import__('io').BytesIO(b'not the expected program')):
                build = build_installer.Build(out=said.append)
                self.assertFalse(build.fetch_tool())
                self.assertEqual(ran, [], 'a file with a wrong checksum must never be run')
                self.assertFalse((Path(folder) / 'toolbox' / build_installer.INNO['file']).exists(), 'it is deleted')
            self.assertIn('not the expected', ' '.join(said))


class CompleteInstallerTests(unittest.TestCase):

    def test_the_setup_has_an_icon_that_says_install(self):
        script = build_installer.script_text()
        self.assertIn('SetupIconFile=..\\icons\\installer.ico', script)
        icon = (ROOT / 'tools' / 'icons' / 'installer.ico').read_bytes()
        self.assertEqual(icon[:4], b'\x00\x00\x01\x00', 'installer.ico is no icon file')
        self.assertGreaterEqual(int.from_bytes(icon[4:6], 'little'), 5, 'the icon needs several sizes (16 to 256)')
        self.assertEqual(build_installer.ROOT_INSTALLER, 'EEG-Framework-Offline-Installer.exe')
        self.assertFalse(build_installer.wanted(build_installer.ROOT_INSTALLER), 'the setup does not belong into its own '
                                                                                 'package')
        self.assertFalse(build_installer.wanted('scripts/build_installer.bat'))
        ignore = (ROOT / '.gitignore').read_text(encoding='utf-8')
        self.assertIn('/' + build_installer.ROOT_INSTALLER, ignore, 'the setup file in the project folder does not belong '
                                                                    'into git')
        wrapper = (ROOT / 'scripts' / 'build_installer.bat').read_text(encoding='utf-8')
        self.assertIn('tools\\build_installer.py', wrapper)

    def test_labrecorder_is_a_tick_box_of_the_setup_and_never_downloaded_unasked(self):
        script = build_installer.script_text()
        self.assertIn('#if DirExists(SourceDir + "\\tools\\LabRecorder")', script)
        self.assertIn('Excludes: "\\tools\\LabRecorder"', script, 'LabRecorder may only be installed with the tick')
        self.assertIn('Tasks: labrecorder', script)
        for language in ('de', 'en'):
            self.assertIn(f'{language}.LabRecorderTask=', script)
        self.assertRegex(build_installer.LABRECORDER['sha256'], r'^[0-9a-f]{64}$')
        self.assertTrue(build_installer.LABRECORDER['url'].startswith(
            'https://github.com/labstreaminglayer/App-LabRecorder/releases/download/'))
        self.assertIn(build_installer.LABRECORDER['file'], build_installer.LABRECORDER['url'])

    def test_labrecorder_is_taken_from_the_project_or_from_the_fetched_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            root, toolbox = Path(folder) / 'project', Path(folder) / 'toolbox'
            self.assertIsNone(build_installer.labrecorder_folder(root, toolbox))
            fetched = toolbox / f"LabRecorder-{build_installer.LABRECORDER['version']}" / 'LabRecorder'
            make_files(fetched, ['LabRecorder.exe', 'lsl.dll'])
            self.assertEqual(build_installer.labrecorder_folder(root, toolbox), fetched)
            make_files(root / 'tools' / 'LabRecorder', ['LabRecorder.exe'])
            self.assertEqual(build_installer.labrecorder_folder(root, toolbox), root / 'tools' / 'LabRecorder',
                             'a copy unpacked by hand in the project goes first')

    def test_unzipping_never_writes_outside_its_folder(self):
        import zipfile
        with tempfile.TemporaryDirectory() as folder:
            good, bad = Path(folder) / 'good.zip', Path(folder) / 'bad.zip'
            with zipfile.ZipFile(good, 'w') as zf:
                zf.writestr('LabRecorder/LabRecorder.exe', b'MZ')
                zf.writestr('LabRecorder/LabRecorder.cfg', b'RCSEnabled=1')
            with zipfile.ZipFile(bad, 'w') as zf:
                zf.writestr('../ausserhalb.txt', b'x')
            self.assertEqual(build_installer.safe_unzip(good, Path(folder) / 'ziel'), 2)
            self.assertTrue((Path(folder) / 'ziel' / 'LabRecorder' / 'LabRecorder.exe').is_file())
            with self.assertRaises(ValueError):
                build_installer.safe_unzip(bad, Path(folder) / 'ziel2')
            self.assertFalse((Path(folder) / 'ausserhalb.txt').exists())

    def test_a_wrong_labrecorder_download_is_deleted(self):
        said = []
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(build_installer, 'TOOLBOX', Path(folder) / 'toolbox'), \
                    mock.patch.object(build_installer, 'REPORT_DIR', Path(folder) / 'report'), \
                    mock.patch.object(build_installer.urllib.request, 'urlopen',
                                      lambda request, timeout=0: __import__('io').BytesIO(b'not LabRecorder')):
                build = build_installer.Build(out=said.append, root=Path(folder) / 'project')
                self.assertFalse(build.fetch_labrecorder())
                self.assertFalse((Path(folder) / 'toolbox' / build_installer.LABRECORDER['file']).exists())
        self.assertIn('not the expected', ' '.join(said))

    def test_the_finished_setup_lands_in_the_project_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            setup = Path(folder) / 'build' / 'EEG-Framework-Setup-0.29.0.exe'
            make_files(Path(folder), ['build/EEG-Framework-Setup-0.29.0.exe'], text='setup')
            build = build_installer.Build(out=lambda line: None, root=Path(folder))
            self.assertTrue(build.copy_to_root(setup))
            self.assertEqual((Path(folder) / build_installer.ROOT_INSTALLER).read_text(encoding='utf-8'), 'setup')

    def test_a_guide_file_is_a_complete_page_that_loads_nothing(self):
        page = '<!DOCTYPE html>\n<html lang="de"><head><style>p{}</style></head><body><h1 id="a">Erste Installation</h1></body></html>\n'
        with tempfile.TemporaryDirectory() as folder:
            good, cut, loads = (Path(folder) / name for name in ('good.html', 'half.html', 'loads.html'))
            good.write_text(page, encoding='utf-8')
            cut.write_text(page[:60], encoding='utf-8')
            loads.write_text(page.replace('<h1', '<script src="x.js"></script><h1'), encoding='utf-8')
            self.assertEqual(build_installer.guide_problem([good]), '')
            self.assertIn('incomplete', build_installer.guide_problem([good, cut]))
            self.assertIn('loads something', build_installer.guide_problem([loads]))
            self.assertIn('missing', build_installer.guide_problem([Path(folder) / 'does-not-exist.html']))

    def test_without_node_the_guide_is_left_out_with_a_hint_and_the_build_stays_good(self):
        said = []
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(run_tests, 'NODE', None):
            build = build_installer.Build(out=said.append, root=Path(folder))
            self.assertTrue(build.write_guides([Path(folder)]))
            self.assertFalse(build.failed)
            self.assertEqual(list(Path(folder).iterdir()), [])
        self.assertIn('NOTE', said[0])
        self.assertIn('Short guides', said[0])

    @unittest.skipUnless(run_tests.NODE, 'needs Node.js')
    def test_the_guide_of_the_app_lands_next_to_the_setup_in_german_and_english(self):
        said = []
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(build_installer, 'REPORT_DIR', Path(folder) / 'report'):
                build = build_installer.Build(out=said.append, root=ROOT)
                self.assertTrue(build.write_guides([Path(folder) / 'setup', Path(folder) / 'project']))
            self.assertFalse(build.failed, said)
            for place in ('setup', 'project'):
                german, english = (Path(folder) / place / name for name in build_installer.ROOT_GUIDES)
                self.assertEqual(build_installer.guide_problem([german, english]), '')
                self.assertIn('<html lang="de">', german.read_text(encoding='utf-8'))
                self.assertIn('Erste Installation', german.read_text(encoding='utf-8'))
                self.assertIn('<html lang="en">', english.read_text(encoding='utf-8'))
                self.assertIn('First installation', english.read_text(encoding='utf-8'))
                self.assertIn(build_installer.read_version(ROOT), german.read_text(encoding='utf-8'))
        self.assertIn('[OK]', said[-1])


class ReleaseTests(unittest.TestCase):
    def test_the_package_is_zipped_with_its_checksum(self):
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / 'package'
            (package / 'tools').mkdir(parents=True)
            (package / 'tools' / 'app_window.py').write_text('x = 1\n')
            (package / 'VERSION').write_text('0.70.0\n')
            target = Path(folder) / 'package.zip'
            with mock.patch.object(build_installer, 'PACKAGE', package):
                digest, size = build_installer.Build(out=lambda text: None).zip_package(target)
            self.assertEqual(digest, hashlib.sha256(target.read_bytes()).hexdigest())
            self.assertEqual(size, target.stat().st_size)
            with zipfile.ZipFile(target) as archive:
                self.assertEqual(sorted(archive.namelist()), ['VERSION', 'tools/app_window.py'])

    def test_a_release_builds_three_setups_and_the_sums(self):
        made = []

        def inno(self, script, defines, target, log):
            made.append((Path(script).name, defines))
            target.write_bytes(b'MZ')
            return target
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = root / 'package'
            (package / 'tools' / 'LabRecorder').mkdir(parents=True)
            (package / 'VERSION').write_text('0.70.0\n')
            setup = root / 'EEG-Framework-Setup-0.70.0.exe'
            setup.write_bytes(b'MZ offline')
            (root / 'VERSION').write_text('0.70.0\n')
            with mock.patch.object(build_installer, 'PACKAGE', package), \
                    mock.patch.object(build_installer, 'RELEASE_DIR', root / 'release'), \
                    mock.patch.object(build_installer.Build, 'inno', inno), \
                    mock.patch.object(build_installer.Build, 'write_guides', lambda self, folders: True):
                build = build_installer.Build(out=lambda text: None, root=root)
                self.assertTrue(build.release(setup))
            files = sorted(path.name for path in (root / 'release').iterdir())
            self.assertEqual(files, ['EEG-Framework-Dev-Installer.exe', 'EEG-Framework-Installer.exe',
                                     'EEG-Framework-Offline-Installer.exe', 'EEG-Framework-windows-x64.zip',
                                     'EEG-Framework-windows-x64.zip.sha256', 'SHA256SUMS.txt'])
            sums = (root / 'release' / 'SHA256SUMS.txt').read_text(encoding='utf-8')
            self.assertIn('EEG-Framework-windows-x64.zip', sums)
        web, dev = dict(made)['eeg_framework_web.iss'], dict(made)['eeg_framework_dev.iss']
        repo = f'https://github.com/{build_installer.REPO}'
        self.assertIn(f'/DPackageUrl={repo}/releases/download/v0.70.0/EEG-Framework-windows-x64.zip', web)
        self.assertTrue(any(item.startswith('/DPackageSha256=') and len(item) == len('/DPackageSha256=') + 64 for item in web))
        self.assertIn('/DWithLabRecorder=1', web)
        self.assertIn(f'/DRepoUrl={repo}.git', dev)

    def test_the_setup_that_downloads_checks_before_it_changes_anything(self):
        web = build_installer.script_text(build_installer.WEB_SCRIPT)
        offline = build_installer.script_text()
        self.assertTrue(build_installer.WEB_SCRIPT.read_bytes().startswith(b'\xef\xbb\xbf'))
        self.assertIn("DownloadPage.Add('{#PackageUrl}', 'package.zip', '{#PackageSha256}')", web)
        self.assertIn('if CurPageID <> wpReady then', web, 'the download and its check happen on the page "Ready"')
        self.assertIn('CurStep <> ssPostInstall', web)
        app_id = '{{C2A3F3B4-0F1E-4D6C-8B57-6A9D2E4F1B23}'
        self.assertIn(app_id, web, 'both setups have the same identity (update in both directions)')
        self.assertIn(app_id, offline)
        for part in ('[Languages]', 'uninsneveruninstall', '{cm:LabNetwork}', 'ShowLanguageDialog=yes', 'AppMutex='):
            self.assertIn(part, web, part)
        unpack = (ROOT / 'tools' / 'installer' / 'unpack.ps1').read_text(encoding='utf-8-sig')
        self.assertIn('Unsafe entry', unpack, 'no entry of the zip may end up outside the program folder')
        self.assertIn('ExtractToFile($entry, $path, $true)', unpack)

    def test_removing_the_program_deletes_data_only_after_a_tick_and_a_second_question(self):
        part = ROOT / 'tools' / 'installer' / 'uninstall.iss'
        self.assertTrue(part.read_bytes().startswith(b'\xef\xbb\xbf'), 'uninstall.iss needs the UTF-8 mark (umlauts)')
        text = build_installer.script_text(part)
        for script in (build_installer.script_text(), build_installer.script_text(build_installer.WEB_SCRIPT)):
            self.assertIn('[RemoveSure', script.replace("CustomMessage('", '['), 'both setups ask about the data')
            self.assertEqual(script.count('procedure CurUninstallStepChanged'), 1)
        self.assertIn('Box.Checked := False;', text, 'the tick may never be set by itself')
        self.assertNotIn('Checked := True', text)
        self.assertIn('MB_YESNO or MB_DEFBUTTON2', text, 'the second question stands on No')
        self.assertEqual(text.count('DelTree('), 1)
        self.assertIn('DelTree(DataFolder,', text, 'only the data folder of this computer is deleted')
        self.assertIn("{localappdata}\\EEG Framework\\Daten", text)
        for name in ('InitializeUninstallProgressForm', 'CurUninstallStepChanged'):
            body = text.split(f'procedure {name}')[1].split('\nend;')[0]
            self.assertIn('UninstallSilent', body, f'{name}: without a window the data always stays')
        for message in ('RemoveTitle', 'RemoveHeading', 'RemoveIntro', 'RemoveCheck', 'RemoveFolder', 'RemoveServer',
                        'RemoveNext', 'RemoveSure', 'DataGone', 'DataLeft'):
            for language in ('de', 'en'):
                self.assertIn(f'{language}.{message}=', text)

    def test_no_setup_takes_a_folder_with_other_files(self):
        self.assertTrue((ROOT / 'tools' / 'installer' / 'folders.iss').read_bytes().startswith(b'\xef\xbb\xbf'))
        for name, own_file in ((build_installer.SCRIPT, 'sprache.ini'), (build_installer.WEB_SCRIPT, 'sprache.ini'),
                               (build_installer.DEV_SCRIPT, '.git')):
            script = build_installer.script_text(name)
            self.assertEqual(script[script.index('#define OwnFile'):].split('"')[1], own_file, name.name)
            for event in ('NextButtonClick', 'PrepareToInstall'):
                self.assertIn(f"<event('{event}')>", script, 'without a window and with a skipped page only '
                                                             'PrepareToInstall checks')
            self.assertEqual(script.count('function FolderUsable'), 1)
            self.assertNotIn("Exec('powershell.exe'", script, 'a file of this name in the download folder would be found '
                                                              'first')

    def test_the_developer_setup_installs_the_free_tools_and_runs_the_setup_of_the_project(self):
        dev = build_installer.script_text(build_installer.DEV_SCRIPT)
        self.assertIn('Uninstallable=no', dev)
        self.assertIn('PrivilegesRequired=lowest', dev)
        work = (ROOT / 'tools' / 'installer' / 'dev_setup.ps1').read_bytes()
        self.assertTrue(work.startswith(b'\xef\xbb\xbf'), 'PowerShell reads umlauts only with the UTF-8 mark')
        text = work.decode('utf-8-sig')
        for package in ('Git.Git', 'Python.Python.3.13', 'OpenJS.NodeJS.LTS'):
            self.assertIn(package, text)
        self.assertIn('pull --ff-only', text)
        self.assertIn("'start-after'", text)
        asked = text.index('print(sys.executable)')
        for utf8 in ("$env:PYTHONIOENCODING = 'utf-8'", '[Console]::OutputEncoding = [Text.Encoding]::UTF8'):
            self.assertLess(-1, text.find(utf8, 0, asked), 'otherwise Jörg in the path of Python becomes J÷rg')
        self.assertIn('WindowsApps', text, 'the Python placeholder of the Microsoft Store does not count')

    def test_the_workflow_builds_a_release_for_a_tag_of_the_version(self):
        flow = (ROOT / '.github' / 'workflows' / 'release.yml').read_text(encoding='utf-8')
        self.assertIn("tags: ['v*']", flow)
        self.assertIn('build_installer.py release', flow)
        self.assertIn('gh release upload', flow)
        self.assertIn('EEG_REPO: ${{ github.repository }}', flow)

