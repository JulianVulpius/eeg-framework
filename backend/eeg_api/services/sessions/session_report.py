import os
from collections import Counter
from typing import Any

from django.contrib.contenttypes.models import ContentType
from django.db.models import Count, Q
from django.urls import reverse

from eeg_api.models import MetaDataGroupDefinition, MetaDataGroupInstance, Recording, Session
from eeg_api.server_messages import translate
from eeg_api.services.accounts.accounts import display_name
from eeg_api.services.participants.take_home import public_state
from eeg_api.services.sessions.presentation_flow import flow_changes
from eeg_api.services.sessions.session_service import device_label, ensure_snapshot
from eeg_api.services.sessions.snapshots import (
    place_name, places, snapshot_document_components, snapshot_form_components, snapshot_forms,
)
from eeg_api.services.signals.biosignal import stream_summary
from eeg_api.services.signals.signal_files import has_signal
from eeg_api.services.signals.xdf import summary

LAST = 10_000


def generate_report(session: Session) -> dict[str, Any]:
    snapshot = ensure_snapshot(session)
    location = session.location.name if session.location_id else (snapshot.get('location') or {}).get('name')
    subject = session.subject
    return {
        "session_id": session.id,
        "event_name": session.event.name,
        "page_group_name": session.page_group.name,
        "event_group_name": session.event_group.name,
        "phase_order": session.phase.order,
        "subject_identifier": subject.identifier,
        "start_time": session.start_datetime,
        "location_name": location,
        "notes": session.notes,
        "performed_by": display_name(session.created_by),
        "subject_entry": session.subject_entry,
        "take_home": public_state(session),
        "subject_has_account": subject.user_id is not None,
        "subject_has_email": bool(subject.user_id and subject.user.email),
        "snapshot_captured_at": snapshot.get('captured_at'),
        "metadata_groups": _forms(session, snapshot),
        "uploaded_files": _files(session, snapshot),
        "documents": document_report(session, snapshot),
        "devices": _devices(session),
        "presentation_runs": _presentation_runs(session, snapshot),
        "biosignals": _biosignals(session),
    }


def _forms(session, snapshot):
    components, older_forms = snapshot_form_components(snapshot), snapshot_forms(snapshot)
    subject_user_id = session.subject.user_id
    instances = MetaDataGroupInstance.objects.filter(
        content_type=ContentType.objects.get_for_model(Session), object_id=session.id)
    forms = []
    for instance in instances.select_related('group', 'created_by').order_by('created_at'):
        component = components.get((instance.component_id, instance.repeat))
        form = component['form'] if component else older_forms.get(instance.group_id)
        older_name = older_forms.get(instance.group_id, {}).get('group_name') or instance.group.name
        forms.append({
            "group_name": component['label'] if component else older_name,
            "component_id": instance.component_id,
            "position": component['position'] if component else None,
            "manual": instance.creation_source == MetaDataGroupInstance.CreationSource.MANUAL,
            "timestamp": instance.created_at,
            "answers": ordered_answers(instance, form),
            "entered_by": display_name(instance.created_by),
            "entered_by_subject": bool(subject_user_id and instance.created_by_id == subject_user_id),
        })
    return _by_position(forms, 'position', 'timestamp')


def ordered_answers(instance, form):
    values = {value.definition_id: value for value in instance.values.select_related('definition')}
    answers = []
    for question in (form or {}).get('definitions', []):
        value = values.pop(question['id'], None)
        if value is not None:
            answers.append({"question": question['name'], "answer": value.value, "type": question['expected_data_type']})
    return answers + [_answer(value) for value in sorted(values.values(), key=lambda value: value.definition.name.lower())]


def _answer(value):
    return {"question": value.definition.name, "answer": value.value, "type": value.definition.expected_data_type}


def _by_position(entries, position, then):
    return sorted(entries, key=lambda entry: (entry[position] is None, entry[position] or 0, entry[then]))


def _files(session, snapshot):
    slots = [(component['id'], repeat) for _page, component, repeat in places(snapshot)
             if component.get('type') == 'RECORDING_UPLOAD']
    slot_positions = {place: position for position, place in enumerate(slots, start=1)}
    files = []
    for recording in Recording.objects.filter(session=session).select_related('category', 'device_instance__device_model'):
        if not recording.metadata:
            has_signal(recording)
        files.append({
            "id": recording.id,
            "type": recording.get_recording_type_display(),
            "recording_type": recording.recording_type,
            "category": recording.category.name if recording.category_id else "",
            "slot": recording.slot_label,
            "slot_position": slot_positions.get((recording.component_id, recording.repeat)),
            "name": os.path.basename(recording.file.name) if recording.file and recording.file.name else "",
            "description": recording.description,
            "device": device_label(recording.device_instance) if recording.device_instance_id else "",
            "device_instance_id": recording.device_instance_id,
            "url": recording.file.url if recording.file else None,
            "lsl": _signals_in(recording.metadata),
        })
    return _by_position(files, 'slot_position', 'id')


def _signals_in(metadata):
    if not isinstance(metadata, dict) or metadata.get('format') != 'xdf':
        return None
    return {
        "streams": summary(metadata),
        "duration_s": metadata.get('duration_s'),
        "warnings": translate(metadata.get('warnings', [])),
        "error": translate(metadata['error']) if metadata.get('error') else None,
        "trigger_check": metadata.get('trigger_check'),
    }


def _devices(session):
    setups = session.device_instances.select_related('device_model', 'metadata_overwrite_instance').order_by('created_at', 'id')
    devices = []
    for setup in setups:
        channels = setup.final_channels or {}
        devices.append({
            "id": setup.id,
            "name": device_label(setup),
            "set_up_at": setup.created_at,
            "expected_channels": (setup.device_snapshot or {}).get('expected_channels') or [],
            "channels": channels,
            "channel_status_counts": dict(Counter(channels.values())),
            "problem_channels": sorted(name for name, state in channels.items() if state != 'GOOD'),
            "settings": _device_settings(setup),
            "recording_count": setup.recordings.count(),
        })
    return devices


def _device_settings(setup):
    form = setup.metadata_overwrite_instance
    if form is None:
        return []
    order = dict(MetaDataGroupDefinition.objects.filter(group_id=form.group_id).values_list('definition_id', 'order'))
    values = sorted(form.values.select_related('definition'),
                    key=lambda value: (order.get(value.definition_id, LAST), value.definition.name.lower()))
    return [_answer(value) for value in values]


def _presentation_runs(session, snapshot):
    uses, planned_flow = Counter(), {}
    for _page, component, repeat in places(snapshot):
        uses[component.get('id')] += 1
        if component.get('type') == 'PRESENTATION':
            planned_flow[(component.get('id'), repeat)] = (component.get('parameters') or {}).get('flow')
    is_trigger = Q(events__kind='trigger')
    runs = session.presentation_runs.annotate(
        trigger_count=Count('events', filter=is_trigger),
        problem_count=Count('events', filter=is_trigger & ~Q(events__status='confirmed')))
    return [{
        "id": run.id,
        "playlist_name": run.playlist_name,
        "place": place_name(snapshot, run.component_id, run.repeat) if uses[run.component_id] > 1 else "",
        "changes": flow_changes(planned_flow.get((run.component_id, run.repeat)), run.settings),
        "shuffled": bool((run.settings or {}).get('shuffle')),
        "order": _shuffled_order(run.settings or {}),
        "status": run.status,
        "started_at": run.started_at,
        "ended_at": run.ended_at,
        "trigger_count": run.trigger_count,
        "problem_count": run.problem_count,
        "export_url": reverse('presentation-runs-export', args=[run.id]),
    } for run in runs.order_by('started_at')]


def _shuffled_order(settings):
    if not settings.get('shuffle'):
        return []
    return [stimulus.get('name') or '' for stimulus in settings.get('stimuli') or [] if isinstance(stimulus, dict)]


def _biosignals(session):
    return [{
        "id": stream.id,
        "modality": stream.modality.name,
        "modality_identifier": stream.modality.identifier,
        "unit": stream.unit,
        "source": stream.source,
        "device": device_label(stream.device_instance) if stream.device_instance_id else "",
        "started_at": stream.started_at,
        "ended_at": stream.ended_at,
        "notes": stream.notes,
        "summary": stream_summary(stream),
    } for stream in session.biosignal_streams.select_related('modality', 'device_instance__device_model')]


def document_report(session: Session, snapshot=None):
    snapshot = snapshot if snapshot is not None else ensure_snapshot(session)
    confirmations = {(entry.component_id, entry.repeat): entry
                     for entry in session.document_confirmations.select_related('confirmed_by')}
    items = []
    for place, entry in snapshot_document_components(snapshot).items():
        items.append(_document_item(place, entry['name'], (entry['media'] or {}).get('name') or '',
                                    bool(entry['parameters'].get('require_confirm')),
                                    confirmations.pop(place, None)))
    for place, confirmation in confirmations.items():
        items.append(_document_item(place, confirmation.component_name, confirmation.document_name,
                                    True, confirmation))
    return items


def _document_item(place, name, document_name, require_confirm, confirmation):
    return {
        "component_id": place[0],
        "repeat": place[1],
        "component_name": name,
        "document_name": document_name,
        "require_confirm": require_confirm,
        "confirmed_at": confirmation.confirmed_at if confirmation else None,
        "confirmed_by": display_name(confirmation.confirmed_by) if confirmation else "",
        "by_subject": bool(confirmation and confirmation.by_subject),
    }
