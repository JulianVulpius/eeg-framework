import shutil

from django.http import FileResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.parsers import BodyParser
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.system import support


def _problem(exc, http=status.HTTP_409_CONFLICT):
    if exc.code == 'UNKNOWN_ACTION':
        http = status.HTTP_400_BAD_REQUEST
    return Response({'error_code': exc.code, 'detail': str(exc)}, status=http)


class _Cleanup:

    def __init__(self, handle, folder):
        self.handle, self.folder = handle, folder

    def __getattr__(self, name):
        return getattr(self.handle, name)

    def close(self):
        try:
            self.handle.close()
        finally:
            shutil.rmtree(self.folder, ignore_errors=True)


class HelpPackageView(APIView):
    permission_area = 'settings'

    def get(self, request):
        try:
            path = support.build_help_package()
        except support.SupportError as exc:
            return _problem(exc, status.HTTP_503_SERVICE_UNAVAILABLE)
        except OSError as exc:
            return Response({'error_code': 'HELP_PACKAGE_FAILED', 'detail': str(exc)},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        log_action(request, 'help_package_downloaded', label=f'Hilfepaket: {path.name}',
                   details={'size': path.stat().st_size})
        handle = _Cleanup(open(path, 'rb'), path.parent)
        return FileResponse(handle, as_attachment=True, filename=path.name, content_type='application/zip')


class DemoDataView(APIView):
    permission_area = 'settings'
    parser_classes = [BodyParser]

    def get(self, request):
        return Response(support.demo_state())

    def post(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        action = data.get('action')
        if not isinstance(action, str):
            action = ''
        try:
            said = support.demo_action(action)
        except support.SupportError as exc:
            return _problem(exc)
        state = support.demo_state()
        log_action(request, 'demo_data', label=f"Beispielstudie: {action}", details={'action': action})
        return Response({**state, 'message': said})
