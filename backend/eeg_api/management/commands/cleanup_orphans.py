import os
import re
import time
from pathlib import Path

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand

from eeg_api.models import (
    DeviceInstance, DeviceModel, EventGroupPageGroupDevice, MediaAsset, MetaDataGroupInstance, Recording, Stimulus,
)
from eeg_api.trash import empty_trash, trash_root, trash_usage

FILE_MODELS = (Recording, Stimulus, MediaAsset)
DIRECT_METADATA_LINKS = (
    (DeviceModel, 'hardware_specs'), (DeviceModel, 'default_settings'),
    (EventGroupPageGroupDevice, 'metadata_instance'), (DeviceInstance, 'metadata_overwrite_instance'),
)
MANAGED_FOLDERS = ('recordings', 'stimuli', 'assets')
FRESH_SECONDS = 3600
SET_ASIDE = re.compile(r'(.+)\.replaced-[0-9a-f]{8}')


def _real_path(path):
    return os.path.normcase(os.path.realpath(str(path)))


def _former_place(path, referenced):
    name = SET_ASIDE.fullmatch(path.name)
    place = path.with_name(name.group(1)) if name else None
    return place if place and _real_path(place) in referenced and not place.exists() else None


class Command(BaseCommand):
    help = "Reports or deletes orphaned metadata and media files."

    def add_arguments(self, parser):
        parser.add_argument('--delete', action='store_true', help="Delete what was found (default: report only).")
        parser.add_argument('--empty-trash', action='store_true', help="Empty media/_trash/ (cannot be undone).")

    def handle(self, *args, **options):
        delete = options['delete']
        self._metadata(delete)
        self._metadata_links()
        self._files(delete)
        self._trash(options['empty_trash'])
        if not delete:
            self.stdout.write(self.style.WARNING("\nReport only. Run again with --delete to remove the items above."))

    def _metadata(self, delete):
        self.stdout.write(self.style.MIGRATE_HEADING("Metadata instances without parent row"))
        orphans = []
        for instance in MetaDataGroupInstance.objects.select_related('content_type', 'group'):
            model_class = instance.content_type.model_class()
            if model_class is None or not model_class.objects.filter(pk=instance.object_id).exists():
                orphans.append(instance)
                self.stdout.write(
                    f"  #{instance.pk} '{instance.group.name}' -> {instance.content_type.model} #{instance.object_id}"
                )
        if not orphans:
            self.stdout.write("  none")
        elif delete:
            for instance in orphans:
                instance.delete()
            self.stdout.write(self.style.SUCCESS(f"  deleted {len(orphans)}"))

    def _metadata_links(self):
        self.stdout.write(self.style.MIGRATE_HEADING("Device metadata with contradicting links"))
        problems = 0
        for model, field in DIRECT_METADATA_LINKS:
            content_type = ContentType.objects.get_for_model(model)
            for row in model.objects.exclude(**{f'{field}__isnull': True}).select_related(field):
                meta = getattr(row, field)
                if meta.content_type_id != content_type.id or meta.object_id != row.pk:
                    problems += 1
                    self.stdout.write(
                        f"  {model.__name__} #{row.pk}.{field} -> metadata #{meta.pk}, "
                        f"which is linked to {meta.content_type.model} #{meta.object_id}"
                    )
        if not problems:
            self.stdout.write("  none")

    def _trash(self, empty):
        self.stdout.write(self.style.MIGRATE_HEADING("Trash (files of deleted or replaced recordings)"))
        count, total = trash_usage()
        if not count:
            self.stdout.write("  empty")
            return
        self.stdout.write(f"  {count} files, {total / 1_000_000:.1f} MB in {trash_root()}")
        if empty:
            empty_trash()
            self.stdout.write(self.style.SUCCESS("  trash emptied"))
        else:
            self.stdout.write("  (run with --empty-trash to delete them for good)")

    def _files(self, delete):
        media_root = Path(settings.MEDIA_ROOT)
        folders = [media_root / folder for folder in MANAGED_FOLDERS if (media_root / folder).is_dir()]
        self.stdout.write(self.style.MIGRATE_HEADING("Files in MEDIA_ROOT without database row"))
        self._orphan_files(media_root, folders, delete)
        self.stdout.write(self.style.MIGRATE_HEADING("Empty folders in MEDIA_ROOT"))
        self._empty_folders(media_root, folders, delete)

    def _orphan_files(self, media_root, folders, delete):
        referenced = {_real_path(media_root / name) for model_class in FILE_MODELS
                      for name in model_class.objects.exclude(file='').values_list('file', flat=True) if name}
        orphans = [path for folder in folders for path in folder.rglob('*')
                   if path.is_file() and _real_path(path) not in referenced]
        for path in list(orphans):
            place = _former_place(path, referenced)
            if place is None:
                continue
            orphans.remove(path)
            self.stdout.write(f"  {path.relative_to(media_root)}  (belongs to a recording, --delete puts it back)")
            if delete:
                path.rename(place)
        orphans = [path for path in orphans if path.stat().st_mtime < time.time() - FRESH_SECONDS]
        for path in orphans:
            self.stdout.write(f"  {path.relative_to(media_root)}  ({path.stat().st_size / 1_000_000:.1f} MB)")
        if not orphans:
            self.stdout.write("  none")
        elif delete:
            for path in orphans:
                path.unlink()
            self.stdout.write(self.style.SUCCESS(f"  deleted {len(orphans)} files"))

    def _empty_folders(self, media_root, folders, delete):
        found = False
        for folder in folders:
            for path in sorted(folder.rglob('*'), key=lambda entry: len(entry.parts), reverse=True):
                if path.is_dir() and not any(path.iterdir()):
                    found = True
                    self.stdout.write(f"  {path.relative_to(media_root)}")
                    if delete:
                        path.rmdir()
        if not found:
            self.stdout.write("  none")
