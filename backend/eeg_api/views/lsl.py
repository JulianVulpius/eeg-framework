from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.models import DeviceInstance, Session
from eeg_api.parsers import BodyParser
from eeg_api.permissions import forbidden, require_visible_session, user_can
from eeg_api.query_params import body_id, parse_id
from eeg_api.serializers.recordings import RecordingSerializer
from eeg_api.services.signals.lsl_import import LslImportError, import_file, import_upload, incoming_dir, list_incoming
from eeg_api.services.signals.recording_match import RecordingMatcher, day_of

MAX_NAMES = 500


def _error(exc: LslImportError):
    return Response({'error_code': exc.code, 'detail': exc.message}, status=exc.status)


class LslIncomingView(APIView):
    permission_area = 'biosignals'

    def get(self, request):
        folder = incoming_dir()
        return Response({'folder': str(folder), 'exists': folder.is_dir(),
                         'files': list_incoming(matcher=RecordingMatcher(request.user))})


class LslMatchView(APIView):
    permission_area = 'sessions'
    study_scope_per_row = True

    def post(self, request):
        given = request.data.get('files')
        given = [entry for entry in given if isinstance(entry, dict)][:MAX_NAMES] if isinstance(given, list) else []
        matcher = RecordingMatcher(request.user)
        return Response({'subject': matcher.identifier_of(parse_id(request.data.get('session'))), 'files': [
            {'name': str(entry.get('name') or ''), **matcher.match(entry.get('name'), day_of(entry.get('day')))}
            for entry in given]})


class LslImportView(APIView):
    permission_area = 'sessions'
    study_scope_from_data = True
    parser_classes = [BodyParser, MultiPartParser, FormParser]

    def post(self, request):
        if not user_can(request.user, 'biosignals', 'edit'):
            raise forbidden('PERMISSION_DENIED', 'Missing right: biosignals (edit).')
        session_id = parse_id(request.data.get('session'))
        session = Session.objects.select_related('subject').filter(pk=session_id).first() if session_id else None
        if session is None:
            return Response({'session': ['Choose a session.']}, status=status.HTTP_400_BAD_REQUEST)
        require_visible_session(request.user, session, 'edit')
        device = None
        device_id = body_id(request.data, 'device_instance')
        if device_id is not None:
            device = DeviceInstance.objects.filter(pk=device_id).first()
        upload = request.FILES.get('upload')
        try:
            recording, info = (import_upload if upload else import_file)(
                session, upload or request.data.get('file'),
                description=str(request.data.get('description') or '')[:2000], device_instance=device)
        except LslImportError as exc:
            return _error(exc)
        data = RecordingSerializer(recording, context={'request': request}).data
        return Response({'recording': data, **info}, status=status.HTTP_201_CREATED)
