import csv
import io
import os
from datetime import datetime, timedelta
from importlib import import_module
from types import SimpleNamespace

from django.apps import apps as current_apps
from django.contrib.auth.hashers import make_password
from django.contrib.contenttypes.models import ContentType
from django.core.management.color import no_style
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from eeg_api.models import MetaDataGroupInstance
from eeg_api.tests.fixtures import PASSWORD, TempMediaMixin, login

APP = 'eeg_api'


def migrate_to(targets):
    executor = MigrationExecutor(connection)
    executor.migrate(targets)
    ContentType.objects.clear_cache()
    return MigrationExecutor(connection).loader.project_state(targets).apps


def migrate_to_newest():
    return migrate_to(MigrationExecutor(connection).loader.graph.leaf_nodes())


def content_of(apps):
    content = {}
    for model in apps.get_app_config(APP).get_models(include_auto_created=True):
        fields = [field.attname for field in model._meta.local_concrete_fields]
        content[model.__name__] = {row['id']: row for row in model._base_manager.values(*fields)}
    return content


class UpgradeCase(TempMediaMixin, TransactionTestCase):
    serialized_rollback = True
    start = None

    def setUp(self):
        super().setUp()
        self.addCleanup(migrate_to_newest)
        for sql in connection.ops.sequence_reset_sql(no_style(), current_apps.get_app_config(APP).get_models(include_auto_created=True)):
            with connection.cursor() as cursor:
                cursor.execute(sql)
        self.apps = migrate_to([(APP, self.start)])
        self.fill()
        self.before = content_of(self.apps)
        self.after = content_of(migrate_to_newest())

    def add(self, model, app=APP, **values):
        return self.apps.get_model(app, model).objects.create(**values)

    def lost_or_changed(self):
        for model, rows in self.before.items():
            for pk, row in rows.items():
                now = self.after[model].get(pk)
                if now is None:
                    yield model, pk, 'gone'
                    continue
                yield from ((model, pk, field) for field, value in row.items() if now[field] != value)


class FromVersion10Tests(UpgradeCase):
    start = '0002_standard_data'

    def file(self, name, content):
        path = os.path.join(self.media_root, *name.split('/'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as handle:
            handle.write(content)
        return name

    def block(self, page, order, kind, name, **parameter):
        component = self.add('Component', name=name, parameter=parameter,
                             component_type=self.apps.get_model(APP, 'ComponentType').objects.get(identifier=kind))
        self.add('PageComponent', page=page, component=component, order=order)
        return component

    def fill(self):
        self.day = timezone.make_aware(datetime(2025, 11, 20, 9, 30))
        self.system = self.add('SystemSettings', audit_retention_days=365)
        user = self.add('User', 'auth', username='anna', password=make_password(PASSWORD))
        profile = self.apps.get_model(APP, 'UserProfile').objects.get_or_create(user=user)[0]
        profile.roles.add(self.apps.get_model(APP, 'Role').objects.get(key='study_lead'))
        event = self.add('Event', name='Schlafstudie')
        group = self.add('EventGroup', event=event, name='Kontrolle')
        page_group = self.add('PageGroup', name='Termin 1')
        self.add('EventPageGroup', event=event, page_group=page_group)
        phase = self.add('EventGroupPageGroup', event_group=group, page_group=page_group, order=1)
        subject = self.add('SubjectProfile', identifier='S001', gender='F')
        self.add('EventSubjectAssignment', event=event, subject=subject, group=group)
        page = self.add('Page', name='Alles')
        self.add('PageGroupPage', page_group=page_group, page=page, order=1)

        self.form = self.add('MetaDataGroup', name='Vorlage – Schlaf')
        self.hours = self.add('MetaDataDefinition', name='Stunden', expected_data_type='FLOAT', description='Vorlage – Schlaf')
        self.drinks = self.add('MetaDataDefinition', name='Koffein', expected_data_type='MULTI_CHOICE', choices=['Tee', 'Kaffee'],
                               description='Vorlage – selbst geschrieben')
        for order, question in enumerate((self.hours, self.drinks), start=1):
            self.add('MetaDataGroupDefinition', group=self.form, definition=question, order=order)
        self.pictures = [self.add('MediaAsset', file=self.file(f'assets/{name}', b'png'), media_type='IMAGE', original_filename=name).pk
                         for name in ('a.png', 'b.png')]
        consent = self.add('MediaAsset', file=self.file('assets/info.pdf', b'pdf'), media_type='DOCUMENT', original_filename='info.pdf')
        self.asked = self.block(page, 1, 'METADATA_FORM', 'Schlaf', metadata_group_id=self.form.pk)
        self.gallery = self.block(page, 2, 'GALLERY', 'Bilder', media_asset_ids=self.pictures, layout='grid')
        self.document = self.block(page, 3, 'DOCUMENT', 'Info', media_asset_id=consent.pk, require_confirm=True)
        self.slot = self.block(page, 4, 'RECORDING_UPLOAD', 'EEG Datei')

        self.session = self.add('Session', subject=subject, phase=phase, start_datetime=self.day, notes='müde', snapshot={
            'schema_version': 1, 'captured_at': self.day.isoformat(), 'event': {'id': event.pk, 'name': 'Schlafstudie'},
            'event_group': {'id': group.pk, 'name': 'Kontrolle'}, 'location': None,
            'phase': {'id': phase.pk, 'order': 1, 'page_group_id': page_group.pk, 'page_group_name': 'Termin 1'},
            'pages': [{'id': page.pk, 'name': 'Alles', 'scope': 'ALL', 'components': [
                {'id': self.asked.pk, 'name': 'Schlaf', 'type': 'METADATA_FORM', 'parameters': self.asked.parameter, 'form': {
                    'group_id': self.form.pk, 'group_name': 'Vorlage – Schlaf', 'group_description': '', 'definitions': [
                        {'id': question.pk, 'name': question.name, 'description': '', 'expected_data_type': question.expected_data_type,
                         'is_required': True, 'min_value': None, 'max_value': None, 'max_length': None, 'choices': question.choices}
                        for question in (self.hours, self.drinks)]}},
                {'id': self.gallery.pk, 'name': 'Bilder', 'type': 'GALLERY', 'parameters': self.gallery.parameter, 'gallery': [
                    {'id': pk, 'name': 'x.png', 'media_type': 'IMAGE', 'url': '/media/assets/x.png', 'alt_text': ''}
                    for pk in self.pictures]},
                {'id': self.document.pk, 'name': 'Info', 'type': 'DOCUMENT', 'parameters': self.document.parameter, 'media': {
                    'id': consent.pk, 'name': 'info.pdf', 'media_type': 'DOCUMENT', 'url': '/media/assets/info.pdf', 'alt_text': ''}},
                {'id': self.slot.pk, 'name': 'EEG Datei', 'type': 'RECORDING_UPLOAD', 'parameters': {}}]}]})
        kind = self.apps.get_model('contenttypes', 'ContentType').objects.get(app_label=APP, model='session')
        answers = self.add('MetaDataGroupInstance', group=self.form, content_type=kind, object_id=self.session.pk, component=self.asked,
                           creation_source='COMPONENT')
        self.add('MetaDataValue', instance=answers, definition=self.hours, value='7.5')
        self.add('MetaDataValue', instance=answers, definition=self.drinks, value='["Tee"]')
        self.add('Recording', session=self.session, component=self.slot, slot_label='EEG Datei', recording_type='EEG',
                 file=self.file('recordings/eeg/Schlafstudie/S001.dat', b'0;1'))
        self.add('DocumentConfirmation', session=self.session, component_id=self.document.pk, component_name='Info',
                 document_name='info.pdf', confirmed_at=self.day)
        run = self.add('PresentationRun', session=self.session, playlist_name='Lieder', started_at=self.day, status='COMPLETED')
        self.add('TriggerEvent', run=run, sequence=1, kind='trigger', trigger_value='11', message='Start: Lied A',
                 status='confirmed', client_time=self.day + timedelta(seconds=1))
        pulse = self.apps.get_model(APP, 'Modality').objects.get(identifier='HR')
        stream = self.add('BiosignalStream', session=self.session, modality=pulse, unit='bpm', started_at=self.day)
        self.add('BiosignalSample', stream=stream, timestamp=self.day + timedelta(seconds=1), value=72.5)

    def test_a_database_with_data_comes_through_the_update(self):
        media = next(pk for pk, row in self.after['ComponentType'].items() if row['identifier'] == 'MEDIA')
        gallery = next(pk for pk, row in self.before['ComponentType'].items() if row['identifier'] == 'GALLERY')
        self.assertEqual(set(self.lost_or_changed()), {
            ('ComponentType', gallery, 'gone'), ('Component', self.gallery.pk, 'component_type_id'),
            ('MetaDataDefinition', self.hours.pk, 'description')})
        self.assertEqual(self.after['Component'][self.gallery.pk]['component_type_id'], media)
        self.assertEqual(self.after['MetaDataDefinition'][self.hours.pk]['description'], '')
        self.assertIn('PRESENTATION', {row['identifier'] for row in self.after['ComponentType'].values()})
        system = self.after['SystemSettings'][self.system.pk]
        self.assertEqual((system['trash_retention_days'], system['trash_counts_from']), (90, timezone.localdate()))

        client = login(ContentType.objects.get(app_label='auth', model='user').model_class().objects.get(username='anna'))
        self.assertEqual(client.get('/api/auth/me/').data['levels']['studies'], 'delete')
        url = f'/api/sessions/{self.session.pk}/'
        saved = client.get(f'{url}saved_metadata/', {'group': self.form.pk, 'component': self.asked.pk}).data
        self.assertEqual(saved, {self.hours.pk: '7.5', self.drinks.pk: '["Tee"]'})
        state = client.get('/api/sessions/status/', {'ids': self.session.pk}).data
        self.assertEqual((state[str(self.session.pk)]['state'], state[str(self.session.pk)]['documents_open']), ('complete', 0))
        page, = client.get(f'{url}blueprint/').json()['pages']
        self.assertEqual([(part['type'], part['repeat']) for part in page['components']],
                         [('METADATA_FORM', 0), ('MEDIA', 0), ('DOCUMENT', 0), ('RECORDING_UPLOAD', 0)])
        self.assertEqual([image['id'] for image in page['components'][1]['gallery']], self.pictures)

        report = client.get(f'{url}report/').json()
        self.assertEqual([(answer['question'], answer['answer']) for answer in report['metadata_groups'][0]['answers']],
                         [('Stunden', '7.5'), ('Koffein', '["Tee"]')])
        text = client.get('/api/export/sessions/', {'layout': 'wide'}).content.decode('utf-8-sig')
        row, = csv.DictReader(io.StringIO(text), delimiter=';')
        self.assertEqual({name: row[name] for name in list(row)[5:]}, {
            'subject': 'S001', 'gender': 'F', 'age_at_session': '', 'start': '2025-11-20 09:30', 'location': '', 'notes': 'müde',
            'device_setups': '0', 'recordings': '1', 'documents_confirmed': 'info.pdf (2025-11-20 09:30)', 'filled_at_home': '',
            'Vorlage – Schlaf - Stunden': '7,5', 'Vorlage – Schlaf - Koffein [Tee]': '1', 'Vorlage – Schlaf - Koffein [Kaffee]': '0'})

        again = client.post(f'{url}save_metadata/', {'group_id': self.form.pk, 'component_id': self.asked.pk, 'values': [
            {'definition_id': self.hours.pk, 'value': 8}, {'definition_id': self.drinks.pk, 'value': ['Kaffee']}]}, format='json')
        self.assertEqual((again.status_code, MetaDataGroupInstance.objects.count()), (200, 1), again.data)


class DoubledAnswersTests(UpgradeCase):
    start = '0009_kept_component_numbers'

    def fill(self):
        kind = self.apps.get_model('contenttypes', 'ContentType').objects.get_or_create(app_label=APP, model='session')[0]
        form = self.add('MetaDataGroup', name='Befinden')
        self.questions = [self.add('MetaDataDefinition', name=name) for name in ('Alter', 'Raucher', 'Stimmung')]

        def answers(*values, component=5, repeat=0, source='COMPONENT'):
            instance = self.add('MetaDataGroupInstance', group=form, content_type=kind, object_id=1, component_id=component,
                                repeat=repeat, creation_source=source)
            for question, value in zip(self.questions, values):
                if value:
                    self.add('MetaDataValue', instance=instance, definition=question, value=value)
            return instance.pk
        self.first, self.second = answers('20'), answers('20', 'ja')
        self.third, self.later = answers('99', '', 'gut'), answers('20', repeat=1)
        self.placeless = [answers('1', component=None), answers('2', component=None)]
        self.taken_over = answers('30', component=6, source='MANUAL')

    def answers_of(self, pk):
        names = {question.pk: question.name for question in self.questions}
        return {names[row['definition_id']]: row['value'] for row in self.after['MetaDataValue'].values() if row['instance_id'] == pk}

    def test_doubled_answers_are_merged_and_a_contradiction_stays_readable(self):
        self.assertEqual(set(self.after['MetaDataGroupInstance']), {self.first, self.third, self.later, *self.placeless, self.taken_over})
        self.assertEqual(self.answers_of(self.first), {'Alter': '20', 'Raucher': 'ja', 'Stimmung': 'gut'})
        self.assertEqual(self.answers_of(self.third), {'Alter': '99'})
        left = self.after['MetaDataGroupInstance'][self.third]
        self.assertEqual((left['component_id'], left['creation_source']), (None, 'MANUAL'))
        self.assertEqual([self.answers_of(pk) for pk in (self.later, *self.placeless)], [{'Alter': '20'}, {'Alter': '1'}, {'Alter': '2'}])

    def test_a_form_the_runner_had_taken_over_counts_as_its_questionnaire(self):
        form = self.after['MetaDataGroupInstance'][self.taken_over]
        self.assertEqual((form['creation_source'], self.answers_of(self.taken_over)), ('COMPONENT', {'Alter': '30'}))


class TooOldTests(TestCase):

    def test_a_database_from_before_version_1_is_refused_before_anything_is_written(self):
        with connection.cursor() as cursor:
            cursor.execute('CREATE TABLE old_profile (id integer)')
        asked = []

        def get_model(_app, name):
            asked.append(name)
            return SimpleNamespace(_meta=SimpleNamespace(db_table='old_profile'))
        seed = import_module('eeg_api.migrations.0002_standard_data').seed
        with self.assertRaisesMessage(RuntimeError, 'comes from a development version before 1.0'):
            seed(SimpleNamespace(get_model=get_model), SimpleNamespace(connection=connection))
        self.assertEqual(asked, ['UserProfile'])
