from rest_framework import serializers

from eeg_api.models import PresentationRun, TriggerEvent
from eeg_api.serializers.fields import FixedFieldsMixin


class TriggerEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = TriggerEvent
        fields = [
            'sequence', 'kind', 'trigger_value', 'message', 'status', 'client_time',
            'run_elapsed_s', 'roundtrip_ms', 'engine_wall_ns', 'lsl_time', 'error', 'is_warning',
        ]
        extra_kwargs = {
            'trigger_value': {'allow_blank': True, 'required': False},
            'message': {'allow_blank': True, 'required': False},
            'status': {'allow_blank': True, 'required': False},
            'engine_wall_ns': {'allow_blank': True, 'required': False, 'allow_null': True},
            'lsl_time': {'required': False, 'allow_null': True},
            'error': {'allow_blank': True, 'required': False, 'allow_null': True},
        }

    def validate_engine_wall_ns(self, value):
        return '' if value is None else str(value)

    def validate_error(self, value):
        return value or ''


class PresentationRunSerializer(FixedFieldsMixin, serializers.ModelSerializer):
    fixed_fields = ('session',)

    trigger_count = serializers.SerializerMethodField()
    problem_count = serializers.SerializerMethodField()

    class Meta:
        model = PresentationRun
        fields = [
            'id', 'session', 'component_id', 'repeat', 'playlist', 'trigger_group', 'playlist_name', 'settings', 'udp_target',
            'status', 'started_at', 'ended_at', 'trigger_count', 'problem_count',
        ]
        read_only_fields = ['status', 'ended_at']
        extra_kwargs = {
            'started_at': {'required': False},
        }

    def get_trigger_count(self, obj):
        value = getattr(obj, 'trigger_count', None)
        return value if value is not None else obj.events.filter(kind=TriggerEvent.Kind.TRIGGER).count()

    def get_problem_count(self, obj):
        value = getattr(obj, 'problem_count', None)
        if value is not None:
            return value
        return obj.events.filter(kind=TriggerEvent.Kind.TRIGGER).exclude(status='confirmed').count()
