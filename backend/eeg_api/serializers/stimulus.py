import math

from rest_framework import serializers

from eeg_api.models.stimulus import Playlist, PlaylistStimulus, Stimulus
from eeg_api.serializers.fields import AUDIT_FIELDS, CreatorField
from eeg_api.serializers.ordered_parts import OrderedPartsMixin


class StimulusSerializer(serializers.ModelSerializer):
    creator = CreatorField()

    class Meta:
        model = Stimulus
        fields = '__all__'
        read_only_fields = AUDIT_FIELDS

    def validate_trigger_code(self, value):
        return (value or '').strip()

    def validate_duration(self, value):
        if value is not None and not math.isfinite(value):
            raise serializers.ValidationError("Value must be a finite number.")
        if value is not None and value < 0:
            raise serializers.ValidationError("Duration cannot be negative.")
        return round(value, 3) if value is not None else None


class PlaylistSerializer(OrderedPartsMixin, serializers.ModelSerializer):
    parts_field, link_model, owner_name, part_name = 'stimuli', PlaylistStimulus, 'playlist', 'stimulus'

    stimuli = serializers.PrimaryKeyRelatedField(queryset=Stimulus.objects.all(), many=True, required=False)
    creator = CreatorField()

    class Meta:
        model = Playlist
        fields = ['id', 'name', 'category', 'description', 'stimuli', 'creator']

    def validate(self, attrs):
        stimuli = attrs.get('stimuli')
        if (self.instance is None and not stimuli) or (stimuli is not None and len(stimuli) == 0):
            raise serializers.ValidationError({"stimuli": "A playlist needs at least one stimulus."})
        return attrs
