import json
from urllib.parse import unquote

from django.conf import settings

from eeg_api.models import Recording, Session
from eeg_api.permissions import (
    apply_invitation,
    apply_view_as,
    effective_permissions,
    is_subject_only,
    must_set_up,
    own_row_allowed,
    signed_in_by_sso,
    user_can,
)
from eeg_api.services.session_blueprint import generate_blueprint
from eeg_api.services.trash import TRASH_DIR_NAME


def _sessions(request):
    invitation = apply_invitation(request)
    if invitation is not None:
        return [invitation.session]
    return Session.objects.filter(subject__user=request.user, subject_entry=True)


def _shown_in(sessions, path, scope):
    wanted = unquote(f'{settings.MEDIA_URL}{path}')
    return any(wanted in unquote(json.dumps(generate_blueprint(session, scope), ensure_ascii=False, default=str))
               for session in sessions)


def _team_may_see(user, path):
    folder = path.split('/', 1)[0]
    if folder == TRASH_DIR_NAME:
        return False
    if folder == 'recordings':
        recording = Recording.objects.filter(file=path).select_related('session__phase__event_group').first()
        return user_can(user, 'sessions', 'view') and (recording is None or own_row_allowed(user, recording, 'view'))
    perms = effective_permissions(user)
    return perms['is_admin'] or bool(perms['readable'])


def may_open(request, path):
    user = request.user
    apply_view_as(request)
    profile = getattr(user, 'profile', None)
    if profile is not None and profile.technical:
        return _shown_in(_sessions(request), path, 'SUBJECT')
    if profile is not None and profile.must_change_password and not signed_in_by_sso(request):
        return False
    if must_set_up(profile, request.session):
        return False
    kiosk = request.session.get('kiosk_session')
    if kiosk:
        return _shown_in(Session.objects.filter(pk=kiosk), path, 'ALL')
    if is_subject_only(user):
        return _shown_in(_sessions(request), path, 'SUBJECT')
    return _team_may_see(user, path)
