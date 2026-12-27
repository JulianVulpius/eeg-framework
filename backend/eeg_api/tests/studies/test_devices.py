from django.test import TestCase

from eeg_api.models import (
    DeviceInstance, DeviceModel, DeviceModelEEGChannel, EEGChannel, Event, EventDeviceModel, EventGroup,
    EventGroupPageGroup, EventGroupPageGroupDevice, Manufacturer, PageGroup,
)
from eeg_api.tests.fixtures import StudyFixtureMixin


class PhaseDeviceConfigTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.device = DeviceModel.objects.create(name='Test EEG')
        self.pool = EventDeviceModel.objects.create(event=self.event, device_model=self.device)
        self.config_intro = EventGroupPageGroupDevice.objects.create(phase=self.phase_a_intro, device_from_pool=self.pool)
        self.config_rec = EventGroupPageGroupDevice.objects.create(phase=self.phase_a_rec, device_from_pool=self.pool)
        self.url = '/api/event-management/phase-device-configs/'

    def test_filter_by_group_and_phase(self):
        response = self.client.get(self.url, {'phase__event_group': self.group_a.id, 'phase__page_group': self.intro.id})
        self.assertEqual([c['id'] for c in response.data], [self.config_intro.id])

    def test_filter_by_event(self):
        other_event = Event.objects.create(name='Other Study')
        other_group = EventGroup.objects.create(event=other_event, name='X')
        other_phase = EventGroupPageGroup.objects.create(event_group=other_group, page_group=self.intro)
        other_pool = EventDeviceModel.objects.create(event=other_event, device_model=self.device)
        EventGroupPageGroupDevice.objects.create(phase=other_phase, device_from_pool=other_pool)

        response = self.client.get(self.url, {'phase__event_group__event': self.event.id})
        self.assertEqual(sorted(c['id'] for c in response.data), sorted([self.config_intro.id, self.config_rec.id]))

    def test_create_without_group_returns_400_not_500(self):
        response = self.client.post(self.url, {
            'target_page_group_id': self.intro.id, 'master_device_id': self.device.id
        }, format='json')
        self.assertEqual(response.status_code, 400)

    def test_page_group_must_be_part_of_the_study(self):
        foreign = PageGroup.objects.create(name='Not in study')
        response = self.client.post(self.url, {
            'event_group_id': self.group_b.id, 'target_page_group_id': foreign.id, 'master_device_id': self.device.id
        }, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('target_page_group_id', response.data)

    def test_in_use_counts_device_setups_and_deleting_keeps_them(self):
        session = self.make_session(phase=self.phase_a_intro)
        setup = DeviceInstance.objects.create(session=session, device_model=self.device, phase_config=self.config_intro)
        listed = {c['id']: c for c in self.client.get(self.url).data}
        self.assertEqual(listed[self.config_intro.id]['in_use'], 1)

        response = self.client.delete(f'{self.url}{self.config_intro.id}/')
        self.assertEqual(response.status_code, 204)
        setup.refresh_from_db()
        self.assertIsNone(setup.phase_config_id)


class DeviceSetupTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        maker = Manufacturer.objects.create(name='g.tec')
        self.device = DeviceModel.objects.create(name='Unicorn', manufacturer=maker)
        for name in ('Cz', 'Pz'):
            DeviceModelEEGChannel.objects.create(device_model=self.device, eeg_channel=EEGChannel.objects.create(name=name))
        self.other_device = DeviceModel.objects.create(name='Watch', is_eeg=False)
        pool = EventDeviceModel.objects.create(event=self.event, device_model=self.device)
        self.config = EventGroupPageGroupDevice.objects.create(
            phase=self.phase_a_intro, device_from_pool=pool, expected_channels=['Cz'])
        self.session = self.make_session(phase=self.phase_a_intro)

    def create_setup(self, **extra):
        return self.client.post('/api/device-instances/', {
            'session': self.session.id, 'phase_config': self.config.id, 'final_channels': {'Cz': 'GOOD'}, **extra
        }, format='json')

    def test_device_model_comes_from_the_configuration(self):
        response = self.create_setup(device_model=self.other_device.id)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(DeviceInstance.objects.get().device_model_id, self.device.id)

    def test_setup_stores_a_device_snapshot(self):
        self.create_setup()
        snapshot = DeviceInstance.objects.get().device_snapshot
        self.assertEqual(snapshot['device_model']['name'], 'Unicorn')
        self.assertEqual(snapshot['device_model']['manufacturer'], 'g.tec')
        self.assertEqual(snapshot['channels'], ['Cz', 'Pz'])
        self.assertEqual(snapshot['expected_channels'], ['Cz'])

    def test_report_lists_the_device_setups(self):
        self.create_setup(final_channels={'Cz': 'GOOD', 'Pz': 'NOISY'})
        report = self.client.get(f'/api/sessions/{self.session.id}/report/').data
        self.assertEqual(len(report['devices']), 1)
        device = report['devices'][0]
        self.assertEqual(device['name'], 'Unicorn (g.tec)')
        self.assertEqual(device['channel_status_counts'], {'GOOD': 1, 'NOISY': 1})
        self.assertEqual(device['problem_channels'], ['Pz'])
        self.assertEqual(device['recording_count'], 0)

    def test_configuration_must_belong_to_the_session_phase(self):
        other_session = self.make_session(phase=self.phase_b_intro)
        response = self.client.post('/api/device-instances/', {
            'session': other_session.id, 'phase_config': self.config.id
        }, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('phase_config', response.data)

    def test_deleting_the_device_model_keeps_the_setup_and_its_snapshot(self):
        self.create_setup()
        response = self.client.delete(f'/api/device-models/{self.device.id}/')
        self.assertEqual(response.status_code, 204)
        setup = DeviceInstance.objects.get()
        self.assertIsNone(setup.device_model_id)
        self.assertIsNone(setup.phase_config_id)
        self.assertEqual(setup.device_snapshot['device_model']['name'], 'Unicorn')
        self.assertEqual(self.client.get(f'/api/device-instances/{setup.id}/').data['device_name'], 'Unicorn')

    def test_inactive_models_are_filtered(self):
        self.other_device.is_active = False
        self.other_device.save()
        names = [d['name'] for d in self.client.get('/api/device-models/', {'active': '1'}).data]
        self.assertEqual(names, ['Unicorn'])
        self.assertEqual(len(self.client.get('/api/device-models/').data), 2)


class ChannelPositionTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.cz = EEGChannel.objects.create(name='Cz')
        self.pz = EEGChannel.objects.create(name='Pz')
        self.fz = EEGChannel.objects.create(name='Fz')

    def test_channel_order_is_kept_and_snapshotted(self):
        response = self.client.post('/api/device-models/', {
            'name': 'Ordered EEG', 'is_eeg': True, 'channels': [self.pz.id, self.cz.id, self.fz.id]
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['channels'], [self.pz.id, self.cz.id, self.fz.id])
        self.assertEqual(response.data['channel_names'], ['Pz', 'Cz', 'Fz'])
        device = DeviceModel.objects.get(name='Ordered EEG')
        positions = dict(DeviceModelEEGChannel.objects.filter(device_model=device).values_list('eeg_channel__name', 'position'))
        self.assertEqual(positions, {'Pz': 1, 'Cz': 2, 'Fz': 3})

        pool = EventDeviceModel.objects.create(event=self.event, device_model=device)
        config = EventGroupPageGroupDevice.objects.create(phase=self.phase_a_intro, device_from_pool=pool, expected_channels=['Cz'])
        listed = self.client.get(f'/api/event-management/phase-device-configs/{config.id}/').data
        self.assertEqual(listed['channel_positions'], {'Pz': 1, 'Cz': 2, 'Fz': 3})

        session = self.make_session(phase=self.phase_a_intro)
        self.client.post('/api/device-instances/', {'session': session.id, 'phase_config': config.id}, format='json')
        self.assertEqual(DeviceInstance.objects.get().device_snapshot['channels'], ['Pz', 'Cz', 'Fz'])


class DeviceSetupComponentTests(StudyFixtureMixin, TestCase):

    def test_resume_waits_for_all_planned_devices(self):
        from eeg_api.models import Component, ComponentType, Page, PageComponent, PageGroupPage
        setup_type, _ = ComponentType.objects.get_or_create(identifier='DEVICE_SETUP', defaults={'name': 'Device setup'})
        text_type = ComponentType.objects.get_or_create(identifier='TEXT_BLOCK', defaults={'name': 'Text'})[0]
        setup = Component.objects.create(name='Setup', component_type=setup_type, parameter={'require_all_devices': True})
        text = Component.objects.create(name='Hello', component_type=text_type, parameter={'text': 'x'})
        for order, comp in enumerate((setup, text), start=1):
            page = Page.objects.create(name=f'P{order}', scope='ALL')
            PageComponent.objects.create(page=page, component=comp, order=1)
            PageGroupPage.objects.create(page_group=self.intro, page=page, order=order)
        device = DeviceModel.objects.create(name='EEG A')
        other = DeviceModel.objects.create(name='EEG B')
        config_a = EventGroupPageGroupDevice.objects.create(
            phase=self.phase_a_intro, device_from_pool=EventDeviceModel.objects.create(event=self.event, device_model=device))
        EventGroupPageGroupDevice.objects.create(
            phase=self.phase_a_intro, device_from_pool=EventDeviceModel.objects.create(event=self.event, device_model=other))
        session_id = self.launch(self.group_a, self.intro).data['id']

        self.client.post('/api/device-instances/', {'session': session_id, 'phase_config': config_a.id}, format='json')
        blueprint = self.client.get(f'/api/sessions/{session_id}/blueprint/').data
        self.assertEqual(blueprint['resume_page_index'], 0)
        self.assertFalse(blueprint['pages'][0]['complete'])


class EmptyValueTests(StudyFixtureMixin, TestCase):

    def test_empty_value_removes_the_row(self):
        from django.contrib.contenttypes.models import ContentType
        from eeg_api.models import MetaDataDefinition, MetaDataGroup, MetaDataGroupInstance, MetaDataValue
        from eeg_api.services.forms.answer_values import clone_metadata_group_instance, upsert_metadata_values
        rate = MetaDataDefinition.objects.create(name='Rate', expected_data_type='INTEGER')
        gain = MetaDataDefinition.objects.create(name='Gain', expected_data_type='INTEGER')
        form = MetaDataGroup.objects.create(name='Settings')
        for order, question in enumerate((rate, gain), start=1):
            form.metadatagroupdefinition_set.create(definition=question, order=order)
        instance = MetaDataGroupInstance.objects.create(
            group=form, content_type=ContentType.objects.get_for_model(DeviceModel), object_id=1)
        upsert_metadata_values(instance, [{'definition': rate.id, 'value': 250}, {'definition': gain.id, 'value': ''}])
        self.assertEqual(list(instance.values.values_list('definition__name', flat=True)), ['Rate'])
        upsert_metadata_values(instance, [{'definition': rate.id, 'value': ''}])
        self.assertFalse(MetaDataValue.objects.filter(instance=instance).exists())

        MetaDataValue.objects.create(instance=instance, definition=gain, value='')
        MetaDataValue.objects.create(instance=instance, definition=rate, value='500')
        session = self.make_session()
        copy = clone_metadata_group_instance(instance, session)
        self.assertEqual(list(copy.values.values_list('definition__name', flat=True)), ['Rate'])
