import os
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from django.contrib.contenttypes.models import ContentType

from eeg_api.models import (
    MetaDataGroupInstance, Recording, Stimulus, MediaAsset,
    DeviceModel, DeviceInstance, EventGroupPageGroupDevice,
)
from eeg_api.services.trash import trash_root, trash_usage, empty_trash

FILE_MODELS = (Recording, Stimulus, MediaAsset)
DIRECT_METADATA_LINKS = (
    (DeviceModel, 'hardware_specs'), (DeviceModel, 'default_settings'),
    (EventGroupPageGroupDevice, 'metadata_instance'), (DeviceInstance, 'metadata_overwrite_instance'),
)
MANAGED_FOLDERS = ('recordings', 'stimuli', 'assets')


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
        self.stdout.write(self.style.MIGRATE_HEADING("Files in MEDIA_ROOT without database row"))
        media_root = Path(settings.MEDIA_ROOT)

        referenced = set()
        for model_class in FILE_MODELS:
            for name in model_class.objects.exclude(file='').values_list('file', flat=True):
                if name:
                    referenced.add(os.path.normcase(os.path.realpath(str(media_root / name))))

        orphan_files = []
        for folder in MANAGED_FOLDERS:
            base = media_root / folder
            if not base.is_dir():
                continue
            for path in base.rglob('*'):
                if path.is_file() and os.path.normcase(os.path.realpath(str(path))) not in referenced:
                    orphan_files.append(path)
                    size_mb = path.stat().st_size / 1_000_000
                    self.stdout.write(f"  {path.relative_to(media_root)}  ({size_mb:.1f} MB)")
        if not orphan_files:
            self.stdout.write("  none")
        elif delete:
            for path in orphan_files:
                path.unlink()
            self.stdout.write(self.style.SUCCESS(f"  deleted {len(orphan_files)} files"))

        self.stdout.write(self.style.MIGRATE_HEADING("Empty folders in MEDIA_ROOT"))
        empty_dirs = []
        for folder in MANAGED_FOLDERS:
            base = media_root / folder
            if not base.is_dir():
                continue
            for path in sorted(base.rglob('*'), key=lambda p: len(p.parts), reverse=True):
                if path.is_dir() and not any(path.iterdir()):
                    empty_dirs.append(path)
                    self.stdout.write(f"  {path.relative_to(media_root)}")
                    if delete:
                        path.rmdir()
        if not empty_dirs:
            self.stdout.write("  none")
