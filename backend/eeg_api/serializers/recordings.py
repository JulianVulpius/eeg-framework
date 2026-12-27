from rest_framework import serializers

from eeg_api.models import Component, Recording
from eeg_api.serializers.fields import FixedFieldsMixin, given_or_saved
from eeg_api.services.sessions.snapshots import place_name, snapshot_component


class RecordingSerializer(FixedFieldsMixin, serializers.ModelSerializer):
    fixed_fields = ('session',)

    file_name = serializers.SerializerMethodField()

    class Meta:
        model = Recording
        fields = [
            'id', 'session', 'component', 'repeat', 'slot_label', 'recording_type', 'category',
            'device_instance', 'trigger_group', 'file', 'file_name', 'description', 'created_at', 'metadata',
        ]
        read_only_fields = ['slot_label', 'created_at', 'metadata']

    def get_file_name(self, obj):
        return obj.file.name.rsplit('/', 1)[-1] if obj.file and obj.file.name else ''

    def to_representation(self, obj):
        data = super().to_representation(obj)
        meta = data.get('metadata')
        if isinstance(meta, dict) and isinstance(meta.get('streams'), list):
            data['metadata'] = {**meta, 'streams': [{key: value for key, value in stream.items() if key != 'markers'}
                                                    for stream in meta['streams']]}
        return data

    def validate(self, attrs):
        attrs = super().validate(attrs)
        session = given_or_saved(self, attrs, 'session')
        component = attrs['component'] if 'component' in attrs else Component.objects.filter(
            pk=getattr(self.instance, 'component_id', None)).first()
        device_instance = given_or_saved(self, attrs, 'device_instance')
        recording_type = given_or_saved(self, attrs, 'recording_type', Recording.RecordingType.EEG)
        category = given_or_saved(self, attrs, 'category')

        if device_instance is not None and session is not None and device_instance.session_id != session.id:
            raise serializers.ValidationError({"device_instance": "This device setup belongs to a different session."})

        if recording_type == Recording.RecordingType.GENERIC and category is None:
            raise serializers.ValidationError({"category": "A document needs a category."})
        if recording_type != Recording.RecordingType.GENERIC and category is not None:
            attrs['category'] = None

        if component is not None:
            if component.component_type.identifier != 'RECORDING_UPLOAD':
                raise serializers.ValidationError({"component": "This component is not meant for uploading a recording."})
            repeat = given_or_saved(self, attrs, 'repeat', 0)
            if session is not None and session.snapshot and snapshot_component(session.snapshot, component.id, repeat) is None:
                raise serializers.ValidationError(
                    {"component": "This upload component is not part of the appointment of this session."}
                )
            planned = place_name(session.snapshot, component.id, repeat) if session is not None and session.snapshot else ''
            attrs['slot_label'] = (planned or component.name)[:150]
        return attrs
