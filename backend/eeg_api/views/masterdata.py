from rest_framework.decorators import action
from rest_framework.response import Response

from eeg_api.models import EEGChannel, EventGroupPageGroupDevice, FrequencyBand, Location, Manufacturer
from eeg_api.serializers.masterdata import (
    EEGChannelSerializer,
    FrequencyBandSerializer,
    LocationSerializer,
    ManufacturerSerializer,
)
from eeg_api.services.frequency_bands import bands_in_use
from eeg_api.views.base import AtomicModelViewSet


class LocationViewSet(AtomicModelViewSet):
    queryset = Location.objects.all().order_by('name')
    serializer_class = LocationSerializer


class FrequencyBandViewSet(AtomicModelViewSet):
    queryset = FrequencyBand.objects.all().order_by('id')
    serializer_class = FrequencyBandSerializer

    @action(detail=False, methods=['get'], url_path='in-use')
    def in_use(self, request):
        return Response(bands_in_use())


class EEGChannelViewSet(AtomicModelViewSet):
    queryset = EEGChannel.objects.all().order_by('name')
    serializer_class = EEGChannelSerializer

    def perform_update(self, serializer):
        old_name = serializer.instance.name
        channel = serializer.save()
        if channel.name != old_name:
            for config in EventGroupPageGroupDevice.objects.all():
                channels = list(config.expected_channels or [])
                if old_name in channels:
                    config.expected_channels = [channel.name if name == old_name else name for name in channels]
                    config.save(update_fields=['expected_channels'])


class ManufacturerViewSet(AtomicModelViewSet):
    queryset = Manufacturer.objects.all().order_by('name')
    serializer_class = ManufacturerSerializer
