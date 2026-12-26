from datetime import timedelta
from unittest import mock

from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (
    DeviceModel, Event, EventDeviceModel, EventGroup, EventGroupPageGroup, EventSubjectAssignment, Page, PageGroup,
    PageGroupPage, Session, SubjectProfile,
)
from eeg_api.services.studies.roadmap import roadmap
from eeg_api.tests.fixture_studies import DemoDataCase
from eeg_api.tests.fixtures import logged_in_client, login, make_user


def states(data):
    return {step['key']: step['state'] for step in data['steps']}


def numbers(data, key):
    return {name: value for name, value in next(step for step in data['steps'] if step['key'] == key).items()
            if name not in ('key', 'state')}


class RoadmapTests(TestCase):

    def setUp(self):
        self.client = logged_in_client()
        self.event = Event.objects.create(name='Bachelorarbeit')

    def get(self):
        response = self.client.get(f'/api/events/{self.event.id}/roadmap/')
        self.assertEqual(response.status_code, 200, response.data)
        return response.data

    def finished(self, *sessions):
        done = {session.id for session in sessions}
        return mock.patch('eeg_api.services.studies.roadmap.session_statuses', lambda rows: {
            row.id: {'state': 'complete' if row.id in done else 'started'} for row in rows})

    def test_a_new_study_starts_with_its_design(self):
        data = self.get()
        self.assertEqual(data['event'], {'id': self.event.id, 'name': 'Bachelorarbeit', 'is_practice': False})
        self.assertEqual([step['key'] for step in data['steps']], ['design', 'subjects', 'devices', 'sessions', 'evaluate'])
        self.assertEqual(data['next'], 'design')
        self.assertEqual(states(data), {'design': 'next', 'subjects': 'open', 'devices': 'optional', 'sessions': 'open',
                                        'evaluate': 'open'})

    def test_the_study_grows_step_by_step(self):
        group_a = EventGroup.objects.create(event=self.event, name='A')
        group_b = EventGroup.objects.create(event=self.event, name='B')
        first, second, empty = (PageGroup.objects.create(name=name) for name in ('Termin 1', 'Termin 2', 'Leer'))
        page = Page.objects.create(name='Fragebogen', scope='SUBJECT')
        EventGroupPageGroup.objects.create(event_group=group_a, page_group=empty, order=3)

        data = self.get()
        self.assertEqual((data['next'], numbers(data, 'design')), ('design', {'groups': 2, 'phases': 0, 'empty_phases': 1,
                                                                             'empty_groups': 1}))

        for page_group in (first, second):
            PageGroupPage.objects.create(page_group=page_group, page=page, order=1)
        phases = [EventGroupPageGroup.objects.create(event_group=group, page_group=page_group, order=order)
                  for group in (group_a, group_b) for order, page_group in enumerate((first, second), start=1)]
        data = self.get()
        self.assertEqual((data['next'], numbers(data, 'design')), ('subjects', {'groups': 2, 'phases': 4, 'empty_phases': 1,
                                                                               'empty_groups': 0}))
        self.assertEqual(states(data)['design'], 'open', 'ein Termin ohne Seiten ist noch nicht erledigt')
        EventGroupPageGroup.objects.filter(page_group=empty).delete()
        self.assertEqual(states(self.get())['design'], 'done')
        spare = EventGroup.objects.create(event=self.event, name='C')
        self.assertEqual((states(self.get())['design'], numbers(self.get(), 'design')['empty_groups']), ('open', 1))
        spare.delete()

        subjects = [SubjectProfile.objects.create(identifier=f'S{number}') for number in range(3)]
        EventSubjectAssignment.objects.create(event=self.event, subject=subjects[0], group=group_a)
        EventSubjectAssignment.objects.create(event=self.event, subject=subjects[1], group=group_a)
        EventSubjectAssignment.objects.create(event=self.event, subject=subjects[2], group=None)
        data = self.get()
        self.assertEqual(data['next'], 'sessions')
        self.assertEqual(numbers(data, 'subjects'), {'assigned': 3, 'ungrouped': 1})
        self.assertEqual(numbers(data, 'sessions'), {'expected': 4, 'complete': 0, 'started': 0})
        self.assertEqual(states(data), {'design': 'done', 'subjects': 'open', 'devices': 'optional', 'sessions': 'next',
                                        'evaluate': 'open'}, 'jemand ohne Gruppe: noch offen, aber die Sitzungen gehen weiter')
        EventSubjectAssignment.objects.filter(subject=subjects[2]).delete()
        self.assertEqual(states(self.get())['subjects'], 'done')

        EventDeviceModel.objects.create(event=self.event, device_model=DeviceModel.objects.create(name='Unicorn'))
        self.assertEqual((states(self.get())['devices'], numbers(self.get(), 'devices')), ('done', {'pool': 1}))

        when = timezone.now() - timedelta(hours=1)
        a1, a2 = phases[0], phases[1]
        one = Session.objects.create(subject=subjects[0], phase=a1, start_datetime=when)
        running = Session.objects.create(subject=subjects[1], phase=a1, start_datetime=when)
        with self.finished(one):
            data = self.get()
        self.assertEqual(numbers(data, 'sessions'), {'expected': 4, 'complete': 1, 'started': 1})
        self.assertEqual((data['next'], states(data)['evaluate']), ('sessions', 'ready'),
                         'ab der ersten fertigen Sitzung lässt sich auswerten, die Sitzungen bleiben der nächste Schritt')

        rest = [Session.objects.create(subject=subject, phase=phase, start_datetime=when)
                for subject, phase in ((subjects[0], a2), (subjects[1], a2))]
        with self.finished(one, running, *rest):
            data = self.get()
        self.assertEqual(numbers(data, 'sessions'), {'expected': 4, 'complete': 4, 'started': 0})
        self.assertEqual(data['next'], 'evaluate')
        self.assertEqual(states(data), {'design': 'done', 'subjects': 'done', 'devices': 'done', 'sessions': 'done',
                                        'evaluate': 'next'})

    def test_sessions_of_other_studies_do_not_count(self):
        other = Event.objects.create(name='Andere Studie')
        group = EventGroup.objects.create(event=other, name='A')
        page_group = PageGroup.objects.create(name='Termin')
        PageGroupPage.objects.create(page_group=page_group, page=Page.objects.create(name='Seite', scope='SUBJECT'), order=1)
        phase = EventGroupPageGroup.objects.create(event_group=group, page_group=page_group, order=1)
        subject = SubjectProfile.objects.create(identifier='S9')
        EventSubjectAssignment.objects.create(event=other, subject=subject, group=group)
        Session.objects.create(subject=subject, phase=phase, start_datetime=timezone.now())
        data = roadmap(self.event)
        self.assertEqual(data['next'], 'design')
        self.assertEqual(numbers(data, 'sessions'), {'expected': 0, 'complete': 0, 'started': 0})

    def test_the_signpost_follows_the_rights_of_the_study(self):
        path = f'/api/events/{self.event.id}/roadmap/'
        self.assertEqual(self.client_class().get(path).status_code, 401, 'ohne Anmeldung')
        self.assertEqual(login(make_user('exp', role_keys=['experimenter'])).get(path).status_code, 200)
        self.assertEqual(self.client.post(path, {}, format='json').status_code, 405, 'der Wegweiser ändert nichts')
        self.assertEqual(self.client.get('/api/events/999999/roadmap/').status_code, 404)
        owner = make_user('owner', role_keys=['study_lead'])
        practice = Event.objects.create(name='Übung', is_practice=True, created_by=owner)
        stranger = login(make_user('stranger', role_keys=['study_lead']))
        self.assertEqual(stranger.get(f'/api/events/{practice.id}/roadmap/').status_code, 404)
        self.assertEqual(login(owner).get(f'/api/events/{practice.id}/roadmap/').data['event']['is_practice'], True)


class RoadmapDemoTests(DemoDataCase):

    def test_the_demo_study_is_in_the_middle_of_its_sessions(self):
        data = logged_in_client().get(f'/api/events/{self.event.id}/roadmap/').data
        self.assertEqual(states(data)['design'], 'done')
        self.assertEqual((states(data)['subjects'], numbers(data, 'subjects')['ungrouped']), ('open', 2))
        self.assertEqual(data['next'], 'sessions')
        assigned = EventSubjectAssignment.objects.filter(event=self.event)
        self.assertEqual(numbers(data, 'subjects'), {
            'assigned': assigned.values('subject').distinct().count(),
            'ungrouped': assigned.filter(group__isnull=True).count()})
        phases_of = {group.id: EventGroupPageGroup.objects.filter(event_group=group).count()
                     for group in self.event.groups.all()}
        expected = sum(phases_of[row.group_id] for row in assigned.exclude(group__isnull=True))
        sessions = numbers(data, 'sessions')
        self.assertEqual(sessions['expected'], expected)
        self.assertGreaterEqual(sessions['complete'], 1, 'die Demostudie hat fertige Sitzungen')
        self.assertLess(sessions['complete'], expected)
        self.assertEqual(states(data)['evaluate'], 'ready')
