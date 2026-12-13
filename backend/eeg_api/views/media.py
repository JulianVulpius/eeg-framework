from eeg_api.models import Component
from eeg_api.models.media import MediaAsset
from eeg_api.serializers.media import MediaAssetSerializer
from eeg_api.views.base import BaseModelViewSet

class MediaAssetViewSet(BaseModelViewSet):
    queryset = MediaAsset.objects.select_related('created_by').order_by('-created_at')
    serializer_class = MediaAssetSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        media_type = self.request.query_params.get('media_type')
        if media_type:
            queryset = queryset.filter(media_type__in=[t.strip().upper() for t in media_type.split(',')])
        return queryset

    def get_delete_blockers(self, instance):
        single = list(Component.objects.filter(parameter__media_asset_id=instance.id))
        galleries = [c for c in Component.objects.filter(component_type__identifier__in=('GALLERY', 'ADDON'))
                     if instance.id in ((c.parameter or {}).get('media_asset_ids') or [])]
        return [(Component, single + galleries)]
