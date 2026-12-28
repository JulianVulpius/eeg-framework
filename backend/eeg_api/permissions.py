from django.contrib.contenttypes.models import ContentType
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from eeg_api.models import (
    DeviceInstance, Event, EventGroup, EventGroupPageGroup, EventGroupPageGroupDevice, EventRole, EventStaffAssignment,
    EventSubjectAssignment, MetaDataGroupInstance, Role, Session, SubjectProfile,
)
from eeg_api.query_params import parse_id
from eeg_api.services.accounts.accounts import get_profile
from eeg_api.services.participants.invitations import valid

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

FOLLOWS = {'recording_addons': 'analyses', **dict.fromkeys(TAB_AREAS, 'studies')}

OWN_AREAS = ['sessions', 'subjects']
OWN_FLAGS = [f'{area}.own' for area in OWN_AREAS]

STUDY_AREAS = ['studies', 'sessions'] + TAB_AREAS
SEPARATE_AREAS = ['studies', 'sessions', 'subjects']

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

ONLY_THE_RUNNER = 'Subject mode is active: only the runner of this session is available.'


def role_level(perms, area):
    perms = perms if isinstance(perms, dict) else {}
    level = perms.get(area)
    if level is None and area in FOLLOWS:
        level = perms.get(FOLLOWS[area])
    return level if level in LEVEL_RANK else 'none'


def role_is_own(perms, area):
    return bool(isinstance(perms, dict) and area in OWN_AREAS and perms.get(f'{area}.own'))


PRIVATE_FORM_TABLES = {'subjectprofile': 'subjects', 'session': 'sessions', 'deviceinstance': 'sessions'}

MODEL_AREAS = {
    'location': 'masterdata', 'session': 'sessions', 'event': 'studies', 'playlist': 'stimuli',
    'stimulus': 'stimuli', 'triggergroup': 'triggers', 'manufacturer': 'masterdata',
    'frequencyband': 'masterdata', 'eegchannel': 'masterdata',
    'subjectprofile': 'subjects',
    'devicemodel': 'masterdata', 'eventgrouppagegroupdevice': 'studies.phases', 'deviceinstance': 'sessions',
    'component': 'studies',
}


def signed_in_by_sso(request):
    return bool(hasattr(request, 'session') and request.session.get('sso'))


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
        role = Role.objects.filter(pk=role_id, is_admin=False).first()
        if role is None or not real_is_admin(user):
            request.session.pop('view_as_role', None)
            role = None
    if getattr(user, '_view_as_role', None) != role:
        user._view_as_role = role
        user._eeg_permissions = None
        user._eeg_grants = None


def highest(levels):
    return max(levels, key=LEVEL_RANK.get, default='none')


def merge_levels(role_permissions):
    return {area: highest(role_level(perms, area) for perms in role_permissions) for area in ALL_AREAS}


def merge_full_levels(role_permissions):
    return {area: highest(role_level(perms, area) for perms in role_permissions if not role_is_own(perms, area))
            for area in OWN_AREAS}


def clean_study_levels(perms):
    if not isinstance(perms, dict):
        return {}
    return {area: level for area, level in perms.items()
            if area in STUDY_AREAS and level in LEVEL_RANK and level != 'none'}


def grant_level(grant, area):
    return role_level(grant['levels'], area)


def _today():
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
    return SubjectProfile.objects.filter(user=user).first()


def _readable(levels, role_perms):
    readable = {area for area, level in levels.items() if LEVEL_RANK[level] >= 1}
    for area in list(readable):
        readable.update(IMPLIED_READ.get(area, []))
    if 'studies' in readable:
        readable.update(part for part in STUDY_PARTS_READ
                        if not role_perms or any(perms.get(part) != 'none' for perms in role_perms))
    return readable


def _open_through_roles(role_levels, role_perms):
    exports_every_session = {'sessions'} if role_levels['export'] != 'none' else set()
    return _readable(role_levels, role_perms) | exports_every_session


def _granted_somewhere(user, area):
    return any(not grant['practice'] and grant_level(grant, area) != 'none' for grant in study_grants(user))


def effective_permissions(user):
    if is_admin(user):
        levels = dict.fromkeys(ALL_AREAS, 'delete')
        return {'levels': levels, 'role_levels': dict(levels), 'full_levels': dict.fromkeys(OWN_AREAS, 'delete'),
                'own': [], 'own_studies': [], 'readable': list(ALL_AREAS), 'is_admin': True}
    view_as = getattr(user, '_view_as_role', None)
    if view_as is not None:
        roles = [view_as]
    else:
        profile = getattr(user, 'profile', None) if user and user.is_authenticated else None
        roles = active_roles(profile)
    role_perms = [role.permissions for role in roles]
    role_levels = merge_levels(role_perms)
    full = merge_full_levels(role_perms)
    levels = {area: 'view' if level == 'none' and area in STUDY_AREAS and _granted_somewhere(user, area) else level
              for area, level in role_levels.items()}
    readable = _readable(levels, role_perms)
    open_to_all = _open_through_roles(role_levels, role_perms)
    return {'levels': levels, 'role_levels': role_levels, 'full_levels': full,
            'own': [area for area in OWN_AREAS if LEVEL_RANK[role_levels[area]] > LEVEL_RANK[full[area]]],
            'own_studies': [area for area in SEPARATE_AREAS if area in readable and area not in open_to_all],
            'readable': sorted(readable), 'is_admin': False}


def apply_invitation(request):
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated or not hasattr(request, 'session'):
        return None
    profile = getattr(user, 'profile', None)
    if profile is None or not profile.technical:
        user._invited_session = None
        return None
    invitation = valid().filter(pk=request.session.get('invitation')).select_related('session').first()
    user._invited_session = invitation.session_id if invitation is not None else 0
    return invitation


def invited_session(user):
    return getattr(user, '_invited_session', None)


def kiosk_session_id(request):
    session_id = request.session.get('kiosk_session') if hasattr(request, 'session') else None
    return int(session_id) if session_id else None


def kiosk_scope(request):
    return request.session.get('kiosk_scope', 'SUBJECT') if kiosk_session_id(request) else None


def is_subject_only(user):
    if invited_session(user):
        return True
    perms = _cached_permissions(user)
    if perms['is_admin'] or any(level != 'none' for level in perms['levels'].values()):
        return False
    return subject_profile_of(user) is not None


def forced_scope(request):
    if is_subject_only(request.user):
        return 'SUBJECT'
    scope = kiosk_scope(request)
    return None if scope == 'ALL' else scope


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


def session_scope(session):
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
    if name in ('EventRole', 'EventDeviceModel', 'EventGallery', 'EventPageGroup'):
        return obj.event_id, None
    if name == 'EventStaffAssignment':
        return obj.role.event_id, obj.event_group_id
    if name == 'EventGroupPageGroup':
        return obj.event_group.event_id, obj.event_group_id
    if name == 'EventGroupPageGroupDevice':
        return obj.phase.event_group.event_id, obj.phase.event_group_id
    if name == 'Session':
        return session_scope(obj)
    if name == 'MetaDataGroupInstance':
        content_type = obj.content_type
        if content_type is not None and content_type.model == 'session':
            session = Session.objects.filter(pk=obj.object_id).select_related('phase__event_group').first()
            return session_scope(session) if session else None
        if content_type is not None and content_type.model == 'event':
            return obj.object_id, None
        if content_type is not None and content_type.model == 'eventgrouppagegroupdevice':
            device = EventGroupPageGroupDevice.objects.filter(pk=obj.object_id).select_related('phase__event_group').first()
            return scope_of(device) if device else None
        return None
    session = getattr(obj, 'session', None)
    if session is not None and session.__class__.__name__ == 'Session':
        return session_scope(session)
    return None


def scope_from_data(data):
    if not hasattr(data, 'get'):
        return None

    def pick(key, model):
        number = parse_id(data.get(key))
        return model.objects.filter(pk=number).first() if number is not None else None

    session = pick('session', Session)
    if session is not None:
        return session_scope(session)
    if data.get('content_type') and data.get('object_id'):
        ct_id = parse_id(data.get('content_type'))
        content_type = ContentType.objects.filter(pk=ct_id).first() if ct_id is not None else None
        model = content_type.model if content_type else None
        if model == 'session':
            session = pick('object_id', Session)
            return session_scope(session) if session else None
        if model == 'event':
            event = pick('object_id', Event)
            return (event.pk, None) if event else None
    phase = pick('phase', EventGroupPageGroup)
    if phase is not None:
        return phase.event_group.event_id, phase.event_group_id
    group = pick('event_group', EventGroup) or pick('event_group_id', EventGroup) or pick('group', EventGroup)
    if group is not None:
        return group.event_id, group.pk
    role = pick('role', EventRole)
    if role is not None:
        return role.event_id, None
    event = pick('event', Event)
    if event is not None:
        return event.pk, None
    return None


def grants_for(user, area, level):
    return [grant for grant in study_grants(user) if LEVEL_RANK[grant_level(grant, area)] >= LEVEL_RANK[level]]


def grant_matches(grants, scope):
    if scope is None:
        return False
    event_id, group_id = scope
    return any(grant['event'] == event_id and (grant['group'] is None or grant['group'] == group_id) for grant in grants)


def level_in_scope(user, area, scope, everybody=False):
    perms = _cached_permissions(user)
    if perms['is_admin']:
        return 'delete'
    own_levels = perms['full_levels' if everybody and area in OWN_AREAS else 'role_levels']
    levels = [own_levels.get(area, 'none')]
    if area in STUDY_AREAS:
        levels += [grant_level(grant, area) for grant in study_grants(user) if grant_matches([grant], scope)]
    return highest(levels)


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
    return ({grant['event'] for grant in grants if grant['group'] is None},
            {grant['group'] for grant in grants if grant['group'] is not None})


def own_only(user, area, level='view'):
    if area not in OWN_AREAS:
        return False
    perms = _cached_permissions(user)
    if perms['is_admin']:
        return False
    top = LEVEL_RANK[perms['role_levels'].get(area, 'none')]
    full = LEVEL_RANK[perms['full_levels'].get(area, 'none')]
    return top >= LEVEL_RANK[level] > full


def grants_within(user, target):
    return all(can_in_scope(user, area, grant_level(grant, area), (grant['event'], grant['group']))
               for grant in study_grants(target) if not grant['practice'] for area in STUDY_AREAS)


def require_reach(actor, target):
    if is_admin(actor) or target.pk == actor.pk:
        return
    if is_admin(target):
        raise forbidden('PERMISSION_DENIED', 'Only administrators may change the account of an administrator.')
    if any(role_within(actor, role.permissions) for role in get_profile(target).roles.all()) or not grants_within(actor, target):
        raise forbidden('PERMISSION_DENIED', 'This account has rights you do not have yourself. Only somebody with at least '
                                              'these rights can change it.')


def _grant_q(user, area, level, event_path, group_path=None):
    query = Q(pk__in=[])
    for grant in grants_for(user, area, level):
        if grant['group'] is None or group_path is None:
            query |= Q(**{event_path: grant['event']})
        else:
            query |= Q(**{group_path: grant['group']})
    return query


def practice_filter(queryset, user, field='is_practice', owner='created_by'):
    if is_admin(user):
        return queryset
    return queryset.filter(Q(**{field: False}) | Q(**{owner: user}))


def only_own_studies(user, area):
    return area in _cached_permissions(user)['own_studies']


def is_limited(user, area, level='view'):
    return only_own_studies(user, area) or own_only(user, area, level)


def visible_studies(queryset, user, path='pk'):
    if not only_own_studies(user, 'studies'):
        return queryset
    return queryset.filter(**{f'{path}__in': {grant['event'] for grant in study_grants(user)}})


def visible_sessions(queryset, user, level='view', prefix=''):
    if not is_limited(user, 'sessions', level):
        return queryset
    query = _grant_q(user, 'sessions', level, f'{prefix}phase__event_group__event_id', f'{prefix}phase__event_group_id')
    if not only_own_studies(user, 'sessions'):
        query |= Q(**{f'{prefix}created_by': user})
    return queryset.filter(query)


def _with_subjects_q(user, level, event_path, group_path):
    return _grant_q(user, 'studies.subjects', level, event_path, group_path) | \
        _grant_q(user, 'sessions', level, event_path, group_path)


def visible_assignments(queryset, user, level='view'):
    if not only_own_studies(user, 'subjects'):
        return queryset
    return queryset.filter(_with_subjects_q(user, level, 'event_id', 'group_id'))


def visible_subjects(queryset, user, level='view', prefix=''):
    if not is_limited(user, 'subjects', level):
        return queryset
    assigned = EventSubjectAssignment.objects.filter(_with_subjects_q(user, level, 'event_id', 'group_id'))
    measured = Session.objects.filter(_with_subjects_q(user, level, 'phase__event_group__event_id', 'phase__event_group_id'))
    created = Q(**{f'{prefix}created_by': user})
    if only_own_studies(user, 'subjects'):
        created &= ~Q(**{f'{prefix}pk__in': EventSubjectAssignment.objects.values('subject')})
    return queryset.filter(created | Q(**{f'{prefix}pk__in': assigned.values('subject')})
                           | Q(**{f'{prefix}pk__in': measured.values('subject')}))


def visible_forms(queryset, user, level='view'):
    in_sessions, in_studies = is_limited(user, 'sessions', level), only_own_studies(user, 'studies')
    owners = (
        (in_sessions, visible_sessions(Session.objects.all(), user, level)),
        (in_sessions, visible_sessions(DeviceInstance.objects.all(), user, level, prefix='session__')),
        (is_limited(user, 'subjects', level), visible_subjects(SubjectProfile.objects.all(), user, level)),
        (in_studies, visible_studies(Event.objects.all(), user)),
        (in_studies, visible_studies(EventGroupPageGroupDevice.objects.all(), user, 'phase__event_group__event')),
    )
    for limited, rows in owners:
        if limited:
            kind = ContentType.objects.get_for_model(rows.model)
            queryset = queryset.exclude(Q(content_type=kind) & ~Q(object_id__in=rows.values('pk')))
    return queryset


def in_visible_study(user, row):
    scope = scope_of(row) if only_own_studies(user, 'studies') else None
    return scope is None or any(grant['event'] == scope[0] for grant in study_grants(user))


def require_own_row(user, row, level):
    if not own_row_allowed(user, row, level):
        raise forbidden('PERMISSION_DENIED', 'Only your own entries.')


def require_form_right(user, form, level):
    if not can_in_scope(user, target_area_of(form), level, scope_of(form)):
        raise forbidden('PERMISSION_DENIED', 'You may not change forms of this table.')


def may_edit_session(user, session):
    return can_in_scope(user, 'sessions', 'edit', session_scope(session)) and own_row_allowed(user, session, 'edit')


def check_written(request, instance):
    user = request.user
    level = 'edit'
    granted = getattr(request, '_granted', None)
    if granted is not None:
        areas, level = granted
        scope = scope_of(instance)
        if not any(grant_matches(grants_for(user, area, level), scope) for area in areas):
            raise forbidden('PERMISSION_DENIED', f'Missing right: {areas[0]} ({level}) in this study.')
    if isinstance(instance, MetaDataGroupInstance):
        require_form_right(user, instance, level)
    require_own_row(user, instance, level)


def own_row_allowed(user, obj, level):
    name = obj.__class__.__name__
    if name == 'SubjectProfile':
        return not is_limited(user, 'subjects', level) or \
            visible_subjects(SubjectProfile.objects.filter(pk=obj.pk), user, level).exists()
    if name == 'SubjectProfileInfo':
        return own_row_allowed(user, obj.subject, level)
    if name == 'MetaDataGroupInstance':
        return obj.pk is None or visible_forms(MetaDataGroupInstance.objects.filter(pk=obj.pk), user, level).exists()
    session = obj if name == 'Session' else getattr(obj, 'session', None)
    if session is None or session.__class__.__name__ != 'Session':
        return True
    if not is_limited(user, 'sessions', level):
        return True
    if session.created_by_id == getattr(user, 'id', None) and not only_own_studies(user, 'sessions'):
        return True
    return grant_matches(grants_for(user, 'sessions', level), session_scope(session))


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
            raise forbidden('PERMISSION_DENIED', f'Missing right: {area} (edit) in this study.')


def forbidden(code, message):
    exc = PermissionDenied(message)
    exc.error_code = code
    return exc


def kiosk_active():
    return forbidden('KIOSK_ACTIVE', ONLY_THE_RUNNER)


def hidden_form_tables(user):
    return {model for model, area in PRIVATE_FORM_TABLES.items() if not user_can(user, area, 'view')}


def target_area_of(instance):
    content_type = getattr(instance, 'content_type', None)
    return MODEL_AREAS.get(content_type.model, 'metadata') if content_type is not None else 'metadata'
