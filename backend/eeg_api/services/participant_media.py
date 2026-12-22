import json
from urllib.parse import unquote

from django.conf import settings

from eeg_api.models import Session
from eeg_api.permissions import apply_invitation, is_subject_only
from eeg_api.services.session_service import generate_blueprint


def _sessions(request):
    invitation = apply_invitation(request)
    if invitation is not None:
        return [invitation.session]
    return Session.objects.filter(subject__user=request.user, subject_entry=True)


def participant_may_see(request, path):
    user = request.user
    profile = getattr(user, 'profile', None)
    technical = profile is not None and profile.technical
    if not technical and not is_subject_only(user):
        return True
    wanted = unquote(f'{settings.MEDIA_URL}{path}')
    for session in _sessions(request):
        if wanted in unquote(json.dumps(generate_blueprint(session, 'SUBJECT'), ensure_ascii=False, default=str)):
            return True
    return False
