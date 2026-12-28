from django.conf import settings
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from eeg_api.models import Recording
from eeg_api.permissions import check_written, visible_sessions
from eeg_api.query_params import filter_by_ids
from eeg_api.serializers.recordings import RecordingSerializer
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.analysis.trigger_analysis import TriggerAnalysisError, analyze_recording, rows_csv
from eeg_api.services.exports.csv_output import csv_response
from eeg_api.services.sessions.reassignment import require_shown_subject
from eeg_api.services.signals.eeg_bands import BandPowerError, bands_csv, cached_band_power
from eeg_api.services.signals.frequency_bands import bands_in_use
from eeg_api.services.signals.lsl_import import current_metadata, lsl_events, refresh_metadata
from eeg_api.services.signals.signal_files import has_signal, may_have_signal, signal_path
from eeg_api.services.signals.xdf import XdfError
from eeg_api.services.signals.xdf_data import DEFAULT_BUCKETS, for_display, segments_csv, stream_overview
from eeg_api.views.base import BaseModelViewSet


def _no_signal():
    return Response({'error_code': 'NOT_XDF', 'detail': 'This recording has no signals the app can read.'},
                    status=status.HTTP_400_BAD_REQUEST)


def _wanted_streams(request, recording):
    params = request.query_params
    channels = [name.strip() for name in params.get('channels', '').split(',') if name.strip()]
    return {'channels': channels or None, 'marker_stream_id': params.get('markers'),
            'events': lsl_events(recording.session_id)}


def _unreadable(exc):
    return Response({'error_code': 'XDF_STREAM', 'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)


def _stem(recording):
    return recording.file.name.rsplit('/', 1)[-1].rsplit('.', 1)[0] or 'recording'


class RecordingViewSet(BaseModelViewSet):
    serializer_class = RecordingSerializer

    def get_queryset(self):
        queryset = visible_sessions(Recording.objects.select_related('category', 'component').order_by('-created_at'),
                                    self.request.user, prefix='session__')
        queryset = filter_by_ids(queryset, self.request.query_params, {'session': 'session_id'})
        recording_type = self.request.query_params.get('type')
        if recording_type:
            queryset = queryset.filter(recording_type=recording_type.upper())
        return queryset

    def perform_create(self, serializer):
        require_shown_subject(self.request, serializer.validated_data['session'])
        check_written(self.request, Recording(**serializer.validated_data))
        super().perform_create(serializer)
        self._log_replaced(serializer.instance)
        self._read_xdf(serializer.instance)

    def perform_update(self, serializer):
        super().perform_update(serializer)
        self._log_replaced(serializer.instance)
        if 'file' in serializer.validated_data:
            self._read_xdf(serializer.instance)

    def _log_replaced(self, recording):
        for name in recording.replaced:
            log_action(self.request, 'changed', target=recording, details={'replaced': name})

    @staticmethod
    def _read_xdf(recording):
        if may_have_signal(recording):
            refresh_metadata(recording)

    @action(detail=True, methods=['post'])
    def xdf(self, request, pk=None):
        recording = self.get_object()
        if not has_signal(recording):
            return _no_signal()
        refresh_metadata(recording)
        return Response(self.get_serializer(recording).data)

    @action(detail=True, methods=['get'], url_path='xdf-stream')
    def xdf_stream(self, request, pk=None):
        recording = self.get_object()
        if not has_signal(recording):
            return _no_signal()
        params = request.query_params
        meta, wanted = current_metadata(recording), _wanted_streams(request, recording)
        try:
            overview = stream_overview(signal_path(recording), meta, params.get('stream'),
                                       buckets=params.get('buckets') or DEFAULT_BUCKETS,
                                       start=params.get('start'), end=params.get('end'), **wanted)
        except (XdfError, OSError, ValueError, OverflowError, NotImplementedError) as exc:
            return _unreadable(exc)
        if params.get('download'):
            return csv_response(f"segments_{_stem(recording)}_{overview['stream']['name'] or 'stream'}.csv",
                                segments_csv(overview))
        return Response(for_display(overview))

    @action(detail=True, methods=['get'], url_path='xdf-bands')
    def xdf_bands(self, request, pk=None):
        recording = self.get_object()
        if not has_signal(recording):
            return _no_signal()
        params = request.query_params
        meta, wanted = current_metadata(recording), _wanted_streams(request, recording)
        try:
            in_use = bands_in_use()
            result = cached_band_power(settings.ANALYSIS_CACHE_DIR, signal_path(recording), meta,
                                       params.get('stream'), window_s=params.get('window'),
                                       bands=in_use['bands'] if in_use['custom'] else None, **wanted)
        except BandPowerError as exc:
            return Response({'error_code': exc.code, 'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except (XdfError, OSError, ValueError, OverflowError) as exc:
            return _unreadable(exc)
        if params.get('download'):
            return csv_response(f"bandpower_{_stem(recording)}_{result['stream']['name'] or 'stream'}.csv", bands_csv(result))
        return Response(for_display(result))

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
            body = {'error_code': getattr(exc, 'code', 'BAD_PARAMETER'), 'detail': str(exc), **getattr(exc, 'params', {})}
            return Response(body, status=status.HTTP_400_BAD_REQUEST)

        if request.query_params.get('download'):
            return csv_response(f"trigger_analysis_{_stem(recording)}.csv", rows_csv(result['rows']))
        return Response(result)
