import os
from collections import Counter
from typing import Dict, Any

from django.contrib.contenttypes.models import ContentType
from django.db.models import Count, Q
from django.urls import reverse
from eeg_api.models import MetaDataGroupDefinition, MetaDataGroupInstance, MetaDataValue, Recording, Session
from eeg_api.services.biosignal import stream_summary
from eeg_api.services.xdf import summary as xdf_summary
from eeg_api.services.conditions import shown_questions
from eeg_api.services.snapshots import (build_session_snapshot, place_name, places, snapshot_document_components,
                                       snapshot_form_components, snapshot_forms)
from eeg_api.server_messages import translate
from eeg_api.services.accounts import display_name
from eeg_api.services.presentation_flow import flow_changes
from eeg_api.services.signal_files import has_signal


def entry_done(session: Session, pages) -> bool:
    return bool(pages) and all(page.get('complete') for page in pages) and (
        session.finished_at is not None or any(page.get('has_data') for page in pages))


def ensure_snapshot(session: Session) -> Dict[str, Any]:
    if not session.snapshot:
        session.snapshot = build_session_snapshot(session)
        session.save(update_fields=['snapshot', 'changed_at'])
    return session.snapshot


def form_instance(session: Session, group, component_id, repeat=0, create=False):
    session_ct = ContentType.objects.get_for_model(Session)
    base = MetaDataGroupInstance.objects.filter(content_type=session_ct, object_id=session.id, group=group, repeat=repeat)
    instance = base.filter(component_id=component_id).first()
    if instance is None and component_id is not None and not repeat:
        instance = base.filter(component__isnull=True).first()
        if instance is not None and create:
            instance.component_id = component_id
            instance.save(update_fields=['component', 'changed_at'])
    if instance is None and create:
        instance = MetaDataGroupInstance.objects.create(
            group=group, content_type=session_ct, object_id=session.id, component_id=component_id, repeat=repeat,
            creation_source=MetaDataGroupInstance.CreationSource.COMPONENT,
        )
    return instance


BULK_CHUNK = 500
BEFORE_RESET = 'before_reset'


def _chunks(values, size=BULK_CHUNK):
    values = list(values)
    for start in range(0, len(values), size):
        yield values[start:start + size]


def load_progress_data(sessions) -> Dict[int, Dict[str, Any]]:
    from eeg_api.models import DeviceInstance, DocumentConfirmation, EventGroupPageGroupDevice, PresentationRun
    sessions = list(sessions)
    data = {session.id: {'instances': [], 'uploaded': set(), 'confirmed': set(), 'planned_configs': set(),
                         'configs_set_up': set(), 'ran': False, 'shown': set(), 'shown_lists': set(), 'shown_names': set()}
            for session in sessions}
    if not data:
        return data
    session_ct = ContentType.objects.get_for_model(Session)
    planned = {}
    for phase_ids in _chunks({session.phase_id for session in sessions}):
        for phase_id, config_id in EventGroupPageGroupDevice.objects.filter(
                phase_id__in=phase_ids).values_list('phase_id', 'id'):
            planned.setdefault(phase_id, set()).add(config_id)
    for session in sessions:
        data[session.id]['planned_configs'] = planned.get(session.phase_id, set())
    for ids in _chunks(data):
        forms = MetaDataGroupInstance.objects.filter(
            content_type=session_ct, object_id__in=ids, creation_source=MetaDataGroupInstance.CreationSource.COMPONENT)
        answers = {}
        for inst in forms:
            inst.answers = answers.setdefault(inst.pk, {})
            data[inst.object_id]['instances'].append(inst)
        for instance_id, definition_id, value in MetaDataValue.objects.filter(instance__in=forms).values_list(
                'instance_id', 'definition_id', 'value'):
            if instance_id in answers:
                answers[instance_id][definition_id] = value
        for session_id, *place in Recording.objects.filter(
                session_id__in=ids, component__isnull=False).values_list('session_id', 'component_id', 'repeat'):
            data[session_id]['uploaded'].add(tuple(place))
        for session_id, *place in DocumentConfirmation.objects.filter(
                session_id__in=ids).values_list('session_id', 'component_id', 'repeat'):
            data[session_id]['confirmed'].add(tuple(place))
        for session_id, playlist_id, name, run_status, component_id, repeat in counted_runs(session_id__in=ids).values_list(
                'session_id', 'playlist_id', 'playlist_name', 'status', 'component_id', 'repeat'):
            data[session_id]['ran'] = True
            if run_status != PresentationRun.Status.COMPLETED:
                continue
            if component_id:
                data[session_id]['shown'].add((component_id, repeat, playlist_id))
            elif playlist_id:
                data[session_id]['shown_lists'].add(playlist_id)
            else:
                data[session_id]['shown_names'].add(name)
        for session_id, config_id in DeviceInstance.objects.filter(
                session_id__in=ids).exclude(phase_config=None).values_list('session_id', 'phase_config_id'):
            data[session_id]['configs_set_up'].add(config_id)
    return data


def counted_runs(**filters):
    from eeg_api.models import PresentationRun
    return PresentationRun.objects.filter(**filters).exclude(settings__has_key=BEFORE_RESET)


def _was_shown(data, comp, repeat):
    playlist = (comp.get('parameters') or {}).get('playlist')
    name = ((comp.get('presentation') or {}).get('playlist') or {}).get('name')
    return bool({(comp.get('id'), repeat, playlist), (comp.get('id'), repeat, None)} & data['shown']) \
        or playlist in data['shown_lists'] or bool(name) and name in data['shown_names']


def page_progress(session: Session, pages, data=None):
    if data is None:
        data = load_progress_data([session])[session.id]
    instances = data['instances']
    by_place = {(inst.component_id, inst.repeat): inst for inst in instances if inst.component_id}
    legacy_by_group = {inst.group_id: inst for inst in instances if not inst.component_id}
    uploaded = data['uploaded']
    confirmed = data['confirmed']
    planned_configs = data['planned_configs']
    configs_set_up = data['configs_set_up']

    progress = []
    seen = {}
    for page in pages:
        complete, has_data = True, False
        for comp in page.get('components', []):
            repeat = comp.get('repeat')
            if repeat is None:
                repeat = seen.get(comp.get('id'), 0)
                seen[comp.get('id')] = repeat + 1
            place = (comp.get('id'), repeat)
            if comp.get('type') in ('METADATA_FORM', 'ADDON') and comp.get('form'):
                form = comp['form']
                inst = by_place.get(place)
                if inst is None and comp['type'] == 'METADATA_FORM' and not repeat:
                    inst = legacy_by_group.get(form.get('group_id'))
                if inst is None:
                    complete = complete and not form.get('definitions')
                    continue
                has_data = True
                answers = inst.answers
                if comp['type'] == 'ADDON':
                    params = comp.get('parameters') or {}
                    done_id = (params.get('outputs_map') or {}).get('_completed_at')
                    if params.get('require_complete', True) and not str(answers.get(done_id, '')).strip():
                        complete = False
                    continue
                asked = shown_questions(form.get('definitions', []), answers)
                for definition in form.get('definitions', []):
                    if definition['id'] in asked and definition.get('is_required', True) \
                            and not str(answers.get(definition['id'], '')).strip():
                        complete = False
            elif comp.get('type') == 'RECORDING_UPLOAD':
                if place in uploaded:
                    has_data = True
                else:
                    complete = False
            elif comp.get('type') == 'DOCUMENT':
                if place in confirmed:
                    has_data = True
                elif (comp.get('parameters') or {}).get('require_confirm'):
                    complete = False
            elif comp.get('type') == 'PRESENTATION':
                if _was_shown(data, comp, repeat):
                    has_data = True
                elif (comp.get('parameters') or {}).get('required', True):
                    complete = False
            elif comp.get('type') == 'DEVICE_SETUP':
                if configs_set_up & planned_configs:
                    has_data = True
                if (comp.get('parameters') or {}).get('require_all_devices') and planned_configs - configs_set_up:
                    complete = False
        progress.append({"complete": complete, "has_data": has_data})
    return progress


def resume_page_index(progress) -> int:
    if not any(p['has_data'] for p in progress):
        return 0
    for index, page in enumerate(progress):
        if not page['complete']:
            return index
    return max(len(progress) - 1, 0)


def trigger_state(recordings) -> str | None:
    total, matched, checked = 0, 0, False
    for recording in recordings:
        meta = recording.metadata if isinstance(recording.metadata, dict) else {}
        check = meta.get('trigger_check') or {}
        if meta.get('format') != 'xdf' or not check.get('triggers_total'):
            continue
        checked = True
        total = max(total, check['triggers_total'])
        matched += check.get('matched') or 0
    if not checked:
        return None
    return 'ok' if matched >= total else ('partial' if matched else 'missing')


def session_statuses(sessions) -> Dict[int, Dict[str, Any]]:
    sessions = list(sessions)
    data = load_progress_data(sessions)
    return {session.id: session_status(session, data[session.id]) for session in sessions}


def session_status(session: Session, data=None) -> Dict[str, Any]:
    if data is None:
        data = load_progress_data([session])[session.id]
    snapshot = ensure_snapshot(session)
    pages = snapshot.get('pages') or []
    progress = page_progress(session, pages, data)
    recordings = list(session.recordings.all())
    setups = list(session.device_instances.all())
    confirmed = {(c.component_id, c.repeat) for c in session.document_confirmations.all()}
    documents_open = sum(1 for _page, comp, repeat in places(snapshot)
                         if comp.get('type') == 'DOCUMENT' and (comp.get('parameters') or {}).get('require_confirm')
                         and (comp.get('id'), repeat) not in confirmed)
    complete = all(p['complete'] for p in progress)
    has_data = any(p['has_data'] for p in progress) or bool(recordings) or data['ran'] or session.finished_at is not None
    return {
        'pages_total': len(progress),
        'pages_complete': sum(1 for p in progress if p['complete']),
        'state': 'complete' if complete and (has_data or not progress) else ('started' if has_data else 'empty'),
        'recordings': len(recordings),
        'xdf': sum(1 for r in recordings if r.file and r.file.name.lower().endswith('.xdf')),
        'trigger_check': trigger_state(recordings),
        'device_setups': len(setups),
        'channels_not_good': sum(1 for setup in setups for value in (setup.final_channels or {}).values()
                                 if value != 'GOOD'),
        'documents_open': documents_open,
        'has_notes': bool((session.notes or '').strip()),
    }


def session_presentation(session) -> Dict[str, Any]:
    from eeg_api.models import PresentationRun
    snapshot = ensure_snapshot(session)
    data = load_progress_data([session])[session.id]
    planned = []
    for _page, comp, repeat in places(snapshot):
        if comp.get('type') != 'PRESENTATION':
            continue
        params = comp.get('parameters') or {}
        planned.append({'component_id': comp.get('id'), 'repeat': repeat, 'name': place_name(snapshot, comp.get('id'), repeat),
                        'playlist': params.get('playlist'), 'trigger_group': params.get('trigger_group'),
                        'flow': params.get('flow'), 'shown': _was_shown(data, comp, repeat)})
    last = None if planned else (
        PresentationRun.objects.filter(session__phase__page_group_id=session.page_group_id, playlist__isnull=False)
        .order_by('-started_at').values('playlist', 'trigger_group').first())
    return {'planned': planned, 'last': last}


RUNNER_KEYS = ("id", "name", "type", "parameters", "form", "media", "gallery", "addon_media", "presentation")


def _runner_component(comp, repeat, confirmations, data):
    entry = {key: comp.get(key) for key in RUNNER_KEYS if key in comp}
    entry['repeat'] = repeat
    if comp.get('type') == 'GALLERY':
        entry['type'] = 'MEDIA'
    elif comp.get('type') == 'DOCUMENT':
        confirmation = confirmations.get((comp.get('id'), repeat))
        entry['confirmed_at'] = confirmation.confirmed_at.isoformat() if confirmation else None
    elif comp.get('type') == 'PRESENTATION':
        entry['shown'] = _was_shown(data, comp, repeat)
    return entry


def generate_blueprint(session: Session, scope: str = 'ALL') -> Dict[str, Any]:
    snapshot = ensure_snapshot(session)
    event = session.event
    logo = event.logo if event.logo_id else None
    poster = event.poster if event.poster_id else None

    confirmations = {(c.component_id, c.repeat): c for c in session.document_confirmations.all()}
    data = load_progress_data([session])[session.id]
    seen = {}
    pages = []
    for page in snapshot.get('pages', []):
        components = []
        for comp in page.get("components", []):
            repeat = seen.get(comp.get('id'), 0)
            seen[comp.get('id')] = repeat + 1
            components.append(_runner_component(comp, repeat, confirmations, data))
        page_scope = page.get('scope') or 'ALL'
        if scope == 'ADMIN' and page_scope != 'ADMIN':
            continue
        if scope == 'SUBJECT' and page_scope == 'ADMIN':
            continue
        pages.append({
            "id": page["id"],
            "name": page["name"],
            "components": components,
        })

    progress = page_progress(session, pages, data)
    for page, status in zip(pages, progress):
        page["complete"] = status["complete"]
        page["has_data"] = status["has_data"]

    return {
        "session_id": session.id,
        "resume_page_index": resume_page_index(progress),
        "event_id": session.event_id,
        "event_name": snapshot.get('event', {}).get('name') or event.name,
        "event_group_id": session.event_group_id,
        "event_group_name": snapshot.get('event_group', {}).get('name') or session.event_group.name,
        "subject_identifier": session.subject.identifier,
        "page_group_id": session.page_group_id,
        "page_group_name": snapshot.get('phase', {}).get('page_group_name') or session.page_group.name,
        "phase_id": session.phase_id,
        "phase_order": session.phase.order,
        "event_logo": logo.file.url if logo and logo.file else None,
        "event_poster": poster.file.url if poster and poster.file and event.show_poster_in_runner else None,
        "snapshot_captured_at": snapshot.get('captured_at'),
        "pages": pages,
    }


def _ordered_answers(instance, form):
    values = {v.definition_id: v for v in instance.values.select_related('definition')}
    answers = []
    if form:
        for definition in form.get('definitions', []):
            value = values.pop(definition['id'], None)
            if value is not None:
                answers.append({"question": definition['name'], "answer": value.value,
                                "type": definition['expected_data_type']})
    for value in sorted(values.values(), key=lambda v: v.definition.name.lower()):
        answers.append({"question": value.definition.name, "answer": value.value,
                        "type": value.definition.expected_data_type})
    return answers


def device_label(instance) -> str:
    model = (instance.device_snapshot or {}).get('device_model') or {}
    name = model.get('name') or (instance.device_model.name if instance.device_model_id else f"#{instance.pk}")
    return f"{name} ({model['manufacturer']})" if model.get('manufacturer') else name


def _device_settings(instance):
    meta = instance.metadata_overwrite_instance
    if meta is None:
        return []
    order = dict(MetaDataGroupDefinition.objects.filter(group_id=meta.group_id).values_list('definition_id', 'order'))
    values = sorted(meta.values.select_related('definition'),
                    key=lambda v: (order.get(v.definition_id, 10_000), v.definition.name.lower()))
    return [{"question": v.definition.name, "answer": v.value, "type": v.definition.expected_data_type}
            for v in values]


def _device_report(session: Session):
    devices = []
    instances = session.device_instances.select_related(
        'device_model', 'metadata_overwrite_instance').order_by('created_at', 'id')
    for inst in instances:
        snapshot = inst.device_snapshot or {}
        channels = inst.final_channels or {}
        status_counts = {}
        for status in channels.values():
            status_counts[status] = status_counts.get(status, 0) + 1
        devices.append({
            "id": inst.id,
            "name": device_label(inst),
            "set_up_at": inst.created_at,
            "expected_channels": snapshot.get('expected_channels') or [],
            "channels": channels,
            "channel_status_counts": status_counts,
            "problem_channels": sorted(ch for ch, st in channels.items() if st != 'GOOD'),
            "settings": _device_settings(inst),
            "recording_count": inst.recordings.count(),
        })
    return devices


def generate_report(session: Session) -> Dict[str, Any]:
    snapshot = ensure_snapshot(session)
    forms = snapshot_forms(snapshot)
    session_ct = ContentType.objects.get_for_model(Session)

    form_components = snapshot_form_components(snapshot)

    instances = MetaDataGroupInstance.objects.filter(
        content_type=session_ct,
        object_id=session.id
    ).select_related('group', 'created_by').order_by('created_at')

    subject_user_id = session.subject.user_id
    report_data = []
    for inst in instances:
        entry = form_components.get((inst.component_id, inst.repeat))
        form = entry['form'] if entry else forms.get(inst.group_id)
        name = entry['label'] if entry else form['group_name'] if form else inst.group.name
        report_data.append({
            "group_name": name,
            "component_id": inst.component_id,
            "position": entry['position'] if entry else None,
            "manual": inst.creation_source == MetaDataGroupInstance.CreationSource.MANUAL,
            "timestamp": inst.created_at,
            "answers": _ordered_answers(inst, form),
            "entered_by": display_name(inst.created_by),
            "entered_by_subject": bool(subject_user_id and inst.created_by_id == subject_user_id),
        })
    report_data.sort(key=lambda g: (g['position'] is None, g['position'] or 0, g['timestamp']))

    slot_positions = {}
    for _page, comp, repeat in places(snapshot):
        if comp.get('type') == 'RECORDING_UPLOAD':
            slot_positions[(comp['id'], repeat)] = len(slot_positions) + 1

    files_list = []
    for rec in Recording.objects.filter(session=session).select_related('category', 'device_instance__device_model'):
        if not rec.metadata:
            has_signal(rec)
        files_list.append({
            "id": rec.id,
            "type": rec.get_recording_type_display(),
            "recording_type": rec.recording_type,
            "category": rec.category.name if rec.category_id else "",
            "slot": rec.slot_label,
            "slot_position": slot_positions.get((rec.component_id, rec.repeat)),
            "name": os.path.basename(rec.file.name) if rec.file and rec.file.name else "",
            "description": rec.description,
            "device": device_label(rec.device_instance) if rec.device_instance_id else "",
            "device_instance_id": rec.device_instance_id,
            "url": rec.file.url if rec.file else None,
            "lsl": {
                "streams": xdf_summary(rec.metadata),
                "duration_s": rec.metadata.get('duration_s'),
                "warnings": translate(rec.metadata.get('warnings', [])),
                "error": translate(rec.metadata['error']) if rec.metadata.get('error') else None,
                "trigger_check": rec.metadata.get('trigger_check'),
            } if isinstance(rec.metadata, dict) and rec.metadata.get('format') == 'xdf' else None,
        })
    files_list.sort(key=lambda f: (f['slot_position'] is None, f['slot_position'] or 0, f['id']))

    times = Counter(comp.get('id') for _page, comp, _repeat in places(snapshot))
    planned_flows = {(comp.get('id'), repeat): (comp.get('parameters') or {}).get('flow')
                     for _page, comp, repeat in places(snapshot) if comp.get('type') == 'PRESENTATION'}
    presentation_runs = [
        {
            "id": run.id,
            "playlist_name": run.playlist_name,
            "place": place_name(snapshot, run.component_id, run.repeat) if times[run.component_id] > 1 else "",
            "changes": flow_changes(planned_flows.get((run.component_id, run.repeat)), run.settings),
            "shuffled": bool((run.settings or {}).get('shuffle')),
            "order": [stimulus.get('name') or '' for stimulus in (run.settings or {}).get('stimuli') or []
                      if isinstance(stimulus, dict)] if (run.settings or {}).get('shuffle') else [],
            "status": run.status,
            "started_at": run.started_at,
            "ended_at": run.ended_at,
            "trigger_count": run.trigger_count,
            "problem_count": run.problem_count,
            "export_url": reverse('presentation-runs-export', args=[run.id]),
        }
        for run in session.presentation_runs.annotate(
            trigger_count=Count('events', filter=Q(events__kind='trigger')),
            problem_count=Count('events', filter=Q(events__kind='trigger') & ~Q(events__status='confirmed')),
        ).order_by('started_at')
    ]

    biosignals = [
        {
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
        }
        for stream in session.biosignal_streams.select_related('modality', 'device_instance__device_model')
    ]

    location_snapshot = snapshot.get('location') or {}
    return {
        **_report_header(session, snapshot, location_snapshot),
        "metadata_groups": report_data,
        "uploaded_files": files_list,
        "documents": document_report(session, snapshot),
        "devices": _device_report(session),
        "presentation_runs": presentation_runs,
        "biosignals": biosignals,
    }


def document_report(session: Session, snapshot=None):
    snapshot = snapshot if snapshot is not None else ensure_snapshot(session)
    confirmations = {(c.component_id, c.repeat): c for c in session.document_confirmations.select_related('confirmed_by')}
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


def _take_home_state(session: Session):
    from eeg_api.services.take_home import public_state
    return public_state(session)


def _report_header(session: Session, snapshot, location_snapshot):
    return {
        "session_id": session.id,
        "event_name": session.event.name,
        "page_group_name": session.page_group.name,
        "event_group_name": session.event_group.name,
        "phase_order": session.phase.order,
        "subject_identifier": session.subject.identifier,
        "start_time": session.start_datetime,
        "location_name": session.location.name if session.location_id else location_snapshot.get('name'),
        "notes": session.notes,
        "performed_by": display_name(session.created_by),
        "subject_entry": session.subject_entry,
        "take_home": _take_home_state(session),
        "subject_has_account": session.subject.user_id is not None,
        "subject_has_email": bool(session.subject.user_id and session.subject.user.email),
        "snapshot_captured_at": snapshot.get('captured_at'),
    }
