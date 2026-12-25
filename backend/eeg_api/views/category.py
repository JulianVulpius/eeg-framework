from django.db.models import Count, IntegerField, OuterRef, Subquery, Value
from django.db.models.functions import Coalesce
from django.http import Http404
from rest_framework.serializers import IntegerField as IntegerSerializerField, ModelSerializer

from eeg_api.models import (
    ComponentCategory,
    DeviceModelCategory,
    EventCategory,
    GenericRecordingCategory,
    LocationCategory,
    ManufacturerCategory,
    MediaAssetCategory,
    MetaDataCategory,
    MetaDataGroupCategory,
    PageCategory,
    PageGroupCategory,
    PlaylistCategory,
    StimulusCategory,
    SubjectProfileInfoCategory,
    TriggerGroupCategory,
)
from eeg_api.views.base import AtomicModelViewSet

CATEGORY_MODEL_MAP = {
    'metadata': MetaDataCategory,
    'stimulus': StimulusCategory,
    'component': ComponentCategory,
    'metadata-group': MetaDataGroupCategory,
    'device-model': DeviceModelCategory,
    'page': PageCategory,
    'page-group': PageGroupCategory,
    'event': EventCategory,
    'trigger-group': TriggerGroupCategory,
    'location': LocationCategory,
    'playlist': PlaylistCategory,
    'manufacturer': ManufacturerCategory,
    'generic-recording': GenericRecordingCategory,
    'media-asset': MediaAssetCategory,
    'subject-profile-info': SubjectProfileInfoCategory,
}


class GenericCategoryViewSet(AtomicModelViewSet):
    def get_model_class(self):
        table_name = self.kwargs.get('table_name')
        model_class = CATEGORY_MODEL_MAP.get(table_name)
        if not model_class:
            raise Http404(f"Table mapping for '{table_name}' not found.")
        return model_class

    def _with_use(self):
        request = getattr(self, 'request', None)
        return self.action == 'list' and request is not None and request.query_params.get('used') == '1'

    def get_queryset(self):
        model_class = self.get_model_class()
        queryset = model_class.objects.all().order_by('id')
        if self._with_use():
            queryset = queryset.annotate(used=used_expression(model_class))
        return queryset

    def get_serializer_class(self):
        model_class = self.get_model_class()
        fields = ['id', 'name', 'description']
        extra = {}
        if self._with_use():
            fields.append('used')
            extra['used'] = IntegerSerializerField(read_only=True)
        meta = type('Meta', (), {'model': model_class, 'fields': fields})
        return type('DynamicCategorySerializer', (ModelSerializer,), {'Meta': meta, **extra})


def used_expression(model_class):
    total = Value(0)
    for relation in model_class._meta.related_objects:
        if not relation.one_to_many or relation.field.name != 'category':
            continue
        count = (relation.related_model._base_manager.filter(category=OuterRef('pk')).order_by()
                 .values('category').annotate(n=Count('pk')).values('n'))
        total = total + Coalesce(Subquery(count, output_field=IntegerField()), Value(0))
    return total
