from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from eeg_api.permissions import LEVEL_RANK, LEVELS, STUDY_AREAS, level_in_scope
from eeg_api.serializers.fields import CreatorField
from eeg_api.serializers.media import MediaAssetSerializer
from eeg_api.services.accounts import display_name
from eeg_api.models import (
    Event,
    EventGallery,
    PageGroup,
    DeviceModel,
    EventPageGroup,
    Session,
    EventRole,
    EventGroup,
    EventSubjectAssignment,
    EventStaffAssignment,
    EventDeviceModel,
    EventGroupPageGroup,
    EventGroupPageGroupDevice,
    DeviceModelEEGChannel,
)


class EventSerializer(serializers.ModelSerializer):
    page_groups = serializers.PrimaryKeyRelatedField(
        queryset=PageGroup.objects.all(),
        many=True,
        required=False
    )
    devices = serializers.PrimaryKeyRelatedField(
        queryset=DeviceModel.objects.all(),
        many=True,
        required=False,
        write_only=True
    )
    session_locations = serializers.SerializerMethodField()
    creator = CreatorField()

    class Meta:
        model = Event
        fields = [
            'id', 'name', 'category', 'description', 'location',
            'event_start', 'event_end', 'page_groups', 'devices',
            'session_locations', 'logo', 'poster', 'show_poster_in_runner', 'is_practice', 'creator'
        ]
        read_only_fields = ['is_practice']

    def validate(self, attrs):
        start, end = (attrs.get(field, getattr(self.instance, field, None)) for field in ('event_start', 'event_end'))
        if start and end and timezone.localdate(end) < timezone.localdate(start) and {'event_start', 'event_end'} & set(attrs):
            raise serializers.ValidationError({'event_end': "The study ends before it begins."})
        return attrs

    def get_session_locations(self, obj):
        return list(
            Session.objects.filter(phase__event_group__event=obj, location__isnull=False)
            .values_list('location_id', flat=True).distinct()
        )

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        ret['devices'] = list(instance.device_pool.values_list('device_model_id', flat=True))
        return ret

    def create(self, validated_data):
        page_groups_data = validated_data.pop('page_groups', [])
        devices_data = validated_data.pop('devices', [])

        event = Event.objects.create(**validated_data)

        for page_group in page_groups_data:
            EventPageGroup.objects.create(event=event, page_group=page_group)

        for device in devices_data:
            EventDeviceModel.objects.create(event=event, device_model=device)

        return event

    def update(self, instance, validated_data):
        page_groups_data = validated_data.pop('page_groups', None)
        devices_data = validated_data.pop('devices', None)

        instance = super().update(instance, validated_data)

        if page_groups_data is not None:
            current_pg_ids = set(EventPageGroup.objects.filter(event=instance).values_list('page_group_id', flat=True))
            new_pg_ids = set(pg.id for pg in page_groups_data)

            to_remove_pg = current_pg_ids - new_pg_ids
            if to_remove_pg:
                EventGroupPageGroup.objects.filter(
                    event_group__event=instance, page_group_id__in=to_remove_pg
                ).delete()
                EventPageGroup.objects.filter(event=instance, page_group_id__in=to_remove_pg).delete()

            to_add_pg = new_pg_ids - current_pg_ids
            for pg_id in to_add_pg:
                pg_instance = next(p for p in page_groups_data if p.id == pg_id)
                EventPageGroup.objects.create(event=instance, page_group=pg_instance)

        if devices_data is not None:
            current_device_ids = set(EventDeviceModel.objects.filter(event=instance).values_list('device_model_id', flat=True))
            new_device_ids = set(dev.id for dev in devices_data)

            to_remove_dev = current_device_ids - new_device_ids
            if to_remove_dev:
                EventDeviceModel.objects.filter(event=instance, device_model_id__in=to_remove_dev).delete()

            to_add_dev = new_device_ids - current_device_ids
            for dev_id in to_add_dev:
                dev_instance = next(d for d in devices_data if d.id == dev_id)
                EventDeviceModel.objects.create(event=instance, device_model=dev_instance)

        return instance

class FixedStudyMixin:

    def validate_event(self, event):
        if self.instance is not None and event != self.instance.event:
            raise ValidationError('An entry stays in its study.')
        return event


class EventGallerySerializer(FixedStudyMixin, serializers.ModelSerializer):
    media_asset_details = MediaAssetSerializer(source='media', read_only=True)

    class Meta:
        model = EventGallery
        fields = ['id', 'event', 'media', 'media_asset_details', 'display_order']
        extra_kwargs = {'display_order': {'required': False}}

def _check_not_above_own(request, levels, scope):
    if request is None:
        return
    for area, level in levels.items():
        own = level_in_scope(request.user, area, scope, everybody=True)
        if LEVEL_RANK[level] > LEVEL_RANK[own]:
            raise ValidationError({'permissions': [
                f"You cannot give '{area}: {level}'. Your own level in this study is '{own}'."]})


class EventRoleSerializer(FixedStudyMixin, serializers.ModelSerializer):
    staff_count = serializers.SerializerMethodField()

    class Meta:
        model = EventRole
        fields = ['id', 'event', 'name', 'description', 'permissions', 'staff_count']

    def get_staff_count(self, obj):
        return obj.assignments.count()

    def validate_permissions(self, value):
        if value in (None, '', []):
            return {}
        if not isinstance(value, dict):
            raise ValidationError('Expected {area: level}.')
        clean = {}
        for area, level in value.items():
            if area not in STUDY_AREAS:
                raise ValidationError(f"A study role can only give rights for {', '.join(STUDY_AREAS)}.")
            if level not in LEVELS:
                raise ValidationError(f"Unknown level '{level}'.")
            if level != 'none':
                clean[area] = level
        return clean

    def validate(self, attrs):
        event = attrs.get('event') or getattr(self.instance, 'event', None)
        if event is not None and 'permissions' in attrs:
            _check_not_above_own(self.context.get('request'), attrs['permissions'], (event.id, None))
        return attrs

class EventGroupSerializer(FixedStudyMixin, serializers.ModelSerializer):
    page_groups = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=PageGroup.objects.all(),
        required=False
    )
    phases = serializers.SerializerMethodField()

    class Meta:
        model = EventGroup
        fields = ['id', 'event', 'name', 'description', 'page_groups', 'phases']

    def get_phases(self, obj):
        return [
            {"id": phase.id, "page_group": phase.page_group_id, "order": phase.order}
            for phase in EventGroupPageGroup.objects.filter(event_group=obj).order_by('order', 'id')
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['page_groups'] = [phase['page_group'] for phase in data['phases']]
        return data

    def validate(self, attrs):
        event = attrs.get('event', getattr(self.instance, 'event', None))
        page_groups = attrs.get('page_groups')
        if page_groups is not None:
            ids = [pg.id for pg in page_groups]
            if len(ids) != len(set(ids)):
                raise ValidationError({"page_groups": "An appointment can only be added once per group."})
            if event is not None:
                allowed = set(EventPageGroup.objects.filter(event=event).values_list('page_group_id', flat=True))
                missing = [pg.name for pg in page_groups if pg.id not in allowed]
                if missing:
                    raise ValidationError(
                        {"page_groups": f"Not among the appointments of the study: {', '.join(missing)}."}
                    )
        return attrs

    def _sync_phases(self, group, page_groups):
        wanted = [pg.id for pg in page_groups]
        EventGroupPageGroup.objects.filter(event_group=group).exclude(page_group_id__in=wanted).delete()
        existing = {p.page_group_id: p for p in EventGroupPageGroup.objects.filter(event_group=group)}
        for position, pg_id in enumerate(wanted, start=1):
            phase = existing.get(pg_id)
            if phase is None:
                EventGroupPageGroup.objects.create(event_group=group, page_group_id=pg_id, order=position)
            elif phase.order != position:
                phase.order = position
                phase.save(update_fields=['order'])

    def create(self, validated_data):
        page_groups = validated_data.pop('page_groups', [])
        group = EventGroup.objects.create(**validated_data)
        self._sync_phases(group, page_groups)
        return group

    def update(self, instance, validated_data):
        page_groups = validated_data.pop('page_groups', None)
        instance = super().update(instance, validated_data)
        if page_groups is not None:
            self._sync_phases(instance, page_groups)
        return instance

class EventSubjectAssignmentSerializer(FixedStudyMixin, serializers.ModelSerializer):
    session_count = serializers.SerializerMethodField()

    class Meta:
        model = EventSubjectAssignment
        fields = '__all__'
        validators = []

    def get_session_count(self, obj):
        annotated = getattr(obj, 'session_count', None)
        if annotated is not None:
            return annotated
        if not obj.group_id:
            return 0
        return Session.objects.filter(subject_id=obj.subject_id, phase__event_group_id=obj.group_id).count()

class EventStaffAssignmentSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()
    username = serializers.ReadOnlyField(source='user.username')

    class Meta:
        model = EventStaffAssignment
        fields = ['id', 'user', 'user_name', 'username', 'role', 'event_group', 'valid_until']

    def get_user_name(self, obj):
        return display_name(obj.user)

    def validate(self, attrs):
        role = attrs.get('role') or getattr(self.instance, 'role', None)
        group = attrs.get('event_group', getattr(self.instance, 'event_group', None))
        user = attrs.get('user') or getattr(self.instance, 'user', None)
        if role is not None and group is not None and group.event_id != role.event_id:
            raise ValidationError({'event_group': ['The group belongs to a different study.']})
        if user is not None and not user.is_active:
            raise ValidationError({'user': ['This account is deactivated.']})
        if role is not None:
            from eeg_api.permissions import clean_study_levels
            _check_not_above_own(self.context.get('request'), clean_study_levels(role.permissions),
                                 (role.event_id, group.id if group is not None else None))
        qs = EventStaffAssignment.objects.filter(user=user, role=role, event_group=group)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if user is not None and role is not None and qs.exists():
            raise ValidationError({'user': ['This account already has this role here.']})
        return attrs

class EventDeviceModelSerializer(FixedStudyMixin, serializers.ModelSerializer):
    device_name = serializers.ReadOnlyField(source='device_model.name')

    class Meta:
        model = EventDeviceModel
        fields = ['id', 'event', 'device_model', 'device_name']

class EventGroupPageGroupDeviceSerializer(serializers.ModelSerializer):
    in_use = serializers.IntegerField(read_only=True, default=0)
    device_name = serializers.ReadOnlyField(source='device_from_pool.device_model.name')
    device_model_id = serializers.ReadOnlyField(source='device_from_pool.device_model.id')
    page_group_id = serializers.ReadOnlyField(source='phase.page_group.id')
    channel_positions = serializers.SerializerMethodField()

    event_group_id = serializers.IntegerField(write_only=True, required=False)
    target_page_group_id = serializers.IntegerField(write_only=True, required=False)
    master_device_id = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = EventGroupPageGroupDevice
        fields = [
            'id', 'phase', 'page_group_id', 'device_from_pool', 'device_name', 'device_model_id',
            'metadata_instance', 'expected_channels', 'channel_positions', 'in_use',
            'event_group_id', 'target_page_group_id', 'master_device_id'
        ]
        read_only_fields = ['metadata_instance']
        extra_kwargs = {
            'phase': {'required': False, 'allow_null': True},
            'device_from_pool': {'required': False, 'allow_null': True}
        }
        validators = []

    def get_channel_positions(self, obj):
        device_model_id = obj.device_from_pool.device_model_id if obj.device_from_pool_id else None
        if not device_model_id:
            return {}
        return {
            name: position for name, position in DeviceModelEEGChannel.objects.filter(
                device_model_id=device_model_id, position__isnull=False
            ).values_list('eeg_channel__name', 'position')
        }

    def validate(self, attrs):
        event_group_id = attrs.pop('event_group_id', None)
        target_page_group_id = attrs.pop('target_page_group_id', None)
        master_device_id = attrs.pop('master_device_id', None)

        if event_group_id and target_page_group_id:
            if not EventGroup.objects.filter(id=event_group_id).exists():
                raise ValidationError({"event_group_id": "Unknown group."})
            if not PageGroup.objects.filter(id=target_page_group_id).exists():
                raise ValidationError({"target_page_group_id": "Unknown appointment."})
            group = EventGroup.objects.get(id=event_group_id)
            if not EventPageGroup.objects.filter(event_id=group.event_id, page_group_id=target_page_group_id).exists():
                raise ValidationError({"target_page_group_id": "This appointment is not part of the study."})
            phase_obj = EventGroupPageGroup.objects.filter(
                event_group_id=event_group_id, page_group_id=target_page_group_id
            ).first()
            if phase_obj is None:
                last = EventGroupPageGroup.objects.filter(event_group_id=event_group_id).order_by('-order').first()
                phase_obj = EventGroupPageGroup.objects.create(
                    event_group_id=event_group_id, page_group_id=target_page_group_id,
                    order=(last.order + 1) if last else 1,
                )
            attrs['phase'] = phase_obj

        if master_device_id and event_group_id:
            try:
                event_group = EventGroup.objects.get(id=event_group_id)
                device_pool_obj = EventDeviceModel.objects.get(
                    event=event_group.event,
                    device_model_id=master_device_id
                )
                attrs['device_from_pool'] = device_pool_obj
            except EventGroup.DoesNotExist:
                raise ValidationError({"event_group_id": "Unknown group."})
            except EventDeviceModel.DoesNotExist:
                raise ValidationError({"master_device_id": "This device is not among the devices of the study."})

        if self.instance is None:
            if not attrs.get('phase'):
                raise ValidationError({"phase": "Provide 'phase' or both 'event_group_id' and 'target_page_group_id'."})
            if not attrs.get('device_from_pool'):
                raise ValidationError({"device_from_pool": "Provide 'device_from_pool' or 'master_device_id' (with 'event_group_id')."})

        elif 'phase' in attrs and attrs['phase'] is None or 'device_from_pool' in attrs and attrs['device_from_pool'] is None:
            raise ValidationError({"phase": "Provide 'phase' or both 'event_group_id' and 'target_page_group_id'."})

        phase = attrs.get('phase', getattr(self.instance, 'phase', None))
        device = attrs.get('device_from_pool', getattr(self.instance, 'device_from_pool', None))
        if phase and device:
            if phase.event_group.event_id != device.event_id:
                raise ValidationError({"device_from_pool": "This device is assigned to a different study."})
            duplicates = EventGroupPageGroupDevice.objects.filter(phase=phase, device_from_pool=device)
            if self.instance is not None:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                raise ValidationError({"non_field_errors": ["This device is already assigned."]})

        return attrs

    def create(self, validated_data):
        return super().create(validated_data)
