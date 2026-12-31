import tempfile
from pathlib import Path
from unittest import mock

from django.test import TestCase

from eeg_api.services.system import test_centre
from eeg_api.tests.fixtures import login, make_user

OK_RUN = ''' Result: Quick test   (2026-11-22 12:01)
 OK             Project checks                                          58 s
 OK             Backend safety net                                      15 s
------------------------------------------------------------------------------
 Everything is fine.
'''
FAILED_RUN = ''' OK             Project checks                                          58 s
 FAILED         Backend: all tests                                     275 s
------------------------------------------------------------------------------
 1 of 2 checks FAILED. The most important messages:
'''


class TestCentreTests(TestCase):
    def test_runs_are_read_from_their_folders(self):
        with tempfile.TemporaryDirectory() as folder:
            results = Path(folder) / 'test-results'
            for name, text in (('2026-11-22_12-01-00_quick', OK_RUN), ('2026-11-24_11-51-22_all', FAILED_RUN),
                               ('2026-11-24_12-05-08_self-test', ' 113 of 113 built-in errors were found by the tests.\n'),
                               ('2026-11-24_13-00-00_clicks', None), ('installer', OK_RUN)):
                (results / name).mkdir(parents=True)
                if text is not None:
                    (results / name / 'summary.txt').write_text(text, encoding='utf-8')
            runs = test_centre.recent_runs(base=folder)
        self.assertEqual([(run['suite'], run['state']) for run in runs],
                         [('clicks', 'unfinished'), ('self-test', 'ok'), ('all', 'failed'), ('quick', 'ok')])
        self.assertEqual(runs[1]['probes'], {'found': 113, 'total': 113})
        self.assertEqual(runs[3]['steps'][0], {'state': 'ok', 'title': 'Project checks', 'seconds': 58})
        self.assertEqual(runs[3]['started'], '2026-11-22T12:01:00')

    def test_an_installed_copy_has_no_tests(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(test_centre.availability(folder), (False, 'missing'))
            (Path(folder) / 'tools').mkdir()
            for name in ('test_runner_window.py', 'run_tests.py'):
                (Path(folder) / 'tools' / name).write_text('', encoding='utf-8')
            self.assertEqual(test_centre.availability(folder), (True, ''))
            (Path(folder) / 'installation.json').write_text('{}', encoding='utf-8')
            self.assertEqual(test_centre.availability(folder), (False, 'installed'))

    def test_only_with_the_right_and_only_from_this_computer(self):
        lead = login(make_user('lena', role_keys=['experimenter']))
        self.assertEqual(lead.get('/api/admin/test-centre/').status_code, 403)
        admin = login(make_user('anna', role_keys=['admin']))
        with mock.patch.object(test_centre, 'page_url', return_value=None), \
                mock.patch.object(test_centre, 'open_page', return_value=('http://127.0.0.1:8020/', True)) as opened:
            state = admin.get('/api/admin/test-centre/')
            self.assertEqual(state.status_code, 200)
            self.assertEqual((state.data['available'], state.data['local']), (True, True))
            far = admin.post('/api/admin/test-centre/open/', {}, format='json', REMOTE_ADDR='192.168.1.20')
            self.assertEqual((far.status_code, far.data['error_code']), (403, 'THIS_COMPUTER_ONLY'))
            opened.assert_not_called()
            here = admin.post('/api/admin/test-centre/open/', {}, format='json')
            self.assertEqual((here.status_code, here.data['url'], here.data['window']), (200, 'http://127.0.0.1:8020/', True))
            self.assertEqual(lead.post('/api/admin/test-centre/open/', {}, format='json').status_code, 403)
            opened.assert_called_once_with()

    def test_the_command_is_fixed(self):
        calls = []
        with mock.patch.object(test_centre, 'page_url', side_effect=[None, 'http://127.0.0.1:8021/']), \
                mock.patch.object(test_centre, 'window_python', return_value=None), \
                mock.patch.object(test_centre.time, 'sleep'):
            url = test_centre.open_page(popen=lambda command, **options: calls.append((command, options)))
        self.assertEqual(url, ('http://127.0.0.1:8021/', False))
        command, options = calls[0]
        self.assertEqual([Path(command[1]).name, command[2]], ['test_runner_window.py', 'no-browser'])
        self.assertEqual(len(command), 3)
