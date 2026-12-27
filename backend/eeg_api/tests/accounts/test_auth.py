from importlib import import_module

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sessions.backends.base import UpdateError
from django.test import TestCase
from rest_framework.test import APIClient

from eeg_api.models import Role, Stimulus, SubjectProfile, SystemSettings
from eeg_api.permissions import effective_permissions, merge_levels
from eeg_api.services.accounts.accounts import get_profile
from eeg_api.tests.fixtures import PASSWORD, StudyFixtureMixin, logged_in_client, login, make_user


User = get_user_model()


class FirstStartAndLoginTests(TestCase):

    def test_first_administrator_only_while_no_account_exists(self):
        client = APIClient()
        self.assertTrue(client.get('/api/auth/state/').data['needs_setup'])
        weak = client.post('/api/auth/setup/', {'username': 'anna', 'password': '123'}, format='json')
        self.assertEqual(weak.status_code, 400)
        created = client.post('/api/auth/setup/', {'username': 'anna', 'password': PASSWORD}, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        self.assertTrue(created.data['is_admin'])
        state = client.get('/api/auth/state/').data
        self.assertTrue(state['authenticated'])
        self.assertFalse(state['needs_setup'])
        again = APIClient().post('/api/auth/setup/', {'username': 'mallory', 'password': PASSWORD}, format='json')
        self.assertEqual(again.status_code, 403)
        self.assertEqual(again.data['error_code'], 'SETUP_DONE')

    def test_api_needs_login(self):
        response = APIClient().get('/api/stimuli/')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data['error_code'], 'NOT_AUTHENTICATED')
        self.assertEqual(APIClient().get('/media/anything.png').status_code, 403)

    def test_lockout_after_five_failed_logins(self):
        make_user('ben', ['experimenter'])
        client = APIClient()
        for _ in range(5):
            wrong = client.post('/api/auth/login/', {'username': 'ben', 'password': 'falsch'}, format='json')
            self.assertEqual(wrong.data['error_code'], 'LOGIN_FAILED')
        locked = client.post('/api/auth/login/', {'username': 'ben', 'password': PASSWORD}, format='json')
        self.assertEqual(locked.status_code, 403)
        self.assertEqual(locked.data['error_code'], 'ACCOUNT_LOCKED')

    def test_login_logout_and_language(self):
        make_user('carla', ['analyst'])
        client = APIClient()
        response = client.post('/api/auth/login/', {'username': 'carla', 'password': PASSWORD}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['levels']['export'], 'view')
        self.assertEqual(client.patch('/api/auth/me/', {'language': 'en'}, format='json').data['language'], 'en')
        self.assertEqual(client.post('/api/auth/logout/').status_code, 204)
        self.assertEqual(client.get('/api/stimuli/').status_code, 401)


    def test_closing_the_window_signs_out_only_where_the_lab_wants_it(self):
        make_user('carla', ['analyst'])

        def lifetime(client):
            signed_in = client.post('/api/auth/login/', {'username': 'carla', 'password': PASSWORD}, format='json')
            return signed_in.cookies[settings.SESSION_COOKIE_NAME]['max-age']

        client = APIClient()
        self.assertEqual(lifetime(client), settings.SESSION_COOKIE_AGE)
        SystemSettings.objects.update(logout_on_close=True)
        self.assertEqual(lifetime(client), '')
        self.assertEqual(client.get('/api/auth/me/').cookies[settings.SESSION_COOKIE_NAME]['max-age'], '')
        SystemSettings.objects.update(logout_on_close=False)
        self.assertEqual(lifetime(client), settings.SESSION_COOKIE_AGE)


class AccountManagementTests(TestCase):

    def setUp(self):
        self.admin = make_user('admin', ['admin'])
        self.client = login(self.admin)

    def test_new_account_must_change_start_password(self):
        role = Role.objects.get(key='experimenter')
        created = self.client.post('/api/users/', {'username': 'dora', 'roles': [role.id]}, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        start_password = created.data['initial_password']
        dora = APIClient()
        dora.post('/api/auth/login/', {'username': 'dora', 'password': start_password}, format='json')
        blocked = dora.get('/api/stimuli/')
        self.assertEqual(blocked.status_code, 403)
        self.assertEqual(blocked.data['error_code'], 'PASSWORD_CHANGE_REQUIRED')
        same = dora.post('/api/auth/change-password/', {'old_password': start_password, 'new_password': start_password},
                         format='json')
        self.assertEqual(same.status_code, 400)
        changed = dora.post('/api/auth/change-password/', {'old_password': start_password, 'new_password': PASSWORD},
                            format='json')
        self.assertEqual(changed.status_code, 200, changed.data)
        self.assertFalse(changed.data['must_change_password'])
        self.assertEqual(dora.get('/api/stimuli/').status_code, 200)

    def test_reset_password_unlocks_and_forces_change(self):
        user = make_user('emil', ['analyst'])
        profile = get_profile(user)
        profile.failed_logins = 4
        profile.save()
        response = self.client.post(f'/api/users/{user.id}/reset-password/')
        self.assertEqual(response.status_code, 200)
        profile.refresh_from_db()
        self.assertTrue(profile.must_change_password)
        self.assertEqual(profile.failed_logins, 0)
        self.assertTrue(User.objects.get(pk=user.pk).check_password(response.data['initial_password']))

    def test_guards(self):
        self.assertEqual(self.client.delete(f'/api/users/{self.admin.id}/').status_code, 405)
        own = self.client.patch(f'/api/users/{self.admin.id}/', {'is_active': False}, format='json')
        self.assertEqual(own.status_code, 400)
        last_admin = self.client.patch(f'/api/users/{self.admin.id}/', {'roles': []}, format='json')
        self.assertEqual(last_admin.status_code, 400)

        admin_role = Role.objects.get(key='admin')
        self.assertEqual(self.client.patch(f'/api/roles/{admin_role.id}/', {'name': 'Boss'}, format='json').status_code, 400)
        used = Role.objects.get(key='experimenter')
        make_user('fritz', ['experimenter'])
        self.assertEqual(self.client.delete(f'/api/roles/{used.id}/').status_code, 400)
        bad = self.client.post('/api/roles/', {'name': 'X', 'permissions': {'studies': 'everything'}}, format='json')
        self.assertEqual(bad.status_code, 400)

    def test_user_manager_cannot_grant_administrator(self):
        manager_role = Role.objects.create(name='User manager', permissions={'users': 'edit'})
        manager = make_user('gina', roles=[manager_role])
        client = login(manager)
        target = make_user('hans')
        admin_role = Role.objects.get(key='admin')
        response = client.patch(f'/api/users/{target.id}/', {'roles': [admin_role.id]}, format='json')
        self.assertEqual(response.status_code, 403)
        own = client.patch(f'/api/users/{manager.id}/', {'roles': [manager_role.id, admin_role.id]}, format='json')
        self.assertEqual(own.status_code, 403)
        role = client.post('/api/roles/', {'name': 'All', 'permissions': {'users': 'delete'}}, format='json')
        self.assertEqual(role.status_code, 403)


class AreaPermissionTests(StudyFixtureMixin, TestCase):

    def test_levels_view_edit_delete(self):
        stimulus = Stimulus.objects.create(name='Tone', type='CUSTOM')
        client = login(make_user('ida', ['experimenter']))
        self.assertEqual(client.get('/api/stimuli/').status_code, 200)
        denied = client.post('/api/stimuli/', {'name': 'New', 'type': 'CUSTOM'}, format='json')
        self.assertEqual(denied.status_code, 403)
        self.assertEqual(denied.data['error_code'], 'PERMISSION_DENIED')
        self.assertEqual(client.delete(f'/api/stimuli/{stimulus.id}/').status_code, 403)
        self.assertEqual(client.get('/api/users/').status_code, 403)

    def test_several_roles_add_up(self):
        stimulus = Stimulus.objects.create(name='Tone', type='CUSTOM')
        extra = Role.objects.create(name='Stimulus care', permissions={'stimuli': 'delete'})
        client = login(make_user('jan', ['experimenter'], roles=[extra]))
        self.assertEqual(client.delete(f'/api/stimuli/{stimulus.id}/').status_code, 204)
        self.assertEqual(merge_levels([{'stimuli': 'view'}, {'stimuli': 'edit'}])['stimuli'], 'edit')

    def test_dependent_reading_and_create_exception(self):
        analyst = make_user('kim', ['analyst'])
        perms = effective_permissions(analyst)
        self.assertIn('sessions', perms['readable'])
        self.assertEqual(perms['levels']['sessions'], 'none')
        client = login(analyst)
        self.assertEqual(client.get('/api/sessions/').status_code, 200)
        self.assertEqual(client.get('/api/export/sessions/', {'preview': 1}).status_code, 200)

        experimenter = login(make_user('lea', ['experimenter']))
        self.assertEqual(experimenter.get('/api/export/sessions/', {'preview': 1}).status_code, 403)
        new_subject = experimenter.post('/api/subjects/', {'identifier': 'S099'}, format='json')
        self.assertEqual(new_subject.status_code, 201, new_subject.data)
        self.assertEqual(experimenter.delete(f"/api/subjects/{new_subject.data['id']}/").status_code, 403)

    def test_creator_is_recorded(self):
        user = make_user('mia', ['study_lead'])
        client = login(user)
        someone_else = User.objects.create_user(username='someone-else')
        response = client.post('/api/subjects/', {'identifier': 'S100', 'created_by': someone_else.id}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        subject = SubjectProfile.objects.get(identifier='S100')
        self.assertEqual(subject.created_by, user)
        self.assertEqual(subject.changed_by, user)


class KioskModeTests(StudyFixtureMixin, TestCase):

    def test_subject_mode_locks_the_browser_to_one_session(self):
        session_id = self.launch(self.group_a, self.intro).data['id']
        other_id = self.make_session(phase=self.phase_b_intro).id
        user = make_user('nina', ['experimenter'])
        client = login(user)
        for pin in ('246', '123456789', '24a8'):
            self.assertEqual(client.post('/api/auth/pin/', {'password': PASSWORD, 'pin': pin}, format='json').status_code, 400, pin)
        self.assertEqual(client.post('/api/auth/pin/', {'password': PASSWORD, 'pin': '2468'}, format='json').status_code, 200)
        started = client.post('/api/auth/kiosk/start/', {'session': session_id}, format='json')
        self.assertEqual(started.status_code, 200, started.data)
        self.assertEqual(started.data['kiosk_session'], session_id)

        self.assertEqual(client.get(f'/api/sessions/{session_id}/blueprint/').status_code, 200)
        for url in ('/api/stimuli/', '/api/sessions/', f'/api/sessions/{other_id}/'):
            response = client.get(url)
            self.assertEqual(response.status_code, 403, url)
            self.assertEqual(response.data['error_code'], 'KIOSK_ACTIVE')

        wrong = client.post('/api/auth/kiosk/exit/', {'secret': '0000'}, format='json')
        self.assertEqual(wrong.data['error_code'], 'WRONG_SECRET')
        self.assertEqual(client.post('/api/auth/pin/', {'password': PASSWORD, 'pin': '1357'}, format='json').status_code, 403)
        left = client.post('/api/auth/kiosk/exit/', {'secret': '2468'}, format='json')
        self.assertEqual(left.status_code, 200)
        self.assertIsNone(left.data['kiosk_session'])
        self.assertEqual(client.get('/api/stimuli/').status_code, 200)

    def test_a_slow_answer_does_not_end_the_subject_mode_again(self):
        client = login(make_user('nina', ['experimenter']))
        slow = import_module(settings.SESSION_ENGINE).SessionStore(client.cookies[settings.SESSION_COOKIE_NAME].value)
        self.assertIsNone(slow.get('kiosk_session'))
        session_id = self.launch(self.group_a, self.intro).data['id']
        self.assertEqual(client.post('/api/auth/kiosk/start/', {'session': session_id}, format='json').status_code, 200)
        slow.save()
        self.assertEqual(client.get('/api/stimuli/').data['error_code'], 'KIOSK_ACTIVE')
        slow.model.objects.all().delete()
        with self.assertRaises(UpdateError):
            slow.save()

    def test_subject_mode_needs_session_rights(self):
        session_id = self.launch(self.group_a, self.intro).data['id']
        client = login(make_user('otto', ['analyst']))
        self.assertEqual(client.post('/api/auth/kiosk/start/', {'session': session_id}, format='json').status_code, 403)
        self.assertEqual(logged_in_client().post('/api/auth/kiosk/start/', {'session': 99999}, format='json').status_code, 400)
