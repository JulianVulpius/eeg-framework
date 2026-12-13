import io
import json
import shutil
import sqlite3
import tempfile
import zipfile
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings

from eeg_api.models import AuditLogEntry
from eeg_api.services import backups

from .fixtures import logged_in_client
from .test_auth import login, make_user


def make_database(path, value):
    connection = sqlite3.connect(path)
    try:
        connection.execute('create table if not exists t (v text)')
        connection.execute('delete from t')
        connection.execute('insert into t values (?)', (value,))
        connection.commit()
    finally:
        connection.close()


def read_database(path):
    connection = sqlite3.connect(path)
    try:
        return connection.execute('select v from t').fetchone()[0]
    finally:
        connection.close()


class BackupFolderMixin:

    def setUp(self):
        super().setUp()
        self.root = Path(tempfile.mkdtemp(prefix='eeg_backups_'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.folder = self.root / 'backups'
        self.folder.mkdir()
        self.database = self.root / 'db.sqlite3'
        make_database(self.database, 'heute')
        self.media = self.root / 'media'
        (self.media / 'stimuli').mkdir(parents=True)
        (self.media / 'stimuli' / 'bild.png').write_bytes(b'png')
        patcher = override_settings(EEG_BACKUP_DIR=str(self.folder), MEDIA_ROOT=str(self.media), EEG_LSL_INCOMING_DIR='')
        patcher.enable()
        self.addCleanup(patcher.disable)
        path = mock.patch.object(backups, 'database_path', lambda: self.database)
        path.start()
        self.addCleanup(path.stop)

    def backup_file(self, name, value='alt', media=False):
        target = self.folder / name
        with zipfile.ZipFile(target, 'w') as archive:
            data = self.root / f'{name}.sqlite3'
            make_database(data, value)
            archive.write(data, 'backend/db.sqlite3')
            if media:
                archive.writestr('media/stimuli/alt.png', b'alt')
        return target


class BackupPageTests(BackupFolderMixin, TestCase):
    URL = '/api/admin/backups/'

    def setUp(self):
        super().setUp()
        self.client = logged_in_client()

    def test_the_page_lists_the_backups_newest_first_with_their_kind(self):
        self.backup_file('eeg_backup_2026-11-01_08-00-00.zip')
        self.backup_file('eeg_backup_auto_2026-11-02_08-00-00.zip')
        self.backup_file('eeg_backup_vor_update_von_0.26.0_2026-11-03_08-00-00.zip')
        (self.folder / 'notizen.zip').write_bytes(b'x')
        data = self.client.get(self.URL).data
        self.assertEqual({entry['name']: entry['kind'] for entry in data['backups']},
                         {'eeg_backup_2026-11-01_08-00-00.zip': 'manual', 'eeg_backup_auto_2026-11-02_08-00-00.zip': 'auto',
                          'eeg_backup_vor_update_von_0.26.0_2026-11-03_08-00-00.zip': 'update'})
        self.assertEqual(data['folder'], str(self.folder))
        self.assertIsNone(data['pending'])
        self.assertIsNone(data['last_restore'])

    def test_a_backup_now_is_the_same_zip_as_backup_bat(self):
        response = self.client.post(self.URL, {'media': True}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        entry = response.data['backup']
        self.assertTrue(entry['name'].startswith('eeg_backup_2'))
        self.assertEqual((entry['kind'], entry['with_media'], entry['media_files']), ('manual', True, 1))
        with zipfile.ZipFile(self.folder / entry['name']) as archive:
            self.assertIn('backend/db.sqlite3', archive.namelist())
            self.assertIn('media/stimuli/bild.png', archive.namelist())
        without = self.client.post(self.URL, {'media': False}, format='json')
        if without.status_code == 400:
            self.assertEqual(without.data['code'], 'busy')
        else:
            self.assertEqual(without.data['backup']['media_files'], 0)
        self.assertTrue(AuditLogEntry.objects.filter(action='backup_created').exists())

    def test_a_full_drive_is_refused_before_anything_is_written(self):
        with mock.patch('eeg_api.services.backups.space_problem', return_value='voll'):
            response = self.client.post(self.URL, {'media': True}, format='json')
        self.assertEqual((response.status_code, response.data['code']), (400, 'no_space'))
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_download_and_delete_only_by_the_name_of_a_listed_backup(self):
        self.backup_file('eeg_backup_2026-11-01_08-00-00.zip')
        download = self.client.get(f'{self.URL}eeg_backup_2026-11-01_08-00-00.zip/download/')
        self.assertEqual(download.status_code, 200)
        self.assertIn('attachment', download['Content-Disposition'])
        self.assertTrue(zipfile.is_zipfile(io.BytesIO(b''.join(download.streaming_content))))
        self.assertTrue(AuditLogEntry.objects.filter(action='backup_downloaded').exists())
        for name in ('..%2Fdb.sqlite3', 'notizen.zip', 'eeg_backup_fehlt.zip'):
            self.assertEqual(self.client.get(f'{self.URL}{name}/download/').status_code, 404, name)
        self.assertEqual(self.client.delete(f'{self.URL}eeg_backup_2026-11-01_08-00-00.zip/').status_code, 200)
        self.assertFalse((self.folder / 'eeg_backup_2026-11-01_08-00-00.zip').exists())

    def test_automatic_backups_and_those_before_an_update_are_not_deleted_here(self):
        self.backup_file('eeg_backup_auto_2026-11-02_08-00-00.zip')
        self.backup_file('eeg_backup_vor_update_von_0.26.0_2026-11-03_08-00-00.zip')
        for name in ('eeg_backup_auto_2026-11-02_08-00-00.zip', 'eeg_backup_vor_update_von_0.26.0_2026-11-03_08-00-00.zip'):
            response = self.client.delete(f'{self.URL}{name}/')
            self.assertEqual((response.status_code, response.data['code']), (400, 'not_manual'))
            self.assertTrue((self.folder / name).exists())

    def test_a_restore_is_ordered_with_the_name_typed_and_can_be_cancelled(self):
        self.backup_file('eeg_backup_2026-11-01_08-00-00.zip', media=True)
        url = f'{self.URL}eeg_backup_2026-11-01_08-00-00.zip/restore/'
        refused = self.client.post(url, {'confirm': 'eeg_backup'}, format='json')
        self.assertEqual((refused.status_code, refused.data['code']), (400, 'confirm'))
        self.assertFalse((self.folder / backups.PENDING).exists())
        ordered = self.client.post(url, {'confirm': 'eeg_backup_2026-11-01_08-00-00.zip'}, format='json')
        self.assertEqual(ordered.status_code, 200, ordered.data)
        self.assertEqual(ordered.data['pending']['name'], 'eeg_backup_2026-11-01_08-00-00.zip')
        self.assertTrue(ordered.data['pending']['with_media'])
        self.assertEqual(read_database(self.database), 'heute')
        blocked = self.client.delete(f'{self.URL}eeg_backup_2026-11-01_08-00-00.zip/')
        self.assertEqual(blocked.data['code'], 'pending')
        cancelled = self.client.delete(f'{self.URL}restore/')
        self.assertIsNone(cancelled.data['pending'])
        self.assertEqual(list(AuditLogEntry.objects.filter(action__startswith='restore_')
                              .order_by('id').values_list('action', flat=True)), ['restore_ordered', 'restore_cancelled'])

    def test_only_the_administration(self):
        lead = login(make_user('lena', role_keys=['study_lead']))
        self.assertEqual(lead.get(self.URL).status_code, 403)
        self.assertEqual(lead.post(self.URL, {'media': False}, format='json').status_code, 403)


class PendingRestoreTests(BackupFolderMixin, SimpleTestCase):

    def run_pending(self):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch('eeg_api.management.commands.restore_backup.server_running', return_value=False):
            call_command('restore_backup', '--pending', stdout=out, stderr=err)
        return out.getvalue() + err.getvalue()

    def test_without_an_order_nothing_happens(self):
        self.assertEqual(self.run_pending(), '')
        self.assertEqual(read_database(self.database), 'heute')

    def test_the_ordered_backup_is_restored_and_the_old_state_kept(self):
        self.backup_file('eeg_backup_2026-11-01_08-00-00.zip', value='alt', media=True)
        backups.order_restore('eeg_backup_2026-11-01_08-00-00.zip', 'Anna Berg')
        said = self.run_pending()
        self.assertIn('Backup restored', said)
        self.assertEqual(read_database(self.database), 'alt')
        self.assertTrue((self.media / 'stimuli' / 'alt.png').is_file())
        kept = [path.name for path in self.root.iterdir() if path.name.startswith(('db_before_restore_', 'media_before_restore_'))]
        self.assertEqual(len(kept), 2, kept)
        self.assertFalse((self.folder / backups.PENDING).exists(), 'an order is carried out once')
        last = json.loads((self.folder / backups.LAST).read_text(encoding='utf-8'))
        self.assertEqual((last['ok'], last['name'], last['requested_by']), (True, 'eeg_backup_2026-11-01_08-00-00.zip', 'Anna Berg'))
        self.assertTrue(last['previous_database'].startswith('db_before_restore_'))
        self.assertEqual(self.run_pending(), '')

    def test_an_order_for_a_backup_that_is_gone_is_used_up_and_reported(self):
        self.backup_file('eeg_backup_2026-11-01_08-00-00.zip')
        backups.order_restore('eeg_backup_2026-11-01_08-00-00.zip', 'Anna Berg')
        (self.folder / 'eeg_backup_2026-11-01_08-00-00.zip').unlink()
        said = self.run_pending()
        self.assertIn('did not work', said)
        self.assertEqual(read_database(self.database), 'heute')
        last = json.loads((self.folder / backups.LAST).read_text(encoding='utf-8'))
        self.assertFalse(last['ok'])
        self.assertFalse((self.folder / backups.PENDING).exists())

    def test_while_the_server_runs_the_order_waits(self):
        self.backup_file('eeg_backup_2026-11-01_08-00-00.zip')
        backups.order_restore('eeg_backup_2026-11-01_08-00-00.zip', 'Anna Berg')
        out = io.StringIO()
        with mock.patch('eeg_api.management.commands.restore_backup.server_running', return_value=True):
            call_command('restore_backup', '--pending', stdout=out)
        self.assertIn('waits for the next start', out.getvalue())
        self.assertTrue((self.folder / backups.PENDING).exists())
        self.assertEqual(read_database(self.database), 'heute')

    def test_a_damaged_order_never_blocks_the_start(self):
        (self.folder / backups.PENDING).write_text('{kaputt', encoding='utf-8')
        self.assertEqual(self.run_pending(), 'A restore was ordered in the app - it is carried out now ...\n')
        self.assertFalse((self.folder / backups.PENDING).exists())
        self.assertEqual(read_database(self.database), 'heute')

    def test_the_start_runs_the_order_first(self):
        from django.conf import settings
        root = Path(settings.BASE_DIR).parent
        start = (root / 'start.bat').read_text(encoding='utf-8')
        self.assertLess(start.index('restore_backup --pending'), start.index('backup_data --auto'))
        self.assertLess(start.index('restore_backup --pending'), start.index('migrate --no-input'))
        starten = (root / 'tools' / 'starten.py').read_text(encoding='utf-8')
        self.assertLess(starten.index("'restore_backup', '--pending'"), starten.index("'backup_data', '--auto'"))


class ContentSecurityPolicyTests(TestCase):

    def setUp(self):
        self.media = Path(tempfile.mkdtemp(prefix='eeg_csp_media_'))
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        patcher = override_settings(MEDIA_ROOT=str(self.media))
        patcher.enable()
        self.addCleanup(patcher.disable)
        self.client = logged_in_client()

    def policy(self, response):
        header = response.get('Content-Security-Policy', '')
        return {part.split(' ', 1)[0]: part.split(' ', 1)[1] if ' ' in part else '' for part in
                (piece.strip() for piece in header.split(';')) if part}

    def test_the_policy_of_the_app(self):
        policy = self.policy(self.client.get('/api/auth/state/'))
        self.assertEqual(policy['default-src'], "'self'")
        self.assertNotIn('unsafe-eval', ' '.join(policy.values()), 'eval stays forbidden (vue-i18n is built with JIT)')
        self.assertEqual(policy['object-src'], "'none'")
        self.assertEqual((policy['base-uri'], policy['form-action'], policy['frame-ancestors']), ("'self'",) * 3)
        self.assertEqual(policy['connect-src'].split(), ["'self'", 'http://*:8001', 'ws://*:8001'])
        for directive in ('script-src', 'style-src', 'img-src', 'font-src', 'media-src', 'frame-src'):
            sources = policy[directive].split()
            self.assertIn("'self'", sources, directive)
            self.assertFalse([s for s in sources if s.startswith(('http', 'https')) or s == '*'], directive)

    def test_vue_i18n_is_built_without_eval(self):
        from django.conf import settings
        config = (Path(settings.BASE_DIR).parent / 'frontend' / 'vite.config.js').read_text(encoding='utf-8')
        self.assertIn('__INTLIFY_JIT_COMPILATION__: true', config)

    def test_uploaded_files_a_browser_would_run_open_in_a_sandbox(self):
        (self.media / 'probe.pdf').write_bytes(b'%PDF-1.4')
        (self.media / 'probe.html').write_text('<script>alert(1)</script>', encoding='utf-8')
        (self.media / 'probe.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding='utf-8')
        self.client = login(make_user('mia', role_keys=['admin']))
        pdf = self.client.get('/media/probe.pdf')
        self.assertEqual(pdf.status_code, 200)
        self.assertNotIn('Content-Security-Policy', pdf, 'the PDF viewer of the browser must keep working')
        for name in ('probe.html', 'probe.svg'):
            policy = self.policy(self.client.get(f'/media/{name}'))
            self.assertIn('sandbox', policy, name)
            self.assertEqual(policy['default-src'], "'none'", name)
