from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (
    BiosignalStream, DeviceModel, EventDeviceModel, EventGroupPageGroupDevice, MediaAsset, MetaDataDefinition, Modality,
    PageGroupPage, Playlist, PresentationRun, Session, Stimulus,
)
from eeg_api.services.sessions.session_progress import session_status
from eeg_api.tests.fixtures import PlanMixin, TempMediaMixin


class PlannedSessionFixture(TempMediaMixin, PlanMixin):

    def setUp(self):
        super().setUp()
        self.mood = self.question('Stimmung')
        self.asked = self.form('Befinden', self.mood)
        self.block = self.component('METADATA_FORM', 'Befinden', {'metadata_group_id': self.asked.id})

    def start(self):
        self.session_id = self.launch(self.group_a, self.intro).data['id']
        self.url = f'/api/sessions/{self.session_id}/'

    def session(self):
        return Session.objects.get(pk=self.session_id)

    def state(self):
        single = session_status(self.session())
        listed = self.client.get('/api/sessions/status/').data[str(self.session_id)]
        self.assertEqual((listed['state'], listed['pages_complete']), (single['state'], single['pages_complete']))
        return single['state'], single['pages_complete']

    def post(self, action, body=None, status=200):
        answer = self.client.post(f'{self.url}{action}/', body or {}, format='json')
        self.assertEqual(answer.status_code, status, answer.data)
        return answer.data

    def answer(self, value):
        return self.post('save_metadata', {'group_id': self.asked.id, 'component_id': self.block.id,
                                           'values': [{'definition_id': self.mood.id, 'value': value}]})


class ReopenedSessionTests(PlannedSessionFixture, TestCase):

    def test_opening_a_session_again_keeps_what_the_subject_saw(self):
        self.page('Vorher', self.block)
        self.page('Nachher', self.component('TEXT_BLOCK', 'Ende', {'text': '<p>Danke</p>'}))
        self.start()
        self.answer(4)
        self.post('finish')
        before = self.session()
        MetaDataDefinition.objects.filter(pk=self.mood.pk).update(name='Laune')
        PageGroupPage.objects.filter(page__name='Nachher').delete()
        again = self.launch(self.group_a, self.intro)
        self.assertEqual((again.status_code, again.data['id']), (200, self.session_id))
        after = self.session()
        self.assertEqual((after.snapshot, after.finished_at, after.start_datetime),
                         (before.snapshot, before.finished_at, before.start_datetime))
        self.assertEqual([page['name'] for page in self.client.get(f'{self.url}blueprint/').data['pages']], ['Vorher', 'Nachher'])
        report = self.client.get(f'{self.url}report/').data['metadata_groups']
        self.assertEqual([(entry['question'], entry['answer']) for entry in report[0]['answers']], [('Stimmung', '4')])


class ProgressTests(PlannedSessionFixture, TestCase):

    def setUp(self):
        super().setUp()
        asset = MediaAsset.objects.create(file='x.pdf', original_filename='x.pdf', media_type='DOCUMENT')
        self.document = self.component('DOCUMENT', 'Aufklärung', {'media_asset_id': asset.id, 'require_confirm': True})
        self.slot = self.component('RECORDING_UPLOAD', 'EEG')
        for name, component in (('Fragen', self.block), ('Messung', self.slot), ('Info', self.document)):
            self.page(name, component)
        self.start()

    def upload(self):
        file = SimpleUploadedFile('eeg.csv', b'a,b\n1,2\n')
        return self.client.post('/api/recordings/', {'session': self.session_id, 'component': self.slot.id, 'recording_type': 'EEG',
                                                     'file': file}, format='multipart').status_code

    def test_a_session_is_complete_only_with_its_last_page(self):
        states = [self.state()]
        self.answer(4)
        states.append(self.state())
        self.assertEqual(self.upload(), 201)
        states.append(self.state())
        self.post('finish')
        self.assertEqual(self.state(), ('started', 2))
        self.post('confirm-document', {'component_id': self.document.id}, status=201)
        states.append(self.state())
        self.assertEqual(states, [('empty', 0), ('started', 1), ('started', 2), ('complete', 3)])

    def test_a_reset_opens_the_questions_and_keeps_file_and_confirmation(self):
        self.answer(4)
        self.upload()
        self.post('confirm-document', {'component_id': self.document.id}, status=201)
        self.post('finish')
        self.assertIsNotNone(self.session().finished_at)
        self.post('reset')
        self.assertIsNone(self.session().finished_at)
        self.assertEqual(self.state(), ('started', 2))
        pages = self.client.get(f'{self.url}blueprint/').data['pages']
        self.assertEqual([page['complete'] for page in pages], [False, True, True])
        self.assertEqual(self.client.get(f'{self.url}saved_metadata/').data, {})
        self.answer(5)
        self.assertEqual(self.state(), ('complete', 3))


class DevicePlanTests(PlannedSessionFixture, TestCase):

    def setUp(self):
        super().setUp()
        self.page('Geräte', self.component('DEVICE_SETUP', 'Geräte einrichten', {'require_all_devices': True}))
        self.cap, self.watch = [EventDeviceModel.objects.create(event=self.event, device_model=DeviceModel.objects.create(name=name))
                                for name in ('Kappe', 'Uhr')]

    def plan(self, device):
        return EventGroupPageGroupDevice.objects.create(phase=self.phase_a_intro, device_from_pool=device)

    def set_up(self, planned):
        answer = self.client.post('/api/device-instances/', {
            'session': self.session_id, 'phase_config': planned.id, 'final_channels': {}}, format='json')
        self.assertEqual(answer.status_code, 201, answer.data)

    def needed(self):
        return self.client.get(f'{self.url}blueprint/').data['pages'][0]['components'][0]['needed_devices']

    def test_a_later_change_of_the_devices_counts_only_after_a_new_start(self):
        planned = self.plan(self.cap)
        self.start()
        self.assertEqual((self.state(), self.needed()), (('empty', 0), [self.cap.device_model_id]))
        self.set_up(planned)
        self.assertEqual(self.state(), ('complete', 1))
        self.plan(self.watch)
        self.assertEqual((self.state(), self.needed()), (('complete', 1), [self.cap.device_model_id]))
        planned.delete()
        self.assertEqual((self.state(), self.needed()), (('complete', 1), []))
        self.plan(self.cap)
        self.assertEqual(self.state(), ('complete', 1))
        self.post('reset')
        self.assertEqual((self.state(), len(self.needed())), (('started', 0), 2))

    def test_a_device_that_came_back_does_not_open_a_session_that_ended_without_it(self):
        cap, watch = self.plan(self.cap), self.plan(self.watch)
        self.start()
        self.set_up(cap)
        self.assertEqual(self.state(), ('started', 0))
        watch.delete()
        self.assertEqual(self.state(), ('complete', 1))
        self.plan(self.watch)
        self.assertEqual(self.state(), ('complete', 1))

    def test_the_presentation_knows_whether_a_watch_is_planned(self):
        def watch_planned():
            return self.client.get(f'{self.url}presentation/').data['watch_planned']
        DeviceModel.objects.filter(pk=self.watch.device_model_id).update(is_eeg=False)
        self.plan(self.cap)
        self.start()
        self.assertFalse(watch_planned())
        self.plan(self.watch)
        self.post('reset')
        self.assertTrue(watch_planned())

    def test_a_session_from_before_the_list_follows_the_plan_of_today(self):
        planned = self.plan(self.cap)
        self.start()
        self.set_up(planned)
        session = self.session()
        del session.snapshot['devices']
        session.save()
        self.assertEqual(self.state(), ('complete', 1))
        planned.delete()
        self.plan(self.cap)
        self.assertEqual(self.state(), ('complete', 1), 'the same device planned again is set up already')
        self.plan(self.watch)
        self.assertEqual(self.state(), ('started', 0))


class ResetTests(PlannedSessionFixture, TestCase):

    def test_an_invitation_opens_again_after_a_reset(self):
        self.page('Lesen', self.component('TEXT_BLOCK', 'Text', {'text': '<p>Bitte lesen</p>'}), scope='SUBJECT')
        self.start()
        code = self.post('invitation')['code']
        self.post('finish')
        self.assertEqual(self.state(), ('complete', 1))
        self.assertTrue(self.client.get(f'{self.url}invitation/').data['done'])
        refused = self.client_class().post('/api/auth/join/', {'code': code}, content_type='application/json')
        self.assertEqual(refused.json()['error_code'], 'INVITATION_DONE')
        self.post('reset')
        self.assertEqual(self.state(), ('empty', 1))
        self.assertFalse(self.client.get(f'{self.url}invitation/').data['done'])
        phone = self.client_class()
        joined = phone.post('/api/auth/join/', {'code': code}, content_type='application/json')
        self.assertEqual((joined.status_code, joined.json()['invitation']['done']), (200, False))

    def test_a_pulse_recording_is_something(self):
        self.page('Vorher', self.block)
        self.start()
        self.assertEqual(self.state(), ('empty', 0))
        BiosignalStream.objects.create(session=self.session(), modality=Modality.objects.first(), started_at=timezone.now())
        self.assertEqual(self.state(), ('started', 0))

    def test_earlier_presentations_stay_in_the_report_but_no_longer_count(self):
        playlist = Playlist.objects.create(name='Gesichter')
        playlist.playliststimulus_set.create(stimulus=Stimulus.objects.create(name='Bild', duration=1), order=1)
        block = self.component('PRESENTATION', 'Zeigen', {'playlist': playlist.id})
        self.page('Präsentation', block)
        self.start()
        planned = self.run_of(playlist, component_id=block.id, settings={'shuffle': True})
        unplanned = self.run_of(playlist)
        self.assertEqual((self.state(), self.shown()), (('complete', 1), [True]))
        self.post('reset')
        self.assertEqual((self.state(), self.shown()), (('empty', 0), [False]))
        self.assertTrue(session_status(self.session())['earlier_runs'])
        planned.refresh_from_db()
        self.assertTrue(planned.settings['shuffle'])
        runs = self.client.get(f'{self.url}report/').data['presentation_runs']
        self.assertEqual(sorted((run['id'], run['status']) for run in runs), [(planned.id, 'COMPLETED'), (unplanned.id, 'COMPLETED')])
        self.run_of(playlist, component_id=block.id)
        self.assertEqual((self.state(), self.shown()), (('complete', 1), [True]))

    def run_of(self, playlist, **more):
        return PresentationRun.objects.create(session_id=self.session_id, playlist=playlist, playlist_name=playlist.name,
                                              started_at=timezone.now(), status='COMPLETED', **more)

    def shown(self):
        return [entry['shown'] for entry in self.client.get(f'{self.url}presentation/').data['planned']]
