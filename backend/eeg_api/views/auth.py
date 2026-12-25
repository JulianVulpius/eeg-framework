import re
import time
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.http import HttpResponseRedirect
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api import network, preferences
from eeg_api.entrance import MESSAGES as PLACE_MESSAGES, is_participant, place_problem
from eeg_api.models import Role, Session, SubjectProfile, UserProfile
from eeg_api.password_policy import current_rules, username_problems
from eeg_api.permissions import (
    AREAS, IMPLIED_READ, LEVELS, OWN_AREAS, STUDY_AREAS, STUDY_TABS, forbidden, real_is_admin,
    require_visible_session, signed_in_by_sso,
)
from eeg_api.query_params import body_text, parse_id
from eeg_api.serializers.auth import PasswordChangeSerializer, me_payload
from eeg_api.services.accounts import two_factor
from eeg_api.services.accounts.accounts import (
    admin_role, display_name, get_profile, lock_remaining_seconds, register_failed_login, register_successful_login,
)
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.participants import enrolment, invitations
from eeg_api.services.studies.starter import add_starter_devices

User = get_user_model()
PENDING_SECONDS = 5 * 60


def _truthy(value):
    return str(value).strip().lower() in ('1', 'true', 'yes', 'on')


@method_decorator(csrf_protect, name='dispatch')
class PublicAuthView(APIView):
    public = True
    authentication_classes = []


class AuthView(APIView):
    auth_endpoint = True


@method_decorator(ensure_csrf_cookie, name='dispatch')
class StateView(APIView):
    public = True

    def get(self, request):
        user = request.user
        signed_in = bool(user and user.is_authenticated) and place_problem(request, user) is None
        return Response({
            'authenticated': signed_in,
            'needs_setup': not User.objects.exists(),
            'user': me_payload(user, request) if signed_in else None,
            'code_needed': bool(_pending(request)),
            'participants_only': network.at_entrance(request),
            'invitations': invitations.valid().exists() or enrolment.valid().exists(),
            'sso': {'label': settings.EEG_SSO_LABEL} if settings.EEG_SSO_HEADER else None,
            'version': settings.EEG_VERSION,
            'default_language': settings.EEG_DEFAULT_LANGUAGE,
            'password_rules': current_rules(),
            'lab_preferences': preferences.lab_standard(),
            'lab_network': bool(getattr(settings, 'EEG_LAN', False)),
        })


class SetupView(PublicAuthView):
    def post(self, request):
        if User.objects.exists():
            raise forbidden('SETUP_DONE', 'An account already exists.')
        username = body_text(request.data, 'username').strip()
        password = body_text(request.data, 'password')
        if not username:
            raise ValidationError({'username': ['Required.']})
        if username_problems(username):
            raise ValidationError({'username': username_problems(username)})
        try:
            validate_password(password, User(username=username))
        except DjangoValidationError as exc:
            raise ValidationError({'password': list(exc.messages)})
        with transaction.atomic():
            user = User.objects.create_user(
                username=username, password=password,
                first_name=body_text(request.data, 'first_name').strip(),
                last_name=body_text(request.data, 'last_name').strip(),
            )
            profile = get_profile(user)
            profile.roles.add(admin_role())
            language = request.data.get('language')
            if isinstance(language, str) and language in UserProfile.Language.values and language != profile.language:
                profile.language = language
                profile.save(update_fields=['language'])
            devices = add_starter_devices()
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        log_action(request, 'setup', target=user, user=user, details={'starter_devices': devices} if devices else None)
        return Response(me_payload(user, request), status=status.HTTP_201_CREATED)


def _pending(request):
    waiting = request.session.get('two_factor') if hasattr(request, 'session') else None
    if not isinstance(waiting, dict) or waiting.get('until', 0) < time.time():
        return None
    user = User.objects.filter(pk=waiting.get('user'), is_active=True).first()
    if user is None or waiting.get('hash') != user.get_session_auth_hash():
        return None
    return {'user': user, 'sso': bool(waiting.get('sso'))}


def _check_place(request, user):
    code = place_problem(request, user)
    if code is not None:
        raise forbidden(code, PLACE_MESSAGES[code])


def _sign_in(request, user, by_sso=False, details=None):
    request.session.pop('two_factor', None)
    register_successful_login(get_profile(user))
    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
    if by_sso:
        request.session['sso'] = True
        request.session['sso_second_factor'] = bool(settings.EEG_SSO_SECOND_FACTOR)
    log_action(request, 'login', target=user, user=user, details=details)


def _ask_for_code(request, user, by_sso=False):
    request.session['two_factor'] = {'user': user.pk, 'until': time.time() + PENDING_SECONDS,
                                     'hash': user.get_session_auth_hash(), 'sso': by_sso}


def _locked(profile):
    remaining = lock_remaining_seconds(profile)
    if remaining:
        raise forbidden('ACCOUNT_LOCKED', f'Too many failed attempts. Try again in {remaining} s.')


class LoginView(PublicAuthView):
    def post(self, request):
        username = body_text(request.data, 'username').strip()
        password = body_text(request.data, 'password')
        request.session.pop('two_factor', None)
        candidate = User.objects.filter(username=username).first()
        if candidate is not None:
            if network.at_entrance(request) and not is_participant(candidate):
                User().set_password(password)
                log_action(request, 'login_failed', user=None, label=username[:150], details={'entrance': 'participants'})
                raise forbidden('LOGIN_FAILED', 'User name or password is wrong.')
            _check_place(request, candidate)
        profile = get_profile(candidate) if candidate else None
        if profile is not None:
            _locked(profile)
        user = authenticate(request, username=username, password=password)
        if user is None:
            locked = False
            if profile is not None and candidate.is_active:
                locked = register_failed_login(profile)
            log_action(request, 'login_failed', user=None, label=username[:150],
                       target_type='User' if candidate else '', target_id=candidate.pk if candidate else '')
            if locked:
                log_action(request, 'account_locked', target=candidate, user=None)
            raise forbidden('LOGIN_FAILED', 'User name or password is wrong.')
        if two_factor.enabled(get_profile(user)):
            _ask_for_code(request, user)
            return Response({'code_needed': True})
        _sign_in(request, user)
        return Response(me_payload(user, request))


class LoginCodeView(PublicAuthView):

    def post(self, request):
        waiting = _pending(request)
        if waiting is None:
            raise forbidden('CODE_EXPIRED', 'Please sign in again with user name and password.')
        user = waiting['user']
        _check_place(request, user)
        profile = get_profile(user)
        _locked(profile)
        used = two_factor.use_code(profile, body_text(request.data, 'code'))
        if used is None:
            locked = register_failed_login(profile)
            log_action(request, 'login_failed', user=None, label=user.get_username(), target_type='User',
                       target_id=user.pk, details={'step': 'code'})
            if locked:
                request.session.pop('two_factor', None)
                log_action(request, 'account_locked', target=user, user=None)
            raise forbidden('CODE_WRONG', 'The code is wrong or has been used already.')
        _sign_in(request, user, by_sso=waiting['sso'])
        if used == 'recovery':
            log_action(request, 'recovery_code_used', target=user, user=user,
                       details={'left': len(profile.recovery_codes)})
        return Response(me_payload(user, request))

    def delete(self, request):
        request.session.pop('two_factor', None)
        return Response(status=status.HTTP_204_NO_CONTENT)


class SsoView(PublicAuthView):

    @staticmethod
    def _next(request):
        wanted = str(request.query_params.get('next') or '/')
        return wanted if re.match(r'^/(?![/\\])[^\s]*$', wanted) else '/'

    @staticmethod
    def _back(problem):
        return HttpResponseRedirect('/login?' + urlencode({'sso': problem}))

    def get(self, request):
        if not settings.EEG_SSO_HEADER or not network.from_proxy(request):
            return self._back('off')
        identity = str(request.META.get(settings.EEG_SSO_HEADER) or '').strip()
        if not identity:
            return self._back('missing')
        user = (User.objects.filter(profile__external_id__iexact=identity).first()
                or User.objects.filter(username__iexact=identity).exclude(profile__external_id__gt='').first())
        if user is None or not user.is_active or get_profile(user).technical:
            log_action(request, 'login_failed', user=None, label=identity[:150], details={'by': 'sso'})
            return self._back('unknown')
        if network.at_entrance(request) and not is_participant(user):
            return self._back('participants')
        if place_problem(request, user) is not None:
            return self._back('place')
        if two_factor.enabled(get_profile(user)) and not settings.EEG_SSO_SECOND_FACTOR:
            _ask_for_code(request, user, by_sso=True)
            return HttpResponseRedirect('/login?' + urlencode({'next': self._next(request)}))
        _sign_in(request, user, by_sso=True, details={'by': 'sso'})
        return HttpResponseRedirect(self._next(request))


class JoinView(PublicAuthView):

    def post(self, request):
        code = request.data.get('code')
        try:
            invitation = invitations.redeem(code)
        except invitations.InvitationError as exc:
            if exc.code != 'INVITATION_UNKNOWN':
                raise forbidden(exc.code, str(exc))
            return Response({'enrolment': enrolment.public(_enrolment(code))})
        user = invitations.account()
        logout(request)
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        request.session['invitation'] = invitation.pk
        log_action(request, 'invitation_used', target=invitation.session, user=user)
        return Response(me_payload(user, request))


def _enrolment(code):
    try:
        return enrolment.find(code)
    except enrolment.EnrolmentError as exc:
        raise forbidden(exc.code, str(exc))


class EnrolView(PublicAuthView):

    def post(self, request):
        link = _enrolment(request.data.get('code'))
        try:
            registration, token = enrolment.register(link, request.data)
        except enrolment.EnrolmentError as exc:
            if exc.field:
                raise ValidationError({exc.field: [str(exc)]})
            raise forbidden(exc.code, str(exc))
        log_action(request, 'registration_received', target=link.event, user=invitations.account(),
                   details={'number': registration.number})
        return Response({'token': token, 'number': registration.number, 'study': link.event.name},
                        status=status.HTTP_201_CREATED)


class EnrolStatusView(PublicAuthView):

    def post(self, request):
        return Response(enrolment.progress(body_text(request.data, 'token')))


class TwoFactorView(AuthView):

    def _password(self, request):
        if signed_in_by_sso(request):
            return
        if not request.user.check_password(body_text(request.data, 'password')):
            raise ValidationError({'password': ['The password is wrong.']})

    def _code(self, request, profile):
        _locked(profile)
        used = two_factor.use_code(profile, body_text(request.data, 'code'))
        if used is None:
            if register_failed_login(profile):
                log_action(request, 'account_locked', target=request.user)
            raise ValidationError({'code': ['The code is wrong or has been used already.']})
        return used

    def post(self, request):
        profile = get_profile(request.user)
        action = body_text(request.data, 'action')
        handler = {'start': self.start, 'confirm': self.confirm, 'recovery': self.recovery, 'off': self.off}.get(action)
        if handler is None:
            raise ValidationError({'action': ['Use start, confirm, recovery or off.']})
        return handler(request, profile)

    def start(self, request, profile):
        self._password(request)
        if two_factor.enabled(profile):
            self._code(request, profile)
        secret = two_factor.new_secret()
        request.session['two_factor_new'] = secret
        return Response({'secret': secret, 'address': two_factor.address(secret, request.user.get_username()),
                         'server_time': timezone.now()})

    def confirm(self, request, profile):
        secret = request.session.get('two_factor_new')
        if not secret:
            raise ValidationError({'code': ['Please start the setup again.']})
        step = two_factor.matching_step(secret, body_text(request.data, 'code'))
        if step is None:
            raise ValidationError({'code': ['This code does not fit. Compare the time on both devices and try the next code.'],
                                   'server_time': [timezone.now().isoformat()]})
        codes = two_factor.switch_on(profile, secret, step)
        request.session.pop('two_factor_new', None)
        log_action(request, 'two_factor_on', target=request.user)
        return Response({'recovery_codes': codes, 'user': me_payload(request.user, request)})

    def recovery(self, request, profile):
        if not two_factor.enabled(profile):
            raise ValidationError({'code': ['The second factor is not set up.']})
        self._password(request)
        self._code(request, profile)
        codes = two_factor.renew_recovery_codes(profile)
        log_action(request, 'recovery_codes_renewed', target=request.user)
        return Response({'recovery_codes': codes, 'user': me_payload(request.user, request)})

    def off(self, request, profile):
        if two_factor.required(profile):
            raise ValidationError({'code': ['Your role requires the second factor.']})
        if two_factor.enabled(profile):
            self._password(request)
            self._code(request, profile)
            two_factor.switch_off(profile)
            log_action(request, 'two_factor_off', target=request.user)
        return Response({'user': me_payload(request.user, request)})


class LogoutView(AuthView):
    invited_endpoint = True
    kiosk_endpoint = True

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(AuthView):
    invited_endpoint = True
    invited_methods = ('GET',)
    kiosk_endpoint = True

    def get(self, request):
        return Response(me_payload(request.user, request))

    def patch(self, request):
        user = request.user
        if request.session.get('kiosk_session') and set(request.data) - {'language'}:
            raise forbidden('KIOSK_ACTIVE', 'Subject mode is active: only the runner of this session is available.')
        profile = get_profile(user)
        for field in ('first_name', 'last_name'):
            if field in request.data:
                setattr(user, field, body_text(request.data, field).strip()[:150])
        if 'email' in request.data:
            email = body_text(request.data, 'email').strip()
            if email:
                try:
                    validate_email(email)
                except DjangoValidationError:
                    raise ValidationError({'email': ['Enter a valid e-mail address.']})
            user.email = email[:254]
        user.save(update_fields=['first_name', 'last_name', 'email'])
        language = request.data.get('language')
        if language is not None:
            if language not in UserProfile.Language.values:
                raise ValidationError({'language': ['Unknown language.']})
            profile.language = language
            profile.save(update_fields=['language'])
        if 'preferences' in request.data:
            stored, problems = preferences.changed(profile.preferences, request.data.get('preferences'),
                                                   preferences.lab_standard())
            if problems:
                raise ValidationError({'preferences': problems})
            profile.preferences = stored
            profile.save(update_fields=['preferences'])
        return Response(me_payload(user, request))


class ChangePasswordView(AuthView):
    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])
        update_session_auth_hash(request, user)
        profile = get_profile(user)
        profile.must_change_password = False
        profile.save(update_fields=['must_change_password'])
        log_action(request, 'password_changed', target=user)
        return Response(me_payload(user, request))


class PinView(AuthView):
    def post(self, request):
        if not request.user.check_password(body_text(request.data, 'password')):
            raise ValidationError({'password': ['The password is wrong.']})
        pin = str(request.data.get('pin') or '').strip()
        if pin and not (pin.isdigit() and 4 <= len(pin) <= 8):
            raise ValidationError({'pin': ['The PIN must have 4 to 8 digits.']})
        profile = get_profile(request.user)
        profile.kiosk_pin = make_password(pin) if pin else ''
        profile.save(update_fields=['kiosk_pin'])
        return Response(me_payload(request.user, request))


class MetaView(AuthView):
    def get(self, request):
        return Response({'areas': AREAS, 'levels': LEVELS, 'implied_read': IMPLIED_READ,
                         'study_areas': STUDY_AREAS, 'study_tabs': STUDY_TABS, 'own_areas': OWN_AREAS})


class KioskStartView(APIView):
    permission_area = 'sessions'
    study_scope_from_data = True

    def post(self, request):
        session_id = parse_id(request.data.get('session'))
        session = Session.objects.filter(pk=session_id).first() if session_id is not None else None
        if session is None:
            raise ValidationError({'session': ['Unknown session.']})
        require_visible_session(request.user, session, 'edit')
        request.session['kiosk_session'] = session.pk
        log_action(request, 'kiosk_started', target=session)
        return Response(me_payload(request.user, request))


class KioskExitView(AuthView):
    kiosk_endpoint = True

    def post(self, request):
        secret = body_text(request.data, 'secret')
        profile = get_profile(request.user)
        _locked(profile)
        ok = bool(secret) and (
            (profile.kiosk_pin and check_password(secret, profile.kiosk_pin))
            or request.user.check_password(secret)
        )
        if not ok:
            if register_failed_login(profile):
                log_action(request, 'account_locked', target=request.user)
            raise forbidden('WRONG_SECRET', 'PIN or password is wrong.')
        register_successful_login(profile)
        session_id = request.session.pop('kiosk_session', None)
        log_action(request, 'kiosk_ended', target_type='Session', target_id=session_id or '',
                   label=f'Session {session_id}' if session_id else '')
        return Response(me_payload(request.user, request))


class ViewAsView(AuthView):

    def post(self, request):
        if not real_is_admin(request.user):
            raise forbidden('PERMISSION_DENIED', 'Only administrators may view the app as a role.')
        role_id = request.data.get('role')
        previous = request.session.get('view_as_role')
        if role_id in (None, '', 0, '0'):
            request.session.pop('view_as_role', None)
            if previous:
                log_action(request, 'view_as_ended', target=Role.objects.filter(pk=previous).first())
        else:
            number = parse_id(role_id)
            role = Role.objects.filter(pk=number).first() if number is not None else None
            if role is None:
                raise ValidationError({'role': ['Unknown role.']})
            if role.is_admin:
                raise ValidationError({'role': ['The administrator role is what you already see.']})
            request.session['view_as_role'] = role.pk
            log_action(request, 'view_as_started', target=role)
        return Response(me_payload(request.user, request))


class UserDirectoryView(APIView):
    permission_area = 'studies'

    def get(self, request):
        subject_users = set(SubjectProfile.objects.filter(user__isnull=False).values_list('user_id', flat=True))
        users = (User.objects.filter(is_active=True).exclude(profile__technical=True).exclude(pk__in=subject_users)
                 .order_by('first_name', 'last_name', 'username'))
        return Response([{'id': user.id, 'username': user.username, 'display_name': display_name(user)} for user in users])
