import json
from collections import Counter, defaultdict
from datetime import datetime, time
from types import SimpleNamespace

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.utils import timezone

from eeg_api.models import (
    EntityMetaDataRegistry, Event, EventGroup, EventGroupPageGroup, EventSubjectAssignment, MetaDataDefinition,
    MetaDataGroup, MetaDataGroupDefinition, MetaDataGroupInstance, PageGroup, Session, SubjectProfile,
)
from eeg_api.models.metadata import MANUAL_METADATA_TABLES
from eeg_api.permissions import MODEL_AREAS, _session_scope, can_in_scope, own_row_allowed, scope_of, user_can, visible_subjects
from eeg_api.query_params import parse_id
from eeg_api.server_messages import translate
from eeg_api.services import import_csv as ic
from eeg_api.services.bids_writer import bids_label
from eeg_api.services.csv_output import number
from eeg_api.services.export import BASE_COLUMNS, NUMBER_TYPES, _form_labels, option_columns, visible_people, visible_rows
from eeg_api.services.form_columns import OPTION_TYPES, QuestionNames, as_entry, column_lookup, named_columns
from eeg_api.services.import_columns import ERROR_COLUMNS, Table, describe, friendly
from eeg_api.services.import_undo import Record, field_values
from eeg_api.services.session_service import ensure_snapshot, form_instance
from eeg_api.services.snapshots import build_session_snapshot
from eeg_api.services.utils import frozen_definition, normalize_metadata_value, upsert_metadata_values

KINDS = ('subjects', 'answers', 'session-forms', 'table-forms')
MODES = ('fill', 'overwrite')
MAX_REPORTED_ROWS = 500
SUBJECT_TEMPLATE = ['identifier', 'gender', 'birthday', 'firstname', 'lastname', 'study', 'group']
MAX_SHOWN = 200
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
        self.columns = {}
        self.undo = ''
        self.failed = []

    def add(self, line, status, target='', action='', changes=0, errors=(), notes=(), details=()):
        self.summary['rows'] += 1
        self.summary[status] += 1
        if status == 'ok' and action:
            self.summary[action] += 1
        replaced = sum(1 for entry in details if entry['old'])
        if status == 'ok':
            self.summary['changes'] += changes
            self.summary['replaced'] += replaced
        if status == 'error':
            self.failed.append((line, list(errors)))
        if len(self.rows) < MAX_REPORTED_ROWS:
            self.rows.append({'line': line, 'status': status, 'target': target, 'action': action,
                              'changes': changes, 'errors': list(errors), 'notes': list(notes),
                              'details': list(details), 'replaced': replaced})

    def as_dict(self):
        return {
            'kind': self.kind, 'dry_run': self.dry_run, 'mode': self.mode,
            'file': {'name': self.filename, 'rows': self.row_count, 'delimiter': self.delimiter},
            'summary': {key: self.summary.get(key, 0) for key in
                        ('rows', 'ok', 'unchanged', 'error', 'create', 'update', 'changes', 'replaced')},
            'rows': self.rows, 'rows_truncated': self.summary['rows'] > len(self.rows),
            'ignored_columns': self.ignored_columns, 'warnings': self.warnings, 'columns': self.columns, 'undo': self.undo,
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

    def __init__(self, user, event=None, page_group=''):
        self.user = user
        self.event = event
        self.page_group = page_group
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
        given = str(value or '').strip()
        text = ic.strip_prefix(given, 'sub-')
        if not text:
            return None
        if self._subjects is None:
            self._subjects = {}
            for subject in SubjectProfile.objects.all().only('id', 'identifier'):
                self._subjects.setdefault(_casefold(subject.identifier), subject)
                self._subjects.setdefault('bids:' + bids_label(subject.identifier, '').casefold(), subject)
        return self._subjects.get(_casefold(given)) or self._subjects.get(_casefold(text)) or self._subjects.get('bids:' + _casefold(text))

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
        if session_value.isdecimal():
            session = self.by_id.get(parse_id(session_value))
            if session is None:
                where = f" in study '{self.event.name}'" if self.event else ''
                return None, None, issue('session_unknown', f"session {session_value} does not exist{where}",
                                         id=session_value)
            if self._allowed(session)[0] is None:
                return self._allowed(session)
            if subject_value:
                subject = self.subject(subject_value)
                if subject is None or subject.pk != session.subject_id:
                    return None, None, issue('session_subject_mismatch',
                                             f"session {session_value} belongs to {session.subject.identifier}, "
                                             f"not {subject_value}", id=session_value,
                                             owner=session.subject.identifier, subject=subject_value)
            return session, None, None
        if not subject_value:
            return None, None, issue('row_no_key', "no session_id and no subject in this row")
        subject = self.subject(subject_value)
        if subject is None:
            return None, None, issue('subject_unknown', f"unknown subject '{subject_value}'", subject=subject_value)
        candidates = list(self.by_subject.get(subject.pk, []))
        bids_session = ic.strip_prefix(session_value, 'ses-') if session_value else ''
        page_group, group, study = get('page_group') or self.page_group, get('group'), get('study')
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
            return None, None, issue('session_ambiguous', f"{len(candidates)} sessions fit, add the column group",
                                     n=len(candidates))
        label = f"{subject.identifier} / {page_group or bids_session}"
        if not allow_create or bids_session:
            return None, None, issue('session_not_found', f"no session for {label}", subject=subject.identifier,
                                     phase=page_group or bids_session)
        return self._plan_new(subject, page_group, group, study, get('start'))

    def _allowed(self, session):
        if not can_in_scope(self.user, 'sessions', 'edit', _session_scope(session)) or not own_row_allowed(self.user, session, 'edit'):
            return None, None, issue('no_right_session', "no right to change sessions of this study/group")
        return session, None, None

    def _plan_new(self, subject, page_group, group, study, start):
        phases = [p for p in self.phases() if _casefold(p.page_group.name) == _casefold(page_group)]
        if group:
            phases = [p for p in phases if _casefold(p.event_group.name) == _casefold(group)]
        if study:
            phases = [p for p in phases if _casefold(p.event_group.event.name) == _casefold(study)]
        if not phases:
            known = sorted({p.page_group.name for p in self.phases()}) if self.event is not None else []
            return None, None, issue('phase_unknown' if known else 'phase_not_found', f"phase '{page_group}' not found",
                                     phase=page_group, known=', '.join(known))
        if len(phases) > 1:
            groups = set(EventSubjectAssignment.objects.filter(
                subject=subject, group__in=[p.event_group_id for p in phases]).values_list('group_id', flat=True))
            phases = [p for p in phases if p.event_group_id in groups] or phases
        if len(phases) > 1:
            return None, None, issue('phase_ambiguous', f"phase '{page_group}' exists in {len(phases)} groups/studies"
                                     ", add group (and study)", phase=page_group, n=len(phases))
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
        return f"{plan['subject'].identifier} · {phase.page_group.name} ({phase.event_group.name})"
    phase = session.phase
    return f"{session.subject.identifier} · {phase.page_group.name} ({phase.event_group.name}) · #{session.id}"


def _details(to_save, column_of):
    return [{'name': column_of(entry['definition']), 'old': str(entry['old'])[:MAX_SHOWN], 'new': str(entry['value'])[:MAX_SHOWN]}
            for entry in to_save]


def _plan_values(definitions, raw_values, existing, mode, errors, column_of, frozen=None):
    to_save, counts = [], Counter()
    for def_id, raw in raw_values.items():
        definition = definitions.get(def_id)
        if definition is None:
            errors.append(issue('question_gone', f"{column_of(def_id)}: question no longer exists",
                                column=column_of(def_id)))
            continue
        try:
            rules = frozen_definition(frozen[def_id]) if def_id in (frozen or {}) else definition
            value = normalize_metadata_value(rules, raw)
        except ValueError as exc:
            errors.append(issue('value_invalid', f"{column_of(def_id)}: {exc}", column=column_of(def_id),
                                value=raw, message=translate(str(exc))))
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
        to_save.append({'definition': def_id, 'value': value, 'old': current})
    return to_save, counts


def _column_values(values, columns, definitions, errors):
    raw, names, parts = {}, {}, defaultdict(dict)
    for column, (definition_id, choice) in columns.items():
        if choice is None:
            names.setdefault(definition_id, column)
            if values.get(column, '').strip():
                raw[definition_id] = friendly(definitions[definition_id], values[column])
        else:
            parts[definition_id][choice] = values.get(column, '')
    for definition_id, cells in parts.items():
        entry = definitions[definition_id]
        ranking = entry['expected_data_type'] == 'RANKING'
        names[definition_id] = f"{entry['name']} [...]"
        try:
            combined = (ic.ranking_from_ranks if ranking else ic.multi_from_flags)(cells, entry.get('choices') or [])
        except ValueError as exc:
            errors.append(issue('ranking_invalid' if ranking else 'multi_invalid', f"{entry['name']}: {exc}",
                                question=entry['name'], message=translate(str(exc))))
            continue
        if combined is not None:
            raw[definition_id] = json.dumps(combined, ensure_ascii=False) if combined else ''
    return raw, names


def _find_column(lookup, definitions, text):
    found = lookup.get(text.strip().casefold())
    part = ic.ranking_part(text) if found is None else None
    base = lookup.get(part[0].strip().casefold()) if part else None
    if base and definitions[base[0]]['expected_data_type'] in OPTION_TYPES:
        return base[0], part[1]
    return found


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


def import_subjects(request, table, filename, options, dry_run=True):
    user = request.user
    header, rows, delimiter = table.header, table.rows, table.delimiter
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
    result.columns = describe('subjects', user, table, options)

    existing, existing_ci = {}, {}
    for subject in SubjectProfile.objects.all():
        existing[subject.identifier] = subject
        existing_ci.setdefault(_casefold(subject.identifier), subject)
    events = list(Event.objects.all())
    groups = list(EventGroup.objects.select_related('event'))
    seen = {}
    plans = []
    for line, values in rows:
        identifier = values.get(cols['subject'], '').strip()
        if _casefold(identifier) not in existing_ci:
            identifier = ic.strip_prefix(identifier, 'sub-')
        errors, notes, changes = [], [], {}
        get = lambda field: values.get(cols[field], '').strip() if field in cols else ''
        if not identifier:
            result.add(line, 'error', errors=[issue('identifier_empty', 'identifier is empty')])
            continue
        if len(identifier) > 100:
            errors.append(issue('identifier_long', 'identifier longer than 100 characters'))
        if _casefold(identifier) in seen:
            errors.append(issue('identifier_twice', 'identifier appears twice in the file', line=seen[_casefold(identifier)]))
        seen.setdefault(_casefold(identifier), line)
        fields = {}
        try:
            fields['gender'] = ic.parse_gender(get('gender'))
        except ValueError as exc:
            errors.append(issue('gender_invalid', f"gender: {exc}", value=get('gender')))
        if personal:
            try:
                fields['birthday'] = ic.parse_date(get('birthday'))
                if fields['birthday'] and fields['birthday'] > timezone.localdate():
                    raise ValueError('lies in the future')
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
                                        group=group_name, study=event.name,
                                        known=', '.join(g.name for g in groups if g.event_id == event.pk) or '-'))
                else:
                    group = found[0]
        if event is not None and not can_in_scope(user, 'studies', 'edit', (event.pk, group.pk if group else None)):
            errors.append(issue('no_right_assign', 'no right to assign subjects in this study'))

        subject = existing.get(identifier) or existing_ci.get(_casefold(identifier))
        if subject is None:
            action = 'create'
            changes = dict(fields)
        elif not own_row_allowed(user, subject, 'edit'):
            result.add(line, 'error', identifier, errors=[issue('no_right_row', 'no right to change this row')])
            continue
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
        details = [{'name': field, 'field': True, 'new': str(value),
                    'old': str(getattr(subject, field) or '') if subject is not None else ''} for field, value in changes.items()]
        target = identifier + (f" → {event.name}" + (f" / {group.name}" if group else '') if event else '')
        if errors:
            result.add(line, 'error', target, action, errors=errors, notes=notes)
            continue
        if subject is not None and not count:
            result.add(line, 'unchanged', target, action, notes=notes)
            continue
        result.add(line, 'ok', target, action, changes=max(count, 1), notes=notes, details=details)
        plans.append((identifier, subject, changes, assign))

    if not dry_run and plans:
        record = Record()
        with transaction.atomic():
            for identifier, subject, changes, assign in plans:
                if subject is None:
                    subject = SubjectProfile.objects.create(identifier=identifier, **changes)
                    record.subjects.append([subject.pk, field_values(subject, ('gender', 'birthday', 'firstname', 'lastname'))])
                elif changes:
                    before = field_values(subject, changes)
                    for field, value in changes.items():
                        setattr(subject, field, value)
                    subject.save()
                    after = field_values(subject, changes)
                    record.fields += [[subject.pk, field, before[field], after[field]] for field in changes]
                if assign:
                    made, new = EventSubjectAssignment.objects.get_or_create(event=assign[0], subject=subject, group=assign[1])
                    if new:
                        record.assignments.append(made.pk)
        result.undo = record.token(user, 'subjects')
        _audit(request, 'subjects', result, filename)
    return result


def _answer_columns(header, cols):
    known = set(cols.values()) | set(BASE_COLUMNS) | {'phase_order'}
    return [c for c in header if c and c not in known]


def _page_group_name(options):
    value = options.get('page_group')
    if value in (None, ''):
        return ''
    page_group = _record(PageGroup, value)
    if page_group is None:
        raise ImportOptionError('page_group_unknown', 'Unknown phase.')
    return page_group.name


def import_answers(request, table, filename, options, dry_run=True):
    header, rows, delimiter = table.header, table.rows, table.delimiter
    cols = ic.find_columns(header)
    if 'age_at_first_session' in header and not {'session_id', 'page_group'} & set(cols):
        raise ic.ImportFileError('per_subject_table', 'This is the table per subject. Only the table per session (wide) can be read in.')
    mode = _mode(options)
    result = ImportResult('answers', dry_run, filename, delimiter, len(rows), mode)
    if 'session_id' not in cols and 'subject' not in cols:
        raise ic.ImportFileError('need_session_column',
                                 "A column 'session_id' or 'subject' (with 'page_group') is needed.")
    event = _event_from_options(options)
    matcher = SessionMatcher(request.user, event, _page_group_name(options))
    allow_create = _truthy(options.get('create_sessions', ''))
    columns = _answer_columns(header, cols)
    used = set()
    definitions = {}
    current_names = dict(MetaDataDefinition.objects.values_list('id', 'name'))
    plans = []
    targets = {}
    for line, values in rows:
        session, new, error = matcher.find(values, cols, allow_create)
        if error:
            result.add(line, 'error', errors=[error])
            continue
        key = ('session', session.id) if session is not None else ('new', new['subject'].pk, new['phase'].pk)
        if key in targets:
            result.add(line, 'error', _target(session, new),
                       errors=[issue('session_twice', 'this session appears twice in the file', line=targets[key])])
            continue
        targets[key] = line
        if new is not None:
            snapshot = build_session_snapshot(SimpleNamespace(phase=new['phase'], location_id=None, location=None))
        else:
            snapshot = ensure_snapshot(session)
        labels = _form_labels(snapshot)
        by_label = {}
        for component_id, (label, _name, form) in labels.items():
            by_label.setdefault(label, (component_id, form))
        raw_by_component, names = {}, {}
        found = defaultdict(dict)
        errors, notes = [], []
        entries = {place: {entry['id']: entry for entry in form.get('definitions', [])} for place, form in by_label.values()}
        lookups = {place: column_lookup(list(by_id.values()), current=current_names) for place, by_id in entries.items()}
        for column in columns:
            split = ic.split_answer_column(column, by_label.keys())
            place = by_label[split[0]][0] if split else None
            match = _find_column(lookups[place], entries[place], split[1]) if split else None
            if match:
                found[place][column] = match
                used.add(column)
        for place, matched in found.items():
            raw_by_component[place], known_names = _column_values(values, matched, entries[place], errors)
            names.update({(place, definition_id): name for definition_id, name in known_names.items()})

        missing = {d for values_ in raw_by_component.values() for d in values_ if d not in definitions}
        if missing:
            definitions.update(MetaDataDefinition.objects.in_bulk(list(missing)))
        component_plans, counts, details = [], Counter(), []
        for component_id, raw_values in raw_by_component.items():
            form = labels[component_id][2]
            existing = {}
            if not form.get('group_id'):
                errors.append(issue('form_gone', f"{labels[component_id][0]}: the form of this component no longer "
                                    "exists", form=labels[component_id][0]))
                continue
            if session is not None:
                group = MetaDataGroup(pk=form.get('group_id'))
                instance = form_instance(session, group, *component_id)
                if instance is not None:
                    existing = {v.definition_id: v.value for v in instance.values.all()}
            column_of = lambda def_id, c=component_id: names.get((c, def_id), str(def_id))
            to_save, partial = _plan_values(definitions, raw_values, existing, mode, errors, column_of, frozen=entries[component_id])
            counts.update(partial)
            details += _details(to_save, column_of)
            if to_save:
                component_plans.append((component_id, form.get('group_id'), to_save, entries[component_id]))
        notes_value = _notes_change(session, values.get(cols['notes'], '').strip() if 'notes' in cols else '', mode)
        if counts['kept']:
            notes.append(issue('kept', f"{counts['kept']} answer(s) kept (mode fill)", n=counts['kept']))
        change_count = sum(len(p[2]) for p in component_plans) + (1 if notes_value is not None else 0)
        if notes_value is not None:
            details.append({'name': 'notes', 'field': True, 'new': notes_value[:MAX_SHOWN],
                            'old': (session.notes or '')[:MAX_SHOWN] if session is not None else ''})
        target = _target(session, new)
        action = 'create' if new is not None else 'update'
        if errors:
            result.add(line, 'error', target, action, errors=errors, notes=notes)
        elif not change_count and new is not None and not values.get(cols.get('start', ''), '').strip():
            result.add(line, 'unchanged', target, action, notes=[*notes, issue('row_empty', 'empty row, no session created')])
        elif not change_count and new is None:
            result.add(line, 'unchanged', target, action, notes=notes)
        else:
            result.add(line, 'ok', target, action, changes=change_count, notes=notes, details=details)
            plans.append((session, new, component_plans, notes_value))
    result.ignored_columns = [c for c in columns if c not in used]
    result.columns = describe('answers', request.user, table, options, event, unused=result.ignored_columns)
    if columns and not used and 'notes' not in cols and result.summary['rows'] > result.summary['error']:
        raise ic.ImportFileError('no_answer_column', 'No column matches a question of these appointments.')

    if not dry_run and plans:
        record = Record()
        with transaction.atomic():
            for session, new, component_plans, notes_value in plans:
                if new is not None:
                    session = Session.objects.create(subject=new['subject'], phase=new['phase'],
                                                     start_datetime=new['start'])
                    session.snapshot = build_session_snapshot(session)
                    session.save(update_fields=['snapshot'])
                    record.sessions.append(session.pk)
                for component_id, group_id, to_save, frozen in component_plans:
                    group = MetaDataGroup.objects.get(pk=group_id)
                    instance = form_instance(session, group, *component_id, create=True)
                    upsert_metadata_values(instance, to_save, frozen=frozen)
                    record.saved(instance, to_save)
                if notes_value is not None:
                    record.notes.append([session.pk, session.notes or '', notes_value])
                    session.notes = notes_value
                    session.save(update_fields=['notes'])
        result.undo = record.token(request.user, 'answers')
        _audit(request, 'answers', result, filename)
    return result


def session_form_group(group_id):
    group = _record(MetaDataGroup, group_id)
    if group is None:
        raise ImportOptionError('form_missing', 'Choose a form.')
    session_ct = ContentType.objects.get_for_model(Session)
    if not group.category_id or not EntityMetaDataRegistry.objects.filter(
            target_table=session_ct, allowed_category_id=group.category_id, is_active=True).exists():
        raise ImportOptionError('form_not_allowed', 'This form is not allowed for sessions (Metadata -> Registry).')
    return group


def _form_entries(group):
    links = MetaDataGroupDefinition.objects.filter(group=group).select_related('definition').order_by('order')
    definitions = [link.definition for link in links]
    return {d.id: d for d in definitions}, {d.id: as_entry(d) for d in definitions}


def _form_columns(group, entries, header, fixed=()):
    prefix = f'{group.name} - '
    lookup = column_lookup(list(entries.values()), ('', prefix))
    of_target = {}
    for column in header:
        match = _find_column(lookup, entries, column) if column and column not in fixed else None
        if match and (match not in of_target or _casefold(column).startswith(_casefold(prefix))):
            of_target[match] = column
    if not of_target:
        raise ic.ImportFileError('no_form_column', f"No column matches a question of '{group.name}'.", form=group.name)
    return {column: match for match, column in of_target.items()}


def _add_form_row(result, plans, line, target, obj, instance, values, columns, definitions, entries):
    existing = {v.definition_id: v.value for v in instance.values.all()} if instance else {}
    errors, notes = [], []
    raw_values, names = _column_values(values, columns, entries, errors)
    column_of = lambda def_id: names.get(def_id, str(def_id))
    to_save, counts = _plan_values(definitions, raw_values, existing, result.mode, errors, column_of)
    if counts['kept']:
        notes.append(issue('kept', f"{counts['kept']} value(s) kept (mode fill)", n=counts['kept']))
    action = 'update' if instance else 'create'
    if errors:
        result.add(line, 'error', target, action, errors=errors, notes=notes)
    elif not to_save:
        result.add(line, 'unchanged', target, action, notes=notes)
    else:
        result.add(line, 'ok', target, action, changes=len(to_save), notes=notes, details=_details(to_save, column_of))
        plans.append((obj, instance, to_save))


def _save_forms(request, kind, result, filename, plans, group, content_type):
    record = Record()
    with transaction.atomic():
        for obj, instance, to_save in plans:
            if instance is None:
                instance = MetaDataGroupInstance.objects.create(
                    group=group, content_type=content_type, object_id=obj.pk,
                    creation_source=MetaDataGroupInstance.CreationSource.MANUAL)
            upsert_metadata_values(instance, to_save)
            record.saved(instance, to_save)
    result.undo = record.token(request.user, kind)
    _audit(request, kind, result, filename)


def _latest_forms(content_type, group):
    return {i.object_id: i for i in MetaDataGroupInstance.objects.filter(
        content_type=content_type, group=group, creation_source=MetaDataGroupInstance.CreationSource.MANUAL
    ).prefetch_related('values').order_by('created_at', 'id')}


def import_session_forms(request, table, filename, options, dry_run=True):
    header, rows, delimiter = table.header, table.rows, table.delimiter
    group = session_form_group(options.get('group_id'))
    result = ImportResult('session-forms', dry_run, filename, delimiter, len(rows), _mode(options))
    definitions, entries = _form_entries(group)
    questions = column_lookup(list(entries.values()))
    cols = ic.find_columns([c for c in header if c in SESSION_COLUMNS or _casefold(c) not in questions])
    if 'session_id' not in cols and 'subject' not in cols:
        raise ic.ImportFileError('need_session_column',
                                 "A column 'session_id' or 'subject' (with 'page_group') is needed.")
    columns = _form_columns(group, entries, header, SESSION_COLUMNS)
    known = set(cols.values()) | set(BASE_COLUMNS) | {'phase_order'}
    result.ignored_columns = [c for c in header if c and c not in known and c not in columns]
    event = _event_from_options(options)
    result.columns = describe('session-forms', request.user, table, options, event, entries.values(), group.name,
                              unused=result.ignored_columns)
    session_ct = ContentType.objects.get_for_model(Session)
    existing_forms = _latest_forms(session_ct, group)
    matcher = SessionMatcher(request.user, event, _page_group_name(options))
    plans, targets = [], {}
    for line, values in rows:
        session, _new, error = matcher.find(values, cols, allow_create=False)
        if error:
            result.add(line, 'error', errors=[error])
            continue
        if session.id in targets:
            result.add(line, 'error', _target(session),
                       errors=[issue('session_twice', 'this session appears twice in the file', line=targets[session.id])])
            continue
        targets[session.id] = line
        _add_form_row(result, plans, line, _target(session), session, existing_forms.get(session.id), values, columns,
                      definitions, entries)
    if not dry_run and plans:
        _save_forms(request, 'session-forms', result, filename, plans, group, session_ct)
    return result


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


def _form_names(group):
    return [name for name, _id, _choice in named_columns(list(_form_entries(group)[1].values()))]


def _table_rows(content_type):
    key = TABLE_KEYS[content_type.model]
    rows = content_type.model_class().objects.order_by(key, 'pk')
    return list(visible_people(rows) if content_type.model == 'subjectprofile' else rows)


def table_forms_export(model_name, group_id=None):
    content_type = table_of(model_name)
    group = table_form_group(content_type, group_id, required=False)
    instances = MetaDataGroupInstance.objects.filter(
        content_type=content_type, creation_source=MetaDataGroupInstance.CreationSource.MANUAL
    ).select_related('group').prefetch_related('values__definition').order_by('created_at', 'id')
    if group is not None:
        instances = instances.filter(group=group)
    instances = list(instances)
    groups = [group] if group is not None else sorted({i.group for i in instances}, key=lambda g: g.name.lower())
    columns, column_of, names = [], {}, defaultdict(QuestionNames)
    for form in groups:
        for name in _form_names(form):
            column = f"{form.name} - {name}"
            if column not in column_of:
                column_of[column] = len(columns)
                columns.append(column)
        for entry in _form_entries(form)[1].values():
            names[form.pk].of(entry['id'], entry['name'])
    cells = defaultdict(dict)
    for instance in instances:
        target = cells[instance.object_id]
        for value in instance.values.all():
            definition = value.definition
            question = names[instance.group_id].of(definition.pk, definition.name)
            if definition.expected_data_type in OPTION_TYPES:
                pairs = option_columns(definition, value.value, question)
            else:
                pairs = [(question, number(value.value) if definition.expected_data_type in NUMBER_TYPES else value.value)]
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
    names = _form_names(group)
    key = TABLE_KEYS[content_type.model]
    rows = [[obj.pk, getattr(obj, key)] + [''] * len(names) for obj in _table_rows(content_type)]
    return f"import_{content_type.model}_{bids_label(group.name, 'form')}.csv", ['id', key] + names, rows


def import_table_forms(request, table, filename, options, dry_run=True):
    header, rows, delimiter = table.header, table.rows, table.delimiter
    content_type = table_of(options.get('model'))
    group = table_form_group(content_type, options.get('group_id'))
    area = MODEL_AREAS.get(content_type.model, 'metadata')
    key = TABLE_KEYS[content_type.model]
    result = ImportResult('table-forms', dry_run, filename, delimiter, len(rows), _mode(options))
    by_header = {}
    for column in header:
        by_header.setdefault(_casefold(column), column or None)
    id_column, key_column = by_header.get('id'), by_header.get(key) or by_header.get('name')
    if id_column is None and key_column is None:
        raise ic.ImportFileError('need_table_column', f"A column 'id' or '{key}' is needed.", column=key)
    definitions, entries = _form_entries(group)
    columns = _form_columns(group, entries, header, (id_column, key_column))
    result.ignored_columns = [c for c in header if c and c not in (id_column, key_column) and c not in columns]
    result.columns = describe('table-forms', request.user, table, options, None, entries.values(), group.name, key,
                              unused=result.ignored_columns)
    model = content_type.model_class()
    objects = {obj.pk: obj for obj in model.objects.all()}
    by_key = defaultdict(list)
    for obj in objects.values():
        by_key[_casefold(getattr(obj, key))].append(obj)
    existing_forms = _latest_forms(content_type, group)
    plans, targets = [], {}
    for line, values in rows:
        obj, error = None, None
        raw_id = values.get(id_column, '').strip() if id_column else ''
        raw_key = values.get(key_column, '').strip() if key_column else ''
        if raw_id:
            obj = objects.get(parse_id(raw_id.removesuffix('.0')))
            if obj is None:
                error = issue('row_unknown', f"id {raw_id} does not exist", value=raw_id)
        elif raw_key:
            found = by_key.get(_casefold(raw_key), [])
            if len(found) == 1:
                obj = found[0]
            elif not found:
                error = issue('row_unknown', f"'{raw_key}' does not exist", value=raw_key)
            else:
                error = issue('row_ambiguous', f"'{raw_key}' exists {len(found)} times, use the column id",
                              value=raw_key, n=len(found))
        else:
            error = issue('row_missing', 'neither id nor name given')
        if error:
            result.add(line, 'error', errors=[error])
            continue
        target = f"{getattr(obj, key)} (#{obj.pk})"
        if obj.pk in targets:
            result.add(line, 'error', target, errors=[issue('row_twice', 'this row appears twice in the file', line=targets[obj.pk])])
            continue
        targets[obj.pk] = line
        if not can_in_scope(request.user, area, 'edit', scope_of(obj)) or not own_row_allowed(request.user, obj, 'edit'):
            result.add(line, 'error', target, errors=[issue('no_right_row', 'no right to change this row')])
            continue
        _add_form_row(result, plans, line, target, obj, existing_forms.get(obj.pk), values, columns, definitions, entries)
    if not dry_run and plans:
        _save_forms(request, 'table-forms', result, filename, plans, group, content_type)
    return result


IMPORTERS = {'subjects': import_subjects, 'answers': import_answers, 'session-forms': import_session_forms,
             'table-forms': import_table_forms}


def _columns_of_problem(kind, user, table, options):
    try:
        event = _event_from_options(options)
        if kind in ('subjects', 'answers'):
            return describe(kind, user, table, options, event)
        if kind == 'session-forms':
            group = session_form_group(options.get('group_id'))
            return describe(kind, user, table, options, event, _form_entries(group)[1].values(), group.name)
        content_type = table_of(options.get('model'))
        group = table_form_group(content_type, options.get('group_id'))
        return describe(kind, user, table, options, None, _form_entries(group)[1].values(), group.name, TABLE_KEYS[content_type.model])
    except ImportOptionError:
        return {}


def run_import(kind, request, raw, filename, options, dry_run=True):
    table = Table(raw, options)
    try:
        result = IMPORTERS[kind](request, table, filename, options, dry_run=dry_run)
    except ic.ImportFileError as exc:
        if exc.code != 'per_subject_table':
            exc.columns = _columns_of_problem(kind, request.user, table, options)
        raise
    if options.get('failed_rows'):
        header = [column for column in table.original if column and ic.plain(column) not in ERROR_COLUMNS]
        return {'header': header, 'rows': [{'cells': [table.records[line].get(column, '') for column in header], 'errors': errors}
                                           for line, errors in result.failed]}
    return result.as_dict()


def _question_columns(snapshot):
    return [f'{label} - {name}' for label, _name, form in _form_labels(snapshot).values()
            for name, _id, _choice in named_columns(form.get('definitions', []))]


def _with_planned(keys, event, phases, there, user):
    assignments = EventSubjectAssignment.objects.filter(event=event, group__isnull=False).select_related('subject')
    of_group = defaultdict(list)
    for assignment in visible_subjects(assignments, user, prefix='subject__'):
        of_group[assignment.group_id].append(assignment.subject)
    order = {(phase.event_group.name, phase.page_group.name): n for n, phase in enumerate(phases)}
    for phase in phases:
        if not can_in_scope(user, 'sessions', 'edit', (event.pk, phase.event_group_id)):
            continue
        keys += [['', subject.identifier, event.name, phase.event_group.name, phase.page_group.name, '']
                 for subject in of_group[phase.event_group_id] if (subject.pk, phase.pk) not in there]
    return sorted(keys, key=lambda row: (row[1].casefold(), order.get((row[3], row[4]), 0)))


def template(kind, options, user=None):
    if kind == 'subjects':
        return 'import_subjects.csv', SUBJECT_TEMPLATE, []
    event = _event_from_options(options)
    if kind == 'answers':
        if event is None:
            raise ImportOptionError('study_required', 'Choose a study.')
        planned = _truthy(options.get('create_sessions', ''))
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
        sessions = visible_rows(Session.objects.filter(phase__in=list(phases))).select_related(
            'subject', 'phase__event_group__event', 'phase__page_group').order_by('subject__identifier', 'phase__order')
        keys = [[s.id, s.subject.identifier, event.name, s.phase.event_group.name, s.phase.page_group.name,
                 f'{timezone.localtime(s.start_datetime):%Y-%m-%d %H:%M}'] for s in sessions]
        if planned:
            keys = _with_planned(keys, event, list(phases), {(s.subject_id, s.phase_id) for s in sessions}, user)
        head = SESSION_COLUMNS + (['start'] if planned else [])
        rows = [key[:len(head)] + [''] * len(columns) for key in keys]
        return f"import_answers_{bids_label(event.name, 'study')}.csv", head + columns, rows
    if kind == 'session-forms':
        group = session_form_group(options.get('group_id'))
        names = _form_names(group)
        sessions = Session.objects.select_related('subject', 'phase__event_group__event', 'phase__page_group')
        sessions = sessions.filter(phase__event_group__event=event) if event else sessions.none()
        rows = [[s.id, s.subject.identifier, s.phase.event_group.event.name, s.phase.event_group.name,
                 s.phase.page_group.name] + [''] * len(names)
                for s in visible_rows(sessions).order_by('subject__identifier', 'phase__order')]
        return f"import_{bids_label(group.name, 'form')}.csv", SESSION_COLUMNS + names, rows
    if kind == 'table-forms':
        return table_forms_template(options)
    raise ImportOptionError('kind_unknown', 'Unknown import.')
