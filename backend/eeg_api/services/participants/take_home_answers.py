import base64
import binascii
import hashlib
import hmac
import json
import re

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from eeg_api.models import MetaDataDefinition, MetaDataGroup, Session
from eeg_api.permissions import may_edit_session
from eeg_api.server_messages import translate
from eeg_api.services.accounts.accounts import display_name
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.forms.answer_values import frozen_definition, normalize_metadata_value, upsert_metadata_values
from eeg_api.services.forms.conditions import shown_questions
from eeg_api.services.participants.take_home import (
    FILE_FORMAT, VERSION, TakeHomeError, home_content, is_for_another, locked_state,
)
from eeg_api.services.sessions.session_service import ensure_snapshot, form_instance

ANSWER_FORMAT = 'eeg-framework-antwort'
CODE_START, CODE_END = 'EEG-ANTWORT:', ':ENDE'
MAX_ANSWER_BYTES = 1_000_000
STATES = ('new', 'same', 'kept', 'overwrite', 'empty', 'missing', 'invalid')
SAVED_STATES = ('new', 'overwrite')


def parse_answer(raw):
    text = _answer_text(raw)
    if '<html' in text[:2000].lower():
        if FILE_FORMAT in text:
            raise TakeHomeError('is_questionnaire', 'This is the questionnaire itself, not the answer file.')
        raise _not_an_answer()
    if CODE_START in text and not text.startswith('{'):
        text = _decoded(text)
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        raise _not_an_answer()
    if not isinstance(data, dict) or data.get('format') != ANSWER_FORMAT:
        raise _not_an_answer()
    if data.get('version') != VERSION:
        raise TakeHomeError('version', 'This answer file was made by a newer version of the framework.')
    return data


def _not_an_answer():
    return TakeHomeError('not_answer', 'This is not an answer file.')


def _answer_text(raw):
    size = len(raw) if isinstance(raw, bytes) else len(str(raw or ''))
    if size > MAX_ANSWER_BYTES:
        raise TakeHomeError('too_large', 'This file is too large for an answer file.')
    if isinstance(raw, bytes):
        try:
            raw = raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            raise _not_an_answer()
    text = str(raw or '').strip()
    if not text:
        raise TakeHomeError('empty', 'The file is empty.')
    return text


def _decoded(text):
    start = text.index(CODE_START) + len(CODE_START)
    end = text.find(CODE_END, start)
    if end < 0:
        raise TakeHomeError('code_cut', 'The answer code is incomplete (its end is missing).')
    code = re.sub(r'[^A-Za-z0-9_-]', '', text[start:end])
    try:
        return base64.urlsafe_b64decode(code + '=' * (-len(code) % 4)).decode('utf-8')
    except (binascii.Error, ValueError):
        raise TakeHomeError('code_damaged', 'The answer code is damaged.')


def _session_of(user, data):
    session_id = data.get('session')
    if isinstance(session_id, bool) or not isinstance(session_id, int):
        raise _not_an_answer()
    session = (Session.objects.select_related('subject', 'phase__event_group__event', 'phase__page_group')
               .filter(pk=session_id).first())
    if session is None:
        raise TakeHomeError('session_missing', 'The appointment this answer belongs to does not exist (any more).')
    if not may_edit_session(user, session):
        raise TakeHomeError('no_right', 'No right to change sessions of this study/group.')
    key = (session.take_home or {}).get('key') or ''
    if not key:
        raise TakeHomeError('key_void', 'The appointment was reset after this questionnaire was made.')
    if not hmac.compare_digest(str(data.get('key') or '').encode(), key.encode()):
        raise TakeHomeError('key_wrong', 'This answer does not belong to a questionnaire of this installation.')
    if is_for_another(session.take_home, session):
        raise TakeHomeError('other_subject', 'The appointment belongs to another subject since this questionnaire was made.')
    return session


def _filled_at(data):
    value = data.get('filled_at')
    parsed = parse_datetime(value) if isinstance(value, str) else None
    if parsed is None or timezone.is_naive(parsed):
        return None
    return parsed.isoformat()


def plan_answer(user, data, mode='fill'):
    session = _session_of(user, data)
    forms = home_content(ensure_snapshot(session))['forms']
    answers = data.get('answers')
    if not isinstance(answers, dict):
        raise _not_an_answer()
    definitions = MetaDataDefinition.objects.in_bulk({entry['id'] for form in forms for entry in form['definitions']})
    groups = MetaDataGroup.objects.in_bulk({form['group_id'] for form in forms})
    plans = [_FormPlan(session, form, groups.get(form['group_id']), definitions, answers.get(form['component']),
                       mode == 'overwrite') for form in forms]

    states = [question['state'] for plan in plans for question in plan.questions]
    summary = {state: states.count(state) for state in STATES}
    known = {form['component'] for form in forms}
    unknown = any(str(component) not in known for component in answers) or any(plan.has_unknown for plan in plans)
    found = {'invalid': summary['invalid'], 'missing': summary['missing'], 'unknown': unknown}
    problems = [name for name, amount in found.items() if amount]
    summary['save'] = 0 if problems else sum(summary[state] for state in SAVED_STATES)
    return {
        'session': session.pk, 'identifier': session.subject.identifier, 'study': session.event.name,
        'appointment': session.phase.order, 'filled_at': _filled_at(data),
        'imported_at': (session.take_home or {}).get('imported_at'),
        'forms': [plan.shown() for plan in plans], 'summary': summary, 'problems': problems,
        '_session': session, '_to_save': [] if problems else [plan for plan in plans if plan.values],
    }


class _FormPlan:

    def __init__(self, session, form, group, definitions, given, overwrite):
        self.form = form
        self.group = group
        self.definitions = definitions
        self.given = given if isinstance(given, dict) else {}
        self.overwrite = overwrite
        self.asked = shown_questions(form['definitions'], self.given)
        instance = form_instance(session, group, *form['place']) if group is not None else None
        self.stored = {value.definition_id: value.value for value in instance.values.all()} if instance else {}
        self.questions = [self._question(frozen) for frozen in form['definitions']]
        self._leave_out_what_kept_answers_hide()

    def _leave_out_what_kept_answers_hide(self):
        after = {str(question['id']): question['old' if question['state'] == 'kept' else 'value']
                 for question in self.questions}
        shown = shown_questions(self.form['definitions'], after)
        for question in self.questions:
            if question['state'] == 'new' and question['id'] not in shown:
                question['state'] = 'kept'

    @property
    def has_unknown(self):
        ids = {str(frozen['id']) for frozen in self.form['definitions']}
        return any(str(definition_id) not in ids for definition_id in self.given)

    @property
    def values(self):
        return [{'definition': question['id'], 'value': question['value']} for question in self.questions
                if question['state'] in SAVED_STATES]

    @property
    def frozen(self):
        return {frozen['id']: frozen for frozen in self.form['definitions']}

    def shown(self):
        return {'component': self.form['component'], 'name': self.form['name'], 'page': self.form['page'],
                'questions': self.questions}

    def _question(self, frozen):
        pk = frozen['id']
        question = {'id': pk, 'name': frozen.get('name') or '', 'type': frozen.get('expected_data_type') or 'STRING',
                    'value': '', 'old': self.stored.get(pk, ''), 'state': 'invalid', 'message': ''}
        if self.group is None or self.definitions.get(pk) is None:
            state = 'invalid' if self.group is None else 'empty'
            return {**question, 'state': state, 'message': translate('This question no longer exists.')}
        raw = self.given.get(str(pk)) if pk in self.asked else ''
        try:
            question['value'] = normalize_metadata_value(frozen_definition(frozen), raw)
        except ValueError as exc:
            return {**question, 'message': translate(str(exc)), 'value': str(raw)[:200]}
        return {**question, 'state': self._state(frozen, question['value'], question['old'])}

    def _state(self, frozen, value, old):
        asked = frozen['id'] in self.asked
        if value == '' and (asked or not old):
            return 'missing' if asked and frozen.get('is_required', True) is not False else 'empty'
        if value == old:
            return 'same'
        if not old:
            return 'new'
        return 'overwrite' if self.overwrite else 'kept'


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
        return {**row, 'status': 'error', 'code': exc.code, 'message': str(exc), 'params': exc.params}
    session, form_plans = plan.pop('_session'), plan.pop('_to_save')
    row.update(plan)
    if error is not None:
        nothing = dict.fromkeys(plan['summary'], 0)
        return {**row, 'summary': nothing, 'status': 'skipped', 'code': error.code, 'message': str(error)}
    if plan['problems']:
        return {**row, 'status': 'error', 'code': f"answers_{plan['problems'][0]}",
                'message': 'The answer file is incomplete or was changed; nothing of it is saved.'}
    if not dry_run:
        row['imported_at'] = _save(session, form_plans, plan['filled_at'], request.user)
        log_action(request, 'import', target=session, label=f'Import (take-home): {session.subject.identifier}',
                   details={'file': name, 'mode': mode, 'summary': plan['summary']})
    return row


def _save(session, form_plans, filled_at, user):
    with transaction.atomic():
        state = locked_state(session)
        marks = {component: dict(values) for component, values in (state.get('home_answers') or {}).items()}
        for plan in form_plans:
            instance = form_instance(session, plan.group, *plan.form['place'], create=True)
            upsert_metadata_values(instance, plan.values, frozen=plan.frozen)
            saved = instance.values.filter(definition_id__in=[value['definition'] for value in plan.values])
            marks.setdefault(plan.form['component'], {}).update(
                {str(value.definition_id): answer_mark(value.value) for value in saved})
        now = timezone.now().isoformat()
        if form_plans or not state.get('answered_at'):
            state['answered_at'] = filled_at or now
        state.update(imported_at=now, imported_by=display_name(user), home_answers=marks)
        session.take_home = state
        session.save(update_fields=['take_home', 'changed_at'])
    return now
