from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from eeg_api.models import PresentationRun, TriggerEvent
from eeg_api.permissions import visible_sessions
from eeg_api.query_params import filter_by_ids
from eeg_api.serializers.presentation import PresentationRunSerializer, TriggerEventSerializer
from eeg_api.services.exports.csv_output import csv_response, csv_text
from eeg_api.views.base import AtomicModelViewSet

EXPORT_COLUMNS = [
    'sequence', 'client_time', 'run_elapsed_s', 'kind', 'trigger_value', 'message',
    'status', 'roundtrip_ms', 'engine_wall_ns', 'lsl_time', 'error', 'is_warning',
]


def _rounded(value, digits):
    return None if value is None else round(value, digits)


class PresentationRunViewSet(AtomicModelViewSet):
    serializer_class = PresentationRunSerializer
    list_actions = ('events',)

    def get_queryset(self):
        queryset = PresentationRun.objects.annotate(
            trigger_count=Count('events', filter=Q(events__kind=TriggerEvent.Kind.TRIGGER)),
            problem_count=Count(
                'events',
                filter=Q(events__kind=TriggerEvent.Kind.TRIGGER) & ~Q(events__status='confirmed'),
            ),
        ).select_related('session').order_by('-started_at')
        queryset = visible_sessions(queryset, self.request.user, prefix='session__')
        return filter_by_ids(queryset, self.request.query_params, {'session': 'session_id'})

    def perform_create(self, serializer):
        serializer.save(
            started_at=serializer.validated_data.get('started_at') or timezone.now(),
            status=PresentationRun.Status.RUNNING,
        )

    @action(detail=True, methods=['post'])
    def events(self, request, pk=None):
        run = self.get_object()
        entries = request.data if isinstance(request.data, list) else request.data.get('events', [])
        serializer = TriggerEventSerializer(data=entries, many=True)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            for data in serializer.validated_data:
                sequence = data.pop('sequence')
                TriggerEvent.objects.update_or_create(run=run, sequence=sequence, defaults=data)

        return Response({'saved': len(serializer.validated_data)}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def finish(self, request, pk=None):
        run = self.get_object()
        new_status = request.data.get('status', PresentationRun.Status.COMPLETED)
        if new_status not in (PresentationRun.Status.COMPLETED, PresentationRun.Status.STOPPED):
            raise ValidationError({'status': "Use 'COMPLETED' or 'STOPPED'."})
        run.status = new_status
        run.ended_at = timezone.now()
        run.save(update_fields=['status', 'ended_at', 'changed_at'])
        return Response(self.get_serializer(self.get_queryset().get(pk=run.pk)).data)

    @action(detail=True, methods=['get'])
    def export(self, request, pk=None):
        run = self.get_object()
        started = timezone.localtime(run.started_at)
        about = ['# run', run.id, 'session', run.session_id or '', 'playlist', run.playlist_name,
                 'started_at', started.isoformat(), 'status', run.status, 'udp_target', run.udp_target]
        text = csv_text(EXPORT_COLUMNS, ([
            event.sequence, timezone.localtime(event.client_time).isoformat(timespec='milliseconds'),
            _rounded(event.run_elapsed_s, 4), event.kind, event.trigger_value, event.message, event.status,
            _rounded(event.roundtrip_ms, 2), event.engine_wall_ns, _rounded(event.lsl_time, 6), event.error,
            int(event.is_warning),
        ] for event in run.events.all()), before=[about])
        subject = run.session.subject.identifier if run.session_id else 'test'
        return csv_response(f"run_{run.id}_{subject}_{started:%Y%m%d_%H%M%S}.csv", text)
