from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from eeg_api.models import Role, SystemSettings
from eeg_api.permissions import (
    apply_invitation, apply_view_as, clean_role_permissions, effective_permissions, is_admin, is_subject_only, real_is_admin,
    signed_in_by_sso, study_grants, subject_profile_of,
)
from eeg_api import preferences
from eeg_api.password_policy import current_rules, username_problems
from eeg_api.services.accounts import get_profile
from eeg_api.services import two_factor

User = get_user_model()


def _grants_payload(user):
    from eeg_api.models import Event, EventGroup, EventRole
    grants = study_grants(user)
    events = dict(Event.objects.filter(pk__in={grant['event'] for grant in grants}).values_list('pk', 'name'))
    groups = dict(
        EventGroup.objects.filter(pk__in={grant['group'] for grant in grants if grant['group']}).values_list('pk', 'name')
    )
    roles = dict(EventRole.objects.filter(pk__in={grant['role'] for grant in grants}).values_list('pk', 'name'))
    return [{'event': grant['event'], 'event_name': events.get(grant['event'], ''), 'group': grant['group'],
             'group_name': groups.get(grant['group'], '') if grant['group'] else '', 'role': roles.get(grant['role'], ''),
             'levels': grant['levels']} for grant in grants]


def lab_network():
    if not getattr(settings, 'EEG_LAN', False):
        return {'on': False, 'addresses': [], 'participants': []}
    port = getattr(settings, 'EEG_APP_PORT', 8000)
    addresses = getattr(settings, 'EEG_LAN_ADDRESSES', [])
    entrance = settings.EEG_PARTICIPANT_PORT if settings.EEG_PARTICIPANT_OPEN else None
    return {'on': True, 'addresses': [f'http://{address}:{port}' for address in addresses],
            'participants': [f'http://{address}:{entrance}' for address in addresses] if entrance else []}


def invitation_bases():
    from eeg_api.services.invitations import bases
    return bases()


def _invitation(request):
    invitation = apply_invitation(request) if request is not None else None
    if invitation is None:
        return None
    session = invitation.session
    from eeg_api.services.invitations import is_done
    return {'session': session.pk, 'study': session.event.name, 'appointment': session.phase.order,
            'done': is_done(session)}


def me_payload(user, request=None):
    if request is not None:
        apply_view_as(request)
    profile = get_profile(user)
    invitation = _invitation(request) if profile.technical else None
    by_sso = signed_in_by_sso(request) if request is not None else False
    user._eeg_permissions = None
    perms = effective_permissions(user)
    kiosk = request.session.get('kiosk_session') if request is not None and hasattr(request, 'session') else None
    subject = subject_profile_of(user)
    view_as = getattr(user, '_view_as_role', None)
    lab = preferences.lab_standard()
    return {
        'id': user.id,
        'username': user.username,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'email': user.email,
        'display_name': (f"{user.first_name} {user.last_name}".strip() or user.username),
        'is_admin': perms['is_admin'],
        'must_change_password': profile.must_change_password and not by_sso,
        'two_factor': two_factor.state(profile, getattr(request, 'session', None)),
        'by_sso': by_sso,
        'invitation': invitation,
        'invited': profile.technical,
        'language': profile.language,
        'has_pin': bool(profile.kiosk_pin),
        'roles': [{'id': role.id, 'name': role.name} for role in profile.roles.all()],
        'levels': perms['levels'],
        'own': perms.get('own', []),
        'role_valid_until': dict(profile.role_valid_until or {}),
        'readable': perms['readable'],
        'kiosk_session': kiosk,
        'study_grants': _grants_payload(user),
        'subject': {'id': subject.id, 'identifier': subject.identifier} if subject else None,
        'subject_only': is_subject_only(user),
        'view_as': {'id': view_as.id, 'name': view_as.name} if view_as is not None else None,
        'real_is_admin': real_is_admin(user),
        'app_url': settings.EEG_APP_URL,
        'lab_network': lab_network(),
        'phones_reach': bool(invitation_bases()) if not profile.technical else False,
        'app_settings': SystemSettings.public_or_defaults(),
        'tutorial': _tutorial_state(profile),
        'preferences': preferences.merged(profile.preferences, lab),
        'lab_preferences': lab,
        'password_rules': current_rules(),
    }


def _tutorial_state(profile):
    from eeg_api.views.tutorial import public_state
    state = public_state(profile)
    state['has_practice'] = bool((profile.tutorial or {}).get('practice'))
    return state


class RoleSerializer(serializers.ModelSerializer):
    user_count = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ['id', 'name', 'key', 'description', 'is_admin', 'permissions', 'require_two_factor', 'login_place',
                  'user_count']
        read_only_fields = ['key', 'is_admin']

    def get_user_count(self, obj):
        return obj.profiles.filter(user__is_active=True).count()

    def validate_permissions(self, value):
        try:
            return clean_role_permissions(value)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc))

    def validate_name(self, value):
        value = value.strip()
        others = Role.objects.filter(name__iexact=value)
        if self.instance is not None:
            others = others.exclude(pk=self.instance.pk)
        if others.exists():
            raise serializers.ValidationError('A role with this name already exists.')
        return value

    def validate(self, attrs):
        if self.instance is not None and self.instance.is_admin and any(
                field not in ('require_two_factor', 'login_place') and value != getattr(self.instance, field)
                for field, value in attrs.items()):
            raise serializers.ValidationError({'detail': 'The administrator role cannot be changed.'})
        return attrs


class UserSerializer(serializers.ModelSerializer):
    roles = serializers.PrimaryKeyRelatedField(queryset=Role.objects.all(), many=True, required=False, write_only=True)
    role_valid_until = serializers.DictField(child=serializers.DateField(allow_null=True), required=False,
                                             write_only=True)
    is_admin = serializers.SerializerMethodField()
    must_change_password = serializers.SerializerMethodField()
    locked = serializers.SerializerMethodField()
    subject = serializers.SerializerMethodField()
    two_factor = serializers.SerializerMethodField()
    external_id = serializers.CharField(required=False, allow_blank=True, max_length=255, write_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email', 'is_active', 'last_login', 'date_joined',
                  'roles', 'role_valid_until', 'is_admin', 'must_change_password', 'locked', 'subject',
                  'two_factor', 'external_id']
        read_only_fields = ['last_login', 'date_joined']

    def get_is_admin(self, obj):
        return is_admin(obj)

    def get_must_change_password(self, obj):
        return get_profile(obj).must_change_password

    def get_subject(self, obj):
        subject = getattr(obj, 'subject_profile', None)
        return {'id': subject.id, 'identifier': subject.identifier} if subject else None

    def get_two_factor(self, obj):
        profile = get_profile(obj)
        return {'enabled': two_factor.enabled(profile), 'required': two_factor.required(profile)}

    def validate_external_id(self, value):
        value = value.strip()
        from eeg_api.models import UserProfile
        others = UserProfile.objects.filter(external_id__iexact=value)
        if self.instance is not None:
            others = others.exclude(user=self.instance)
        if value and others.exists():
            raise serializers.ValidationError('Another account already has this identifier.')
        return value

    def get_locked(self, obj):
        from eeg_api.services.accounts import lock_remaining_seconds
        return lock_remaining_seconds(get_profile(obj)) > 0

    def to_representation(self, instance):
        data = super().to_representation(instance)
        profile = get_profile(instance)
        data['roles'] = list(profile.roles.values_list('id', flat=True))
        data['role_valid_until'] = dict(profile.role_valid_until or {})
        data['external_id'] = profile.external_id
        return data

    def validate_username(self, value):
        value = value.strip()
        others = User.objects.filter(username__iexact=value)
        if self.instance is not None:
            others = others.exclude(pk=self.instance.pk)
        if others.exists():
            raise serializers.ValidationError('This user name is already taken.')
        if self.instance is None or value != self.instance.username:
            problems = username_problems(value)
            if problems:
                raise serializers.ValidationError(problems)
        return value


class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(trim_whitespace=False)
    new_password = serializers.CharField(trim_whitespace=False)

    def validate(self, attrs):
        user = self.context['request'].user
        if not user.check_password(attrs['old_password']):
            raise serializers.ValidationError({'old_password': ['The current password is wrong.']})
        if attrs['old_password'] == attrs['new_password']:
            raise serializers.ValidationError({'new_password': ['The new password must differ from the old one.']})
        try:
            validate_password(attrs['new_password'], user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'new_password': list(exc.messages)})
        return attrs
