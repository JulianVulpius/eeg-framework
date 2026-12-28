from collections import Counter

from django.utils import timezone

from eeg_api.models import (
    Component, DeviceModelEEGChannel, EventGroupPageGroupDevice, MediaAsset, MetaDataDefinition, MetaDataGroup,
    MetaDataGroupDefinition, PageComponent, PageGroupPage, Playlist, Session, TriggerGroup,
)

SESSION_SNAPSHOT_VERSION = 1
DEVICE_SNAPSHOT_VERSION = 1
FORM_COMPONENT_TYPES = ("METADATA_FORM", "ADDON")


def _form_snapshot(group_id):
    group = MetaDataGroup.objects.filter(pk=group_id).first() if group_id else None
    if group is None:
        return None
    definitions = MetaDataGroupDefinition.objects.filter(group_id=group.pk).select_related('definition').order_by('order')
    return {
        "group_id": group.pk,
        "group_name": group.name,
        "group_description": group.description or "",
        "definitions": [
            {
                "id": link.definition.pk,
                "name": link.definition.name,
                "description": link.definition.description or "",
                "expected_data_type": link.definition.expected_data_type,
                "is_required": link.is_required,
                "condition": link.condition,
                "min_value": link.definition.min_value,
                "max_value": link.definition.max_value,
                "max_length": link.definition.max_length,
                "choices": link.definition.choices or [],
                "exclusive_choices": link.definition.exclusive_choices or [],
                "scale_min_label": link.definition.scale_min_label or '',
                "scale_max_label": link.definition.scale_max_label or '',
            }
            for link in definitions
        ],
    }


def _media_snapshot(asset_id):
    asset = MediaAsset.objects.filter(pk=asset_id).first() if asset_id else None
    if asset is None:
        return None
    try:
        url = asset.file.url if asset.file else None
    except ValueError:
        url = None
    return {"id": asset.pk, "name": asset.original_filename, "media_type": asset.media_type,
            "url": url, "alt_text": asset.alt_text or ""}


def _named(model, pk):
    found = model.objects.filter(pk=pk).first() if pk else None
    return {"id": found.pk, "name": found.name} if found else None


def _component_snapshot(comp):
    kind, settings = comp.component_type.identifier, comp.parameter or {}
    entry = {"id": comp.pk, "name": comp.name, "type": kind, "parameters": settings}
    if kind in FORM_COMPONENT_TYPES:
        entry["form"] = _form_snapshot(settings.get("metadata_group_id"))
    if kind == "ADDON":
        entry["addon_media"] = _media_list(settings)
    elif kind == "GALLERY" or kind == "MEDIA" and settings.get("media_asset_ids"):
        entry["gallery"] = _media_list(settings)
    elif kind in ("DOCUMENT", "MEDIA"):
        entry["media"] = _media_snapshot(settings.get("media_asset_id"))
    elif kind == "PRESENTATION":
        entry["presentation"] = {"playlist": _named(Playlist, settings.get("playlist")),
                                 "trigger_group": _named(TriggerGroup, settings.get("trigger_group"))}
    return entry


def _media_list(settings):
    files = [_media_snapshot(asset_id) for asset_id in settings.get("media_asset_ids") or []]
    return [file for file in files if file]


def _page_snapshot(page):
    links = PageComponent.objects.filter(page_id=page.pk).select_related('component__component_type').order_by('order')
    return {"id": page.pk, "name": page.name, "scope": page.scope or "ALL",
            "components": [_component_snapshot(link.component) for link in links]}


def _pages_of(page_group):
    links = PageGroupPage.objects.filter(page_group_id=page_group.pk).select_related('page').order_by('order')
    return [_page_snapshot(link.page) for link in links]


def _planned_devices(phase):
    plan = EventGroupPageGroupDevice.objects.filter(phase=phase).select_related('device_from_pool__device_model').order_by('id')
    return [{"id": entry.device_from_pool.device_model.pk, "name": entry.device_from_pool.device_model.name, "plan_id": entry.pk}
            for entry in plan]


def preview_pages(component=None, page=None, page_group=None):
    if component is not None:
        return [{"id": 0, "name": component.name, "scope": "ALL", "components": [_component_snapshot(component)]}]
    return [_page_snapshot(page)] if page is not None else _pages_of(page_group)


def build_session_snapshot(session):
    phase = session.phase
    group = phase.event_group
    event = group.event
    page_group = phase.page_group
    location = session.location if session.location_id else None
    return {
        "schema_version": SESSION_SNAPSHOT_VERSION,
        "captured_at": timezone.now().isoformat(),
        "event": {"id": event.pk, "name": event.name},
        "event_group": {"id": group.pk, "name": group.name},
        "phase": {"id": phase.pk, "order": phase.order, "page_group_id": page_group.pk,
                  "page_group_name": page_group.name},
        "location": {"id": location.pk, "name": location.name} if location else None,
        "devices": _planned_devices(phase),
        "pages": _pages_of(page_group),
    }


def phase_snapshot(phase):
    return build_session_snapshot(Session(phase=phase))


def snapshot_in_phase(snapshot, phase):
    if not snapshot:
        return snapshot
    group, plan = phase.event_group, {entry["id"]: entry["plan_id"] for entry in _planned_devices(phase)}
    moved = {**snapshot, "event_group": {"id": group.pk, "name": group.name},
             "phase": {**snapshot.get("phase", {}), "id": phase.pk, "order": phase.order}}
    if "devices" in snapshot:
        moved["devices"] = [{**device, "plan_id": plan.get(device["id"], device["plan_id"])} for device in snapshot["devices"]]
    return moved


def build_device_snapshot(device_model, phase_config=None):
    if device_model is None:
        return {"schema_version": DEVICE_SNAPSHOT_VERSION, "device_model": None, "channels": [],
                "expected_channels": list(phase_config.expected_channels or []) if phase_config else []}
    channels = DeviceModelEEGChannel.objects.filter(device_model_id=device_model.pk).values_list('eeg_channel__name', 'position')
    by_position = sorted(channels, key=lambda channel: (channel[1] is None, channel[1] or 0, channel[0]))
    manufacturer = device_model.manufacturer.name if device_model.manufacturer_id else None
    return {
        "schema_version": DEVICE_SNAPSHOT_VERSION,
        "device_model": {"id": device_model.pk, "name": device_model.name, "manufacturer": manufacturer},
        "channels": [name for name, _position in by_position],
        "expected_channels": list(phase_config.expected_channels or []) if phase_config else [],
        "phase_config_id": phase_config.pk if phase_config else None,
    }


def snapshot_forms(snapshot):
    forms = {}
    for page in (snapshot or {}).get("pages", []):
        for comp in page.get("components", []):
            form = comp.get("form")
            if form and form.get("group_id") is not None:
                forms.setdefault(form["group_id"], form)
    return forms


def still_asked(questions, existing):
    gone = {question["id"] for question in questions} - existing
    return [{**question, "is_required": question.get("is_required", True)
             and (question.get("condition") or {}).get("question") not in gone}
            for question in questions if question["id"] not in gone]


def placed_pages(snapshot):
    seen = Counter()
    for page in (snapshot or {}).get("pages", []):
        placed = []
        for comp in page.get("components", []):
            placed.append((comp, seen[comp.get("id")]))
            seen[comp.get("id")] += 1
        yield page, placed


def places(snapshot):
    for page, placed in placed_pages(snapshot):
        for comp, repeat in placed:
            yield page, comp, repeat


def needed_templates(snapshot):
    for _page, component, _repeat in places(snapshot):
        settings, form = component.get("parameters") or {}, component.get("form") or {}
        if component.get("type") == "RECORDING_UPLOAD":
            yield Component, component.get("id")
        elif component.get("type") == "PRESENTATION":
            yield Playlist, settings.get("playlist")
            yield TriggerGroup, settings.get("trigger_group")
        yield MetaDataGroup, form.get("group_id")
        for question in form.get("definitions", []):
            yield MetaDataDefinition, question["id"]


def is_for_team(page):
    return page.get("scope") == "ADMIN"


def is_in_scope(page, scope):
    return {"ADMIN": is_for_team(page), "SUBJECT": not is_for_team(page)}.get(scope, True)


def places_in(snapshot, scope):
    return {(comp.get("id"), repeat) for page, comp, repeat in places(snapshot) if is_in_scope(page, scope)}


def place_key(component_id, repeat=0):
    return f"{component_id}.{repeat}" if repeat else str(component_id)


def snapshot_component(snapshot, component_id, repeat=0):
    return next((comp for _page, comp, at in places(snapshot) if comp.get("id") == component_id and at == repeat), None)


def place_name(snapshot, component_id, repeat=0):
    found = [(page, comp, at) for page, comp, at in places(snapshot) if comp.get("id") == component_id]
    name, page_name = next(((comp.get("name") or "", page.get("name") or "") for page, comp, at in found if at == repeat),
                           ("", ""))
    if len(found) < 2 or not page_name:
        return name
    same_page = [at for page, _comp, at in found if (page.get("name") or "") == page_name]
    number = f" ({same_page.index(repeat) + 1})" if len(same_page) > 1 else ""
    return f"{name} · {page_name}{number}"


def snapshot_document_components(snapshot):
    result = {}
    for page, comp, repeat in places(snapshot):
        if comp.get("type") == "DOCUMENT":
            result[(comp["id"], repeat)] = {
                "position": len(result) + 1, "name": place_name(snapshot, comp["id"], repeat),
                "media": comp.get("media") or {}, "parameters": comp.get("parameters") or {},
                "scope": page.get("scope") or "ALL"}
    return result


def snapshot_form_components(snapshot):
    result = {}
    for page, comp, repeat in places(snapshot):
        form = comp.get("form")
        if comp.get("type") in FORM_COMPONENT_TYPES and form:
            result[(comp["id"], repeat)] = {"position": len(result) + 1, "name": comp.get("name") or "", "form": form,
                                            "page": page.get("name") or ""}
    _label_forms(result)
    return result


def form_labels(snapshot):
    return {place: (entry["label"], entry["name"], entry["form"])
            for place, entry in snapshot_form_components(snapshot).items()}


def _label_forms(entries):
    by_form = {}
    for place, entry in entries.items():
        by_form.setdefault(entry["form"].get("group_id"), []).append((place, entry))
    for uses in by_form.values():
        components = {place[0] for place, _entry in uses}
        taken = {}
        for (component_id, _repeat), entry in uses:
            parts = [entry["form"].get("group_name") or ""]
            if len(components) > 1:
                parts.append(entry["name"])
            if sum(1 for place, _entry in uses if place[0] == component_id) > 1:
                parts.append(entry["page"])
            label = " · ".join(part for part in parts if part)
            taken[label] = taken.get(label, 0) + 1
            entry["label"] = f"{label} ({taken[label]})" if taken[label] > 1 else label
