import hashlib
import io
import json
import re
import tempfile
import time
import zipfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings

from eeg_api.services.addons import python_pack
from eeg_api.tests.fixtures import logged_in_client, login, make_user

ROOT = Path(settings.BASE_DIR).parent
SMALL = {'eins.whl': b'eins' * 100, 'pyodide.mjs': b'zwei' * 50}


def small_pack():
    files = [{'name': name, 'url': f'https://example.org/{name}', 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
             for name, data in SMALL.items()]
    return {'number': 7, 'pyodide': '1', 'python': '3.14', 'core': ['pyodide.mjs'], 'files': files, 'lock': {'packages': {}},
            'libraries': [{'name': 'numpy', 'import': 'numpy', 'version': '2', 'files': ['eins.whl']}]}


class PythonPackTests(TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.enterContext(override_settings(EEG_PYTHON_DIR=folder.name))
        self.enterContext(mock.patch.object(python_pack, 'pack', small_pack))
        python_pack._job.update(state='idle', done=0, total=0, error='', file='')
        self.client = logged_in_client()

    def zipped(self, **changes):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            for name, data in {**SMALL, **changes}.items():
                if data is not None:
                    archive.writestr(name, data)
        return SimpleUploadedFile('paket.zip', buffer.getvalue(), content_type='application/zip')

    def change(self, body, **options):
        return self.client.post('/api/analysis/python/change/', body, **options)

    def download(self, answers):
        def fake(url):
            data = answers[url.rsplit('/', 1)[-1]]
            if isinstance(data, Exception):
                raise data
            return io.BytesIO(data)
        with mock.patch.object(python_pack, '_open', fake):
            self.assertEqual(self.change({'action': 'download'}, format='json').status_code, 200)
            for _ in range(100):
                state = self.client.get('/api/analysis/python/').data
                if state['job']['state'] != 'running':
                    return state
                time.sleep(0.02)
        self.fail('the download never ended')

    def test_download_then_use_then_remove(self):
        before = self.client.get('/api/analysis/python/').data
        self.assertEqual((before['installed'], before['missing_size'], before['may_change']), (False, 600, True))
        self.assertEqual(self.client.get('/api/analysis/python/files/eins.whl').status_code, 404)
        state = self.download(SMALL)
        self.assertEqual((state['installed'], state['job']['state'], state['job']['done']), (True, 'idle', 600))
        needs = self.client.get('/api/analysis/python/needs/', {'libraries': 'numpy'}).data
        self.assertEqual((needs['installed'], [f['name'] for f in needs['files']]), (True, ['pyodide.mjs', 'eins.whl']))
        answer = self.client.get('/api/analysis/python/files/eins.whl')
        self.assertEqual(b''.join(answer.streaming_content), SMALL['eins.whl'])
        self.assertEqual(self.client.get('/api/analysis/python/files/..%2Fdb.sqlite3').status_code, 404)
        self.assertEqual(self.client.get('/api/analysis/python/files/pyodide-lock.json').json(), {'packages': {}})
        self.assertFalse(self.change({'action': 'remove'}, format='json').data['installed'])
        self.assertTrue(self.folder.is_dir())

    def test_a_download_that_ends_while_the_page_asks_is_not_called_missing(self):
        def finishing():
            python_pack._job['state'] = 'idle'
            return [{'size': 600}]

        with mock.patch.dict(python_pack._job, state='running'), mock.patch.object(python_pack, 'missing', finishing):
            state = python_pack.status()
        self.assertEqual((state['installed'], state['job']['state']), (False, 'running'))

    def test_a_broken_line_keeps_what_is_there(self):
        state = self.download({'pyodide.mjs': OSError('offline'), 'eins.whl': SMALL['eins.whl']})
        self.assertEqual((state['installed'], state['job']['state'], state['job']['error'], state['missing_size']), (False, 'failed', 'no_connection', 200))
        self.assertTrue(self.download(SMALL)['installed'])

    def test_a_changed_file_is_never_taken(self):
        state = self.download({**SMALL, 'eins.whl': b'EINS' * 100})
        self.assertEqual((state['installed'], state['job']['error']), (False, 'checksum'))
        self.assertEqual([p.name for p in self.folder.rglob('*') if p.is_file()], [])
        self.assertEqual(self.change({'file': self.zipped(**{'eins.whl': b'EINS' * 100})}).data['code'], 'checksum')

    def test_from_one_computer_to_the_next(self):
        self.assertTrue(self.change({'file': self.zipped()}).data['installed'])
        exported = self.client.get('/api/analysis/python/export/')
        self.assertIn('EEG-Framework-Python-Paket-7.zip', exported['Content-Disposition'])
        content = b''.join(exported.streaming_content)
        self.change({'action': 'remove'}, format='json')
        self.assertTrue(self.change({'file': SimpleUploadedFile('p.zip', content)}).data['installed'])
        self.change({'action': 'remove'}, format='json')
        for upload, code in ((SimpleUploadedFile('p.zip', b'nichts'), 'not_a_pack'), (self.zipped(**{'eins.whl': None}), 'other_version'),
                             (self.zipped(**{'eins.whl': None, 'pyodide.mjs': None, 'x': b''}), 'not_a_pack')):
            self.assertEqual(self.change({'file': upload}).data['code'], code)

    def test_only_who_may_change_the_settings_adds_it(self):
        anna = login(make_user('anna', ['analyst']))
        self.assertFalse(anna.get('/api/analysis/python/').data['may_change'])
        self.assertEqual(anna.post('/api/analysis/python/change/', {'action': 'download'}, format='json').status_code, 403)


class PythonPackListTests(SimpleTestCase):

    def test_the_list_is_complete_and_only_uses_official_sources(self):
        data = json.loads(python_pack.RESOURCE.read_text(encoding='utf-8'))
        names = {entry['name'] for entry in data['files']}
        for entry in data['files']:
            self.assertRegex(entry['sha256'], r'^[0-9a-f]{64}$')
            self.assertRegex(entry['url'], r'^https://(cdn\.jsdelivr\.net/pyodide/v[\d.]+/full/|files\.pythonhosted\.org/)')
        for library in data['libraries']:
            self.assertLessEqual(set(library['files']), names)
        for name, entry in data['lock']['packages'].items():
            self.assertIn(entry['file_name'], names, name)
            for needed in entry['depends']:
                self.assertIn(needed.lower().replace('_', '-'), data['lock']['packages'], f'{name} needs {needed}')

    def test_the_web_app_knows_the_same_libraries(self):
        text = (ROOT / 'frontend' / 'src' / 'utils' / 'addons' / 'pythonLibraries.js').read_text(encoding='utf-8')
        block = text[text.index('{'):text.index('})')]
        known = dict(re.findall(r"(\w+): '([\w-]+)'", block))
        self.assertEqual(known, {entry['import']: entry['name'] for entry in python_pack.pack()['libraries']})
