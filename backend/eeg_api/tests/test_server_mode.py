import json
import os
import shutil
import tempfile
import unittest
import zipfile
from datetime import timedelta
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import OperationalError, connection, connections
from django.test import RequestFactory, SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from core import server_mode
from eeg_api import server_errors
from eeg_api.management.commands import backup_data, server_check
from eeg_api.management.commands.restore_backup import restore
from eeg_api.models import (AuditLogEntry, BiosignalSample, BiosignalStream, Event, Modality, Role, SubjectProfile,
                            SystemSettings)
from eeg_api.services import portable, server_link

from .fixtures import StudyFixtureMixin, logged_in_client
from .test_auth import login, make_user

SERVER = server_mode.connection_of({'host': '192.168.1.10', 'password': 'geheim', 'media_root': '/srv/eeg/media'})
on_server = unittest.skipUnless(connection.vendor == 'postgresql', 'needs a PostgreSQL server (EEG_DB_HOST)')
on_file = unittest.skipUnless(connection.vendor == 'sqlite', 'the database file of one computer')


def rows_of(alias, model):
    names = [field.attname for field in portable._columns(model)]
    rows = model._base_manager.using(alias).order_by(model._meta.pk.attname).values_list(*names)
    return [tuple(value.name if hasattr(value, 'storage') else value for value in row) for row in rows]


class ServerModeSettingsTests(SimpleTestCase):

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix='eeg_server_'))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.file = self.folder / 'server.json'

    def active(self, environ=None, argv=('manage.py', 'runserver')):
        return server_mode.active(environ or {}, self.file, list(argv))

    def test_without_settings_every_computer_keeps_its_own_database(self):
        self.assertIsNone(self.active())
        self.file.write_text('kaputt', encoding='utf-8')
        self.assertIsNone(self.active())
        server_mode.write_json(self.file, {'enabled': False, **SERVER})
        self.assertIsNone(self.active())

    def test_the_file_of_the_app_switches_the_server_on(self):
        server_mode.write_json(self.file, {'enabled': True, **SERVER})
        self.assertEqual(self.active(), SERVER)
        self.assertEqual(self.active()['port'], 5432)
        if os.name == 'posix':
            self.assertEqual(self.file.stat().st_mode & 0o077, 0, 'the password is only for this account')

    def test_a_given_database_file_and_the_tests_never_touch_the_server(self):
        server_mode.write_json(self.file, {'enabled': True, **SERVER})
        self.assertIsNone(self.active({'EEG_DB_PATH': '/tmp/x.sqlite3', 'EEG_DB_HOST': 'db'}))
        self.assertIsNone(self.active(argv=('manage.py', 'test')))

    def test_the_environment_wins_over_the_file(self):
        server_mode.write_json(self.file, {'enabled': True, **SERVER})
        found = self.active({'EEG_DB_HOST': 'db.hochschule.de', 'EEG_DB_PORT': 'unsinn', 'EEG_DB_SSLMODE': 'require'})
        self.assertEqual((found['host'], found['port'], found['sslmode'], found['name']), ('db.hochschule.de', 5432, 'require', 'eeg'))

    def test_the_server_sees_program_version_and_computer(self):
        name = server_mode.application_name('1.1.0', 'LABOR-Ä')
        self.assertEqual(name, 'EEG Framework 1.1.0 LABOR-?')
        self.assertLessEqual(len(server_mode.application_name('1.1.0', 'x' * 200)), 63)
        chosen = server_mode.database(SERVER, '1.1.0', persistent=True)
        self.assertEqual((chosen['ENGINE'], chosen['HOST'], chosen['CONN_MAX_AGE']), ('django.db.backends.postgresql', '192.168.1.10', None))

    def test_versions_protect_the_shared_data(self):
        state = server_link.version_state
        self.assertEqual(state('1.1.0', ''), 'new')
        self.assertEqual(state('1.1.0', '1.1.0'), 'same')
        self.assertEqual(state('1.10.0', '1.9.0'), 'update')
        self.assertEqual(state('1.1.0', '1.2.0'), 'older')

    def test_every_reason_is_explained_in_both_languages(self):
        for code in ('host', 'password', 'access', 'database', 'ssl', 'driver', 'older', 'others', 'folder', 'folder_missing'):
            german, english = server_check.explain(server_link.ServerError(code, 'x', host='labor-1', stored='2.0.0', computers='LAB-B'))
            self.assertNotEqual(german, english, code)
            self.assertNotIn('{', german + english, code)

    def test_a_refused_connection_is_told_apart(self):
        def code(text, **values):
            return server_link._reason(Exception(text), {**SERVER, **values}).code
        self.assertEqual(code('connection failed: Connection refused'), 'host')
        self.assertEqual(code('FATAL:  password authentication failed for user "eeg"'), 'password')
        self.assertEqual(code('FATAL:  no pg_hba.conf entry for host "192.168.1.20", user "eeg"'), 'access')
        self.assertEqual(code('FATAL:  database "eeg" does not exist'), 'database')
        self.assertEqual(code('server does not support SSL, but SSL was required', sslmode='require'), 'ssl')


class ServerPageTests(TestCase):
    URL = '/api/admin/server/'

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix='eeg_server_'))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        patch = override_settings(EEG_SERVER_FILE=self.folder / 'server.json', EEG_SERVER=None)
        patch.enable()
        self.addCleanup(patch.disable)
        self.client = logged_in_client()

    def answer(self, **changes):
        return {'server_version': '16.4', 'encrypted': False, 'state': 'empty', 'version': '', 'content': None, 'computers': [], **changes}

    def order(self, action, found, **data):
        with mock.patch.object(server_link, 'test', return_value=found):
            return self.client.post(self.URL, {'action': action, 'connection': SERVER, **data}, format='json')

    def test_the_page_shows_the_state_and_never_the_password(self):
        server_mode.write_json(settings.EEG_SERVER_FILE, {'enabled': False, **SERVER})
        data = self.client.get(self.URL).data
        self.assertEqual((data['mode'], data['connection']['host'], data['connection']['has_password']), ('local', '192.168.1.10', True))
        self.assertNotIn('geheim', json.dumps(data, default=str))

    def test_the_move_is_ordered_and_waits_for_the_next_start(self):
        response = self.order('transfer', self.answer())
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['pending']['action'], 'transfer')
        self.assertNotIn('geheim', json.dumps(response.data, default=str))
        self.assertFalse(Path(settings.EEG_SERVER_FILE).exists(), 'nothing changes before the restart')
        self.assertTrue(AuditLogEntry.objects.filter(action='server_ordered').exists())
        self.assertIsNone(self.client.delete(self.URL).data['pending'])

    def test_a_filled_server_is_never_overwritten_by_the_move(self):
        response = self.order('transfer', self.answer(state='framework', version=settings.EEG_VERSION, content={'sessions': 3}))
        self.assertEqual((response.status_code, response.data['code']), (400, 'not_empty'))
        response = self.order('connect', self.answer(state='other'))
        self.assertEqual(response.data['code'], 'other_tables')
        response = self.order('connect', self.answer(state='framework', version='99.0.0', content={'sessions': 3}))
        self.assertEqual(response.data['code'], 'older')
        self.assertFalse(server_link.pending_file().exists())

    def test_the_known_password_is_used_but_only_for_the_same_server(self):
        server_mode.write_json(settings.EEG_SERVER_FILE, {'enabled': False, **SERVER})
        same = server_link.with_known_password({**SERVER, 'password': ''})
        self.assertEqual(same['password'], 'geheim')
        other = server_link.with_known_password({**SERVER, 'password': '', 'host': '10.0.0.9'})
        self.assertEqual(other['password'], '')

    def test_only_the_right_and_only_this_computer(self):
        viewer = login(make_user('ben', roles=[Role.objects.create(name='Sehen', key='s1', permissions={'server': 'view'})]))
        self.assertEqual(viewer.get(self.URL).status_code, 200)
        self.assertEqual(viewer.post(self.URL + 'test/', SERVER, format='json').status_code, 403)
        nobody = login(make_user('cara', roles=[Role.objects.create(name='Nichts', key='s2', permissions={'settings': 'delete'})]))
        self.assertEqual(nobody.get(self.URL).status_code, 403)
        tablet = self.client.post(self.URL, {'action': 'transfer', 'connection': SERVER}, format='json', REMOTE_ADDR='192.168.1.77')
        self.assertEqual((tablet.status_code, tablet.data['error_code']), (403, 'THIS_COMPUTER_ONLY'))

    def test_a_failed_order_switches_nothing_and_is_told(self):
        server_mode.write_json(server_link.pending_file(), {'action': 'connect', 'connection': SERVER, 'requested_by': 'JV'})
        with mock.patch.object(server_link, 'test', side_effect=server_link.ServerError('host', 'no answer', host='192.168.1.10')):
            result = server_link.carry_out_pending(log=lambda text: None)
        self.assertEqual((result['ok'], result['code']), (False, 'host'))
        self.assertFalse(server_link.pending_file().exists())
        self.assertFalse(Path(settings.EEG_SERVER_FILE).exists())
        self.assertFalse(self.client.get(self.URL).data['last']['ok'])

    def test_back_to_this_computer_when_the_server_is_gone(self):
        server_mode.write_json(settings.EEG_SERVER_FILE, {'enabled': True, **SERVER})
        with mock.patch('sys.stdout'):
            call_command('server_check', '--local')
        self.assertFalse(server_mode.read_json(settings.EEG_SERVER_FILE)['enabled'])

    def test_a_lost_server_is_a_clear_message_and_no_crash(self):
        with override_settings(EEG_SERVER=SERVER):
            with mock.patch.object(server_link, 'overview', side_effect=OperationalError('gone')):
                response = self.client.get(self.URL, headers={'accept-language': 'de'})
            self.assertEqual((response.status_code, response.data['error_code']), (503, 'DATABASE_UNREACHABLE'))
            self.assertIn('Datenbankserver antwortet nicht', response.data['detail'])
            try:
                raise OperationalError('gone')
            except OperationalError:
                self.assertEqual(server_errors.handler500(RequestFactory().get('/api/')).status_code, 503)
        self.assertFalse(server_errors.server_lost(OperationalError('locked')), 'one computer: an error of its own')


class PortableAlias:

    def setUp(self):
        super().setUp()
        kind, allowed = type(self), type(self).databases
        kind.databases = frozenset({*allowed, 'portable'})
        self.addCleanup(setattr, kind, 'databases', allowed)


class PortableTests(PortableAlias, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.session = self.make_session()
        self.folder = Path(tempfile.mkdtemp(prefix='eeg_portable_'))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        stream = BiosignalStream.objects.create(session=self.session, modality=Modality.objects.first(), unit='bpm',
                                                started_at=timezone.now())
        start = timezone.now()
        BiosignalSample.objects.bulk_create(BiosignalSample(stream=stream, timestamp=start + timedelta(seconds=i), value=60 + i / 7)
                                            for i in range(2500))
        Event.objects.filter(pk=self.event.pk).update(description='Umlaute äöüß, „Zitat“, 日本, 🧠')

    def test_every_row_of_every_table_arrives_unchanged(self):
        target = self.folder / 'kopie.sqlite3'
        counts = portable.export_sqlite(target)
        self.assertEqual(counts['eeg_api.BiosignalSample'], 2500)
        with portable.sqlite_alias(target) as alias:
            for model in portable.all_models():
                self.assertEqual(rows_of('default', model), rows_of(alias, model), model._meta.label)
        self.assertNotIn('portable', connections.settings)

    def test_values_a_server_would_refuse_are_found_before_anything_changes(self):
        target = self.folder / 'kopie.sqlite3'
        portable.export_sqlite(target)
        import sqlite3
        link = sqlite3.connect(target)
        link.execute(f'UPDATE "{SubjectProfile._meta.db_table}" SET firstname = ?', ['x' * 400])
        link.execute(f'UPDATE "{Event._meta.db_table}" SET description = ?', ['a\0b'])
        link.commit()
        link.close()
        with portable.sqlite_alias(target) as alias:
            found = {(entry['field'], entry['kind']) for entry in portable.problems_for_server(alias)}
        self.assertEqual(found, {('firstname', 'too_long'), ('description', 'null_character')})
        before = SubjectProfile.objects.count()
        with self.assertRaises(portable.PortableError) as caught:
            portable.import_sqlite(target)
        self.assertEqual(caught.exception.code, 'does_not_fit')
        self.assertEqual(SubjectProfile.objects.count(), before)

    def test_a_lost_row_stops_the_move_and_leaves_the_target_as_it_was(self):
        target = self.folder / 'kopie.sqlite3'
        portable.export_sqlite(target)
        BiosignalSample.objects.filter(value__gt=300).delete()
        Event.objects.filter(pk=self.event.pk).update(name='Danach geändert')
        kept = BiosignalSample.objects.count()
        connection.check_constraints()
        counted = []

        def one_less(alias, chosen=None):
            counts = count_rows(alias, chosen)
            counted.append(alias)
            return {**counts, 'eeg_api.BiosignalSample': counts['eeg_api.BiosignalSample'] - 1} if len(counted) == 2 else counts
        count_rows = portable.count_rows
        with portable.sqlite_alias(target) as alias, mock.patch.object(portable, 'count_rows', side_effect=one_less):
            with self.assertRaises(portable.PortableError) as caught:
                portable.copy_all(alias, 'default')
        self.assertEqual((caught.exception.code, caught.exception.params), ('count', {'tables': ['eeg_api.BiosignalSample']}))
        self.assertEqual(counted, ['portable', 'default'])
        self.assertEqual((Event.objects.get(pk=self.event.pk).name, BiosignalSample.objects.count()), ('Danach geändert', kept))
        self.assertLess(kept, 2500)


@on_server
class RealServerTests(PortableAlias, StudyFixtureMixin, TransactionTestCase):
    serialized_rollback = True

    def setUp(self):
        call_command('flush', verbosity=0, interactive=False)
        super().setUp()
        self.folder = Path(tempfile.mkdtemp(prefix='eeg_pg_'))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        (self.folder / 'media').mkdir()
        (self.folder / 'media' / 'bild.png').write_bytes(b'png')
        base = settings.DATABASES['default']
        self.server = server_mode.connection_of({'host': base['HOST'], 'port': base['PORT'], 'name': connection.settings_dict['NAME'],
                                                 'user': base['USER'], 'password': base['PASSWORD'],
                                                 'media_root': str(self.folder / 'media')})
        patch = override_settings(EEG_BACKUP_DIR=str(self.folder / 'backups'), MEDIA_ROOT=str(self.folder / 'media'),
                                  EEG_LSL_INCOMING_DIR='', EEG_SERVER=self.server, EEG_SERVER_FILE=self.folder / 'server.json')
        patch.enable()
        self.addCleanup(patch.disable)

    def test_backup_and_restore_bring_the_shared_database_back(self):
        name = Event.objects.get(pk=self.event.pk).name
        call_command('backup_data', stdout=mock.Mock())
        archive = Path(backup_data.list_backups(self.folder / 'backups')[0]['name'])
        with zipfile.ZipFile(self.folder / 'backups' / archive) as opened:
            self.assertEqual(sorted(opened.namelist()), ['backend/db.sqlite3', 'media/bild.png'])
        Event.objects.filter(pk=self.event.pk).update(name='Danach geändert')
        SystemSettings.load()
        done = restore(self.folder / 'backups' / archive, None, self.folder / 'media', None, log=lambda text: None)
        self.assertEqual(Event.objects.get(pk=self.event.pk).name, name)
        self.assertIn('eeg_backup_vor_einspielen_', done['db_backup'])
        created = Event.objects.create(name='Neu nach dem Einspielen')
        self.assertGreater(created.pk, self.event.pk, 'the counters go on after the restored rows')

    def test_the_test_of_a_connection_names_content_and_computers(self):
        found = server_link.test(self.server)
        self.assertEqual(found['state'], 'framework')
        self.assertGreaterEqual(found['content']['studies'], 1)
        with self.assertRaises(server_link.ServerError) as caught:
            server_link.test({**self.server, 'port': 1})
        self.assertEqual(caught.exception.code, 'host')
        with self.assertRaises(server_link.ServerError) as caught:
            server_link.test({**self.server, 'name': 'gibt_es_nicht'})
        self.assertEqual(caught.exception.code, 'database')

    def test_an_older_program_and_an_update_beside_others_are_refused(self):
        server_link.store_version('99.0.0')
        with self.assertRaises(CommandError):
            call_command('migrate', verbosity=0, interactive=False)
        server_link.store_version('0.9.0')
        other = server_link.connect(self.server)
        self.addCleanup(other.close)
        with other.cursor() as cursor:
            cursor.execute("SET application_name = 'EEG Framework 0.9.0 LAB-B'")
        with self.assertRaises(CommandError) as caught:
            call_command('migrate', verbosity=0, interactive=False)
        self.assertIn('LAB-B', str(caught.exception))
        archive = self.folder / 'alt.zip'
        with zipfile.ZipFile(archive, 'w') as opened:
            opened.writestr('backend/db.sqlite3', b'')
        with self.assertRaises(CommandError) as caught:
            restore(archive, None, self.folder / 'media', None, log=lambda text: None)
        self.assertIn('LAB-B', str(caught.exception))
        other.close()
        call_command('migrate', verbosity=0, interactive=False)
        self.assertEqual(server_link.stored_version(), settings.EEG_VERSION)
