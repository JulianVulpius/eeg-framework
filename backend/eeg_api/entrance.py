from django.db.models import prefetch_related_objects
from django.http import JsonResponse

from eeg_api import network
from eeg_api.models import Role
from eeg_api.permissions import ONLY_THE_RUNNER, active_roles, is_subject_only
from eeg_api.server_messages import translate
from eeg_api.services.accounts import two_factor

GUARDED = ('/api/', '/media/', '/django-admin/')
OPEN = ('/api/auth/state/', '/api/auth/login/', '/api/auth/login/code/', '/api/auth/logout/', '/api/auth/join/',
        '/api/auth/enrol/', '/api/auth/enrol/status/', '/api/auth/sso/')
MESSAGES = {
    'PARTICIPANTS_ONLY': 'This address is only for participants. The study team uses the other address.',
    'PLACE_NOT_ALLOWED': 'Your role may only log in from the lab.',
    'TWO_FACTOR_SETUP_REQUIRED': 'Please set up the second factor first.',
    'KIOSK_ACTIVE': ONLY_THE_RUNNER,
}


def _profile(user):
    profile = getattr(user, 'profile', None)
    if profile is not None and 'roles' not in getattr(profile, '_prefetched_objects_cache', {}):
        prefetch_related_objects([profile], 'roles')
    return profile


def is_participant(user, profile=None):
    profile = profile if profile is not None else _profile(user)
    return bool(profile and profile.technical) or is_subject_only(user)


def place_problem(request, user):
    profile = _profile(user)
    place = network.place_of(request)
    if place == network.ENTRANCE:
        return None if is_participant(user, profile) else 'PARTICIPANTS_ONLY'
    wanted = {role.login_place for role in active_roles(profile)}
    if Role.LoginPlace.COMPUTER in wanted and place != network.COMPUTER:
        return 'PLACE_NOT_ALLOWED'
    if Role.LoginPlace.LAB in wanted and place not in (network.COMPUTER, network.LAB):
        return 'PLACE_NOT_ALLOWED'
    return None


class SecureCookieMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.is_secure():
            for cookie in response.cookies.values():
                cookie['secure'] = True
        return response


class NoStoreMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.path.startswith('/api/'):
            response.setdefault('Cache-Control', 'no-store')
        return response


class AccessMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if '%00' in request.META.get('QUERY_STRING', ''):
            request.META['QUERY_STRING'] = request.META['QUERY_STRING'].replace('%00', '')
        code = self.problem(request)
        if code is not None:
            return JsonResponse(translate({'error_code': code, 'detail': MESSAGES[code]}), status=403)
        return self.get_response(request)

    def problem(self, request):
        path = request.path
        if not path.startswith(GUARDED):
            return None
        django_admin = path.startswith('/django-admin/')
        if django_admin and network.at_entrance(request):
            return 'PARTICIPANTS_ONLY'
        if path in OPEN:
            return None
        user = getattr(request, 'user', None)
        if user is None or not user.is_authenticated:
            return None
        code = place_problem(request, user)
        if code is None and django_admin:
            if request.session.get('kiosk_session'):
                return 'KIOSK_ACTIVE'
            if two_factor.must_set_up(_profile(user), request.session):
                return 'TWO_FACTOR_SETUP_REQUIRED'
        return code
