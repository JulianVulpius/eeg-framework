from django.core.exceptions import FieldDoesNotExist
from django.db import transaction
from django.db.models import ProtectedError
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from eeg_api.models import Session, SystemSettings
from eeg_api.permissions import check_written
from eeg_api.query_params import parse_id
from eeg_api.services.accounts.audit_log import log_action, log_changed_fields, research_values, target_label
from eeg_api.services.sessions.open_sessions import open_sessions_needing
from eeg_api.services.studies.deletion import build_delete_preview


class DeletePreviewMixin:
    kept_for_open_sessions = False

    def get_delete_blockers(self, instance):
        return []

    def _open_sessions(self, instance):
        return open_sessions_needing(instance) if self.kept_for_open_sessions else []

    def get_also_deleted(self, instance):
        return []

    @action(detail=True, methods=['get'], url_path='delete-preview')
    def delete_preview(self, request, *args, **kwargs):
        instance = self.get_object()
        waiting = self._open_sessions(instance)
        preview = build_delete_preview(instance, extra_blockers=[*self.get_delete_blockers(instance), (Session, waiting)],
                                       also_deleted=self.get_also_deleted(instance))
        return Response({**preview, 'waits_for_sessions': bool(waiting)})

    def perform_destroy(self, instance):
        found = [*self.get_delete_blockers(instance), (Session, self._open_sessions(instance))]
        blockers = [(model, objs) for model, objs in found if objs]
        if blockers:
            raise ProtectedError(
                f"Cannot delete {instance}: still referenced.",
                {obj for _model, objs in blockers for obj in objs},
            )
        label, pk, kind = target_label(instance), instance.pk, instance.__class__.__name__
        super().perform_destroy(instance)
        log_action(getattr(self, 'request', None), 'deleted', label=label, target_type=kind, target_id=pk)


class AtomicWriteMixin:
    _writing = None

    def get_serializer(self, *args, **kwargs):
        serializer = super().get_serializer(*args, **kwargs)
        if 'data' in kwargs:
            self._writing = serializer
        return serializer

    def create(self, request, *args, **kwargs):
        with transaction.atomic():
            response = super().create(request, *args, **kwargs)
            check_written(request, self._writing.instance)
            return response

    def update(self, request, *args, **kwargs):
        with transaction.atomic():
            before = self._locked_values()
            response = super().update(request, *args, **kwargs)
            check_written(request, self._writing.instance)
            log_changed_fields(request, self._writing.instance, before)
            return response

    def _locked_values(self):
        rows = self.get_serializer_class().Meta.model.objects.select_for_update()
        return research_values(rows.filter(pk=parse_id(self.kwargs.get('pk'))).first())

    def destroy(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().destroy(request, *args, **kwargs)


CATEGORY_REQUIRED_MESSAGE = 'Please choose a category. Your lab requires one for every entry.'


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
