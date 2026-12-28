import os
from collections import defaultdict
from urllib.parse import urlencode

from django.contrib.contenttypes.models import ContentType
from django.db import router
from django.db.models import FileField, ProtectedError, QuerySet, RestrictedError
from django.db.models.deletion import Collector

from eeg_api.audit import get_current_user
from eeg_api.models import MetaDataGroupInstance, MetaDataValue, Session
from eeg_api.permissions import hidden_form_tables, in_visible_study, own_row_allowed
from eeg_api.services.participants.take_home import public_state

MAX_EXAMPLES = 5

RESEARCH_DATA_MODELS = {
    'session', 'recording', 'deviceinstance', 'presentationrun', 'triggerevent',
    'biosignalstream', 'biosignalsample', 'documentconfirmation', 'registration',
}
RESEARCH_METADATA_PARENTS = {'session', 'deviceinstance'}
ONLY_COUNTED = {'biosignalsample', 'triggerevent'}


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


def _part_of(name, owner):
    title, place = owner
    return f'{name} · {title}', place


DESCRIBE = {
    'session': _session,
    'recording': lambda row: _part_of(os.path.basename(row.file.name or '') or row.pk, _session(row.session)),
    'presentationrun': lambda row: (
        _part_of(row.playlist_name, _session(row.session)) if row.session_id else (row.playlist_name or f'#{row.pk}', '')),
    'deviceinstance': lambda row: _session(row.session),
    'documentconfirmation': lambda row: _part_of(row.document_name or row.component_name, _session(row.session)),
    'biosignalstream': lambda row: _part_of(row.modality.name, _session(row.session)),
    'invitation': lambda row: _session(row.session),
    'metadatagroupinstance': _filled_form,
    'metadatavalue': lambda row: _part_of(row.definition.name, _filled_form(row.instance)),
    'event': _study,
    'eventgroup': lambda row: _study(row.event, row.name, tab='design'),
    'eventrole': lambda row: _study(row.event, row.name, tab='team'),
    'eventpagegroup': lambda row: _study(row.event, row.page_group.name, tab='design'),
    'eventdevicemodel': lambda row: _study(row.event, row.device_model.name, tab='design'),
    'eventgrouppagegroup': _phase,
    'eventgrouppagegroupdevice': lambda row: _phase(row.phase, row.device_from_pool.device_model.name),
    'eventsubjectassignment': lambda row: _study(row.event, row.subject.identifier, *([row.group.name] if row.group else []),
                                               tab='subjects'),
    'eventstaffassignment': lambda row: _study(row.role.event, str(row.user), row.role.name, tab='team'),
    'eventgallery': lambda row: _study(row.event, tab='details'),
    'subjectprofile': lambda row: (row.identifier, _found('/masterdata/subjects', row.identifier)),
    'component': lambda row: (row.name, _found('/events/components', row.name)),
    'page': lambda row: (row.name, f'/events/pages/{row.pk}'),
    'pagegroup': lambda row: (row.name, f'/events/page-groups/{row.pk}'),
    'pagecomponent': lambda row: (f'{row.page.name} · {row.component.name}', f'/events/pages/{row.page_id}'),
    'pagegrouppage': lambda row: (f'{row.page_group.name} · {row.page.name}', f'/events/page-groups/{row.page_group_id}'),
    'playlist': lambda row: (row.name, _found('/stimuli/playlists', row.name)),
    'stimulus': lambda row: (row.name, _found('/stimuli/items', row.name)),
    'playliststimulus': lambda row: (f'{row.playlist.name} · {row.stimulus.name}',
                                     _found('/stimuli/playlists', row.playlist.name)),
    'triggergroup': lambda row: (row.name, _found('/triggers/groups', row.name)),
    'triggerpair': lambda row: (row.name, _found('/triggers/pairs', row.name)),
    'metadatagroup': lambda row: (row.name, _found('/metadata/groups', row.name)),
    'metadatadefinition': lambda row: (row.name, _found('/metadata/definitions', row.name)),
    'metadatagroupdefinition': lambda row: (f'{row.group.name} · {row.definition.name}',
                                            _found('/metadata/groups', row.group.name)),
    'devicemodel': lambda row: (row.name, _found('/masterdata/device-models', row.name)),
    'devicemodeleegchannel': lambda row: (f'{row.device_model.name} · {row.eeg_channel.name}',
                                        _found('/masterdata/device-models', row.device_model.name)),
}


def _hidden(obj):
    user = get_current_user()
    if user is None or not user.is_authenticated:
        return False
    owner = {'metadatavalue': 'instance', 'eventsubjectassignment': 'subject'}.get(obj._meta.model_name)
    row = getattr(obj, owner) if owner else obj
    return _private_table(row) in hidden_form_tables(user) or not own_row_allowed(user, row, 'view') or \
        not in_visible_study(user, obj)


def _private_table(row):
    if isinstance(row, MetaDataGroupInstance):
        return row.content_type.model
    return 'session' if isinstance(getattr(row, 'session', row), Session) else None


def _describe(obj):
    try:
        describe = DESCRIBE.get(obj._meta.model_name)
        if describe:
            return describe(obj)
        return str(getattr(obj, 'name', '') or obj), ''
    except Exception:
        return f"#{obj.pk}", ''


class _Bucket:
    def __init__(self):
        self.count = 0
        self.examples = []
        self.links = []

    def _example(self, obj):
        if len(self.examples) < MAX_EXAMPLES and obj._meta.model_name not in ONLY_COUNTED and not _hidden(obj):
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


def build_delete_preview(obj, extra_blockers=(), also_deleted=()):
    collector = Collector(using=router.db_for_write(type(obj)), origin=obj)
    blocked, deleted, unlinked = defaultdict(_Bucket), defaultdict(_Bucket), defaultdict(_Bucket)
    try:
        collector.collect([obj])
    except ProtectedError as exc:
        _add_each(blocked, exc.protected_objects)
    except RestrictedError as exc:
        _add_each(blocked, exc.restricted_objects)
    for model, objects in extra_blockers:
        if objects:
            blocked[model].add(objects)

    collected = [instance for instances in collector.data.values() for instance in instances]
    _add_each(deleted, (instance for instance in collected if instance != obj))
    for queryset in collector.fast_deletes:
        _add_some(deleted[queryset.model], queryset)
    for model, objects in also_deleted:
        deleted[model].add(objects)
    has_research_answers = _add_forms(deleted, collected)
    for (field, _value), batches in collector.field_updates.items():
        for batch in batches:
            if isinstance(batch, QuerySet):
                _add_some(unlinked[field.model], batch)
            else:
                unlinked[field.model].add(batch)

    name = type(obj)._meta.model_name
    affected = {model._meta.model_name for model, bucket in deleted.items() if bucket.count} | {name}
    return {
        "object": {"model": name, "model_label": str(type(obj)._meta.verbose_name), "id": obj.pk, "label": _describe(obj)[0]},
        "can_delete": not blocked,
        "blocked_by": _entries(blocked),
        "will_delete": _entries(deleted),
        "will_unlink": _entries(unlinked),
        "files": _files_of(collected),
        "severity": 'high' if affected & RESEARCH_DATA_MODELS or has_research_answers else 'normal',
        "confirm_phrase": obj.subject.identifier if name == 'session' else None,
    }


def is_untouched(session):
    if session.notes.strip() or session.finished_at or public_state(session) or session.subject_entry:
        return False
    return not build_delete_preview(session)['will_delete']


def _add_each(buckets, objects):
    for entry in objects:
        buckets[type(entry)].add([entry])


def _add_some(bucket, queryset):
    count = queryset.count()
    if count:
        bucket.add_count(count, list(queryset[:MAX_EXAMPLES]))


def _add_forms(deleted, collected):
    known = {entry.pk for entry in collected if isinstance(entry, MetaDataGroupInstance)}
    ids_of = defaultdict(set)
    for entry in collected:
        if not isinstance(entry, (MetaDataGroupInstance, MetaDataValue)):
            ids_of[type(entry)].add(entry.pk)
    has_research_answers = False
    for model, ids in ids_of.items():
        forms = MetaDataGroupInstance.objects.filter(
            content_type=ContentType.objects.get_for_model(model), object_id__in=ids).exclude(pk__in=known)
        _add_each(deleted, forms)
        if model._meta.model_name in RESEARCH_METADATA_PARENTS and forms:
            has_research_answers = True
    return has_research_answers


def _files_of(objects):
    files = [
        getattr(entry, field.name) for entry in objects for field in entry._meta.get_fields() if isinstance(field, FileField)
    ]
    sizes = [_file_size(file) for file in files if file and file.name]
    return {"count": len(sizes), "bytes": sum(sizes)}
