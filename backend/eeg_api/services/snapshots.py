from types import SimpleNamespace

from django.utils import timezone

SESSION_SNAPSHOT_VERSION = 1
DEVICE_SNAPSHOT_VERSION = 1


def _real_models():
    from eeg_api import models as m
    return SimpleNamespace(
        PageGroupPage=m.PageGroupPage, PageComponent=m.PageComponent,
        MetaDataGroup=m.MetaDataGroup, MetaDataGroupDefinition=m.MetaDataGroupDefinition,
        DeviceModelEEGChannel=m.DeviceModelEEGChannel, MediaAsset=m.MediaAsset,
        Playlist=m.Playlist, TriggerGroup=m.TriggerGroup,
    )


def _form_snapshot(group_id, models):
    group = models.MetaDataGroup.objects.filter(pk=group_id).first() if group_id else None
    if group is None:
        return None
    definitions = (
        models.MetaDataGroupDefinition.objects
        .filter(group_id=group.pk).select_related('definition').order_by('order')
    )
    return {
        "group_id": group.pk,
        "group_name": group.name,
        "group_description": group.description or "",
        "definitions": [
            {
                "id": gd.definition.pk,
                "name": gd.definition.name,
                "description": gd.definition.description or "",
                "expected_data_type": gd.definition.expected_data_type,
                "is_required": getattr(gd, 'is_required', True),
                "min_value": getattr(gd.definition, 'min_value', None),
                "max_value": getattr(gd.definition, 'max_value', None),
                "max_length": getattr(gd.definition, 'max_length', None),
                "choices": getattr(gd.definition, 'choices', None) or [],
                "exclusive_choices": getattr(gd.definition, 'exclusive_choices', None) or [],
                "scale_min_label": getattr(gd.definition, 'scale_min_label', '') or '',
                "scale_max_label": getattr(gd.definition, 'scale_max_label', '') or '',
            }
            for gd in definitions
        ],
    }


def _media_snapshot(asset_id, models):
    asset_model = getattr(models, 'MediaAsset', None)
    if not asset_id or asset_model is None:
        return None
    asset = asset_model.objects.filter(pk=asset_id).first()
    if asset is None:
        return None
    try:
        url = asset.file.url if asset.file else None
    except ValueError:
        url = None
    return {"id": asset.pk, "name": asset.original_filename, "media_type": asset.media_type,
            "url": url, "alt_text": asset.alt_text or ""}


def _presentation_snapshot(parameters, models):
    def named(model, pk):
        found = getattr(models, model).objects.filter(pk=pk).first() if pk and hasattr(models, model) else None
        return {"id": found.pk, "name": found.name} if found else None
    return {"playlist": named('Playlist', parameters.get('playlist')),
            "trigger_group": named('TriggerGroup', parameters.get('trigger_group'))}


def _component_snapshot(comp, models):
    entry = {
        "id": comp.pk,
        "name": comp.name,
        "type": comp.component_type.identifier,
        "parameters": comp.parameter or {},
    }
    if entry["type"] in ("METADATA_FORM", "ADDON"):
        entry["form"] = _form_snapshot((comp.parameter or {}).get("metadata_group_id"), models)
    if entry["type"] == "ADDON":
        files = [_media_snapshot(asset_id, models) for asset_id in (comp.parameter or {}).get("media_asset_ids") or []]
        entry["addon_media"] = [file for file in files if file]
    elif entry["type"] in ("MEDIA", "DOCUMENT"):
        entry["media"] = _media_snapshot((comp.parameter or {}).get("media_asset_id"), models)
    elif entry["type"] == "GALLERY":
        images = [_media_snapshot(asset_id, models) for asset_id in (comp.parameter or {}).get("media_asset_ids") or []]
        entry["gallery"] = [image for image in images if image]
    elif entry["type"] == "PRESENTATION":
        entry["presentation"] = _presentation_snapshot(comp.parameter or {}, models)
    return entry


def _page_snapshot(page, models):
    links = (models.PageComponent.objects.filter(page_id=page.pk)
             .select_related('component__component_type').order_by('order'))
    return {"id": page.pk, "name": page.name, "scope": page.scope or "ALL",
            "components": [_component_snapshot(link.component, models) for link in links]}


def preview_pages(component=None, page=None, page_group=None, models=None):
    models = models or _real_models()
    if component is not None:
        return [{"id": 0, "name": component.name, "scope": "ALL", "components": [_component_snapshot(component, models)]}]
    if page is not None:
        return [_page_snapshot(page, models)]
    links = models.PageGroupPage.objects.filter(page_group_id=page_group.pk).select_related('page').order_by('order')
    return [_page_snapshot(link.page, models) for link in links]


def build_session_snapshot(session, models=None):
    models = models or _real_models()
    phase = session.phase
    group = phase.event_group
    event = group.event
    page_group = phase.page_group

    pages = []
    for pgp in models.PageGroupPage.objects.filter(page_group_id=page_group.pk).select_related('page').order_by('order'):
        page = pgp.page
        components = []
        for pc in (models.PageComponent.objects.filter(page_id=page.pk)
                   .select_related('component__component_type').order_by('order')):
            components.append(_component_snapshot(pc.component, models))
        pages.append({"id": page.pk, "name": page.name, "scope": page.scope or "ALL", "components": components})

    location = session.location if session.location_id else None
    return {
        "schema_version": SESSION_SNAPSHOT_VERSION,
        "captured_at": timezone.now().isoformat(),
        "event": {"id": event.pk, "name": event.name},
        "event_group": {"id": group.pk, "name": group.name},
        "phase": {"id": phase.pk, "order": phase.order, "page_group_id": page_group.pk,
                  "page_group_name": page_group.name},
        "location": {"id": location.pk, "name": location.name} if location else None,
        "pages": pages,
    }


def build_device_snapshot(device_model, phase_config=None, models=None):
    models = models or _real_models()
    if device_model is None:
        return {"schema_version": DEVICE_SNAPSHOT_VERSION, "device_model": None, "channels": [],
                "expected_channels": list(phase_config.expected_channels or []) if phase_config else []}
    link_model = models.DeviceModelEEGChannel
    fields = ['eeg_channel__name', 'position'] if any(f.name == 'position' for f in link_model._meta.get_fields()) \
        else ['eeg_channel__name']
    links = [tuple(row) + (None,) * (2 - len(row)) for row in
             link_model.objects.filter(device_model_id=device_model.pk).values_list(*fields)]
    links.sort(key=lambda link: (link[1] is None, link[1] or 0, link[0]))
    channels = [name for name, _position in links]
    manufacturer = device_model.manufacturer.name if device_model.manufacturer_id else None
    return {
        "schema_version": DEVICE_SNAPSHOT_VERSION,
        "device_model": {"id": device_model.pk, "name": device_model.name, "manufacturer": manufacturer},
        "channels": channels,
        "expected_channels": list(phase_config.expected_channels or []) if phase_config else [],
        "phase_config_id": phase_config.pk if phase_config else None,
    }


FORM_COMPONENT_TYPES = ("METADATA_FORM", "ADDON")


def snapshot_forms(snapshot):
    forms = {}
    for page in (snapshot or {}).get("pages", []):
        for comp in page.get("components", []):
            form = comp.get("form")
            if form and form.get("group_id") is not None:
                forms.setdefault(form["group_id"], form)
    return forms


def snapshot_component(snapshot, component_id):
    for page in (snapshot or {}).get("pages", []):
        for comp in page.get("components", []):
            if comp.get("id") == component_id:
                return comp
    return None


def snapshot_document_components(snapshot):
    result = {}
    for page in (snapshot or {}).get("pages", []):
        for comp in page.get("components", []):
            if comp.get("type") == "DOCUMENT" and comp.get("id") not in result:
                result[comp["id"]] = {"position": len(result) + 1, "name": comp.get("name") or "",
                                      "media": comp.get("media") or {}, "parameters": comp.get("parameters") or {},
                                      "scope": page.get("scope") or "ALL"}
    return result


def snapshot_form_components(snapshot):
    result = {}
    for page in (snapshot or {}).get("pages", []):
        for comp in page.get("components", []):
            form = comp.get("form")
            if comp.get("type") in FORM_COMPONENT_TYPES and form and comp.get("id") not in result:
                result[comp["id"]] = {"position": len(result) + 1, "name": comp.get("name") or "", "form": form}
    return result
