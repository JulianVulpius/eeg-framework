from django.conf import settings
from django.http import HttpResponse
from django.utils.text import get_valid_filename
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from eeg_api.models import Recording, TriggerEvent
from eeg_api.query_params import filter_by_ids
from eeg_api.serializers.recordings import RecordingSerializer
from eeg_api.services.eeg_bands import BandPowerError, bands_csv, bands_in_use, cached_band_power
from eeg_api.services.lsl_import import refresh_metadata
from eeg_api.services.xdf import XdfError
from eeg_api.services.xdf_data import DEFAULT_BUCKETS, segments_csv, stream_overview
from eeg_api.services.trigger_analysis import TriggerAnalysisError, analyze_recording, rows_csv
from eeg_api.views.base import BaseModelViewSet


class RecordingViewSet(BaseModelViewSet):
    serializer_class = RecordingSerializer

    def get_queryset(self):
        queryset = Recording.objects.select_related('category', 'component').order_by('-created_at')
        queryset = filter_by_ids(queryset, self.request.query_params, {'session': 'session_id'})
        recording_type = self.request.query_params.get('type')
        if recording_type:
            queryset = queryset.filter(recording_type=recording_type.upper())
        return queryset

    def perform_create(self, serializer):
        super().perform_create(serializer)
        self._read_xdf(serializer.instance)

    def perform_update(self, serializer):
        super().perform_update(serializer)
        if 'file' in serializer.validated_data:
            self._read_xdf(serializer.instance)

    @staticmethod
    def _read_xdf(recording):
        if recording.file and recording.file.name.lower().endswith('.xdf'):
            refresh_metadata(recording)

    @action(detail=True, methods=['post'])
    def xdf(self, request, pk=None):
        recording = self.get_object()
        if not (recording.file and recording.file.name.lower().endswith('.xdf')):
            return Response({'error_code': 'NOT_XDF', 'detail': 'This recording is not an XDF file.'},
                            status=status.HTTP_400_BAD_REQUEST)
        refresh_metadata(recording)
        return Response(self.get_serializer(recording).data)

    @action(detail=True, methods=['get'], url_path='xdf-stream')
    def xdf_stream(self, request, pk=None):
        recording = self.get_object()
        if not (recording.file and recording.file.name.lower().endswith('.xdf')):
            return Response({'error_code': 'NOT_XDF', 'detail': 'This recording is not an XDF file.'},
                            status=status.HTTP_400_BAD_REQUEST)
        meta = recording.metadata if isinstance(recording.metadata, dict) else {}
        if not meta.get('streams'):
            meta = refresh_metadata(recording)
        params = request.query_params
        channels = [c.strip() for c in params.get('channels', '').split(',') if c.strip()] or None
        events = list(TriggerEvent.objects.filter(run__session_id=recording.session_id, lsl_time__isnull=False)
                      .values('lsl_time', 'trigger_value', 'message'))
        try:
            overview = stream_overview(recording.file.path, meta, params.get('stream'), channels=channels,
                                       buckets=params.get('buckets') or DEFAULT_BUCKETS,
                                       marker_stream_id=params.get('markers'), events=events,
                                       start=params.get('start'), end=params.get('end'))
        except (XdfError, OSError, ValueError, OverflowError, NotImplementedError) as exc:
            return Response({'error_code': 'XDF_STREAM', 'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if params.get('download'):
            stem = get_valid_filename(recording.file.name.rsplit('/', 1)[-1].rsplit('.', 1)[0]) or 'recording'
            name = get_valid_filename(overview['stream']['name'] or 'stream') or 'stream'
            response = HttpResponse(segments_csv(overview), content_type='text/csv; charset=utf-8')
            response['Content-Disposition'] = f'attachment; filename="segments_{stem}_{name}.csv"'
            return response
        return Response(overview)

    @action(detail=True, methods=['get'], url_path='xdf-bands')
    def xdf_bands(self, request, pk=None):
        recording = self.get_object()
        if not (recording.file and recording.file.name.lower().endswith('.xdf')):
            return Response({'error_code': 'NOT_XDF', 'detail': 'This recording is not an XDF file.'},
                            status=status.HTTP_400_BAD_REQUEST)
        meta = recording.metadata if isinstance(recording.metadata, dict) else {}
        if not meta.get('streams'):
            meta = refresh_metadata(recording)
        params = request.query_params
        channels = [c.strip() for c in params.get('channels', '').split(',') if c.strip()] or None
        events = list(TriggerEvent.objects.filter(run__session_id=recording.session_id, lsl_time__isnull=False)
                      .values('lsl_time', 'trigger_value', 'message'))
        try:
            in_use = bands_in_use()
            result = cached_band_power(getattr(settings, 'ANALYSIS_CACHE_DIR', None), recording.file.path, meta,
                                       params.get('stream'), channels=channels, marker_stream_id=params.get('markers'),
                                       events=events, window_s=params.get('window'),
                                       bands=in_use['bands'] if in_use['custom'] else None)
        except BandPowerError as exc:
            return Response({'error_code': exc.code, 'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except (XdfError, OSError, ValueError, OverflowError) as exc:
            return Response({'error_code': 'XDF_STREAM', 'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if params.get('download'):
            stem = get_valid_filename(recording.file.name.rsplit('/', 1)[-1].rsplit('.', 1)[0]) or 'recording'
            name = get_valid_filename(result['stream']['name'] or 'stream') or 'stream'
            response = HttpResponse(bands_csv(result), content_type='text/csv; charset=utf-8')
            response['Content-Disposition'] = f'attachment; filename="bandpower_{stem}_{name}.csv"'
            return response
        return Response(result)

    @action(detail=True, methods=['get'], url_path='trigger-analysis')
    def trigger_analysis(self, request, pk=None):
        recording = self.get_object()
        try:
            result = analyze_recording(
                recording,
                sampling_rate=request.query_params.get('sampling_rate') or None,
                tolerance_ms=request.query_params.get('tolerance_ms') or None,
            )
        except (TriggerAnalysisError, ValueError) as exc:
            code = getattr(exc, 'code', 'BAD_PARAMETER')
            body = {'error_code': code, 'detail': getattr(exc, 'message', str(exc))}
            body.update(getattr(exc, 'extra', {}))
            return Response(body, status=status.HTTP_400_BAD_REQUEST)

        if request.query_params.get('download'):
            stem = get_valid_filename(result['summary']['file'].rsplit('.', 1)[0]) or 'recording'
            response = HttpResponse(rows_csv(result['rows']), content_type='text/csv; charset=utf-8')
            response['Content-Disposition'] = f'attachment; filename="trigger_analysis_{stem}.csv"'
            return response
        return Response(result)
