import io
import json
import os
import shutil
import tempfile
from datetime import date, timedelta

from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from eeg_api.models import (
    Component, ComponentType, EntityMetaDataRegistry, Event, EventGroupPageGroup, EventSubjectAssignment,
    MetaDataDefinition, MetaDataGroup, MetaDataGroupCategory, MetaDataGroupDefinition, MetaDataGroupInstance, Page,
    PageComponent, PageGroupPage, Session, SubjectProfile,
)
from eeg_api.services.forms.answer_values import upsert_metadata_values
from eeg_api.services.sessions.snapshots import build_session_snapshot
from eeg_api.tests.api_routes import api_routes, send
from eeg_api.tests.fixture_files import csv_file, file_data
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin, logged_in_client


class ImportFixture(TempMediaMixin, StudyFixtureMixin):

    def setUp(self):
        super().setUp()
        form_type, _ = ComponentType.objects.get_or_create(identifier='METADATA_FORM', defaults={'name': 'Form'})
        self.age = MetaDataDefinition.objects.create(name='Alter', expected_data_type='INTEGER')
        self.smoker = MetaDataDefinition.objects.create(name='Raucher', expected_data_type='BOOLEAN')
        self.mood = MetaDataDefinition.objects.create(name='Stimmung', expected_data_type='CHOICE',
                                                      choices=['gut', 'mittel', 'schlecht'])
        self.colors = MetaDataDefinition.objects.create(name='Farben', expected_data_type='RANKING',
                                                        choices=['Rot', 'Blau', 'Gruen'])
        self.form = MetaDataGroup.objects.create(name='Fragebogen')
        for order, definition in enumerate((self.age, self.smoker, self.mood, self.colors), start=1):
            MetaDataGroupDefinition.objects.create(group=self.form, definition=definition, order=order,
                                                   is_required=False)
        self.component = Component.objects.create(name='Q', component_type=form_type,
                                                  parameter={'metadata_group_id': self.form.id})
        page = Page.objects.create(name='Fragen', scope='ALL')
        PageComponent.objects.create(page=page, component=self.component, order=1)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=1)
        response = self.launch(self.group_a, self.intro)
        self.assertEqual(response.status_code, 201, response.data)
        self.session = Session.objects.get(pk=response.data['id'])

    def post(self, kind, text, client=None, **options):
        data = {'file': csv_file(text), **{k: str(v) for k, v in options.items()}}
        return (client or self.client).post(f'/api/import/{kind}/', data, format='multipart')

    def answers(self, session=None):
        session_ct = ContentType.objects.get_for_model(Session)
        instance = MetaDataGroupInstance.objects.filter(content_type=session_ct, object_id=(session or self.session).id,
                                                        group=self.form).first()
        return {v.definition.name: v.value for v in instance.values.select_related('definition')} if instance else {}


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


class TakeHomeFixture(StudyFixtureMixin):

    def setUp(self):
        super().setUp()
        form_type, _ = ComponentType.objects.get_or_create(identifier='METADATA_FORM', defaults={'name': 'Form'})
        text_type, _ = ComponentType.objects.get_or_create(identifier='TEXT_BLOCK', defaults={'name': 'Text'})
        setup_type, _ = ComponentType.objects.get_or_create(identifier='DEVICE_SETUP', defaults={'name': 'Devices'})
        Type = MetaDataDefinition.DataType
        self.age = MetaDataDefinition.objects.create(name='Alter', expected_data_type=Type.INTEGER,
                                                     min_value=18, max_value=99)
        self.mood = MetaDataDefinition.objects.create(name='Stimmung', expected_data_type=Type.SCALE,
                                                      min_value=1, max_value=7, scale_min_label='schlecht',
                                                      scale_max_label='gut')
        self.sport = MetaDataDefinition.objects.create(name='Sport', expected_data_type=Type.MULTI_CHOICE,
                                                       choices=['Laufen', 'Rad', 'Schwimmen'])
        self.note = MetaDataDefinition.objects.create(name='Anmerkung', expected_data_type=Type.STRING)
        self.form = MetaDataGroup.objects.create(name='Vorabfragebogen', description='Bitte ehrlich antworten.')
        for order, (definition, required) in enumerate(((self.age, True), (self.mood, True), (self.sport, False),
                                                        (self.note, False)), start=1):
            MetaDataGroupDefinition.objects.create(group=self.form, definition=definition, order=order,
                                                   is_required=required)
        self.secret = MetaDataDefinition.objects.create(name='Einschätzung der Versuchsleitung',
                                                        expected_data_type=Type.STRING)
        team_form = MetaDataGroup.objects.create(name='Protokoll')
        MetaDataGroupDefinition.objects.create(group=team_form, definition=self.secret, order=1)

        self.text = Component.objects.create(name='Begrüßung', component_type=text_type, parameter={
            'text': '<h2>Hallo</h2><p>Danke fürs <strong>Mitmachen</strong>.</p>'})
        self.questions = Component.objects.create(name='Fragen', component_type=form_type,
                                                  parameter={'metadata_group_id': self.form.id})
        self.cap = Component.objects.create(name='EEG-Haube', component_type=setup_type, parameter={})
        self.team = Component.objects.create(name='Protokoll', component_type=form_type,
                                             parameter={'metadata_group_id': team_form.id})
        home = Page.objects.create(name='Vorab', scope='ALL')
        lab = Page.objects.create(name='Im Labor', scope='ALL')
        team = Page.objects.create(name='Nur Team', scope='ADMIN')
        for order, component in enumerate((self.text, self.questions), start=1):
            PageComponent.objects.create(page=home, component=component, order=order)
        PageComponent.objects.create(page=lab, component=self.cap, order=1)
        PageComponent.objects.create(page=team, component=self.team, order=1)
        for order, page in enumerate((home, lab, team), start=1):
            PageGroupPage.objects.create(page_group=self.intro, page=page, order=order)
        self.subject.first_name, self.subject.last_name = 'Erika', 'Mustermann'
        self.subject.save()

    def make(self, client=None, subject=None, phase=None, **extra):
        items = [{'subject': (subject or self.subject).id, 'phase': (phase or self.phase_a_intro).id}]
        return (client or self.client).post('/api/take-home/files/', {'items': items, **extra}, format='json')

    def made(self, **extra):
        response = self.make(**extra)
        self.assertEqual(response.status_code, 200, response.content[:300])
        session = Session.objects.get(subject=self.subject, phase=self.phase_a_intro)
        return session, file_data(response.content.decode('utf-8'))

    def answer(self, data, **answers):
        ids = {'Alter': self.age.id, 'Stimmung': self.mood.id, 'Sport': self.sport.id, 'Anmerkung': self.note.id}
        values = {'Alter': '31', 'Stimmung': 5, 'Sport': ['Rad'], 'Anmerkung': '', **answers}
        return {'format': 'eeg-framework-antwort', 'version': 1, 'session': data['session'], 'key': data['key'],
                'identifier': data['identifier'], 'study': data['study'], 'appointment': data['appointment'],
                'filled_at': '2026-11-17T09:30:00.000Z', 'language': 'de',
                'answers': {str(self.questions.id): {str(ids[name]): value for name, value in values.items()}}}

    def read(self, *answers, client=None, text=None, **options):
        body = {key: str(value) for key, value in options.items()}
        if answers:
            body['files'] = [SimpleUploadedFile(f'Antwort_{index}.json', json.dumps(answer).encode('utf-8'))
                             if isinstance(answer, dict) else SimpleUploadedFile(f'Datei_{index}', answer)
                             for index, answer in enumerate(answers, start=1)]
        if text is not None:
            body['text'] = text
        return (client or self.client).post('/api/take-home/answers/', body, format='multipart')

    def stored(self, session):
        session_ct = ContentType.objects.get_for_model(Session)
        instance = MetaDataGroupInstance.objects.filter(content_type=session_ct, object_id=session.id,
                                                        group=self.form).first()
        return {v.definition.name: v.value for v in instance.values.select_related('definition')} if instance else {}


SECRET_FIRSTNAME = 'Vornamegeheim'
SECRET_LASTNAME = 'Nachnamegeheim'
SECRET_BIRTHDAY = date(1901, 2, 3)
EXTRA_READS = [
    '/api/export/sessions/?layout=wide',
    '/api/export/sessions/?layout=long',
    '/api/export/sessions/?layout=wide&preview=1',
    '/api/export/sessions/?layout=zip&preview=1',
    '/api/export/sessions/?layout=bids&preview=1',
    '/api/export/sessions/?layout=long&delimiter=comma&event={event}',
    '/api/analysis/study/?event={event}',
    '/api/analysis/biosignals/?event={event}',
    '/api/import/subjects/template/',
    '/api/import/answers/template/?event={event}',
    '/api/metadata/table-forms/?model=stimulus',
    '/api/metadata/table-forms/?model=subjectprofile',
    '/api/sessions/?event={event}',
    '/api/event-management/subject-assignments/?event={event}',
    '/api/take-home/overview/?event={event}',
]


def first_id(response):
    data = getattr(response, 'data', None)
    if isinstance(data, dict):
        data = data.get('results')
    if isinstance(data, list) and data and isinstance(data[0], dict) and 'id' in data[0]:
        return data[0]['id']
    return None


class DemoDataCase(TestCase):

    @classmethod
    def setUpClass(cls):
        cls.media_root = tempfile.mkdtemp(prefix='eeg_smoke_media_')
        cls.work_root = tempfile.mkdtemp(prefix='eeg_smoke_work_')
        cls._settings = override_settings(
            MEDIA_ROOT=cls.media_root,
            ANALYSIS_CACHE_DIR=os.path.join(cls.work_root, 'cache'),
            EEG_LSL_INCOMING_DIR=os.path.join(cls.work_root, 'lsl'),
            EEG_BACKUP_DIR=os.path.join(cls.work_root, 'backups'),
            EMAIL_FILE_PATH=os.path.join(cls.work_root, 'outbox'),
        )
        cls._settings.enable()
        try:
            super().setUpClass()
            cls.routes = api_routes()
        except Exception:
            cls._settings.disable()
            shutil.rmtree(cls.media_root, ignore_errors=True)
            shutil.rmtree(cls.work_root, ignore_errors=True)
            raise

    @classmethod
    def tearDownClass(cls):
        try:
            super().tearDownClass()
        finally:
            cls._settings.disable()
            shutil.rmtree(cls.media_root, ignore_errors=True)
            shutil.rmtree(cls.work_root, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        out = io.StringIO()
        try:
            call_command('demo_data', stdout=out, stderr=out)
        except Exception as exc:
            raise AssertionError('The demo data (scripts\\demo_data.bat / manage.py demo_data) can no longer be created: '
                                 f'{type(exc).__name__}: {exc}\n{out.getvalue()[-2000:]}') from exc
        cls.event = Event.objects.get(name='Emotionsstudie 2026')
        phase = EventGroupPageGroup.objects.filter(event_group__event=cls.event).order_by('event_group__name', 'order').first()
        secret = SubjectProfile.objects.create(identifier='P-SAFE', firstname=SECRET_FIRSTNAME,
                                               lastname=SECRET_LASTNAME, birthday=SECRET_BIRTHDAY, gender='F')
        EventSubjectAssignment.objects.create(event=cls.event, subject=secret, group=phase.event_group)
        session = Session.objects.create(subject=secret, phase=phase, start_datetime=timezone.now() - timedelta(days=1))
        session.snapshot = build_session_snapshot(session)
        session.save(update_fields=['snapshot'])

    def reads(self):
        client = logged_in_client()
        first = {}
        reads = []
        for route in self.routes:
            if 'get' not in route.methods or route.detail:
                continue
            reads.append((route.label('get'), route.path))
            if route.basename and route.basename not in first:
                try:
                    first[route.basename] = first_id(send(client, 'get', route.path))
                except Exception:
                    first[route.basename] = None
        for route in self.routes:
            if 'get' in route.methods and route.detail and first.get(route.basename) is not None:
                reads.append((route.label('get'), route.url(pk=first[route.basename])))
        reads += [(f'GET {path}', path.format(event=self.event.id)) for path in EXTRA_READS]
        return reads
