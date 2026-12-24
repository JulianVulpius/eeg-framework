from rest_framework import permissions
from rest_framework.exceptions import NotAuthenticated, PermissionDenied

from eeg_api.audit import set_current_user
from eeg_api.query_params import parse_id

LEVELS = ['none', 'view', 'edit', 'delete']
LEVEL_RANK = {name: i for i, name in enumerate(LEVELS)}

AREAS = [
    'studies', 'sessions', 'reports', 'export', 'subjects', 'personal_data', 'stimuli', 'triggers',
    'metadata', 'masterdata', 'categories', 'guides', 'analyses', 'recording_addons', 'addons',
    'biosignals', 'import',
    'users', 'roles', 'settings', 'areas', 'backups', 'server', 'audit', 'test_centre',
]

STUDY_TABS = ['general', 'media', 'gallery', 'flow', 'devices', 'groups', 'phases', 'subjects', 'staff', 'roles']
TAB_AREAS = [f'studies.{tab}' for tab in STUDY_TABS]
ALL_AREAS = AREAS + TAB_AREAS

FOLLOWS = {'recording_addons': 'analyses', **{tab: 'studies' for tab in TAB_AREAS}}

OWN_AREAS = ['sessions', 'subjects']
OWN_FLAGS = [f'{area}.own' for area in OWN_AREAS]

STUDY_AREAS = ['studies', 'sessions'] + TAB_AREAS

_STUDY_READ = ['masterdata', 'metadata', 'stimuli', 'triggers', 'categories', 'subjects']
STUDY_PARTS_READ = [f'studies.{part}' for part in ('general', 'flow', 'devices', 'groups', 'phases', 'subjects')]
IMPLIED_READ = {
    'studies': _STUDY_READ,
    'sessions': ['studies', 'subjects', 'masterdata', 'metadata', 'stimuli', 'triggers', 'categories'],
    'reports': ['studies', 'subjects', 'sessions', 'masterdata', 'metadata', 'stimuli', 'triggers', 'categories'],
    'export': ['studies', 'subjects', 'metadata', 'categories'],
    'subjects': ['studies', 'metadata', 'categories'],
    'personal_data': [],
    'stimuli': ['triggers', 'metadata', 'categories'],
    'triggers': ['stimuli', 'categories'],
    'metadata': ['masterdata', 'categories'],
    'masterdata': ['metadata', 'categories'],
    'categories': [],
    'guides': [],
    'analyses': ['reports', 'studies', 'subjects', 'sessions', 'masterdata', 'metadata', 'stimuli', 'triggers',
                 'categories'],
    'recording_addons': ['analyses', 'reports', 'studies', 'subjects', 'sessions', 'masterdata', 'metadata', 'stimuli',
                         'triggers', 'categories'],
    'addons': ['studies', 'metadata', 'categories'],
    'biosignals': ['sessions', 'studies', 'subjects', 'masterdata', 'metadata', 'categories'],
    'import': ['studies', 'subjects', 'metadata', 'categories'],
    'users': ['roles'],
    'roles': ['users'],
    'settings': [],
    'areas': [],
    'backups': [],
    'server': [],
    'audit': ['users'],
    'test_centre': [],
    **{tab: ['studies', *_STUDY_READ] for tab in TAB_AREAS},
}

ADMIN_AREAS = ['users', 'roles', 'settings', 'areas', 'backups', 'server', 'audit', 'test_centre']


def role_level(perms, area):
    perms = perms if isinstance(perms, dict) else {}
    level = perms.get(area)
    if level is None and area in FOLLOWS:
        level = perms.get(FOLLOWS[area])
    return level if level in LEVEL_RANK else 'none'


def role_is_own(perms, area):
    return bool(isinstance(perms, dict) and area in OWN_AREAS and perms.get(f'{area}.own'))


BASENAME_AREAS = {
    'generic-category': {'area': 'categories'},
    'locations': {'area': 'masterdata'},
    'manufacturer': {'area': 'masterdata'},
    'eegchannel': {'area': 'masterdata'},
    'frequency-bands': {'area': 'masterdata'},
    'device-models': {'area': 'masterdata'},
    'modalities': {'area': 'masterdata'},
    'componenttype': {'area': 'masterdata'},
    'device-instances': {'area': 'sessions'},
    'sessions': {'area': 'sessions'},
    'recordings': {'area': 'sessions'},
    'presentation-runs': {'area': 'sessions'},
    'biosignal-streams': {'area': 'biosignals', 'also_edit': ['sessions']},
    'trigger-definitions': {'area': 'triggers'},
    'trigger-groups': {'area': 'triggers'},
    'trigger-pairs': {'area': 'triggers'},
    'trigger-hotkeys': {'area': 'triggers'},
    'stimuli': {'area': 'stimuli'},
    'playlists': {'area': 'stimuli'},
    'content-types': {'area': 'metadata', 'public_read': True},
    'metadata-registry': {'area': 'metadata'},
    'metadata-definitions': {'area': 'metadata'},
    'metadata-groups': {'area': 'metadata'},
    'metadata-instances': {'area': 'metadata', 'by_target': True},
    'subjects': {'area': 'subjects', 'create_also': ['sessions']},
    'subject-profile-infos': {'area': 'subjects'},
    'media-assets': {'area': 'studies', 'also_edit': ['studies.media', 'studies.gallery', 'addons']},
    'components': {'area': 'studies'},
    'pages': {'area': 'studies'},
    'page-groups': {'area': 'studies'},
    'events': {'area': 'studies', 'edit_any': TAB_AREAS},
    'event-gallery': {'area': 'studies.gallery'},
    'event-roles': {'area': 'studies.roles'},
    'event-groups': {'area': 'studies.groups', 'edit_any': ['studies.groups', 'studies.phases']},
    'event-subject-assignments': {'area': 'studies.subjects', 'create_also': ['sessions']},
    'event-staff-assignments': {'area': 'studies.staff'},
    'event-device-pool': {'area': 'studies.devices'},
    'phase-device-configs': {'area': 'studies.phases', 'create_also': ['sessions']},
    'users': {'area': 'users'},
    'roles': {'area': 'roles'},
    'audit-log': {'area': 'audit'},
    'mail-log': {'area': 'audit'},
    'lab-guides': {'area': 'guides', 'public_read': True},
}

READ_ACTIONS = {'bulk_check', 'search', 'required_status'}

PRIVATE_FORM_TABLES = {'subjectprofile': 'subjects'}

MODEL_AREAS = {
    'location': 'masterdata', 'session': 'sessions', 'event': 'studies', 'playlist': 'stimuli',
    'stimulus': 'stimuli', 'triggergroup': 'triggers', 'manufacturer': 'masterdata',
    'frequencyband': 'masterdata', 'eegchannel': 'masterdata',
    'subjectprofile': 'subjects',
    'devicemodel': 'masterdata', 'eventgrouppagegroupdevice': 'studies', 'deviceinstance': 'sessions',
    'component': 'studies',
}

KIOSK_READ_BASENAMES = {
    'sessions', 'metadata-groups', 'metadata-instances', 'generic-category', 'device-instances',
    'event-device-pool', 'phase-device-configs', 'device-models', 'content-types',
}
KIOSK_WRITE_BASENAMES = {'sessions', 'device-instances', 'recordings'}
KIOSK_SESSION_READS = {'retrieve', 'blueprint', 'saved_metadata', 'presentation'}
KIOSK_SESSION_WRITES = {'save_metadata', 'confirm_document', 'addon_events', 'finish'}

SUBJECT_SESSION_ACTIONS = {'blueprint', 'saved_metadata', 'save_metadata', 'confirm_document', 'finish'}
SUBJECT_READ_BASENAMES = {'metadata-groups', 'content-types'}


def signed_in_by_sso(request):
    return bool(hasattr(request, 'session') and request.session.get('sso'))


def must_set_up(profile, session):
    from eeg_api.services import two_factor
    return two_factor.must_set_up(profile, session)


def real_is_admin(user):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profile = getattr(user, 'profile', None)
    return bool(profile and profile.roles.filter(is_admin=True).exists())


def is_admin(user):
    if getattr(user, '_view_as_role', None) is not None:
        return False
    return real_is_admin(user)


def apply_view_as(request):
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated or not hasattr(request, 'session'):
        return
    role_id = request.session.get('view_as_role')
    role = None
    if role_id:
        from eeg_api.models import Role
        role = Role.objects.filter(pk=role_id, is_admin=False).first()
        if role is None or not real_is_admin(user):
            request.session.pop('view_as_role', None)
            role = None
    if getattr(user, '_view_as_role', None) != role:
        user._view_as_role = role
        user._eeg_permissions = None
        user._eeg_grants = None


def merge_levels(role_permissions):
    result = {area: 'none' for area in ALL_AREAS}
    for perms in role_permissions:
        for area in ALL_AREAS:
            level = role_level(perms, area)
            if LEVEL_RANK[level] > LEVEL_RANK[result[area]]:
                result[area] = level
    return result


def merge_full_levels(role_permissions):
    result = {area: 'none' for area in OWN_AREAS}
    for perms in role_permissions:
        for area in OWN_AREAS:
            if role_is_own(perms, area):
                continue
            level = role_level(perms, area)
            if LEVEL_RANK[level] > LEVEL_RANK[result[area]]:
                result[area] = level
    return result


def clean_study_levels(perms):
    if not isinstance(perms, dict):
        return {}
    return {area: level for area, level in perms.items()
            if area in STUDY_AREAS and level in LEVEL_RANK and level != 'none'}


def grant_level(grant, area):
    return role_level(grant['levels'], area)


def _today():
    from django.utils import timezone
    return timezone.localdate()


def active_roles(profile):
    if profile is None:
        return []
    until = getattr(profile, 'role_valid_until', None) or {}
    today = _today().isoformat()
    return [role for role in profile.roles.all() if not until.get(str(role.pk)) or until[str(role.pk)] >= today]


def study_grants(user):
    cached = getattr(user, '_eeg_grants', None)
    if cached is not None:
        return cached
    grants = []
    if user and user.is_authenticated and getattr(user, '_view_as_role', None) is None:
        from django.db.models import Q
        from eeg_api.models import EventStaffAssignment
        today = _today()
        staff_rows = EventStaffAssignment.objects.filter(user=user).filter(
            Q(valid_until__isnull=True) | Q(valid_until__gte=today)).select_related('role__event')
        for staff in staff_rows:
            levels = clean_study_levels(staff.role.permissions)
            if levels:
                grants.append({'event': staff.role.event_id, 'group': staff.event_group_id,
                               'role': staff.role_id, 'levels': levels, 'practice': staff.role.event.is_practice})
    try:
        user._eeg_grants = grants
    except AttributeError:
        pass
    return grants


def subject_profile_of(user):
    if not user or not user.is_authenticated or getattr(user, '_view_as_role', None) is not None:
        return None
    from eeg_api.models import SubjectProfile
    return SubjectProfile.objects.filter(user=user).first()


def effective_permissions(user):
    if is_admin(user):
        levels = {area: 'delete' for area in ALL_AREAS}
        return {'levels': levels, 'role_levels': dict(levels), 'full_levels': {area: 'delete' for area in OWN_AREAS},
                'own': [], 'readable': list(ALL_AREAS), 'is_admin': True}
    view_as = getattr(user, '_view_as_role', None)
    if view_as is not None:
        roles = [view_as]
    else:
        profile = getattr(user, 'profile', None) if user and user.is_authenticated else None
        roles = active_roles(profile)
    role_perms = [role.permissions for role in roles]
    levels = merge_levels(role_perms)
    role_levels = dict(levels)
    full = merge_full_levels(role_perms)
    for grant in study_grants(user):
        for area in STUDY_AREAS:
            if grant['practice'] or grant_level(grant, area) == 'none' or role_levels[area] != 'none':
                continue
            levels[area] = 'view'
            if area in OWN_AREAS:
                full[area] = 'view'
    readable = {area for area, level in levels.items() if LEVEL_RANK[level] >= 1}
    for area in list(readable):
        readable.update(IMPLIED_READ.get(area, []))
    if 'studies' in readable:
        readable.update(part for part in STUDY_PARTS_READ if any(perms.get(part) != 'none' for perms in role_perms))
    own = [area for area in OWN_AREAS if LEVEL_RANK[levels[area]] > LEVEL_RANK[full[area]]]
    return {'levels': levels, 'role_levels': role_levels, 'full_levels': full, 'own': own,
            'readable': sorted(readable), 'is_admin': False}


def apply_invitation(request):
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated or not hasattr(request, 'session'):
        return None
    profile = getattr(user, 'profile', None)
    if profile is None or not profile.technical:
        user._invited_session = None
        return None
    from eeg_api.services.invitations import valid
    invitation = valid().filter(pk=request.session.get('invitation')).select_related('session').first()
    user._invited_session = invitation.session_id if invitation is not None else 0
    return invitation


def invited_session(user):
    return getattr(user, '_invited_session', None)


def is_subject_only(user):
    if invited_session(user):
        return True
    perms = _cached_permissions(user)
    if perms['is_admin'] or any(level != 'none' for level in perms['levels'].values()):
        return False
    return subject_profile_of(user) is not None


def user_can(user, area, level):
    perms = _cached_permissions(user)
    if perms['is_admin']:
        return True
    if level == 'view':
        return area in perms['readable']
    return LEVEL_RANK[perms['levels'].get(area, 'none')] >= LEVEL_RANK[level]


def _cached_permissions(user):
    cached = getattr(user, '_eeg_permissions', None)
    if cached is None:
        cached = effective_permissions(user)
        try:
            user._eeg_permissions = cached
        except AttributeError:
            pass
    return cached


def _session_scope(session):
    group = session.phase.event_group
    return group.event_id, group.pk


def scope_of(obj):
    name = obj.__class__.__name__
    if name == 'Event':
        return obj.pk, None
    if name == 'EventGroup':
        return obj.event_id, obj.pk
    if name == 'EventSubjectAssignment':
        return obj.event_id, obj.group_id
    if name in ('EventRole', 'EventDeviceModel', 'EventGallery'):
        return obj.event_id, None
    if name == 'EventStaffAssignment':
        return obj.role.event_id, obj.event_group_id
    if name == 'EventGroupPageGroup':
        return obj.event_group.event_id, obj.event_group_id
    if name == 'EventGroupPageGroupDevice':
        return obj.phase.event_group.event_id, obj.phase.event_group_id
    if name == 'Session':
        return _session_scope(obj)
    if name == 'MetaDataGroupInstance':
        ct = obj.content_type
        if ct is not None and ct.model == 'session':
            from eeg_api.models import Session
            session = Session.objects.filter(pk=obj.object_id).select_related('phase__event_group').first()
            return _session_scope(session) if session else None
        if ct is not None and ct.model == 'event':
            return obj.object_id, None
        return None
    session = getattr(obj, 'session', None)
    if session is not None and session.__class__.__name__ == 'Session':
        return _session_scope(session)
    return None


def scope_from_data(data):
    from eeg_api import models as m
    if not hasattr(data, 'get'):
        return None

    def pick(key, model):
        number = parse_id(data.get(key))
        return model.objects.filter(pk=number).first() if number is not None else None

    session = pick('session', m.Session)
    if session is not None:
        return _session_scope(session)
    if data.get('content_type') and data.get('object_id'):
        from django.contrib.contenttypes.models import ContentType
        ct_id = parse_id(data.get('content_type'))
        content_type = ContentType.objects.filter(pk=ct_id).first() if ct_id is not None else None
        model = content_type.model if content_type else None
        if model == 'session':
            session = pick('object_id', m.Session)
            return _session_scope(session) if session else None
        if model == 'event':
            event = pick('object_id', m.Event)
            return (event.pk, None) if event else None
    phase = pick('phase', m.EventGroupPageGroup)
    if phase is not None:
        return phase.event_group.event_id, phase.event_group_id
    group = pick('event_group', m.EventGroup) or pick('event_group_id', m.EventGroup) or pick('group', m.EventGroup)
    if group is not None:
        return group.event_id, group.pk
    role = pick('role', m.EventRole)
    if role is not None:
        return role.event_id, None
    event = pick('event', m.Event)
    if event is not None:
        return event.pk, None
    return None


def grants_for(user, area, level):
    return [g for g in study_grants(user) if LEVEL_RANK[grant_level(g, area)] >= LEVEL_RANK[level]]


def grant_matches(grants, scope):
    if scope is None:
        return False
    event_id, group_id = scope
    return any(g['event'] == event_id and (g['group'] is None or g['group'] == group_id) for g in grants)


def level_in_scope(user, area, scope, everybody=False):
    perms = _cached_permissions(user)
    if perms['is_admin']:
        return 'delete'
    best = perms['full_levels' if everybody and area in OWN_AREAS else 'levels'].get(area, 'none')
    if area in STUDY_AREAS and scope is not None:
        for g in study_grants(user):
            if grant_matches([g], scope):
                level = grant_level(g, area)
                if LEVEL_RANK[level] > LEVEL_RANK[best]:
                    best = level
    return best


def can_in_scope(user, area, level, scope):
    return LEVEL_RANK[level_in_scope(user, area, scope)] >= LEVEL_RANK[level]


def role_within(user, perms):
    own = _cached_permissions(user)
    if own['is_admin']:
        return None
    for area in ALL_AREAS:
        level = role_level(perms, area)
        if LEVEL_RANK[level] > LEVEL_RANK[own['role_levels'].get(area, 'none')]:
            return area
        if area in OWN_AREAS and not role_is_own(perms, area) and \
                LEVEL_RANK[level] > LEVEL_RANK[own['full_levels'].get(area, 'none')]:
            return area
    return None


def clean_role_permissions(value):
    if not isinstance(value, dict):
        raise ValueError('Expected {area: level}.')
    clean = {}
    for area, level in value.items():
        if area in OWN_FLAGS:
            if level is True:
                clean[area] = True
            continue
        if area not in ALL_AREAS:
            raise ValueError(f"Unknown area '{area}'.")
        if level not in LEVELS:
            raise ValueError(f"Unknown level '{level}' (allowed: {', '.join(LEVELS)}).")
        if area in FOLLOWS or level != 'none':
            clean[area] = level
    return clean


def events_where(user, area, level):
    perms = _cached_permissions(user)
    if perms['is_admin'] or LEVEL_RANK[perms['role_levels'].get(area, 'none')] >= LEVEL_RANK[level]:
        return None
    grants = grants_for(user, area, level)
    return ({g['event'] for g in grants if g['group'] is None},
            {g['group'] for g in grants if g['group'] is not None})


def own_only(user, area, level='view'):
    if area not in OWN_AREAS:
        return False
    perms = _cached_permissions(user)
    if perms['is_admin']:
        return False
    top = LEVEL_RANK[perms['levels'].get(area, 'none')]
    full = LEVEL_RANK[perms['full_levels'].get(area, 'none')]
    return top >= LEVEL_RANK[level] > full


def grants_within(user, target):
    return all(can_in_scope(user, area, grant_level(grant, area), (grant['event'], grant['group']))
               for grant in study_grants(target) if not grant['practice'] for area in STUDY_AREAS)


def require_reach(actor, target):
    from eeg_api.services.accounts import get_profile
    if is_admin(actor) or target.pk == actor.pk:
        return
    if is_admin(target):
        raise _forbidden('PERMISSION_DENIED', 'Only administrators may change the account of an administrator.')
    if any(role_within(actor, role.permissions) for role in get_profile(target).roles.all()) or not grants_within(actor, target):
        raise _forbidden('PERMISSION_DENIED', 'This account has rights you do not have yourself. Only somebody with at least '
                                              'these rights can change it.')


def _grant_q(user, area, level, event_path, group_path=None):
    from django.db.models import Q
    query = Q(pk__in=[])
    for grant in grants_for(user, area, level):
        if grant['group'] is None or group_path is None:
            query |= Q(**{event_path: grant['event']})
        else:
            query |= Q(**{group_path: grant['group']})
    return query


def visible_sessions(queryset, user, level='view', prefix=''):
    if not own_only(user, 'sessions', level):
        return queryset
    from django.db.models import Q
    query = Q(**{f'{prefix}created_by': user}) | _grant_q(
        user, 'sessions', level, f'{prefix}phase__event_group__event_id', f'{prefix}phase__event_group_id')
    return queryset.filter(query).distinct()


def visible_subjects(queryset, user, level='view', prefix=''):
    if not own_only(user, 'subjects', level):
        return queryset
    from django.db.models import Q
    query = Q(**{f'{prefix}created_by': user})
    for area in ('studies.subjects', 'sessions'):
        query |= _grant_q(user, area, level, f'{prefix}event_assignments__event_id',
                          f'{prefix}event_assignments__group_id')
    return queryset.filter(query).distinct()


def visible_forms(queryset, user, level='view'):
    from django.contrib.contenttypes.models import ContentType
    from django.db.models import Q
    from eeg_api.models import DeviceInstance, Session, SubjectProfile
    sessions = visible_sessions(Session.objects.all(), user, level)
    owners = [(area, model, rows) for area, model, rows in (
        ('sessions', Session, sessions),
        ('sessions', DeviceInstance, DeviceInstance.objects.filter(session__in=sessions)),
        ('subjects', SubjectProfile, visible_subjects(SubjectProfile.objects.all(), user, level)),
    ) if own_only(user, area, level)]
    for _area, model, rows in owners:
        kind = ContentType.objects.get_for_model(model)
        queryset = queryset.exclude(Q(content_type=kind) & ~Q(object_id__in=rows.values('pk')))
    return queryset


def require_visible_session(user, session, level):
    if not own_row_allowed(user, session, level):
        raise _forbidden('PERMISSION_DENIED', 'Only your own entries.')


def check_written(request, instance):
    user = request.user
    level = 'edit'
    granted = getattr(request, '_granted', None)
    if granted is not None:
        areas, level = granted
        scope = scope_of(instance)
        if not any(grant_matches(grants_for(user, area, level), scope) for area in areas):
            raise _forbidden('PERMISSION_DENIED', f'Missing right: {areas[0]} ({level}) in this study.')
    if instance.__class__.__name__ == 'MetaDataGroupInstance' \
            and not can_in_scope(user, _target_area_of_instance(instance), level, scope_of(instance)):
        raise _forbidden('PERMISSION_DENIED', 'You may not change forms of this table.')
    if not own_row_allowed(user, instance, level):
        raise _forbidden('PERMISSION_DENIED', 'Only your own entries.')


def own_row_allowed(user, obj, level):
    name = obj.__class__.__name__
    if name == 'SubjectProfile':
        if not own_only(user, 'subjects', level) or obj.created_by_id == getattr(user, 'id', None):
            return True
        return any(grant_matches(grants_for(user, area, level), (a.event_id, a.group_id))
                   for area in ('studies.subjects', 'sessions') for a in obj.event_assignments.all())
    if name == 'SubjectProfileInfo':
        return own_row_allowed(user, obj.subject, level)
    if name == 'MetaDataGroupInstance':
        from eeg_api.models import MetaDataGroupInstance
        return obj.pk is None or visible_forms(MetaDataGroupInstance.objects.filter(pk=obj.pk), user, level).exists()
    session = obj if name == 'Session' else getattr(obj, 'session', None)
    if session is None or session.__class__.__name__ != 'Session':
        return True
    if not own_only(user, 'sessions', level) or session.created_by_id == getattr(user, 'id', None):
        return True
    return grant_matches(grants_for(user, 'sessions', level), _session_scope(session))


def _field_changed(instance, field, value):
    current = getattr(instance, field, None)
    if hasattr(current, 'all') and isinstance(value, (list, tuple)):
        return sorted(obj.pk for obj in current.all()) != sorted(getattr(item, 'pk', item) for item in value)
    return current != value


def require_field_rights(user, instance, validated_data, field_areas, default_area, scope, current=None):
    current = current or {}
    for field, value in validated_data.items():
        area = field_areas.get(field, default_area)
        if field in current:
            changed = sorted(current[field](instance)) != sorted(getattr(item, 'pk', item) for item in value)
        else:
            changed = _field_changed(instance, field, value)
        if changed and not can_in_scope(user, area, 'edit', scope):
            raise _forbidden('PERMISSION_DENIED', f'Missing right: {area} (edit) in this study.')


def required_level(request, view):
    action = getattr(view, 'action', None)
    if request.method in permissions.SAFE_METHODS or action in READ_ACTIONS:
        return 'view'
    return getattr(view, 'delete_level', 'delete') if request.method == 'DELETE' else 'edit'


def _forbidden(code, message):
    exc = PermissionDenied(message)
    exc.error_code = code
    return exc


class AreaPermission(permissions.BasePermission):

    def has_permission(self, request, view):
        if getattr(view, 'public', False):
            return True
        user = request.user
        if not user or not user.is_authenticated:
            raise NotAuthenticated()
        set_current_user(user)
        user._eeg_permissions = None
        user._eeg_grants = None
        apply_view_as(request)

        profile = getattr(user, 'profile', None)
        if profile is not None and profile.technical:
            return self._invited_allowed(request, view, user)

        kiosk_session = request.session.get('kiosk_session') if hasattr(request, 'session') else None
        if getattr(view, 'auth_endpoint', False):
            if kiosk_session and not getattr(view, 'kiosk_endpoint', False):
                raise _forbidden('KIOSK_ACTIVE', 'Subject mode is active: only the runner of this session is available.')
            return True

        if profile is not None and profile.must_change_password and not signed_in_by_sso(request):
            raise _forbidden('PASSWORD_CHANGE_REQUIRED', 'Please change your start password first.')
        if must_set_up(profile, request.session if hasattr(request, 'session') else None):
            raise _forbidden('TWO_FACTOR_SETUP_REQUIRED', 'Please set up the second factor first.')

        if kiosk_session:
            return self._kiosk_allowed(request, view, int(kiosk_session))

        if getattr(view, 'tutorial_endpoint', False):
            return True

        if getattr(view, 'subject_endpoint', False):
            if subject_profile_of(user) is None:
                raise _forbidden('PERMISSION_DENIED', 'Only for accounts linked to a subject.')
            return True

        if is_subject_only(user):
            return self._subject_allowed(request, view, user)

        if getattr(view, 'own_work_endpoint', False):
            need = 'view' if required_level(request, view) == 'view' else 'edit'
            if user_can(user, view.permission_area, need):
                return True
            raise _forbidden('PERMISSION_DENIED', f'Missing right: {view.permission_area} ({need}).')

        areas = getattr(view, 'permission_any_areas', None)
        if areas:
            if any(user_can(user, area, 'view') for area in areas):
                return True
            raise _forbidden('PERMISSION_DENIED', f"Missing right: one of {', '.join(areas)} (view).")

        return self._area_allowed(request, view)

    def has_object_permission(self, request, view, obj):
        kiosk_session = request.session.get('kiosk_session') if hasattr(request, 'session') else None
        if kiosk_session and getattr(view, 'basename', None) in KIOSK_WRITE_BASENAMES | KIOSK_READ_BASENAMES:
            session_id = obj.pk if view.basename == 'sessions' else getattr(obj, 'session_id', None)
            if view.basename == 'metadata-instances':
                session_id = int(kiosk_session) if _form_of_session(obj, int(kiosk_session)) else None
            if view.basename in ('sessions', 'device-instances', 'recordings', 'metadata-instances') \
                    and session_id != int(kiosk_session):
                raise _forbidden('KIOSK_ACTIVE', 'Subject mode: only the current session is available.')
        study_check = getattr(request, '_study_check', None)
        if study_check is not None:
            area, level = study_check
            if not grant_matches(grants_for(request.user, area, level), scope_of(obj)):
                raise _forbidden('PERMISSION_DENIED', f'Missing right: {area} ({level}) in this study.')
        any_check = getattr(request, '_study_check_any', None)
        if any_check is not None:
            areas, level = any_check
            if not any(grant_matches(grants_for(request.user, area, level), scope_of(obj)) for area in areas):
                raise _forbidden('PERMISSION_DENIED', 'Missing right to change this study.')
        if not own_row_allowed(request.user, obj, required_level(request, view)):
            raise _forbidden('PERMISSION_DENIED', 'Only your own entries.')
        if getattr(view, 'basename', None) == 'metadata-instances' and required_level(request, view) != 'view':
            area = _target_area_of_instance(obj)
            if not can_in_scope(request.user, area, required_level(request, view), scope_of(obj)):
                raise _forbidden('PERMISSION_DENIED', 'You may not change forms of this table.')
        return True

    def _area_allowed(self, request, view):
        level = required_level(request, view)
        area = getattr(view, 'permission_area', None)
        config = {}
        if area is None:
            config = BASENAME_AREAS.get(getattr(view, 'basename', None))
            if config is None:
                if is_admin(request.user):
                    return True
                raise _forbidden('PERMISSION_DENIED', 'This part of the API is only open to administrators.')
            area = config['area']

        if level == 'view' and config.get('public_read'):
            return True
        if config.get('by_target') and level != 'view':
            target = _target_area_of_view(view) or _target_area_from_request(request)
            if target is not None:
                area = target
        if user_can(request.user, area, level):
            return True
        if level != 'view' and area in STUDY_AREAS and self._study_allowed(request, view, area, level):
            return True
        if level != 'view':
            for other in config.get('also_edit', []):
                if user_can(request.user, other, level) or grants_for(request.user, other, level):
                    return True
        edit_any = config.get('edit_any') or getattr(view, 'edit_any_areas', None)
        if level == 'edit' and request.method in ('PUT', 'PATCH') and edit_any:
            if any(user_can(request.user, other, 'edit') for other in edit_any):
                return True
            if any(grants_for(request.user, other, 'edit') for other in edit_any):
                request._study_check_any = request._granted = (list(edit_any), 'edit')
                return True
        if level == 'edit' and request.method == 'POST' and getattr(view, 'action', None) == 'create':
            for other in config.get('create_also', []):
                if user_can(request.user, other, 'edit'):
                    return True
                grants = grants_for(request.user, other, 'edit')
                if grants and config['area'] == 'subjects':
                    return True
                if grant_matches(grants, scope_from_data(request.data)):
                    request._granted = ([other], 'edit')
                    return True
        raise _forbidden('PERMISSION_DENIED', f'Missing right: {area} ({level}).')

    def _study_allowed(self, request, view, area, level):
        grants = grants_for(request.user, area, level)
        if not grants:
            return False
        if getattr(view, 'study_scope_per_row', False):
            return True
        if getattr(view, 'study_scope_from_data', False):
            return grant_matches(grants, scope_from_data(request.data))
        kwargs = getattr(view, 'kwargs', None) or {}
        request._granted = ([area], level)
        if kwargs.get('pk') is not None:
            request._study_check = (area, level)
            return True
        if request.method == 'POST' and getattr(view, 'action', None) in ('create', 'save_manual_instance'):
            return grant_matches(grants, scope_from_data(request.data))
        return False

    def _invited_allowed(self, request, view, user):
        invitation = apply_invitation(request)
        if invitation is None:
            raise _forbidden('INVITATION_ENDED',
                             'This invitation has ended. Please ask the study team for a new one.')
        if getattr(view, 'invited_endpoint', False):
            if request.method in getattr(view, 'invited_methods', ('GET', 'POST')):
                return True
        elif getattr(view, 'basename', None) in SUBJECT_READ_BASENAMES and required_level(request, view) == 'view':
            return True
        elif getattr(view, 'basename', None) == 'sessions' and getattr(view, 'action', None) in SUBJECT_SESSION_ACTIONS \
                and str((getattr(view, 'kwargs', None) or {}).get('pk')) == str(invitation.session_id):
            return True
        raise _forbidden('SUBJECT_ACCOUNT', 'An invitation only opens the questionnaire it belongs to.')

    def _subject_allowed(self, request, view, user):
        basename = getattr(view, 'basename', None)
        level = required_level(request, view)
        if basename in SUBJECT_READ_BASENAMES and level == 'view':
            return True
        if basename == 'sessions' and getattr(view, 'action', None) in SUBJECT_SESSION_ACTIONS:
            from eeg_api.models import Session
            pk = (getattr(view, 'kwargs', None) or {}).get('pk')
            if pk is not None and Session.objects.filter(
                    pk=pk, subject__user=user, subject_entry=True).exists():
                return True
        raise _forbidden('SUBJECT_ACCOUNT', 'Subject accounts may only use "My data".')

    def _kiosk_allowed(self, request, view, session_id):
        basename = getattr(view, 'basename', None)
        level = required_level(request, view)
        if level == 'view' and basename in KIOSK_READ_BASENAMES:
            if basename == 'sessions' and view.kwargs.get('pk') is None:
                raise _forbidden('KIOSK_ACTIVE', 'Subject mode: session lists are not available.')
            allowed = {
                'sessions': str(view.kwargs.get('pk')) == str(session_id) and view.action in KIOSK_SESSION_READS,
                'metadata-instances': view.action == 'retrieve',
                'device-instances': view.kwargs.get('pk') is not None
                or str(request.query_params.get('session')) == str(session_id),
            }
            if not allowed.get(basename, True):
                raise _forbidden('KIOSK_ACTIVE', 'Subject mode: only the current session is available.')
            return True
        if level == 'edit' and basename in KIOSK_WRITE_BASENAMES:
            if basename == 'sessions':
                if str(view.kwargs.get('pk')) == str(session_id) and view.action in KIOSK_SESSION_WRITES:
                    return True
            else:
                named = 'session' in request.data and str(request.data['session']) == str(session_id)
                if named or ('session' not in request.data and getattr(view, 'action', None) != 'create'):
                    return True
        raise _forbidden('KIOSK_ACTIVE', 'Subject mode is active: only the runner of this session is available.')


def _target_area_from_request(request):
    from django.contrib.contenttypes.models import ContentType
    ct_id = parse_id(request.data.get('content_type')) if hasattr(request.data, 'get') else None
    content_type = ContentType.objects.filter(pk=ct_id).first() if ct_id is not None else None
    if content_type is None:
        return None
    return MODEL_AREAS.get(content_type.model, 'metadata')


def _target_area_of_view(view):
    pk = parse_id((getattr(view, 'kwargs', None) or {}).get('pk'))
    if pk is None:
        return None
    from eeg_api.models import MetaDataGroupInstance
    instance = MetaDataGroupInstance.objects.filter(pk=pk).select_related('content_type').first()
    return _target_area_of_instance(instance) if instance is not None else None


def _form_of_session(form, session_id):
    from eeg_api.models import DeviceInstance, EventGroupPageGroupDevice, Session
    kind = form.content_type.model if form.content_type_id else ''
    if kind == 'session':
        return form.object_id == session_id
    if kind == 'deviceinstance':
        return DeviceInstance.objects.filter(pk=form.object_id, session_id=session_id).exists()
    if kind == 'eventgrouppagegroupdevice':
        return EventGroupPageGroupDevice.objects.filter(
            pk=form.object_id, phase__in=Session.objects.filter(pk=session_id).values('phase')).exists()
    return False


def hidden_form_tables(user):
    return {model for model, area in PRIVATE_FORM_TABLES.items() if not user_can(user, area, 'view')}


def _target_area_of_instance(instance):
    ct = getattr(instance, 'content_type', None)
    return MODEL_AREAS.get(ct.model, 'metadata') if ct is not None else 'metadata'
