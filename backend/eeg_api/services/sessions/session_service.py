from typing import Any

from django.contrib.contenttypes.models import ContentType

from eeg_api.models import MetaDataGroupInstance, Session
from eeg_api.services.sessions.snapshots import build_session_snapshot, form_labels, snapshot_forms


def ensure_snapshot(session: Session) -> dict[str, Any]:
    if not session.snapshot:
        session.snapshot = build_session_snapshot(session)
        session.save(update_fields=['snapshot', 'changed_at'])
    return session.snapshot


def form_instance(session: Session, group, component_id, repeat=0, create=False):
    source = MetaDataGroupInstance.CreationSource.COMPONENT
    without_place = {'component': None, 'creation_source': source}
    place = without_place if component_id is None else {'component_id': component_id}
    form = {'content_type': ContentType.objects.get_for_model(Session), 'object_id': session.id, 'group': group, 'repeat': repeat}
    forms = MetaDataGroupInstance.objects.filter(**form)
    instance = forms.filter(**place).first()
    if instance is None and component_id is not None and not repeat:
        instance = forms.filter(**without_place).first()
        if instance is not None and create:
            instance.component_id = component_id
            instance.save(update_fields=['component', 'changed_at'])
    if instance is None and create:
        instance, _created = MetaDataGroupInstance.objects.get_or_create(**form, **place, defaults={'creation_source': source})
    return instance


def form_names(instances, snapshot, unplaced_as_today=False) -> dict[int, str]:
    label_of = {place: label for place, (label, _component, _form) in form_labels(snapshot).items()}
    kept_forms, names = snapshot_forms(snapshot), {}

    def is_additional(instance):
        is_manual = instance.creation_source == MetaDataGroupInstance.CreationSource.MANUAL
        return (instance.component_id, instance.repeat) not in label_of and (is_manual or instance.component_id is not None)

    for instance in sorted(instances, key=is_additional):
        of_today = unplaced_as_today and not is_additional(instance)
        kept_name = None if of_today else kept_forms.get(instance.group_id, {}).get('group_name')
        name = label_of.get((instance.component_id, instance.repeat), kept_name or instance.group.name)
        reserved = label_of.values() if is_additional(instance) else ()
        names[instance.id] = _unused(name, {*names.values(), *reserved})
    return names


def _unused(name, taken):
    unique, number = name, 2
    while unique in taken:
        unique, number = f'{name} ({number})', number + 1
    return unique


def device_label(instance) -> str:
    model = (instance.device_snapshot or {}).get('device_model') or {}
    name = model.get('name') or (instance.device_model.name if instance.device_model_id else f"#{instance.pk}")
    return f"{name} ({model['manufacturer']})" if model.get('manufacturer') else name
