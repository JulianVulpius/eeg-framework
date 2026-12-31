import hashlib
import json
import re
import secrets
from collections import defaultdict
from pathlib import Path

from django.utils import timezone

from eeg_api.models import EventGroupPageGroup, EventSubjectAssignment, Session
from eeg_api.permissions import can_in_scope, visible_assignments, visible_sessions, visible_subjects
from eeg_api.services.accounts.accounts import display_name
from eeg_api.services.coded_error import CodedError
from eeg_api.services.participants.invitations import links_of, only_in_lab_network, subject_pages
from eeg_api.services.participants.rich_text import text_nodes
from eeg_api.services.sessions.session_progress import entry_done, load_progress_data, page_progress, session_status
from eeg_api.services.sessions.session_service import ensure_snapshot
from eeg_api.services.sessions.snapshots import (
    is_for_team, phase_snapshot, place_key, placed_pages, snapshot_form_components,
)
from eeg_api.services.studies.templates import plain_name

FILE_FORMAT = 'eeg-framework-fragebogen'
VERSION = 1
PLACEHOLDER = '/*EEG-DATA*/'
TEMPLATE = Path(__file__).resolve().parents[2] / 'resources' / 'questionnaire.html'
MAX_FILES = 200
MAX_NOTE, MAX_REPLY = 600, 254


class TakeHomeError(CodedError):
    pass


def _question(definition):
    return {
        'id': definition['id'],
        'name': definition.get('name') or '',
        'description': definition.get('description') or '',
        'type': definition.get('expected_data_type') or 'STRING',
        'required': definition.get('is_required', True) is not False,
        'min': definition.get('min_value'),
        'max': definition.get('max_value'),
        'max_length': definition.get('max_length'),
        'choices': [str(choice) for choice in definition.get('choices') or [] if str(choice) != ''],
        'exclusive': [str(choice) for choice in definition.get('exclusive_choices') or [] if str(choice) != ''],
        'min_label': definition.get('scale_min_label') or '',
        'max_label': definition.get('scale_max_label') or '',
        'condition': definition.get('condition') or None,
    }


def home_content(snapshot):
    labels = snapshot_form_components(snapshot)
    pages, forms, left_out = [], [], []
    team_pages = 0
    for page, placed in placed_pages(snapshot):
        if is_for_team(page):
            team_pages += 1
            continue
        page_name, shown = page.get('name') or '', []
        for component, repeat in placed:
            kind, form = component.get('type') or '', component.get('form') or {}
            if kind == 'TEXT_BLOCK':
                shown += _text_block(component)
            elif kind == 'METADATA_FORM' and form.get('definitions') and form.get('group_id') is not None:
                shown.append(_form_block(component, repeat))
                name = labels[(component['id'], repeat)]['label'] or component.get('name') or ''
                forms.append({'component': place_key(component['id'], repeat), 'place': (component['id'], repeat),
                              'group_id': form['group_id'], 'name': name, 'page': page_name, 'definitions': form['definitions']})
            else:
                left_out.append({'type': 'MEDIA' if kind == 'GALLERY' else kind, 'name': component.get('name') or '',
                                 'page': page_name})
        if shown:
            pages.append({'name': page_name, 'components': shown})
    questions = sum(len(form['definitions']) for form in forms)
    return {'pages': pages, 'forms': forms, 'left_out': left_out, 'team_pages': team_pages,
            'questions': questions, 'usable': questions > 0}


def _text_block(component):
    settings = component.get('parameters') or {}
    nodes = text_nodes(settings.get('text') or settings.get('content') or '')
    return [{'id': component.get('id'), 'type': 'text', 'nodes': nodes}] if nodes else []


def _form_block(component, repeat):
    form, settings = component['form'], component.get('parameters') or {}
    return {
        'id': place_key(component['id'], repeat) if repeat else component['id'], 'type': 'form',
        'title': plain_name(form.get('group_name')) if settings.get('show_title', True) else '',
        'description': form.get('group_description') or '',
        'matrix': settings.get('scale_matrix') is not False,
        'questions': [_question(definition) for definition in form['definitions']],
    }


def content_summary(content):
    return {'pages': len(content['pages']), 'forms': len(content['forms']), 'questions': content['questions'],
            'left_out': content['left_out'], 'team_pages': content['team_pages'], 'usable': content['usable']}


def phase_content(phase):
    return content_summary(home_content(phase_snapshot(phase)))


def locked_state(session):
    return dict(Session.objects.select_for_update().values_list('take_home', flat=True).get(pk=session.pk) or {})


def kept_for(state, subject):
    return {'made_for': subject.pk, **state} if state.get('key') else state


def is_for_another(state, session):
    return state.get('made_for', session.subject_id) != session.subject_id


def is_waiting(session):
    state = public_state(session)
    return state is not None and not state['imported_at']


def public_state(session):
    state = session.take_home or {}
    if not state.get('key') or is_for_another(state, session) and not state.get('imported_at'):
        return None
    return {name: state.get(name) for name in ('created_at', 'last_made_at', 'created_by', 'files', 'answered_at', 'imported_at',
                                               'imported_by')}


def _file_name(prefix, session, extension):
    identifier = re.sub(r'[^A-Za-z0-9._-]+', '_', session.subject.identifier).strip('._') or 'Proband'
    return f"{prefix}_{identifier}_Termin{session.phase.order}.{extension}"


def script_json(data):
    text = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    for char in ('<', '>', '&', ' ', ' '):
        text = text.replace(char, '\\u%04x' % ord(char))
    return text


def template_text():
    text = TEMPLATE.read_text(encoding='utf-8')
    if text.count(PLACEHOLDER) != 1:
        raise RuntimeError('resources/questionnaire.html must contain the data placeholder exactly once.')
    return text


def build_file(session, user, reply_to='', note=''):
    snapshot = ensure_snapshot(session)
    content = home_content(snapshot)
    if not content['usable']:
        raise TakeHomeError('no_questions', 'This appointment has no questionnaire a subject can fill in at home.',
                            subject=session.subject.identifier)
    state = locked_state(session)
    if not state.get('key') or is_for_another(state, session):
        state = {**state, 'key': secrets.token_hex(16), 'made_for': session.subject_id, 'created_at': None, 'files': 0}
    now = timezone.now().isoformat()
    state.update(created_at=state.get('created_at') or now, last_made_at=now, created_by=display_name(user),
                 files=int(state.get('files') or 0) + 1)
    session.take_home = state
    session.save(update_fields=['take_home', 'changed_at'])

    data = {
        'format': FILE_FORMAT, 'version': VERSION,
        'session': session.pk, 'key': state['key'],
        'draft': hashlib.sha256(state['key'].encode()).hexdigest()[:16],
        'identifier': session.subject.identifier,
        'study': (snapshot.get('event') or {}).get('name') or session.event.name,
        'appointment': session.phase.order,
        'created': now,
        'reply_to': str(reply_to or '').strip()[:MAX_REPLY],
        'note': str(note or '').strip()[:MAX_NOTE],
        'pages': content['pages'],
    }
    return _file_name('Fragebogen', session, 'html'), template_text().replace(PLACEHOLDER, script_json(data))


def _questions_done(session, data):
    pages = []
    for page in subject_pages(session):
        forms = [comp for comp in page['components'] if comp.get('type') == 'METADATA_FORM' and comp.get('form')]
        if forms:
            pages.append({**page, 'components': forms})
    return entry_done(session, page_progress(session, pages, data))


def overview(event, user):
    phases = list(EventGroupPageGroup.objects.filter(event_group__event=event)
                  .select_related('event_group', 'page_group').order_by('event_group_id', 'order', 'id'))
    return {
        'phases': {str(phase.pk): {**phase_content(phase), 'order': phase.order, 'group': phase.event_group_id,
                                   'group_name': phase.event_group.name,
                                   'page_group_name': phase.page_group.name} for phase in phases},
        'rows': _appointment_rows(event, phases, user), 'links_lab_only': only_in_lab_network(),
    }


def _appointment_rows(event, phases, user):
    phases_of = defaultdict(list)
    for phase in phases:
        phases_of[phase.event_group_id].append(phase)
    sessions = list(visible_sessions(Session.objects.filter(phase__in=phases), user)
                    .select_related('subject', 'phase__event_group__event', 'phase__page_group')
                    .prefetch_related('recordings', 'device_instances', 'document_confirmations'))
    progress = load_progress_data(sessions)
    links = links_of(sessions, progress)
    session_of = {(session.subject_id, session.phase_id): session for session in sessions}
    allowed = {group_id: can_in_scope(user, 'sessions', 'edit', (event.pk, group_id)) for group_id in phases_of}
    assignments = visible_assignments(EventSubjectAssignment.objects.filter(event=event, group__isnull=False), user)
    assignments = visible_subjects(assignments, user, prefix='subject__')
    rows = []
    for assignment in assignments.select_related('subject').order_by('subject__identifier', 'group_id'):
        for phase in phases_of.get(assignment.group_id, []):
            row = {'subject': assignment.subject_id, 'identifier': assignment.subject.identifier,
                   'group': assignment.group_id, 'phase': phase.pk, 'order': phase.order,
                   'session': None, 'state': None, 'filled': False, 'take_home': None, 'link': None,
                   'allowed': allowed.get(assignment.group_id, False)}
            session = session_of.get((assignment.subject_id, phase.pk))
            if session:
                known = progress[session.pk]
                row.update(session=session.pk, state=session_status(session, known)['state'],
                           filled=_questions_done(session, known), take_home=public_state(session),
                           link=links.get(session.pk))
            rows.append(row)
    return rows
