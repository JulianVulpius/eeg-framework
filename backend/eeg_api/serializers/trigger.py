from rest_framework import serializers

from eeg_api.models.trigger import TriggerDefinition, TriggerGroup, TriggerHotkeyMapping, TriggerPair
from eeg_api.serializers.fields import CreatorField


class TriggerDefinitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TriggerDefinition
        fields = ['id', 'name', 'trigger_character']

    def validate_trigger_character(self, value):
        return value.strip()

    def validate(self, attrs):
        value = attrs.get('trigger_character')
        if self.instance is not None and value is not None and value != self.instance.trigger_character:
            for group in self.instance.trigger_groups.all():
                clash = group.triggers.exclude(pk=self.instance.pk).filter(trigger_character=value).first()
                if clash:
                    raise serializers.ValidationError({
                        "trigger_character": f"Value '{value}' is already used by '{clash.name}' in marker group '{group.name}'."
                    })
        return attrs


class TriggerGroupSerializer(serializers.ModelSerializer):
    triggers = serializers.PrimaryKeyRelatedField(
        queryset=TriggerDefinition.objects.all(),
        many=True,
        required=False
    )
    creator = CreatorField()

    class Meta:
        model = TriggerGroup
        fields = ['id', 'name', 'category', 'description', 'triggers', 'default_roles', 'creator']

    def validate_default_roles(self, value):
        if value in (None, ''):
            return {}
        if not isinstance(value, dict):
            raise serializers.ValidationError("Expected {role: marker id}.")
        cleaned = {}
        for role, definition_id in value.items():
            if role not in TriggerGroup.ROLE_KEYS:
                raise serializers.ValidationError(f"Unknown role '{role}'. Roles: {', '.join(TriggerGroup.ROLE_KEYS)}.")
            if definition_id in (None, ''):
                continue
            try:
                cleaned[role] = int(definition_id)
            except (TypeError, ValueError):
                raise serializers.ValidationError(f"Role '{role}' needs a marker id.")
        return cleaned

    def validate(self, attrs):
        roles = attrs.get('default_roles')
        if roles:
            if 'triggers' in attrs:
                allowed = {trigger.pk for trigger in attrs['triggers']}
            elif self.instance is not None:
                allowed = set(self.instance.triggers.values_list('pk', flat=True))
            else:
                allowed = set()
            outside = [role for role, definition_id in roles.items() if definition_id not in allowed]
            if outside:
                raise serializers.ValidationError(
                    {"default_roles": f"Role(s) {', '.join(outside)} use a marker that is not part of this group."}
                )
        return attrs

    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        allowed = set(instance.triggers.values_list('pk', flat=True))
        kept = {role: d for role, d in (instance.default_roles or {}).items() if d in allowed}
        if kept != (instance.default_roles or {}):
            instance.default_roles = kept
            instance.save(update_fields=['default_roles'])
        return instance

    def validate_triggers(self, triggers):
        seen = {}
        for definition in triggers:
            other = seen.get(definition.trigger_character)
            if other is not None and other.pk != definition.pk:
                raise serializers.ValidationError(
                    f"Marker value '{definition.trigger_character}' is used twice "
                    f"('{other.name}' and '{definition.name}'). The recording could not tell them apart."
                )
            seen[definition.trigger_character] = definition
        return triggers


class TriggerPairSerializer(serializers.ModelSerializer):
    class Meta:
        model = TriggerPair
        fields = ['id', 'name', 'start_trigger', 'end_trigger']


class TriggerHotkeyMappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = TriggerHotkeyMapping
        fields = '__all__'

    def validate(self, attrs):
        group = attrs.get('group', getattr(self.instance, 'group', None))
        definition = attrs.get('definition', getattr(self.instance, 'definition', None))
        if group is not None and definition is not None and not group.triggers.filter(pk=definition.pk).exists():
            raise serializers.ValidationError(
                {"definition": f"Marker '{definition.name}' is not part of marker group '{group.name}'."}
            )
        return attrs
