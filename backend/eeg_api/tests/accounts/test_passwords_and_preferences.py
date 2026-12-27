from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from eeg_api.models import SubjectProfile, SystemSettings
from eeg_api.password_policy import password_problems, username_problems
from eeg_api.services.accounts.accounts import generate_password, get_profile
from eeg_api.tests.fixtures import PASSWORD, login, make_user


User = get_user_model()


def rules(**changes):
    settings = SystemSettings.load()
    for key, value in changes.items():
        setattr(settings, key, value)
    settings.save()


class PasswordRuleTests(TestCase):

    def setUp(self):
        self.admin = make_user('chefin', role_keys=['admin'])

    def test_the_default_keeps_the_rule_of_before(self):
        self.assertEqual(password_problems('kurz'), ['The password needs at least 8 characters.'])
        self.assertEqual(password_problems('achtlang'), [])
        self.assertEqual(username_problems('ab'), ['The user name needs at least 3 characters.'])
        state = APIClient().get('/api/auth/state/').data
        self.assertEqual(state['password_rules'], {'min_length': 8, 'require_digit': False, 'require_mixed_case': False,
                                                   'require_special': False, 'username_min_length': 3})

    def test_stricter_rules_apply_to_a_new_password_with_a_message_in_the_page_language(self):
        rules(password_min_length=12, password_require_digit=True, password_require_mixed_case=True,
              password_require_special=True)
        client = login(self.admin)
        answer = client.post('/api/auth/change-password/', {'old_password': PASSWORD, 'new_password': 'nurkleinbuchstaben'},
                             format='json', HTTP_ACCEPT_LANGUAGE='de')
        self.assertEqual(answer.status_code, 400)
        text = ' '.join(answer.data['new_password'])
        for part in ('mindestens eine Ziffer', 'Groß- und Kleinbuchstaben', 'Sonderzeichen'):
            self.assertIn(part, text)
        good = client.post('/api/auth/change-password/', {'old_password': PASSWORD, 'new_password': 'Labor-EEG-2026!'},
                           format='json')
        self.assertEqual(good.status_code, 200, good.data)
        me = client.get('/api/auth/me/').data
        self.assertTrue(me['password_rules']['require_special'])

    def test_guessing_the_password_of_an_open_login_locks_the_account(self):
        client = login(self.admin)
        requests = (('change-password', {'old_password': 'geraten', 'new_password': 'Labor-EEG-2026!'}),
                    ('pin', {'password': 'geraten', 'pin': '2468'}), ('two-factor', {'action': 'start', 'password': 'geraten'}))
        rules(max_failed_logins=len(requests))
        for path, body in requests:
            self.assertEqual(client.post(f'/api/auth/{path}/', body, format='json').status_code, 400, path)
        for path, body in requests:
            answer = client.post(f'/api/auth/{path}/', body, format='json')
            self.assertEqual((answer.status_code, answer.data['error_code']), (403, 'ACCOUNT_LOCKED'), path)
        self.assertEqual(client.get('/api/auth/me/').status_code, 200)

    def test_an_existing_password_stays_valid_under_new_rules(self):
        rules(password_min_length=40)
        self.assertTrue(APIClient().login(username='chefin', password=PASSWORD))

    def test_user_names_follow_the_rule_for_staff_subjects_and_the_first_account(self):
        rules(username_min_length=5)
        client = login(self.admin)
        short = client.post('/api/users/', {'username': 'abc', 'roles': []}, format='json', HTTP_ACCEPT_LANGUAGE='de')
        self.assertEqual(short.status_code, 400)
        self.assertIn('mindestens 5 Zeichen', ' '.join(short.data['username']))
        self.assertEqual(client.post('/api/users/', {'username': 'abcde', 'roles': []}, format='json').status_code, 201)
        subject = SubjectProfile.objects.create(identifier='P-1')
        answer = client.post(f'/api/subjects/{subject.id}/account/', {'mode': 'new'}, format='json')
        self.assertEqual(answer.status_code, 400)
        self.assertIn('username', answer.data)
        old = User.objects.create_user(username='ab', password=PASSWORD)
        changed = client.patch(f'/api/users/{old.id}/', {'first_name': 'Al'}, format='json')
        self.assertEqual(changed.status_code, 200, changed.data)

    def test_the_first_administrator_follows_the_rules_too(self):
        User.objects.all().delete()
        rules(username_min_length=4, password_min_length=10)
        client = APIClient()
        self.assertEqual(client.post('/api/auth/setup/', {'username': 'ann', 'password': 'Lang-genug-1'}, format='json').status_code, 400)
        self.assertEqual(client.post('/api/auth/setup/', {'username': 'anna', 'password': 'zu-kurz'}, format='json').status_code, 400)
        self.assertEqual(client.post('/api/auth/setup/', {'username': 'anna', 'password': 'Lang-genug-1'}, format='json').status_code, 201)

    def test_start_passwords_follow_the_rules(self):
        rules(password_min_length=20, password_require_special=True)
        for _ in range(20):
            password = generate_password()
            self.assertGreaterEqual(len(password), 20)
            self.assertEqual(password_problems(password), [])
        rules(password_min_length=8, password_require_special=False)
        self.assertEqual(len(generate_password()), 12)

    def test_the_settings_page_changes_the_rules_within_their_limits(self):
        client = login(self.admin)
        page = client.get('/api/admin/settings/').data
        self.assertEqual(page['password_min_length'], 8)
        too_short = client.put('/api/admin/settings/', {'password_min_length': 5}, format='json')
        self.assertEqual(too_short.status_code, 400)
        self.assertIn('password_min_length', too_short.data)
        saved = client.put('/api/admin/settings/', {'password_min_length': 10, 'password_require_digit': True,
                                                     'username_min_length': 4}, format='json')
        self.assertEqual(saved.status_code, 200, saved.data)
        self.assertEqual(SystemSettings.load().password_rules()['min_length'], 10)
        helper = make_user('helfer', role_keys=['experimenter'])
        self.assertEqual(login(helper).put('/api/admin/settings/', {'password_min_length': 6}, format='json').status_code, 403)


class PreferenceTests(TestCase):
    def setUp(self):
        self.user = make_user('anna', role_keys=['experimenter'])
        self.client = login(self.user)

    def test_defaults_come_with_auth_me_and_only_differences_are_stored(self):
        me = self.client.get('/api/auth/me/').data
        self.assertEqual(me['preferences'], {'toast_position': 'bottom-center', 'toast_duration': 'normal',
                                             'font_scale': 'normal', 'density': 'comfortable', 'motion': 'system',
                                             'id_column': 'hidden'})
        answer = self.client.patch('/api/auth/me/', {'preferences': {'toast_position': 'top-right', 'font_scale': 'large'}},
                                   format='json')
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(answer.data['preferences']['toast_position'], 'top-right')
        self.assertEqual(get_profile(self.user).preferences, {'toast_position': 'top-right', 'font_scale': 'large'})
        back = self.client.patch('/api/auth/me/', {'preferences': {'toast_position': 'bottom-center'}}, format='json')
        self.assertEqual(back.data['preferences']['toast_position'], 'bottom-center')
        self.assertEqual(get_profile(self.user).preferences, {'font_scale': 'large'})

    def test_unknown_settings_and_values_are_refused(self):
        for bad in ({'colour': 'pink'}, {'density': 'tiny'}, 'large'):
            answer = self.client.patch('/api/auth/me/', {'preferences': bad}, format='json', HTTP_ACCEPT_LANGUAGE='de')
            self.assertEqual(answer.status_code, 400, bad)
        self.assertEqual(get_profile(self.user).preferences, {})

    def test_preferences_belong_to_the_account(self):
        self.client.patch('/api/auth/me/', {'preferences': {'density': 'compact'}}, format='json')
        other = make_user('bert', role_keys=['experimenter'])
        self.assertEqual(login(other).get('/api/auth/me/').data['preferences']['density'], 'comfortable')
