import sys

from django.conf import settings
from django.db import InterfaceError, OperationalError
from django.http import JsonResponse
from django.views.defaults import server_error

from eeg_api.server_messages import translate

UNREACHABLE = {'error_code': 'DATABASE_UNREACHABLE',
               'detail':
                   'The database server does not answer. Check that it is switched on and in the same network, then try again.'}


def server_lost(exc):
    return bool(settings.EEG_SERVER) and isinstance(exc, (OperationalError, InterfaceError))


def handler500(request):
    if server_lost(sys.exc_info()[1]):
        return JsonResponse(translate(dict(UNREACHABLE)), status=503)
    return server_error(request)
