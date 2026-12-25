from django.db.models import Count
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from eeg_api.models import BiosignalStream, Modality
from eeg_api.permissions import visible_sessions
from eeg_api.query_params import filter_by_ids
from eeg_api.serializers.biosignal import (
    MAX_SAMPLES_PER_REQUEST,
    BiosignalSampleSerializer,
    BiosignalStreamSerializer,
    ModalitySerializer,
)
from eeg_api.services.biosignal import DEFAULT_MAX_POINTS, add_samples, stream_data
from eeg_api.views.base import AtomicModelViewSet


class ModalityViewSet(AtomicModelViewSet):
    serializer_class = ModalitySerializer

    def get_queryset(self):
        return Modality.objects.annotate(stream_count=Count('streams')).order_by('name')


class BiosignalStreamViewSet(AtomicModelViewSet):
    serializer_class = BiosignalStreamSerializer
    list_actions = ('samples',)

    def get_queryset(self):
        queryset = BiosignalStream.objects.select_related('modality', 'device_instance__device_model', 'session')
        queryset = visible_sessions(queryset, self.request.user, prefix='session__')
        queryset = filter_by_ids(queryset, self.request.query_params, {'session': 'session_id'})
        return queryset.order_by('started_at', 'id')

    def perform_create(self, serializer):
        serializer.save(started_at=serializer.validated_data.get('started_at') or timezone.now())

    @action(detail=True, methods=['post'])
    def samples(self, request, pk=None):
        stream = self.get_object()
        if stream.ended_at is not None:
            raise ValidationError({'detail': 'This recording has been stopped.', 'error_code': 'STREAM_STOPPED'})
        entries = request.data if isinstance(request.data, list) else request.data.get('samples', [])
        if not isinstance(entries, list):
            raise ValidationError({'samples': 'Expected a list of samples.'})
        if len(entries) > MAX_SAMPLES_PER_REQUEST:
            raise ValidationError({'samples': f'At most {MAX_SAMPLES_PER_REQUEST} samples per request.'})
        serializer = BiosignalSampleSerializer(data=entries, many=True)
        serializer.is_valid(raise_exception=True)
        saved = add_samples(stream, serializer.validated_data)
        return Response({'saved': saved}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def stop(self, request, pk=None):
        stream = self.get_object()
        if stream.ended_at is None:
            stream.ended_at = timezone.now()
            stream.save(update_fields=['ended_at', 'changed_at'])
        return Response(self.get_serializer(stream).data)

    @action(detail=True, methods=['get'])
    def data(self, request, pk=None):
        stream = self.get_object()
        try:
            max_points = int(request.query_params.get('max_points', DEFAULT_MAX_POINTS))
        except ValueError:
            raise ValidationError({'max_points': 'Expected a whole number.'})
        return Response(stream_data(stream, max_points))
