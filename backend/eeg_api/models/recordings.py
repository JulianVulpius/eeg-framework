import logging
import os
import uuid

from django.db import IntegrityError, models, transaction
from rest_framework.exceptions import APIException

from eeg_api.file_names import safe_file, safe_name
from eeg_api.trash import move_to_trash

from .base import AuditBaseModel

logger = logging.getLogger(__name__)
STUDY_FOLDER_LETTERS = 50


def recording_directory_path(instance, filename):
    study = safe_name(instance.session.event.name, 'study', limit=STUDY_FOLDER_LETTERS)
    place = f'{study}/{instance.session_id}/{safe_file(filename)}'
    if instance.recording_type == Recording.RecordingType.EEG:
        return f'recordings/eeg/{place}'
    if instance.recording_type == Recording.RecordingType.HEART_RATE:
        return f'recordings/heartrate/{place}'
    if instance.recording_type == Recording.RecordingType.LSL:
        return f'recordings/lsl/{place}'
    cat_name = safe_name(instance.category.name, "Uncategorized") if instance.category_id else "Uncategorized"
    return f'recordings/custom/{cat_name}/{place}'


class SlotFileLocked(APIException):
    status_code = 409
    default_detail = "The previous file of this slot could not be replaced."
    default_code = 'slot_file_locked'


class SlotJustFilled(APIException):
    status_code = 409
    default_detail = "Another file arrived here at the same moment and was kept. Look at it, then upload yours again if needed."
    default_code = 'slot_just_filled'


def _file_path(field_file):
    if not field_file:
        return None
    try:
        return field_file.path
    except (ValueError, NotImplementedError):
        return None


def _vacate_slot(current, stashed):
    if not current.component_id:
        return []
    others = Recording.objects.filter(session_id=current.session_id, component_id=current.component_id,
                                      repeat=current.repeat)
    if current.pk:
        others = others.exclude(pk=current.pk)

    replaced = [os.path.basename(old_entry.file.name or '') for old_entry in others]
    for old_entry in others:
        path = _file_path(old_entry.file)
        if path and os.path.isfile(path):
            stash_path = f"{path}.replaced-{uuid.uuid4().hex[:8]}"
            try:
                os.replace(path, stash_path)
            except OSError as exc:
                raise SlotFileLocked(
                    f"The previous file '{os.path.basename(path)}' of this slot could not be "
                    f"replaced (is it open in another program?): {exc}"
                )
            stashed.append((path, stash_path, old_entry.file.name, old_entry.file.storage))
        old_entry._skip_file_cleanup = True
        old_entry.delete()
    return replaced


def _restore_stashed(stashed):
    for original, stash, _name, _storage in reversed(stashed):
        try:
            if os.path.isfile(stash):
                os.replace(stash, original)
        except OSError:
            logger.exception("Could not restore replaced recording %s", original)


def _trash_stashed(stashed):
    for _original, stash, name, storage in stashed:
        try:
            if os.path.isfile(stash):
                move_to_trash(storage, name, source_path=stash)
        except OSError:
            logger.exception("Could not move replaced recording %s to the trash", stash)


def save_into_slot(instance, save_func, *args, **kwargs):
    stashed = []
    uploading_new_file = bool(instance.file) and not getattr(instance.file, '_committed', True)
    try:
        with transaction.atomic():
            instance.replaced = _vacate_slot(instance, stashed)
            save_func(*args, **kwargs)
            if stashed:
                transaction.on_commit(lambda: _trash_stashed(stashed))
    except Exception as exc:
        if uploading_new_file and getattr(instance.file, '_committed', False) and instance.file.name:
            try:
                instance.file.storage.delete(instance.file.name)
            except OSError:
                logger.exception("Could not remove new recording %s after a failed save", instance.file.name)
        _restore_stashed(stashed)
        if isinstance(exc, IntegrityError) and 'unique' in str(exc).lower():
            raise SlotJustFilled() from exc
        raise


class GenericRecordingCategory(models.Model):
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'GenericRecordingCategory'

    def __str__(self):
        return self.name


class Recording(AuditBaseModel):

    class RecordingType(models.TextChoices):
        EEG = 'EEG', 'EEG'
        HEART_RATE = 'HEART_RATE', 'Heart rate'
        GENERIC = 'GENERIC', 'Document / other'
        LSL = 'LSL', 'LSL / XDF (several streams)'

    session = models.ForeignKey('eeg_api.Session', on_delete=models.CASCADE, related_name='recordings')
    component = models.ForeignKey(
        'eeg_api.Component', on_delete=models.DO_NOTHING, db_constraint=False, null=True, blank=True,
        related_name='recordings'
    )
    repeat = models.PositiveSmallIntegerField(
        default=0, help_text="0 for the first time the component appears in the appointment, 1 for the second ...")
    slot_label = models.CharField(max_length=150, blank=True, help_text="Name of the upload slot at upload time.")
    recording_type = models.CharField(max_length=20, choices=RecordingType.choices, default=RecordingType.EEG)
    category = models.ForeignKey(
        GenericRecordingCategory, on_delete=models.PROTECT, null=True, blank=True, related_name='recordings'
    )
    device_instance = models.ForeignKey(
        'eeg_api.DeviceInstance', on_delete=models.RESTRICT, null=True, blank=True, related_name='recordings'
    )
    trigger_group = models.ForeignKey(
        'eeg_api.TriggerGroup', on_delete=models.SET_NULL, null=True, blank=True, related_name='recordings'
    )
    file = models.FileField(upload_to=recording_directory_path, max_length=255)
    description = models.TextField(blank=True, null=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'Recording'
        ordering = ['created_at', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['session', 'component', 'repeat'],
                condition=models.Q(component__isnull=False),
                name='unique_recording_per_slot',
            ),
        ]

    def save(self, *args, **kwargs):
        save_into_slot(self, super().save, *args, **kwargs)

    def __str__(self):
        slot = self.slot_label or (f"Slot {self.component_id}" if self.component_id else "no slot")
        return f"{self.get_recording_type_display()} - Session {self.session_id} ({slot})"
