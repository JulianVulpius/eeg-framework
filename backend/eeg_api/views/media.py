import json
import re

from django.db.models import TextField
from django.db.models.functions import Cast
from rest_framework.exceptions import ValidationError

from eeg_api.models import Component, Session
from eeg_api.models.media import MediaAsset
from eeg_api.serializers.media import MediaAssetSerializer
from eeg_api.views.base import BaseModelViewSet


def sessions_showing(asset):
    try:
        url = asset.file.url
    except ValueError:
        return []
    part = max(re.findall(r'[A-Za-z0-9_.-]+', url), key=len)
    candidates = Session.objects.annotate(plain=Cast('snapshot', TextField())).filter(plain__contains=part).select_related(
        'subject', 'phase__event_group__event', 'phase__page_group').order_by('-start_datetime')
    return [session for session in candidates if f'"{url}"' in json.dumps(session.snapshot, ensure_ascii=False)]


class MediaAssetViewSet(BaseModelViewSet):
    queryset = MediaAsset.objects.select_related('created_by').order_by('-created_at')
    serializer_class = MediaAssetSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        media_type = self.request.query_params.get('media_type')
        if media_type:
            queryset = queryset.filter(media_type__in=[part.strip().upper() for part in media_type.split(',')])
        return queryset

    def perform_update(self, serializer):
        if 'file' in serializer.validated_data and sessions_showing(serializer.instance):
            raise ValidationError({'file': ['A session shows this file, so it stays as it is.']})
        super().perform_update(serializer)

    def get_delete_blockers(self, instance):
        single = list(Component.objects.filter(parameter__media_asset_id=instance.id))
        galleries = [component for component in Component.objects.filter(component_type__identifier__in=('MEDIA', 'ADDON'))
                     if instance.id in ((component.parameter or {}).get('media_asset_ids') or [])]
        return [(Component, single + galleries), (Session, sessions_showing(instance))]
