import re
from pathlib import Path

from django.conf import settings
from django.contrib import admin
from django.contrib.staticfiles.views import serve as staticfiles_serve
from django.http import FileResponse, Http404, HttpResponseForbidden, HttpResponseRedirect
from django.urls import include, path, re_path
from django.utils._os import safe_join
from django.utils.csp import CSP
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.static import serve

from eeg_api.byte_ranges import wanted_part
from eeg_api.services.participants.participant_media import may_open

ACTIVE_CONTENT = {'text/html', 'text/xml', 'application/xml'}
MEDIA_SANDBOX = {'sandbox': True, 'default-src': [CSP.NONE], 'img-src': [CSP.SELF, 'data:'],
                 'style-src': [CSP.UNSAFE_INLINE]}
ADDON_RUNNER = 'addon-runner.html'
ADDON_RUNNER_CSP = {'sandbox': 'allow-scripts', 'default-src': [CSP.NONE],
                    'script-src': [CSP.UNSAFE_INLINE, CSP.UNSAFE_EVAL, 'blob:'], 'worker-src': ['blob:'],
                    'connect-src': [CSP.NONE], 'form-action': [CSP.NONE], 'base-uri': [CSP.NONE],
                    'frame-ancestors': [CSP.SELF]}


@xframe_options_sameorigin
def protected_media(request, path):
    if not request.user.is_authenticated:
        return HttpResponseForbidden('Login required.')
    if not may_open(request, path):
        return HttpResponseForbidden('This file is not open to you here.')
    response = wanted_part(request, serve(request, path, document_root=settings.MEDIA_ROOT))
    kind = response.get('Content-Type', '').split(';')[0].strip().lower()
    response['Cache-Control'] = 'private'
    response._csp_config = MEDIA_SANDBOX if kind in ACTIVE_CONTENT or kind.endswith('+xml') else {}
    return response


def frontend(request, path=''):
    dist = Path(settings.FRONTEND_DIST)
    if path:
        try:
            candidate = Path(safe_join(dist, path))
        except Exception:
            raise Http404()
        if candidate.is_file():
            response = serve(request, path, document_root=str(dist))
            if path == ADDON_RUNNER:
                response._csp_config = ADDON_RUNNER_CSP
                response['X-Frame-Options'] = 'SAMEORIGIN'
                response['Cache-Control'] = 'no-cache'
            return response
    index = dist / 'index.html'
    if not index.is_file():
        raise Http404('The frontend is not built yet: cd frontend && npm run build')
    response = FileResponse(open(index, 'rb'), content_type='text/html; charset=utf-8')
    response['Cache-Control'] = 'no-cache'
    return response


DJANGO_ADMIN_PREFIX = 'django-admin/'

SERVER_PREFIXES = ('api/', 'media/', 'static/', DJANGO_ADMIN_PREFIX)


def app_login(request):
    return HttpResponseRedirect(f'{settings.EEG_APP_URL}/login')


base_urlpatterns = [
    path(DJANGO_ADMIN_PREFIX + 'login/', app_login),
    path(DJANGO_ADMIN_PREFIX, admin.site.urls),
    path('api/', include('eeg_api.urls')),
    re_path(r'^media/(?P<path>.*)$', protected_media),
]


def frontend_patterns():
    others = '|'.join(re.escape(prefix) for prefix in SERVER_PREFIXES)
    return [
        re_path(r'^static/(?P<path>.*)$', staticfiles_serve, {'insecure': True}),
        re_path(rf'^(?!{others})(?P<path>.*)$', frontend),
    ]


handler500 = 'eeg_api.server_errors.handler500'

urlpatterns = base_urlpatterns + (frontend_patterns() if settings.EEG_SERVE else [])
