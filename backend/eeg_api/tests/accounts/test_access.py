import io
import time
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from eeg_api import network
from eeg_api.models import AuditLogEntry, Invitation, MediaAsset, Role, SystemSettings
from eeg_api.services.accounts import two_factor
from eeg_api.services.accounts.accounts import get_profile
from eeg_api.services.participants import invitations
from eeg_api.tests.accounts.test_subject_accounts import SubjectAccountFixture
from eeg_api.tests.fixtures import PASSWORD, login, make_user

LOGIN, CODE, SETUP, STATE = '/api/auth/login/', '/api/auth/login/code/', '/api/auth/two-factor/', '/api/auth/state/'


def sign_in(username, password=PASSWORD, client=None, **extra):
    client = client or APIClient()
    return client, client.post(LOGIN, {'username': username, 'password': password}, format='json', **extra)


def code_for(secret, shift=0):
    return two_factor.code_at(secret, two_factor.current_step() + shift)


def set_up(client, password=PASSWORD):
    started = client.post(SETUP, {'action': 'start', 'password': password}, format='json')
    assert started.status_code == 200, started.data
    secret = started.data['secret']
    done = client.post(SETUP, {'action': 'confirm', 'code': code_for(secret, -1)}, format='json')
    assert done.status_code == 200, done.data
    return secret, done.data['recovery_codes']


class TotpTests(TestCase):

    def test_codes_match_the_published_examples(self):
        secret = 'GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ'
        for moment, code in ((59, '287082'), (1111111109, '081804'), (1234567890, '005924'), (20000000000, '353130')):
            self.assertEqual(two_factor.code_at(secret, moment // 30), code)
            self.assertEqual(two_factor.matching_step(secret, code, now=moment), moment // 30)
        self.assertIsNone(two_factor.matching_step(secret, '287082', now=59 + 90))
        for wrong in ('', None, '28708', 'abcdef', '２８７０８２', '-87082'):
            self.assertIsNone(two_factor.matching_step(secret, wrong, now=59), wrong)

    def test_address_for_the_app_names_account_and_secret(self):
        address = two_factor.address('ABC', 'anna müller')
        self.assertTrue(address.startswith('otpauth://totp/EEG%20Framework:anna%20m%C3%BCller?secret=ABC'))
        self.assertIn('issuer=EEG%20Framework', address)


class TwoFactorTests(TestCase):

    def setUp(self):
        self.user = make_user('anna', ['experimenter'])

    def test_sign_in_needs_the_code_once_it_is_set_up(self):
        secret, codes = set_up(login(self.user))
        self.assertEqual(len(set(codes)), 8)
        client, answer = sign_in('anna')
        self.assertEqual(answer.data, {'code_needed': True})
        self.assertEqual(client.get('/api/events/').status_code, 401)
        self.assertTrue(client.get(STATE).data['code_needed'])
        wrong = client.post(CODE, {'code': '000000'}, format='json')
        self.assertEqual((wrong.status_code, wrong.data['error_code']), (403, 'CODE_WRONG'))
        good = client.post(CODE, {'code': code_for(secret)}, format='json')
        self.assertEqual(good.status_code, 200, good.data)
        self.assertEqual(client.get('/api/events/').status_code, 200)
        self.assertEqual(get_profile(self.user).failed_logins, 0)

        second, _answer = sign_in('anna')
        again = second.post(CODE, {'code': code_for(secret)}, format='json')
        self.assertEqual(again.data['error_code'], 'CODE_WRONG', 'A code may be valid only once.')

    def test_recovery_code_works_once(self):
        _secret, codes = set_up(login(self.user))
        client, _answer = sign_in('anna')
        self.assertEqual(client.post(CODE, {'code': codes[0].upper()}, format='json').status_code, 200)
        self.assertEqual(client.get('/api/auth/me/').data['two_factor']['recovery_left'], 7)
        client, _answer = sign_in('anna')
        self.assertEqual(client.post(CODE, {'code': codes[0]}, format='json').data['error_code'], 'CODE_WRONG')
        self.assertTrue(AuditLogEntry.objects.filter(action='recovery_code_used').exists())

    def test_wrong_codes_lock_the_account_even_with_the_right_password(self):
        secret, _codes = set_up(login(self.user))
        for _ in range(5):
            client, _answer = sign_in('anna')
            client.post(CODE, {'code': '000000'}, format='json')
        client, answer = sign_in('anna')
        self.assertEqual(answer.data['error_code'], 'ACCOUNT_LOCKED')
        self.assertEqual(client.post(CODE, {'code': code_for(secret)}, format='json').data['error_code'], 'CODE_EXPIRED')

    def test_code_step_ends_after_five_minutes_and_with_a_new_password(self):
        secret, _codes = set_up(login(self.user))
        client, _answer = sign_in('anna')
        with mock.patch('eeg_api.views.auth.time.time', return_value=time.time() + 301):
            self.assertEqual(client.post(CODE, {'code': code_for(secret)}, format='json').data['error_code'], 'CODE_EXPIRED')
        client, _answer = sign_in('anna')
        self.user.refresh_from_db()
        self.user.set_password('Ganz-neues-Passwort-7')
        self.user.save()
        self.assertEqual(client.post(CODE, {'code': code_for(secret)}, format='json').data['error_code'], 'CODE_EXPIRED')

    def test_setup_asks_for_the_password_and_a_change_for_the_old_code(self):
        client = login(self.user)
        self.assertEqual(client.post(SETUP, {'action': 'start', 'password': 'falsch'}, format='json').status_code, 400)
        self.assertEqual(client.post(SETUP, {'action': 'confirm', 'code': '123456'}, format='json').status_code, 400)
        secret, codes = set_up(client)
        without = client.post(SETUP, {'action': 'start', 'password': PASSWORD}, format='json')
        self.assertIn('code', without.data)
        self.assertEqual(client.post(SETUP, {'action': 'start', 'password': PASSWORD, 'code': codes[0]},
                                     format='json').status_code, 200)
        self.assertEqual(get_profile(self.user).totp_secret, secret, 'The old device is valid until the confirmation.')
        off = client.post(SETUP, {'action': 'off', 'password': PASSWORD, 'code': code_for(secret)}, format='json')
        self.assertEqual(off.status_code, 200, off.data)
        self.assertEqual(get_profile(self.user).totp_secret, '')

    def test_role_can_require_it(self):
        Role.objects.filter(key='experimenter').update(require_two_factor=True)
        client, answer = sign_in('anna')
        self.assertTrue(answer.data['two_factor']['must_set_up'])
        blocked = client.get('/api/events/')
        self.assertEqual((blocked.status_code, blocked.data['error_code']), (403, 'TWO_FACTOR_SETUP_REQUIRED'))
        secret, _codes = set_up(client)
        self.assertEqual(client.get('/api/events/').status_code, 200)
        off = client.post(SETUP, {'action': 'off', 'password': PASSWORD, 'code': code_for(secret)}, format='json')
        self.assertEqual(off.status_code, 400)

    def test_administrator_resets_a_lost_device(self):
        set_up(login(self.user))
        boss, helper = make_user('chef', ['admin']), make_user('hilfe')
        role = Role.objects.create(name='Konten', permissions={'users': 'edit', 'roles': 'edit'})
        get_profile(helper).roles.set([role])
        set_up(login(boss))
        rows = {row['username']: row for row in login(boss).get('/api/users/').data}
        self.assertTrue(rows['anna']['two_factor']['enabled'])
        self.assertNotIn('totp_secret', rows['anna'])
        self.assertEqual(login(helper).post(f'/api/users/{boss.pk}/reset-two-factor/').status_code, 403)
        self.assertEqual(login(helper).post(f'/api/users/{self.user.pk}/reset-two-factor/').status_code, 403)
        get_profile(helper).roles.add(Role.objects.get(key='experimenter'))
        self.assertEqual(login(helper).post(f'/api/users/{self.user.pk}/reset-two-factor/').status_code, 200)
        self.assertEqual(sign_in('anna')[1].data['username'], 'anna')

    def test_emergency_command_lets_the_last_administrator_in_again(self):
        boss = make_user('chef', ['admin'])
        set_up(login(boss))
        with mock.patch('eeg_api.management.commands.create_admin.getpass.getpass', return_value='Neues-Passwort-77'):
            call_command('create_admin', username='chef', stdout=io.StringIO())
        self.assertEqual(sign_in('chef', 'Neues-Passwort-77')[1].data['username'], 'chef')

    def test_administrator_role_only_takes_the_access_rules(self):
        admin, admin_role = login(make_user('chef', ['admin'])), Role.objects.get(is_admin=True)
        url = f'/api/roles/{admin_role.pk}/'
        self.assertEqual(admin.patch(url, {'login_place': 'lab'}, format='json').status_code, 200)
        self.assertEqual(admin.patch(url, {'name': 'Chef'}, format='json').status_code, 400)
        self.assertEqual(admin.patch(url, {'require_two_factor': True}, format='json').status_code, 200)
        self.assertEqual(admin.get('/api/events/').data['error_code'], 'TWO_FACTOR_SETUP_REQUIRED')
        role = Role.objects.create(name='Konten', permissions={'roles': 'edit'})
        helper = login(make_user('hilfe', roles=[role]))
        self.assertEqual(helper.patch(url, {'require_two_factor': False}, format='json').status_code, 403)

    def test_django_admin_uses_the_login_of_the_app(self):
        from core import urls
        self.assertIn('/login', urls.app_login(RequestFactory().get('/')).url)
        self.assertEqual(APIClient().get('/django-admin/login/').status_code, 302)

    def test_the_subject_mode_also_closes_the_django_admin(self):
        get_user_model().objects.create_superuser('besitz', password=PASSWORD)
        tablet = APIClient()
        tablet.login(username='besitz', password=PASSWORD)
        self.assertEqual(tablet.get('/django-admin/auth/user/').status_code, 200)
        session = tablet.session
        session['kiosk_session'] = 1
        session.save()
        closed = tablet.get('/django-admin/auth/user/')
        self.assertEqual((closed.status_code, closed.json()['error_code']), (403, 'KIOSK_ACTIVE'))


class PlaceTests(TestCase):

    def setUp(self):
        self.user = make_user('anna', ['experimenter'])
        self.system = SystemSettings.load()
        self.system.lab_networks = ['192.168.10.0/24']
        self.system.save()

    def request(self, **meta):
        return RequestFactory().get('/', **meta)

    def test_where_a_request_comes_from(self):
        cases = [('127.0.0.1', 'computer'), ('::1', 'computer'), ('::ffff:127.0.0.1', 'computer'), ('192.168.10.7', 'lab'),
                 ('::ffff:192.168.10.7', 'lab'), ('192.168.20.7', 'elsewhere'), ('8.8.8.8', 'elsewhere'), ('', 'elsewhere')]
        for address, place in cases:
            self.assertEqual(network.place_of(self.request(REMOTE_ADDR=address)), place, address)
        self.system.lab_networks = []
        self.system.save()
        self.assertEqual(network.place_of(self.request(REMOTE_ADDR='192.168.20.7')), 'lab')
        self.assertEqual(network.place_of(self.request(REMOTE_ADDR='8.8.8.8')), 'elsewhere')
        self.assertEqual(network.place_of(self.request(REMOTE_ADDR='127.0.0.1', SERVER_PORT='8002')), 'entrance')

    def test_forwarded_address_counts_only_from_the_known_proxy(self):
        request = self.request(REMOTE_ADDR='192.168.10.7', HTTP_X_FORWARDED_FOR='127.0.0.1')
        self.assertEqual(str(network.client_address(request)), '192.168.10.7')
        with override_settings(EEG_PROXY_ADDRESSES=['127.0.0.1'], EEG_PUBLIC_HOST='eeg.example.org'):
            outside = self.request(REMOTE_ADDR='127.0.0.1', HTTP_X_FORWARDED_FOR='127.0.0.1, 8.8.8.8')
            self.assertEqual(str(network.client_address(outside)), '8.8.8.8')
            self.assertFalse(network.is_this_computer(outside))
            silent = self.request(REMOTE_ADDR='127.0.0.1', HTTP_HOST='eeg.example.org')
            self.assertEqual(network.place_of(silent), 'elsewhere')
            self.assertEqual(network.place_of(self.request(REMOTE_ADDR='127.0.0.1')), 'computer')

    def test_role_only_from_the_lab(self):
        Role.objects.filter(key='experimenter').update(login_place='lab')
        outside, answer = sign_in('anna', REMOTE_ADDR='192.168.20.7')
        self.assertEqual((answer.status_code, answer.data['error_code']), (403, 'PLACE_NOT_ALLOWED'))
        inside, answer = sign_in('anna', REMOTE_ADDR='192.168.10.7')
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(inside.get('/api/events/', REMOTE_ADDR='192.168.10.7').status_code, 200)
        moved = inside.get('/api/events/', REMOTE_ADDR='192.168.20.7')
        self.assertEqual((moved.status_code, moved.json()['error_code']), (403, 'PLACE_NOT_ALLOWED'))
        self.assertEqual(inside.get('/media/x.png', REMOTE_ADDR='192.168.20.7').status_code, 403)
        self.assertIsNone(inside.get(STATE, REMOTE_ADDR='192.168.20.7').data['user'])
        Role.objects.filter(key='experimenter').update(login_place='computer')
        self.assertEqual(sign_in('anna', REMOTE_ADDR='192.168.10.7')[1].data['error_code'], 'PLACE_NOT_ALLOWED')
        self.assertEqual(sign_in('anna')[1].status_code, 200)

    def test_team_is_unknown_at_the_entrance_for_participants(self):
        client, answer = sign_in('anna', SERVER_PORT='8002')
        self.assertEqual((answer.status_code, answer.data['error_code']), (403, 'LOGIN_FAILED'))
        self.assertEqual(get_profile(self.user).failed_logins, 0, 'No team account can be locked from the guest network.')
        inside = login(self.user)
        for url in ('/api/events/', '/api/auth/me/', '/media/x.png', '/django-admin/'):
            refused = inside.get(url, SERVER_PORT='8002')
            self.assertEqual((refused.status_code, refused.json()['error_code']), (403, 'PARTICIPANTS_ONLY'), url)
        state = inside.get(STATE, SERVER_PORT='8002').data
        self.assertEqual((state['user'], state['participants_only']), (None, True))

    def test_settings_check_the_networks(self):
        admin = login(make_user('chef', ['admin']))
        url = '/api/admin/settings/'
        bad = admin.patch(url, {'lab_networks': ['192.168.1.0/24', 'labor']}, format='json')
        self.assertIn('lab_networks', bad.data)
        good = admin.patch(url, {'lab_networks': ['192.168.1.5/24', '10.0.0.0/8'], 'participant_entrance': True}, format='json')
        self.assertEqual(good.status_code, 200, good.data)
        self.assertEqual(good.data['lab_networks'], ['192.168.1.0/24', '10.0.0.0/8'])
        self.assertEqual(good.data['access']['place'], 'computer')


@override_settings(EEG_SSO_HEADER='HTTP_X_REMOTE_USER', EEG_PROXY_ADDRESSES=['127.0.0.1'], EEG_PUBLIC_HOST='eeg.example.org',
                   EEG_SSO_LABEL='Uni')
class SsoTests(TestCase):
    PROXY = {'HTTP_X_FORWARDED_FOR': '8.8.8.8', 'REMOTE_ADDR': '127.0.0.1'}

    def go(self, identity='anna@example.org', client=None, url='/api/auth/sso/', **meta):
        client = client or APIClient()
        headers = {'HTTP_X_REMOTE_USER': identity} if identity else {}
        return client, client.get(url, **{**self.PROXY, **headers, **meta})

    def setUp(self):
        self.user = make_user('anna', ['experimenter'], must_change=True)

    def link(self):
        profile = get_profile(self.user)
        profile.external_id = 'Anna@example.org'
        profile.save()

    def test_known_identifier_signs_in_without_the_start_password(self):
        self.assertIn('sso=unknown', self.go()[1].url)
        self.link()
        client, answer = self.go(url='/api/auth/sso/?next=/sessions/list')
        self.assertEqual(answer.url, '/sessions/list')
        self.assertEqual(client.get('/api/events/', **self.PROXY).status_code, 200)
        self.assertTrue(client.get(STATE, **self.PROXY).data['user']['by_sso'])
        for bad in ('//boese.example', '/\\boese.example', 'https://boese.example'):
            self.assertEqual(self.go(url=f'/api/auth/sso/?next={bad}')[1].url, '/')

    def test_header_from_anyone_else_is_ignored(self):
        self.link()
        client, answer = self.go(REMOTE_ADDR='192.168.1.9')
        self.assertIn('sso=off', answer.url)
        self.assertIsNone(client.get(STATE).data['user'])
        self.assertIn('sso=missing', self.go(identity='')[1].url)
        with override_settings(EEG_SSO_HEADER=''):
            self.assertIn('sso=off', self.go()[1].url)

    def test_second_factor_of_the_framework_stays_unless_the_university_has_one(self):
        self.link()
        Role.objects.filter(key='experimenter').update(require_two_factor=True)
        client, _answer = self.go()
        self.assertEqual(client.get('/api/events/', **self.PROXY).data['error_code'], 'TWO_FACTOR_SETUP_REQUIRED')
        started = client.post(SETUP, {'action': 'start'}, format='json', **self.PROXY)
        self.assertEqual(started.status_code, 200, started.data)
        client.post(SETUP, {'action': 'confirm', 'code': code_for(started.data['secret'], -1)}, format='json', **self.PROXY)
        again, answer = self.go()
        self.assertTrue(answer.url.startswith('/login'))
        self.assertEqual(again.post(CODE, {'code': code_for(started.data['secret'])}, format='json', **self.PROXY).status_code, 200)
        with override_settings(EEG_SSO_SECOND_FACTOR=True):
            self.assertEqual(self.go()[1].url, '/')

    def test_place_rules_stay(self):
        self.link()
        Role.objects.filter(key='experimenter').update(login_place='lab')
        self.assertIn('sso=place', self.go()[1].url)

    def test_external_identifier_belongs_to_one_account(self):
        self.link()
        admin = login(make_user('chef', ['admin']))
        other = make_user('ben')
        self.assertEqual(admin.patch(f'/api/users/{other.pk}/', {'external_id': 'ANNA@example.org'}, format='json').status_code, 400)
        self.assertEqual(admin.patch(f'/api/users/{other.pk}/', {'external_id': 'ben@example.org'}, format='json').data['external_id'],
                         'ben@example.org')


@override_settings(EEG_LAN=True, EEG_LAN_ADDRESSES=['192.168.10.5'], EEG_APP_PORT=8000, EEG_SERVER=None)
class InvitationTests(SubjectAccountFixture, TestCase):

    def invite(self, days=7):
        self.session_id = self.launch(self.group_a, self.intro).data['id']
        answer = self.client.post(f'/api/sessions/{self.session_id}/invitation/', {'days': days}, format='json')
        self.assertEqual(answer.status_code, 200, answer.data)
        return answer.data

    def join(self, code, **meta):
        phone = APIClient()
        return phone, phone.post('/api/auth/join/', {'code': code}, format='json', **meta)

    def test_code_opens_exactly_one_questionnaire(self):
        invitation = self.invite()
        self.assertEqual(invitation['addresses'], [f"http://192.168.10.5:8000/join/{invitation['code']}"])
        other = self.launch(self.group_b, self.intro).data['id']
        phone, me = self.join(f" {invitation['code'].lower()} ", SERVER_PORT='8002')
        self.assertEqual(me.status_code, 200, me.data)
        self.assertEqual((me.data['subject_only'], me.data['invitation']['session'], me.data['invitation']['done']),
                         (True, self.session_id, False))
        shown = phone.get(f'/api/sessions/{self.session_id}/blueprint/?scope=ALL', SERVER_PORT='8002').data
        self.assertEqual([page['name'] for page in shown['pages']], ['For the subject'])
        self.assertEqual((shown['subject_identifier'], shown['event_group_name']), (None, None))
        for url in (f'/api/sessions/{other}/blueprint/', f'/api/sessions/{self.session_id}/', '/api/sessions/', '/api/subjects/',
                    '/api/events/', '/api/my/data/', '/api/users/', f'/api/sessions/{self.session_id}/report/',
                    f'/api/sessions/{self.session_id}/invitation/', '/api/auth/directory/', '/api/tutorial/'):
            self.assertEqual(phone.get(url).status_code, 403, url)
        for method, url in (('patch', '/api/auth/me/'), ('post', '/api/auth/two-factor/'), ('post', '/api/auth/change-password/')):
            self.assertEqual(getattr(phone, method)(url, {}, format='json').status_code, 403, url)
        self.assertEqual(self.answer(phone, self.session_id, self.team_comp).status_code, 400)
        self.assertEqual(self.answer(phone, self.session_id, self.subject_comp).status_code, 200)
        self.assertTrue(phone.get('/api/auth/me/').data['invitation']['done'])
        self.assertEqual(self.join(invitation['code'])[1].data['error_code'], 'INVITATION_DONE')
        state = self.client.get(f'/api/sessions/{self.session_id}/invitation/').data
        self.assertTrue(state['done'] and state['first_used_at'])

    def test_which_address_the_invitation_names(self):
        def base():
            return invitations.bases()[0]
        self.assertEqual(base(), 'http://192.168.10.5:8000')
        with override_settings(EEG_PARTICIPANT_OPEN=True):
            self.assertEqual(base(), 'http://192.168.10.5:8002')
        SystemSettings.objects.update_or_create(pk=1, defaults={'participant_entrance': True,
                                                                'entrance_address': 'http://192.168.10.2:8002'})
        self.assertEqual(base(), 'http://192.168.10.5:8000', 'Without a server only the own computer counts.')
        with override_settings(EEG_SERVER={'host': 'EEG-SERVER'}, EEG_LAN_ADDRESSES=[]):
            self.assertEqual(base(), 'http://192.168.10.2:8002')
            SystemSettings.objects.update(participant_entrance=False)
            self.assertEqual(invitations.bases(), [])
        with override_settings(EEG_PUBLIC_URL='https://eeg.example.org'):
            self.assertEqual(base(), 'https://eeg.example.org')
            admin = login(make_user('chef', ['admin']))
            bad = admin.patch('/api/admin/settings/', {'invitation_address': 'javascript:alert(1)'}, format='json')
            self.assertIn('invitation_address', bad.data)
            admin.patch('/api/admin/settings/', {'invitation_address': 'http://10.0.0.9:8002/'}, format='json')
            self.assertEqual(base(), 'http://10.0.0.9:8002')

    def test_wrong_ended_and_withdrawn_codes(self):
        self.assertEqual(self.join('ABCDE-FGHJK')[1].data['error_code'], 'INVITATION_UNKNOWN')
        self.assertEqual(self.join('')[1].data['error_code'], 'INVITATION_UNKNOWN')
        code = self.invite()['code']
        phone, _me = self.join(code)
        old = code
        code = self.client.post(f'/api/sessions/{self.session_id}/invitation/', {'days': 1}, format='json').data['code']
        self.assertNotEqual(code, old)
        self.assertEqual(self.join(old)[1].data['error_code'], 'INVITATION_UNKNOWN')
        Invitation.objects.update(valid_until=timezone.now() - timedelta(minutes=1))
        self.assertEqual(self.join(code)[1].data['error_code'], 'INVITATION_ENDED')
        ended = phone.get(f'/api/sessions/{self.session_id}/blueprint/')
        self.assertEqual((ended.status_code, ended.data['error_code']), (403, 'INVITATION_ENDED'))
        self.assertEqual(self.client.post(f'/api/sessions/{self.session_id}/invitation/', {'withdraw': True}, format='json').data['exists'], False)
        self.assertEqual(self.join(code)[1].data['error_code'], 'INVITATION_UNKNOWN')
        for days in (0, 91, 'x'):
            self.assertEqual(self.client.post(f'/api/sessions/{self.session_id}/invitation/', {'days': days},
                                              format='json').status_code, 400, days)

    def test_technical_account_stays_out_of_sight(self):
        self.join(self.invite()['code'])
        account = invitations.account()
        self.assertFalse(account.has_usable_password())
        admin = login(make_user('chef', ['admin']))
        self.assertNotIn(account.username, [row['username'] for row in admin.get('/api/users/').data])
        self.assertEqual(admin.post(f'/api/users/{account.pk}/reset-password/').status_code, 404)
        self.assertNotIn(account.username, [row['username'] for row in admin.get('/api/auth/directory/').data])

    def test_who_may_invite(self):
        self.invite()
        url = f'/api/sessions/{self.session_id}/invitation/'
        reader = login(make_user('ina', ['analyst']))
        self.assertEqual((reader.get(url).status_code, reader.post(url, {}, format='json').status_code), (403, 403))
        helper = login(make_user('ben', ['experimenter']))
        self.assertEqual((helper.get(url).status_code, helper.post(url, {}, format='json').status_code), (200, 200))
        self.assertEqual(helper.post(url, {'withdraw': True}, format='json').status_code, 200)

    def test_appointment_without_questions_gives_no_code(self):
        session = self.launch(self.group_b, self.recording_b).data['id']
        answer = self.client.post(f'/api/sessions/{session}/invitation/', {}, format='json')
        self.assertEqual((answer.status_code, str(answer.data['code'])), (400, 'INVITATION_EMPTY'))

    def test_media_only_of_the_own_questionnaire(self):
        logo = MediaAsset.objects.create(file='logos/studie eins.png', original_filename='studie eins.png', media_type='IMAGE')
        self.event.logo = logo
        self.event.save()
        phone, _me = self.join(self.invite()['code'])
        self.assertEqual(phone.get('/media/fremd/bild.png').status_code, 403)
        self.assertEqual(phone.get('/media/logos/studie%20eins.png').status_code, 404, 'allowed, only without a file on the '
                                                                                       'disk')
        self.assertEqual(login(make_user('chef', ['admin'])).get('/media/fremd/bild.png').status_code, 404)
