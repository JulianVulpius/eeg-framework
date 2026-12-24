import base64
import binascii
import hashlib
import hmac
import json
import re
import secrets
from html.parser import HTMLParser
from pathlib import Path

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from eeg_api.models import MetaDataDefinition, MetaDataGroup, Session
from eeg_api.permissions import can_in_scope, own_row_allowed, visible_sessions, visible_subjects
from eeg_api.server_messages import translate
from eeg_api.services.accounts import display_name
from eeg_api.services.conditions import shown_questions
from eeg_api.services.session_service import ensure_snapshot, entry_done, form_instance, load_progress_data, page_progress, session_status
from eeg_api.services.snapshots import build_session_snapshot, place_key, snapshot_form_components
from eeg_api.services.templates import plain_name
from eeg_api.services.utils import frozen_definition, normalize_metadata_value, upsert_metadata_values

FILE_FORMAT = 'eeg-framework-fragebogen'
ANSWER_FORMAT = 'eeg-framework-antwort'
VERSION = 1
CODE_START, CODE_END = 'EEG-ANTWORT:', ':ENDE'
PLACEHOLDER = '/*EEG-DATEN*/'
TEMPLATE = Path(__file__).resolve().parent.parent / 'resources' / 'fragebogen.html'

MAX_ANSWER_BYTES = 1_000_000
MAX_FILES = 200
MAX_NOTE, MAX_REPLY = 600, 254


class TakeHomeError(Exception):

    def __init__(self, code, message, **params):
        super().__init__(message)
        self.code = code
        self.params = params


_KEEP = {'p', 'br', 'strong', 'b', 'em', 'i', 'u', 's', 'h1', 'h2', 'h3', 'h4', 'ol', 'li', 'blockquote', 'a', 'span',
         'sub', 'sup', 'pre', 'code', 'img'}
_VOID = {'br', 'img', 'hr', 'input', 'meta', 'link', 'source', 'wbr', 'area', 'base', 'col', 'embed', 'track'}
_DROP = {'script', 'style', 'iframe', 'object', 'embed', 'template', 'noscript', 'svg', 'math', 'head', 'title',
         'textarea', 'select', 'button', 'form', 'audio', 'video', 'canvas', 'applet', 'frame', 'frameset'}
_CLASS = re.compile(r'ql-(align-(center|right|justify)|indent-[1-8]|direction-rtl|size-(small|large|huge))')
_LIST_KINDS = {'bullet', 'ordered', 'checked', 'unchecked'}
_LINK = re.compile(r'(https?://|mailto:)', re.IGNORECASE)
_IMAGE = re.compile(r'data:image/(png|jpeg|jpg|gif|webp);base64,[A-Za-z0-9+/=\s]+')
MAX_TEXT_NODES, MAX_TEXT_DEPTH, MAX_IMAGE_CHARS = 5000, 40, 3_000_000


class _TextTree(HTMLParser):

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = []
        self.stack = []
        self.lists = []
        self.dropping = []
        self.count = 0

    def _children(self):
        return self.stack[-1][2] if self.stack else self.root

    def handle_starttag(self, tag, attrs):
        if self.dropping:
            if tag not in _VOID:
                self.dropping.append(tag)
            return
        attrs = {name: value or '' for name, value in attrs}
        if tag in _DROP or (tag == 'span' and 'ql-ui' in attrs.get('class', '').split()):
            if tag not in _VOID:
                self.dropping.append(tag)
            return
        if tag == 'ul' or tag == 'ol':
            checked = attrs.get('data-checked', '').lower()
            self.lists.append({'true': 'checked', 'false': 'unchecked'}.get(checked,
                                                                           'bullet' if tag == 'ul' else 'ordered'))
            tag = 'ol'
        node = None
        if tag in _KEEP and self.count < MAX_TEXT_NODES and len(self.stack) < MAX_TEXT_DEPTH:
            node = self._node(tag, attrs)
        children = self._children()
        if node is not None:
            self.count += 1
            children.append(node)
            children = node['c']
        if tag not in _VOID:
            self.stack.append((tag, node, children))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in _VOID:
            self.handle_endtag(tag)

    def _node(self, tag, attrs):
        node = {'t': tag, 'c': []}
        classes = ' '.join(c for c in attrs.get('class', '').split() if _CLASS.fullmatch(c))
        if classes:
            node['k'] = classes
        if tag == 'li':
            kind = attrs.get('data-list', '').lower()
            if kind not in _LIST_KINDS:
                kind = self.lists[-1] if self.lists else 'bullet'
            node['l'] = kind
        elif tag == 'a':
            link = attrs.get('href', '').strip()
            if _LINK.match(link) and len(link) <= 2000:
                node['h'] = link
        elif tag == 'img':
            source = attrs.get('src', '').strip()
            if not _IMAGE.fullmatch(source) or len(source) > MAX_IMAGE_CHARS:
                return None
            node['s'] = re.sub(r'\s+', '', source)
            node['a'] = attrs.get('alt', '')[:300]
        return node

    def handle_endtag(self, tag):
        if self.dropping:
            if tag == self.dropping[-1]:
                self.dropping.pop()
            return
        if tag == 'ul':
            tag = 'ol'
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                closed = self.stack[index:]
                del self.stack[index:]
                for name, _node, _children in closed:
                    if name == 'ol' and self.lists:
                        self.lists.pop()
                return

    def handle_data(self, data):
        if self.dropping or not data:
            return
        children = self._children()
        if children and isinstance(children[-1], str):
            children[-1] += data
        elif self.count < MAX_TEXT_NODES:
            self.count += 1
            children.append(data)


def text_nodes(html):
    if not isinstance(html, str) or not html.strip():
        return []
    parser = _TextTree()
    parser.feed(html)
    parser.close()
    return parser.root if _has_content(parser.root) else []


def _has_content(nodes):
    for node in nodes:
        if isinstance(node, str):
            if node.strip():
                return True
        elif node.get('t') == 'img' or _has_content(node.get('c') or []):
            return True
    return False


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
    pages, forms, left_out = [], [], []
    team_pages = questions = 0
    labels = snapshot_form_components(snapshot)
    seen = {}
    for page in (snapshot or {}).get('pages', []):
        placed = []
        for comp in page.get('components', []):
            placed.append((comp, seen.get(comp.get('id'), 0)))
            seen[comp.get('id')] = placed[-1][1] + 1
        if (page.get('scope') or 'ALL') == 'ADMIN':
            team_pages += 1
            continue
        components = []
        for comp, repeat in placed:
            kind = comp.get('type') or ''
            params = comp.get('parameters') or {}
            form = comp.get('form') or {}
            if kind == 'TEXT_BLOCK':
                nodes = text_nodes(params.get('text') or params.get('content') or '')
                if nodes:
                    components.append({'id': comp.get('id'), 'type': 'text', 'nodes': nodes})
            elif kind == 'METADATA_FORM' and form.get('definitions') and form.get('group_id') is not None:
                definitions = form['definitions']
                components.append({
                    'id': place_key(comp['id'], repeat) if repeat else comp['id'], 'type': 'form',
                    'title': plain_name(form.get('group_name')) if params.get('show_title', True) else '',
                    'description': form.get('group_description') or '',
                    'matrix': params.get('scale_matrix') is not False,
                    'questions': [_question(definition) for definition in definitions],
                })
                forms.append({'component': place_key(comp['id'], repeat), 'place': (comp['id'], repeat),
                              'group_id': form['group_id'],
                              'name': labels[(comp['id'], repeat)]['label'] or comp.get('name') or '',
                              'page': page.get('name') or '', 'definitions': definitions})
                questions += len(definitions)
            else:
                left_out.append({'type': 'MEDIA' if kind == 'GALLERY' else kind, 'name': comp.get('name') or '', 'page': page.get('name') or ''})
        if components:
            pages.append({'name': page.get('name') or '', 'components': components})
    return {'pages': pages, 'forms': forms, 'left_out': left_out, 'team_pages': team_pages,
            'questions': questions, 'usable': questions > 0}


def content_summary(content):
    return {'pages': len(content['pages']), 'forms': len(content['forms']), 'questions': content['questions'],
            'left_out': content['left_out'], 'team_pages': content['team_pages'], 'usable': content['usable']}


def phase_content(phase):
    return content_summary(home_content(build_session_snapshot(Session(phase=phase))))


def public_state(session):
    state = session.take_home or {}
    if not state.get('key'):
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
        raise RuntimeError('resources/fragebogen.html must contain the data placeholder exactly once.')
    return text


def build_file(session, user, reply_to='', note=''):
    snapshot = ensure_snapshot(session)
    content = home_content(snapshot)
    if not content['usable']:
        raise TakeHomeError('no_questions', 'This appointment has no questionnaire a subject can fill in at home.',
                            subject=session.subject.identifier)
    state = dict(session.take_home or {})
    if not state.get('key'):
        state = {'key': secrets.token_hex(16)}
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


def parse_answer(raw):
    if isinstance(raw, bytes):
        if len(raw) > MAX_ANSWER_BYTES:
            raise TakeHomeError('too_large', 'This file is too large for an answer file.')
        try:
            raw = raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            raise TakeHomeError('not_answer', 'This is not an answer file.')
    text = str(raw or '').strip()
    if len(text) > MAX_ANSWER_BYTES:
        raise TakeHomeError('too_large', 'This file is too large for an answer file.')
    if not text:
        raise TakeHomeError('empty', 'The file is empty.')
    start = text.find(CODE_START)
    if '<html' in text[:2000].lower():
        if FILE_FORMAT in text:
            raise TakeHomeError('is_questionnaire', 'This is the questionnaire itself, not the answer file.')
        raise TakeHomeError('not_answer', 'This is not an answer file.')
    if start >= 0 and not text.startswith('{'):
        end = text.find(CODE_END, start)
        if end < 0:
            raise TakeHomeError('code_cut', 'The answer code is incomplete (its end is missing).')
        code = re.sub(r'[^A-Za-z0-9_-]', '', text[start + len(CODE_START):end])
        try:
            text = base64.urlsafe_b64decode(code + '=' * (-len(code) % 4)).decode('utf-8')
        except (binascii.Error, ValueError):
            raise TakeHomeError('code_damaged', 'The answer code is damaged.')
    try:
        data = json.loads(text)
    except ValueError:
        raise TakeHomeError('not_answer', 'This is not an answer file.')
    if not isinstance(data, dict) or data.get('format') != ANSWER_FORMAT:
        raise TakeHomeError('not_answer', 'This is not an answer file.')
    if data.get('version') != VERSION:
        raise TakeHomeError('version', 'This answer file was made by a newer version of the framework.')
    return data


def _session_of(user, data):
    session_id = data.get('session')
    if isinstance(session_id, bool) or not isinstance(session_id, int):
        raise TakeHomeError('not_answer', 'This is not an answer file.')
    session = (Session.objects.select_related('subject', 'phase__event_group__event', 'phase__page_group')
               .filter(pk=session_id).first())
    if session is None:
        raise TakeHomeError('session_missing', 'The appointment this answer belongs to does not exist (any more).')
    group = session.phase.event_group
    if not can_in_scope(user, 'sessions', 'edit', (group.event_id, group.pk)) or not own_row_allowed(user, session, 'edit'):
        raise TakeHomeError('no_right', 'No right to change sessions of this study/group.')
    key = (session.take_home or {}).get('key') or ''
    if not key:
        raise TakeHomeError('key_void', 'The appointment was reset after this questionnaire was made.')
    if not hmac.compare_digest(str(data.get('key') or '').encode(), key.encode()):
        raise TakeHomeError('key_wrong', 'This answer does not belong to a questionnaire of this installation.')
    return session


def _filled_at(data):
    value = data.get('filled_at')
    parsed = parse_datetime(value) if isinstance(value, str) else None
    if parsed is None or timezone.is_naive(parsed):
        return None
    return parsed.isoformat()


def plan_answer(user, data, mode='fill'):
    session = _session_of(user, data)
    content = home_content(ensure_snapshot(session))
    answers = data.get('answers')
    if not isinstance(answers, dict):
        raise TakeHomeError('not_answer', 'This is not an answer file.')

    definition_ids = {d['id'] for form in content['forms'] for d in form['definitions']}
    definitions = MetaDataDefinition.objects.in_bulk(definition_ids)
    groups = MetaDataGroup.objects.in_bulk({form['group_id'] for form in content['forms']})
    known = {form['component'] for form in content['forms']}
    unknown = sum(1 for component in answers if str(component) not in known)

    summary = {name: 0 for name in ('new', 'same', 'kept', 'overwrite', 'empty', 'missing', 'invalid')}
    forms, to_save = [], []
    for form in content['forms']:
        given = answers.get(form['component'])
        given = given if isinstance(given, dict) else {}
        ids = {str(d['id']) for d in form['definitions']}
        unknown += sum(1 for definition_id in given if str(definition_id) not in ids)
        group = groups.get(form['group_id'])
        instance = form_instance(session, group, *form['place']) if group is not None else None
        stored = {v.definition_id: v.value for v in instance.values.all()} if instance is not None else {}
        questions, values = [], []
        asked = shown_questions(form['definitions'], given)
        for frozen in form['definitions']:
            definition = definitions.get(frozen['id'])
            entry = {'id': frozen['id'], 'name': frozen.get('name') or '',
                     'type': frozen.get('expected_data_type') or 'STRING', 'value': '',
                     'old': stored.get(frozen['id'], ''), 'state': 'empty', 'message': ''}
            raw = given.get(str(frozen['id'])) if frozen['id'] in asked else ''
            if definition is None or group is None:
                entry.update(state='invalid', message='This question no longer exists.')
            else:
                try:
                    entry['value'] = normalize_metadata_value(frozen_definition(frozen), raw)
                except ValueError as exc:
                    entry.update(state='invalid', message=translate(str(exc)), value=str(raw)[:200])
            if entry['state'] != 'invalid':
                value = entry['value']
                if value == '' and entry['old'] and frozen['id'] not in asked:
                    entry['state'] = 'overwrite' if mode == 'overwrite' else 'kept'
                    if mode == 'overwrite':
                        values.append({'definition': frozen['id'], 'value': ''})
                elif value == '':
                    required = frozen['id'] in asked and frozen.get('is_required', True) is not False
                    entry['state'] = 'missing' if required else 'empty'
                elif entry['old'] == value:
                    entry['state'] = 'same'
                elif entry['old'] and mode != 'overwrite':
                    entry['state'] = 'kept'
                else:
                    entry['state'] = 'overwrite' if entry['old'] else 'new'
                    values.append({'definition': frozen['id'], 'value': value})
            summary[entry['state']] += 1
            questions.append(entry)
        forms.append({'component': form['component'], 'name': form['name'], 'page': form['page'],
                      'questions': questions})
        if values:
            to_save.append((group, form['place'], values, {d['id']: d for d in form['definitions']}))

    problems = []
    if summary['invalid']:
        problems.append('invalid')
    if summary['missing']:
        problems.append('missing')
    if unknown:
        problems.append('unknown')
    summary['save'] = 0 if problems else summary['new'] + summary['overwrite']
    state = session.take_home or {}
    return {
        'session': session.pk, 'identifier': session.subject.identifier, 'study': session.event.name,
        'appointment': session.phase.order, 'filled_at': _filled_at(data),
        'imported_at': state.get('imported_at'), 'forms': forms, 'summary': summary, 'problems': problems,
        '_session': session, '_to_save': [] if problems else to_save,
    }


def answer_mark(value):
    return hashlib.sha256(str(value).encode('utf-8')).hexdigest()[:16]


def home_answers(session):
    marks = (session.take_home or {}).get('home_answers') or {}
    return {(str(component), str(definition)): mark
            for component, values in marks.items() if isinstance(values, dict)
            for definition, mark in values.items()}


def _is_newer(data, other):
    when, than = (parse_datetime(_filled_at(entry) or '') for entry in (data, other))
    return when is not None and (than is None or when > than)


def _newest(user, answers, mode):
    chosen = {}
    named = [str(data.get('session')) for data, _error in answers if data is not None]
    for index, (data, _error) in enumerate(answers):
        if data is None or named.count(str(data.get('session'))) < 2:
            continue
        try:
            plan = plan_answer(user, data, mode)
        except TakeHomeError:
            continue
        if plan['problems']:
            continue
        old = chosen.get(plan['session'])
        if old is None or _is_newer(data, answers[old][0]):
            chosen[plan['session']] = index
    return chosen


def read_answers(request, sources, mode='fill', dry_run=True):
    answers = []
    for _name, raw in sources:
        try:
            if isinstance(raw, TakeHomeError):
                raise raw
            answers.append((parse_answer(raw), None))
        except TakeHomeError as exc:
            answers.append((None, exc))
    newest = _newest(request.user, answers, mode)
    rows = []
    for index, ((name, _raw), (data, error)) in enumerate(zip(sources, answers)):
        chosen = newest.get(data.get('session')) if data and isinstance(data.get('session'), int) else None
        if chosen is not None and chosen != index and not _is_newer(data, answers[chosen][0]):
            same = answers[chosen][0].get('answers') == data.get('answers')
            error = TakeHomeError('twice' if same else 'older', 'There is a newer answer file of this subject among the files.')
        rows.append(read_answer(request, data, name, mode=mode, dry_run=dry_run, error=error))
    return rows


def read_answer(request, data, name, mode='fill', dry_run=True, error=None):
    row = {'file': name, 'status': 'ok', 'code': '', 'message': '', 'params': {}}
    try:
        if error is not None and data is None:
            raise error
        plan = plan_answer(request.user, data, mode)
    except TakeHomeError as exc:
        row.update(status='error', code=exc.code, message=str(exc), params=exc.params)
        return row
    session, to_save = plan.pop('_session'), plan.pop('_to_save')
    row.update(plan)
    if error is not None:
        row['summary'] = {name: 0 for name in plan['summary']}
        row.update(status='skipped', code=error.code, message=str(error))
        return row
    if plan['problems']:
        row.update(status='error', code='answers_' + plan['problems'][0],
                   message='The answer file is incomplete or was changed; nothing of it is saved.')
        return row
    if dry_run:
        return row
    with transaction.atomic():
        state = dict(session.take_home or {})
        marks = {component: dict(values) for component, values in (state.get('home_answers') or {}).items()}
        for group, place, values, frozen in to_save:
            instance = form_instance(session, group, *place, create=True)
            upsert_metadata_values(instance, values, frozen=frozen)
            saved = instance.values.filter(definition_id__in=[v['definition'] for v in values])
            marks.setdefault(place_key(*place), {}).update(
                {str(value.definition_id): answer_mark(value.value) for value in saved})
        now = timezone.now().isoformat()
        if to_save or not state.get('answered_at'):
            state['answered_at'] = plan['filled_at'] or now
        state.update(imported_at=now, imported_by=display_name(request.user), home_answers=marks)
        session.take_home = state
        session.save(update_fields=['take_home', 'changed_at'])
    row['imported_at'] = now
    from eeg_api.services.audit_log import log_action
    log_action(request, 'import', target=session, label=f'Import (take-home): {session.subject.identifier}',
               details={'file': name, 'mode': mode, 'summary': plan['summary']})
    return row


def _questions_done(session, data):
    from eeg_api.services.invitations import subject_pages
    pages = []
    for page in subject_pages(session):
        forms = [comp for comp in page['components'] if comp.get('type') == 'METADATA_FORM' and comp.get('form')]
        if forms:
            pages.append({**page, 'components': forms})
    return entry_done(session, page_progress(session, pages, data))


def overview(event, user):
    from eeg_api.models import EventGroupPageGroup, EventSubjectAssignment
    from eeg_api.services import invitations

    phases = list(EventGroupPageGroup.objects.filter(event_group__event=event)
                  .select_related('event_group', 'page_group').order_by('event_group_id', 'order', 'id'))
    by_group = {}
    for phase in phases:
        by_group.setdefault(phase.event_group_id, []).append(phase)
    sessions = list(visible_sessions(Session.objects.filter(phase__in=phases), user)
                    .select_related('subject', 'phase__event_group__event', 'phase__page_group')
                    .prefetch_related('recordings', 'device_instances', 'document_confirmations'))
    progress = load_progress_data(sessions)
    by_key = {(session.subject_id, session.phase_id): session for session in sessions}
    links = invitations.links_of(sessions, progress)
    allowed = {group_id: can_in_scope(user, 'sessions', 'edit', (event.pk, group_id)) for group_id in by_group}

    rows = []
    assignments = (visible_subjects(EventSubjectAssignment.objects.filter(event=event, group__isnull=False), user, prefix='subject__')
                   .select_related('subject').order_by('subject__identifier', 'group_id'))
    for assignment in assignments:
        for phase in by_group.get(assignment.group_id, []):
            session = by_key.get((assignment.subject_id, phase.pk))
            rows.append({
                'subject': assignment.subject_id, 'identifier': assignment.subject.identifier,
                'group': assignment.group_id, 'phase': phase.pk, 'order': phase.order,
                'session': session.pk if session else None,
                'state': session_status(session, progress[session.pk])['state'] if session else None,
                'filled': _questions_done(session, progress[session.pk]) if session else False,
                'take_home': public_state(session) if session else None,
                'link': links.get(session.pk) if session else None,
                'allowed': allowed.get(assignment.group_id, False),
            })
    return {
        'phases': {str(phase.pk): {**phase_content(phase), 'order': phase.order, 'group': phase.event_group_id,
                                   'group_name': phase.event_group.name,
                                   'page_group_name': phase.page_group.name} for phase in phases},
        'rows': rows, 'links_lab_only': invitations.only_in_lab_network(),
    }
