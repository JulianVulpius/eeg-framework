import json
import re

from django.http import FileResponse, HttpResponse, JsonResponse
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.models import AnalysisAddon, AnalysisRecipe, Session
from eeg_api.permissions import user_can, visible_sessions
from eeg_api.services.addons import AddonError
from eeg_api.services.analysis_addons import check_analysis_addon
from eeg_api.services import python_pack
from eeg_api.services.analysis_recordings import (
    RecordingDataError, list_recordings, load_recording, pack_recording,
)
from eeg_api.services.analysis_table import answers_table
from eeg_api.services.export import filter_sessions
from eeg_api.views.analysis import _event, _missing_event
from eeg_api.views.base import AtomicModelViewSet

RECORDING_AREA = 'recording_addons'
STEP_TYPES = ('source', 'filter', 'columns', 'compute', 'reshape', 'summarize', 'join', 'sort', 'chart', 'test', 'addon')
MAX_STEPS = 40
MAX_JSON = 6_000_000
MAX_PICTURES = 300
MAX_PICTURE_BYTES = 12_000_000
PICTURE_START = re.compile(r'data:image/(?:png|jpeg|webp|svg\+xml)[;,]')


def _name_of(user):
    if user is None:
        return ''
    return user.get_full_name() or user.get_username()


class AnalysisRecipeSerializer(serializers.ModelSerializer):
    event_name = serializers.CharField(source='event.name', read_only=True, default='')
    created_by_name = serializers.SerializerMethodField()
    mine = serializers.SerializerMethodField()

    class Meta:
        model = AnalysisRecipe
        fields = ['id', 'name', 'description', 'event', 'event_name', 'steps', 'pictures', 'created_by', 'created_by_name',
                  'created_at', 'changed_at', 'mine']
        read_only_fields = ['created_by', 'created_at', 'changed_at']

    def get_fields(self):
        fields = super().get_fields()
        if getattr(self.context.get('view'), 'action', None) == 'list':
            fields.pop('pictures', None)
        return fields

    def get_created_by_name(self, obj):
        return _name_of(obj.created_by)

    def get_mine(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        return bool(user and (obj.created_by_id == user.id or user_can(user, 'analyses', 'delete')))

    def validate_pictures(self, value):
        if not isinstance(value, dict) or not all(isinstance(entries, list) for entries in value.values()):
            raise serializers.ValidationError('The pictures must be lists per building block.')
        entries = [entry for group in value.values() for entry in group]
        if len(entries) > MAX_PICTURES or len(json.dumps(value)) > MAX_PICTURE_BYTES:
            raise serializers.ValidationError('Too many or too large pictures.')
        for entry in entries:
            if not isinstance(entry, dict):
                raise serializers.ValidationError('Every picture must be an object.')
            source = entry.get('src')
            if source is not None and not (isinstance(source, str) and PICTURE_START.match(source)):
                raise serializers.ValidationError('Only pictures (PNG, JPEG, WebP, SVG) are allowed.')
        return value

    def validate_name(self, value):
        value = (value or '').strip()
        if not value:
            raise serializers.ValidationError('A name is required.')
        return value

    def validate_steps(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('The steps must be a list.')
        if len(value) > MAX_STEPS:
            raise serializers.ValidationError(f'At most {MAX_STEPS} building blocks.')
        if len(json.dumps(value)) > MAX_JSON:
            raise serializers.ValidationError('The analysis is too large.')
        for index, step in enumerate(value):
            if not isinstance(step, dict) or step.get('type') not in STEP_TYPES:
                raise serializers.ValidationError(f'Building block {index + 1}: unknown type.')
            if (step['type'] == 'source') != (index == 0):
                raise serializers.ValidationError('The data source comes first, and only once.')
        return value


class OwnWorkMixin:
    permission_area = 'analyses'
    own_work_endpoint = True

    def _check_author(self, entry):
        user = self.request.user
        if entry.created_by_id != user.id and not user_can(user, self.permission_area, 'delete'):
            exc = PermissionDenied('Only the author can change or delete this. Make a copy instead.')
            exc.error_code = 'OWN_RECIPES_ONLY'
            raise exc


class AnalysisRecipeViewSet(OwnWorkMixin, AtomicModelViewSet):
    serializer_class = AnalysisRecipeSerializer
    queryset = AnalysisRecipe.objects.select_related('event', 'created_by').all()

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.defer('pictures') if self.action == 'list' else queryset

    def perform_update(self, serializer):
        self._check_author(serializer.instance)
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        self._check_author(instance)
        super().perform_destroy(instance)


class AnalysisAddonSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    mine = serializers.SerializerMethodField()
    notes = serializers.SerializerMethodField()

    class Meta:
        model = AnalysisAddon
        fields = ['id', 'name', 'description', 'kind', 'html', 'checksum', 'manifest', 'created_by_name', 'mine',
                  'created_at', 'changed_at', 'notes']
        read_only_fields = ['name', 'description', 'kind', 'checksum', 'manifest', 'created_at', 'changed_at']

    def get_created_by_name(self, obj):
        return _name_of(obj.created_by)

    def get_mine(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        return bool(user and (obj.created_by_id == user.id or user_can(user, 'analyses', 'delete')))

    def get_notes(self, obj):
        return getattr(obj, '_notes', [])

    def validate_html(self, value):
        try:
            self._checked = check_analysis_addon(value)
        except AddonError as exc:
            raise serializers.ValidationError(str(exc), code=exc.code)
        kinds = {self._checked['manifest']['kind'], getattr(self.instance, 'kind', '')}
        if 'recording' in kinds and not user_can(self.context['request'].user, RECORDING_AREA, 'edit'):
            exc = PermissionDenied('Your role may not add add-ons with access to recordings.')
            exc.error_code = 'RECORDING_ADDONS_RIGHT'
            raise exc
        return self._checked['code']

    def _fill(self, validated_data):
        checked = getattr(self, '_checked', None)
        if checked:
            manifest = checked['manifest']
            validated_data.update({'name': manifest['name'], 'description': manifest['description'],
                                   'kind': manifest['kind'], 'manifest': manifest, 'checksum': checked['checksum']})
        return checked

    def create(self, validated_data):
        checked = self._fill(validated_data)
        instance = super().create(validated_data)
        instance._notes = checked['notes'] if checked else []
        return instance

    def update(self, instance, validated_data):
        checked = self._fill(validated_data)
        instance = super().update(instance, validated_data)
        instance._notes = checked['notes'] if checked else []
        return instance


class AnalysisAddonViewSet(OwnWorkMixin, AtomicModelViewSet):
    permission_area = 'analyses'
    serializer_class = AnalysisAddonSerializer
    queryset = AnalysisAddon.objects.select_related('created_by').all()

    def perform_update(self, serializer):
        self._check_author(serializer.instance)
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        self._check_author(instance)
        super().perform_destroy(instance)


class AnalysisTableView(APIView):
    permission_area = 'reports'

    def get(self, request):
        if _event(request.query_params) is None:
            return _missing_event()
        data = answers_table(filter_sessions(request.query_params))
        return Response(data, status=status.HTTP_200_OK)


class AnalysisRecordingsView(APIView):
    permission_area = RECORDING_AREA

    def get(self, request):
        if _event(request.query_params) is None:
            return _missing_event()
        ids = [session.id for session in filter_sessions(request.query_params)]
        sessions = (Session.objects.filter(id__in=ids).order_by('start_datetime', 'id')
                    .select_related('subject', 'phase__event_group', 'phase__page_group')
                    .prefetch_related('recordings', 'biosignal_streams__modality'))
        return Response(list_recordings(sessions, request.query_params.get('signal') or 'any'))


class AnalysisRecordingDataView(APIView):
    permission_area = RECORDING_AREA

    def get(self, request, key):
        try:
            data = load_recording(key, visible_sessions(Session.objects.all(), request.user))
        except RecordingDataError as exc:
            found = status.HTTP_404_NOT_FOUND if exc.code == 'NOT_FOUND' else status.HTTP_400_BAD_REQUEST
            return Response({'error_code': 'RECORDING_DATA', 'code': exc.code.lower(), 'detail': str(exc)}, status=found)
        response = HttpResponse(pack_recording(*data), content_type='application/octet-stream')
        response['Cache-Control'] = 'no-store'
        return response


def _pack_problem(exc):
    return Response({'error_code': 'PYTHON_PACK', 'code': exc.code, 'params': exc.params, 'detail': str(exc)},
                    status=status.HTTP_400_BAD_REQUEST)


def _pack_status(request):
    return Response({**python_pack.status(), 'may_change': user_can(request.user, 'settings', 'edit')})


class PythonPackView(APIView):
    permission_area = 'analyses'

    def get(self, request):
        return _pack_status(request)


class PythonPackChangeView(APIView):
    permission_area = 'settings'
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def post(self, request):
        upload = request.FILES.get('file')
        action = 'file' if upload else str(request.data.get('action') or '')
        try:
            if action == 'file':
                python_pack.install_from(upload)
            elif action == 'download':
                python_pack.start_download()
            elif action == 'cancel':
                python_pack.cancel()
            elif action == 'remove':
                python_pack.remove()
            else:
                return Response({'error_code': 'BAD_PARAMETER', 'detail': 'action: download, cancel, remove or a file.'},
                                status=status.HTTP_400_BAD_REQUEST)
        except python_pack.PythonPackError as exc:
            return _pack_problem(exc)
        return _pack_status(request)


class PythonPackNeedsView(APIView):
    permission_area = 'analyses'

    def get(self, request):
        wanted = [name for name in str(request.query_params.get('libraries') or '').split(',') if name]
        try:
            files = python_pack.files_for(wanted)
        except python_pack.PythonPackError as exc:
            return _pack_problem(exc)
        return Response({'installed': python_pack.installed(), 'number': python_pack.pack()['number'], 'files': files})


class PythonPackExportView(APIView):
    permission_area = 'analyses'

    def get(self, request):
        try:
            handle, name = python_pack.export_file()
        except python_pack.PythonPackError as exc:
            return _pack_problem(exc)
        return FileResponse(handle, as_attachment=True, filename=name, content_type='application/zip')


class PythonPackFileView(APIView):
    permission_area = 'analyses'

    def get(self, request, name):
        if name == python_pack.LOCK_NAME:
            response = JsonResponse(python_pack.pack()['lock'])
        else:
            path = python_pack.file_path(name)
            if path is None:
                return Response({'error_code': 'PYTHON_PACK', 'code': 'not_installed',
                                 'detail': 'The Python package is not installed.'}, status=status.HTTP_404_NOT_FOUND)
            response = FileResponse(open(path, 'rb'), content_type='application/octet-stream')
        response['Cache-Control'] = 'private, max-age=604800'
        return response
