import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from .helpers import ROOT, free_port
import launch            # noqa: E402


class StartTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.said = []

    def web_server(self, key, port):
        return launch.Service(key, f'Teil {key}', [sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'],
                               self.folder.name, port)

    def launcher(self, parts, timeout=30, prepare=()):
        launcher = launch.Launcher(parts=parts, prepare=list(prepare), out=self.said.append, open_browser=lambda url: None,
                                    logs=Path(self.folder.name) / 'logs', timeout=timeout)
        self.addCleanup(launcher.stop_all)
        return launcher

    def test_the_database_is_brought_up_to_date_before_the_servers_start(self):
        for mode in ('local', 'lan'):
            needed = [' '.join(str(part) for part in command) for _, command, _, required in launch.preparation(mode)
                      if required]
            self.assertTrue(any('manage.py migrate --no-input' in text for text in needed),
                            f'start ({mode}) without "migrate": after an update the database misses columns (server error)')
        source = (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8')
        self.assertLess(source.index('launcher.prepare_all()'), source.index('launcher.start_all()'),
                        'the preparation (migrate) has to run before the servers start')

    def test_a_failed_backup_is_told_and_the_app_starts_anyway(self):
        step = ('Backup (if one is due)', [sys.executable, '-c', 'raise SystemExit(1)'], self.folder.name, False)
        self.assertTrue(self.launcher([], prepare=[step]).prepare_all())
        self.assertIn('Backup (if one is due): did not work', self.said[-1])
        self.assertIn('Sicherung (wenn eine fällig ist): nicht geklappt (Einzelheiten in', launch.in_german(self.said[-1]))

    def test_the_parts_and_addresses_of_both_modes(self):
        self.assertEqual([(part.key, part.port) for part in launch.services('local')],
                         [('backend', 8000), ('engine', 8001), ('frontend', 5173)])
        self.assertEqual([(part.key, part.port) for part in launch.services('lan')], [('backend', 8000), ('engine', 8001)])
        self.assertEqual((launch.app_url('local'), launch.app_url('lan')), ('http://localhost:5173', 'http://localhost:8000'))
        self.assertEqual(launch.Launcher('lan', parts=[], prepare=[]).env.get('EEG_LAN'), '1')
        self.assertNotIn('EEG_LAN', launch.Launcher('local', parts=[], prepare=[]).env, 'without "lan" this computer only')

    def test_start_wait_answer_and_stop(self):
        parts = [self.web_server('a', free_port()), self.web_server('b', free_port())]
        launcher = self.launcher(parts)
        self.assertEqual(launcher.ports_state(), ('free', []))
        launcher.start_all()
        self.assertTrue(launcher.wait_ready(), '\n'.join(self.said))
        self.assertEqual(launcher.ports_state()[0], 'running', 'a second start has to notice that everything runs already')
        self.assertTrue(launcher.check_answers(), '\n'.join(self.said))
        self.assertEqual(sum('is running (port' in line for line in self.said), 2)
        launcher.stop_all()
        self.assertTrue(launcher.ports_closed(), 'after closing a part still answers')
        self.assertTrue(all(part.process.poll() is not None for part in parts))

    def test_a_part_that_ends_is_reported_with_its_last_lines(self):
        broken = launch.Service('broken', 'Teil kaputt',
                                 [sys.executable, '-c', "print('port is in use'); raise SystemExit(3)"],
                                 self.folder.name, free_port())
        launcher = self.launcher([broken])
        launcher.start_all()
        self.assertFalse(launcher.wait_ready())
        text = '\n'.join(self.said)
        self.assertIn('Teil kaputt has ended (code 3)', text)
        self.assertIn('port is in use', text, 'the last lines of the part are missing in the message')

    def test_a_part_that_never_answers_is_named(self):
        silent = launch.Service('quiet', 'Silent part', [sys.executable, '-c', 'import time; time.sleep(60)'],
                                 self.folder.name, free_port())
        launcher = self.launcher([silent], timeout=1.5)
        launcher.start_all()
        self.assertFalse(launcher.wait_ready())
        self.assertIn('Silent part does not answer after', '\n'.join(self.said))

    def test_a_half_running_framework_is_noticed(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as taken:
            taken.bind(('127.0.0.1', 0))
            taken.listen(1)
            parts = [self.web_server('a', taken.getsockname()[1]), self.web_server('b', free_port())]
            self.assertEqual(self.launcher(parts).ports_state(), ('partly', [parts[0].port]))
        with mock.patch.object(socket.socket, 'bind', side_effect=PermissionError(10013, 'WSAEACCES')):
            self.assertEqual(self.launcher(parts).ports_state(), ('partly', [part.port for part in parts]),
                             'Windows keeps both ports for other programs, nothing runs there')
