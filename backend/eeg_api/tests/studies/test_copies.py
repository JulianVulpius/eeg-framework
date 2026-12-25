from django.test import TestCase

from eeg_api.models import (
    AuditLogEntry, Component, ComponentType, DeviceModel, Event, EventDeviceModel, EventGroupPageGroup,
    EventGroupPageGroupDevice, EventRole, EventStaffAssignment, EventSubjectAssignment, Page, PageComponent,
    PageGroup, PageGroupPage, Session,
)
from eeg_api.services.studies.copies import copy_name
from eeg_api.tests.fixture_files import ADDON
from eeg_api.tests.fixtures import StudyFixtureMixin, login, make_user


class CopyTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.text_type = ComponentType.objects.get_or_create(identifier='TEXT_BLOCK', defaults={'name': 'Text'})[0]
        self.text = Component.objects.create(name='Begrüßung', component_type=self.text_type,
                                             description='Text', parameter={'text': '<p>Hallo</p>'})
        self.page = Page.objects.create(name='Start', scope='SUBJECT', description='erste Seite')
        self.other = Component.objects.create(name='Hinweis', component_type=self.text_type,
                                              parameter={'text': '<p>Achtung</p>'})
        PageComponent.objects.create(page=self.page, component=self.other, order=1)
        PageComponent.objects.create(page=self.page, component=self.text, order=2)
        PageGroupPage.objects.create(page_group=self.intro, page=self.page, order=1)

    def test_copy_names_take_the_first_free_number(self):
        self.assertEqual(copy_name(Component, 'Begrüßung'), 'Begrüßung (Kopie)')
        Component.objects.create(name='Begrüßung (Kopie)', component_type=self.text_type)
        self.assertEqual(copy_name(Component, 'Begrüßung'), 'Begrüßung (Kopie 2)')
        long_name = copy_name(Component, 'x' * 150)
        self.assertEqual(len(long_name), 150)
        self.assertTrue(long_name.endswith(' (Kopie)'))

    def test_component_copy_keeps_type_and_settings(self):
        response = self.client.post(f'/api/components/{self.text.id}/copy/')
        self.assertEqual(response.status_code, 201, response.data)
        copy = Component.objects.get(pk=response.data['id'])
        self.assertNotEqual(copy.pk, self.text.pk)
        self.assertEqual((copy.name, copy.component_type_id, copy.description, copy.parameter),
                         ('Begrüßung (Kopie)', self.text_type.id, 'Text', {'text': '<p>Hallo</p>'}))
        again = self.client.post(f'/api/components/{self.text.id}/copy/')
        self.assertEqual(again.data['name'], 'Begrüßung (Kopie 2)')

    def test_addon_copy_gets_its_own_results_form(self):
        addon_type = ComponentType.objects.get(identifier='ADDON')
        original = self.client.post('/api/components/', {'name': 'Reaktionstest', 'component_type': addon_type.id,
                                                        'parameter': {'html': ADDON}}, format='json')
        self.assertEqual(original.status_code, 201, original.data)
        response = self.client.post(f"/api/components/{original.data['id']}/copy/")
        self.assertEqual(response.status_code, 201, response.data)
        first, second = original.data['parameter'], response.data['parameter']
        self.assertEqual(second['checksum'], first['checksum'])
        self.assertNotEqual(second['metadata_group_id'], first['metadata_group_id'],
                            'Die Kopie eines Add-ons braucht ein eigenes Ergebnisformular.')
        self.assertFalse(set(second['outputs_map'].values()) & set(first['outputs_map'].values()))

    def test_page_copy_shares_the_building_blocks_in_order(self):
        response = self.client.post(f'/api/pages/{self.page.id}/copy/')
        self.assertEqual(response.status_code, 201, response.data)
        copy = Page.objects.get(pk=response.data['id'])
        self.assertEqual((copy.name, copy.scope, copy.description), ('Start (Kopie)', 'SUBJECT', 'erste Seite'))
        self.assertEqual(list(PageComponent.objects.filter(page=copy).values_list('component_id', 'order')),
                         [(self.other.id, 1), (self.text.id, 2)])
        self.assertEqual(Component.objects.count(), 2, 'Bausteine werden geteilt, nicht mitkopiert.')

    def test_page_group_copy_shares_the_pages(self):
        response = self.client.post(f'/api/page-groups/{self.intro.id}/copy/')
        self.assertEqual(response.status_code, 201, response.data)
        copy = PageGroup.objects.get(pk=response.data['id'])
        self.assertEqual(copy.name, 'Intro (Kopie)')
        self.assertEqual(list(PageGroupPage.objects.filter(page_group=copy).values_list('page_id', 'order')),
                         [(self.page.id, 1)])

    def test_study_copy_holds_the_design_but_no_subjects_or_sessions(self):
        device = DeviceModel.objects.create(name='Unicorn Hybrid Black')
        pool = EventDeviceModel.objects.create(event=self.event, device_model=device)
        EventGroupPageGroupDevice.objects.create(phase=self.phase_a_rec, device_from_pool=pool,
                                                 expected_channels=['Fz', 'Cz'])
        role = EventRole.objects.create(event=self.event, name='Assistenz', permissions={'sessions': 'edit'})
        helper = make_user('helper')
        EventStaffAssignment.objects.create(user=helper, role=role)
        self.launch(self.group_a, self.intro)

        response = self.client.post(f'/api/events/{self.event.id}/copy/', {}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        copy = Event.objects.get(pk=response.data['id'])
        self.assertEqual(copy.name, 'Test Study (Kopie)')
        self.assertEqual(response.data['copied'], {'groups': 2, 'phases': 4, 'devices': 1, 'device_configs': 1,
                                                   'roles': 1, 'forms': 0})
        design = lambda event: sorted(EventGroupPageGroup.objects.filter(event_group__event=event)
                                      .values_list('event_group__name', 'page_group__name', 'order'))
        self.assertEqual(design(copy), design(self.event))
        self.assertEqual(set(copy.page_groups.values_list('id', flat=True)),
                         set(self.event.page_groups.values_list('id', flat=True)))
        config = EventGroupPageGroupDevice.objects.get(phase__event_group__event=copy)
        self.assertEqual((config.expected_channels, config.device_from_pool.event_id, config.phase.page_group_id),
                         (['Fz', 'Cz'], copy.id, self.recording_a.id))
        self.assertEqual(list(copy.roles.values_list('name', 'permissions')), [('Assistenz', {'sessions': 'edit'})])
        self.assertEqual(EventSubjectAssignment.objects.filter(event=copy).count(), 0)
        self.assertEqual(Session.objects.filter(phase__event_group__event=copy).count(), 0)
        self.assertEqual(EventStaffAssignment.objects.filter(role__event=copy).count(), 0)
        self.assertEqual(Session.objects.filter(phase__event_group__event=self.event).count(), 1)
        self.assertEqual(EventSubjectAssignment.objects.filter(event=self.event).count(), 2)
        self.assertTrue(AuditLogEntry.objects.filter(action='study_copied', target_label__contains='(Kopie)').exists())

    def test_study_copy_with_a_name_and_refusals(self):
        named = self.client.post(f'/api/events/{self.event.id}/copy/', {'name': '  Folgestudie 2027 '}, format='json')
        self.assertEqual((named.status_code, named.data['name']), (201, 'Folgestudie 2027'))
        taken = self.client.post(f'/api/events/{self.event.id}/copy/', {'name': 'test study'}, format='json')
        self.assertEqual(taken.status_code, 400, taken.data)
        self.assertEqual(str(taken.data['error_code']), 'NAME_EXISTS')
        too_long = self.client.post(f'/api/events/{self.event.id}/copy/', {'name': 'x' * 151}, format='json')
        self.assertEqual(too_long.status_code, 400)
        nonsense = self.client.post(f'/api/events/{self.event.id}/copy/', {'name': ['a']}, format='json')
        self.assertEqual(nonsense.status_code, 400)
        practice = Event.objects.create(name='Übung', is_practice=True)
        refused = self.client.post(f'/api/events/{practice.id}/copy/', {}, format='json')
        self.assertEqual(refused.status_code, 400, refused.data)
        self.assertEqual(Event.objects.count(), 3)

    def test_copies_need_the_right_to_edit(self):
        experimenter = login(make_user('exp', role_keys=['experimenter']))
        for path in (f'/api/components/{self.text.id}/copy/', f'/api/pages/{self.page.id}/copy/',
                     f'/api/page-groups/{self.intro.id}/copy/', f'/api/events/{self.event.id}/copy/'):
            self.assertEqual(experimenter.post(path, {}, format='json').status_code, 403, path)
        local_lead = make_user('local-lead', role_keys=['experimenter'])
        role = EventRole.objects.create(event=self.event, name='Leitung hier', permissions={'studies': 'edit'})
        EventStaffAssignment.objects.create(user=local_lead, role=role)
        self.assertEqual(login(local_lead).post(f'/api/events/{self.event.id}/copy/', {}, format='json').status_code, 403)
        lead = login(make_user('lead', role_keys=['study_lead']))
        self.assertEqual(lead.post(f'/api/events/{self.event.id}/copy/', {}, format='json').status_code, 201)
        self.assertEqual(Event.objects.count(), 2)
