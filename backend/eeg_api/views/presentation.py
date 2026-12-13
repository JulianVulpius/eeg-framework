import csv
import io

from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse
from django.utils import timezone
from django.utils.text import get_valid_filename
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from eeg_api.models import PresentationRun, TriggerEvent
from eeg_api.query_params import filter_by_ids
from eeg_api.serializers.presentation import PresentationRunSerializer, TriggerEventSerializer
from eeg_api.views.base import AtomicModelViewSet

EXPORT_COLUMNS = [
    'sequence', 'client_time', 'run_elapsed_s', 'kind', 'trigger_value', 'message',
    'status', 'roundtrip_ms', 'engine_wall_ns', 'lsl_time', 'error', 'is_warning',
]


class PresentationRunViewSet(AtomicModelViewSet):
    serializer_class = PresentationRunSerializer

    def get_queryset(self):
        queryset = PresentationRun.objects.annotate(
            trigger_count=Count('events', filter=Q(events__kind=TriggerEvent.Kind.TRIGGER)),
            problem_count=Count(
                'events',
                filter=Q(events__kind=TriggerEvent.Kind.TRIGGER) & ~Q(events__status='confirmed'),
            ),
        ).select_related('session').order_by('-started_at')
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
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(['# run', run.id, 'session', run.session_id or '', 'playlist', run.playlist_name,
                         'started_at', run.started_at.isoformat(), 'status', run.status,
                         'udp_target', run.udp_target])
        writer.writerow(EXPORT_COLUMNS)
        for event in run.events.all():
            writer.writerow([
                event.sequence, event.client_time.isoformat(timespec='milliseconds'),
                '' if event.run_elapsed_s is None else f"{event.run_elapsed_s:.4f}",
                event.kind, event.trigger_value, event.message, event.status,
                '' if event.roundtrip_ms is None else f"{event.roundtrip_ms:.2f}",
                event.engine_wall_ns, '' if event.lsl_time is None else f"{event.lsl_time:.6f}",
                event.error, int(event.is_warning),
            ])

        subject = run.session.subject.identifier if run.session_id else 'test'
        filename = get_valid_filename(f"run_{run.id}_{subject}_{timezone.localtime(run.started_at):%Y%m%d_%H%M%S}.csv")
        response = HttpResponse(buffer.getvalue(), content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
