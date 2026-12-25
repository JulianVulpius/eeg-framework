from datetime import timedelta

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from eeg_api.models import (
    EventGroupPageGroup, EventSubjectAssignment, Manufacturer, Recording, Session, SubjectProfile,
)
from eeg_api.services.sessions.session_progress import session_status, session_statuses
from eeg_api.services.sessions.snapshots import build_session_snapshot
from eeg_api.tests.api_routes import send
from eeg_api.tests.fixture_studies import DemoDataCase
from eeg_api.tests.fixtures import StudyFixtureMixin, logged_in_client

ADDED_SESSIONS = 12
ALLOWED_GROWTH = 4
STREAM = {'id': 1, 'name': 'EEG', 'type': 'EEG', 'channels': ['Fz'], 'channel_count': 1, 'channel_format': 'float32'}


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
            Recording.objects.create(session=session, file=f'recordings/budget_{number}.xdf',
                                     metadata={'format': 'xdf', 'streams': [STREAM]})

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
            'Sitzungen zusammen laden (Beispiel: services/sessions/session_progress.load_progress_data).'))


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
