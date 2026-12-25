import datetime
from pathlib import Path

from django.test import TestCase

from eeg_api.models import AuditLogEntry, Event, EventRole, EventStaffAssignment, Role, SystemSettings
from eeg_api.models.system_settings import OPTIONAL_MODULES
from eeg_api.permissions import clean_role_permissions, effective_permissions, role_within
from eeg_api.services.accounts.accounts import get_profile
from eeg_api.tests.fixtures import StudyFixtureMixin, logged_in_client, login, make_user


class StudyRoleTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.other_event = Event.objects.create(name='Other Study')
        self.lead_role = EventRole.objects.create(event=self.event, name='Lead here', permissions={'studies': 'edit'})
        self.user = make_user('tom', ['experimenter'])
        EventStaffAssignment.objects.create(user=self.user, role=self.lead_role)
        self.client_tom = login(self.user)

    def test_study_role_adds_rights_only_in_its_study(self):
        ok = self.client_tom.patch(f'/api/events/{self.event.id}/', {'description': 'mine'}, format='json')
        self.assertEqual(ok.status_code, 200, ok.data)
        other = self.client_tom.patch(f'/api/events/{self.other_event.id}/', {'description': 'x'}, format='json')
        self.assertEqual(other.status_code, 403)
        new_group = self.client_tom.post('/api/event-management/groups/', {'event': self.event.id, 'name': 'C'}, format='json')
        self.assertEqual(new_group.status_code, 201, new_group.data)
        foreign = self.client_tom.post('/api/event-management/groups/', {'event': self.other_event.id, 'name': 'C'}, format='json')
        self.assertEqual(foreign.status_code, 403)
        self.assertEqual(self.client_tom.delete(f'/api/events/{self.event.id}/').status_code, 403)

    def test_group_role_only_for_its_group(self):
        runner_role = EventRole.objects.create(event=self.event, name='Runs A', permissions={'sessions': 'delete'})
        EventStaffAssignment.objects.create(user=self.user, role=runner_role, event_group=self.group_a)
        in_a = self.make_session(phase=self.phase_a_intro)
        in_b = self.make_session(phase=self.phase_b_intro)
        self.assertEqual(self.client_tom.delete(f'/api/sessions/{in_b.id}/?confirm=S001').status_code, 403)
        self.assertEqual(self.client_tom.delete(f'/api/sessions/{in_a.id}/?confirm=S001').status_code, 204)

    def test_nobody_hands_out_more_than_they_have(self):
        too_much = self.client_tom.post('/api/event-management/roles/', {
            'event': self.event.id, 'name': 'Boss', 'permissions': {'sessions': 'delete'}}, format='json')
        self.assertEqual(too_much.status_code, 400)
        fine = self.client_tom.post('/api/event-management/roles/', {
            'event': self.event.id, 'name': 'Helper', 'permissions': {'sessions': 'edit'}}, format='json')
        self.assertEqual(fine.status_code, 201, fine.data)
        wrong_area = logged_in_client().post('/api/event-management/roles/', {
            'event': self.event.id, 'name': 'X', 'permissions': {'users': 'edit'}}, format='json')
        self.assertEqual(wrong_area.status_code, 400)

    def test_me_lists_the_study_roles(self):
        me = self.client_tom.get('/api/auth/me/').data
        self.assertEqual(me['study_grants'][0]['event'], self.event.id)
        self.assertEqual(me['study_grants'][0]['levels'], {'studies': 'edit'})


class ViewAsRoleTests(TestCase):

    def test_admin_sees_the_app_as_one_role(self):
        admin = make_user('yara', ['admin'])
        client = login(admin)
        role = Role.objects.get(key='experimenter')
        started = client.post('/api/auth/view-as/', {'role': role.id}, format='json')
        self.assertEqual(started.status_code, 200, started.data)
        self.assertFalse(started.data['is_admin'])
        self.assertEqual(started.data['view_as']['name'], role.name)
        self.assertEqual(client.get('/api/users/').status_code, 403)
        self.assertEqual(client.get('/api/stimuli/').status_code, 200)
        ended = client.post('/api/auth/view-as/', {'role': None}, format='json')
        self.assertTrue(ended.data['is_admin'])
        self.assertEqual(client.get('/api/users/').status_code, 200)
        self.assertEqual(AuditLogEntry.objects.filter(action__in=['view_as_started', 'view_as_ended']).count(), 2)

        other = login(make_user('zoe', ['study_lead']))
        self.assertEqual(other.post('/api/auth/view-as/', {'role': role.id}, format='json').status_code, 403)


def role(name, **permissions):
    return Role.objects.create(name=name, permissions={key.replace('__', '.'): value for key, value in permissions.items()})


class EscalationTests(TestCase):
    def test_nobody_hands_out_more_than_they_have(self):
        keeper = make_user('keeper', roles=[role('Rollenpflege', roles='edit', studies='view')])
        self.assertEqual(role_within(keeper, {'studies': 'edit'}), 'studies')
        self.assertIsNone(role_within(keeper, {'studies': 'view'}))
        client = login(keeper)
        too_much = client.post('/api/roles/', {'name': 'Mehr', 'permissions': {'studies': 'edit'}}, format='json')
        self.assertIn(too_much.status_code, (400, 403), too_much.data)
        fine = client.post('/api/roles/', {'name': 'Gleich', 'permissions': {'studies': 'view'}}, format='json')
        self.assertEqual(fine.status_code, 201, fine.data)

    def test_roles_are_not_only_for_administrators(self):
        keeper = login(make_user('keeper', roles=[role('Rollenpflege', roles='delete', studies='edit')]))
        created = keeper.post('/api/roles/', {'name': 'Studien', 'permissions': {'studies': 'edit'}}, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        self.assertIn(keeper.delete(f"/api/roles/{created.data['id']}/").status_code, (200, 204))

    def test_unknown_areas_and_levels_are_refused(self):
        with self.assertRaises(ValueError):
            clean_role_permissions({'studies': 'everything'})
        with self.assertRaises(ValueError):
            clean_role_permissions({'nothing': 'view'})


class ValidityTests(StudyFixtureMixin, TestCase):
    def test_an_ended_role_gives_nothing(self):
        stimuli = role('Stimuli', stimuli='edit')
        user = make_user('temp', roles=[stimuli])
        profile = get_profile(user)
        profile.role_valid_until = {str(stimuli.id): (datetime.date.today() - datetime.timedelta(days=1)).isoformat()}
        profile.save()
        self.assertEqual(effective_permissions(type(user).objects.get(pk=user.pk))['levels']['stimuli'], 'none')
        profile.role_valid_until = {str(stimuli.id): datetime.date.today().isoformat()}
        profile.save()
        self.assertEqual(effective_permissions(type(user).objects.get(pk=user.pk))['levels']['stimuli'], 'edit')

    def test_an_ended_study_role_gives_nothing(self):
        user = make_user('assist', roles=[role('Lesen', studies='view')])
        here = EventRole.objects.create(event=self.event, name='Leitung', permissions={'studies': 'edit'})
        EventStaffAssignment.objects.create(user=user, role=here,
                                            valid_until=datetime.date.today() - datetime.timedelta(days=1))
        client = login(user)
        self.assertEqual(client.patch(f'/api/events/{self.event.id}/', {'name': 'X'}, format='json').status_code, 403)

    def test_the_rights_overview_of_an_account(self):
        stimuli = role('Stimuli', stimuli='edit')
        person = make_user('person', roles=[stimuli])
        admin = login(make_user('admin', role_keys=['admin']))
        answer = admin.get(f'/api/users/{person.id}/rights/')
        self.assertEqual(answer.status_code, 200, answer.data)
        self.assertFalse(answer.data['is_admin'])
        self.assertEqual(answer.data['levels']['stimuli'], 'edit')
        self.assertEqual([r['name'] for r in answer.data['roles']], ['Stimuli'])


TASKS = Path(__file__).resolve().parents[4] / 'frontend' / 'src' / 'addons' / 'tasks'


class HiddenModulesTests(TestCase):
    def setUp(self):
        self.admin = login(make_user('admin', role_keys=['admin']))

    def test_the_lab_hides_parts_and_every_browser_learns_it(self):
        self.assertEqual(self.admin.get('/api/auth/me/').data['app_settings']['hidden_modules'], [])
        answer = self.admin.put('/api/admin/settings/', {'hidden_modules': ['heartrate', 'biosignals', 'heartrate']},
                                format='json')
        self.assertEqual(answer.status_code, 200, answer.data)
        self.assertEqual(answer.data['hidden_modules'], ['biosignals', 'heartrate'])
        experimenter = login(make_user('anna', role_keys=['experimenter']))
        self.assertEqual(experimenter.get('/api/auth/me/').data['app_settings']['hidden_modules'], ['biosignals', 'heartrate'])
        self.assertEqual(experimenter.get('/api/device-models/').status_code, 200)

    def test_only_known_parts_and_only_with_the_right_to_the_settings(self):
        self.assertEqual(self.admin.put('/api/admin/settings/', {'hidden_modules': ['studies']}, format='json').status_code, 400)
        self.assertEqual(self.admin.put('/api/admin/settings/', {'hidden_modules': 'heartrate'}, format='json').status_code, 400)
        experimenter = login(make_user('anna', role_keys=['experimenter']))
        self.assertEqual(experimenter.put('/api/admin/settings/', {'hidden_modules': ['heartrate']}, format='json').status_code, 403)
        self.assertEqual(SystemSettings.load().hidden_modules, [])

    def test_the_optional_parts_are_the_ones_of_the_page(self):
        page = (TASKS.parents[1] / 'utils' / 'accounts' / 'modules.js').read_text(encoding='utf-8')
        for module in OPTIONAL_MODULES:
            self.assertIn(f"id: '{module}'", page)
