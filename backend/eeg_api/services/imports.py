import json
from collections import Counter, defaultdict
from datetime import datetime, time
from types import SimpleNamespace

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.utils import timezone

from eeg_api.models import (
    EntityMetaDataRegistry, Event, EventGroup, EventGroupPageGroup, EventSubjectAssignment, MetaDataDefinition,
    MetaDataGroup, MetaDataGroupDefinition, MetaDataGroupInstance, Session, SubjectProfile,
)
from eeg_api.models.metadata import MANUAL_METADATA_TABLES
from eeg_api.permissions import MODEL_AREAS, can_in_scope, scope_of, user_can
from eeg_api.query_params import parse_id
from eeg_api.services import import_csv as ic
from eeg_api.services.bids_writer import bids_label
from eeg_api.services.export import BASE_COLUMNS, _form_labels
from eeg_api.services.session_service import ensure_snapshot, form_instance
from eeg_api.services.snapshots import build_session_snapshot
from eeg_api.services.utils import normalize_metadata_value, upsert_metadata_values

KINDS = ('subjects', 'answers', 'session-forms', 'table-forms')
MODES = ('fill', 'overwrite')
MAX_REPORTED_ROWS = 500
SUBJECT_TEMPLATE = ['identifier', 'gender', 'birthday', 'firstname', 'lastname', 'study', 'group']
SESSION_COLUMNS = ['session_id', 'subject', 'study', 'group', 'page_group']


class ImportOptionError(Exception):

    def __init__(self, code, text, **params):
        super().__init__(text)
        self.code = code
        self.params = {key: str(value) for key, value in params.items()}


def issue(code, text, **params):
    return {'code': code, 'params': {key: str(value) for key, value in params.items()}, 'text': text}


def _casefold(text):
    return str(text or '').strip().casefold()


def _truthy(value):
    return str(value).strip().lower() in ('1', 'true', 'yes', 'ja', 'on')


class ImportResult:
    def __init__(self, kind, dry_run, filename, delimiter, row_count, mode):
        self.kind, self.dry_run, self.filename, self.delimiter, self.row_count, self.mode = \
            kind, dry_run, filename, delimiter, row_count, mode
        self.rows = []
        self.summary = Counter()
        self.ignored_columns = []
        self.warnings = []

    def add(self, line, status, target='', action='', changes=0, errors=(), notes=()):
        self.summary['rows'] += 1
        self.summary[status] += 1
        if status == 'ok' and action:
            self.summary[action] += 1
        self.summary['changes'] += changes if status == 'ok' else 0
        if len(self.rows) < MAX_REPORTED_ROWS:
            self.rows.append({'line': line, 'status': status, 'target': target, 'action': action,
                              'changes': changes, 'errors': list(errors), 'notes': list(notes)})

    def as_dict(self):
        return {
            'kind': self.kind, 'dry_run': self.dry_run, 'mode': self.mode,
            'file': {'name': self.filename, 'rows': self.row_count, 'delimiter': self.delimiter},
            'summary': {key: self.summary.get(key, 0) for key in
                        ('rows', 'ok', 'unchanged', 'error', 'create', 'update', 'changes')},
            'rows': self.rows, 'rows_truncated': self.summary['rows'] > len(self.rows),
            'ignored_columns': self.ignored_columns, 'warnings': self.warnings,
        }


def _mode(options):
    mode = str(options.get('mode') or 'fill')
    if mode not in MODES:
        raise ImportOptionError('mode_invalid', f"mode must be one of: {', '.join(MODES)}")
    return mode


def _record(model, value):
    pk = parse_id(value)
    return model.objects.filter(pk=pk).first() if pk is not None else None


def _event_from_options(options):
    value = options.get('event')
    if value in (None, ''):
        return None
    event = _record(Event, value)
    if event is None:
        raise ImportOptionError('study_unknown', 'Unknown study.')
    return event


def _session_scope(session):
    return session.phase.event_group.event_id, session.phase.event_group_id


def _start_of(value):
    text = str(value or '').strip()
    if not text:
        return timezone.now()
    day = ic.parse_date(text.split(' ')[0].split('T')[0], allow_future=True)
    clock = time(0, 0)
    rest = text.replace('T', ' ').split(' ')[1:] if (' ' in text or 'T' in text) else []
    if rest and rest[0]:
        try:
            parts = [int(p) for p in rest[0].split(':')[:2]]
            clock = time(parts[0], parts[1] if len(parts) > 1 else 0)
        except (ValueError, IndexError):
            raise ValueError(f"unknown time '{rest[0]}'")
    return timezone.make_aware(datetime.combine(day, clock))


class SessionMatcher:

    def __init__(self, user, event=None):
        self.user = user
        self.event = event
        sessions = Session.objects.select_related('subject', 'phase__event_group__event', 'phase__page_group')
        if event is not None:
            sessions = sessions.filter(phase__event_group__event=event)
        self.sessions = list(sessions)
        self.by_id = {s.id: s for s in self.sessions}
        self.by_subject = defaultdict(list)
        for session in self.sessions:
            self.by_subject[session.subject_id].append(session)
        self._subjects = None
        self._phases = None

    def subject(self, value):
        text = ic.strip_prefix(value, 'sub-')
        if not text:
            return None
        if self._subjects is None:
            self._subjects = {}
            for subject in SubjectProfile.objects.all().only('id', 'identifier'):
                self._subjects.setdefault(_casefold(subject.identifier), subject)
                self._subjects.setdefault('bids:' + bids_label(subject.identifier, '').casefold(), subject)
        return self._subjects.get(_casefold(text)) or self._subjects.get('bids:' + _casefold(text))

    def phases(self):
        if self._phases is None:
            phases = EventGroupPageGroup.objects.select_related('event_group__event', 'page_group')
            if self.event is not None:
                phases = phases.filter(event_group__event=self.event)
            self._phases = list(phases)
        return self._phases

    def find(self, values, cols, allow_create=False):
        get = lambda field: values.get(cols[field], '').strip() if field in cols else ''
        session_value, subject_value = get('session_id'), get('subject')
        if session_value.isdigit():
            session = self.by_id.get(int(session_value))
            if session is None:
                where = f" in study '{self.event.name}'" if self.event else ''
                return None, None, issue('session_unknown', f"session {session_value} does not exist{where}",
                                         id=session_value)
            if subject_value:
                subject = self.subject(subject_value)
                if subject is None or subject.pk != session.subject_id:
                    return None, None, issue('session_subject_mismatch',
                                             f"session {session_value} belongs to {session.subject.identifier}, "
                                             f"not {subject_value}", id=session_value,
                                             owner=session.subject.identifier, subject=subject_value)
            return self._allowed(session)
        if not subject_value:
            return None, None, issue('row_no_key', "no session_id and no subject in this row")
        subject = self.subject(subject_value)
        if subject is None:
            return None, None, issue('subject_unknown', f"unknown subject '{subject_value}'", subject=subject_value)
        candidates = list(self.by_subject.get(subject.pk, []))
        bids_session = ic.strip_prefix(session_value, 'ses-') if session_value else ''
        page_group, group, study = get('page_group'), get('group'), get('study')
        if bids_session:
            target = bids_session.casefold()
            candidates = [s for s in candidates
                          if bids_label(s.phase.page_group.name, '').casefold() == target
                          or (bids_label(s.phase.page_group.name, '') + str(s.phase.pk)).casefold() == target]
        else:
            if not page_group:
                return None, None, issue('phase_missing', "the phase (column page_group) is missing")
            candidates = [s for s in candidates if _casefold(s.phase.page_group.name) == _casefold(page_group)]
        if group:
            candidates = [s for s in candidates if _casefold(s.phase.event_group.name) == _casefold(group)]
        if study:
            candidates = [s for s in candidates if _casefold(s.phase.event_group.event.name) == _casefold(study)]
        if len(candidates) == 1:
            return self._allowed(candidates[0])
        if len(candidates) > 1:
            return None, None, issue('session_ambiguous', f"{len(candidates)} sessions fit - add the column group",
                                     n=len(candidates))
        label = f"{subject.identifier} / {page_group or bids_session}"
        if not allow_create or bids_session:
            return None, None, issue('session_not_found', f"no session for {label}", subject=subject.identifier,
                                     phase=page_group or bids_session)
        return self._plan_new(subject, page_group, group, study, get('start'))

    def _allowed(self, session):
        if not can_in_scope(self.user, 'sessions', 'edit', _session_scope(session)):
            return None, None, issue('no_right_session', "no right to change sessions of this study/group")
        return session, None, None

    def _plan_new(self, subject, page_group, group, study, start):
        phases = [p for p in self.phases() if _casefold(p.page_group.name) == _casefold(page_group)]
        if group:
            phases = [p for p in phases if _casefold(p.event_group.name) == _casefold(group)]
        if study:
            phases = [p for p in phases if _casefold(p.event_group.event.name) == _casefold(study)]
        if not phases:
            return None, None, issue('phase_not_found', f"phase '{page_group}' not found", phase=page_group)
        if len(phases) > 1:
            return None, None, issue('phase_ambiguous', f"phase '{page_group}' exists in {len(phases)} groups/studies"
                                     " - add group (and study)", phase=page_group, n=len(phases))
        phase = phases[0]
        if not EventSubjectAssignment.objects.filter(event_id=phase.event_group.event_id, subject=subject,
                                                     group_id=phase.event_group_id).exists():
            return None, None, issue('not_assigned', f"{subject.identifier} is not assigned to group "
                                     f"'{phase.event_group.name}'", subject=subject.identifier,
                                     group=phase.event_group.name)
        if not can_in_scope(self.user, 'sessions', 'edit', (phase.event_group.event_id, phase.event_group_id)):
            return None, None, issue('no_right_create', "no right to create sessions in this study/group")
        try:
            start_at = _start_of(start)
        except ValueError as exc:
            return None, None, issue('start_invalid', f"start: {exc}", value=start)
        return None, {'subject': subject, 'phase': phase, 'start': start_at}, None


def _target(session=None, plan=None):
    if plan is not None:
        phase = plan['phase']
        return f"{plan['subject'].identifier} · {phase.page_group.name} ({phase.event_group.name}) · new"
    phase = session.phase
    return f"{session.subject.identifier} · {phase.page_group.name} ({phase.event_group.name}) · #{session.id}"


def _plan_values(definitions, raw_values, existing, mode, errors, column_of):
    to_save, counts = [], Counter()
    for def_id, raw in raw_values.items():
        definition = definitions.get(def_id)
        if definition is None:
            errors.append(issue('question_gone', f"{column_of(def_id)}: question no longer exists",
                                column=column_of(def_id)))
            continue
        try:
            value = normalize_metadata_value(definition, raw)
        except ValueError as exc:
            errors.append(issue('value_invalid', f"{column_of(def_id)}: {exc}", column=column_of(def_id),
                                value=raw, message=exc))
            continue
        if value == '':
            continue
        current = existing.get(def_id, '')
        if current and mode == 'fill':
            counts['kept' if current != value else 'unchanged'] += 1
            continue
        if current == value:
            counts['unchanged'] += 1
            continue
        counts['changed' if current else 'new'] += 1
        to_save.append({'definition': def_id, 'value': value})
    return to_save, counts


def _notes_change(session, raw_notes, mode):
    if not raw_notes:
        return None
    current = (session.notes or '').strip() if session is not None else ''
    if current == raw_notes or (current and mode == 'fill'):
        return None
    return raw_notes


def _audit(request, kind, result, filename):
    from eeg_api.services.audit_log import log_action
    log_action(request, 'import', label=f'Import ({kind})', target_type='Import',
               details={'file': filename, 'mode': result.mode, 'summary': result.as_dict()['summary']})


def import_subjects(request, raw, filename, options, dry_run=True):
    user = request.user
    header, rows, delimiter = ic.read_table(raw)
    cols = ic.find_columns(header)
    if 'subject' not in cols:
        raise ic.ImportFileError('need_subject_column',
                                 "A column 'identifier' (or subject, pseudonym, Kennung) is needed.")
    mode = _mode(options)
    result = ImportResult('subjects', dry_run, filename, delimiter, len(rows), mode)
    personal = user_can(user, 'personal_data', 'edit')
    personal_columns = [f for f in ('firstname', 'lastname', 'birthday') if f in cols]
    if personal_columns and not personal:
        result.warnings.append('personal_data')
    default_event = _event_from_options(options)
    default_group = None
    if options.get('group') not in (None, ''):
        default_group = _record(EventGroup, options['group'])
        if default_group is None:
            raise ImportOptionError('group_unknown', 'Unknown group.')
        if default_event is None:
            default_event = default_group.event
        elif default_group.event_id != default_event.pk:
            raise ImportOptionError('group_other_study', 'The group does not belong to the study.')
    known = set(cols.values())
    result.ignored_columns = [c for c in header if c and c not in known]

    identifiers = [ic.strip_prefix(v.get(cols['subject'], ''), 'sub-') for _l, v in rows]
    existing, existing_ci = {}, {}
    for subject in SubjectProfile.objects.all():
        existing[subject.identifier] = subject
        existing_ci.setdefault(_casefold(subject.identifier), subject)
    events = list(Event.objects.all())
    groups = list(EventGroup.objects.select_related('event'))
    seen = set()
    plans = []
    for (line, values), identifier in zip(rows, identifiers):
        errors, notes, changes = [], [], {}
        get = lambda field: values.get(cols[field], '').strip() if field in cols else ''
        if not identifier:
            result.add(line, 'error', errors=[issue('identifier_empty', 'identifier is empty')])
            continue
        if len(identifier) > 100:
            errors.append(issue('identifier_long', 'identifier longer than 100 characters'))
        if _casefold(identifier) in seen:
            errors.append(issue('identifier_twice', 'identifier appears twice in the file'))
        seen.add(_casefold(identifier))
        fields = {}
        try:
            fields['gender'] = ic.parse_gender(get('gender'))
        except ValueError as exc:
            errors.append(issue('gender_invalid', f"gender: {exc}", value=get('gender')))
        if personal:
            try:
                fields['birthday'] = ic.parse_date(get('birthday'))
            except ValueError as exc:
                errors.append(issue('birthday_invalid', f"birthday: {exc}", value=get('birthday')))
            for field in ('firstname', 'lastname'):
                value = get(field)
                if len(value) > 150:
                    errors.append(issue('name_long', f"{field}: longer than 150 characters", field=field))
                fields[field] = value or None
        fields = {k: v for k, v in fields.items() if v not in (None, '')}

        event, group = default_event, default_group
        study_name, group_name = get('study'), get('group')
        if study_name:
            found = [e for e in events if _casefold(e.name) == _casefold(study_name)]
            if len(found) != 1:
                errors.append(issue('study_not_found' if not found else 'study_ambiguous',
                                    f"study '{study_name}' " + ('not found' if not found else 'is not unique'),
                                    study=study_name))
                event = None
            else:
                event = found[0]
                if group is not None and group.event_id != event.pk:
                    group = None
        if group_name:
            if event is None:
                errors.append(issue('group_needs_study', f"group '{group_name}' needs a study", group=group_name))
            else:
                found = [g for g in groups if g.event_id == event.pk and _casefold(g.name) == _casefold(group_name)]
                if not found:
                    errors.append(issue('group_not_found', f"group '{group_name}' not found in '{event.name}'",
                                        group=group_name, study=event.name))
                else:
                    group = found[0]
        if event is not None and not can_in_scope(user, 'studies', 'edit', (event.pk, group.pk if group else None)):
            errors.append(issue('no_right_assign', 'no right to assign subjects in this study'))

        subject = existing.get(identifier) or existing_ci.get(_casefold(identifier))
        if subject is None:
            action = 'create'
            changes = dict(fields)
        else:
            action = 'update'
            for field, value in fields.items():
                current = getattr(subject, field)
                if current in (None, '') or mode == 'overwrite':
                    if current != value:
                        changes[field] = value
                elif current != value:
                    notes.append(issue('field_kept', f"{field} kept", field=field))
        assign = None
        if event is not None:
            exists = subject is not None and EventSubjectAssignment.objects.filter(
                event=event, subject=subject, group=group).exists()
            if not exists:
                assign = (event, group)
        count = len(changes) + (1 if assign else 0)
        target = identifier + (f" → {event.name}" + (f" / {group.name}" if group else '') if event else '')
        if errors:
            result.add(line, 'error', target, action, errors=errors, notes=notes)
            continue
        if subject is not None and not count:
            result.add(line, 'unchanged', target, action, notes=notes)
            continue
        result.add(line, 'ok', target, action, changes=max(count, 1), notes=notes)
        plans.append((identifier, subject, changes, assign))

    if not dry_run and plans:
        with transaction.atomic():
            for identifier, subject, changes, assign in plans:
                if subject is None:
                    subject = SubjectProfile.objects.create(identifier=identifier, **changes)
                elif changes:
                    for field, value in changes.items():
                        setattr(subject, field, value)
                    subject.save()
                if assign:
                    EventSubjectAssignment.objects.get_or_create(event=assign[0], subject=subject, group=assign[1])
        _audit(request, 'subjects', result, filename)
    return result.as_dict()


def _answer_columns(header, cols):
    known = set(cols.values()) | set(BASE_COLUMNS) | {'phase_order'}
    return [c for c in header if c and c not in known]


def import_answers(request, raw, filename, options, dry_run=True):
    header, rows, delimiter = ic.read_table(raw)
    cols = ic.find_columns(header)
    mode = _mode(options)
    result = ImportResult('answers', dry_run, filename, delimiter, len(rows), mode)
    if 'session_id' not in cols and 'subject' not in cols:
        raise ic.ImportFileError('need_session_column',
                                 "A column 'session_id' or 'subject' (with 'page_group') is needed.")
    matcher = SessionMatcher(request.user, _event_from_options(options))
    allow_create = _truthy(options.get('create_sessions', ''))
    columns = _answer_columns(header, cols)
    used = set()
    definitions = {}
    plans = []
    targets = set()
    for line, values in rows:
        session, new, error = matcher.find(values, cols, allow_create)
        if error:
            result.add(line, 'error', errors=[error])
            continue
        key = ('session', session.id) if session is not None else ('new', new['subject'].pk, new['phase'].pk)
        if key in targets:
            result.add(line, 'error', _target(session, new),
                       errors=[issue('session_twice', 'this session appears twice in the file')])
            continue
        targets.add(key)
        if new is not None:
            snapshot = build_session_snapshot(SimpleNamespace(phase=new['phase'], location_id=None, location=None))
        else:
            snapshot = ensure_snapshot(session)
        labels = _form_labels(snapshot)
        by_label = {}
        for component_id, (label, _name, form) in labels.items():
            by_label.setdefault(label, (component_id, form))
        raw_by_component = defaultdict(dict)
        rankings = defaultdict(dict)
        multis = defaultdict(dict)
        names = {}
        errors, notes = [], []
        for column in columns:
            split = ic.split_answer_column(column, by_label.keys())
            if not split:
                continue
            label, question = split
            component_id, form = by_label[label]
            by_name = {d['name']: d for d in form.get('definitions', [])}
            definition = by_name.get(question)
            if definition is None:
                ranking = ic.ranking_part(question)
                data_type = by_name.get(ranking[0], {}).get('expected_data_type') if ranking else None
                if data_type == 'RANKING':
                    rankings[(component_id, ranking[0])][ranking[1]] = values.get(column, '')
                    used.add(column)
                elif data_type == 'MULTI_CHOICE':
                    multis[(component_id, ranking[0])][ranking[1]] = values.get(column, '')
                    used.add(column)
                continue
            used.add(column)
            names[(component_id, definition['id'])] = column
            if values.get(column, '').strip():
                raw_by_component[component_id][definition['id']] = values[column]
        for (component_id, question), ranks in rankings.items():
            definition = next(d for d in labels[component_id][2].get('definitions', []) if d['name'] == question)
            try:
                ordered = ic.ranking_from_ranks(ranks, definition.get('choices') or [])
            except ValueError as exc:
                errors.append(issue('ranking_invalid', f"{question}: {exc}", question=question, message=exc))
                continue
            if ordered is not None:
                raw_by_component[component_id][definition['id']] = json.dumps(ordered, ensure_ascii=False)
                names[(component_id, definition['id'])] = f"{question} [...]"
        for (component_id, question), flags in multis.items():
            definition = next(d for d in labels[component_id][2].get('definitions', []) if d['name'] == question)
            try:
                ticked = ic.multi_from_flags(flags, definition.get('choices') or [])
            except ValueError as exc:
                errors.append(issue('multi_invalid', f"{question}: {exc}", question=question, message=exc))
                continue
            if ticked is not None:
                raw_by_component[component_id][definition['id']] = json.dumps(ticked, ensure_ascii=False) if ticked else ''
                names[(component_id, definition['id'])] = f"{question} [...]"

        missing = {d for values_ in raw_by_component.values() for d in values_ if d not in definitions}
        if missing:
            definitions.update(MetaDataDefinition.objects.in_bulk(list(missing)))
        component_plans, counts = [], Counter()
        for component_id, raw_values in raw_by_component.items():
            form = labels[component_id][2]
            existing = {}
            if not form.get('group_id'):
                errors.append(issue('form_gone', f"{labels[component_id][0]}: the form of this component no longer "
                                    "exists", form=labels[component_id][0]))
                continue
            if session is not None:
                group = MetaDataGroup(pk=form.get('group_id'))
                instance = form_instance(session, group, component_id)
                if instance is not None:
                    existing = {v.definition_id: v.value for v in instance.values.all()}
            to_save, partial = _plan_values(definitions, raw_values, existing, mode, errors,
                                            lambda def_id, c=component_id: names.get((c, def_id), str(def_id)))
            counts.update(partial)
            if to_save:
                component_plans.append((component_id, form.get('group_id'), to_save))
        notes_value = _notes_change(session, values.get(cols['notes'], '').strip() if 'notes' in cols else '', mode)
        if counts['kept']:
            notes.append(issue('kept', f"{counts['kept']} answer(s) kept (mode fill)", n=counts['kept']))
        change_count = sum(len(p[2]) for p in component_plans) + (1 if notes_value is not None else 0)
        target = _target(session, new)
        action = 'create' if new is not None else 'update'
        if errors:
            result.add(line, 'error', target, action, errors=errors, notes=notes)
        elif not change_count and new is None:
            result.add(line, 'unchanged', target, action, notes=notes)
        else:
            result.add(line, 'ok', target, action, changes=change_count, notes=notes)
            plans.append((session, new, component_plans, notes_value))
    result.ignored_columns = [c for c in columns if c not in used]

    if not dry_run and plans:
        with transaction.atomic():
            for session, new, component_plans, notes_value in plans:
                if new is not None:
                    session = Session.objects.create(subject=new['subject'], phase=new['phase'],
                                                     start_datetime=new['start'])
                    session.snapshot = build_session_snapshot(session)
                    session.save(update_fields=['snapshot'])
                for component_id, group_id, to_save in component_plans:
                    group = MetaDataGroup.objects.get(pk=group_id)
                    instance = form_instance(session, group, component_id, create=True)
                    upsert_metadata_values(instance, to_save)
                if notes_value is not None:
                    session.notes = notes_value
                    session.save(update_fields=['notes'])
        _audit(request, 'answers', result, filename)
    return result.as_dict()


def session_form_group(group_id):
    group = _record(MetaDataGroup, group_id)
    if group is None:
        raise ImportOptionError('form_missing', 'Choose a form.')
    session_ct = ContentType.objects.get_for_model(Session)
    if not group.category_id or not EntityMetaDataRegistry.objects.filter(
            target_table=session_ct, allowed_category_id=group.category_id, is_active=True).exists():
        raise ImportOptionError('form_not_allowed', 'This form is not allowed for sessions (Metadata -> Registry).')
    return group


def import_session_forms(request, raw, filename, options, dry_run=True):
    header, rows, delimiter = ic.read_table(raw)
    cols = ic.find_columns(header)
    mode = _mode(options)
    group = session_form_group(options.get('group_id'))
    result = ImportResult('session-forms', dry_run, filename, delimiter, len(rows), mode)
    if 'session_id' not in cols and 'subject' not in cols:
        raise ic.ImportFileError('need_session_column',
                                 "A column 'session_id' or 'subject' (with 'page_group') is needed.")
    links = list(MetaDataGroupDefinition.objects.filter(group=group).select_related('definition').order_by('order'))
    definitions = {link.definition_id: link.definition for link in links}
    by_name = {}
    for link in links:
        by_name.setdefault(_casefold(link.definition.name), link.definition)
        by_name.setdefault(_casefold(f"{group.name} - {link.definition.name}"), link.definition)
    known = set(cols.values()) | set(BASE_COLUMNS) | {'phase_order'}
    column_defs = {}
    for column in header:
        if column and column not in known and _casefold(column) in by_name:
            column_defs[column] = by_name[_casefold(column)]
    result.ignored_columns = [c for c in header if c and c not in known and c not in column_defs]
    if not column_defs:
        raise ic.ImportFileError('no_form_column', f"No column matches a question of '{group.name}'.",
                                 form=group.name)
    session_ct = ContentType.objects.get_for_model(Session)
    matcher = SessionMatcher(request.user, _event_from_options(options))
    plans = []
    targets = set()
    for line, values in rows:
        session, _new, error = matcher.find(values, cols, allow_create=False)
        if error:
            result.add(line, 'error', errors=[error])
            continue
        if session.id in targets:
            result.add(line, 'error', _target(session),
                       errors=[issue('session_twice', 'this session appears twice in the file')])
            continue
        targets.add(session.id)
        instance = MetaDataGroupInstance.objects.filter(
            content_type=session_ct, object_id=session.id, group=group,
            creation_source=MetaDataGroupInstance.CreationSource.MANUAL).first()
        existing = {v.definition_id: v.value for v in instance.values.all()} if instance else {}
        raw_values = {d.id: values.get(c, '') for c, d in column_defs.items() if values.get(c, '').strip()}
        columns_by_def = {d.id: c for c, d in column_defs.items()}
        errors, notes = [], []
        to_save, counts = _plan_values(definitions, raw_values, existing, mode, errors,
                                       lambda def_id: columns_by_def.get(def_id, str(def_id)))
        if counts['kept']:
            notes.append(issue('kept', f"{counts['kept']} value(s) kept (mode fill)", n=counts['kept']))
        target = _target(session)
        action = 'update' if instance else 'create'
        if errors:
            result.add(line, 'error', target, action, errors=errors, notes=notes)
        elif not to_save:
            result.add(line, 'unchanged', target, action, notes=notes)
        else:
            result.add(line, 'ok', target, action, changes=len(to_save), notes=notes)
            plans.append((session, instance, to_save))

    if not dry_run and plans:
        with transaction.atomic():
            for session, instance, to_save in plans:
                if instance is None:
                    instance = MetaDataGroupInstance.objects.create(
                        group=group, content_type=session_ct, object_id=session.id,
                        creation_source=MetaDataGroupInstance.CreationSource.MANUAL)
                upsert_metadata_values(instance, to_save)
        _audit(request, 'session-forms', result, filename)
    return result.as_dict()


TABLE_KEYS = {
    'location': 'name', 'event': 'name', 'playlist': 'name', 'stimulus': 'name', 'triggergroup': 'name',
    'manufacturer': 'name', 'frequencyband': 'name', 'eegchannel': 'name', 'subjectprofile': 'identifier',
}


def table_of(model_name):
    model_name = str(model_name or '').strip().lower()
    if model_name not in TABLE_KEYS or model_name not in MANUAL_METADATA_TABLES:
        raise ImportOptionError('table_unknown', 'Choose a table.')
    return ContentType.objects.get(app_label='eeg_api', model=model_name)


def table_form_group(content_type, group_id, required=True):
    if group_id in (None, '') and not required:
        return None
    group = _record(MetaDataGroup, group_id)
    if group is None:
        raise ImportOptionError('form_missing', 'Choose a form.')
    if not group.category_id or not EntityMetaDataRegistry.objects.filter(
            target_table=content_type, allowed_category_id=group.category_id, is_active=True).exists():
        raise ImportOptionError('form_not_allowed_table', 'This form is not allowed for this table (Metadata -> Registry).',
                                table=content_type.model)
    return group


def _option_names(definition):
    if definition.expected_data_type in ('RANKING', 'MULTI_CHOICE'):
        return [f"{definition.name} [{choice}]" for choice in definition.choices or []]
    return [definition.name]


def _table_rows(content_type):
    key = TABLE_KEYS[content_type.model]
    return list(content_type.model_class().objects.order_by(key, 'pk'))


def table_forms_export(model_name, group_id=None):
    from eeg_api.services.export import option_columns
    content_type = table_of(model_name)
    group = table_form_group(content_type, group_id, required=False)
    instances = MetaDataGroupInstance.objects.filter(
        content_type=content_type, creation_source=MetaDataGroupInstance.CreationSource.MANUAL
    ).select_related('group').prefetch_related('values__definition').order_by('created_at', 'id')
    if group is not None:
        instances = instances.filter(group=group)
    instances = list(instances)
    groups = [group] if group is not None else sorted({i.group for i in instances}, key=lambda g: g.name.lower())
    columns, column_of = [], {}
    for form in groups:
        for link in MetaDataGroupDefinition.objects.filter(group=form).select_related('definition').order_by('order'):
            for name in _option_names(link.definition):
                column = f"{form.name} - {name}"
                if column not in column_of:
                    column_of[column] = len(columns)
                    columns.append(column)
    cells = defaultdict(dict)
    for instance in instances:
        target = cells[instance.object_id]
        for value in instance.values.all():
            definition = value.definition
            if definition.expected_data_type in ('RANKING', 'MULTI_CHOICE'):
                pairs = option_columns(definition, value.value)
            else:
                pairs = [(definition.name, value.value)]
            for name, cell in pairs:
                column = f"{instance.group.name} - {name}"
                if column not in column_of:
                    column_of[column] = len(columns)
                    columns.append(column)
                target[column] = cell
    key = TABLE_KEYS[content_type.model]
    rows = [[obj.pk, getattr(obj, key)] + [cells.get(obj.pk, {}).get(c, '') for c in columns]
            for obj in _table_rows(content_type)]
    stem = bids_label(group.name, 'form') if group is not None else content_type.model
    return f"forms_{content_type.model}_{stem}.csv", ['id', key] + columns, rows


def table_forms_template(options):
    content_type = table_of(options.get('model'))
    group = table_form_group(content_type, options.get('group_id'))
    names = [name for link in MetaDataGroupDefinition.objects.filter(group=group).select_related('definition')
             .order_by('order') for name in _option_names(link.definition)]
    key = TABLE_KEYS[content_type.model]
    rows = [[obj.pk, getattr(obj, key)] + [''] * len(names) for obj in _table_rows(content_type)]
    return f"import_{content_type.model}_{bids_label(group.name, 'form')}.csv", ['id', key] + names, rows


def import_table_forms(request, raw, filename, options, dry_run=True):
    header, rows, delimiter = ic.read_table(raw)
    mode = _mode(options)
    content_type = table_of(options.get('model'))
    group = table_form_group(content_type, options.get('group_id'))
    area = MODEL_AREAS.get(content_type.model, 'metadata')
    key = TABLE_KEYS[content_type.model]
    result = ImportResult('table-forms', dry_run, filename, delimiter, len(rows), mode)
    by_header = {_casefold(c): c for c in header if c}
    id_column, key_column = by_header.get('id'), by_header.get(key) or by_header.get('name')
    if id_column is None and key_column is None:
        raise ic.ImportFileError('need_table_column', f"A column 'id' or '{key}' is needed.", column=key)
    links = list(MetaDataGroupDefinition.objects.filter(group=group).select_related('definition').order_by('order'))
    definitions = {link.definition_id: link.definition for link in links}
    plain, options_of = {}, {}
    for link in links:
        definition = link.definition
        for name in (definition.name, f"{group.name} - {definition.name}"):
            plain.setdefault(_casefold(name), definition)
            if definition.expected_data_type in ('RANKING', 'MULTI_CHOICE'):
                for choice in definition.choices or []:
                    options_of.setdefault(_casefold(f"{name} [{choice}]"), (definition, str(choice)))
    column_defs, option_defs = {}, {}
    for column in header:
        if not column or column in (id_column, key_column):
            continue
        if _casefold(column) in plain:
            column_defs[column] = plain[_casefold(column)]
        elif _casefold(column) in options_of:
            option_defs[column] = options_of[_casefold(column)]
    result.ignored_columns = [c for c in header if c and c not in (id_column, key_column)
                              and c not in column_defs and c not in option_defs]
    if not column_defs and not option_defs:
        raise ic.ImportFileError('no_form_column', f"No column matches a question of '{group.name}'.", form=group.name)
    model = content_type.model_class()
    objects = {obj.pk: obj for obj in model.objects.all()}
    by_key = defaultdict(list)
    for obj in objects.values():
        by_key[_casefold(getattr(obj, key))].append(obj)
    existing_instances = {i.object_id: i for i in MetaDataGroupInstance.objects.filter(
        content_type=content_type, group=group, creation_source=MetaDataGroupInstance.CreationSource.MANUAL
    ).prefetch_related('values').order_by('created_at', 'id')}
    plans, targets = [], set()
    for line, values in rows:
        obj, error = None, None
        raw_id = values.get(id_column, '').strip() if id_column else ''
        raw_key = values.get(key_column, '').strip() if key_column else ''
        if raw_id:
            try:
                obj = objects.get(int(float(raw_id)))
            except ValueError:
                obj = None
            if obj is None:
                error = issue('row_unknown', f"id {raw_id} does not exist", value=raw_id)
        elif raw_key:
            found = by_key.get(_casefold(raw_key), [])
            if len(found) == 1:
                obj = found[0]
            elif not found:
                error = issue('row_unknown', f"'{raw_key}' does not exist", value=raw_key)
            else:
                error = issue('row_ambiguous', f"'{raw_key}' exists {len(found)} times - use the column id",
                              value=raw_key, n=len(found))
        else:
            error = issue('row_missing', 'neither id nor name given')
        if error:
            result.add(line, 'error', errors=[error])
            continue
        target = f"{getattr(obj, key)} (#{obj.pk})"
        if obj.pk in targets:
            result.add(line, 'error', target, errors=[issue('row_twice', 'this row appears twice in the file')])
            continue
        targets.add(obj.pk)
        if not can_in_scope(request.user, area, 'edit', scope_of(obj)):
            result.add(line, 'error', target, errors=[issue('no_right_row', 'no right to change this row')])
            continue
        instance = existing_instances.get(obj.pk)
        existing = {v.definition_id: v.value for v in instance.values.all()} if instance else {}
        raw_values = {d.id: values.get(c, '') for c, d in column_defs.items() if values.get(c, '').strip()}
        names = {d.id: c for c, d in column_defs.items()}
        errors, notes = [], []
        flags = defaultdict(dict)
        for column, (definition, choice) in option_defs.items():
            flags[definition.id][choice] = values.get(column, '')
            names[definition.id] = f"{definition.name} [...]"
        for def_id, cells in flags.items():
            definition = definitions[def_id]
            try:
                if definition.expected_data_type == 'RANKING':
                    combined = ic.ranking_from_ranks(cells, definition.choices or [])
                else:
                    combined = ic.multi_from_flags(cells, definition.choices or [])
            except ValueError as exc:
                code = 'ranking_invalid' if definition.expected_data_type == 'RANKING' else 'multi_invalid'
                errors.append(issue(code, f"{definition.name}: {exc}", question=definition.name, message=exc))
                continue
            if combined:
                raw_values[def_id] = json.dumps(combined, ensure_ascii=False)
        to_save, counts = _plan_values(definitions, raw_values, existing, mode, errors,
                                       lambda def_id: names.get(def_id, str(def_id)))
        if counts['kept']:
            notes.append(issue('kept', f"{counts['kept']} value(s) kept (mode fill)", n=counts['kept']))
        action = 'update' if instance else 'create'
        if errors:
            result.add(line, 'error', target, action, errors=errors, notes=notes)
        elif not to_save:
            result.add(line, 'unchanged', target, action, notes=notes)
        else:
            result.add(line, 'ok', target, action, changes=len(to_save), notes=notes)
            plans.append((obj, instance, to_save))

    if not dry_run and plans:
        with transaction.atomic():
            for obj, instance, to_save in plans:
                if instance is None:
                    instance = MetaDataGroupInstance.objects.create(
                        group=group, content_type=content_type, object_id=obj.pk,
                        creation_source=MetaDataGroupInstance.CreationSource.MANUAL)
                upsert_metadata_values(instance, to_save)
        _audit(request, 'table-forms', result, filename)
    return result.as_dict()


IMPORTERS = {'subjects': import_subjects, 'answers': import_answers, 'session-forms': import_session_forms,
             'table-forms': import_table_forms}


def _question_columns(snapshot):
    columns = []
    for _component_id, (label, _name, form) in _form_labels(snapshot).items():
        for definition in form.get('definitions', []):
            if definition.get('expected_data_type') in ('RANKING', 'MULTI_CHOICE'):
                columns += [f"{label} - {definition['name']} [{choice}]" for choice in definition.get('choices') or []]
            else:
                columns.append(f"{label} - {definition['name']}")
    return columns


def template(kind, options):
    if kind == 'subjects':
        return 'import_subjects.csv', SUBJECT_TEMPLATE, []
    event = _event_from_options(options)
    if kind == 'answers':
        if event is None:
            raise ImportOptionError('study_required', 'Choose a study.')
        phases = EventGroupPageGroup.objects.filter(event_group__event=event).select_related(
            'event_group__event', 'page_group').order_by('event_group__name', 'order')
        if options.get('page_group'):
            page_group = parse_id(options['page_group'])
            if page_group is None:
                raise ImportOptionError('page_group_unknown', 'Unknown phase.')
            phases = phases.filter(page_group_id=page_group)
        if options.get('group'):
            group = parse_id(options['group'])
            if group is None:
                raise ImportOptionError('group_unknown', 'Unknown group.')
            phases = phases.filter(event_group_id=group)
        columns = []
        for phase in phases:
            snapshot = build_session_snapshot(SimpleNamespace(phase=phase, location_id=None, location=None))
            for column in _question_columns(snapshot):
                if column not in columns:
                    columns.append(column)
        sessions = Session.objects.filter(phase__in=list(phases)).select_related(
            'subject', 'phase__event_group__event', 'phase__page_group').order_by('subject__identifier', 'phase__order')
        rows = [[s.id, s.subject.identifier, event.name, s.phase.event_group.name, s.phase.page_group.name]
                + [''] * len(columns) for s in sessions]
        return f"import_answers_{bids_label(event.name, 'study')}.csv", SESSION_COLUMNS + columns, rows
    if kind == 'session-forms':
        group = session_form_group(options.get('group_id'))
        names = [link.definition.name for link in
                 MetaDataGroupDefinition.objects.filter(group=group).select_related('definition').order_by('order')]
        sessions = Session.objects.select_related('subject', 'phase__event_group__event', 'phase__page_group')
        sessions = sessions.filter(phase__event_group__event=event) if event else sessions.none()
        rows = [[s.id, s.subject.identifier, s.phase.event_group.event.name, s.phase.event_group.name,
                 s.phase.page_group.name] + [''] * len(names)
                for s in sessions.order_by('subject__identifier', 'phase__order')]
        return f"import_{bids_label(group.name, 'form')}.csv", SESSION_COLUMNS + names, rows
    if kind == 'table-forms':
        return table_forms_template(options)
    raise ImportOptionError('kind_unknown', 'Unknown import.')
