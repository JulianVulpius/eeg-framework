from eeg_api.models import Component
from eeg_api.models.trigger import TriggerDefinition, TriggerGroup, TriggerHotkeyMapping, TriggerPair
from eeg_api.serializers.trigger import (
    TriggerDefinitionSerializer, TriggerGroupSerializer, TriggerHotkeyMappingSerializer, TriggerPairSerializer,
)
from eeg_api.views.base import AtomicModelViewSet


class TriggerDefinitionViewSet(AtomicModelViewSet):
    queryset = TriggerDefinition.objects.all().order_by('id')
    serializer_class = TriggerDefinitionSerializer


class TriggerGroupViewSet(AtomicModelViewSet):
    queryset = TriggerGroup.objects.select_related('created_by').order_by('id')
    serializer_class = TriggerGroupSerializer
    kept_for_open_sessions = True

    def get_delete_blockers(self, instance):
        return [(Component, list(Component.objects.filter(component_type__identifier='PRESENTATION',
                                                          parameter__trigger_group=instance.id)))]


class TriggerPairViewSet(AtomicModelViewSet):
    queryset = TriggerPair.objects.all().order_by('id')
    serializer_class = TriggerPairSerializer


class TriggerHotkeyMappingViewSet(AtomicModelViewSet):
    queryset = TriggerHotkeyMapping.objects.all().order_by('id')
    serializer_class = TriggerHotkeyMappingSerializer
    delete_level = 'edit'
