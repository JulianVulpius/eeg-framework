import json
from collections import defaultdict

from django.db import transaction
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.contenttypes.models import ContentType
from eeg_api.models import Component
from eeg_api.models.metadata import (
    MANUAL_METADATA_TABLES, EntityMetaDataRegistry, MetaDataDefinition, MetaDataGroup, MetaDataGroupInstance, MetaDataValue
)
from eeg_api.permissions import MODEL_AREAS, check_written, hidden_form_tables, visible_forms
from eeg_api.query_params import bad_parameter, body_id, body_ids, id_param, parse_id
from eeg_api.services.answer_values import upsert_metadata_values
from eeg_api.services.dates import format_datetime_value, parse_date_value, parse_datetime_value
from eeg_api.serializers.metadata import (
    ContentTypeSerializer,
    EntityMetaDataRegistrySerializer,
    MetaDataDefinitionSerializer,
    MetaDataGroupSerializer,
    MetaDataGroupInstanceSerializer,
)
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

class MetaDataGroupViewSet(AtomicModelViewSet):
    queryset = MetaDataGroup.objects.select_related('created_by').distinct().order_by('id')
    serializer_class = MetaDataGroupSerializer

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
            upsert_metadata_values(instance, values_data)

        return Response(self.get_serializer(instance).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['put'], url_path='update-manual-instance')
    def update_manual_instance(self, request, pk=None):
        instance = self.get_object()
        values_data = request.data.get('values', [])

        with transaction.atomic():
            upsert_metadata_values(instance, values_data)

        return Response(self.get_serializer(instance).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='bulk-check')
    def bulk_check(self, request):
        content_type_id = body_id(request.data, 'content_type')
        object_ids = body_ids(request.data, 'object_ids')

        if not content_type_id or object_ids is None:
            return Response(
                {"error": "content_type and a list of object_ids are required"},
                status=status.HTTP_400_BAD_REQUEST
            )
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
        content_type_id = body_id(request.data, 'content_type')
        object_ids = body_ids(request.data, 'object_ids')
        if not content_type_id or object_ids is None:
            return Response({"error": "content_type and a list of object_ids are required"},
                            status=status.HTTP_400_BAD_REQUEST)
        if self._hidden(content_type_id):
            return Response({'required': [], 'missing': {}})
        return Response(required_form_status(content_type_id, object_ids))

    @action(detail=False, methods=['post'], url_path='search')
    def search(self, request):
        content_type_id = body_id(request.data, 'content_type')
        match_type = request.data.get('match_type', 'AND')
        rules = request.data.get('rules', [])

        if not content_type_id:
            return Response({"error": "content_type required"}, status=status.HTTP_400_BAD_REQUEST)
        if not isinstance(rules, list) or not all(isinstance(rule, dict) for rule in rules):
            raise bad_parameter('rules', rules, expected='a list of rules ({definition, operator, value})')
        if self._hidden(content_type_id):
            return Response([], status=status.HTTP_200_OK)

        instances = self.get_queryset().order_by().filter(content_type_id=content_type_id)
        all_obj_ids = set(instances.values_list('object_id', flat=True))

        if not rules:
            return Response(sorted(all_obj_ids), status=status.HTTP_200_OK)

        for rule in rules:
            rule['definition'] = parse_id(rule.get('definition'))
            if rule['definition'] is None:
                return Response({"error": "Every rule needs a numeric 'definition'."}, status=status.HTTP_400_BAD_REQUEST)

        rule_definition_ids = {rule['definition'] for rule in rules}
        types = dict(MetaDataDefinition.objects.filter(id__in=rule_definition_ids)
                     .values_list('id', 'expected_data_type'))
        for rule in rules:
            rule['data_type'] = types.get(rule['definition'], 'STRING')
        values_by_object = defaultdict(lambda: defaultdict(list))
        for obj_id, def_id, value in MetaDataValue.objects.filter(
            instance__content_type_id=content_type_id,
            definition_id__in=rule_definition_ids,
        ).values_list('instance__object_id', 'definition_id', 'value'):
            values_by_object[obj_id][def_id].append(value)

        matching_obj_ids = set()
        for obj_id in all_obj_ids:
            obj_values = values_by_object.get(obj_id, {})
            rule_matches = [
                any(_value_matches(v, rule.get('operator', 'exact'), rule.get('value', ''), rule['data_type'])
                    for v in obj_values.get(rule['definition'], []))
                for rule in rules
            ]

            if match_type == 'AND' and all(rule_matches):
                matching_obj_ids.add(obj_id)
            elif match_type == 'OR' and any(rule_matches):
                matching_obj_ids.add(obj_id)

        return Response(sorted(matching_obj_ids), status=status.HTTP_200_OK)


def _comparable_date(value, data_type):
    if data_type == 'DATE':
        parsed = parse_date_value(value)
        if parsed is None:
            parsed_dt = parse_datetime_value(value)
            parsed = parsed_dt.date() if parsed_dt else None
        return parsed.isoformat() if parsed else ''
    parsed = parse_datetime_value(value)
    if parsed is None:
        day = parse_date_value(value)
        return f"{day.isoformat()}T00:00" if day else ''
    return format_datetime_value(parsed)


def _value_matches(db_value, operator, query_value, data_type='STRING'):
    if data_type in ('DATE', 'DATETIME'):
        stored, wanted = _comparable_date(db_value, data_type), _comparable_date(query_value, data_type)
        if not stored or not wanted:
            return False
        if data_type == 'DATETIME' and operator == 'exact' and len(str(query_value).strip()) <= 10:
            return stored[:10] == wanted[:10]
        return {'gt': stored > wanted, 'gte': stored >= wanted, 'lt': stored < wanted,
                'lte': stored <= wanted}.get(operator, stored == wanted)
    if data_type == 'MULTI_CHOICE' and operator in ('exact', 'contains'):
        try:
            selected = [str(item).lower() for item in json.loads(db_value)]
        except (ValueError, TypeError):
            selected = [str(db_value).lower()]
        query_str = str(query_value).strip().lower()
        if operator == 'exact':
            return query_str in selected
        return any(query_str in item for item in selected)
    if operator in ('gt', 'gte', 'lt', 'lte'):
        try:
            db_num = float(str(db_value).replace(',', '.'))
            query_num = float(str(query_value).replace(',', '.'))
        except (ValueError, TypeError):
            return False
        return {
            'gt': db_num > query_num,
            'gte': db_num >= query_num,
            'lt': db_num < query_num,
            'lte': db_num <= query_num,
        }[operator]

    db_str = str(db_value).lower()
    query_str = str(query_value).lower()
    if operator == 'contains':
        return query_str in db_str
    return query_str == db_str


def required_form_status(content_type_id, object_ids):
    required = list(EntityMetaDataRegistry.objects.filter(
        target_table_id=content_type_id, is_active=True, is_required=True
    ).select_related('allowed_category').order_by('allowed_category__name'))
    result = {'required': [{'id': r.allowed_category_id, 'name': r.allowed_category.name} for r in required],
              'missing': {}}
    if not required:
        return result
    ids = [number for number in (parse_id(value) for value in object_ids) if number is not None]
    present = defaultdict(set)
    for object_id, category_id in MetaDataGroupInstance.objects.filter(
            content_type_id=content_type_id, object_id__in=ids).values_list('object_id', 'group__category_id'):
        present[object_id].add(category_id)
    for object_id in ids:
        gaps = [r.allowed_category.name for r in required if r.allowed_category_id not in present[object_id]]
        if gaps:
            result['missing'][str(object_id)] = gaps
    return result


class TableFormsExportView(APIView):

    @property
    def permission_area(self):
        return MODEL_AREAS.get(str(self.request.query_params.get('model') or '').lower(), 'metadata')

    def get(self, request):
        from eeg_api.services.csv_output import csv_response, csv_text
        from eeg_api.services.export import DELIMITERS
        from eeg_api.services.import_result import ImportOptionError
        from eeg_api.services.table_forms import export_table_forms
        try:
            name, header, rows = export_table_forms(request.query_params.get('model'), request.query_params.get('group_id'))
        except ImportOptionError as exc:
            return Response({'error_code': 'IMPORT_OPTIONS', 'code': exc.code, 'params': exc.params, 'detail': str(exc)},
                            status=status.HTTP_400_BAD_REQUEST)
        delimiter = DELIMITERS.get(request.query_params.get('delimiter', 'semicolon'), ';')
        return csv_response(name, csv_text(header, rows, delimiter))
