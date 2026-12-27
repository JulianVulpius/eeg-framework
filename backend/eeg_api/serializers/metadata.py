import math

from django.contrib.contenttypes.models import ContentType
from rest_framework import serializers

from eeg_api.models.metadata import (
    MANUAL_METADATA_TABLES, EntityMetaDataRegistry, MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition,
    MetaDataGroupInstance, MetaDataValue,
)
from eeg_api.query_params import parse_id
from eeg_api.same_text import is_taken
from eeg_api.serializers.fields import CreatorField, FixedFieldsMixin, given_or_saved
from eeg_api.services.accounts.audit_log import log_changed_answers
from eeg_api.services.forms.answer_values import upsert_metadata_values
from eeg_api.services.forms.conditions import ConditionError, check_circles, clean_condition, follow_renamed_options

WITH_OPTIONS = (MetaDataDefinition.DataType.CHOICE, MetaDataDefinition.DataType.RANKING, MetaDataDefinition.DataType.MULTI_CHOICE)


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
        types = MetaDataDefinition.DataType
        data_type = given_or_saved(self, attrs, 'expected_data_type', types.STRING)
        self._empty_what_the_type_has_not(attrs, data_type)
        self._check_limits(attrs)
        if data_type == types.SCALE:
            self._check_scale(attrs)
        if data_type in WITH_OPTIONS:
            self._check_options(attrs)
        if data_type == types.MULTI_CHOICE:
            self._check_number_of_choices(attrs)
            self._check_exclusive_options(attrs)
        return attrs

    def update(self, instance, validated_data):
        before = list(instance.choices or [])
        definition = super().update(instance, validated_data)
        follow_renamed_options(definition, before)
        return definition

    @staticmethod
    def _empty_what_the_type_has_not(attrs, data_type):
        types = MetaDataDefinition.DataType
        if data_type not in (types.INTEGER, types.FLOAT, types.SCALE, types.MULTI_CHOICE):
            attrs.update(min_value=None, max_value=None)
        if data_type != types.STRING:
            attrs['max_length'] = None
        if data_type not in WITH_OPTIONS:
            attrs['choices'] = []
        if data_type != types.MULTI_CHOICE:
            attrs['exclusive_choices'] = []
        if data_type != types.SCALE:
            attrs.update(scale_min_label='', scale_max_label='')

    def _check_limits(self, attrs):
        low, high = given_or_saved(self, attrs, 'min_value'), given_or_saved(self, attrs, 'max_value')
        for name, limit in (('min_value', low), ('max_value', high)):
            if limit is not None and not math.isfinite(limit):
                raise serializers.ValidationError({name: "Value must be a finite number."})
        if low is not None and high is not None and low > high:
            raise serializers.ValidationError({"max_value": "The maximum must not be smaller than the minimum."})

    def _check_scale(self, attrs):
        low, high = given_or_saved(self, attrs, 'min_value'), given_or_saved(self, attrs, 'max_value')
        low, high = 1 if low is None else low, 5 if high is None else high
        if not _is_whole(low) or not _is_whole(high):
            raise serializers.ValidationError({"min_value": "A scale needs whole numbers as ends."})
        if high <= low:
            raise serializers.ValidationError({"max_value": "A scale needs at least two points."})
        if high - low + 1 > self.MAX_SCALE_POINTS:
            raise serializers.ValidationError({"max_value": f"A scale has at most {self.MAX_SCALE_POINTS} points."})
        attrs['min_value'], attrs['max_value'] = int(low), int(high)

    def _check_options(self, attrs):
        choices = self._list_of_options(attrs, 'choices')
        if len(choices) < 2:
            raise serializers.ValidationError({"choices": "At least two options are needed."})
        if len({choice.lower() for choice in choices}) != len(choices):
            raise serializers.ValidationError({"choices": "Every option may appear only once."})
        attrs['choices'] = choices

    def _check_number_of_choices(self, attrs):
        for name in ('min_value', 'max_value'):
            limit = given_or_saved(self, attrs, name)
            if limit is None:
                continue
            if not _is_whole(limit) or limit < 0:
                raise serializers.ValidationError({name: "Enter a whole number of options (0 or more)."})
            if limit > len(attrs['choices']):
                raise serializers.ValidationError({name: "There are fewer options than that."})
            attrs[name] = int(limit)

    def _check_exclusive_options(self, attrs):
        exclusive = self._list_of_options(attrs, 'exclusive_choices')
        unknown = [choice for choice in exclusive if choice not in attrs['choices']]
        if unknown:
            raise serializers.ValidationError(
                {"exclusive_choices": f"Not an option of this question: {', '.join(unknown)}."})
        if exclusive and len(set(exclusive)) >= len(attrs['choices']):
            raise serializers.ValidationError({"exclusive_choices": "At least one option must stay combinable."})
        attrs['exclusive_choices'] = [choice for choice in attrs['choices'] if choice in exclusive]

    def _list_of_options(self, attrs, name):
        given = attrs.get(name, getattr(self.instance, name, None) or [])
        if not isinstance(given, list):
            raise serializers.ValidationError({name: "Expected a list of options."})
        texts = [str(option).strip() for option in given]
        return [text for text in texts if text]


def _is_whole(number):
    return float(number) == int(number)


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

    class Meta:
        model = MetaDataGroup
        fields = ['id', 'category', 'name', 'description', 'definitions', 'optional_definitions', 'conditions',
                  'assigned_definitions', 'full_definitions', 'creator']
        validators = []

    def validate_name(self, value):
        if is_taken(MetaDataGroup, 'name', value, apart_from=getattr(self.instance, 'pk', None)):
            raise serializers.ValidationError("A form with this name already exists.")
        return value.strip()

    def validate_definitions(self, value):
        if len(value) != len(set(value)):
            raise serializers.ValidationError("A question can only be used once per form.")
        known = set(
            MetaDataDefinition.objects.filter(id__in=[v for v in value if parse_id(v) is not None]).values_list('id', flat=True)
        )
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
        return list(MetaDataGroupDefinition.objects.filter(group=obj).order_by('order').values_list('definition_id', flat=True))

    def get_full_definitions(self, obj):
        links = list(MetaDataGroupDefinition.objects.filter(group=obj).select_related('definition').order_by('order'))
        present = {link.definition_id for link in links}
        return [{**MetaDataDefinitionSerializer(link.definition).data, 'is_required': link.is_required,
                 'condition': _condition_within(link.condition, present)} for link in links]

    def _write_definitions(self, group, definition_ids, optional_ids, conditions=None):
        optional = set(optional_ids or [])
        if conditions is None:
            conditions = dict(MetaDataGroupDefinition.objects.filter(group=group).values_list('definition_id', 'condition'))
        present = set(definition_ids)
        MetaDataGroupDefinition.objects.filter(group=group).delete()
        for order, definition_id in enumerate(definition_ids, start=1):
            MetaDataGroupDefinition.objects.create(
                group=group, definition_id=definition_id, order=order, is_required=definition_id not in optional,
                condition=_condition_within(conditions.get(definition_id), present))

    def create(self, validated_data):
        definitions_data = validated_data.pop('definitions', [])
        optional_data = validated_data.pop('optional_definitions', [])
        conditions = validated_data.pop('conditions', {})
        group = super().create(validated_data)
        self._write_definitions(group, definitions_data, optional_data, conditions)
        return group

    def update(self, instance, validated_data):
        definitions_data = validated_data.pop('definitions', None)
        optional_data = validated_data.pop('optional_definitions', None)
        conditions = validated_data.pop('conditions', None)
        instance = super().update(instance, validated_data)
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


def _condition_within(condition, question_ids):
    return condition if (condition or {}).get('question') in question_ids else None


class MetaDataValueSerializer(serializers.ModelSerializer):
    value = serializers.CharField(allow_blank=True, allow_null=True, required=False)

    class Meta:
        model = MetaDataValue
        fields = ['id', 'definition', 'value']
        read_only_fields = ['id']


class MetaDataGroupInstanceSerializer(FixedFieldsMixin, serializers.ModelSerializer):
    fixed_fields = ('group', 'content_type', 'object_id', 'creation_source')

    values = MetaDataValueSerializer(many=True, required=False)

    class Meta:
        model = MetaDataGroupInstance
        fields = ['id', 'group', 'creation_source', 'content_type', 'object_id', 'values', 'created_at']
        read_only_fields = ['created_at']

    def validate(self, attrs):
        attrs = super().validate(attrs)

        content_type, group = given_or_saved(self, attrs, 'content_type'), given_or_saved(self, attrs, 'group')
        if content_type is None:
            return attrs
        self._check_target(content_type, given_or_saved(self, attrs, 'object_id'))
        manual = MetaDataGroupInstance.CreationSource.MANUAL
        if group is not None and given_or_saved(self, attrs, 'creation_source', manual) == manual:
            self._check_allowed(content_type, group)
        return attrs

    @staticmethod
    def _check_target(content_type, object_id):
        if content_type.app_label != 'eeg_api':
            raise serializers.ValidationError({"content_type": "Additional data can only be attached to entries of this app."})
        model = content_type.model_class()
        if model is None:
            raise serializers.ValidationError({"content_type": "Unknown table."})
        if object_id is not None and not model.objects.filter(pk=object_id).exists():
            raise serializers.ValidationError({"object_id": f"{model._meta.verbose_name} #{object_id} does not exist."})

    @staticmethod
    def _check_allowed(content_type, group):
        allowed = EntityMetaDataRegistry.objects.filter(
            target_table=content_type, allowed_category_id=group.category_id, is_active=True)
        if not allowed.exists():
            raise serializers.ValidationError(
                {"group": f"Form '{group.name}' is not allowed for this table (see Questionnaires → Additional forms)."})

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
            changed = upsert_metadata_values(instance, [dict(v) for v in values_data])
            log_changed_answers(self.context.get('request'), instance, changed)
        return instance
