from rest_framework import serializers
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ObjectDoesNotExist

from eeg_api.models import DeviceModel, DeviceModelEEGChannel, DeviceInstance, EEGChannel
from eeg_api.models.metadata import MetaDataGroup, MetaDataGroupInstance

class DeviceModelSerializer(serializers.ModelSerializer):
    in_use = serializers.IntegerField(read_only=True, default=0)
    manufacturer_name = serializers.ReadOnlyField(source='manufacturer.name')

    channels = serializers.PrimaryKeyRelatedField(
        queryset=EEGChannel.objects.all(), many=True, required=False
    )
    channel_names = serializers.SerializerMethodField()

    hardware_specs_group_id = serializers.PrimaryKeyRelatedField(
        queryset=MetaDataGroup.objects.all(), write_only=True, required=False, allow_null=True
    )
    default_settings_group_id = serializers.PrimaryKeyRelatedField(
        queryset=MetaDataGroup.objects.all(), write_only=True, required=False, allow_null=True
    )

    current_hardware_specs_group_id = serializers.SerializerMethodField()
    current_default_settings_group_id = serializers.SerializerMethodField()

    class Meta:
        model = DeviceModel
        fields = [
            'id', 'name', 'manufacturer', 'manufacturer_name', 'category',
            'is_eeg', 'channels', 'channel_names', 'is_active', 'in_use',
            'hardware_specs', 'default_settings',
            'hardware_specs_group_id', 'default_settings_group_id',
            'current_hardware_specs_group_id', 'current_default_settings_group_id'
        ]
        read_only_fields = ['hardware_specs', 'default_settings']

    def _ordered_channels(self, obj):
        return list(
            DeviceModelEEGChannel.objects.filter(device_model=obj)
            .values_list('eeg_channel_id', 'eeg_channel__name')
        )

    def get_channel_names(self, obj):
        return [name for _id, name in self._ordered_channels(obj)]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['channels'] = [channel_id for channel_id, _name in self._ordered_channels(instance)]
        return data

    @staticmethod
    def _write_channels(device_model, channels):
        DeviceModelEEGChannel.objects.filter(device_model=device_model).delete()
        seen = set()
        for channel in channels:
            if channel.pk in seen:
                continue
            seen.add(channel.pk)
            DeviceModelEEGChannel.objects.create(device_model=device_model, eeg_channel=channel, position=len(seen))

    def get_current_hardware_specs_group_id(self, obj):
        try:
            return obj.hardware_specs.group_id if obj.hardware_specs else None
        except ObjectDoesNotExist:
            return None

    def get_current_default_settings_group_id(self, obj):
        try:
            return obj.default_settings.group_id if obj.default_settings else None
        except ObjectDoesNotExist:
            return None

    def _handle_metadata_instance(self, group, current_instance, device_model, creation_source):
        if not group:
            if current_instance:
                current_instance.delete()
            return None

        if current_instance:
            if current_instance.group_id == group.id:
                if current_instance.creation_source != creation_source:
                    current_instance.creation_source = creation_source
                    current_instance.save()
                return current_instance
            else:
                current_instance.delete()

        return MetaDataGroupInstance.objects.create(
            group=group,
            creation_source=creation_source,
            content_type=ContentType.objects.get_for_model(DeviceModel),
            object_id=device_model.id
        )

    def create(self, validated_data):
        channels = validated_data.pop('channels', [])
        hw_group = validated_data.pop('hardware_specs_group_id', None)
        ds_group = validated_data.pop('default_settings_group_id', None)

        device_model = DeviceModel.objects.create(**validated_data)

        if device_model.is_eeg:
            self._write_channels(device_model, channels)

        if hw_group:
            device_model.hardware_specs = self._handle_metadata_instance(hw_group, None, device_model, 'DEVICE')
        if ds_group:
            device_model.default_settings = self._handle_metadata_instance(
                ds_group, None, device_model, 'DEVICE_DEFAULT_SETTINGS'
            )

        device_model.save()
        return device_model

    def update(self, instance, validated_data):
        channels = validated_data.pop('channels', None)
        has_hw = 'hardware_specs_group_id' in validated_data
        hw_group = validated_data.pop('hardware_specs_group_id', None)
        has_ds = 'default_settings_group_id' in validated_data
        ds_group = validated_data.pop('default_settings_group_id', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if channels is not None:
            DeviceModelEEGChannel.objects.filter(device_model=instance).delete()
            if getattr(instance, 'is_eeg', True):
                self._write_channels(instance, channels)
        elif not getattr(instance, 'is_eeg', True):
            DeviceModelEEGChannel.objects.filter(device_model=instance).delete()

        if has_hw:
            instance.hardware_specs = self._handle_metadata_instance(hw_group, instance.hardware_specs, instance, 'DEVICE')
        if has_ds:
            instance.default_settings = self._handle_metadata_instance(
                ds_group, instance.default_settings, instance, 'DEVICE_DEFAULT_SETTINGS'
            )

        instance.save()
        return instance

class DeviceInstanceSerializer(serializers.ModelSerializer):
    device_name = serializers.SerializerMethodField()

    class Meta:
        model = DeviceInstance
        fields = [
            'id', 'session', 'device_model', 'device_name', 'phase_config',
            'metadata_overwrite_instance', 'final_channels', 'device_snapshot', 'created_at'
        ]
        read_only_fields = ['device_model', 'device_snapshot', 'metadata_overwrite_instance', 'created_at']

    def get_device_name(self, obj):
        snapshot_model = (obj.device_snapshot or {}).get('device_model') or {}
        return snapshot_model.get('name') or (obj.device_model.name if obj.device_model_id else None)

    def validate(self, attrs):
        session = attrs.get('session', getattr(self.instance, 'session', None))
        phase_config = attrs.get('phase_config', getattr(self.instance, 'phase_config', None))
        if self.instance is None and phase_config is None:
            raise serializers.ValidationError({"phase_config": "A device setup needs its planned device configuration."})
        if session is not None and phase_config is not None and phase_config.phase_id != session.phase_id:
            raise serializers.ValidationError(
                {"phase_config": "This device configuration belongs to a different appointment than the session."}
            )
        if phase_config is not None:
            attrs['device_model'] = phase_config.device_from_pool.device_model
        return attrs
