import os
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.test import TestCase

from eeg_api.models import (
    Component, ComponentType, DeviceInstance, DeviceModel, EventDeviceModel, EventGroupPageGroupDevice,
    GenericRecordingCategory, Page, PageComponent, PageGroupPage, Recording, Session,
)
from eeg_api.models.recordings import save_into_slot
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin
from eeg_api.trash import trash_root


def trashed_files():
    found = []
    for folder, _dirs, files in os.walk(trash_root()):
        found.extend(files)
    return found


class RecordingSlotTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        upload_type = ComponentType.objects.get_or_create(identifier='RECORDING_UPLOAD', defaults={'name': 'Upload'})[0]
        self.slot_1 = Component.objects.create(name='Baseline upload', component_type=upload_type)
        self.slot_2 = Component.objects.create(name='Task upload', component_type=upload_type)
        page = Page.objects.create(name='Uploads')
        PageComponent.objects.create(page=page, component=self.slot_1, order=1)
        PageComponent.objects.create(page=page, component=self.slot_2, order=2)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=1)
        self.session = Session.objects.get(id=self.launch(self.group_a, self.intro).data['id'])

    def upload(self, name, content=b'data', slot=None, recording_type='EEG', **extra):
        file = SimpleUploadedFile(name, content, content_type='text/csv')
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post('/api/recordings/', {
                'file': file, 'session': self.session.id, 'component': (slot or self.slot_1).id,
                'recording_type': recording_type, **extra
            }, format='multipart')

    def test_new_upload_replaces_slot_keeps_file_name_and_trashes_old_file(self):
        first = self.upload('subject01.csv', b'old')
        self.assertEqual(first.status_code, 201, first.data)
        old_path = Recording.objects.get().file.path

        second = self.upload('subject01.csv', b'new')
        self.assertEqual(second.status_code, 201)

        self.assertEqual(Recording.objects.count(), 1)
        new_file = Recording.objects.get().file
        self.assertEqual(os.path.basename(new_file.name), 'subject01.csv')
        with open(new_file.path, 'rb') as handle:
            self.assertEqual(handle.read(), b'new')
        self.assertEqual(new_file.path, old_path)
        leftovers = [f for f in os.listdir(os.path.dirname(old_path)) if '.replaced-' in f]
        self.assertEqual(leftovers, [])
        self.assertEqual(trashed_files(), ['subject01.csv'])

    def test_slot_label_is_the_component_name(self):
        self.upload('a.csv')
        self.assertEqual(Recording.objects.get().slot_label, 'Baseline upload')

    def test_two_slots_do_not_replace_each_other(self):
        self.upload('baseline.csv', slot=self.slot_1)
        self.upload('task.csv', slot=self.slot_2)
        self.assertEqual(Recording.objects.count(), 2)

    def test_slot_is_shared_across_recording_types(self):
        self.upload('eeg.csv')
        category = GenericRecordingCategory.objects.create(name='Notes')
        response = self.upload('notes.csv', recording_type='GENERIC', category=category.id)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(list(Recording.objects.values_list('recording_type', flat=True)), ['GENERIC'])

    def test_document_needs_a_category(self):
        response = self.upload('notes.csv', recording_type='GENERIC')
        self.assertEqual(response.status_code, 400)
        self.assertIn('category', response.data)

    def test_component_must_be_an_upload_slot_of_the_session(self):
        text_type = ComponentType.objects.get_or_create(identifier='TEXT_BLOCK', defaults={'name': 'Text'})[0]
        text = Component.objects.create(name='Text', component_type=text_type)
        self.assertEqual(self.upload('x.csv', slot=text).status_code, 400)

        upload_type = ComponentType.objects.get(identifier='RECORDING_UPLOAD')
        foreign_slot = Component.objects.create(name='Other phase upload', component_type=upload_type)
        response = self.upload('x.csv', slot=foreign_slot)
        self.assertEqual(response.status_code, 400)
        self.assertIn('component', response.data)

    def test_failed_save_restores_previous_file(self):
        self.upload('subject01.csv', b'old')
        old_entry = Recording.objects.get()
        old_path = old_entry.file.path

        new_entry = Recording(session=self.session, component=self.slot_1, recording_type='EEG',
                              file=SimpleUploadedFile('subject01.csv', b'new'))

        def failing_save():
            Recording._meta.get_field('file').pre_save(new_entry, add=True)
            raise RuntimeError('simulated failure')

        with self.assertRaises(RuntimeError):
            save_into_slot(new_entry, failing_save)

        self.assertTrue(Recording.objects.filter(pk=old_entry.pk).exists())
        with open(old_path, 'rb') as handle:
            self.assertEqual(handle.read(), b'old')
        leftovers = [f for f in os.listdir(os.path.dirname(old_path)) if f != 'subject01.csv']
        self.assertEqual(leftovers, [])

    def test_two_uploads_at_the_same_moment_keep_the_first_and_say_so(self):
        self.assertEqual(self.upload('eeg.csv', b'first').status_code, 201)
        with mock.patch('eeg_api.models.recordings._vacate_slot', return_value=[]):
            late = self.upload('eeg.csv', b'second')
        self.assertEqual((late.status_code, late.data['detail'].code), (409, 'slot_just_filled'))
        kept = Recording.objects.get().file.path
        with open(kept, 'rb') as handle:
            self.assertEqual((handle.read(), os.listdir(os.path.dirname(kept))), (b'first', ['eeg.csv']))

    def test_a_name_that_became_free_never_belongs_to_somebody_else(self):
        self.upload('eeg.csv')
        first = Recording.objects.get().file.name
        with self.captureOnCommitCallbacks(execute=True):
            self.client.delete(f'/api/sessions/{self.session.id}/?confirm=S001')
        self.assertEqual(trashed_files(), ['eeg.csv'])
        self.session = Session.objects.get(id=self.launch(self.group_b, self.intro).data['id'])
        self.upload('eeg.csv')
        self.assertNotEqual(Recording.objects.get().file.name, first)

    def test_deleting_a_recording_moves_its_file_to_the_trash(self):
        self.upload('delete_me.csv')
        recording = Recording.objects.get()
        path = recording.file.path
        with self.captureOnCommitCallbacks(execute=True), transaction.atomic():
            Recording.objects.get().delete()
            transaction.set_rollback(True)
        self.assertTrue(os.path.exists(path), 'the row is still there')
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.delete(f'/api/recordings/{recording.id}/')
        self.assertEqual(response.status_code, 204)
        self.assertFalse(os.path.exists(path))
        self.assertEqual(trashed_files(), ['delete_me.csv'])

    def _device_instance(self):
        model = DeviceModel.objects.create(name='Test EEG')
        pool = EventDeviceModel.objects.create(event=self.event, device_model=model)
        config = EventGroupPageGroupDevice.objects.create(phase=self.phase_a_intro, device_from_pool=pool)
        return DeviceInstance.objects.create(session=self.session, device_model=model, phase_config=config)

    def test_device_setup_must_belong_to_the_same_session(self):
        device = self._device_instance()
        other_session = self.make_session(phase=self.phase_b_intro)
        device.session = other_session
        device.save()
        response = self.upload('linked.csv', device_instance=device.id)
        self.assertEqual(response.status_code, 400)
        self.assertIn('device_instance', response.data)

    def test_deleting_session_with_linked_recording_works(self):
        device = self._device_instance()
        self.upload('linked.csv', device_instance=device.id)
        path = Recording.objects.get().file.path

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.delete(f'/api/sessions/{self.session.id}/?confirm=S001')

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Session.objects.filter(pk=self.session.pk).exists())
        self.assertFalse(DeviceInstance.objects.exists())
        self.assertFalse(Recording.objects.exists())
        self.assertFalse(os.path.exists(path))
        self.assertEqual(trashed_files(), ['linked.csv'])

    def test_device_instance_with_recording_cannot_be_deleted_alone(self):
        device = self._device_instance()
        self.upload('linked.csv', device_instance=device.id)

        response = self.client.delete(f'/api/device-instances/{device.id}/')

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error_code'], 'PROTECTED_ERROR')
        self.assertTrue(DeviceInstance.objects.filter(pk=device.pk).exists())
        self.assertEqual(Recording.objects.count(), 1)

    def test_deleting_the_upload_component_keeps_the_recording(self):
        self.upload('keep.csv')
        number = self.slot_1.pk
        self.slot_1.delete()
        recording = Recording.objects.get()
        self.assertEqual(recording.component_id, number)
        self.assertEqual(recording.slot_label, 'Baseline upload')

    def test_report_lists_files_in_slot_order(self):
        self.upload('task.csv', slot=self.slot_2)
        self.upload('baseline.csv', slot=self.slot_1)
        files = self.client.get(f'/api/sessions/{self.session.id}/report/').data['uploaded_files']
        self.assertEqual([f['slot'] for f in files], ['Baseline upload', 'Task upload'])
        self.assertEqual([f['slot_position'] for f in files], [1, 2])
