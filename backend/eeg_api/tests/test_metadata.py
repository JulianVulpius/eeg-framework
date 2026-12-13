from django.test import TestCase

from eeg_api.models import (
    Session,
    MetaDataDefinition,
    MetaDataGroup,
    MetaDataGroupDefinition,
    MetaDataGroupInstance,
    MetaDataValue,
)
from eeg_api.services.utils import normalize_metadata_value
from .fixtures import StudyFixtureMixin, logged_in_client


class MetadataTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.session = self.make_session()
        self.rate = MetaDataDefinition.objects.create(name='Sampling rate', expected_data_type='INTEGER')
        self.gel = MetaDataDefinition.objects.create(name='Gel used', expected_data_type='BOOLEAN')
        self.form = MetaDataGroup.objects.create(name='Setup')
        MetaDataGroupDefinition.objects.create(group=self.form, definition=self.rate, order=1)
        MetaDataGroupDefinition.objects.create(group=self.form, definition=self.gel, order=2)

    def save(self, values, group=None):
        return self.client.post(f'/api/sessions/{self.session.id}/save_metadata/', {
            'group_id': (group or self.form).id, 'values': values
        }, format='json')

    def test_invalid_value_is_rejected_and_nothing_is_saved(self):
        response = self.save([
            {'definition_id': self.gel.id, 'value': 'true'},
            {'definition_id': self.rate.id, 'value': '250 Hz'},
        ])
        self.assertEqual(response.status_code, 400)
        self.assertFalse(MetaDataValue.objects.exists())

    def test_values_are_normalized(self):
        response = self.save([
            {'definition_id': self.rate.id, 'value': 250},
            {'definition_id': self.gel.id, 'value': True},
        ])
        self.assertEqual(response.status_code, 200)
        stored = dict(MetaDataValue.objects.values_list('definition__name', 'value'))
        self.assertEqual(stored, {'Sampling rate': '250', 'Gel used': 'true'})

    def test_saved_metadata_can_be_filtered_by_form(self):
        other_form = MetaDataGroup.objects.create(name='Other form')
        MetaDataGroupDefinition.objects.create(group=other_form, definition=self.rate, order=1)
        self.save([{'definition_id': self.rate.id, 'value': 250}])
        self.save([{'definition_id': self.rate.id, 'value': 500}], group=other_form)

        response = self.client.get(f'/api/sessions/{self.session.id}/saved_metadata/', {'group': self.form.id})
        self.assertEqual(response.data, {self.rate.id: '250'})

    def test_deleting_the_parent_row_deletes_its_metadata(self):
        self.save([{'definition_id': self.rate.id, 'value': 250}])
        self.assertTrue(MetaDataGroupInstance.objects.filter(object_id=self.session.id).exists())
        self.session.delete()
        self.assertFalse(MetaDataGroupInstance.objects.exists())
        self.assertFalse(MetaDataValue.objects.exists())

class NormalizeValueTests(TestCase):

    def definition(self, data_type):
        return MetaDataDefinition(name='x', expected_data_type=data_type)

    def test_integer(self):
        self.assertEqual(normalize_metadata_value(self.definition('INTEGER'), '42'), '42')
        self.assertEqual(normalize_metadata_value(self.definition('INTEGER'), 42.0), '42')
        with self.assertRaises(ValueError):
            normalize_metadata_value(self.definition('INTEGER'), '4.5')

    def test_float_accepts_decimal_comma(self):
        self.assertEqual(normalize_metadata_value(self.definition('FLOAT'), '0,5'), '0.5')

    def test_boolean(self):
        self.assertEqual(normalize_metadata_value(self.definition('BOOLEAN'), 'Ja'), 'true')
        self.assertEqual(normalize_metadata_value(self.definition('BOOLEAN'), False), 'false')
        with self.assertRaises(ValueError):
            normalize_metadata_value(self.definition('BOOLEAN'), 'maybe')

    def test_large_integer_stays_exact(self):
        self.assertEqual(normalize_metadata_value(self.definition('INTEGER'), '12345678901234567890'), '12345678901234567890')

    def test_float_rejects_nan(self):
        with self.assertRaises(ValueError):
            normalize_metadata_value(self.definition('FLOAT'), 'nan')

    def test_json(self):
        self.assertEqual(normalize_metadata_value(self.definition('JSON'), {'a': 1}), '{"a": 1}')
        self.assertEqual(normalize_metadata_value(self.definition('JSON'), 5), '5')
        with self.assertRaises(ValueError):
            normalize_metadata_value(self.definition('JSON'), '{broken')

    def test_empty_is_allowed(self):
        self.assertEqual(normalize_metadata_value(self.definition('INTEGER'), ''), '')


class LimitTests(TestCase):

    def test_number_limits(self):
        age = MetaDataDefinition(name='Age', expected_data_type='INTEGER', min_value=18, max_value=99)
        self.assertEqual(normalize_metadata_value(age, '18'), '18')
        with self.assertRaisesMessage(ValueError, 'at least 18'):
            normalize_metadata_value(age, '17')
        with self.assertRaisesMessage(ValueError, 'at most 99'):
            normalize_metadata_value(age, 100)
        self.assertEqual(normalize_metadata_value(age, ''), '')

    def test_text_length(self):
        code = MetaDataDefinition(name='Code', expected_data_type='STRING', max_length=3)
        self.assertEqual(normalize_metadata_value(code, 'abc'), 'abc')
        with self.assertRaises(ValueError):
            normalize_metadata_value(code, 'abcd')

    def test_api_drops_limits_that_do_not_fit_the_type_and_checks_the_order(self):
        client = logged_in_client()
        text = client.post('/api/metadata/definitions/', {
            'name': 'Note', 'expected_data_type': 'STRING', 'min_value': 1, 'max_length': 20}, format='json')
        self.assertEqual(text.status_code, 201, text.data)
        self.assertIsNone(text.data['min_value'])
        self.assertEqual(text.data['max_length'], 20)
        wrong = client.post('/api/metadata/definitions/', {
            'name': 'Weight', 'expected_data_type': 'FLOAT', 'min_value': 10, 'max_value': 5}, format='json')
        self.assertEqual(wrong.status_code, 400)


class MetadataStructureTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.rate = MetaDataDefinition.objects.create(name='Sampling rate', expected_data_type='INTEGER')

    def test_question_cannot_be_used_twice_in_a_form(self):
        response = self.client.post('/api/metadata/groups/', {'name': 'F', 'definitions': [self.rate.id, self.rate.id]}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_unknown_definition_is_a_400_not_a_500(self):
        response = self.client.post('/api/metadata/groups/', {'name': 'F', 'definitions': [99999]}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_optional_questions_are_stored_per_form(self):
        other = MetaDataDefinition.objects.create(name='Comment', expected_data_type='STRING')
        response = self.client.post('/api/metadata/groups/', {
            'name': 'Setup', 'definitions': [self.rate.id, other.id], 'optional_definitions': [other.id]}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        flags = {d['name']: d['is_required'] for d in response.data['full_definitions']}
        self.assertEqual(flags, {'Sampling rate': True, 'Comment': False})
        group_id = response.data['id']
        response = self.client.patch(f'/api/metadata/groups/{group_id}/', {'definitions': [other.id, self.rate.id]}, format='json')
        flags = {d['name']: d['is_required'] for d in response.data['full_definitions']}
        self.assertEqual(flags, {'Sampling rate': True, 'Comment': False})

    def test_form_names_are_unique_ignoring_case(self):
        self.client.post('/api/metadata/groups/', {'name': 'Setup'}, format='json')
        self.assertEqual(self.client.post('/api/metadata/groups/', {'name': 'setup'}, format='json').status_code, 400)

    def test_manual_instance_needs_an_existing_row_and_a_registry_entry(self):
        from django.contrib.contenttypes.models import ContentType
        from eeg_api.models import EntityMetaDataRegistry, Location, MetaDataGroupCategory
        category = MetaDataGroupCategory.objects.create(name='Room')
        form = MetaDataGroup.objects.create(name='Room data', category=category)
        MetaDataGroupDefinition.objects.create(group=form, definition=self.rate, order=1)
        location_ct = ContentType.objects.get_for_model(Location)
        payload = {'group': form.id, 'content_type': location_ct.id, 'object_id': self.location.id,
                   'values': [{'definition': self.rate.id, 'value': 5}]}

        not_registered = self.client.post('/api/metadata-instances/save-manual-instance/', payload, format='json')
        self.assertEqual(not_registered.status_code, 400)

        EntityMetaDataRegistry.objects.create(target_table=location_ct, allowed_category=category)
        missing_row = self.client.post('/api/metadata-instances/save-manual-instance/',
                                       {**payload, 'object_id': 99999}, format='json')
        self.assertEqual(missing_row.status_code, 400)
        ok = self.client.post('/api/metadata-instances/save-manual-instance/', payload, format='json')
        self.assertEqual(ok.status_code, 201, ok.data)


class RegistryTableTests(StudyFixtureMixin, TestCase):

    def test_content_type_list_is_limited_unless_all_is_asked(self):
        models = [ct['model'] for ct in self.client.get('/api/content-types/').data]
        from eeg_api.models.metadata import MANUAL_METADATA_TABLES
        self.assertEqual(sorted(models), sorted(MANUAL_METADATA_TABLES))
        self.assertNotIn('component', models)
        everything = [ct['model'] for ct in self.client.get('/api/content-types/', {'scope': 'all'}).data]
        self.assertIn('component', everything)

    def test_registry_rejects_other_tables(self):
        from django.contrib.contenttypes.models import ContentType
        from eeg_api.models import Component, MetaDataGroupCategory, Session
        category = MetaDataGroupCategory.objects.create(name='Extra')
        bad = self.client.post('/api/metadata/registry/', {
            'target_table': ContentType.objects.get_for_model(Component).id, 'allowed_category': category.id
        }, format='json')
        self.assertEqual(bad.status_code, 400)
        good = self.client.post('/api/metadata/registry/', {
            'target_table': ContentType.objects.get_for_model(Session).id, 'allowed_category': category.id
        }, format='json')
        self.assertEqual(good.status_code, 201, good.data)

    def test_manual_form_on_a_session(self):
        from django.contrib.contenttypes.models import ContentType
        from eeg_api.models import EntityMetaDataRegistry, MetaDataGroupCategory, Session
        session = self.make_session()
        category = MetaDataGroupCategory.objects.create(name='Incidents')
        form = MetaDataGroup.objects.create(name='Incident', category=category)
        definition = MetaDataDefinition.objects.create(name='Fire alarm', expected_data_type='BOOLEAN')
        MetaDataGroupDefinition.objects.create(group=form, definition=definition, order=1)
        session_ct = ContentType.objects.get_for_model(Session)
        EntityMetaDataRegistry.objects.create(target_table=session_ct, allowed_category=category)
        response = self.client.post('/api/metadata-instances/save-manual-instance/', {
            'group': form.id, 'content_type': session_ct.id, 'object_id': session.id,
            'values': [{'definition': definition.id, 'value': True}]
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)


class ChannelRenameTests(StudyFixtureMixin, TestCase):

    def test_renamed_channel_is_renamed_in_planned_configurations_only(self):
        from eeg_api.models import (EEGChannel, DeviceModel, EventDeviceModel, EventGroupPageGroupDevice,
                                    DeviceInstance)
        channel = EEGChannel.objects.create(name='P07')
        device = DeviceModel.objects.create(name='Unicorn')
        pool = EventDeviceModel.objects.create(event=self.event, device_model=device)
        config = EventGroupPageGroupDevice.objects.create(phase=self.phase_a_intro, device_from_pool=pool,
                                                          expected_channels=['Cz', 'P07'])
        setup = DeviceInstance.objects.create(session=self.make_session(), device_model=device, phase_config=config,
                                              final_channels={'P07': 'GOOD'})

        response = self.client.patch(f'/api/eeg-channels/{channel.id}/', {'name': 'PO7'}, format='json')

        self.assertEqual(response.status_code, 200)
        config.refresh_from_db()
        setup.refresh_from_db()
        self.assertEqual(config.expected_channels, ['Cz', 'PO7'])
        self.assertEqual(setup.final_channels, {'P07': 'GOOD'})
