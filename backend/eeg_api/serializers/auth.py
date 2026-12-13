from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from eeg_api.models import Role, SystemSettings
from eeg_api.permissions import (
    apply_view_as, clean_role_permissions, effective_permissions, is_admin, is_subject_only, real_is_admin,
    study_grants, subject_profile_of,
)
from eeg_api import preferences
from eeg_api.password_policy import current_rules, username_problems
from eeg_api.services.accounts import get_profile

User = get_user_model()


def _grants_payload(user):
    from eeg_api.models import Event, EventGroup, EventRole
    grants = study_grants(user)
    events = dict(Event.objects.filter(pk__in={g['event'] for g in grants}).values_list('pk', 'name'))
    groups = dict(EventGroup.objects.filter(pk__in={g['group'] for g in grants if g['group']}).values_list('pk', 'name'))
    roles = dict(EventRole.objects.filter(pk__in={g['role'] for g in grants}).values_list('pk', 'name'))
    return [{'event': g['event'], 'event_name': events.get(g['event'], ''), 'group': g['group'],
             'group_name': groups.get(g['group'], '') if g['group'] else '', 'role': roles.get(g['role'], ''),
             'levels': g['levels']} for g in grants]


def lab_network():
    if not getattr(settings, 'EEG_LAN', False):
        return {'on': False, 'addresses': []}
    port = getattr(settings, 'EEG_APP_PORT', 8000)
    return {'on': True, 'addresses': [f'http://{address}:{port}' for address in getattr(settings, 'EEG_LAN_ADDRESSES', [])]}


def me_payload(user, request=None):
    if request is not None:
        apply_view_as(request)
    profile = get_profile(user)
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
        'must_change_password': profile.must_change_password,
        'language': profile.language,
        'has_pin': bool(profile.kiosk_pin),
        'roles': [{'id': r.id, 'name': r.name} for r in profile.roles.all()],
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
        fields = ['id', 'name', 'key', 'description', 'is_admin', 'permissions', 'user_count']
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
        qs = Role.objects.filter(name__iexact=value)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('A role with this name already exists.')
        return value

    def validate(self, attrs):
        if self.instance is not None and self.instance.is_admin:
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

    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email', 'is_active', 'last_login', 'date_joined',
                  'roles', 'role_valid_until', 'is_admin', 'must_change_password', 'locked', 'subject']
        read_only_fields = ['last_login', 'date_joined']

    def get_is_admin(self, obj):
        return is_admin(obj)

    def get_must_change_password(self, obj):
        return get_profile(obj).must_change_password

    def get_subject(self, obj):
        subject = getattr(obj, 'subject_profile', None)
        return {'id': subject.id, 'identifier': subject.identifier} if subject else None

    def get_locked(self, obj):
        from eeg_api.services.accounts import lock_remaining_seconds
        return lock_remaining_seconds(get_profile(obj)) > 0

    def to_representation(self, instance):
        data = super().to_representation(instance)
        profile = get_profile(instance)
        data['roles'] = list(profile.roles.values_list('id', flat=True))
        data['role_valid_until'] = dict(profile.role_valid_until or {})
        return data

    def validate_username(self, value):
        value = value.strip()
        qs = User.objects.filter(username__iexact=value)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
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
