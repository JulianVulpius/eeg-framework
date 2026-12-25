from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.network import is_this_computer
from eeg_api.parsers import BodyParser
from eeg_api.permissions import forbidden, user_can
from eeg_api.services.accounts.accounts import display_name
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.system import server_link


def _problem(exc, http=status.HTTP_400_BAD_REQUEST):
    return Response({'error_code': 'SERVER', 'code': exc.code, 'params': exc.params, 'detail': str(exc)}, status=http)


def _data(request):
    return request.data if isinstance(request.data, dict) else {}


def _connection(data):
    given = data.get('connection')
    return server_link.with_known_password(given if isinstance(given, dict) else {})


class ServerBaseView(APIView):
    permission_area = 'server'
    parser_classes = [BodyParser]

    def check_change(self, request, level='edit'):
        if not user_can(request.user, 'server', level):
            raise forbidden('PERMISSION_DENIED', f'Missing right: server ({level}).')
        if not is_this_computer(request):
            raise forbidden('THIS_COMPUTER_ONLY', 'This can only be changed at the computer the EEG Framework runs on.')


class ServerView(ServerBaseView):

    def get(self, request):
        return Response({**server_link.overview(), 'this_computer': is_this_computer(request)})

    def post(self, request):
        data = _data(request)
        action, connection = data.get('action'), _connection(data)
        self.check_change(request, 'delete')
        try:
            result = server_link.order(action, connection,
                                       display_name(request.user), bool(data.get('with_data')))
        except server_link.ServerError as exc:
            return _problem(exc)
        log_action(request, 'server_ordered', label=f"Server: {action}",
                   details={'action': action, 'host': connection['host'], 'with_data': bool(data.get('with_data'))})
        return Response({**server_link.overview(), 'this_computer': True, 'test': result})

    def delete(self, request):
        self.check_change(request, 'delete')
        if server_link.cancel():
            log_action(request, 'server_order_cancelled', label='Server')
        return Response({**server_link.overview(), 'this_computer': True})


class ServerTestView(ServerBaseView):

    def post(self, request):
        self.check_change(request)
        try:
            return Response(server_link.test(server_link.with_known_password(_data(request))))
        except server_link.ServerError as exc:
            return _problem(exc)


class ServerPrepareView(ServerBaseView):

    def post(self, request):
        self.check_change(request, 'delete')
        data = _data(request)
        connection = _connection(data)
        try:
            done = server_link.prepare(connection, str(data.get('admin_user') or 'postgres').strip() or 'postgres',
                                       str(data.get('admin_password') or ''))
        except server_link.ServerError as exc:
            return _problem(exc)
        log_action(request, 'server_prepared', label=f"Server: {connection['host']}", details=done)
        return Response(done)
