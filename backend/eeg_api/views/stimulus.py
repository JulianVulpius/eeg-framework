from eeg_api.models.stimulus import Stimulus, Playlist
from eeg_api.serializers.stimulus import StimulusSerializer, PlaylistSerializer
from eeg_api.views.base import AtomicModelViewSet, BaseModelViewSet

class StimulusViewSet(BaseModelViewSet):
    queryset = Stimulus.objects.select_related('created_by').order_by('id')
    serializer_class = StimulusSerializer

class PlaylistViewSet(AtomicModelViewSet):
    queryset = Playlist.objects.select_related('created_by').order_by('id')
    serializer_class = PlaylistSerializer
