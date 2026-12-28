from django.contrib.auth import get_user_model
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from eeg_api.models import Role
from eeg_api.permissions import active_roles, effective_permissions, forbidden, is_admin, require_reach, role_within
from eeg_api.query_params import is_yes
from eeg_api.serializers.auth import RoleSerializer, UserSerializer, grants_payload
from eeg_api.services.accounts import two_factor
from eeg_api.services.accounts.accounts import active_admin_count, generate_password, get_profile
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.accounts.notifications import entry_summary, notify
from eeg_api.views.base import AtomicModelViewSet

User = get_user_model()


def _ends_by_name(roles, ends):
    return {role.name: ends[str(role.pk)] for role in roles if str(role.pk) in ends}


class UserViewSet(AtomicModelViewSet):
    serializer_class = UserSerializer
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']

    def get_queryset(self):
        return User.objects.exclude(profile__technical=True).select_related('profile').order_by('username')

    def _check_roles(self, roles, target=None):
        actor = self.request.user
        actor_is_admin = is_admin(actor)
        current = set(get_profile(target).roles.all()) if target is not None else set()
        wanted = set(roles)
        if (current ^ wanted) and target is not None and target.pk == actor.pk and not actor_is_admin:
            raise forbidden('PERMISSION_DENIED', 'Only administrators may change their own roles.')
        touches_admin = any(role.is_admin for role in current ^ wanted)
        if touches_admin and not actor_is_admin:
            raise forbidden('PERMISSION_DENIED', 'Only administrators may give or take the administrator role.')
        for role in current ^ wanted:
            area = role_within(actor, role.permissions)
            if area is not None:
                raise forbidden('PERMISSION_DENIED', f"You cannot give or take the role '{role.name}': it reaches "
                                                   f"further than your own rights ({area}).")

    def _save_valid_until(self, user, until):
        if until is None:
            return {}
        profile, actor = get_profile(user), self.request.user
        limited = list(profile.roles.filter(is_admin=False))
        before = _ends_by_name(limited, profile.role_valid_until or {})
        profile.role_valid_until = {str(role.pk): until[str(role.pk)].isoformat() for role in limited if until.get(str(role.pk))}
        after = _ends_by_name(limited, profile.role_valid_until)
        if after != before and user.pk == actor.pk and not is_admin(actor):
            raise forbidden('PERMISSION_DENIED', 'Only administrators may change their own roles.')
        profile.save(update_fields=['role_valid_until'])
        return {} if after == before else {'valid_until': {'before': before, 'after': after}}

    def perform_create(self, serializer):
        roles = serializer.validated_data.pop('roles', [])
        until = serializer.validated_data.pop('role_valid_until', None)
        external_id = serializer.validated_data.pop('external_id', '')
        self._check_roles(roles)
        password = generate_password()
        user = serializer.save()
        user.set_password(password)
        user.save(update_fields=['password'])
        profile = get_profile(user)
        profile.must_change_password = True
        profile.external_id = external_id
        profile.save(update_fields=['must_change_password', 'external_id'])
        profile.roles.set(roles)
        ends = self._save_valid_until(user, until)
        self._initial_password = password
        self._created_user = user
        log_action(self.request, 'user_created', target=user, details={'roles': sorted(role.name for role in roles), **ends})

    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        response.data['initial_password'] = self._initial_password
        if is_yes(request.data.get('notify')):
            entry = notify(self._created_user, 'account_created', {'is_subject': False}, request=request)
            response.data['mail'] = entry_summary(entry)
        return response

    def perform_update(self, serializer):
        target = serializer.instance
        require_reach(self.request.user, target)
        roles = serializer.validated_data.pop('roles', None)
        until = serializer.validated_data.pop('role_valid_until', None)
        external_id = serializer.validated_data.pop('external_id', None)
        if roles is not None:
            self._check_roles(roles, target)
        deactivating = serializer.validated_data.get('is_active') is False and target.is_active
        if deactivating and target.pk == self.request.user.pk:
            raise ValidationError({'is_active': ['You cannot deactivate your own account.']})
        losing_admin = is_admin(target) and (
            deactivating or (roles is not None and not target.is_superuser and not any(role.is_admin for role in roles))
        )
        if losing_admin and active_admin_count(exclude_user_id=target.pk) == 0:
            raise ValidationError({'detail': 'The last administrator cannot lose the administrator rights.'})
        before_roles = sorted(role.name for role in get_profile(target).roles.all())
        before_active = target.is_active
        user = serializer.save()
        details = {}
        profile = get_profile(user)
        if external_id is not None and external_id != profile.external_id:
            details['external_id'] = [profile.external_id, external_id]
            profile.external_id = external_id
            profile.save(update_fields=['external_id'])
        if roles is not None:
            get_profile(user).roles.set(roles)
        details.update(self._save_valid_until(user, until))
        after_roles = sorted(role.name for role in get_profile(user).roles.all())
        if after_roles != before_roles:
            details['roles'] = {'before': before_roles, 'after': after_roles}
        if user.is_active != before_active:
            details['is_active'] = user.is_active
        if details:
            log_action(self.request, 'user_changed', target=user, details=details)

    @action(detail=True, methods=['get'])
    def rights(self, request, pk=None):
        target = self.get_object()
        profile = get_profile(target)
        active = {role.pk for role in active_roles(profile)}
        until = profile.role_valid_until or {}
        perms = effective_permissions(target)
        return Response({
            'is_admin': perms['is_admin'],
            'roles': [{'id': role.pk, 'name': role.name, 'valid_until': until.get(str(role.pk)),
                       'active': role.pk in active} for role in profile.roles.all()],
            'levels': perms['levels'], 'own': perms['own'], 'own_studies': perms['own_studies'],
            'study_grants': grants_payload(target),
        })

    @action(detail=True, methods=['post'], url_path='reset-password')
    def reset_password(self, request, pk=None):
        user = self.get_object()
        require_reach(self.request.user, user)
        password = generate_password()
        user.set_password(password)
        user.save(update_fields=['password'])
        profile = get_profile(user)
        profile.must_change_password = True
        profile.failed_logins = 0
        profile.locked_until = None
        profile.save(update_fields=['must_change_password', 'failed_logins', 'locked_until'])
        log_action(request, 'password_reset', target=user)
        data = {'initial_password': password}
        if user.email:
            data['mail'] = entry_summary(notify(user, 'password_reset', request=request))
        return Response(data)

    @action(detail=True, methods=['post'], url_path='reset-two-factor')
    def reset_two_factor(self, request, pk=None):
        user = self.get_object()
        require_reach(self.request.user, user)
        profile = get_profile(user)
        if two_factor.enabled(profile):
            two_factor.switch_off(profile)
            log_action(request, 'two_factor_reset', target=user)
        return Response(self.get_serializer(user).data)


class RoleViewSet(AtomicModelViewSet):
    serializer_class = RoleSerializer
    queryset = Role.objects.all()

    def _require_within(self, permissions):
        area = role_within(self.request.user, permissions)
        if area is not None:
            raise forbidden('PERMISSION_DENIED', f"You cannot give more than you have yourself ({area}).")

    def perform_create(self, serializer):
        self._require_within(serializer.validated_data.get('permissions', {}))
        role = serializer.save()
        log_action(self.request, 'role_created', target=role, details={'permissions': role.permissions})

    def perform_update(self, serializer):
        if serializer.instance.is_admin and not is_admin(self.request.user):
            raise forbidden('PERMISSION_DENIED', 'Only administrators may change the administrator role.')
        self._require_within(serializer.instance.permissions or {})
        self._require_within(serializer.validated_data.get('permissions', serializer.instance.permissions or {}))
        before, access = dict(serializer.instance.permissions or {}), self._access(serializer.instance)
        role = serializer.save()
        details = {'before': before, 'after': role.permissions}
        if self._access(role) != access:
            details['access'] = [access, self._access(role)]
        log_action(self.request, 'role_changed', target=role, details=details)

    @staticmethod
    def _access(role):
        return {'require_two_factor': role.require_two_factor, 'login_place': role.login_place}

    def get_delete_blockers(self, instance):
        users = [profile.user for profile in instance.profiles.select_related('user')]
        return [(User, users)] if users else []

    def perform_destroy(self, instance):
        self._require_within(instance.permissions or {})
        if instance.is_admin:
            raise ValidationError({'detail': 'The administrator role cannot be deleted.'})
        super().perform_destroy(instance)
