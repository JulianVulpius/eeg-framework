from collections import Counter, defaultdict
from typing import Any

from django.contrib.contenttypes.models import ContentType

from eeg_api.models import (
    BiosignalStream, DeviceInstance, DocumentConfirmation, EventGroupPageGroupDevice, MetaDataDefinition, MetaDataGroup,
    MetaDataGroupInstance, MetaDataValue, PresentationRun, Recording, Session,
)
from eeg_api.services.batches import batches
from eeg_api.services.forms.conditions import shown_questions
from eeg_api.services.sessions.session_service import ensure_snapshot
from eeg_api.services.sessions.snapshots import places, still_asked

BEFORE_RESET = 'before_reset'


class SessionProgress:

    def __init__(self, needed_devices=frozenset(), existing_questions=frozenset(), existing_forms=None):
        self.existing_questions = existing_questions
        self.existing_forms = existing_forms
        self.answers = {}
        self.answers_without_place = {}
        self.any_recording = False
        self.uploaded = set()
        self.confirmed = set()
        self.needed_devices = needed_devices
        self.devices_set_up = set()
        self.any_run = False
        self.any_stream = False
        self.earlier_runs = False
        self.shown = set()
        self.shown_playlists = set()
        self.shown_names = set()

    def was_shown(self, component, repeat):
        playlist = (component.get('parameters') or {}).get('playlist')
        name = ((component.get('presentation') or {}).get('playlist') or {}).get('name')
        here = {(component.get('id'), repeat, playlist), (component.get('id'), repeat, None)}
        return bool(here & self.shown) or playlist in self.shown_playlists or bool(name) and name in self.shown_names

    def has_lost_its_form(self, component):
        is_form = component.get('type') == 'METADATA_FORM' and bool(component.get('form'))
        return is_form and self.existing_forms is not None and component['form'].get('group_id') not in self.existing_forms

    def answers_of(self, component, repeat):
        answers = self.answers.get((component.get('id'), repeat))
        if answers is None and component['type'] == 'METADATA_FORM' and not repeat:
            return self.answers_without_place.get(component['form'].get('group_id'))
        return answers


def load_progress_data(sessions) -> dict[int, SessionProgress]:
    sessions = list(sessions)
    planned = _planned_devices({session.phase_id for session in sessions})
    existing = set(MetaDataDefinition.objects.values_list('id', flat=True)) if sessions else set()
    forms = set(MetaDataGroup.objects.values_list('id', flat=True)) if sessions else set()
    progress_of = {session.id: SessionProgress(_needed_devices(session, planned[session.phase_id]), existing, forms)
                   for session in sessions}
    for ids in batches(progress_of):
        _load_answers(ids, progress_of)
        _load_runs(ids, progress_of)
        _load_streams_and_earlier_runs(ids, progress_of)
        for session_id, *place in Recording.objects.filter(session_id__in=ids).values_list(
                'session_id', 'component_id', 'repeat'):
            progress_of[session_id].any_recording = True
            progress_of[session_id].uploaded.add(tuple(place))
        for session_id, *place in DocumentConfirmation.objects.filter(session_id__in=ids).values_list(
                'session_id', 'component_id', 'repeat'):
            progress_of[session_id].confirmed.add(tuple(place))
        for session_id, device_id in DeviceInstance.objects.filter(session_id__in=ids).values_list(
                'session_id', 'device_model_id'):
            progress_of[session_id].devices_set_up.add(device_id)
    return progress_of


def _planned_devices(phase_ids):
    planned = defaultdict(set)
    for ids in batches(phase_ids):
        for phase_id, *entry in EventGroupPageGroupDevice.objects.filter(phase_id__in=ids).values_list(
                'phase_id', 'id', 'device_from_pool__device_model_id'):
            planned[phase_id].add(tuple(entry))
    return planned


def _needed_devices(session, planned_now):
    at_start = (session.snapshot or {}).get('devices')
    if at_start is not None:
        planned_now = planned_now & {(device['plan_id'], device['id']) for device in at_start}
    return {device_id for _plan_id, device_id in planned_now}


def _load_answers(ids, progress_of):
    forms = MetaDataGroupInstance.objects.filter(
        content_type=ContentType.objects.get_for_model(Session), object_id__in=ids,
        creation_source=MetaDataGroupInstance.CreationSource.COMPONENT)
    answers_of = {}
    for form_id, session_id, component_id, repeat, group_id in forms.values_list(
            'id', 'object_id', 'component_id', 'repeat', 'group_id'):
        answers_of[form_id] = {}
        progress = progress_of[session_id]
        if component_id:
            progress.answers[(component_id, repeat)] = answers_of[form_id]
        else:
            progress.answers_without_place[group_id] = answers_of[form_id]
    for form_id, question_id, value in MetaDataValue.objects.filter(instance__in=forms).values_list(
            'instance_id', 'definition_id', 'value'):
        if form_id in answers_of:
            answers_of[form_id][question_id] = value


def _load_runs(ids, progress_of):
    for run in counted_runs(session_id__in=ids).values_list(
            'session_id', 'playlist_id', 'playlist_name', 'status', 'component_id', 'repeat', named=True):
        progress = progress_of[run.session_id]
        progress.any_run = True
        if run.status != PresentationRun.Status.COMPLETED:
            continue
        if run.component_id:
            progress.shown.add((run.component_id, run.repeat, run.playlist_id))
        elif run.playlist_id:
            progress.shown_playlists.add(run.playlist_id)
        else:
            progress.shown_names.add(run.playlist_name)


def _load_streams_and_earlier_runs(ids, progress_of):
    for session_id in BiosignalStream.objects.filter(session_id__in=ids).values_list('session_id', flat=True):
        progress_of[session_id].any_stream = True
    for session_id in PresentationRun.objects.filter(
            session_id__in=ids, settings__has_key=BEFORE_RESET).values_list('session_id', flat=True):
        progress_of[session_id].earlier_runs = True


def counted_runs(**filters):
    return PresentationRun.objects.filter(**filters).exclude(settings__has_key=BEFORE_RESET)


def page_progress(session: Session, pages, progress=None):
    if progress is None:
        progress = load_progress_data([session])[session.id]
    seen, states = Counter(), []
    for page in pages:
        complete, has_data = True, False
        for component in page.get('components', []):
            repeat = component.get('repeat')
            if repeat is None:
                repeat = seen[component.get('id')]
                seen[component.get('id')] += 1
            done, touched = _component_state(component, repeat, progress)
            complete, has_data = complete and done, has_data or touched
        states.append({"complete": complete, "has_data": has_data})
    return states


def _component_state(component, repeat, progress):
    kind, settings = component.get('type'), component.get('parameters') or {}
    place = (component.get('id'), repeat)
    if progress.has_lost_its_form(component):
        return True, False
    if kind in ('METADATA_FORM', 'ADDON') and component.get('form'):
        return _form_state(component, repeat, progress)
    if kind == 'RECORDING_UPLOAD':
        return place in progress.uploaded, place in progress.uploaded
    if kind == 'DOCUMENT':
        confirmed = place in progress.confirmed
        return confirmed or not settings.get('require_confirm'), confirmed
    if kind == 'PRESENTATION':
        shown = progress.was_shown(component, repeat)
        return shown or not settings.get('required', True), shown
    if kind == 'DEVICE_SETUP':
        missing = progress.needed_devices - progress.devices_set_up
        return not (settings.get('require_all_devices') and missing), bool(progress.devices_set_up)
    return True, False


def _form_state(component, repeat, progress):
    questions, settings = component['form'].get('definitions', []), component.get('parameters') or {}
    answers = progress.answers_of(component, repeat)
    if answers is None:
        return not questions, False
    if component['type'] == 'ADDON':
        finished_at = (settings.get('outputs_map') or {}).get('_completed_at')
        return not settings.get('require_complete', True) or _is_given(answers, finished_at), True
    questions = still_asked(questions, progress.existing_questions)
    asked = shown_questions(questions, answers)
    required = [question['id'] for question in questions if question['id'] in asked and question['is_required']]
    return all(_is_given(answers, question_id) for question_id in required), True


def _is_given(answers, question_id):
    return bool(str(answers.get(question_id, '')).strip())


def resume_page_index(states) -> int:
    if not any(page['has_data'] for page in states):
        return 0
    for index, page in enumerate(states):
        if not page['complete']:
            return index
    return max(len(states) - 1, 0)


def entry_done(session: Session, states) -> bool:
    return bool(states) and all(page.get('complete') for page in states) and (
        session.finished_at is not None or any(page.get('has_data') for page in states))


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
    if matched >= total:
        return 'ok'
    return 'partial' if matched else 'missing'


def session_statuses(sessions) -> dict[int, dict[str, Any]]:
    sessions = list(sessions)
    progress_of = load_progress_data(sessions)
    return {session.id: session_status(session, progress_of[session.id]) for session in sessions}


def session_status(session: Session, progress=None) -> dict[str, Any]:
    if progress is None:
        progress = load_progress_data([session])[session.id]
    snapshot = ensure_snapshot(session)
    pages = page_progress(session, snapshot.get('pages') or [], progress)
    recordings = list(session.recordings.all())
    setups = list(session.device_instances.all())
    return {
        'pages_total': len(pages),
        'pages_complete': sum(page['complete'] for page in pages),
        'state': _state(session, pages, progress),
        'recordings': len(recordings),
        'xdf': sum(bool(recording.file) and recording.file.name.lower().endswith('.xdf') for recording in recordings),
        'trigger_check': trigger_state(recordings),
        'device_setups': len(setups),
        'channels_not_good': sum(state != 'GOOD' for setup in setups for state in (setup.final_channels or {}).values()),
        'documents_open': _open_documents(session, snapshot),
        'earlier_runs': progress.earlier_runs,
        'has_notes': bool((session.notes or '').strip()),
    }


def is_complete(session, progress):
    pages = page_progress(session, ensure_snapshot(session).get('pages') or [], progress)
    return _state(session, pages, progress) == 'complete'


def _state(session, pages, progress):
    has_data = (any(page['has_data'] for page in pages) or progress.any_recording or progress.any_run or progress.any_stream
                or session.finished_at is not None)
    if all(page['complete'] for page in pages) and (has_data or not pages):
        return 'complete'
    return 'started' if has_data else 'empty'


def _open_documents(session, snapshot):
    confirmed = {(entry.component_id, entry.repeat) for entry in session.document_confirmations.all()}
    return sum((component.get('id'), repeat) not in confirmed for _page, component, repeat in places(snapshot)
               if component.get('type') == 'DOCUMENT' and (component.get('parameters') or {}).get('require_confirm'))
