from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api import preferences
from eeg_api.models import Role, Session, SubjectProfile, UserProfile
from eeg_api.password_policy import current_rules, username_problems
from eeg_api.permissions import AREAS, IMPLIED_READ, LEVELS, OWN_AREAS, STUDY_AREAS, STUDY_TABS, real_is_admin
from eeg_api.query_params import body_text, parse_id
from eeg_api.serializers.auth import PasswordChangeSerializer, me_payload
from eeg_api.services.accounts import (
    admin_role, display_name, get_profile, lock_remaining_seconds, register_failed_login, register_successful_login,
)
from eeg_api.services.audit_log import log_action
from eeg_api.services.starter import add_starter_devices

User = get_user_model()


def _truthy(value):
    return str(value).strip().lower() in ('1', 'true', 'yes', 'on')


def _denied(code, message):
    exc = PermissionDenied(message)
    exc.error_code = code
    return exc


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
        return Response({
            'authenticated': bool(user and user.is_authenticated),
            'needs_setup': not User.objects.exists(),
            'user': me_payload(user, request) if user and user.is_authenticated else None,
            'version': settings.EEG_VERSION,
            'default_language': settings.EEG_DEFAULT_LANGUAGE,
            'password_rules': current_rules(),
            'lab_preferences': preferences.lab_standard(),
            'lab_network': bool(getattr(settings, 'EEG_LAN', False)),
        })


class SetupView(PublicAuthView):
    def post(self, request):
        if User.objects.exists():
            raise _denied('SETUP_DONE', 'An account already exists.')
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


class LoginView(PublicAuthView):
    def post(self, request):
        username = body_text(request.data, 'username').strip()
        password = body_text(request.data, 'password')
        candidate = User.objects.filter(username=username).first()
        profile = get_profile(candidate) if candidate else None
        if profile is not None:
            remaining = lock_remaining_seconds(profile)
            if remaining:
                raise _denied('ACCOUNT_LOCKED', f'Too many failed attempts. Try again in {remaining} s.')
        user = authenticate(request, username=username, password=password)
        if user is None:
            locked = False
            if profile is not None and candidate.is_active:
                locked = register_failed_login(profile)
            log_action(request, 'login_failed', user=None, label=username[:150],
                       target_type='User' if candidate else '', target_id=candidate.pk if candidate else '')
            if locked:
                log_action(request, 'account_locked', target=candidate, user=None)
            raise _denied('LOGIN_FAILED', 'User name or password is wrong.')
        register_successful_login(get_profile(user))
        login(request, user)
        log_action(request, 'login', target=user, user=user)
        return Response(me_payload(user, request))


class LogoutView(AuthView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(AuthView):
    def get(self, request):
        return Response(me_payload(request.user, request))

    def patch(self, request):
        user = request.user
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
        if not request.user.check_password(request.data.get('password') or ''):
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
        request.session['kiosk_session'] = session.pk
        log_action(request, 'kiosk_started', target=session)
        return Response(me_payload(request.user, request))


class KioskExitView(AuthView):
    def post(self, request):
        secret = str(request.data.get('secret') or '')
        profile = get_profile(request.user)
        ok = bool(secret) and (
            (profile.kiosk_pin and check_password(secret, profile.kiosk_pin))
            or request.user.check_password(secret)
        )
        if not ok:
            raise _denied('WRONG_SECRET', 'PIN or password is wrong.')
        session_id = request.session.pop('kiosk_session', None)
        log_action(request, 'kiosk_ended', target_type='Session', target_id=session_id or '',
                   label=f'Session {session_id}' if session_id else '')
        return Response(me_payload(request.user, request))


class ViewAsView(AuthView):

    def post(self, request):
        if not real_is_admin(request.user):
            raise _denied('PERMISSION_DENIED', 'Only administrators may view the app as a role.')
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
        users = User.objects.filter(is_active=True).exclude(pk__in=subject_users).order_by('first_name', 'last_name', 'username')
        return Response([{'id': u.id, 'username': u.username, 'display_name': display_name(u)} for u in users])
