from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from eeg_api.models import Component, ComponentType
from eeg_api.permissions import forbidden, user_can
from eeg_api.serializers.component import ComponentSerializer, ComponentTypeSerializer
from eeg_api.services.studies.copies import copy_component
from eeg_api.views.base import AtomicModelViewSet


class ComponentTypeViewSet(AtomicModelViewSet):
    queryset = ComponentType.objects.all().order_by('name')
    serializer_class = ComponentTypeSerializer


def _require_addon_right(request, component_type, level):
    if component_type is not None and component_type.identifier == 'ADDON' and \
            not user_can(request.user, 'addons', level):
        raise forbidden('PERMISSION_DENIED', f'Missing right: addons ({level}).')


class ComponentViewSet(AtomicModelViewSet):
    queryset = Component.objects.select_related('created_by').order_by('-created_at')
    serializer_class = ComponentSerializer
    kept_for_open_sessions = True

    def perform_create(self, serializer):
        _require_addon_right(self.request, serializer.validated_data.get('component_type'), 'edit')
        super().perform_create(serializer)

    def perform_update(self, serializer):
        _require_addon_right(self.request, serializer.instance.component_type, 'edit')
        _require_addon_right(self.request, serializer.validated_data.get('component_type'), 'edit')
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        _require_addon_right(self.request, instance.component_type, 'delete')
        super().perform_destroy(instance)

    @action(detail=True, methods=['post'])
    def copy(self, request, pk=None):
        copy = copy_component(self.get_object(), self.get_serializer_class(), self.get_serializer_context())
        return Response(self.get_serializer(copy).data, status=status.HTTP_201_CREATED)
