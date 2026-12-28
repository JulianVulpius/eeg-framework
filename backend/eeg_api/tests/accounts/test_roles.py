import datetime
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (
    AuditLogEntry, BiosignalStream, DeviceModel, Event, EventDeviceModel, EventGroup, EventGroupPageGroup,
    EventGroupPageGroupDevice, EventRole, EventStaffAssignment, MetaDataGroup, MetaDataGroupInstance, Modality, Role,
    SystemSettings,
)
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

    def test_who_plans_the_devices_of_a_study_also_changes_their_settings(self):
        pool = EventDeviceModel.objects.create(event=self.event, device_model=DeviceModel.objects.create(name='Cap'))
        planned = EventGroupPageGroupDevice.objects.create(phase=self.phase_a_intro, device_from_pool=pool)
        settings = MetaDataGroupInstance.objects.create(
            group=MetaDataGroup.objects.create(name='Settings'), object_id=planned.id, creation_source='DEVICE_PHASE',
            content_type=ContentType.objects.get_for_model(planned))
        body = {'group': settings.group_id, 'values': []}
        for level, expected in (('edit', 200), ('view', 403)):
            self.lead_role.permissions = {'studies': 'edit', 'studies.phases': level}
            self.lead_role.save()
            for url, data in ((f'/api/metadata-instances/{settings.id}/', body),
                              (f'/api/event-management/phase-device-configs/{planned.id}/', {'expected_channels': []})):
                self.assertEqual(self.client_tom.patch(url, data, format='json').status_code, expected, (level, url))

    def test_a_study_role_reaches_only_the_pulse_values_of_its_own_study(self):
        self.lead_role.permissions = {'sessions': 'delete'}
        self.lead_role.save()
        client = login(make_user('ina'))
        EventStaffAssignment.objects.create(user=get_user_model().objects.get(username='ina'), role=self.lead_role)
        elsewhere = EventGroupPageGroup.objects.create(
            event_group=EventGroup.objects.create(event=self.other_event, name='Dort'), page_group=self.intro)
        kind, codes = Modality.objects.first(), {}
        for place, phase in (('here', self.phase_a_intro), ('there', elsewhere)):
            session = self.make_session(phase=phase)
            stream = BiosignalStream.objects.create(session=session, modality=kind, started_at=timezone.now())
            url = f'/api/biosignal-streams/{stream.id}/'
            codes[place] = [answer.status_code for answer in (
                client.post('/api/biosignal-streams/', {'session': session.id, 'modality': kind.id}, format='json'),
                client.post(f'{url}samples/', [], format='json'), client.patch(url, {'notes': 'x'}, format='json'),
                client.post(f'{url}stop/'), client.delete(url))]
        self.assertEqual(codes, {'here': [201, 201, 200, 200, 204], 'there': [403, 404, 404, 404, 404]})
        self.assertEqual(BiosignalStream.objects.filter(session__phase=elsewhere).count(), 1)
        for part_of_the_page in ('sessions', 'event-management/groups', 'event-management/subject-assignments'):
            self.assertEqual(client.get(f'/api/{part_of_the_page}/').status_code, 200, part_of_the_page)

    def test_the_same_task_twice_is_refused_in_plain_words(self):
        body = {'user': make_user('ina').id, 'role': self.lead_role.id, 'event_group': self.group_a.id}
        answers = [self.client.post('/api/event-management/staff-assignments/', body, format='json') for _ in range(2)]
        self.assertEqual([answer.status_code for answer in answers], [201, 400])
        self.assertEqual(answers[1].data, {'user': ['This account already has this role here.']})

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


class LastAdministratorTests(TestCase):

    def test_the_last_administrator_keeps_the_rights(self):
        admin = make_user('yara', ['admin'])
        client, stimuli = login(admin), role('Stimuli', stimuli='edit')
        address = f'/api/users/{admin.pk}/'
        self.assertEqual(client.patch(address, {'roles': [stimuli.pk]}, format='json').status_code, 400)
        resting = make_user('ruhend', ['admin'])
        resting.is_active = False
        resting.save()
        self.assertEqual(client.patch(address, {'roles': [stimuli.pk]}, format='json').status_code, 400)
        self.assertEqual(list(admin.profile.roles.values_list('key', flat=True)), ['admin'])
        second = make_user('zoe', ['admin'])
        self.assertEqual(client.patch(f'/api/users/{second.pk}/', {'is_active': False}, format='json').status_code, 200)
        self.assertEqual(client.patch(f'/api/users/{second.pk}/', {'is_active': True}, format='json').status_code, 200)
        self.assertEqual(client.patch(address, {'roles': [stimuli.pk]}, format='json').status_code, 200)


class ValidityTests(StudyFixtureMixin, TestCase):
    def test_the_end_of_a_role_is_stored_with_the_account(self):
        stimuli, other = role('Stimuli', stimuli='edit'), role('Orte', masterdata='view')
        user, client = make_user('gast'), login(make_user('yara', ['admin']))
        saved = client.patch(f'/api/users/{user.pk}/', {
            'roles': [stimuli.pk], 'role_valid_until': {str(stimuli.pk): '2020-01-31', str(other.pk): '2030-01-31'}}, format='json')
        self.assertEqual((saved.status_code, saved.data['role_valid_until']), (200, {str(stimuli.pk): '2020-01-31'}))
        self.assertEqual(login(user).get('/api/stimuli/').status_code, 403)
        client.patch(f'/api/users/{user.pk}/', {'roles': [stimuli.pk], 'role_valid_until': {str(stimuli.pk): None}}, format='json')
        self.assertEqual(login(user).get('/api/stimuli/').status_code, 200)

    def test_nobody_extends_the_end_of_their_own_role(self):
        accounts, stimuli = role('Konten', users='edit'), role('Stimuli', stimuli='edit')
        kim, chief = make_user('kim', roles=[accounts, stimuli]), login(make_user('yara', ['admin']))
        url, end = f'/api/users/{kim.pk}/', {str(stimuli.pk): '2030-01-31'}
        body = {'roles': [accounts.pk, stimuli.pk], 'role_valid_until': end}
        self.assertEqual(chief.patch(url, body, format='json').status_code, 200)
        manager = login(kim)
        self.assertEqual(manager.patch(url, {**body, 'last_name': 'Neu'}, format='json').status_code, 200)
        for ends in ({}, {str(stimuli.pk): '2031-01-31'}):
            self.assertEqual(manager.patch(url, {**body, 'role_valid_until': ends}, format='json').status_code, 403, ends)
        self.assertEqual(get_profile(kim).role_valid_until, end)

    def test_the_administrator_role_takes_no_end_that_would_not_count(self):
        chief, boss = login(make_user('yara', ['admin'])), make_user('chef', ['admin'])
        ends = {str(Role.objects.get(is_admin=True).pk): '2020-01-31'}
        self.assertEqual(chief.patch(f'/api/users/{boss.pk}/', {'role_valid_until': ends}, format='json').data['role_valid_until'], {})

    def test_the_audit_log_names_who_got_which_rights_until_when(self):
        stimuli, person, chief = role('Stimuli', stimuli='edit'), make_user('gast'), login(make_user('yara', ['admin']))
        chief.patch(f'/api/users/{person.pk}/', {'roles': [stimuli.pk]}, format='json')
        chief.patch(f'/api/users/{person.pk}/', {'role_valid_until': {str(stimuli.pk): '2030-01-31'}}, format='json')
        made = chief.post('/api/event-management/roles/', {'event': self.event.id, 'name': 'Hilfe', 'permissions': {'sessions': 'view'}},
                          format='json').data
        chief.patch(f"/api/event-management/roles/{made['id']}/", {'permissions': {'sessions': 'edit'}}, format='json')
        given = chief.post('/api/event-management/staff-assignments/', {
            'user': person.pk, 'role': made['id'], 'event_group': self.group_a.id, 'valid_until': '2030-02-28'}, format='json').data
        chief.patch(f"/api/event-management/staff-assignments/{given['id']}/", {'event_group': None, 'valid_until': None}, format='json')
        rights = AuditLogEntry.objects.filter(action__in=('user_changed', 'role_created', 'role_changed')).order_by('id')
        self.assertEqual([(entry.action, entry.target_label, entry.details) for entry in rights], [
            ('user_changed', 'gast', {'roles': {'before': [], 'after': ['Stimuli']}}),
            ('user_changed', 'gast', {'valid_until': {'before': {}, 'after': {'Stimuli': '2030-01-31'}}}),
            ('role_created', 'Hilfe (Test Study)', {'permissions': {'sessions': 'view'}}),
            ('role_changed', 'Hilfe (Test Study)', {'before': {'sessions': 'view'}, 'after': {'sessions': 'edit'}}),
            ('user_changed', 'gast', {'study': 'Test Study', 'roles': ['Hilfe'], 'group': 'Placebo', 'valid_until': '2030-02-28'}),
            ('user_changed', 'gast', {'study': 'Test Study', 'roles': ['Hilfe']})])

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
