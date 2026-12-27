from typing import Any

from django.contrib.contenttypes.models import ContentType

from eeg_api.models import MetaDataGroupInstance, Session
from eeg_api.services.sessions.snapshots import build_session_snapshot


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


def device_label(instance) -> str:
    model = (instance.device_snapshot or {}).get('device_model') or {}
    name = model.get('name') or (instance.device_model.name if instance.device_model_id else f"#{instance.pk}")
    return f"{name} ({model['manufacturer']})" if model.get('manufacturer') else name
