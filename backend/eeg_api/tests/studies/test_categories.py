from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from eeg_api.models import (
    Component, ComponentCategory, ComponentType, EntityMetaDataRegistry, Location, LocationCategory, MetaDataGroup,
    MetaDataGroupCategory, SubjectProfile,
)
from eeg_api.tests.fixtures import TempMediaMixin, logged_in_client, login, make_user
from eeg_api.views.category import CATEGORY_MODEL_MAP


class CategoryUseTests(TestCase):
    def setUp(self):
        self.admin = make_user('chefin', role_keys=['admin'])
        self.daily = MetaDataGroupCategory.objects.create(name='Tagesform')
        self.person = MetaDataGroupCategory.objects.create(name='Angaben zur Person')
        MetaDataGroup.objects.create(name='Morgens', category=self.daily)
        MetaDataGroup.objects.create(name='Abends', category=self.daily)
        MetaDataGroup.objects.create(name='Ohne Kategorie')
        EntityMetaDataRegistry.objects.create(target_table=ContentType.objects.get_for_model(SubjectProfile),
                                              allowed_category=self.person)

    def test_the_page_list_counts_the_entries_of_each_category(self):
        answer = login(self.admin).get('/api/category/metadata-group/?used=1')
        self.assertEqual(answer.status_code, 200)
        used = {row['name']: row['used'] for row in answer.data}
        self.assertEqual(used, {'Tagesform': 2, 'Angaben zur Person': 0})

    def test_the_plain_list_has_no_count(self):
        answer = login(self.admin).get('/api/category/metadata-group/')
        self.assertNotIn('used', answer.data[0])
        one = login(self.admin).get(f'/api/category/metadata-group/{self.daily.id}/?used=1')
        self.assertNotIn('used', one.data)

    def test_every_kind_of_category_can_be_counted(self):
        LocationCategory.objects.create(name='Labor')
        Location.objects.create(name='Raum 1', category=LocationCategory.objects.get(name='Labor'))
        client = login(self.admin)
        for kind in CATEGORY_MODEL_MAP:
            answer = client.get(f'/api/category/{kind}/?used=1')
            self.assertEqual(answer.status_code, 200, kind)
        self.assertEqual(client.get('/api/category/location/?used=1').data[0]['used'], 1)

    def test_counting_needs_the_right_to_read_categories(self):
        nobody = make_user('gast', role_keys=[])
        self.assertIn(login(nobody).get('/api/category/metadata-group/?used=1').status_code, (403, 404))


class CategoriesRequiredTests(TempMediaMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.client = logged_in_client()
        self.text_type, _ = ComponentType.objects.get_or_create(identifier='TEXT_BLOCK', defaults={'name': 'Text block'})

    def create(self, **extra):
        return self.client.post('/api/components/', {
            'name': 'Hello', 'component_type': self.text_type.id, 'parameter': {'text': 'Hi'}, **extra}, format='json')

    def test_new_rows_need_a_category_when_switched_on(self):
        self.assertEqual(self.create().status_code, 201)
        old = Component.objects.create(name='Old', component_type=self.text_type, parameter={})
        self.client.put('/api/admin/settings/', {'categories_required': True}, format='json')

        missing = self.create()
        self.assertEqual(missing.status_code, 400)
        self.assertIn('category', missing.data)
        category = ComponentCategory.objects.create(name='Intro')
        self.assertEqual(self.create(category=category.id).status_code, 201)

        self.assertEqual(self.client.patch(f'/api/components/{old.id}/', {'description': 'x'},
                                           format='json').status_code, 200)
        self.assertEqual(self.client.patch(f'/api/components/{old.id}/', {'description': 'y', 'category': None},
                                           format='json').status_code, 400)

        upload = self.client.post('/api/media/assets/', {
            'file': SimpleUploadedFile('a.png', b'png'), 'media_type': 'IMAGE', 'original_filename': 'a.png'},
            format='multipart')
        self.assertEqual(upload.status_code, 201, upload.data)
