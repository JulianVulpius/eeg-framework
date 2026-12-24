import logging

from django.apps import apps
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import ProtectedError
from django.db.models.signals import post_delete, post_save, pre_save

from .models import (
    Recording, Stimulus, MediaAsset,
    MetaDataGroupInstance, MetaDataValue, PresentationRun, TriggerEvent, BiosignalSample,
)
from .services.trash import move_to_trash

logger = logging.getLogger(__name__)

FILE_MODELS = (Recording, Stimulus, MediaAsset)
TRASHED_FILE_MODELS = (Recording, MediaAsset)

METADATA_MODELS = (MetaDataGroupInstance, MetaDataValue)
NO_METADATA_MODELS = (PresentationRun, TriggerEvent, BiosignalSample)


def _delete_file_if_unreferenced(model_class, file_name, storage):
    if not file_name:
        return
    if model_class.objects.filter(file=file_name).exists():
        return
    try:
        if model_class in TRASHED_FILE_MODELS:
            move_to_trash(storage, file_name)
        elif storage.exists(file_name):
            storage.delete(file_name)
    except OSError:
        logger.exception("Could not delete file %s", file_name)


def _schedule_file_delete(model_class, field_file):
    if not field_file or not field_file.name:
        return
    name = field_file.name
    storage = field_file.storage
    transaction.on_commit(lambda: _delete_file_if_unreferenced(model_class, name, storage))


def _remember_old_file(sender, instance, **kwargs):
    instance._previous_file_name = None
    if not instance.pk:
        return
    previous = sender.objects.filter(pk=instance.pk).values_list('file', flat=True).first()
    instance._previous_file_name = previous or None


def _delete_replaced_file(sender, instance, created, **kwargs):
    previous = getattr(instance, '_previous_file_name', None)
    current = instance.file.name if instance.file else None
    if previous and previous != current:
        storage = instance.file.storage
        transaction.on_commit(lambda: _delete_file_if_unreferenced(sender, previous, storage))


def _delete_file_with_row(sender, instance, **kwargs):
    if getattr(instance, '_skip_file_cleanup', False):
        return
    _schedule_file_delete(sender, instance.file)


for _model in FILE_MODELS:
    pre_save.connect(_remember_old_file, sender=_model, dispatch_uid=f'eeg_remember_file_{_model.__name__}')
    post_save.connect(_delete_replaced_file, sender=_model, dispatch_uid=f'eeg_replace_file_{_model.__name__}')
    post_delete.connect(_delete_file_with_row, sender=_model, dispatch_uid=f'eeg_delete_file_{_model.__name__}')


def delete_attached_metadata(sender, instance, **kwargs):
    if instance.pk is None:
        return
    content_type = ContentType.objects.get_for_model(sender)
    for meta_instance in MetaDataGroupInstance.objects.filter(content_type=content_type, object_id=instance.pk):
        try:
            meta_instance.delete()
        except ProtectedError:
            logger.warning(
                "Metadata instance %s of deleted %s #%s is still referenced and was kept.",
                meta_instance.pk, sender.__name__, instance.pk,
            )


for _model in apps.get_app_config('eeg_api').get_models():
    if _model in METADATA_MODELS or _model in NO_METADATA_MODELS:
        continue
    post_delete.connect(
        delete_attached_metadata, sender=_model,
        dispatch_uid=f'eeg_delete_attached_metadata_{_model.__name__}',
    )


from django.conf import settings as _settings
from django.db.models.signals import post_save as _post_save


def _create_user_profile(sender, instance, created, raw=False, **kwargs):
    if created and not raw:
        from eeg_api.models import UserProfile
        from eeg_api.services.accounts import default_language
        UserProfile.objects.get_or_create(user=instance, defaults={'language': default_language()})


_post_save.connect(_create_user_profile, sender=_settings.AUTH_USER_MODEL,
                   dispatch_uid='eeg_create_user_profile')
