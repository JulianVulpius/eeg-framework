import math

from rest_framework import serializers
from eeg_api.serializers.fields import AUDIT_FIELDS, CreatorField
from eeg_api.models.stimulus import Stimulus, Playlist, PlaylistStimulus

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


class PlaylistSerializer(serializers.ModelSerializer):
    stimuli = serializers.PrimaryKeyRelatedField(
        queryset=Stimulus.objects.all(),
        many=True,
        required=False
    )
    creator = CreatorField()

    class Meta:
        model = Playlist
        fields = ['id', 'name', 'category', 'description', 'stimuli', 'creator']

    def validate(self, attrs):
        stimuli = attrs.get('stimuli')
        if (self.instance is None and not stimuli) or (stimuli is not None and len(stimuli) == 0):
            raise serializers.ValidationError({"stimuli": "A playlist needs at least one stimulus."})
        return attrs

    def create(self, validated_data):
        stimuli_data = validated_data.pop('stimuli', [])
        playlist = Playlist.objects.create(**validated_data)
        for index, stimulus in enumerate(stimuli_data):
            PlaylistStimulus.objects.create(
                playlist=playlist,
                stimulus=stimulus,
                order=index + 1
            )
        return playlist

    def update(self, instance, validated_data):
        stimuli_data = validated_data.pop('stimuli', None)
        instance = super().update(instance, validated_data)

        if stimuli_data is not None:
            PlaylistStimulus.objects.filter(playlist=instance).delete()
            for index, stimulus in enumerate(stimuli_data):
                PlaylistStimulus.objects.create(
                    playlist=instance,
                    stimulus=stimulus,
                    order=index + 1
                )

        return instance
