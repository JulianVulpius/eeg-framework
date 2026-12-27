from rest_framework import serializers

from eeg_api.models import EEGChannel, FrequencyBand, Location, Manufacturer
from eeg_api.serializers.fields import given_or_saved


class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = '__all__'


class FrequencyBandSerializer(serializers.ModelSerializer):
    class Meta:
        model = FrequencyBand
        fields = '__all__'

    def validate(self, attrs):
        low, high = (given_or_saved(self, attrs, name) for name in ('low_hz', 'high_hz'))
        if {'low_hz', 'high_hz'} & set(attrs) and not 0 <= low < high:
            raise serializers.ValidationError({'high_hz': "A band starts at 0 Hz or higher and ends above its start."})
        return attrs


class EEGChannelSerializer(serializers.ModelSerializer):
    class Meta:
        model = EEGChannel
        fields = '__all__'


class ManufacturerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Manufacturer
        fields = '__all__'
