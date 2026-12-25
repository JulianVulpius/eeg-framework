from django.contrib.contenttypes.models import ContentType
from django.core.files.base import ContentFile
from django.test import TestCase

from eeg_api.models import (
    EntityMetaDataRegistry, EventGallery, Manufacturer, MediaAsset, MetaDataDefinition, MetaDataGroup,
    MetaDataGroupCategory, MetaDataGroupDefinition, MetaDataGroupInstance,
)
from .fixtures import StudyFixtureMixin, TempMediaMixin


class PaginationTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        for i in range(5):
            Manufacturer.objects.create(name=f'Maker {i}')

    def test_lists_stay_plain_arrays_without_parameters(self):
        response = self.client.get('/api/manufacturers/')
        self.assertIsInstance(response.data, list)
        self.assertEqual(len(response.data), 5)

    def test_page_parameters_switch_pagination_on(self):
        response = self.client.get('/api/manufacturers/', {'page_size': 2})
        self.assertEqual(response.data['count'], 5)
        self.assertEqual(len(response.data['results']), 2)
        self.assertIsNotNone(response.data['next'])
        last = self.client.get('/api/manufacturers/', {'page_size': 2, 'page': 3})
        self.assertEqual(len(last.data['results']), 1)


class GalleryOrderTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def asset(self, name):
        asset = MediaAsset(media_type='IMAGE', original_filename=name)
        asset.file.save(name, ContentFile(b'img'), save=True)
        return asset

    def add(self, name):
        response = self.client.post('/api/event-gallery/', {'event': self.event.id, 'media': self.asset(name).id}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        return response.data['id']

    def test_new_files_go_to_the_end_and_can_be_reordered(self):
        first, second, third = self.add('a.png'), self.add('b.png'), self.add('c.png')
        listed = self.client.get('/api/event-gallery/', {'event': self.event.id}).data
        self.assertEqual([e['id'] for e in listed], [first, second, third])

        response = self.client.post('/api/event-gallery/reorder/',
                                    {'event': self.event.id, 'order': [third, first, second]}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual([e['id'] for e in response.data], [third, first, second])
        self.assertEqual(EventGallery.objects.get(id=third).display_order, 1)

    def test_reorder_needs_every_file_once(self):
        first, _second = self.add('a.png'), self.add('b.png')
        incomplete = self.client.post('/api/event-gallery/reorder/', {'event': self.event.id, 'order': [first]}, format='json')
        self.assertEqual(incomplete.status_code, 400)
        twice = self.client.post('/api/event-gallery/reorder/',
                                 {'event': self.event.id, 'order': [first, first]}, format='json')
        self.assertEqual(twice.status_code, 400)


class PosterStartScreenTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def test_blueprint_has_poster_only_when_switched_on(self):
        poster = MediaAsset(media_type='IMAGE', original_filename='poster.png')
        poster.file.save('poster.png', ContentFile(b'img'), save=True)
        self.event.poster = poster
        self.event.save()
        session_id = self.launch(self.group_a, self.intro).data['id']

        blueprint = self.client.get(f'/api/sessions/{session_id}/blueprint/').data
        self.assertIsNone(blueprint['event_poster'])

        patched = self.client.patch(f'/api/events/{self.event.id}/', {'show_poster_in_runner': True}, format='json')
        self.assertEqual(patched.status_code, 200, patched.data)
        blueprint = self.client.get(f'/api/sessions/{session_id}/blueprint/').data
        self.assertTrue(blueprint['event_poster'].endswith('.png'))


class MoreFormTablesTests(StudyFixtureMixin, TestCase):

    def test_hand_added_form_on_a_manufacturer(self):
        manufacturer = Manufacturer.objects.create(name='BrainCo')
        content_type = ContentType.objects.get_for_model(Manufacturer)
        category = MetaDataGroupCategory.objects.create(name='Supplier info')
        EntityMetaDataRegistry.objects.create(target_table=content_type, allowed_category=category)
        form = MetaDataGroup.objects.create(name='Support contract', category=category)
        definition = MetaDataDefinition.objects.create(name='Contract until', expected_data_type='STRING')
        MetaDataGroupDefinition.objects.create(group=form, definition=definition, order=1)

        response = self.client.post('/api/metadata-instances/save-manual-instance/', {
            'content_type': content_type.id, 'object_id': manufacturer.id, 'group': form.id,
            'values': [{'definition': definition.id, 'value': '2027-12'}],
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        manufacturer.delete()
        self.assertFalse(MetaDataGroupInstance.objects.filter(content_type=content_type).exists())
