from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.models import DeviceInstance, Session
from eeg_api.query_params import body_id, parse_id
from eeg_api.serializers.recordings import RecordingSerializer
from eeg_api.services.lsl_import import LslImportError, import_file, incoming_dir, list_incoming


def _error(exc: LslImportError):
    return Response({'error_code': exc.code, 'detail': exc.message}, status=exc.status)


class LslIncomingView(APIView):
    permission_area = 'biosignals'

    def get(self, request):
        folder = incoming_dir()
        return Response({'folder': str(folder), 'exists': folder.is_dir(), 'files': list_incoming()})


class LslImportView(APIView):
    permission_area = 'sessions'
    study_scope_from_data = True

    def post(self, request):
        from eeg_api.permissions import _forbidden, require_visible_session, user_can
        if not user_can(request.user, 'biosignals', 'edit'):
            raise _forbidden('PERMISSION_DENIED', 'Missing right: biosignals (edit).')
        session_id = parse_id(request.data.get('session'))
        session = Session.objects.select_related('subject').filter(pk=session_id).first() if session_id else None
        if session is None:
            return Response({'session': ['Choose a session.']}, status=status.HTTP_400_BAD_REQUEST)
        require_visible_session(request.user, session, 'edit')
        device = None
        device_id = body_id(request.data, 'device_instance')
        if device_id is not None:
            device = DeviceInstance.objects.filter(pk=device_id).first()
        try:
            recording, info = import_file(session, request.data.get('file'),
                                          description=str(request.data.get('description') or '')[:2000],
                                          device_instance=device)
        except LslImportError as exc:
            return _error(exc)
        data = RecordingSerializer(recording, context={'request': request}).data
        return Response({'recording': data, **info}, status=status.HTTP_201_CREATED)
