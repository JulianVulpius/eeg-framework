from django.db.models import Count
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from eeg_api.models import Page, PageGroup
from eeg_api.serializers.page import PageGroupSerializer, PageSerializer
from eeg_api.services.studies.copies import copy_page, copy_page_group
from eeg_api.services.studies.phase_order import close_gaps
from eeg_api.views.base import AtomicModelViewSet


class PageViewSet(AtomicModelViewSet):
    queryset = Page.objects.select_related('created_by').order_by('-created_at')
    serializer_class = PageSerializer

    @action(detail=True, methods=['post'])
    def copy(self, request, pk=None):
        copy = copy_page(self.get_object())
        return Response(self.get_serializer(copy).data, status=status.HTTP_201_CREATED)


class PageGroupViewSet(AtomicModelViewSet):
    queryset = PageGroup.objects.select_related('created_by').annotate(
        session_count=Count('eventgrouppagegroup__sessions')).order_by('id')
    serializer_class = PageGroupSerializer

    def perform_destroy(self, instance):
        shortened = list(instance.eventgrouppagegroup_set.values_list('event_group', flat=True))
        super().perform_destroy(instance)
        close_gaps(shortened)

    @action(detail=True, methods=['post'])
    def copy(self, request, pk=None):
        copy = copy_page_group(self.get_object())
        return Response(self.get_serializer(copy).data, status=status.HTTP_201_CREATED)
