from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.models import Component
from eeg_api.models.metadata import (
    MANUAL_METADATA_TABLES, EntityMetaDataRegistry, MetaDataDefinition, MetaDataGroup, MetaDataGroupInstance,
    MetaDataValue,
)
from eeg_api.permissions import MODEL_AREAS, check_written, hidden_form_tables, visible_forms
from eeg_api.query_params import bad_parameter, body_id, body_ids, id_param, parse_id
from eeg_api.serializers.metadata import (
    ContentTypeSerializer, EntityMetaDataRegistrySerializer, MetaDataDefinitionSerializer,
    MetaDataGroupInstanceSerializer, MetaDataGroupSerializer,
)
from eeg_api.services.accounts.audit_log import log_action, log_changed_answers
from eeg_api.services.exports.csv_output import csv_response, csv_text
from eeg_api.services.exports.session_export import DELIMITERS
from eeg_api.services.forms.answer_search import records_with_answers
from eeg_api.services.forms.answer_values import upsert_metadata_values
from eeg_api.services.forms.required_forms import required_form_status
from eeg_api.services.forms.table_forms import export_table_forms, locked_forms
from eeg_api.services.imports.import_result import ImportOptionError
from eeg_api.views.base import AtomicModelViewSet


class ContentTypeViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ContentTypeSerializer

    def get_queryset(self):
        queryset = ContentType.objects.filter(app_label='eeg_api').order_by('model')
        if self.request.query_params.get('scope') != 'all':
            queryset = queryset.filter(model__in=MANUAL_METADATA_TABLES)
        return queryset


class EntityMetaDataRegistryViewSet(AtomicModelViewSet):
    queryset = EntityMetaDataRegistry.objects.all().order_by('-created_at')
    serializer_class = EntityMetaDataRegistrySerializer


class MetaDataDefinitionViewSet(AtomicModelViewSet):
    queryset = MetaDataDefinition.objects.select_related('created_by').order_by('id')
    serializer_class = MetaDataDefinitionSerializer
    kept_for_open_sessions = True


class MetaDataGroupViewSet(AtomicModelViewSet):
    queryset = MetaDataGroup.objects.select_related('created_by').distinct().order_by('id')
    serializer_class = MetaDataGroupSerializer
    kept_for_open_sessions = True

    def get_delete_blockers(self, instance):
        components = list(Component.objects.filter(parameter__metadata_group_id=instance.id))
        return [(Component, components)]

    @action(detail=False, methods=['get'], url_path='available-for-table')
    def available_for_table(self, request):
        content_type_id = id_param(request.query_params, 'content_type')
        if not content_type_id:
            return Response({"error": "content_type query parameter is required"}, status=status.HTTP_400_BAD_REQUEST)

        allowed_category_ids = EntityMetaDataRegistry.objects.filter(
            target_table_id=content_type_id,
            is_active=True
        ).values_list('allowed_category_id', flat=True)

        groups = self.get_queryset().filter(category_id__in=allowed_category_ids)
        serializer = self.get_serializer(groups, many=True)
        return Response(serializer.data)


def _rows_missing():
    return Response({"error": "content_type and a list of object_ids are required"}, status=status.HTTP_400_BAD_REQUEST)


class MetaDataGroupInstanceViewSet(AtomicModelViewSet):
    queryset = MetaDataGroupInstance.objects.all().order_by('-created_at')
    serializer_class = MetaDataGroupInstanceSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        hidden = hidden_form_tables(self.request.user)
        if hidden:
            queryset = queryset.exclude(content_type__app_label='eeg_api', content_type__model__in=hidden)
        queryset = visible_forms(queryset, self.request.user)
        content_type_id = id_param(self.request.query_params, 'content_type')
        object_id = id_param(self.request.query_params, 'object_id')

        if content_type_id and object_id:
            queryset = queryset.filter(content_type_id=content_type_id, object_id=object_id)
        return queryset

    def _hidden(self, content_type_id):
        hidden = hidden_form_tables(self.request.user)
        if not hidden or not content_type_id:
            return False
        return ContentType.objects.filter(pk=content_type_id, app_label='eeg_api', model__in=hidden).exists()

    @action(detail=False, methods=['get'], url_path='has-any')
    def has_any(self, request):
        content_type_id = id_param(request.query_params, 'content_type')
        if not content_type_id or self._hidden(content_type_id):
            return Response({'has_metadata': False})

        return Response({'has_metadata': self.get_queryset().filter(content_type_id=content_type_id).exists()})

    @action(detail=False, methods=['get'], url_path='used-ids')
    def used_ids(self, request):
        content_type_id = id_param(request.query_params, 'content_type')
        if not content_type_id or self._hidden(content_type_id):
            return Response({'group_ids': [], 'definition_ids': []})

        instances = self.get_queryset().order_by().filter(content_type_id=content_type_id)
        group_ids = list(instances.values_list('group_id', flat=True).distinct())

        definition_ids = list(MetaDataValue.objects.filter(
            instance__in=instances
        ).values_list('definition_id', flat=True).distinct())

        return Response({
            'group_ids': group_ids,
            'definition_ids': definition_ids
        })

    @action(detail=False, methods=['post'], url_path='save-manual-instance')
    def save_manual_instance(self, request):
        data = request.data.copy() if hasattr(request.data, 'copy') else dict(request.data)
        values_data = data.pop('values', [])

        if not values_data:
            return Response({"error": "A form needs at least one answer to be saved."}, status=status.HTTP_400_BAD_REQUEST)

        data['creation_source'] = MetaDataGroupInstance.CreationSource.MANUAL

        with transaction.atomic():
            serializer = self.get_serializer(data=data)
            serializer.is_valid(raise_exception=True)
            instance = serializer.save()
            check_written(request, instance)
            if locked_forms(instance.content_type, instance.group, instance.object_id).exclude(pk=instance.pk).exists():
                raise ValidationError({'group': ['This form is already filled in here.']})
            upsert_metadata_values(instance, values_data)

        return Response(self.get_serializer(instance).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['put'], url_path='update-manual-instance')
    def update_manual_instance(self, request, pk=None):
        instance = self.get_object()
        values_data = request.data.get('values', [])

        with transaction.atomic():
            log_changed_answers(request, instance, upsert_metadata_values(instance, values_data))

        return Response(self.get_serializer(instance).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='bulk-check')
    def bulk_check(self, request):
        content_type_id, object_ids = body_id(request.data, 'content_type'), body_ids(request.data, 'object_ids')
        if not content_type_id or object_ids is None:
            return _rows_missing()
        if self._hidden(content_type_id):
            return Response({str(obj_id): False for obj_id in object_ids}, status=status.HTTP_200_OK)

        existing_instances = self.get_queryset().order_by().filter(
            content_type_id=content_type_id,
            object_id__in=object_ids
        ).values_list('object_id', flat=True).distinct()

        result = {str(obj_id): (obj_id in existing_instances) for obj_id in object_ids}

        return Response(result, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='required-status')
    def required_status(self, request):
        content_type_id, object_ids = body_id(request.data, 'content_type'), body_ids(request.data, 'object_ids')
        if not content_type_id or object_ids is None:
            return _rows_missing()
        if self._hidden(content_type_id):
            return Response({'required': [], 'missing': {}})
        return Response(required_form_status(content_type_id, object_ids, forms=self.get_queryset()))

    @action(detail=False, methods=['post'], url_path='search')
    def search(self, request):
        content_type_id = body_id(request.data, 'content_type')
        rules = request.data.get('rules', [])

        if not content_type_id:
            return Response({"error": "content_type required"}, status=status.HTTP_400_BAD_REQUEST)
        if not isinstance(rules, list) or not all(isinstance(rule, dict) for rule in rules):
            raise bad_parameter('rules', rules, expected='a list of rules ({definition, operator, value})')
        if self._hidden(content_type_id):
            return Response([], status=status.HTTP_200_OK)

        for rule in rules:
            rule['definition'] = parse_id(rule.get('definition'))
            if rule['definition'] is None:
                return Response({"error": "Every rule needs a numeric 'definition'."}, status=status.HTTP_400_BAD_REQUEST)
        instances = self.get_queryset().order_by().filter(content_type_id=content_type_id)
        found = records_with_answers(instances, content_type_id, rules, request.data.get('match_type', 'AND'))
        return Response(sorted(found), status=status.HTTP_200_OK)


class TableFormsExportView(APIView):

    @property
    def permission_area(self):
        return MODEL_AREAS.get(str(self.request.query_params.get('model') or '').lower(), 'metadata')

    def get(self, request):
        try:
            name, header, rows = export_table_forms(request.query_params.get('model'), request.query_params.get('group_id'))
        except ImportOptionError as exc:
            return Response({'error_code': 'IMPORT_OPTIONS', 'code': exc.code, 'params': exc.params, 'detail': str(exc)},
                            status=status.HTTP_400_BAD_REQUEST)
        log_action(request, 'export', label='Export (table-forms)', target_type='TableForms',
                   details={'file': name, 'rows': len(rows)})
        delimiter = DELIMITERS.get(request.query_params.get('delimiter', 'semicolon'), ';')
        return csv_response(name, csv_text(header, rows, delimiter))
