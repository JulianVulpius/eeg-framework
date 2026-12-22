import re
from pathlib import Path

from django.conf import settings
from django.contrib import admin
from django.contrib.staticfiles.views import serve as staticfiles_serve
from django.http import FileResponse, Http404, HttpResponseForbidden, HttpResponseRedirect
from django.urls import path, include, re_path
from django.utils.csp import CSP
from django.utils._os import safe_join
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.static import serve

from eeg_api.services.participant_media import participant_may_see


ACTIVE_CONTENT = {'text/html', 'application/xhtml+xml', 'image/svg+xml', 'text/xml', 'application/xml'}
MEDIA_SANDBOX = {'sandbox': True, 'default-src': [CSP.NONE], 'img-src': [CSP.SELF, 'data:'],
                 'style-src': [CSP.UNSAFE_INLINE]}


@xframe_options_sameorigin
def protected_media(request, path):
    if not request.user.is_authenticated:
        return HttpResponseForbidden('Login required.')
    if not participant_may_see(request, path):
        return HttpResponseForbidden('Not part of your questionnaire.')
    response = serve(request, path, document_root=settings.MEDIA_ROOT)
    kind = response.get('Content-Type', '').split(';')[0].strip().lower()
    response._csp_config = MEDIA_SANDBOX if kind in ACTIVE_CONTENT else {}
    return response


def frontend(request, path=''):
    dist = Path(settings.FRONTEND_DIST)
    if path:
        try:
            candidate = Path(safe_join(dist, path))
        except Exception:
            raise Http404()
        if candidate.is_file():
            return serve(request, path, document_root=str(dist))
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
