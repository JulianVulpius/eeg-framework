from django.contrib.contenttypes.models import ContentType
from django.test import TestCase

from eeg_api.models import (
    Enrolment, EntityMetaDataRegistry, Event, EventGallery, EventGroup, EventGroupPageGroup, EventGroupPageGroupDevice,
    EventPageGroup, EventRole, EventStaffAssignment, EventSubjectAssignment, MediaAsset, MetaDataGroupInstance, Role,
    Session, SubjectProfile,
)
from eeg_api.services.forms.answer_values import upsert_metadata_values
from eeg_api.services.participants import enrolment
from eeg_api.tests.accounts.test_own_entries import FOREIGN_WORDS, OWN_WORDS, READS, ROWS, SESSION_DATA, TwoPeopleFixture, body_of
from eeg_api.tests.api_routes import api_routes, send
from eeg_api.tests.fixtures import login, make_user

RUNS_THE_STUDY = {'studies': 'edit', 'sessions': 'edit'}


class TwoStudiesFixture(TwoPeopleFixture):

    def foreign_phase(self):
        self.elsewhere = Event.objects.create(name='fremd-studie')
        group = EventGroup.objects.create(event=self.elsewhere, name='fremd-gruppe')
        EventPageGroup.objects.create(event=self.elsewhere, page_group=self.intro)
        phase = EventGroupPageGroup.objects.create(event_group=group, page_group=self.intro)
        self.plan_device(phase)
        return phase

    def setUp(self):
        super().setUp()
        self.boss = login(make_user('chefin', ['admin']))

    def helper(self, name, permissions=None, **levels):
        role = Role.objects.create(name=f'Rolle {name}', permissions=permissions) if permissions else None
        user = make_user(name, roles=[role] if role else [])
        for word, rights in levels.items():
            event = {'here': self.event, 'there': self.elsewhere}[word]
            study_role = EventRole.objects.create(event=event, name=f'{word} {name}', permissions=rights)
            EventStaffAssignment.objects.create(user=user, role=study_role)
        return login(user)

    def seen(self, client):
        found = {}
        for word, address in (('studies', 'events'), ('sessions', 'sessions'), ('subjects', 'subjects')):
            answer = client.get(f'/api/{address}/')
            text = body_of(answer)
            found[word] = answer.status_code if answer.status_code != 200 else ''.join(
                letter for letter, pattern in (('E', r'Test Study|eigen-kennung'), ('F', 'fremd')) if self.contains(text, pattern))
        return found

    @staticmethod
    def contains(text, pattern):
        return any(word in text for word in pattern.split('|'))


class SeparateStudiesTests(TwoStudiesFixture, TestCase):

    def setUp(self):
        super().setUp()
        self.hiwi = self.helper('hiwi', here=RUNS_THE_STUDY)
        self.fill_the_other_study()

    def fill_the_other_study(self):
        self.extra_forms = []
        for owner in (self.elsewhere, EventGroupPageGroupDevice.objects.get(phase__event_group__event=self.elsewhere)):
            form = MetaDataGroupInstance.objects.create(group=self.extra, content_type=ContentType.objects.get_for_model(owner),
                                                        object_id=owner.pk, creation_source='MANUAL')
            upsert_metadata_values(form, [{'definition': self.extra.definitions.get().id, 'value': 'fremd-zusatz'}])
            self.extra_forms.append(form)
        EntityMetaDataRegistry.objects.create(target_table=ContentType.objects.get_for_model(Event), allowed_category=self.extra.category)
        EventGallery.objects.create(event=self.elsewhere, media=MediaAsset.objects.create(file='assets/bild.png'))
        self.link = enrolment.create(self.elsewhere, None, 30, [], 'fremd-einwilligung')

    def test_no_address_names_anything_of_the_other_study(self):
        asked = [route.path for route in api_routes() if 'get' in route.methods and not route.params]
        for address in (*asked, *SESSION_DATA, *(f'{path}?event={{event}}' for path in (
                '/api/events/{event}/roadmap/', '/api/enrolments/', '/api/import/answers/template/',
                '/api/event-management/groups/', '/api/event-management/subject-assignments/')),
                '/api/import/table-forms/template/?model=event&group_id={form}', '/api/metadata/table-forms/?model=event',
                f'/api/import/session-forms/template/?event={{event}}&group_id={self.extra.id}'):
            for study in (self.event, self.elsewhere):
                url = address.replace('/{event}/', f'/{study.id}/').format(event=study.id, form=self.extra.id)
                with self.subTest(url):
                    self.assertNotRegex(body_of(self.hiwi.get(url)), FOREIGN_WORDS)
        self.assertEqual(self.hiwi.get('/api/auth/me/').data['own_studies'], ['studies', 'sessions', 'subjects'])

    def test_the_own_study_is_complete(self):
        self.assertEqual(self.seen(self.hiwi), {'studies': 'E', 'sessions': 'E', 'subjects': 'E'})
        self.assertEqual(self.seen(self.boss), {'studies': 'EF', 'sessions': 'EF', 'subjects': 'EF'})
        for part, event in (('groups', 'event'), ('subject-assignments', 'event'), ('device-pool', 'event'), ('roles', 'event'),
                            ('staff-assignments', 'event'), ('phase-device-configs', 'phase__event_group__event')):
            url = f'/api/event-management/{part}/'
            mine = self.hiwi.get(url).data
            self.assertTrue(mine, part)
            self.assertEqual(mine, self.boss.get(url, {event: self.event.id}).data, part)

    def test_nothing_of_the_other_study_opens_by_its_number(self):
        numbers = {'events': self.elsewhere.id, 'event-groups': self.elsewhere.groups.get().id,
                   'event-gallery': self.elsewhere.gallery.get().id, 'event-device-pool': self.elsewhere.device_pool.get().id,
                   'event-subject-assignments': self.elsewhere.subject_assignments.get().id,
                   'phase-device-configs': EventGroupPageGroupDevice.objects.get(phase__event_group__event=self.elsewhere).id,
                   **{path: self.foreign[row].pk for path, row in ROWS.items()}}
        for route in api_routes():
            if route.basename in numbers and 'pk' in route.params:
                for method in route.methods:
                    url = route.url(pk=numbers[route.basename])
                    with self.subTest(f'{method} {url}'):
                        self.assertIn(send(self.hiwi, method, url).status_code, (403, 404))
        for form in (*self.foreign['forms'], *self.extra_forms):
            self.assertEqual(self.hiwi.get(f'/api/metadata-instances/{form.id}/').status_code, 404)
        self.assertEqual([self.hiwi.get(person['recording'].file.url).status_code for person in (self.own, self.foreign)], [200, 403])
        self.assertEqual(self.hiwi.get('/media/recordings/nicht-in-der-datenbank.csv').status_code, 403)
        self.assertEqual(self.hiwi.post(f'/api/enrolments/{self.link.pk}/end/').status_code, 403)
        self.assertEqual(Enrolment.objects.get().valid_until, self.link.valid_until)

    def test_the_dialog_before_deleting_counts_the_other_study_but_does_not_name_it(self):
        for address in (f'page-groups/{self.intro.id}', f'device-models/{self.device.id}', f'metadata/groups/{self.extra.id}',
                        f'components/{self.block.id}'):
            url = f'/api/{address}/delete-preview/'
            with self.subTest(url):
                self.assertNotRegex(body_of(self.hiwi.get(url)), FOREIGN_WORDS)
                self.assertEqual(*([(entry['model'], entry['count']) for key in ('blocked_by', 'will_delete', 'will_unlink')
                                    for entry in client.get(url).data[key]] for client in (self.hiwi, self.boss)))

    def test_a_subject_of_both_studies_shows_only_the_sessions_of_the_own_one(self):
        EventSubjectAssignment.objects.create(event=self.event, subject=self.foreign['subject'], group=self.group_a)
        here = Session.objects.create(subject=self.foreign['subject'], phase=self.phase_a_intro, start_datetime=self.own['session'].start_datetime)
        self.assertEqual(self.seen(self.hiwi)['subjects'], 'EF')
        found = self.hiwi.get('/api/sessions/', {'subject': self.foreign['subject'].id}).data
        self.assertEqual([row['id'] for row in found], [here.id])
        assigned = self.hiwi.get('/api/event-management/subject-assignments/', {'subject': self.foreign['subject'].id}).data
        self.assertEqual([row['event'] for row in assigned], [self.event.id])
        preview = self.hiwi.get(f"/api/subjects/{self.foreign['subject'].id}/delete-preview/")
        self.assertNotIn('fremd-studie', body_of(preview))


class StudyRoleWorkTests(TwoStudiesFixture, TestCase):

    def test_new_subjects_get_a_free_identifier_and_join_the_own_study(self):
        SubjectProfile.objects.create(identifier='P-007')
        for name, rights in (('leitung', RUNS_THE_STUDY), ('planung', {'studies': 'edit'}), ('zuordnung', {'studies.subjects': 'edit'}),
                             ('messung', {'sessions': 'edit'})):
            client = self.helper(name, here=rights)
            with self.subTest(name):
                identifier = client.get('/api/subjects/next-identifier/', {'like': 'P-001'}).data['identifier']
                self.assertFalse(SubjectProfile.objects.filter(identifier=identifier).exists())
                made = client.post('/api/subjects/', {'identifier': identifier}, format='json')
                self.assertEqual(made.status_code, 201, made.data)
                self.assertIn(identifier, [row['identifier'] for row in client.get('/api/subjects/').data])
                places = {place.id: client.post('/api/event-management/subject-assignments/', {
                    'event': place.id, 'subject': made.data['id'], 'group': None}, format='json').status_code
                    for place in (self.elsewhere, self.event)}
                self.assertEqual(places, {self.elsewhere.id: 403, self.event.id: 201})
        self.assertEqual(self.helper('leser', here={'studies': 'view'}).post('/api/subjects/', {'identifier': 'X-1'}).status_code, 403)
        planner = self.helper('planer', permissions={'studies': 'edit'})
        self.assertEqual(planner.post('/api/subjects/', {'identifier': 'X-1'}, format='json').status_code, 403)

    def test_a_foreign_subject_does_not_join_through_its_number(self):
        client, pair = self.helper('hiwi', here=RUNS_THE_STUDY), {'event': self.event.id, 'subject': self.foreign['subject'].id}
        self.assertEqual(client.post('/api/event-management/subject-assignments/', pair, format='json').status_code, 403)
        self.assertEqual(client.post('/api/subjects/', {'identifier': 'fremd-kennung'}, format='json').status_code, 400)

    def test_a_role_for_one_group_shows_the_sessions_and_subjects_of_that_group(self):
        other = SubjectProfile.objects.create(identifier='gruppe-b')
        EventSubjectAssignment.objects.create(event=self.event, subject=other, group=self.group_b)
        in_b = self.make_session(phase=self.phase_b_intro, subject=other)
        user = make_user('nurb')
        role = EventRole.objects.create(event=self.event, name='Nur B', permissions={'sessions': 'edit'})
        EventStaffAssignment.objects.create(user=user, role=role, event_group=self.group_b)
        client = login(user)
        self.assertEqual([row['id'] for row in client.get('/api/sessions/').data], [in_b.id])
        self.assertEqual({row['identifier'] for row in client.get('/api/subjects/').data}, {'gruppe-b', 'S001'})
        for rows in (client.get('/api/event-management/subject-assignments/').data,
                     client.get(f'/api/take-home/overview/?event={self.event.id}').data['rows']):
            self.assertEqual({row['group'] for row in rows}, {self.group_b.id})

    def test_the_practice_study_stays_open_beside_the_own_study(self):
        client = self.helper('hiwi', here=RUNS_THE_STUDY)
        practice = client.post('/api/tutorial/practice/').data['practice']['event']['id']
        self.assertEqual({row['id'] for row in client.get('/api/events/').data}, {self.event.id, practice})
        self.assertEqual({row['subject_identifier'] for row in client.get('/api/sessions/').data}, {'eigen-kennung', 'UEB-hiwi-2'})
        self.assertEqual(client.get(f'/api/events/{practice}/roadmap/').status_code, 200)


class MixedRightsTests(TwoStudiesFixture, TestCase):

    def test_a_role_of_the_account_opens_all_studies_and_a_study_role_only_adds(self):
        everything, nothing = {'studies': 'EF', 'sessions': 'EF', 'subjects': 'EF'}, {'studies': 403, 'sessions': 403, 'subjects': 403}
        for number, (permissions, levels, expected) in enumerate((
                (None, {'here': {'sessions': 'edit'}}, {'studies': 'E', 'sessions': 'E', 'subjects': 'E'}),
                (None, {'here': {'studies': 'edit'}}, {'studies': 'E', 'sessions': 403, 'subjects': 'E'}),
                (None, {'here': {'studies.general': 'edit'}}, {'studies': 'E', 'sessions': 403, 'subjects': ''}),
                (None, {'here': {'sessions': 'view'}, 'there': {'studies': 'view'}}, {'studies': 'EF', 'sessions': 'E', 'subjects': 'EF'}),
                (None, {'here': {'sessions': 'view'}, 'there': {'sessions': 'view'}}, everything),
                ({'masterdata': 'edit'}, {}, nothing),
                ({'masterdata': 'edit'}, {'here': RUNS_THE_STUDY}, {'studies': 'E', 'sessions': 'E', 'subjects': 'E'}),
                ({'studies': 'view'}, {'here': RUNS_THE_STUDY}, {**everything, 'sessions': 'E'}),
                ({'sessions': 'view'}, {'here': RUNS_THE_STUDY}, everything),
                ({'reports': 'view'}, {'here': RUNS_THE_STUDY}, everything),
                ({'export': 'view'}, {'here': RUNS_THE_STUDY}, everything),
                ({'addons': 'view'}, {'here': RUNS_THE_STUDY}, {'studies': 'EF', 'sessions': 'E', 'subjects': 'E'}),
                ({'sessions': 'edit', 'sessions.own': True}, {'here': {'sessions': 'view'}}, {**everything, 'sessions': 'E'}),
                ({'subjects': 'edit', 'subjects.own': True}, {'here': RUNS_THE_STUDY}, {'studies': 'EF', 'sessions': 'E', 'subjects': 'E'}),
        )):
            with self.subTest(permissions=permissions, levels=levels):
                self.assertEqual(self.seen(self.helper(f'konto{number}', permissions, **levels)), expected)

    def test_who_evaluates_only_the_own_study_has_a_role_with_own_entries_beside_the_study_role(self):
        reads = {**READS, 'studies': 'none', 'biosignals': 'view', 'sessions': 'view', 'sessions.own': True, 'subjects': 'view',
                 'subjects.own': True}
        client = self.helper('auswertung', reads, here={'sessions': 'view'})
        for address in SESSION_DATA:
            for study, words in ((self.event, OWN_WORDS), (self.elsewhere, None)):
                url = address.format(event=study.id)
                with self.subTest(url):
                    text = body_of(client.get(url))
                    self.assertNotRegex(text.replace('fremd-studie', '').replace('fremd-gruppe', ''), FOREIGN_WORDS)
                    if words:
                        self.assertRegex(text, words)

    def test_reading_one_study_is_no_right_to_hand_out_in_another(self):
        client = self.helper('hiwi', here={'sessions': 'view'}, there={'studies.roles': 'edit'})
        role = {'name': 'Mehr', 'permissions': {'sessions': 'view'}}
        self.assertEqual(client.post('/api/event-management/roles/', {**role, 'event': self.elsewhere.id}, format='json').status_code, 400)
