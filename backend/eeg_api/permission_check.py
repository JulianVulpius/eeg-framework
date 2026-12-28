from django.contrib.contenttypes.models import ContentType
from rest_framework import permissions
from rest_framework.exceptions import NotAuthenticated

from eeg_api.audit import set_current_user
from eeg_api.models import DeviceInstance, EventGroupPageGroupDevice, MetaDataGroupInstance, Session
from eeg_api.permissions import (
    MODEL_AREAS, STUDY_AREAS, TAB_AREAS, apply_invitation, apply_view_as, forbidden, forced_scope, grant_matches, grants_for,
    is_admin, is_subject_only, kiosk_active, kiosk_session_id, only_own_studies, require_form_right, require_own_row,
    scope_from_data, scope_of, signed_in_by_sso, subject_profile_of, target_area_of, user_can,
)
from eeg_api.query_params import parse_id
from eeg_api.services.accounts import two_factor
from eeg_api.services.sessions.snapshots import places_in, snapshot_form_components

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
    'biosignal-streams': {'area': 'biosignals', 'also_edit': ['sessions'], 'in_study': True},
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
    'subjects': {'area': 'subjects', 'create_also': ['sessions'], 'create_in_own_studies': ['studies.subjects']},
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
EDIT_ACTIONS = {'invitation', 'discard', 'reassign'}

KIOSK_READ_BASENAMES = {
    'sessions', 'metadata-groups', 'metadata-instances', 'generic-category', 'device-instances',
    'event-device-pool', 'phase-device-configs', 'device-models', 'content-types', 'recordings',
}
KIOSK_WRITE_BASENAMES = {'sessions', 'device-instances', 'recordings'}
KIOSK_SESSION_READS = {'blueprint', 'saved_metadata'}
KIOSK_SESSION_WRITES = {'save_metadata', 'confirm_document', 'addon_events', 'finish'}

SUBJECT_SESSION_ACTIONS = {'blueprint', 'saved_metadata', 'save_metadata', 'confirm_document', 'finish'}
OF_ONE_SESSION = {'sessions', 'device-instances', 'recordings', 'metadata-instances'}


def required_level(request, view):
    action = getattr(view, 'action', None)
    if action in EDIT_ACTIONS:
        return 'edit'
    if request.method in permissions.SAFE_METHODS or action in READ_ACTIONS:
        return 'view'
    return getattr(view, 'delete_level', 'delete') if request.method == 'DELETE' else 'edit'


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

        profile, kiosk_session = getattr(user, 'profile', None), kiosk_session_id(request)
        if profile is not None and profile.technical:
            return self._invited_allowed(request, view)
        if getattr(view, 'auth_endpoint', False):
            if kiosk_session and not getattr(view, 'kiosk_endpoint', False):
                raise kiosk_active()
            return True
        self._require_finished_account(request, profile)
        if kiosk_session:
            return self._kiosk_allowed(request, view, kiosk_session)
        if getattr(view, 'tutorial_endpoint', False):
            return True
        if getattr(view, 'subject_endpoint', False):
            if subject_profile_of(user) is None:
                raise forbidden('PERMISSION_DENIED', 'Only for accounts linked to a subject.')
            return True
        if is_subject_only(user):
            return self._subject_allowed(request, view)
        return self._team_allowed(request, view)

    @staticmethod
    def _require_finished_account(request, profile):
        if profile is not None and profile.must_change_password and not signed_in_by_sso(request):
            raise forbidden('PASSWORD_CHANGE_REQUIRED', 'Please change your start password first.')
        if two_factor.must_set_up(profile, getattr(request, 'session', None)):
            raise forbidden('TWO_FACTOR_SETUP_REQUIRED', 'Please set up the second factor first.')

    def has_object_permission(self, request, view, obj):
        user, basename, level = request.user, getattr(view, 'basename', None), required_level(request, view)
        kiosk_session = kiosk_session_id(request)
        if kiosk_session and basename in OF_ONE_SESSION and _session_id_of(obj, basename, kiosk_session) != kiosk_session:
            raise forbidden('KIOSK_ACTIVE', 'Subject mode: only the current session is available.')
        if kiosk_session and basename == 'metadata-instances' and _is_on_closed_page(obj, forced_scope(request)):
            raise kiosk_active()
        areas, needed = getattr(request, '_study_check', None) or ((), level)
        if areas and not any(grant_matches(grants_for(user, area, needed), scope_of(obj)) for area in areas):
            raise forbidden('PERMISSION_DENIED', f'Missing right: {areas[0]} ({needed}) in this study.'
                            if len(areas) == 1 else 'Missing right to change this study.')
        require_own_row(user, obj, level)
        if basename == 'metadata-instances' and level != 'view':
            require_form_right(user, obj, level)
        return True

    def _team_allowed(self, request, view):
        user, level = request.user, required_level(request, view)
        if getattr(view, 'own_work_endpoint', False):
            needed = 'view' if level == 'view' else 'edit'
            if user_can(user, view.permission_area, needed):
                return True
            raise forbidden('PERMISSION_DENIED', f'Missing right: {view.permission_area} ({needed}).')
        areas = getattr(view, 'permission_any_areas', None)
        if areas:
            if any(user_can(user, area, 'view') for area in areas):
                return True
            raise forbidden('PERMISSION_DENIED', f"Missing right: one of {', '.join(areas)} (view).")
        return self._area_allowed(request, view, level)

    def _area_allowed(self, request, view, level):
        area = getattr(view, 'permission_area', None)
        rule = {'area': area} if area is not None else BASENAME_AREAS.get(getattr(view, 'basename', None))
        if rule is None:
            if is_admin(request.user):
                return True
            raise forbidden('PERMISSION_DENIED', 'This part of the API is only open to administrators.')
        area = rule['area']
        if level != 'view' and rule.get('by_target'):
            area = _target_area_of_view(view) or _target_area_from_request(request) or area
        if user_can(request.user, area, level) or level == 'view' and rule.get('public_read'):
            return True
        if level != 'view':
            for allowed in (self._study_allowed, self._other_area_allowed, self._part_allowed, self._creating_allowed):
                if allowed(request, view, area, level, rule):
                    return True
        raise forbidden('PERMISSION_DENIED', f'Missing right: {area} ({level}).')

    @staticmethod
    def _study_allowed(request, view, area, level, rule):
        grants = grants_for(request.user, area, level) if area in STUDY_AREAS else []
        if not grants:
            return False
        if getattr(view, 'study_scope_per_row', False):
            return True
        if getattr(view, 'study_scope_from_data', False):
            return grant_matches(grants, scope_from_data(request.data))
        request._granted = ([area], level)
        if (getattr(view, 'kwargs', None) or {}).get('pk') is not None:
            request._study_check = ([area], level)
            return True
        if request.method == 'POST' and getattr(view, 'action', None) in ('create', 'save_manual_instance'):
            return grant_matches(grants, scope_from_data(request.data))
        return False

    @staticmethod
    def _other_area_allowed(request, view, area, level, rule):
        others = rule.get('also_edit', [])
        if any(user_can(request.user, other, level) for other in others):
            return True
        granted = [other for other in others if grants_for(request.user, other, level)]
        if granted and rule.get('in_study'):
            request._study_check = request._granted = (granted, level)
        return bool(granted)

    @staticmethod
    def _part_allowed(request, view, area, level, rule):
        parts = rule.get('edit_any')
        if not parts or level != 'edit' or request.method not in ('PUT', 'PATCH'):
            return False
        if any(user_can(request.user, part, 'edit') for part in parts):
            return True
        if any(grants_for(request.user, part, 'edit') for part in parts):
            request._study_check = request._granted = (list(parts), 'edit')
            return True
        return False

    @staticmethod
    def _creating_allowed(request, view, area, level, rule):
        if level != 'edit' or request.method != 'POST' or getattr(view, 'action', None) != 'create':
            return False
        for other in rule.get('create_also', []):
            if user_can(request.user, other, 'edit'):
                return True
            grants = grants_for(request.user, other, 'edit')
            if grants and rule['area'] == 'subjects':
                return True
            if grant_matches(grants, scope_from_data(request.data)):
                request._granted = ([other], 'edit')
                return True
        return only_own_studies(request.user, area) and \
            any(grants_for(request.user, part, 'edit') for part in rule.get('create_in_own_studies', []))

    @staticmethod
    def _invited_allowed(request, view):
        invitation = apply_invitation(request)
        if invitation is None:
            raise forbidden('INVITATION_ENDED',
                            'This invitation has expired. Please ask the study team for a new one.')
        basename = getattr(view, 'basename', None)
        if getattr(view, 'invited_endpoint', False):
            allowed = request.method in getattr(view, 'invited_methods', ('GET', 'POST'))
        else:
            is_own = basename == 'sessions' and _pk(view) == str(invitation.session_id)
            allowed = is_own and view.action in SUBJECT_SESSION_ACTIONS or _is_form_of_own_page(view, [invitation.session])
        if not allowed:
            raise forbidden('SUBJECT_ACCOUNT', 'An invitation only opens the questionnaire it belongs to.')
        return True

    @staticmethod
    def _subject_allowed(request, view):
        basename, session_id = getattr(view, 'basename', None), parse_id(_pk(view))
        own = Session.objects.filter(subject__user=request.user, subject_entry=True)
        if basename == 'sessions' and view.action in SUBJECT_SESSION_ACTIONS and session_id is not None \
                and own.filter(pk=session_id).exists():
            return True
        if _is_form_of_own_page(view, own):
            return True
        raise forbidden('SUBJECT_ACCOUNT', 'Subject accounts may only use "My data".')

    def _kiosk_allowed(self, request, view, session_id):
        basename, level = getattr(view, 'basename', None), required_level(request, view)
        if level == 'view' and basename in KIOSK_READ_BASENAMES:
            self._require_kiosk_read(request, view, session_id)
            return True
        if level == 'edit' and basename in KIOSK_WRITE_BASENAMES and self._kiosk_write_allowed(request, view, session_id):
            return True
        raise kiosk_active()

    @staticmethod
    def _require_kiosk_read(request, view, session_id):
        if view.basename == 'sessions' and _pk(view) is None:
            raise forbidden('KIOSK_ACTIVE', 'Subject mode: session lists are not available.')
        asks_for_this = str(request.query_params.get('session')) == str(session_id)
        allowed = {
            'sessions': _pk(view) == str(session_id) and view.action in KIOSK_SESSION_READS,
            'metadata-instances': view.action == 'retrieve',
            'device-instances': _pk(view) is not None or asks_for_this,
            'recordings': view.action == 'list' and asks_for_this,
        }
        if not allowed.get(view.basename, True):
            raise forbidden('KIOSK_ACTIVE', 'Subject mode: only the current session is available.')

    @staticmethod
    def _kiosk_write_allowed(request, view, session_id):
        if view.basename == 'sessions':
            return _pk(view) == str(session_id) and view.action in KIOSK_SESSION_WRITES
        if 'session' in request.data:
            return str(request.data['session']) == str(session_id)
        return view.action != 'create'


def _pk(view):
    pk = view.kwargs.get('pk')
    return None if pk is None else str(pk)


def _session_id_of(obj, basename, kiosk_session):
    if basename == 'sessions':
        return obj.pk
    if basename == 'metadata-instances':
        return kiosk_session if _form_of_session(obj, kiosk_session) else None
    return getattr(obj, 'session_id', None)


def _target_area_from_request(request):
    ct_id = parse_id(request.data.get('content_type')) if hasattr(request.data, 'get') else None
    content_type = ContentType.objects.filter(pk=ct_id).first() if ct_id is not None else None
    if content_type is None:
        return None
    return MODEL_AREAS.get(content_type.model, 'metadata')


def _target_area_of_view(view):
    pk = parse_id((getattr(view, 'kwargs', None) or {}).get('pk'))
    if pk is None:
        return None
    instance = MetaDataGroupInstance.objects.filter(pk=pk).select_related('content_type').first()
    return target_area_of(instance) if instance is not None else None


def _form_of_session(form, session_id):
    kind = form.content_type.model if form.content_type_id else ''
    if kind == 'session':
        return form.object_id == session_id
    if kind == 'deviceinstance':
        return DeviceInstance.objects.filter(pk=form.object_id, session_id=session_id).exists()
    if kind == 'eventgrouppagegroupdevice':
        return EventGroupPageGroupDevice.objects.filter(
            pk=form.object_id, phase__in=Session.objects.filter(pk=session_id).values('phase')).exists()
    return False


def _is_form_of_own_page(view, sessions):
    if getattr(view, 'basename', None) != 'metadata-groups' or view.action != 'retrieve':
        return False
    wanted = parse_id(_pk(view))
    return any(entry['form'].get('group_id') == wanted and place in places_in(session.snapshot, 'SUBJECT')
               for session in sessions for place, entry in snapshot_form_components(session.snapshot).items())


def _is_on_closed_page(form, scope):
    if scope is None or form.content_type.model != 'session':
        return False
    return (form.component_id, form.repeat) not in places_in(form.parent_entity.snapshot, scope)
