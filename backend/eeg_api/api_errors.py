from django.core.exceptions import RequestDataTooBig
from django.db.models import ProtectedError, RestrictedError
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import NotAuthenticated, NotFound, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import exception_handler

from eeg_api.server_errors import UNREACHABLE, server_lost


def answer_for(exc, context):
    if server_lost(exc):
        return Response(dict(UNREACHABLE), status=status.HTTP_503_SERVICE_UNAVAILABLE)
    if isinstance(exc, RequestDataTooBig):
        return Response({'detail': 'The request is too large.'}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
    if isinstance(exc, (ProtectedError, RestrictedError)):
        return _locked(exc)
    if isinstance(exc, Http404):
        exc = NotFound('This entry was not found. It may have been deleted in the meantime.')
    response = exception_handler(exc, context)
    if isinstance(exc, NotAuthenticated):
        return Response({'error_code': 'NOT_AUTHENTICATED', 'detail': str(exc.detail)}, status=status.HTTP_401_UNAUTHORIZED)
    if isinstance(exc, PermissionDenied) and response is not None:
        response.data = {'error_code': getattr(exc, 'error_code', 'PERMISSION_DENIED'), 'detail': str(exc.detail)}
    return response


def _locked(exc):
    blocking = exc.protected_objects if isinstance(exc, ProtectedError) else exc.restricted_objects
    names = ', '.join(sorted({obj._meta.verbose_name.title() for obj in blocking}))
    return Response({'error_code': 'PROTECTED_ERROR', 'blocking_models': names, 'detail': f'Locked by: {names}'},
                    status=status.HTTP_400_BAD_REQUEST)
