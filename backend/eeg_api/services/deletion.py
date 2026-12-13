import os
from collections import defaultdict

from django.contrib.contenttypes.models import ContentType
from django.db import router
from django.db.models import FileField, ProtectedError, QuerySet, RestrictedError
from django.db.models.deletion import Collector

MAX_EXAMPLES = 5

RESEARCH_DATA_MODELS = {
    'session', 'recording', 'deviceinstance', 'presentationrun', 'triggerevent',
    'biosignalstream', 'biosignalsample', 'documentconfirmation',
}
RESEARCH_METADATA_PARENTS = {'session', 'deviceinstance'}


def _label(obj):
    try:
        return str(obj)
    except Exception:
        return f"#{obj.pk}"


class _Bucket:
    def __init__(self):
        self.count = 0
        self.examples = []

    def add(self, objs):
        for obj in objs:
            self.count += 1
            if len(self.examples) < MAX_EXAMPLES:
                self.examples.append(_label(obj))

    def add_count(self, count, sample):
        self.count += count
        for obj in sample:
            if len(self.examples) < MAX_EXAMPLES:
                self.examples.append(_label(obj))


def _entries(buckets):
    result = []
    for model, bucket in sorted(buckets.items(), key=lambda item: item[0]._meta.model_name):
        if bucket.count:
            result.append({
                "model": model._meta.model_name,
                "model_label": str(model._meta.verbose_name_plural),
                "count": bucket.count,
                "examples": bucket.examples,
            })
    return result


def _file_size(field_file):
    try:
        path = field_file.path
    except (ValueError, NotImplementedError):
        return 0
    try:
        return os.path.getsize(path) if os.path.isfile(path) else 0
    except OSError:
        return 0


def build_delete_preview(obj, extra_blockers=None):
    from eeg_api.models import MetaDataGroupInstance, MetaDataValue

    using = router.db_for_write(type(obj))
    collector = Collector(using=using, origin=obj)
    blocked = defaultdict(_Bucket)
    try:
        collector.collect([obj])
    except ProtectedError as exc:
        for blocking in exc.protected_objects:
            blocked[type(blocking)].add([blocking])
    except RestrictedError as exc:
        for blocking in exc.restricted_objects:
            blocked[type(blocking)].add([blocking])

    for model, objects in (extra_blockers or []):
        if objects:
            blocked[model].add(objects)

    deleted = defaultdict(_Bucket)
    deleted_instances = []
    for model, instances in collector.data.items():
        others = [i for i in instances if not (model is type(obj) and i.pk == obj.pk)]
        deleted[model].add(others)
        deleted_instances.extend(instances)
    for qs in collector.fast_deletes:
        count = qs.count()
        if count:
            deleted[qs.model].add_count(count, list(qs[:MAX_EXAMPLES]))

    research_metadata = 0
    metadata_ids = set()
    by_model = defaultdict(set)
    for instance in deleted_instances:
        if type(instance) in (MetaDataGroupInstance, MetaDataValue):
            continue
        by_model[type(instance)].add(instance.pk)
    for model, pks in by_model.items():
        content_type = ContentType.objects.get_for_model(model)
        linked = MetaDataGroupInstance.objects.filter(content_type=content_type, object_id__in=pks)
        already_collected = {i.pk for i in collector.data.get(MetaDataGroupInstance, ())}
        for meta in linked:
            if meta.pk in metadata_ids or meta.pk in already_collected:
                continue
            metadata_ids.add(meta.pk)
            deleted[MetaDataGroupInstance].add([meta])
            if model._meta.model_name in RESEARCH_METADATA_PARENTS:
                research_metadata += 1

    unlinked = defaultdict(_Bucket)
    for (field, _value), batches in collector.field_updates.items():
        for batch in batches:
            if isinstance(batch, QuerySet):
                unlinked[field.model].add_count(batch.count(), list(batch[:MAX_EXAMPLES]))
            else:
                unlinked[field.model].add(batch)

    file_count, file_bytes = 0, 0
    for instance in deleted_instances:
        for field in instance._meta.get_fields():
            if isinstance(field, FileField):
                value = getattr(instance, field.name)
                if value and value.name:
                    file_count += 1
                    file_bytes += _file_size(value)

    research_keys = {m._meta.model_name for m in deleted} | {type(obj)._meta.model_name}
    severity = 'high' if (research_keys & RESEARCH_DATA_MODELS or research_metadata) else 'normal'

    confirm_phrase = None
    if type(obj)._meta.model_name == 'session':
        confirm_phrase = obj.subject.identifier

    return {
        "object": {"model": type(obj)._meta.model_name, "model_label": str(type(obj)._meta.verbose_name),
                   "id": obj.pk, "label": _label(obj)},
        "can_delete": not blocked,
        "blocked_by": _entries(blocked),
        "will_delete": _entries(deleted),
        "will_unlink": _entries(unlinked),
        "files": {"count": file_count, "bytes": file_bytes},
        "severity": severity,
        "confirm_phrase": confirm_phrase,
    }
