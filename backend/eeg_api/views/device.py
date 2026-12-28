from django.contrib.contenttypes.models import ContentType
from django.db.models import Count

from eeg_api.models import DeviceInstance, DeviceModel
from eeg_api.models.metadata import MetaDataGroupInstance
from eeg_api.permissions import visible_sessions
from eeg_api.query_params import filter_by_ids, is_yes
from eeg_api.serializers.device import DeviceInstanceSerializer, DeviceModelSerializer
from eeg_api.services.forms.answer_values import clone_metadata_group_instance, upsert_metadata_values
from eeg_api.services.sessions.reassignment import require_shown_subject
from eeg_api.services.sessions.snapshots import build_device_snapshot
from eeg_api.views.base import AtomicModelViewSet


class DeviceModelViewSet(AtomicModelViewSet):
    serializer_class = DeviceModelSerializer

    def get_queryset(self):
        queryset = DeviceModel.objects.annotate(in_use=Count('instances', distinct=True)).order_by('name')
        active = self.request.query_params.get('active')
        if active is not None:
            queryset = queryset.filter(is_active=is_yes(active))
        return queryset


class DeviceInstanceViewSet(AtomicModelViewSet):
    serializer_class = DeviceInstanceSerializer

    def get_queryset(self):
        queryset = visible_sessions(DeviceInstance.objects.select_related('device_model').order_by('created_at', 'id'),
                                    self.request.user, prefix='session__')
        return filter_by_ids(queryset, self.request.query_params, {'session': 'session_id'})

    def perform_create(self, serializer):
        require_shown_subject(self.request, serializer.validated_data['session'])
        metadata_overwrite_values = self.request.data.get('metadata_overwrite_values', None)
        instance = serializer.save()
        instance.device_snapshot = build_device_snapshot(instance.device_model, instance.phase_config)

        if instance.phase_config and instance.phase_config.metadata_instance:
            source_instance = instance.phase_config.metadata_instance

            if metadata_overwrite_values is not None:
                cloned_metadata = MetaDataGroupInstance.objects.create(
                    group=source_instance.group,
                    creation_source=MetaDataGroupInstance.CreationSource.DEVICE_INSTANCE,
                    content_type=ContentType.objects.get_for_model(DeviceInstance),
                    object_id=instance.id
                )
                upsert_metadata_values(cloned_metadata, metadata_overwrite_values)
            else:
                cloned_metadata = clone_metadata_group_instance(
                    source_instance, instance,
                    creation_source=MetaDataGroupInstance.CreationSource.DEVICE_INSTANCE,
                )

            instance.metadata_overwrite_instance = cloned_metadata
        instance.save()
