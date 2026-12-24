import os
from collections import defaultdict
from urllib.parse import urlencode

from django.contrib.contenttypes.models import ContentType
from django.db import router
from django.db.models import FileField, ProtectedError, QuerySet, RestrictedError
from django.db.models.deletion import Collector

from eeg_api.audit import get_current_user
from eeg_api.permissions import own_row_allowed

MAX_EXAMPLES = 5

RESEARCH_DATA_MODELS = {
    'session', 'recording', 'deviceinstance', 'presentationrun', 'triggerevent',
    'biosignalstream', 'biosignalsample', 'documentconfirmation', 'registration',
}
RESEARCH_METADATA_PARENTS = {'session', 'deviceinstance'}


def _found(path, name):
    return f"{path}?{urlencode({'q': name})}"


def _session(session):
    parts = [session.subject.identifier, session.event.name, f"{session.phase.order}. {session.page_group.name}"]
    return ' · '.join(parts), f"/sessions/list?{urlencode({'study': session.event_id, 'q': session.subject.identifier})}"


def _study(event, *names, tab=''):
    return ' · '.join([event.name, *names]), f"/events/{event.pk}{f'?tab={tab}' if tab else ''}"


def _filled_form(instance):
    target = instance.content_type.model_class().objects.filter(pk=instance.object_id).first()
    if target is None:
        return instance.group.name, ''
    text, path = _describe(target)
    return f"{instance.group.name} · {text}", path


def _phase(phase, *names):
    return _study(phase.event_group.event, phase.event_group.name, phase.page_group.name, *names, tab='design')


DESCRIBE = {
    'session': _session,
    'recording': lambda o: (f"{os.path.basename(o.file.name or '') or o.pk} · {_session(o.session)[0]}", _session(o.session)[1]),
    'presentationrun': lambda o: ((f"{o.playlist_name} · {_session(o.session)[0]}", _session(o.session)[1]) if o.session_id
                                  else (o.playlist_name or f'#{o.pk}', '')),
    'deviceinstance': lambda o: _session(o.session),
    'documentconfirmation': lambda o: (f"{o.document_name or o.component_name} · {_session(o.session)[0]}",
                                       _session(o.session)[1]),
    'biosignalstream': lambda o: (f"{o.modality.name} · {_session(o.session)[0]}", _session(o.session)[1]),
    'invitation': lambda o: _session(o.session),
    'metadatagroupinstance': _filled_form,
    'metadatavalue': lambda o: (f"{o.definition.name} · {_filled_form(o.instance)[0]}", _filled_form(o.instance)[1]),
    'event': _study,
    'eventgroup': lambda o: _study(o.event, o.name, tab='design'),
    'eventrole': lambda o: _study(o.event, o.name, tab='team'),
    'eventpagegroup': lambda o: _study(o.event, o.page_group.name, tab='design'),
    'eventdevicemodel': lambda o: _study(o.event, o.device_model.name, tab='design'),
    'eventgrouppagegroup': _phase,
    'eventgrouppagegroupdevice': lambda o: _phase(o.phase, o.device_from_pool.device_model.name),
    'eventsubjectassignment': lambda o: _study(o.event, o.subject.identifier, *([o.group.name] if o.group else []),
                                               tab='subjects'),
    'eventstaffassignment': lambda o: _study(o.role.event, str(o.user), o.role.name, tab='team'),
    'eventgallery': lambda o: _study(o.event, tab='details'),
    'subjectprofile': lambda o: (o.identifier, _found('/masterdata/subjects', o.identifier)),
    'component': lambda o: (o.name, _found('/events/components', o.name)),
    'page': lambda o: (o.name, f'/events/pages/{o.pk}'),
    'pagegroup': lambda o: (o.name, f'/events/page-groups/{o.pk}'),
    'pagecomponent': lambda o: (f'{o.page.name} · {o.component.name}', f'/events/pages/{o.page_id}'),
    'pagegrouppage': lambda o: (f'{o.page_group.name} · {o.page.name}', f'/events/page-groups/{o.page_group_id}'),
    'playlist': lambda o: (o.name, _found('/stimuli/playlists', o.name)),
    'stimulus': lambda o: (o.name, _found('/stimuli/items', o.name)),
    'playliststimulus': lambda o: (f'{o.playlist.name} · {o.stimulus.name}', _found('/stimuli/playlists', o.playlist.name)),
    'triggergroup': lambda o: (o.name, _found('/triggers/groups', o.name)),
    'triggerpair': lambda o: (o.name, _found('/triggers/pairs', o.name)),
    'metadatagroup': lambda o: (o.name, _found('/metadata/groups', o.name)),
    'metadatadefinition': lambda o: (o.name, _found('/metadata/definitions', o.name)),
    'metadatagroupdefinition': lambda o: (f'{o.group.name} · {o.definition.name}', _found('/metadata/groups', o.group.name)),
    'devicemodel': lambda o: (o.name, _found('/masterdata/device-models', o.name)),
    'devicemodeleegchannel': lambda o: (f'{o.device_model.name} · {o.eeg_channel.name}',
                                        _found('/masterdata/device-models', o.device_model.name)),
}


def _hidden(obj):
    user = get_current_user()
    if user is None or not user.is_authenticated:
        return False
    owner = {'metadatavalue': 'instance', 'eventsubjectassignment': 'subject'}.get(obj._meta.model_name)
    return not own_row_allowed(user, getattr(obj, owner) if owner else obj, 'view')


def _describe(obj):
    try:
        describe = DESCRIBE.get(obj._meta.model_name)
        if describe:
            return describe(obj)
        return str(getattr(obj, 'name', '') or obj), ''
    except Exception:
        return f"#{obj.pk}", ''


def _label(obj):
    return _describe(obj)[0]


class _Bucket:
    def __init__(self):
        self.count = 0
        self.examples = []
        self.links = []

    def _example(self, obj):
        if len(self.examples) < MAX_EXAMPLES and not _hidden(obj):
            text, path = _describe(obj)
            self.examples.append(text)
            self.links.append(path)

    def add(self, objs):
        for obj in objs:
            self.count += 1
            self._example(obj)

    def add_count(self, count, sample):
        self.count += count
        for obj in sample:
            self._example(obj)


def _entries(buckets):
    result = []
    for model, bucket in sorted(buckets.items(), key=lambda item: item[0]._meta.model_name):
        if bucket.count:
            result.append({
                "model": model._meta.model_name,
                "model_label": str(model._meta.verbose_name_plural),
                "count": bucket.count,
                "examples": bucket.examples,
                "links": bucket.links,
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


def build_delete_preview(obj, extra_blockers=None, also_deleted=()):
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

    for model, objects in also_deleted:
        deleted[model].add(objects)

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
