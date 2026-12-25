from rest_framework import serializers

from eeg_api.models import (
    Event,
    EventGroup,
    EventGroupPageGroup,
    EventSubjectAssignment,
    Location,
    PageGroup,
    Session,
    SubjectProfile,
)
from eeg_api.serializers.fields import PlausibleDateTimeField
from eeg_api.services.accounts import display_name
from eeg_api.services.take_home import public_state


class SessionSerializer(serializers.ModelSerializer):
    event = serializers.ReadOnlyField(source='event_id')
    event_group = serializers.ReadOnlyField(source='event_group_id')
    page_group = serializers.ReadOnlyField(source='page_group_id')
    phase_order = serializers.ReadOnlyField(source='phase.order')
    event_group_name = serializers.ReadOnlyField(source='phase.event_group.name')
    event_name = serializers.ReadOnlyField(source='phase.event_group.event.name')
    page_group_name = serializers.ReadOnlyField(source='phase.page_group.name')
    subject_identifier = serializers.ReadOnlyField(source='subject.identifier')
    has_snapshot = serializers.SerializerMethodField()
    performed_by = serializers.SerializerMethodField()
    subject_has_account = serializers.SerializerMethodField()
    take_home = serializers.SerializerMethodField()

    class Meta:
        model = Session
        fields = [
            'id', 'subject', 'phase', 'event', 'event_group', 'page_group', 'phase_order',
            'start_datetime', 'location', 'subject_identifier', 'event_name', 'event_group_name',
            'page_group_name', 'has_snapshot', 'notes', 'created_at', 'performed_by',
            'subject_entry', 'subject_has_account', 'take_home', 'finished_at',
        ]
        read_only_fields = ['subject', 'phase', 'created_at', 'finished_at']

    def get_has_snapshot(self, obj):
        return bool(obj.snapshot)

    def get_performed_by(self, obj):
        return display_name(obj.created_by)

    def get_subject_has_account(self, obj):
        return obj.subject.user_id is not None

    def get_take_home(self, obj):
        return public_state(obj)


class SessionLaunchSerializer(serializers.Serializer):
    phase = serializers.PrimaryKeyRelatedField(queryset=EventGroupPageGroup.objects.all(), required=False)
    event = serializers.PrimaryKeyRelatedField(queryset=Event.objects.all(), required=False)
    event_group = serializers.PrimaryKeyRelatedField(queryset=EventGroup.objects.all(), required=False)
    page_group = serializers.PrimaryKeyRelatedField(queryset=PageGroup.objects.all(), required=False)
    subject = serializers.PrimaryKeyRelatedField(queryset=SubjectProfile.objects.all())
    location = serializers.PrimaryKeyRelatedField(
        queryset=Location.objects.all(), required=False, allow_null=True
    )
    start_datetime = PlausibleDateTimeField(required=False, allow_null=True)
    subject_entry = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs):
        subject = attrs['subject']
        phase = attrs.get('phase')

        if phase is None:
            event_group, page_group = attrs.get('event_group'), attrs.get('page_group')
            if event_group is None or page_group is None:
                raise serializers.ValidationError({"phase": "Provide 'phase' or 'event_group' and 'page_group'."})
            event = attrs.get('event')
            if event is not None and event_group.event_id != event.id:
                raise serializers.ValidationError({"event_group": "This group does not belong to the chosen study."})
            phase = EventGroupPageGroup.objects.filter(event_group=event_group, page_group=page_group).first()
            if phase is None:
                raise serializers.ValidationError({"page_group": "This appointment is not part of the chosen group."})
        elif attrs.get('event_group') and attrs['event_group'].id != phase.event_group_id:
            raise serializers.ValidationError({"event_group": "The appointment belongs to a different group."})

        if not EventSubjectAssignment.objects.filter(
                event_id=phase.event_group.event_id, subject=subject, group_id=phase.event_group_id).exists():
            raise serializers.ValidationError({"subject": "The subject is not in the chosen group."})

        attrs['phase'] = phase
        return attrs
