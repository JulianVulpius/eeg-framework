import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from .hilfen import ROOT
import hilfepaket         # noqa: E402
import installer_bauen    # noqa: E402
import paket              # noqa: E402
import run_tests          # noqa: E402
import starten            # noqa: E402

STEP = ('Datenbank auf Stand bringen', ['python', 'manage.py', 'migrate'], '.', True)


class ServerStartTests(unittest.TestCase):

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.data = Path(holder.name)
        self.ran, self.said = [], []

    def launcher(self, code=0, after=None):
        env = {name: value for name, value in os.environ.items() if not name.startswith('EEG_')}
        env['EEG_DATA_DIR'] = str(self.data)

        def run(command, *_args, **_more):
            words = ' '.join(str(word) for word in command[2:])
            self.ran.append(words)
            if after:
                after(words)
            return code if words == 'server_check' else 0, ['Der Datenbank-Server antwortet nicht.']
        for patch in (mock.patch.object(run_tests, 'run_command', run), mock.patch.object(paket, 'program_version', lambda root=None: '1.1.0')):
            patch.start()
            self.addCleanup(patch.stop)
        return starten.Launcher('paket', parts=[], prepare=[STEP], out=self.said.append, logs=self.data / 'logs', env=env)

    def server(self, enabled=True):
        (self.data / 'server.json').write_text(json.dumps({'enabled': enabled, 'host': 'EEG-SERVER'}), encoding='utf-8')

    def test_without_a_server_nothing_changes_at_the_start(self):
        self.assertTrue(self.launcher().prepare_all())
        self.assertEqual(self.ran, ['migrate'])
        self.server(enabled=False)
        self.assertTrue(self.launcher().prepare_all())
        self.assertEqual(self.ran, ['migrate', 'migrate'])
        self.assertEqual(paket.data_version(self.data), '1.1.0')

    def test_with_a_server_the_connection_comes_first_and_a_failure_stops_the_start(self):
        self.server()
        self.assertTrue(self.launcher().prepare_all())
        self.assertEqual(self.ran, ['server_check', 'migrate'])
        self.assertEqual(paket.data_version(self.data), '', 'die Notiz zur Version gehört zur Datenbank dieses Rechners')
        self.ran.clear()
        self.assertFalse(self.launcher(code=1).prepare_all())
        self.assertEqual(self.ran, ['server_check'], 'ohne Verbindung wird nichts verändert')
        self.assertIn('antwortet nicht', '\n'.join(self.said))

    def test_an_ordered_change_is_carried_out_before_everything_else(self):
        (self.data / 'server_pending.json').write_text('{}', encoding='utf-8')
        self.assertTrue(self.launcher(after=lambda words: self.server() if words == 'server_check --pending' else None).prepare_all())
        self.assertEqual(self.ran, ['server_check --pending', 'server_check', 'migrate'])

    def test_the_environment_and_a_given_file_decide_like_the_backend(self):
        self.assertTrue(paket.server_active(self.data, {'EEG_DB_HOST': 'db'}))
        self.server()
        self.assertTrue(paket.server_active(self.data, {}))
        self.assertFalse(paket.server_active(self.data, {'EEG_DB_PATH': 'x.sqlite3', 'EEG_DB_HOST': 'db'}))

    def test_start_bat_knows_the_server_too(self):
        text = (ROOT / 'start.bat').read_text(encoding='ascii')
        self.assertLess(text.index('server_check --pending'), text.index('restore_backup --pending'))
        self.assertLess(text.index('manage.py server_check\n'), text.index('restore_backup --pending'))

    def test_the_password_of_the_server_never_leaves_the_computer(self):
        ignored = (ROOT / '.gitignore').read_text(encoding='utf-8').splitlines()
        for name in ('server.json', 'server_pending.json', 'server_last.json'):
            self.assertIn(name, hilfepaket.FORBIDDEN_NAMES)
            self.assertFalse(installer_bauen.wanted(f'backend/{name}'), name)
            self.assertIn(f'backend/{name}', ignored)
