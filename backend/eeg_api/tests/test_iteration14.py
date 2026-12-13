import io
import json
import os
import shutil
import sqlite3
import tempfile
import time
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.http import Http404
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings

from eeg_api.management.commands import backup_data, restore_backup
from eeg_api.models import (
    EntityMetaDataRegistry,
    Event,
    EventStaffAssignment,
    Location,
    MetaDataDefinition,
    MetaDataGroup,
    MetaDataGroupCategory,
    MetaDataGroupDefinition,
    MetaDataGroupInstance,
    MetaDataValue,
    PageGroup,
    Role,
    Session,
    Stimulus,
    SubjectProfile,
    SystemSettings,
)
from eeg_api.services import import_csv as ic
from eeg_api.services import stats
from eeg_api.services.export import option_columns
from eeg_api.services.study_analysis import condition_of, stimulus_conditions
from eeg_api.services.utils import normalize_metadata_value, upsert_metadata_values
from eeg_api.views.metadata import _value_matches

from .fixtures import StudyFixtureMixin, TempMediaMixin, logged_in_client
from .test_auth import login, make_user
from .test_iteration11 import csv_file


def definition(data_type, **extra):
    return MetaDataDefinition(name='Frage', expected_data_type=data_type, **extra)


class QuestionTypeTests(TestCase):

    def test_multiple_choice_accepts_lists_json_and_text(self):
        q = definition('MULTI_CHOICE', choices=['Rot', 'Blau', 'Grün'])
        self.assertEqual(normalize_metadata_value(q, ['Grün', 'Rot']), json.dumps(['Rot', 'Grün'], ensure_ascii=False))
        self.assertEqual(normalize_metadata_value(q, '["blau"]'), json.dumps(['Blau']))
        self.assertEqual(normalize_metadata_value(q, 'Rot; Blau'), json.dumps(['Rot', 'Blau']))
        self.assertEqual(normalize_metadata_value(q, []), '')
        with self.assertRaises(ValueError):
            normalize_metadata_value(q, ['Gelb'])

    def test_multiple_choice_limits_count_ticked_options(self):
        q = definition('MULTI_CHOICE', choices=['A', 'B', 'C'], min_value=1, max_value=2)
        self.assertEqual(normalize_metadata_value(q, ['A', 'B']), json.dumps(['A', 'B']))
        with self.assertRaisesMessage(ValueError, 'at most 2'):
            normalize_metadata_value(q, ['A', 'B', 'C'])

    def test_date_and_datetime(self):
        day = definition('DATE')
        self.assertEqual(normalize_metadata_value(day, '15.11.2026'), '2026-11-15')
        self.assertEqual(normalize_metadata_value(day, '2026-11-15'), '2026-11-15')
        for wrong in ('31.02.2026', '2026/11/15', 'morgen'):
            with self.assertRaises(ValueError):
                normalize_metadata_value(day, wrong)
        moment = definition('DATETIME')
        self.assertEqual(normalize_metadata_value(moment, '2026-11-15T14:30'), '2026-11-15T14:30')
        self.assertEqual(normalize_metadata_value(moment, '15.11.2026 14:30:05'), '2026-11-15T14:30:05')
        self.assertEqual(normalize_metadata_value(moment, '2026-11-15 08:00:00'), '2026-11-15T08:00')
        with self.assertRaises(ValueError):
            normalize_metadata_value(moment, '2026-11-15')

    def test_definition_api_checks_options_and_counts(self):
        client = logged_in_client()
        missing = client.post('/api/metadata/definitions/', {'name': 'Hobbys', 'expected_data_type': 'MULTI_CHOICE',
                                                             'choices': ['Lesen']}, format='json')
        self.assertEqual(missing.status_code, 400)
        too_many = client.post('/api/metadata/definitions/', {'name': 'Hobbys', 'expected_data_type': 'MULTI_CHOICE',
                                                              'choices': ['Lesen', 'Sport'], 'max_value': 3},
                               format='json')
        self.assertIn('max_value', too_many.data)
        ok = client.post('/api/metadata/definitions/', {'name': 'Hobbys', 'expected_data_type': 'MULTI_CHOICE',
                                                        'choices': ['Lesen', 'Sport'], 'max_value': 2,
                                                        'max_length': 9}, format='json')
        self.assertEqual(ok.status_code, 201, ok.data)
        self.assertEqual((ok.data['max_value'], ok.data['max_length']), (2, None))
        date_q = client.post('/api/metadata/definitions/', {'name': 'Termin', 'expected_data_type': 'DATE',
                                                            'choices': ['x', 'y'], 'min_value': 1}, format='json')
        self.assertEqual((date_q.data['choices'], date_q.data['min_value']), ([], None))


class SummaryAndColumnTests(SimpleTestCase):

    def test_multiple_choice_counts_and_date_range(self):
        summary = stats.summarize('MULTI_CHOICE', ['["A","B"]', '["B"]', ''], ['A', 'B', 'C'])
        self.assertEqual((summary['kind'], summary['n'], summary['counts']), ('categories', 2, {'A': 1, 'B': 2, 'C': 0}))
        dates = stats.summarize('DATE', ['2026-11-15', '2026-01-02', ''])
        self.assertEqual((dates['kind'], dates['n'], dates['min'], dates['max']), ('dates', 2, '2026-01-02', '2026-11-15'))

    def test_option_columns_and_flags(self):
        multi = SimpleNamespace(name='Hobbys', expected_data_type='MULTI_CHOICE', choices=['Lesen', 'Sport'])
        self.assertEqual(option_columns(multi, '["Sport"]'), [('Hobbys [Lesen]', 0), ('Hobbys [Sport]', 1)])
        ranking = SimpleNamespace(name='Farben', expected_data_type='RANKING', choices=['Rot', 'Blau'])
        self.assertEqual(option_columns(ranking, '["Blau","Rot"]'), [('Farben [Blau]', 1), ('Farben [Rot]', 2)])
        self.assertEqual(ic.multi_from_flags({'Lesen': 'x', 'Sport': '0'}, ['Lesen', 'Sport']), ['Lesen'])
        self.assertIsNone(ic.multi_from_flags({'Lesen': '', 'Sport': ''}, ['Lesen', 'Sport']))
        with self.assertRaises(ValueError):
            ic.multi_from_flags({'Lesen': 'vielleicht'}, ['Lesen', 'Sport'])

    def test_search_compares_dates_and_ticked_options(self):
        self.assertTrue(_value_matches('2026-11-15', 'gt', '01.11.2026', 'DATE'))
        self.assertFalse(_value_matches('2026-11-15', 'lt', '2026-11-15', 'DATE'))
        self.assertTrue(_value_matches('2026-11-15T14:30', 'exact', '2026-11-15', 'DATETIME'))
        self.assertTrue(_value_matches('2026-11-15T14:30', 'lte', '15.11.2026 15:00', 'DATETIME'))
        self.assertTrue(_value_matches('["Lesen","Sport"]', 'exact', 'sport', 'MULTI_CHOICE'))
        self.assertFalse(_value_matches('["Lesen"]', 'exact', 'Les', 'MULTI_CHOICE'))
        self.assertTrue(_value_matches('["Lesen"]', 'contains', 'Les', 'MULTI_CHOICE'))

    def test_condition_of_segment(self):
        by_name, by_code = {'bild a': 'positiv'}, {'12': 'negativ'}
        self.assertEqual(condition_of('[Trigger 11] Start: Bild A', 11, by_name, by_code), 'positiv')
        self.assertEqual(condition_of('Bild A', None, by_name, by_code), 'positiv')
        self.assertEqual(condition_of('', 12, by_name, by_code), 'negativ')
        self.assertIsNone(condition_of('Pause Start', 3, by_name, by_code))


class RegistryFixture(TempMediaMixin, StudyFixtureMixin):

    def setUp(self):
        super().setUp()
        self.category = MetaDataGroupCategory.objects.create(name='Zusatz')
        self.valence = MetaDataDefinition.objects.create(name='Valenz', expected_data_type='CHOICE',
                                                         choices=['positiv', 'negativ'])
        self.tags = MetaDataDefinition.objects.create(name='Merkmale', expected_data_type='MULTI_CHOICE',
                                                      choices=['Gesicht', 'Tier', 'Farbe'])
        self.form = MetaDataGroup.objects.create(name='Bildmerkmale', category=self.category)
        MetaDataGroupDefinition.objects.create(group=self.form, definition=self.valence, order=1, is_required=False)
        MetaDataGroupDefinition.objects.create(group=self.form, definition=self.tags, order=2, is_required=False)

    def allow(self, model, required=False):
        ct = ContentType.objects.get(app_label='eeg_api', model=model)
        EntityMetaDataRegistry.objects.create(target_table=ct, allowed_category=self.category, is_required=required)
        return ct

    def attach(self, obj, values):
        instance = MetaDataGroupInstance.objects.create(group=self.form, content_type=ContentType.objects.get_for_model(obj),
                                                        object_id=obj.pk)
        upsert_metadata_values(instance, [{'definition': d.id, 'value': v} for d, v in values])
        return instance


class RequiredFormTests(RegistryFixture, TestCase):

    def test_missing_required_forms_of_rows_and_sessions(self):
        ct = self.allow('location', required=True)
        other = Location.objects.create(name='Lab 2')
        status = self.client.post('/api/metadata-instances/required-status/',
                                  {'content_type': ct.id, 'object_ids': [self.location.id, other.id]}, format='json')
        self.assertEqual(status.status_code, 200, status.data)
        self.assertEqual(status.data['required'], [{'id': self.category.id, 'name': 'Zusatz'}])
        self.assertEqual(set(status.data['missing']), {str(self.location.id), str(other.id)})
        self.attach(self.location, [(self.valence, 'positiv')])
        status = self.client.post('/api/metadata-instances/required-status/',
                                  {'content_type': ct.id, 'object_ids': [self.location.id, other.id]}, format='json')
        self.assertEqual(status.data['missing'], {str(other.id): ['Zusatz']})

        self.allow('session', required=True)
        session = self.make_session()
        states = self.client.get('/api/sessions/status/').data
        self.assertEqual(states[str(session.id)]['forms_missing'], ['Zusatz'])
        registry = self.client.get('/api/metadata/registry/').data
        self.assertTrue(all('is_required' in row for row in registry))


class TableFormTests(RegistryFixture, TestCase):

    def setUp(self):
        super().setUp()
        self.allow('stimulus')
        self.face = Stimulus.objects.create(name='Bild A', type='IMAGE', trigger_code='11')
        self.dog = Stimulus.objects.create(name='Bild B', type='IMAGE', trigger_code='12')

    def import_csv(self, text, client=None, **options):
        data = {'file': csv_file(text), 'model': 'stimulus', 'group_id': str(self.form.id), **options}
        return (client or self.client).post('/api/import/table-forms/', data, format='multipart')

    def test_import_by_name_with_option_columns_then_export(self):
        text = ('name;Valenz;Merkmale [Gesicht];Merkmale [Tier];Merkmale [Farbe];Fremd\n'
                'Bild A;positiv;1;0;x\nbild b;negativ;0;1;0\nBild Z;positiv;;;\n')
        check = self.import_csv(text)
        self.assertEqual(check.status_code, 200, check.data)
        self.assertEqual((check.data['summary']['ok'], check.data['summary']['error']), (2, 1))
        self.assertEqual(check.data['rows'][2]['errors'][0]['code'], 'row_unknown')
        self.assertEqual(check.data['ignored_columns'], ['Fremd'])
        self.assertFalse(MetaDataValue.objects.exists())
        self.import_csv(text, dry_run='0')
        instance = MetaDataGroupInstance.objects.get(object_id=self.face.id, group=self.form)
        values = {v.definition.name: v.value for v in instance.values.select_related('definition')}
        self.assertEqual(values, {'Valenz': 'positiv', 'Merkmale': json.dumps(['Gesicht', 'Farbe'])})

        export = self.client.get('/api/metadata/table-forms/', {'model': 'stimulus'})
        self.assertEqual(export.status_code, 200)
        lines = export.content.decode('utf-8-sig').splitlines()
        self.assertEqual(lines[0], 'id;name;Bildmerkmale - Valenz;Bildmerkmale - Merkmale [Gesicht];'
                                   'Bildmerkmale - Merkmale [Tier];Bildmerkmale - Merkmale [Farbe]')
        self.assertIn(f'{self.face.id};Bild A;positiv;1;0;1', lines)
        template = self.client.get('/api/import/table-forms/template/', {'model': 'stimulus', 'group_id': self.form.id})
        self.assertIn('id;name;Valenz;Merkmale [Gesicht]', template.content.decode('utf-8-sig'))

    def test_rights_and_unknown_tables(self):
        viewer = make_user('viewer', roles=[Role.objects.create(name='Stimuli lesen', permissions={'stimuli': 'view'})])
        refused = self.import_csv('name;Valenz\nBild A;positiv\n', client=login(viewer))
        self.assertEqual(refused.status_code, 403)
        unknown = self.client.post('/api/import/table-forms/', {'file': csv_file('id\n1\n'), 'model': 'session',
                                                                'group_id': str(self.form.id)}, format='multipart')
        self.assertEqual((unknown.status_code, unknown.data['code']), (400, 'table_unknown'))
        not_allowed = self.client.post('/api/import/table-forms/', {'file': csv_file('id\n1\n'), 'model': 'location',
                                                                    'group_id': str(self.form.id)}, format='multipart')
        self.assertEqual(not_allowed.data['code'], 'form_not_allowed_table')

    def test_biosignal_conditions_from_stimulus_forms(self):
        self.attach(self.face, [(self.valence, 'positiv')])
        self.attach(self.dog, [(self.valence, 'negativ'), (self.tags, '["Tier"]')])
        by_name, by_code = stimulus_conditions(self.valence.id)
        self.assertEqual(by_name, {'bild a': 'positiv', 'bild b': 'negativ'})
        self.assertEqual(by_code, {'11': 'positiv', '12': 'negativ'})
        self.assertEqual(stimulus_conditions(self.tags.id)[0], {'bild b': 'Tier'})
        data = self.client.get('/api/analysis/biosignals/', {'event': self.event.id, 'stream_type': 'HeartRate',
                                                             'condition_question': self.valence.id}).data
        self.assertEqual(data['grouped_by'], {'id': self.valence.id, 'name': 'Valenz'})
        self.assertIn(self.valence.id, [q['id'] for q in data['stimulus_questions']])


class SubjectFormTests(RegistryFixture, TestCase):

    def test_subject_forms_need_the_subjects_right(self):
        ct = self.allow('subjectprofile')
        self.attach(self.subject, [(self.valence, 'positiv')])
        stimuli_only = make_user('stim', roles=[Role.objects.create(name='Stimuli', permissions={'stimuli': 'edit'})])
        client = login(stimuli_only)
        self.assertEqual(client.get('/api/metadata-instances/', {'content_type': ct.id,
                                                                 'object_id': self.subject.id}).data, [])
        self.assertFalse(client.get('/api/metadata-instances/has-any/', {'content_type': ct.id}).data['has_metadata'])
        self.assertEqual(client.post('/api/metadata-instances/search/', {'content_type': ct.id, 'rules': []},
                                     format='json').data, [])
        self.assertEqual(client.get('/api/metadata/table-forms/', {'model': 'subjectprofile'}).status_code, 403)
        team = make_user('team', roles=[Role.objects.create(name='Probanden', permissions={'subjects': 'edit'})])
        listed = login(team).get('/api/metadata-instances/', {'content_type': ct.id, 'object_id': self.subject.id})
        self.assertEqual(len(listed.data), 1)

    def test_subject_account_sees_its_forms(self):
        self.allow('subjectprofile')
        self.attach(self.subject, [(self.valence, 'negativ')])
        account = make_user('s001')
        self.subject.user = account
        self.subject.save()
        data = login(account).get('/api/my/data/').data
        self.assertEqual(data['forms'][0]['form'], 'Bildmerkmale')
        self.assertEqual(data['forms'][0]['answers'], [{'question': 'Valenz', 'data_type': 'CHOICE', 'value': 'negativ'}])


class TutorialTests(TestCase):

    def setUp(self):
        self.experimenter = make_user('anna', role_keys=['experimenter'])
        self.client = login(self.experimenter)

    def test_progress_is_merged_and_part_of_the_account(self):
        response = self.client.patch('/api/tutorial/', {'done': ['basics'], 'welcome_seen': True}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.client.patch('/api/tutorial/', {'done': ['session', 'basics']}, format='json')
        me = self.client.get('/api/auth/me/').data
        self.assertEqual(me['tutorial']['done'], ['basics', 'session'])
        self.assertTrue(me['tutorial']['welcome_seen'])
        self.assertEqual(self.client.patch('/api/tutorial/', {'done': ['<script>']}, format='json').status_code, 400)
        reset = self.client.patch('/api/tutorial/', {'reset': True, 'done': []}, format='json')
        self.assertEqual(reset.data['tutorial']['done'], [])

    def test_practice_study_is_created_once_hidden_from_others_and_deleted_completely(self):
        created = self.client.post('/api/tutorial/practice/')
        self.assertEqual(created.status_code, 201, created.data)
        practice = created.data['practice']
        event = Event.objects.get(pk=practice['event']['id'])
        self.assertTrue(event.is_practice)
        self.assertEqual(len(practice['subjects']), 2)
        self.assertEqual(Session.objects.filter(phase__event_group__event=event).count(), 1)
        self.assertTrue(EventStaffAssignment.objects.filter(user=self.experimenter, role__event=event).exists())
        self.assertEqual(self.client.post('/api/tutorial/practice/').status_code, 200)
        self.assertIn(event.id, [e['id'] for e in self.client.get('/api/events/').data])

        other = login(make_user('ben', role_keys=['experimenter']))
        self.assertNotIn(event.id, [e['id'] for e in other.get('/api/events/').data])
        self.assertIn(event.id, [e['id'] for e in logged_in_client().get('/api/events/').data])

        subject = SubjectProfile.objects.get(pk=practice['subjects'][0]['id'])
        phase_group = PageGroup.objects.get(pk=practice['page_group'])
        launched = self.client.post('/api/sessions/', {'event': event.id, 'event_group': practice['group'],
                                                       'subject': subject.id, 'page_group': phase_group.id}, format='json')
        self.assertEqual(launched.status_code, 201, launched.data)

        deleted = self.client.delete('/api/tutorial/practice/')
        self.assertEqual((deleted.status_code, deleted.data['kept']), (200, []))
        self.assertFalse(Event.objects.filter(pk=event.id).exists())
        self.assertFalse(SubjectProfile.objects.filter(identifier__startswith='UEB-').exists())
        self.assertFalse(MetaDataGroup.objects.filter(name__startswith='Übung').exists())
        self.assertFalse(MetaDataDefinition.objects.filter(name__startswith='Übung').exists())
        self.assertFalse(PageGroup.objects.filter(name__startswith='Übung').exists())
        self.assertIsNone(self.client.get('/api/tutorial/').data['practice'])

    def test_subject_accounts_have_no_practice_study(self):
        account = make_user('s002')
        SubjectProfile.objects.create(identifier='S002', user=account)
        client = login(account)
        self.assertEqual(client.patch('/api/tutorial/', {'done': ['subject']}, format='json').status_code, 200)
        self.assertEqual(client.post('/api/tutorial/practice/').status_code, 403)


class BackupAndRestoreTests(SimpleTestCase):

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix='eeg_backup_test_'))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)

    def touch(self, name, age_days=0):
        path = self.folder / name
        path.write_bytes(b'zip')
        stamp = time.time() - age_days * 86400
        os.utime(path, (stamp, stamp))
        return path

    def test_only_automatic_backups_are_pruned_and_due(self):
        self.assertTrue(backup_data.auto_backup_due(self.folder, 1))
        self.touch('eeg_backup_2026-01-01_08-00-00.zip', age_days=30)
        for age in (3, 2, 1):
            self.touch(f'eeg_backup_auto_2026-11-1{age}_08-00-00.zip', age_days=age)
        self.assertEqual(backup_data.prune_auto_backups(self.folder, keep=2), 1)
        names = [e['name'] for e in backup_data.list_backups(self.folder)]
        self.assertEqual(names, ['eeg_backup_auto_2026-11-11_08-00-00.zip', 'eeg_backup_auto_2026-11-12_08-00-00.zip',
                                 'eeg_backup_2026-01-01_08-00-00.zip'])
        self.assertTrue(backup_data.auto_backup_due(self.folder, 1))
        self.assertFalse(backup_data.auto_backup_due(self.folder, 2))

    def test_restore_keeps_the_current_state(self):
        def database(path, value):
            connection = sqlite3.connect(path)
            connection.execute('create table t (v text)')
            connection.execute('insert into t values (?)', (value,))
            connection.commit()
            connection.close()

        source = self.folder / 'source.sqlite3'
        database(source, 'from backup')
        archive = self.folder / 'eeg_backup_test.zip'
        with zipfile.ZipFile(archive, 'w') as z:
            z.write(source, 'backend/db.sqlite3')
            z.writestr('media/stimuli/a.png', b'png')
            z.writestr('media/../evil.txt', b'x')
            z.writestr('lsl_recordings/new.xdf', b'xdf')
            z.writestr('lsl_recordings/old.xdf', b'replaced?')
        live = self.folder / 'live'
        (live / 'media').mkdir(parents=True)
        (live / 'media' / 'current.txt').write_text('mine')
        (live / 'lsl').mkdir()
        (live / 'lsl' / 'old.xdf').write_bytes(b'original')
        db_path = live / 'db.sqlite3'
        database(db_path, 'current')
        (live / 'db.sqlite3-wal').write_bytes(b'stale')

        result = restore_backup.restore(archive, db_path, live / 'media', live / 'lsl', stamp='T', log=lambda *_: None)
        connection = sqlite3.connect(db_path)
        self.assertEqual(connection.execute('select v from t').fetchone()[0], 'from backup')
        connection.close()
        self.assertFalse((live / 'db.sqlite3-wal').exists())
        kept = sqlite3.connect(live / 'db_before_restore_T.sqlite3')
        self.assertEqual(kept.execute('select v from t').fetchone()[0], 'current')
        kept.close()
        self.assertEqual((live / 'media_before_restore_T' / 'current.txt').read_text(), 'mine')
        self.assertTrue((live / 'media' / 'stimuli' / 'a.png').is_file())
        self.assertFalse((live / 'evil.txt').exists())
        self.assertEqual((live / 'lsl' / 'old.xdf').read_bytes(), b'original')
        self.assertEqual((result['media_files'], result['xdf_files']), (1, 1))

    def test_zip_without_database_is_refused(self):
        archive = self.folder / 'other.zip'
        with zipfile.ZipFile(archive, 'w') as z:
            z.writestr('readme.txt', 'x')
        with self.assertRaises(Exception):
            restore_backup.restore(archive, self.folder / 'db.sqlite3', self.folder / 'media', None, log=lambda *_: None)


def fake_backup(target, *args, **kwargs):
    Path(target).write_bytes(b'zip')
    return 0, 0


class AutoBackupCommandTests(TempMediaMixin, TestCase):

    @mock.patch('eeg_api.management.commands.backup_data.write_backup', side_effect=fake_backup)
    def test_auto_backup_follows_the_settings(self, _write):
        folder = Path(self.media_root) / 'backups'
        system = SystemSettings.load()
        system.auto_backup = False
        system.save()
        with override_settings(EEG_BACKUP_DIR=str(folder), EEG_LSL_INCOMING_DIR=''):
            call_command('backup_data', '--auto', stdout=io.StringIO())
            self.assertFalse(folder.exists())
            system.auto_backup, system.auto_backup_media = True, False
            system.save()
            call_command('backup_data', '--auto', stdout=io.StringIO())
            autos = [e for e in backup_data.list_backups(folder) if e['auto']]
            self.assertEqual(len(autos), 1)
            call_command('backup_data', '--auto', stdout=io.StringIO())
            self.assertEqual(len(backup_data.list_backups(folder)), 1)
            settings_data = logged_in_client().get('/api/admin/settings/').data
            self.assertEqual(settings_data['backups']['auto_count'], 1)
        refused = logged_in_client().put('/api/admin/settings/', {'auto_backup_days': 0}, format='json')
        self.assertEqual(refused.status_code, 400)


class StableServerTests(SimpleTestCase):

    def test_built_frontend_and_app_addresses(self):
        from core.urls import frontend
        dist = Path(tempfile.mkdtemp(prefix='eeg_dist_'))
        self.addCleanup(shutil.rmtree, dist, ignore_errors=True)
        factory = RequestFactory()
        with override_settings(FRONTEND_DIST=str(dist)):
            with self.assertRaises(Http404):
                frontend(factory.get('/'), '')
            (dist / 'assets').mkdir()
            (dist / 'index.html').write_text('<div id="app"></div>', encoding='utf-8')
            (dist / 'assets' / 'app.js').write_text('console.log(1)', encoding='utf-8')
            page = frontend(factory.get('/sessions/launcher'), 'sessions/launcher')
            self.assertEqual(b''.join(page.streaming_content), b'<div id="app"></div>')
            self.assertEqual(page['Cache-Control'], 'no-cache')
            page.close()
            script = frontend(factory.get('/assets/app.js'), 'assets/app.js')
            self.assertEqual(b''.join(script.streaming_content), b'console.log(1)')
            script.close()
            with self.assertRaises(Http404):
                frontend(factory.get('/../secret'), '../secret')
