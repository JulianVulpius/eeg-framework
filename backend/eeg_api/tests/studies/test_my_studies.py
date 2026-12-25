from datetime import timedelta

from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (
    Event, EventGroup, EventGroupPageGroup, EventRole, EventStaffAssignment, MetaDataGroup, MetaDataGroupInstance,
    PageGroup, Recording, Session, SubjectProfile,
)
from eeg_api.tests.fixtures import login, make_user

MINE = '/api/events/mine/'


class MyStudiesTests(TestCase):

    def setUp(self):
        self.user = make_user('anna', ['experimenter'])
        self.other = make_user('ben', ['experimenter'])
        self.client_ = login(self.user)

    def study(self, name, owner, days_ago, **extra):
        event = Event.objects.create(name=name, created_by=owner, **extra)
        moment = timezone.now() - timedelta(days=days_ago)
        Event.objects.filter(pk=event.pk).update(created_at=moment, changed_at=moment)
        return event

    def session(self, event, days_ago):
        group = EventGroup.objects.create(event=event, name='G')
        phase = EventGroupPageGroup.objects.create(event_group=group, page_group=PageGroup.objects.create(name='Termin'))
        subject = SubjectProfile.objects.create(identifier=f'S-{event.pk}')
        session = Session.objects.create(phase=phase, subject=subject, start_datetime=timezone.now())
        self.at(session, days_ago)
        return session

    def at(self, row, days_ago):
        moment = timezone.now() - timedelta(days=days_ago)
        type(row).objects.filter(pk=row.pk).update(created_at=moment, changed_at=moment)

    def names(self, client=None):
        answer = (client or self.client_).get(MINE)
        self.assertEqual(answer.status_code, 200, answer.data)
        return answer.data['own'], [row['name'] for row in answer.data['studies']]

    def test_own_studies_come_first_by_last_activity(self):
        self.study('Alt', self.user, 90)
        busy = self.study('Alt, aber heute gemessen', self.user, 80)
        self.study('Neu', self.user, 10)
        self.study('Fremd', self.other, 1)
        self.assertEqual(self.names(), (True, ['Neu', 'Alt, aber heute gemessen', 'Alt']))
        session = self.session(busy, 5)
        self.assertEqual(self.names()[1], ['Alt, aber heute gemessen', 'Neu', 'Alt'])
        self.at(session, 40)
        self.assertEqual(self.names()[1][0], 'Neu')
        self.at(Recording.objects.create(session=session, file='a.xdf'), 2)
        self.assertEqual(self.names()[1][0], 'Alt, aber heute gemessen')

    def test_an_answer_counts_as_activity(self):
        old, new = self.study('Alt', self.user, 90), self.study('Neu', self.user, 10)
        session = self.session(old, 60)
        self.assertEqual(self.names()[1], [new.name, old.name])
        MetaDataGroupInstance.objects.create(
            group=MetaDataGroup.objects.create(name='F'), content_type=ContentType.objects.get_for_model(Session),
            object_id=session.pk)
        self.assertEqual(self.names()[1], [old.name, new.name])

    def test_staff_counts_as_own_while_the_task_is_valid(self):
        event = self.study('Mitarbeit', self.other, 5)
        self.study('Fremd', self.other, 1)
        role = EventRole.objects.create(event=event, name='Versuchsleitung')
        task = EventStaffAssignment.objects.create(role=role, user=self.user)
        self.assertEqual(self.names(), (True, ['Mitarbeit']))
        task.valid_until = timezone.localdate() - timedelta(days=1)
        task.save()
        self.assertEqual(self.names(), (False, ['Fremd', 'Mitarbeit']))

    def test_practice_study_stays_at_the_end(self):
        self.study('Übung', self.user, 0, is_practice=True)
        self.study('Alt', self.user, 90)
        self.assertEqual(self.names()[1], ['Alt', 'Übung'])

    def test_nothing_of_a_study_that_the_role_does_not_show(self):
        self.study('Fremd', self.other, 1)
        subject = make_user('tim', ['subject'])
        answer = login(subject).get(MINE)
        self.assertTrue(answer.status_code == 403 or answer.data['studies'] == [], answer.data)
