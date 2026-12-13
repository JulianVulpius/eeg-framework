from django.contrib.contenttypes.models import ContentType
from django.test import TestCase

from eeg_api.models import (EntityMetaDataRegistry, Location, LocationCategory, MetaDataGroup, MetaDataGroupCategory,
                            SubjectProfile)
from eeg_api.views.category import CATEGORY_MODEL_MAP

from .test_auth import login, make_user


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
