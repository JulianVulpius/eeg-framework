import math

from django.core.exceptions import ObjectDoesNotExist
from rest_framework import serializers
from django.contrib.contenttypes.models import ContentType
from eeg_api.query_params import parse_id
from eeg_api.services.conditions import ConditionError, check_circles, clean_condition
from eeg_api.services.utils import upsert_metadata_values
from eeg_api.serializers.fields import CreatorField
from eeg_api.models.metadata import MANUAL_METADATA_TABLES, EntityMetaDataRegistry, MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition, MetaDataValue, MetaDataGroupInstance

class ContentTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentType
        fields = ['id', 'app_label', 'model']

class EntityMetaDataRegistrySerializer(serializers.ModelSerializer):
    class Meta:
        model = EntityMetaDataRegistry
        fields = ['id', 'target_table', 'allowed_category', 'description', 'is_active', 'is_required']

    def validate_target_table(self, value):
        if value.app_label != 'eeg_api' or value.model not in MANUAL_METADATA_TABLES:
            raise serializers.ValidationError(
                f"Forms can only be assigned to: {', '.join(MANUAL_METADATA_TABLES)}."
            )
        return value

class MetaDataDefinitionSerializer(serializers.ModelSerializer):
    creator = CreatorField()

    class Meta:
        model = MetaDataDefinition
        fields = ['id', 'category', 'name', 'description', 'expected_data_type',
                  'min_value', 'max_value', 'max_length', 'choices', 'exclusive_choices', 'scale_min_label',
                  'scale_max_label', 'creator']

    MAX_SCALE_POINTS = 101

    def validate(self, attrs):
        DataType = MetaDataDefinition.DataType
        data_type = attrs.get('expected_data_type', getattr(self.instance, 'expected_data_type', DataType.STRING))
        with_options = (DataType.CHOICE, DataType.RANKING, DataType.MULTI_CHOICE)
        if data_type not in (DataType.INTEGER, DataType.FLOAT, DataType.SCALE, DataType.MULTI_CHOICE):
            attrs['min_value'] = None
            attrs['max_value'] = None
        if data_type != DataType.STRING:
            attrs['max_length'] = None
        if data_type not in with_options:
            attrs['choices'] = []
        if data_type != DataType.MULTI_CHOICE:
            attrs['exclusive_choices'] = []
        if data_type != DataType.SCALE:
            attrs['scale_min_label'] = ''
            attrs['scale_max_label'] = ''

        low = attrs.get('min_value', getattr(self.instance, 'min_value', None))
        high = attrs.get('max_value', getattr(self.instance, 'max_value', None))
        for name, limit in (('min_value', low), ('max_value', high)):
            if limit is not None and not math.isfinite(limit):
                raise serializers.ValidationError({name: "Value must be a finite number."})
        if low is not None and high is not None and low > high:
            raise serializers.ValidationError({"max_value": "The maximum must not be smaller than the minimum."})

        if data_type == DataType.SCALE:
            low = 1 if low is None else low
            high = 5 if high is None else high
            if float(low) != int(low) or float(high) != int(high):
                raise serializers.ValidationError({"min_value": "A scale needs whole numbers as ends."})
            if high <= low:
                raise serializers.ValidationError({"max_value": "A scale needs at least two points."})
            if high - low + 1 > self.MAX_SCALE_POINTS:
                raise serializers.ValidationError({"max_value": f"A scale has at most {self.MAX_SCALE_POINTS} points."})
            attrs['min_value'], attrs['max_value'] = int(low), int(high)

        if data_type in with_options:
            raw = attrs.get('choices', getattr(self.instance, 'choices', []) or [])
            if not isinstance(raw, list):
                raise serializers.ValidationError({"choices": "Expected a list of options."})
            choices = [str(c).strip() for c in raw if str(c).strip()]
            if len(choices) < 2:
                raise serializers.ValidationError({"choices": "At least two options are needed."})
            if len({c.lower() for c in choices}) != len(choices):
                raise serializers.ValidationError({"choices": "Every option may appear only once."})
            attrs['choices'] = choices

        if data_type == DataType.MULTI_CHOICE:
            for key in ('min_value', 'max_value'):
                value = attrs.get(key, getattr(self.instance, key, None))
                if value is None:
                    continue
                if float(value) != int(value) or value < 0:
                    raise serializers.ValidationError({key: "Enter a whole number of options (0 or more)."})
                if value > len(attrs['choices']):
                    raise serializers.ValidationError({key: "There are fewer options than that."})
                attrs[key] = int(value)
            raw = attrs.get('exclusive_choices', getattr(self.instance, 'exclusive_choices', []) or [])
            if not isinstance(raw, list):
                raise serializers.ValidationError({"exclusive_choices": "Expected a list of options."})
            exclusive = [str(c).strip() for c in raw if str(c).strip()]
            unknown = [c for c in exclusive if c not in attrs['choices']]
            if unknown:
                raise serializers.ValidationError(
                    {"exclusive_choices": f"Not an option of this question: {', '.join(unknown)}."})
            if exclusive and len(set(exclusive)) >= len(attrs['choices']):
                raise serializers.ValidationError(
                    {"exclusive_choices": "At least one option must stay combinable."})
            attrs['exclusive_choices'] = [c for c in attrs['choices'] if c in exclusive]
        return attrs

class MetaDataGroupSerializer(serializers.ModelSerializer):
    definitions = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False
    )
    optional_definitions = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False
    )
    conditions = serializers.DictField(
        child=serializers.JSONField(allow_null=True),
        write_only=True,
        required=False
    )
    assigned_definitions = serializers.SerializerMethodField(read_only=True)

    full_definitions = serializers.SerializerMethodField(read_only=True)
    creator = CreatorField()

    def validate_name(self, value):
        query = MetaDataGroup.objects.filter(name__iexact=value.strip())
        if self.instance:
            query = query.exclude(pk=self.instance.pk)
        if query.exists():
            raise serializers.ValidationError("A form with this name already exists.")
        return value.strip()

    class Meta:
        model = MetaDataGroup
        fields = ['id', 'category', 'name', 'description', 'definitions', 'optional_definitions', 'conditions',
                  'assigned_definitions', 'full_definitions', 'creator']
        validators = []

    def validate_definitions(self, value):
        if len(value) != len(set(value)):
            raise serializers.ValidationError("A question can only be used once per form.")
        known = set(MetaDataDefinition.objects.filter(id__in=[v for v in value if parse_id(v) is not None]).values_list('id', flat=True))
        unknown = [str(v) for v in value if v not in known]
        if unknown:
            raise serializers.ValidationError(f"Unknown questions: {', '.join(unknown)}.")
        return value

    def validate(self, attrs):
        given = attrs.get('conditions')
        if given is None:
            return attrs
        ids = attrs.get('definitions')
        if ids is None:
            ids = list(MetaDataGroupDefinition.objects.filter(group=self.instance).values_list('definition_id', flat=True)) \
                if self.instance else []
        by_id = MetaDataDefinition.objects.in_bulk(ids)
        try:
            cleaned = {parse_id(key): clean_condition(value, parse_id(key), by_id) for key, value in given.items()
                       if parse_id(key) in by_id}
            check_circles(cleaned)
        except ConditionError as exc:
            raise serializers.ValidationError({"conditions": str(exc)})
        attrs['conditions'] = cleaned
        return attrs

    def get_assigned_definitions(self, obj):
        mgds = MetaDataGroupDefinition.objects.filter(group=obj).order_by('order')
        return [mgd.definition.id for mgd in mgds]

    def get_full_definitions(self, obj):
        mgds = list(MetaDataGroupDefinition.objects.filter(group=obj).select_related('definition').order_by('order'))
        present = {mgd.definition_id for mgd in mgds}
        result = []
        for mgd in mgds:
            data = dict(MetaDataDefinitionSerializer(mgd.definition).data)
            data['is_required'] = mgd.is_required
            data['condition'] = mgd.condition if (mgd.condition or {}).get('question') in present else None
            result.append(data)
        return result

    def _write_definitions(self, group, definition_ids, optional_ids, conditions=None):
        optional = set(optional_ids or [])
        if conditions is None:
            conditions = dict(MetaDataGroupDefinition.objects.filter(group=group).values_list('definition_id', 'condition'))
        present = set(definition_ids)
        MetaDataGroupDefinition.objects.filter(group=group).delete()
        for index, def_id in enumerate(definition_ids):
            MetaDataGroupDefinition.objects.create(
                group=group, definition_id=def_id, order=index + 1, is_required=def_id not in optional,
                condition=conditions.get(def_id) if (conditions.get(def_id) or {}).get('question') in present else None
            )

    def create(self, validated_data):
        definitions_data = validated_data.pop('definitions', [])
        optional_data = validated_data.pop('optional_definitions', [])
        conditions = validated_data.pop('conditions', {})
        group = MetaDataGroup.objects.create(**validated_data)
        self._write_definitions(group, definitions_data, optional_data, conditions)
        return group

    def update(self, instance, validated_data):
        definitions_data = validated_data.pop('definitions', None)
        optional_data = validated_data.pop('optional_definitions', None)
        conditions = validated_data.pop('conditions', None)
        instance.name = validated_data.get('name', instance.name)
        instance.category = validated_data.get('category', instance.category)
        instance.description = validated_data.get('description', instance.description)
        instance.save()

        if definitions_data is not None:
            if optional_data is None:
                optional_data = list(MetaDataGroupDefinition.objects.filter(
                    group=instance, is_required=False).values_list('definition_id', flat=True))
            self._write_definitions(instance, definitions_data, optional_data, conditions)
            return instance
        links = MetaDataGroupDefinition.objects.filter(group=instance)
        if optional_data is not None:
            links.update(is_required=True)
            links.filter(definition_id__in=optional_data).update(is_required=False)
        if conditions is not None:
            links.update(condition=None)
            for definition_id, condition in conditions.items():
                links.filter(definition_id=definition_id).update(condition=condition)
        return instance

class MetaDataValueSerializer(serializers.ModelSerializer):
    value = serializers.CharField(allow_blank=True, allow_null=True, required=False)

    class Meta:
        model = MetaDataValue
        fields = ['id', 'definition', 'value']
        read_only_fields = ['id']


class MetaDataGroupInstanceSerializer(serializers.ModelSerializer):
    values = MetaDataValueSerializer(many=True, required=False)

    class Meta:
        model = MetaDataGroupInstance
        fields = ['id', 'group', 'creation_source', 'content_type', 'object_id', 'values', 'created_at']
        read_only_fields = ['created_at']

    def validate(self, attrs):
        content_type = attrs.get('content_type', getattr(self.instance, 'content_type', None))
        object_id = attrs.get('object_id', getattr(self.instance, 'object_id', None))
        group = attrs.get('group', getattr(self.instance, 'group', None))
        source = attrs.get('creation_source', getattr(self.instance, 'creation_source', MetaDataGroupInstance.CreationSource.MANUAL))

        if content_type is not None:
            if content_type.app_label != 'eeg_api':
                raise serializers.ValidationError({"content_type": "Additional data can only be attached to entries of this app."})
            model = content_type.model_class()
            if model is None:
                raise serializers.ValidationError({"content_type": "Unknown table."})
            if object_id is not None:
                try:
                    model.objects.get(pk=object_id)
                except ObjectDoesNotExist:
                    raise serializers.ValidationError({"object_id": f"{model._meta.verbose_name} #{object_id} does not exist."})

        if source == MetaDataGroupInstance.CreationSource.MANUAL and content_type is not None and group is not None:
            allowed = EntityMetaDataRegistry.objects.filter(
                target_table=content_type, allowed_category_id=group.category_id, is_active=True
            ).exists()
            if not allowed:
                raise serializers.ValidationError(
                    {"group": f"Form '{group.name}' is not allowed for this table (see Questionnaires → Additional forms)."}
                )
        return attrs

    def create(self, validated_data):
        values_data = validated_data.pop('values', None)
        instance = super().create(validated_data)
        if values_data:
            upsert_metadata_values(instance, [dict(v) for v in values_data])
        return instance

    def update(self, instance, validated_data):
        values_data = validated_data.pop('values', None)

        instance = super().update(instance, validated_data)

        if values_data is not None:
            upsert_metadata_values(instance, [dict(v) for v in values_data])
        return instance
