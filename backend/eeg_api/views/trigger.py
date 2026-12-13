from eeg_api.models.trigger import TriggerDefinition, TriggerGroup, TriggerPair, TriggerHotkeyMapping
from eeg_api.serializers.trigger import (
    TriggerDefinitionSerializer, TriggerGroupSerializer,
    TriggerPairSerializer, TriggerHotkeyMappingSerializer
)
from eeg_api.views.base import AtomicModelViewSet

class TriggerDefinitionViewSet(AtomicModelViewSet):
    queryset = TriggerDefinition.objects.all().order_by('id')
    serializer_class = TriggerDefinitionSerializer

class TriggerGroupViewSet(AtomicModelViewSet):
    queryset = TriggerGroup.objects.select_related('created_by').order_by('id')
    serializer_class = TriggerGroupSerializer

class TriggerPairViewSet(AtomicModelViewSet):
    queryset = TriggerPair.objects.all().order_by('id')
    serializer_class = TriggerPairSerializer

class TriggerHotkeyMappingViewSet(AtomicModelViewSet):
    queryset = TriggerHotkeyMapping.objects.all().order_by('id')
    serializer_class = TriggerHotkeyMappingSerializer
