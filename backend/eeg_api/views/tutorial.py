import re

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.permissions import is_subject_only, user_can
from eeg_api.services import learning
from eeg_api.services.accounts import get_profile
from eeg_api.services.audit_log import log_action
from eeg_api.services.practice import PracticeError, create_practice, delete_practice, practice_info

TOUR_ID = re.compile(r'^[a-z0-9_.-]{1,40}$')
MAX_DONE = 60


def public_state(profile):
    state = profile.tutorial or {}
    return {'done': [tour for tour in state.get('done') or [] if isinstance(tour, str)][:MAX_DONE],
            'dismissed': bool(state.get('dismissed')), 'welcome_seen': bool(state.get('welcome_seen')),
            'help_hint_seen': bool(state.get('help_hint_seen'))}


class TutorialView(APIView):
    tutorial_endpoint = True

    def get(self, request):
        profile = get_profile(request.user)
        return Response({'tutorial': public_state(profile), 'practice': practice_info(profile)})

    def patch(self, request):
        profile = get_profile(request.user)
        state = dict(profile.tutorial or {})
        data = request.data if hasattr(request.data, 'get') else {}
        done = [] if str(data.get('reset', '')).lower() in ('1', 'true') else list(state.get('done') or [])
        new = data.get('done', [])
        if not isinstance(new, list) or any(not isinstance(tour, str) or not TOUR_ID.match(tour) for tour in new):
            return Response({'done': ['Expected a list of tour ids.']}, status=status.HTTP_400_BAD_REQUEST)
        for tour_id in new:
            if tour_id not in done:
                done.append(tour_id)
        state['done'] = done[-MAX_DONE:]
        for key in ('dismissed', 'welcome_seen', 'help_hint_seen'):
            if key in data:
                state[key] = str(data.get(key)).lower() in ('1', 'true')
        profile.tutorial = state
        profile.save(update_fields=['tutorial'])
        return Response({'tutorial': public_state(profile), 'practice': practice_info(profile)})


class PracticeView(APIView):
    tutorial_endpoint = True

    def _check(self, request):
        if is_subject_only(request.user):
            return Response({'error_code': 'SUBJECT_ACCOUNT', 'detail': 'Subject accounts have no practice study.'},
                            status=status.HTTP_403_FORBIDDEN)
        if not user_can(request.user, 'studies', 'view'):
            return Response({'error_code': 'PERMISSION_DENIED', 'detail': 'Missing right: studies (view).'},
                            status=status.HTTP_403_FORBIDDEN)
        return None

    def post(self, request):
        refused = self._check(request)
        if refused:
            return refused
        profile = get_profile(request.user)
        existed = practice_info(profile) is not None
        try:
            info = create_practice(request.user, profile)
        except PracticeError as exc:
            return Response({'error_code': exc.code, 'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if not existed:
            log_action(request, 'create', label=info['event']['name'], target_type='Practice study')
        return Response({'tutorial': public_state(profile), 'practice': info},
                        status=status.HTTP_200_OK if existed else status.HTTP_201_CREATED)

    def delete(self, request):
        profile = get_profile(request.user)
        info = practice_info(profile)
        kept = delete_practice(profile)
        if info is not None:
            log_action(request, 'delete', label=info['event']['name'], target_type='Practice study')
        return Response({'tutorial': public_state(profile), 'practice': None, 'kept': kept})


class LearningView(APIView):
    tutorial_endpoint = True

    def get(self, request):
        return Response(learning.preview(request.user))

    def delete(self, request):
        before = learning.preview(request.user)
        deleted, kept = learning.remove(request.user)
        if deleted:
            log_action(request, 'delete', label='Lernpfad', target_type='Learning path',
                       details={'counts': before['counts'], 'kept': kept[:20]})
        return Response({'deleted': deleted, 'kept': kept, **learning.preview(request.user)})
