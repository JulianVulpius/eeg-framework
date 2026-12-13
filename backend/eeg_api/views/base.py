from django.core.exceptions import FieldDoesNotExist
from django.db import transaction
from django.db.models import ProtectedError
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from eeg_api.services.audit_log import log_action, target_label
from eeg_api.services.deletion import build_delete_preview


class DeletePreviewMixin:

    def get_delete_blockers(self, instance):
        return []

    @action(detail=True, methods=['get'], url_path='delete-preview')
    def delete_preview(self, request, *args, **kwargs):
        instance = self.get_object()
        return Response(build_delete_preview(instance, extra_blockers=self.get_delete_blockers(instance)))

    def perform_destroy(self, instance):
        blockers = [(model, objs) for model, objs in self.get_delete_blockers(instance) if objs]
        if blockers:
            raise ProtectedError(
                f"Cannot delete {instance}: still referenced.",
                {obj for _model, objs in blockers for obj in objs},
            )
        label, pk, kind = target_label(instance), instance.pk, instance.__class__.__name__
        super().perform_destroy(instance)
        log_action(getattr(self, 'request', None), 'deleted', label=label, target_type=kind, target_id=pk)


class AtomicWriteMixin:

    def create(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().destroy(request, *args, **kwargs)


CATEGORY_REQUIRED_MESSAGE = 'A category is required (Administration -> Settings).'


class CategoryRequiredMixin:
    category_exempt_models = ('Recording', 'MediaAsset')

    def _check_category(self, serializer, creating=True):
        model = getattr(getattr(serializer, 'Meta', None), 'model', None)
        if model is None or model.__name__ in self.category_exempt_models:
            return
        try:
            field = model._meta.get_field('category')
        except FieldDoesNotExist:
            return
        if not field.is_relation or not getattr(field, 'concrete', False) or not field.null:
            return
        if not creating and 'category' not in (getattr(serializer, 'initial_data', None) or {}):
            return
        from eeg_api.models import SystemSettings
        if not SystemSettings.load().categories_required:
            return
        value = serializer.validated_data.get('category', getattr(serializer.instance, 'category', None))
        if value is None:
            raise ValidationError({'category': [CATEGORY_REQUIRED_MESSAGE]})

    def perform_create(self, serializer):
        self._check_category(serializer)
        super().perform_create(serializer)

    def perform_update(self, serializer):
        self._check_category(serializer, creating=False)
        super().perform_update(serializer)


class BaseModelViewSet(DeletePreviewMixin, CategoryRequiredMixin, viewsets.ModelViewSet):
    pass


class AtomicModelViewSet(AtomicWriteMixin, BaseModelViewSet):
    pass
