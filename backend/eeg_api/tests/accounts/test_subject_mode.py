import json

from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from eeg_api.models import (
    DeviceInstance, EventSubjectAssignment, MetaDataGroupInstance, Recording, Session, SubjectProfile,
)
from eeg_api.tests.accounts.test_own_entries import FOREIGN_WORDS, ROWS, TwoPeopleFixture, body_of
from eeg_api.tests.api_routes import api_routes, error_code, send
from eeg_api.tests.fixtures import PlanMixin, TempMediaMixin, login, make_user


class SubjectModeRowsTests(TwoPeopleFixture, TestCase):

    def setUp(self):
        super().setUp()
        self.settings = MetaDataGroupInstance.objects.create(
            group=self.extra, content_type=ContentType.objects.get_for_model(self.planned), object_id=self.planned.id)
        self.tablet = login(make_user('nina', ['experimenter']))
        self.assertRegex(body_of(self.tablet.get('/api/sessions/')), FOREIGN_WORDS)
        started = self.tablet.post('/api/auth/kiosk/start/', {'session': self.own['session'].id}, format='json')
        self.assertEqual(started.status_code, 200, started.data)

    def test_no_list_of_the_app_names_another_session(self):
        found = [route.path for route in api_routes() if 'get' in route.methods and not route.params
                 and FOREIGN_WORDS.search(body_of(self.tablet.get(route.path)))]
        self.assertEqual(found, [])
        kind = ContentType.objects.get_for_model(Session).id
        body = {'content_type': kind, 'object_ids': [self.foreign['session'].id]}
        for method, url in (('post', 'search/'), ('post', 'bulk-check/'), ('post', 'required-status/'),
                            ('get', f'used-ids/?content_type={kind}'), ('get', f'has-any/?content_type={kind}')):
            answer = send(self.tablet, method, f'/api/metadata-instances/{url}', body)
            self.assertEqual((answer.status_code, error_code(answer)), (403, 'KIOSK_ACTIVE'), url)

    def test_a_row_of_another_session_stays_closed_for_every_action(self):
        for method, _own, foreign in self.rows(*ROWS):
            with self.subTest(f'{method} {foreign}'):
                answer = send(self.tablet, method, foreign, {'session': self.own['session'].id})
                self.assertEqual((answer.status_code, error_code(answer)), (403, 'KIOSK_ACTIVE'))
        self.foreign['recording'].refresh_from_db()
        self.assertEqual(self.foreign['recording'].session_id, self.foreign['session'].id)

    def test_answers_open_one_by_one_and_only_those_of_this_session(self):
        codes = {name: [self.tablet.get(f'/api/metadata-instances/{form.id}/').status_code for form in person['forms']]
                 for name, person in (('own', self.own), ('foreign', self.foreign))}
        self.assertEqual(codes, {'own': [200, 200, 403], 'foreign': [403, 403, 403]})
        self.assertEqual(self.tablet.get(f'/api/metadata-instances/{self.settings.id}/').status_code, 200)

    def test_new_files_and_device_setups_go_only_into_this_session(self):
        for person, expected, rows in ((self.foreign, 403, 2), (self.own, 201, 3)):
            session = person['session'].id
            file = SimpleUploadedFile('neu.csv', b'a,b\n1,2\n')
            device = self.tablet.post('/api/device-instances/', {'session': session, 'phase_config': self.planned.id}, format='json')
            recording = self.tablet.post('/api/recordings/', {'session': session, 'recording_type': 'EEG', 'file': file},
                                         format='multipart')
            self.assertEqual((device.status_code, recording.status_code), (expected, expected), device.data)
            self.assertEqual((DeviceInstance.objects.count(), Recording.objects.count()), (rows, rows))

    def test_the_upload_page_knows_the_file_it_already_has(self):
        own, foreign = (person['session'].id for person in (self.own, self.foreign))
        listed = self.tablet.get('/api/recordings/', {'session': own})
        self.assertEqual([entry['session'] for entry in listed.data], [own])
        for query in ({}, {'session': foreign}, {'session': [own, foreign]}):
            self.assertEqual(self.tablet.get('/api/recordings/', query).status_code, 403, query)

    def test_the_runner_of_this_session_keeps_working(self):
        url = f"/api/sessions/{self.own['session'].id}/"
        pages = self.tablet.get(f'{url}blueprint/').data['pages']
        self.assertEqual([page['name'] for page in pages], ['Seite'])
        saved = self.tablet.post(f'{url}save_metadata/', {'group_id': self.form_group.id, 'component_id': self.block.id, 'values': [
            {'definition_id': self.note.id, 'value': 'neu'}]}, format='json')
        self.assertEqual(saved.status_code, 200, saved.data)
        shown = self.tablet.get(f'{url}saved_metadata/', {'group': self.form_group.id, 'component': self.block.id})
        self.assertEqual(shown.data, {self.note.id: 'neu'})
        device = f"/api/device-instances/{self.own['device'].id}/"
        changed = self.tablet.patch(device, {'final_channels': {'Cz': 'GOOD'}}, format='json')
        self.assertEqual(changed.data['final_channels'], {'Cz': 'GOOD'})
        self.assertEqual(self.tablet.post(f'{url}finish/').status_code, 200)
        self.assertEqual(self.foreign['forms'][0].values.get().value, 'fremd-antwort')


class OwnDataPageTests(TempMediaMixin, PlanMixin, TestCase):

    def setUp(self):
        super().setUp()
        mood, remark = self.question('Stimmung', 'STRING'), self.question('Beobachtung', 'STRING')
        self.asked, self.watched = self.form('Befinden', mood), self.form('Teamnotiz', remark)
        self.blocks = [(self.component('METADATA_FORM', form.name, {'metadata_group_id': form.id}), form, question)
                       for form, question in ((self.asked, mood), (self.watched, remark))]
        self.page('Für Probanden', self.blocks[0][0], scope='SUBJECT')
        self.page('Für das Team', self.blocks[1][0], scope='ADMIN')
        self.people = {}
        for name in ('erste', 'zweite'):
            self.subject = SubjectProfile.objects.create(identifier=f'{name}-kennung', user=make_user(name))
            EventSubjectAssignment.objects.create(event=self.event, subject=self.subject, group=self.group_a)
            session = self.launch(self.group_a, self.intro, subject_entry=True).data['id']
            for block, form, question in self.blocks:
                answer = self.client.post(f'/api/sessions/{session}/save_metadata/', {
                    'group_id': form.id, 'component_id': block.id,
                    'values': [{'definition_id': question.id, 'value': f'{name}-{form.name}'}]}, format='json')
                self.assertEqual(answer.status_code, 200, answer.data)
            self.people[name] = (self.subject, session)

    def test_a_subject_does_not_see_what_the_team_wrote(self):
        subject, session = self.people['erste']
        answers = login(subject.user).get(f'/api/my/sessions/{session}/answers/')
        self.assertEqual([(form['name'], [entry['answer'] for entry in form['answers']]) for form in answers.data['forms']],
                         [('Befinden', ['erste-Befinden'])])
        self.assertNotIn('Teamnotiz', json.dumps(answers.data, default=str))

    def test_a_subject_does_not_reach_another_subject(self):
        (subject, session), (_other, other) = self.people['erste'], self.people['zweite']
        client = login(subject.user)
        mine = client.get('/api/my/data/').data
        self.assertEqual(([row['id'] for row in mine['sessions']], mine['profile']['identifier']), ([session], 'erste-kennung'))
        self.assertEqual([client.get(f'/api/my/sessions/{number}/answers/').status_code for number in (session, other)], [200, 404])
        place = f'group={self.asked.id}&component={self.blocks[0][0].id}'
        for url in (f'/api/sessions/{other}/blueprint/', f'/api/sessions/{other}/saved_metadata/?{place}'):
            self.assertEqual(client.get(url).status_code, 403, url)
        self.assertEqual(client.post(f'/api/sessions/{other}/finish/').status_code, 403)
        self.assertIsNone(Session.objects.get(pk=other).finished_at)


class SubjectModeMovesTests(TempMediaMixin, PlanMixin, TestCase):

    def test_a_file_of_the_running_session_does_not_replace_the_file_of_another(self):
        slot = self.component('RECORDING_UPLOAD', 'EEG')
        self.page('Messung', slot)
        files = []
        for name in ('S010', 'S011'):
            self.subject = SubjectProfile.objects.create(identifier=name)
            EventSubjectAssignment.objects.create(event=self.event, subject=self.subject, group=self.group_a)
            session = self.launch(self.group_a, self.intro).data['id']
            upload = SimpleUploadedFile(f'{name}.csv', b'a,b\n1,2\n')
            made = self.client.post('/api/recordings/', {'session': session, 'component': slot.id, 'recording_type': 'EEG', 'file': upload},
                                    format='multipart')
            files.append((made.data['id'], session))
        (running, own), (other, foreign) = files
        tablet = login(make_user('nina', ['experimenter']))
        tablet.post('/api/auth/kiosk/start/', {'session': own}, format='json')
        answer = tablet.patch(f'/api/recordings/{running}/', {'session': foreign}, format='json')
        self.assertEqual(sorted(Recording.objects.values_list('id', 'session_id')), sorted(files))
        self.assertEqual(answer.status_code, 403)


class SubjectModeDeviceTests(TwoPeopleFixture, TestCase):

    def test_a_device_setup_stays_in_the_running_session(self):
        tablet = login(make_user('nina', ['experimenter']))
        tablet.post('/api/auth/kiosk/start/', {'session': self.own['session'].id}, format='json')
        answer = tablet.patch(f"/api/device-instances/{self.own['device'].id}/", {'session': self.foreign['session'].id}, format='json')
        self.own['device'].refresh_from_db()
        self.assertEqual((answer.status_code, self.own['device'].session_id), (403, self.own['session'].id))
