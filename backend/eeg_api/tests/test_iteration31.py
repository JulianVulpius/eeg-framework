import json

from django.test import TestCase

from eeg_api.models import (MetaDataCategory, MetaDataDefinition, MetaDataGroup, MetaDataGroupCategory,
                            MetaDataGroupDefinition, SystemSettings)
from eeg_api.services.backups import reminder_days

from .test_auth import login, make_user


class FormCopyAndCategoryTests(TestCase):
    def setUp(self):
        self.admin = make_user('chefin', role_keys=['admin'])
        self.category = MetaDataCategory.objects.create(name='Schlaf')
        self.kind = MetaDataGroupCategory.objects.create(name='Tagesform')
        self.form = MetaDataGroup.objects.create(name='Morgens', description='nach dem Aufstehen', category=self.kind)
        sleep = MetaDataDefinition.objects.create(name='Schlafdauer', expected_data_type='INTEGER', min_value=0,
                                                  max_value=16, category=self.category)
        mood = MetaDataDefinition.objects.create(name='Stimmung', expected_data_type='SCALE', min_value=1, max_value=5)
        MetaDataGroupDefinition.objects.create(group=self.form, definition=sleep, order=1, is_required=True)
        MetaDataGroupDefinition.objects.create(group=self.form, definition=mood, order=2, is_required=False)

    def test_a_copy_uses_the_same_questions_and_keeps_required(self):
        answer = login(self.admin).post(f'/api/metadata/groups/{self.form.id}/duplicate/')
        self.assertEqual(answer.status_code, 201, answer.data)
        self.assertEqual(answer.data['name'], 'Morgens (2)')
        copy = MetaDataGroup.objects.get(pk=answer.data['id'])
        links = list(MetaDataGroupDefinition.objects.filter(group=copy).order_by('order'))
        self.assertEqual([link.definition.name for link in links], ['Schlafdauer', 'Stimmung'])
        self.assertEqual([link.is_required for link in links], [True, False])
        self.assertEqual(MetaDataDefinition.objects.count(), 2)
        self.assertEqual(copy.description, 'nach dem Aufstehen')
        self.assertEqual(copy.category, self.kind)
        second = login(self.admin).post(f'/api/metadata/groups/{self.form.id}/duplicate/')
        self.assertEqual(second.data['name'], 'Morgens (3)')

    def test_only_editing_may_copy(self):
        answer = login(make_user('nur', role_keys=['analyst'])).post(f'/api/metadata/groups/{self.form.id}/duplicate/')
        self.assertEqual(answer.status_code, 403)
        self.assertEqual(login(self.admin).post('/api/metadata/groups/99999/duplicate/').status_code, 404)

    def test_the_category_travels_by_name(self):
        client = login(self.admin)
        data = json.loads(client.get(f'/api/metadata/groups/{self.form.id}/export/').content.decode('utf-8'))
        self.assertEqual([q['category'] for q in data['questions']], ['Schlaf', ''])
        MetaDataGroup.objects.all().delete()
        MetaDataDefinition.objects.all().delete()
        MetaDataCategory.objects.all().delete()
        answer = client.post('/api/metadata/form-import/', {'content': data}, format='json')
        self.assertEqual(answer.status_code, 201, answer.data)
        self.assertEqual(MetaDataDefinition.objects.get(name='Schlafdauer').category.name, 'Schlaf')
        self.assertEqual(MetaDataDefinition.objects.get(name='Stimmung').category.name, 'Aus Datei')
        self.assertEqual(MetaDataGroup.objects.get(name='Morgens').category.name, 'Tagesform')

    def test_a_form_without_category_stays_without_one(self):
        self.form.category = None
        self.form.save()
        answer = login(self.admin).post(f'/api/metadata/groups/{self.form.id}/duplicate/')
        self.assertIsNone(MetaDataGroup.objects.get(pk=answer.data['id']).category)
        self.assertEqual(MetaDataGroupCategory.objects.count(), 1)


class BackupReminderDaysTests(TestCase):
    def set(self, **values):
        current = SystemSettings.load()
        for key, value in values.items():
            setattr(current, key, value)
        current.save()

    def test_at_least_seven_days_and_twice_the_interval(self):
        self.set(auto_backup=True, auto_backup_days=1)
        self.assertEqual(reminder_days(), 7)
        self.set(auto_backup_days=14)
        self.assertEqual(reminder_days(), 28)
        self.set(auto_backup=False)
        self.assertEqual(reminder_days(), 7)

    def test_the_backup_page_says_it(self):
        self.set(auto_backup=True, auto_backup_days=10)
        answer = login(make_user('chefin', role_keys=['admin'])).get('/api/admin/backups/')
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(answer.data['reminder_days'], 20)
