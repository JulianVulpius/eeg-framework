from datetime import timedelta

from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from eeg_api.models import (AuditLogEntry, Component, ComponentType, DeviceModel, Event, EventDeviceModel,
                            EventGroupPageGroup, EventGroupPageGroupDevice, EventRole, EventStaffAssignment,
                            EventSubjectAssignment, Page, PageComponent, PageGroup, PageGroupPage, Session,
                            SubjectProfile)
from eeg_api.services.copies import copy_name
from eeg_api.services.session_progress import session_status, session_statuses
from eeg_api.services.snapshots import build_session_snapshot
from eeg_api.views.client_errors import REPORT_LIMIT

from .api_routes import send
from .fixtures import StudyFixtureMixin, logged_in_client
from .test_auth import login, make_user
from .test_smoke_api import DemoDataCase

ADDED_SESSIONS = 12
ALLOWED_GROWTH = 4


class QueryBudgetTests(DemoDataCase):

    def count_queries(self):
        client = logged_in_client()
        counts = {}
        for label, path in self.reads():
            with CaptureQueriesContext(connection) as queries:
                response = send(client, 'get', path)
                if hasattr(response, 'streaming_content'):
                    b''.join(response.streaming_content)
            counts[label] = len(queries)
        return counts

    def grow(self):
        phases = list(EventGroupPageGroup.objects.filter(event_group__event=self.event).order_by('id'))
        for number in range(ADDED_SESSIONS):
            phase = phases[number % len(phases)]
            subject = SubjectProfile.objects.create(identifier=f'P-BUDGET-{number:02d}', firstname='A', lastname='B')
            EventSubjectAssignment.objects.create(event=self.event, subject=subject, group=phase.event_group)
            session = Session.objects.create(subject=subject, phase=phase,
                                             start_datetime=timezone.now() - timedelta(days=1))
            session.snapshot = build_session_snapshot(session)
            session.save(update_fields=['snapshot'])

    def test_queries_do_not_grow_with_the_number_of_sessions(self):
        before = self.count_queries()
        self.grow()
        after = self.count_queries()
        self.assertGreater(len(before), 100, 'Es wurden kaum Adressen gefunden - der Test prüft nichts.')
        problems = []
        for label, count in sorted(after.items()):
            if 'delete-preview' in label or 'delete_preview' in label:
                continue
            growth = count - before.get(label, count)
            if growth > ALLOWED_GROWTH:
                problems.append(f'{label}: {before[label]} -> {count} Abfragen (+{growth})')
        self.assertFalse(problems, (
            f'Diese Adressen fragen die Datenbank öfter, wenn die Studie {ADDED_SESSIONS} Sitzungen mehr hat - bei '
            'einigen hundert Sitzungen wird die Seite langsam:\n  ' + '\n  '.join(problems) +
            '\nUrsache ist fast immer eine Abfrage in einer Schleife über die Sitzungen. Die Daten vorher für alle '
            'Sitzungen zusammen laden (Beispiel: services/session_progress.load_progress_data).'))


class SessionStatusBulkTests(StudyFixtureMixin, TestCase):

    def test_bulk_state_equals_single_state(self):
        first = self.launch(self.group_a, self.intro).json()['id']
        other = SubjectProfile.objects.create(identifier='P-002', firstname='C', lastname='D')
        EventSubjectAssignment.objects.create(event=self.event, subject=other, group=self.group_a)
        second = self.make_session(phase=self.phase_a_rec, subject=other).pk
        sessions = list(Session.objects.filter(pk__in=[first, second])
                        .prefetch_related('recordings', 'device_instances', 'document_confirmations'))
        bulk = session_statuses(sessions)
        self.assertEqual(set(bulk), {first, second})
        for session in sessions:
            self.assertEqual(bulk[session.pk], session_status(session))

    def test_no_sessions_no_queries(self):
        with CaptureQueriesContext(connection) as queries:
            self.assertEqual(session_statuses([]), {})
        self.assertEqual(len(queries), 0)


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
        from .test_iteration12 import ADDON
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


class ClientErrorTests(TestCase):

    def setUp(self):
        cache.clear()
        self.client = login(make_user('tablet', role_keys=['experimenter']))

    def report(self, **fields):
        return self.client.post('/api/client-errors/', fields, format='json')

    def test_a_report_becomes_one_log_line(self):
        with self.assertLogs('eeg_api.browser', level='WARNING') as logs:
            response = self.report(message='x is undefined\nERROR fake line', source='vue', info='render',
                                   path='/sessions/runner', stack='at a\n  at b', extra='ignored')
        self.assertEqual(response.status_code, 204)
        self.assertEqual(len(logs.output), 1)
        line = logs.output[0]
        self.assertIn('Browser error (vue) at /sessions/runner, user tablet: x is undefined ERROR fake line', line)
        self.assertNotIn('\n', line)
        self.assertNotIn('ignored', line)

    def test_long_and_strange_values_are_cut_or_dropped(self):
        with self.assertLogs('eeg_api.browser', level='WARNING') as logs:
            self.report(message='m' * 5000, stack={'a': 1}, source=['x'], path=True)
        self.assertLess(len(logs.output[0]), 900)
        self.assertIn('(unknown) at ?', logs.output[0])
        with self.assertNoLogs('eeg_api.browser', level='WARNING'):
            self.assertEqual(self.report(message='').status_code, 204)
            self.assertEqual(self.report(message={'a': 1}).status_code, 204)
            self.assertEqual(self.client.post('/api/client-errors/', ['x'], format='json').status_code, 400)

    def test_only_a_limited_number_of_reports_is_written(self):
        with self.assertLogs('eeg_api.browser', level='WARNING') as logs:
            for number in range(REPORT_LIMIT + 5):
                self.assertEqual(self.report(message=f'error {number}').status_code, 204)
        self.assertEqual(len(logs.output), REPORT_LIMIT)

    def test_reporting_needs_a_login(self):
        self.assertIn(APIClient().post('/api/client-errors/', {'message': 'x'}, format='json').status_code, (401, 403))
