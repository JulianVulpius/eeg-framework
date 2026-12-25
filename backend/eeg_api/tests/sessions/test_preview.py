from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from eeg_api.models import (
    Component, ComponentType, MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition, Page, PageComponent,
    PageGroup, PageGroupPage,
)


class PreviewTests(APITestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser('admin', 'admin@example.org', 'Geheim-12345')
        self.client.force_authenticate(self.admin)
        text_type = ComponentType.objects.get_or_create(identifier='TEXT_BLOCK', defaults={'name': 'Text'})[0]
        form_type = ComponentType.objects.get_or_create(identifier='METADATA_FORM', defaults={'name': 'Questionnaire'})[0]
        self.form = MetaDataGroup.objects.create(name='Befinden')
        question = MetaDataDefinition.objects.create(name='Stimmung', expected_data_type='INTEGER')
        MetaDataGroupDefinition.objects.create(group=self.form, definition=question, order=1)
        self.text = Component.objects.create(name='Hallo', component_type=text_type, parameter={'text': '<p>Hallo</p>'})
        self.questions = Component.objects.create(name='Fragen', component_type=form_type,
                                                  parameter={'metadata_group_id': self.form.pk})
        self.first = Page.objects.create(name='Erste Seite', scope='ALL')
        self.second = Page.objects.create(name='Zweite Seite', scope='ADMIN')
        PageComponent.objects.create(page=self.first, component=self.questions, order=2)
        PageComponent.objects.create(page=self.first, component=self.text, order=1)
        PageComponent.objects.create(page=self.second, component=self.text, order=1)
        self.group = PageGroup.objects.create(name='Termin')
        PageGroupPage.objects.create(page_group=self.group, page=self.second, order=2)
        PageGroupPage.objects.create(page_group=self.group, page=self.first, order=1)

    def test_an_appointment_shows_its_pages_and_components_in_their_order(self):
        data = self.client.get('/api/preview/', {'page_group': self.group.pk}).json()
        self.assertEqual((data['kind'], data['name']), ('page_group', 'Termin'))
        self.assertEqual([page['name'] for page in data['pages']], ['Erste Seite', 'Zweite Seite'])
        self.assertEqual([comp['name'] for comp in data['pages'][0]['components']], ['Hallo', 'Fragen'])
        self.assertEqual(data['pages'][1]['scope'], 'ADMIN')
        form = data['pages'][0]['components'][1]['form']
        self.assertEqual((form['group_name'], [d['name'] for d in form['definitions']]), ('Befinden', ['Stimmung']))

    def test_a_page_and_a_single_component_can_be_previewed_too(self):
        page = self.client.get('/api/preview/', {'page': self.first.pk}).json()
        self.assertEqual([p['name'] for p in page['pages']], ['Erste Seite'])
        single = self.client.get('/api/preview/', {'component': self.text.pk}).json()
        self.assertEqual(len(single['pages']), 1)
        self.assertEqual(single['pages'][0]['components'][0]['parameters'], {'text': '<p>Hallo</p>'})

    def test_unknown_or_unclear_requests_find_nothing(self):
        for params in ({}, {'page': 999999}, {'page': 'abc'}, {'page': self.first.pk, 'component': self.text.pk}):
            self.assertEqual(self.client.get('/api/preview/', params).status_code, 404, params)

    def test_nobody_previews_without_login_and_the_preview_changes_nothing(self):
        before = (PageComponent.objects.count(), PageGroupPage.objects.count())
        self.client.get('/api/preview/', {'page_group': self.group.pk})
        self.assertEqual((PageComponent.objects.count(), PageGroupPage.objects.count()), before)
        self.client.force_authenticate(None)
        self.assertIn(self.client.get('/api/preview/', {'page_group': self.group.pk}).status_code, (401, 403))
