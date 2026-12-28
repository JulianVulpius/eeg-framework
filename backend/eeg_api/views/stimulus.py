from eeg_api.models import Component
from eeg_api.models.stimulus import Playlist, Stimulus
from eeg_api.serializers.stimulus import PlaylistSerializer, StimulusSerializer
from eeg_api.views.base import AtomicModelViewSet, BaseModelViewSet


class StimulusViewSet(BaseModelViewSet):
    queryset = Stimulus.objects.select_related('created_by').order_by('id')
    serializer_class = StimulusSerializer


class PlaylistViewSet(AtomicModelViewSet):
    queryset = Playlist.objects.select_related('created_by').order_by('id')
    serializer_class = PlaylistSerializer
    kept_for_open_sessions = True

    def get_delete_blockers(self, instance):
        return [(Component, list(Component.objects.filter(component_type__identifier='PRESENTATION',
                                                          parameter__playlist=instance.id)))]
