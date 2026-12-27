import math

from rest_framework import serializers

from eeg_api.models import BiosignalSample, BiosignalStream, Modality
from eeg_api.serializers.fields import FixedFieldsMixin, given_or_saved
from eeg_api.services.sessions.session_service import device_label
from eeg_api.services.signals.biosignal import stream_summary

MAX_SAMPLES_PER_REQUEST = 5000


class ModalitySerializer(serializers.ModelSerializer):
    stream_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Modality
        fields = ['id', 'name', 'identifier', 'unit', 'description', 'stream_count']

    def validate_identifier(self, value):
        return value.strip().upper()


class BiosignalStreamSerializer(FixedFieldsMixin, serializers.ModelSerializer):
    fixed_fields = ('session', 'modality')

    modality_name = serializers.CharField(source='modality.name', read_only=True)
    modality_identifier = serializers.CharField(source='modality.identifier', read_only=True)
    device_name = serializers.SerializerMethodField()
    summary = serializers.SerializerMethodField()

    class Meta:
        model = BiosignalStream
        fields = [
            'id', 'session', 'modality', 'modality_name', 'modality_identifier',
            'device_instance', 'device_name', 'source', 'unit', 'clock_reference',
            'started_at', 'ended_at', 'notes', 'summary',
        ]
        read_only_fields = ['ended_at']
        extra_kwargs = {
            'started_at': {'required': False},
            'unit': {'required': False},
        }

    def get_device_name(self, obj):
        return device_label(obj.device_instance) if obj.device_instance_id else None

    def get_summary(self, obj):
        return stream_summary(obj)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        device = attrs.get('device_instance')
        session = given_or_saved(self, attrs, 'session')
        if device is not None and session is not None and device.session_id not in (None, session.id):
            raise serializers.ValidationError({'device_instance': 'This device setup belongs to another session.'})
        return attrs

    def create(self, validated_data):
        if not validated_data.get('unit'):
            validated_data['unit'] = validated_data['modality'].unit
        return super().create(validated_data)


class BiosignalSampleSerializer(serializers.ModelSerializer):
    class Meta:
        model = BiosignalSample
        fields = ['timestamp', 'value', 'device_timestamp']
        extra_kwargs = {'device_timestamp': {'required': False}}

    def validate_value(self, value):
        if not math.isfinite(value):
            raise serializers.ValidationError('Value must be a finite number.')
        return value
