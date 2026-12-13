import tempfile
from pathlib import Path
from unittest import mock

from django.test import TestCase

from eeg_api.models import AnalysisAddon
from eeg_api.services import learning, test_centre

from .test_auth import login, make_user
from .test_iteration36 import MINIMAL

OK_RUN = ''' Ergebnis: Schnelltest   (22.11.2026 12:01)
 OK             Projektprüfungen                                        58 s
 OK             Backend-Sicherheitsnetz                                 15 s
------------------------------------------------------------------------------
 Alles in Ordnung.
'''
FAILED_RUN = ''' OK             Projektprüfungen                                        58 s
 FEHLER         Backend: alle Tests                                    275 s
------------------------------------------------------------------------------
 1 von 2 Prüfungen sind FEHLGESCHLAGEN. Wichtigste Meldungen:
'''


class LearningAddonTests(TestCase):
    def test_the_practice_addon_goes_the_examples_stay(self):
        anna = make_user('anna', role_keys=['analyst'])
        client = login(anna)
        client.post('/api/analysis/addons/', {'html': MINIMAL}, format='json')
        client.post('/api/analysis/addons/', {'html': MINIMAL.replace('"Verdoppeln"', '"Lernpfad: Verdoppeln"')}, format='json')
        self.assertEqual(learning.preview(anna)['counts']['addons'], 1)
        learning.remove(anna)
        self.assertEqual(list(AnalysisAddon.objects.values_list('name', flat=True)), ['Verdoppeln'])


class TestCentreTests(TestCase):
    def test_runs_are_read_from_their_folders(self):
        with tempfile.TemporaryDirectory() as folder:
            results = Path(folder) / 'test-results'
            for name, text in (('2026-11-22_12-01-00_schnell', OK_RUN), ('2026-11-24_11-51-22_alles', FAILED_RUN),
                               ('2026-11-24_12-05-08_selbsttest', ' 113 von 113 eingebauten Fehlern wurden von den Tests gefunden.\n'),
                               ('2026-11-24_13-00-00_klick', None), ('installer', OK_RUN)):
                (results / name).mkdir(parents=True)
                if text is not None:
                    (results / name / 'zusammenfassung.txt').write_text(text, encoding='utf-8')
            runs = test_centre.recent_runs(base=folder)
        self.assertEqual([(run['suite'], run['state']) for run in runs],
                         [('klick', 'unfinished'), ('selbsttest', 'ok'), ('alles', 'failed'), ('schnell', 'ok')])
        self.assertEqual(runs[1]['probes'], {'found': 113, 'total': 113})
        self.assertEqual(runs[3]['steps'][0], {'state': 'ok', 'title': 'Projektprüfungen', 'seconds': 58})
        self.assertEqual(runs[3]['started'], '2026-11-22T12:01:00')

    def test_an_installed_copy_has_no_tests(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(test_centre.availability(folder), (False, 'missing'))
            (Path(folder) / 'tools').mkdir()
            for name in ('testfenster.py', 'run_tests.py'):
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
        self.assertEqual([Path(command[1]).name, command[2]], ['testfenster.py', 'ohne-browser'])
        self.assertEqual(len(command), 3)
