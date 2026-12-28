import io
import re
import zipfile
from datetime import timedelta

from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone

from eeg_api.models import (
    BiosignalSample, BiosignalStream, DeviceInstance, DeviceModel, EntityMetaDataRegistry, Event, EventDeviceModel,
    EventGroupPageGroupDevice, EventRole, EventStaffAssignment, EventSubjectAssignment, Invitation, MetaDataGroupCategory,
    MetaDataGroupInstance, Modality, PresentationRun, Recording, Role, Session, SubjectProfile, SubjectProfileInfo,
    TriggerEvent,
)
from eeg_api.services.forms.answer_values import upsert_metadata_values
from eeg_api.services.sessions.session_service import form_instance
from eeg_api.services.sessions.snapshots import build_session_snapshot
from eeg_api.services.signals.xdf_writer import demo_recording
from eeg_api.tests.api_routes import api_routes, send
from eeg_api.tests.fixture_files import csv_file
from eeg_api.tests.fixtures import PlanMixin, TempMediaMixin, login, make_user

READS = {'studies': 'view', 'metadata': 'view', 'reports': 'view', 'export': 'view', 'analyses': 'view', 'recording_addons': 'view'}
OWN = {**READS, 'sessions': 'delete', 'sessions.own': True, 'subjects': 'delete', 'subjects.own': True, 'biosignals': 'delete',
       'import': 'edit'}
OWN_WORDS = re.compile(r'eigen-|eigenkennung|(?<![\d.])(?:550055|660066)(?!\d)', re.I)
FOREIGN_WORDS = re.compile(r'fremd|(?<![\d.])(?:770077|880088)(?!\d)', re.I)
FOREIGN_SESSION = re.compile(r'fremd|(?<![\d.])770077(?!\d)', re.I)
ROWS = {'sessions': 'session', 'subjects': 'subject', 'subject-profile-infos': 'info', 'device-instances': 'device',
        'presentation-runs': 'run', 'biosignal-streams': 'stream', 'recordings': 'recording'}
SESSION_DATA = (
    '/api/sessions/', '/api/sessions/status/', '/api/subjects/', '/api/subject-profile-infos/', '/api/recordings/',
    '/api/device-instances/', '/api/presentation-runs/', '/api/biosignal-streams/', '/api/metadata-instances/',
    '/api/take-home/overview/?event={event}',
    '/api/export/sessions/?layout=wide', '/api/export/sessions/?layout=long', '/api/export/sessions/?layout=zip',
    '/api/export/sessions/?layout=zip&event={event}', '/api/export/sessions/?layout=bids',
    '/api/analysis/biosignals/?event={event}&stream_type=HeartRate',
    '/api/analysis/biosignals/?event={event}&stream_type=HeartRate&download=1',
    '/api/analysis/table/?event={event}', '/api/analysis/recordings/?event={event}',
)


def body_of(response):
    content = b''.join(response.streaming_content) if getattr(response, 'streaming', False) else response.content
    if content[:2] != b'PK':
        return content.decode('utf-8-sig', errors='replace')
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        return '\n'.join(f"{name}\n{archive.read(name).decode('utf-8', errors='replace')}" for name in archive.namelist())


class TwoPeopleFixture(TempMediaMixin, PlanMixin):

    def setUp(self):
        super().setUp()
        self.eva = make_user('eva', roles=[Role.objects.create(name='Nur Eigene', permissions=OWN)])
        self.otto = make_user('otto', ['experimenter'])
        self.note = self.question('Notiz', 'STRING')
        self.form_group = self.form('Bogen', self.note)
        self.extra = self.form('Zusatz', self.question('Bemerkung', 'STRING'))
        self.extra.category = MetaDataGroupCategory.objects.create(name='Extra')
        self.extra.save()
        for model in (Session, SubjectProfile):
            EntityMetaDataRegistry.objects.create(target_table=ContentType.objects.get_for_model(model),
                                                  allowed_category=self.extra.category)
        self.block = self.component('METADATA_FORM', 'Bogen', {'metadata_group_id': self.form_group.id})
        self.page('Seite', self.block)
        self.device = DeviceModel.objects.create(name='Haube')
        self.planned = self.plan_device(self.phase_a_intro)
        self.own = self.person('eigen', self.eva, 550055, 660066)
        self.foreign = self.person('fremd', self.otto, 770077, 880088, self.foreign_phase())

    def foreign_phase(self):
        return self.phase_a_intro

    def plan_device(self, phase):
        pool = EventDeviceModel.objects.create(event=phase.event, device_model=self.device)
        return EventGroupPageGroupDevice.objects.create(phase=phase, device_from_pool=pool)

    def person(self, word, user, session_id, subject_id, phase=None):
        now, phase = timezone.now(), phase or self.phase_a_intro
        subject = SubjectProfile.objects.create(id=subject_id, identifier=f'{word}-kennung', created_by=user)
        EventSubjectAssignment.objects.create(event=phase.event, subject=subject, group=phase.event_group)
        session = Session.objects.create(id=session_id, subject=subject, phase=phase, start_datetime=now, created_by=user,
                                         notes=f'{word}-notiz')
        session.snapshot = build_session_snapshot(session)
        session.save()
        answers = form_instance(session, self.form_group, self.block.id, create=True)
        upsert_metadata_values(answers, [{'definition': self.note.id, 'value': f'{word}-antwort'}])
        forms = [answers]
        for owner in (session, subject):
            extra = MetaDataGroupInstance.objects.create(group=self.extra, content_type=ContentType.objects.get_for_model(owner),
                                                         object_id=owner.pk, creation_source='MANUAL')
            upsert_metadata_values(extra, [{'definition': self.extra.definitions.get().id, 'value': f'{word}-zusatz'}])
            forms.append(extra)
        info = SubjectProfileInfo.objects.create(subject=subject, title=f'{word}-info', description='x')
        device = DeviceInstance.objects.create(session=session, device_model=self.device, phase_config=phase.device_configs.get(),
                                               final_channels={f'{word}-kanal': 'BAD'})
        run = PresentationRun.objects.create(session=session, playlist_name=f'{word}-liste', started_at=now)
        TriggerEvent.objects.create(run=run, sequence=1, kind='trigger', trigger_value='1', message=f'{word}-marker', client_time=now)
        stream = BiosignalStream.objects.create(session=session, modality=Modality.objects.first(), source=f'{word}-uhr', started_at=now)
        BiosignalSample.objects.bulk_create([BiosignalSample(stream=stream, timestamp=now + timedelta(seconds=n), value=70 + n)
                                             for n in range(3)])
        upload = SimpleUploadedFile(f'{word}-messung.xdf', demo_recording(seconds=6))
        made = self.client.post('/api/recordings/', {'session': session.id, 'recording_type': 'LSL', 'file': upload}, format='multipart')
        self.assertEqual(made.status_code, 201, made.data)
        return {'session': session, 'subject': subject, 'forms': forms, 'info': info, 'device': device, 'run': run, 'stream': stream,
                'recording': Recording.objects.get(pk=made.data['id'])}

    def rows(self, *basenames):
        for route in api_routes():
            if route.basename in basenames and 'pk' in route.params:
                for method in route.methods:
                    own, foreign = (route.url(pk=person[ROWS[route.basename]].pk) for person in (self.own, self.foreign))
                    yield method, own, foreign


class RecordingFileTests(TwoPeopleFixture, TestCase):

    def setUp(self):
        super().setUp()
        self.file = self.foreign['recording'].file.name
        self.addresses = [f'/media/{prefix}{self.file}' for prefix in ('', '/', './', 'x/../', 'assets/../', 'assets/%2e%2e/')]
        self.addresses += [f'/media/{self.file}'.replace('recordings/', other) for other in (
            'recordings//', 'recordings/./', 'Recordings/', 'recordings./', 'recordings%20/', 'RECORD~1/', 'recordings%5C')]

    def codes(self, *people):
        return {(person.username, address): login(person).get(address).status_code for person in people for address in self.addresses}

    def test_no_spelling_of_the_address_opens_a_recording_without_the_right(self):
        pictures = make_user('ina', roles=[Role.objects.create(name='Stimuli', permissions={'stimuli': 'view'})])
        self.assertEqual(set(self.codes(pictures, self.eva).values()), {403})
        allowed = login(self.eva).get(self.own['recording'].file.url), login(self.otto).get(self.addresses[0])
        self.assertEqual([(answer.status_code, answer['Cache-Control']) for answer in allowed], [(200, 'private')] * 2)
        self.assertTrue(all(b''.join(answer.streaming_content) for answer in allowed))

    def test_nobody_opens_the_trash_or_a_folder_above(self):
        self.addresses = ['/media/_trash/x.csv', '/media/_TRASH/x.csv', '/media/x/../_trash/x.csv', '/media/../db.sqlite3']
        chief = make_user('chef', ['admin'])
        self.assertEqual(set(self.codes(chief, self.otto).values()), {403})


class OwnEntriesTests(TwoPeopleFixture, TestCase):

    def setUp(self):
        super().setUp()
        self.limited = login(self.eva)

    def test_every_address_with_session_data_shows_only_the_own_rows(self):
        self.assertEqual(self.limited.get('/api/auth/me/').data['own'], ['sessions', 'subjects'])
        for template in SESSION_DATA:
            url = template.format(event=self.event.id)
            with self.subTest(url):
                answer = self.limited.get(url)
                text = body_of(answer)
                self.assertEqual(answer.status_code, 200, text[:300])
                self.assertRegex(text, OWN_WORDS)
                self.assertNotRegex(text, FOREIGN_WORDS)
                self.assertRegex(body_of(self.client.get(url)), FOREIGN_WORDS)

    def test_no_list_of_the_app_names_a_foreign_session(self):
        found = [route.path for route in api_routes() if 'get' in route.methods and not route.params
                 and FOREIGN_SESSION.search(body_of(self.limited.get(route.path)))]
        self.assertEqual(found, [])

    def test_counts_and_statistics_leave_out_foreign_sessions(self):
        preview = self.limited.get('/api/export/sessions/?layout=zip&preview=1').data
        keys = ('sessions', 'subjects', 'device_setups', 'files', 'biosignal_samples')
        self.assertEqual([preview[key] for key in keys], [1, 1, 1, 1, 3])
        study = self.limited.get(f'/api/analysis/study/?event={self.event.id}').data
        cells = [cell for group in study['progress']['groups'] for row in group['subjects'] for cell in row['cells']]
        self.assertEqual({cell['session_id'] for cell in cells if 'session_id' in cell}, {self.own['session'].id})
        answered = {entry['question']: entry['total']['n'] for entry in study['questions']['questions']}
        self.assertEqual(answered, {'Notiz': 1, 'Bemerkung': 1})
        self.assertEqual(self.limited.get(f"/api/export/sessions/?preview=1&subject={self.foreign['subject'].id}").data['sessions'], 0)

    def test_a_foreign_row_cannot_be_opened_or_changed_by_its_number(self):
        for method, own, foreign in self.rows(*ROWS):
            with self.subTest(f'{method} {foreign}'):
                self.assertIn(send(self.limited, method, foreign).status_code, (403, 404))
                if method == 'get':
                    self.assertNotIn(self.limited.get(own).status_code, (403, 404))
        for own, foreign in zip(self.own['forms'], self.foreign['forms']):
            self.assertEqual([self.limited.get(f'/api/metadata-instances/{form.id}/').status_code for form in (own, foreign)], [200, 404])
        for kind, number in (('b{}', 'stream'), ('x{}-1', 'recording')):
            codes = [self.limited.get(f'/api/analysis/recordings/{kind.format(person[number].id)}/').status_code
                     for person in (self.own, self.foreign)]
            self.assertEqual(codes, [200, 404], number)
        self.assertEqual([self.limited.get(person['recording'].file.url).status_code for person in (self.own, self.foreign)], [200, 403])

    def test_nothing_is_added_to_or_moved_into_a_foreign_session(self):
        kinds = {model: ContentType.objects.get_for_model(model).id for model in (Session, SubjectProfile)}
        question = self.extra.definitions.get().id
        session, subject = self.foreign['session'].id, self.foreign['subject'].id
        models = (PresentationRun, BiosignalStream, Recording, DeviceInstance, SubjectProfileInfo, MetaDataGroupInstance)
        before = [model.objects.count() for model in models]
        upload = SimpleUploadedFile('neu.csv', b'a,b\n1,2\n')
        self.assertEqual(self.limited.post('/api/recordings/', {'session': session, 'recording_type': 'EEG', 'file': upload},
                                           format='multipart').status_code, 403)
        for url, body in (
                ('/api/presentation-runs/', {'session': session}),
                ('/api/biosignal-streams/', {'session': session, 'modality': Modality.objects.first().id}),
                ('/api/device-instances/', {'session': session, 'phase_config': self.planned.id}),
                ('/api/subject-profile-infos/', {'subject': subject, 'title': 'neu', 'description': 'neu'}),
                *(('/api/metadata-instances/save-manual-instance/', {
                    'group': self.extra.id, 'content_type': kinds[model], 'object_id': number,
                    'values': [{'definition': question, 'value': 'neu'}]})
                    for model, number in ((Session, session), (SubjectProfile, subject)))):
            with self.subTest(url):
                self.assertEqual(self.limited.post(url, body, format='json').status_code, 403)
        for path in ('recordings', 'device-instances', 'presentation-runs', 'biosignal-streams'):
            with self.subTest(path):
                row = self.own[ROWS[path]]
                self.assertEqual(self.limited.patch(f'/api/{path}/{row.id}/', {'session': session}, format='json').status_code, 403)
                row.refresh_from_db()
                self.assertEqual(row.session_id, self.own['session'].id)
        self.assertEqual([model.objects.count() for model in models], before)

    def test_seeing_everything_does_not_mean_changing_everything(self):
        roles = [Role.objects.create(name='Alles lesen', permissions={'sessions': 'view', 'subjects': 'view'}),
                 Role.objects.create(name='Eigene ändern', permissions={'sessions': 'edit', 'sessions.own': True, 'subjects': 'edit',
                                                                       'subjects.own': True})]
        ida = make_user('ida', roles=roles)
        client = login(ida)
        for person in (self.own, self.foreign):
            person['session'].created_by = person['subject'].created_by = ida if person is self.own else self.otto
            person['session'].save()
            person['subject'].save()
        codes = {}
        for person in (self.own, self.foreign):
            session, form = person['session'].id, person['forms'][1].id
            self.assertEqual(client.get(f'/api/sessions/{session}/').status_code, 200)
            codes[person is self.own] = [client.patch(url, body, format='json').status_code for url, body in (
                (f'/api/sessions/{session}/', {'notes': 'neu'}), (f"/api/subjects/{person['subject'].id}/", {'gender': 'O'}),
                (f"/api/recordings/{person['recording'].id}/", {'description': 'neu'}))] + [
                    client.put(f'/api/metadata-instances/{form}/update-manual-instance/', {
                        'values': [{'definition': self.extra.definitions.get().id, 'value': 'neu'}]}, format='json').status_code,
                    client.post(f'/api/sessions/{session}/reset/', {}, format='json').status_code]
        self.assertEqual(codes, {True: [200] * 5, False: [403] * 5})
        self.foreign['session'].refresh_from_db()
        self.assertEqual((self.foreign['session'].notes, self.foreign['forms'][0].values.get().value), ('fremd-notiz', 'fremd-antwort'))

    def test_who_sees_only_own_entries_gives_no_role_without_this_limit(self):
        keeper_role = Role.objects.create(name='Rollenpflege', permissions={'sessions': 'edit', 'sessions.own': True, 'roles': 'edit',
                                                                            'users': 'edit'})
        client = login(make_user('ria', roles=[keeper_role]))
        limited = {'sessions': 'edit', 'sessions.own': True}
        made = client.post('/api/roles/', {'name': 'Gleich', 'permissions': limited}, format='json')
        self.assertEqual(made.status_code, 201, made.data)
        for permissions in ({'sessions': 'edit'}, {'sessions': 'view'}):
            self.assertEqual(client.post('/api/roles/', {'name': 'Mehr', 'permissions': permissions}, format='json').status_code, 403)
            self.assertEqual(client.patch(f"/api/roles/{made.data['id']}/", {'permissions': permissions}, format='json').status_code, 403)
        free = Role.objects.create(name='Ohne Grenze', permissions={'sessions': 'view'})
        helper = make_user('nele')
        given = [client.patch(f'/api/users/{helper.id}/', {'roles': [role]}, format='json').status_code
                 for role in (free.id, made.data['id'])]
        self.assertEqual(given, [403, 200])
        self.assertEqual(Role.objects.get(pk=made.data['id']).permissions, limited)


class PracticeExportTests(TempMediaMixin, PlanMixin, TestCase):

    def practice(self, name):
        user = make_user(name, ['study_lead'])
        client = login(user)
        event = client.post('/api/tutorial/practice/').data['practice']['event']['id']
        return client, event

    def subjects(self, client, **params):
        text = client.get('/api/export/sessions/', {'layout': 'wide', **params}).content.decode('utf-8-sig')
        header, *lines = [line.split(';') for line in text.splitlines()]
        return [line[header.index('subject')] for line in lines]

    def test_practice_sessions_are_exported_only_when_chosen_by_their_owner(self):
        self.launch(self.group_a, self.intro)
        (anna, own), (_bert, foreign) = self.practice('anna'), self.practice('bert')
        self.assertEqual(self.subjects(anna), ['S001'])
        self.assertEqual(self.subjects(self.client), ['S001'])
        self.assertEqual(self.subjects(anna, event=own), ['UEB-anna-2'])
        self.assertEqual(self.subjects(anna, event=foreign), [])
        self.assertEqual(self.subjects(anna, event=f'{self.event.id},{own},{foreign}'), ['UEB-anna-2', 'S001'])
        self.assertEqual(anna.get('/api/analysis/table/', {'event': foreign}).data['rows'], [])


class ForeignRowsForLimitedPeopleTests(TwoPeopleFixture, TestCase):

    def setUp(self):
        super().setUp()
        self.limited = login(self.eva)

    def imported(self, kind, text, **options):
        answer = self.limited.post(f'/api/import/{kind}/', {'file': csv_file(text), 'dry_run': '0', 'mode': 'overwrite', **options},
                                   format='multipart')
        self.assertEqual(answer.status_code, 200, answer.data)
        return answer.data['rows'][0]['status']

    def test_an_import_does_not_change_the_answers_of_a_foreign_session(self):
        state = self.imported('answers', f"session_id;notes;Bogen - Notiz\n{self.foreign['session'].id};neu;neu\n")
        self.assertEqual((state, self.foreign['forms'][0].values.get().value), ('error', 'fremd-antwort'))

    def test_an_import_does_not_change_the_extra_form_of_a_foreign_session(self):
        state = self.imported('session-forms', f"session_id;Bemerkung\n{self.foreign['session'].id};neu\n", group_id=str(self.extra.id))
        self.assertEqual((state, self.foreign['forms'][1].values.get().value), ('error', 'fremd-zusatz'))

    def test_an_import_does_not_change_a_foreign_subject(self):
        state = self.imported('subjects', 'identifier;gender\nfremd-kennung;m\n')
        self.foreign['subject'].refresh_from_db()
        self.assertEqual((state, self.foreign['subject'].gender), ('error', None))

    def test_an_import_does_not_change_the_form_of_a_foreign_subject(self):
        state = self.imported('table-forms', 'identifier;Bemerkung\nfremd-kennung;neu\n', model='subjectprofile',
                              group_id=str(self.extra.id))
        self.assertEqual((state, self.foreign['forms'][2].values.get().value), ('error', 'fremd-zusatz'))

    def assert_hidden(self, *urls):
        for url in urls:
            with self.subTest(url):
                self.assertNotRegex(body_of(self.limited.get(url)), FOREIGN_WORDS)

    def test_the_table_of_subject_forms_leaves_out_foreign_subjects(self):
        self.assert_hidden('/api/metadata/table-forms/?model=subjectprofile')

    def test_the_progress_of_a_study_leaves_out_foreign_subjects(self):
        self.assert_hidden(f'/api/analysis/study/?event={self.event.id}', f'/api/analysis/study/?event={self.event.id}&download=progress')

    def test_import_templates_leave_out_foreign_rows(self):
        self.assert_hidden(f'/api/import/answers/template/?event={self.event.id}',
                           f'/api/import/session-forms/template/?event={self.event.id}&group_id={self.extra.id}',
                           f'/api/import/table-forms/template/?model=subjectprofile&group_id={self.extra.id}')

    def test_the_delete_preview_names_no_foreign_rows(self):
        self.assert_hidden(f'/api/device-models/{self.device.id}/delete-preview/', f'/api/page-groups/{self.intro.id}/delete-preview/')

    def test_no_file_for_home_for_a_foreign_session(self):
        answer = self.limited.post('/api/take-home/files/', {'items': [
            {'subject': self.foreign['subject'].id, 'phase': self.phase_a_intro.id}]}, format='json')
        self.foreign['session'].refresh_from_db()
        self.assertEqual((answer.status_code, self.foreign['session'].take_home), (403, {}))

    def test_a_foreign_session_of_ones_own_subject_stays_closed_too(self):
        SubjectProfile.objects.filter(pk=self.foreign['subject'].pk).update(created_by=self.eva)
        items = {'items': [{'subject': self.foreign['subject'].id, 'phase': self.phase_a_intro.id}]}
        with override_settings(EEG_LAN_ADDRESSES=['192.168.10.5']):
            answers = [self.limited.post(f'/api/take-home/{kind}/', items, format='json') for kind in ('files', 'links')]
        self.foreign['session'].refresh_from_db()
        self.assertEqual([answer.status_code for answer in answers], [403, 403])
        self.assertEqual((self.foreign['session'].take_home, Invitation.objects.count()), ({}, 0))

    def test_no_session_is_started_for_a_foreign_subject(self):
        subject = SubjectProfile.objects.create(identifier='fremd-neu', created_by=self.otto)
        EventSubjectAssignment.objects.create(event=self.event, subject=subject, group=self.group_a)
        pair = {'subject': subject.id, 'phase': self.phase_a_intro.id}
        answers = [self.limited.post('/api/sessions/', pair, format='json'),
                   self.limited.post('/api/take-home/files/', {'items': [pair]}, format='json')]
        self.assertEqual([answer.status_code for answer in answers], [403, 403])
        table = csv_file(f'subject;page_group;{self.note.name}\nfremd-neu;{self.intro.name};x\n')
        row = self.limited.post('/api/import/answers/', {
            'file': table, 'event': self.event.id, 'create_sessions': '1', 'dry_run': '0'}, format='multipart').data['rows'][0]
        self.assertEqual((row['status'], [error['code'] for error in row['errors']]), ('error', ['no_right_row']))
        self.assertFalse(Session.objects.filter(subject=subject).exists())

    def test_a_foreign_subject_is_not_pulled_into_a_study_of_ones_own(self):
        study, url = Event.objects.create(name='Eigene Studie'), '/api/event-management/subject-assignments/'
        role = EventRole.objects.create(event=study, name='Leitung', permissions={'studies': 'delete', 'sessions': 'delete'})
        EventStaffAssignment.objects.create(user=self.eva, role=role)
        own, foreign = ({'event': study.id, 'subject': person['subject'].id} for person in (self.own, self.foreign))
        added = [self.limited.post(url, pair, format='json') for pair in (own, foreign)]
        self.assertEqual([answer.status_code for answer in added], [201, 403])
        self.assertEqual(self.limited.patch(f"{url}{added[0].data['id']}/", foreign, format='json').status_code, 403)
        self.assertEqual([row['identifier'] for row in self.limited.get('/api/subjects/').data], ['eigen-kennung'])

    def test_a_study_role_of_ones_own_does_not_lift_the_limit(self):
        rights = {**OWN, 'studies': 'edit'}
        client = login(make_user('ada', roles=[Role.objects.create(name='Eigene und Team', permissions=rights)]))
        self.assertEqual(client.get('/api/sessions/').data, [])
        role = client.post('/api/event-management/roles/', {'event': self.event.id, 'name': 'Alles', 'permissions': {'sessions': 'edit'}},
                           format='json')
        me = client.get('/api/auth/me/').data['id']
        client.post('/api/event-management/staff-assignments/', {'user': me, 'role': role.data.get('id')}, format='json')
        self.assertEqual([row['subject_identifier'] for row in client.get('/api/sessions/').data], [])
        self.assertFalse(EventStaffAssignment.objects.exists())
