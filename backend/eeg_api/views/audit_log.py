import csv
import io
import json
from datetime import datetime, time

from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination

from eeg_api.models import AuditLogEntry
from eeg_api.query_params import filter_by_ids
from eeg_api.services.audit_log import ACTIONS, log_action

EXPORT_COLUMNS = ['created_at', 'username', 'action', 'target_type', 'target_id', 'target_label', 'details',
                  'ip_address']


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLogEntry
        fields = ['id', 'created_at', 'user', 'username', 'action', 'target_type', 'target_id',
                  'target_label', 'details', 'ip_address']


class AuditLogPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 500


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    pagination_class = AuditLogPagination

    def get_queryset(self):
        qs = AuditLogEntry.objects.all()
        params = self.request.query_params
        if params.get('action'):
            qs = qs.filter(action__in=params['action'].split(','))
        qs = filter_by_ids(qs, params, {'user': 'user_id'})
        if params.get('q'):
            q = params['q'].strip()
            qs = qs.filter(Q(username__icontains=q) | Q(target_label__icontains=q) | Q(target_type__icontains=q))
        for key, bound, lookup in (('date_from', time.min, 'created_at__gte'), ('date_to', time.max, 'created_at__lte')):
            value = params.get(key)
            if value:
                try:
                    day = datetime.strptime(value, '%Y-%m-%d').date()
                except ValueError:
                    continue
                qs = qs.filter(**{lookup: timezone.make_aware(datetime.combine(day, bound))})
        return qs

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        response.data['actions'] = ACTIONS
        return response

    @action(detail=False, methods=['get'])
    def export(self, request):
        buffer = io.StringIO()
        buffer.write('\ufeff')
        writer = csv.writer(buffer, delimiter=';')
        writer.writerow(EXPORT_COLUMNS)
        rows = 0
        for entry in self.get_queryset().iterator(chunk_size=2000):
            writer.writerow([
                timezone.localtime(entry.created_at).isoformat(timespec='seconds'), entry.username, entry.action,
                entry.target_type, entry.target_id, entry.target_label,
                json.dumps(entry.details, ensure_ascii=False) if entry.details else '', entry.ip_address or '',
            ])
            rows += 1
        log_action(request, 'export', label='Audit log', details={'rows': rows})
        response = HttpResponse(buffer.getvalue(), content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="audit_log_{timezone.localtime():%Y%m%d_%H%M}.csv"'
        return response
