from collections import Counter, defaultdict
from dataclasses import dataclass
from types import SimpleNamespace

from django.db import transaction

from eeg_api.models import MetaDataDefinition, MetaDataGroup, PageGroup, Session
from eeg_api.services import import_csv as ic
from eeg_api.services.form_columns import column_lookup
from eeg_api.services.import_columns import EXPORT_COLUMNS, describe
from eeg_api.services.import_result import (MAX_SHOWN, ImportOptionError, ImportResult, Row, RowProblem, chosen_mode,
                                            chosen_study, issue, record_by_id)
from eeg_api.services.answer_values import upsert_metadata_values
from eeg_api.services.import_sessions import SessionMatcher, SessionTarget
from eeg_api.services.import_undo import Record
from eeg_api.services.import_values import ValuePlan, answers_in, find_question
from eeg_api.services.session_service import ensure_snapshot, form_instance
from eeg_api.services.snapshots import build_session_snapshot, form_labels


class _Form:

    def __init__(self, place, label, form, current_names):
        self.place = place
        self.label = label
        self.group_id = form.get('group_id')
        self.entries = {entry['id']: entry for entry in form.get('definitions', [])}
        self.lookup = column_lookup(list(self.entries.values()), current=current_names)


@dataclass
class _Plan:
    target: SessionTarget
    forms: list
    notes: str | None

    @property
    def change_count(self):
        return sum(len(to_save) for _form, to_save in self.forms) + (1 if self.notes is not None else 0)


def is_ticked(value):
    return str(value).strip().lower() in ('1', 'true', 'yes', 'ja', 'on')


def chosen_appointment(options):
    value = options.get('page_group')
    if value in (None, ''):
        return ''
    page_group = record_by_id(PageGroup, value)
    if page_group is None:
        raise ImportOptionError('page_group_unknown', 'Unknown phase.')
    return page_group.name


def import_answers(request, table, filename, options, dry_run=True):
    return _AnswerImport(request, table, filename, options, dry_run).run()


class _AnswerImport:

    def __init__(self, request, table, filename, options, dry_run):
        self.request, self.table, self.options = request, table, options
        self.columns = ic.find_columns(table.header)
        names_a_session = bool({'session_id', 'page_group'} & set(self.columns))
        if 'age_at_first_session' in table.header and not names_a_session:
            raise ic.ImportFileError('per_subject_table',
                                     'This is the table per subject. Only the table per session (wide) can be read in.')
        self.result = ImportResult('answers', table, filename, chosen_mode(options), dry_run)
        if 'session_id' not in self.columns and 'subject' not in self.columns:
            raise ic.ImportFileError('need_session_column',
                                     "A column 'session_id' or 'subject' (with 'page_group') is needed.")
        self.study = chosen_study(options)
        self.matcher = SessionMatcher(request.user, self.study, chosen_appointment(options))
        self.may_create = is_ticked(options.get('create_sessions', ''))
        known = set(self.columns.values()) | EXPORT_COLUMNS
        self.answer_columns = [name for name in table.header if name and name not in known]
        self.used_columns = set()
        self.definitions = {}
        self.current_names = dict(MetaDataDefinition.objects.values_list('id', 'name'))
        self.line_of = {}
        self.plans = []

    def run(self):
        for line, values in self.table.rows:
            self._read(Row(line, values, self.columns))
        self._describe_columns()
        if self.plans and not self.result.dry_run:
            self._save()
        return self.result

    def _read(self, row):
        try:
            target = self.matcher.find(row, self.may_create)
        except RowProblem as problem:
            self.result.add(row.line, 'error', errors=[problem.issue])
            return
        first_line = self.line_of.setdefault(target.key, row.line)
        if first_line != row.line:
            self.result.add(row.line, 'error', target.label,
                            errors=[issue('session_twice', 'this session appears twice in the file', line=first_line)])
            return
        forms = self._forms(target)
        answers = [(form, *answers_in(row, matched, form.entries)) for form, matched in self._matched_columns(forms)]
        self._load_definitions(raw for _form, raw, _names in answers)
        planned, counts, details = [], Counter(), []
        for form, raw, names in answers:
            if not form.group_id:
                row.errors.append(issue('form_gone', f'{form.label}: the form of this component no longer exists',
                                        form=form.label))
                continue
            values = ValuePlan(row, self.result.mode, _saved_answers(target, form),
                               name_of=lambda definition_id, names=names: names.get(definition_id, str(definition_id)))
            values.read(raw, self.definitions, frozen=form.entries)
            counts.update(values.counts)
            details += values.details()
            if values.to_save:
                planned.append((form, values.to_save))
        if counts['kept']:
            row.notes.append(issue('kept', f"{counts['kept']} answer(s) kept (mode fill)", n=counts['kept']))
        plan = _Plan(target, planned, _new_notes(target, row.get('notes'), self.result.mode))
        if plan.notes is not None:
            details.append(_notes_detail(target, plan.notes))
        self._report(row, plan, details)

    def _forms(self, target):
        if target.is_new:
            snapshot = build_session_snapshot(SimpleNamespace(phase=target.phase, location_id=None, location=None))
        else:
            snapshot = ensure_snapshot(target.session)
        forms = {}
        for place, (label, _name, form) in form_labels(snapshot).items():
            if label not in forms:
                forms[label] = _Form(place, label, form, self.current_names)
        return forms

    def _matched_columns(self, forms):
        matched = defaultdict(dict)
        for column in self.answer_columns:
            label_and_question = ic.split_answer_column(column, forms.keys())
            if label_and_question is None:
                continue
            label, question = label_and_question
            found = find_question(forms[label].lookup, forms[label].entries, question)
            if found:
                matched[label][column] = found
                self.used_columns.add(column)
        return [(forms[label], columns) for label, columns in matched.items()]

    def _load_definitions(self, all_answers):
        missing = {definition_id for raw in all_answers for definition_id in raw if definition_id not in self.definitions}
        if missing:
            self.definitions.update(MetaDataDefinition.objects.in_bulk(list(missing)))

    def _report(self, row, plan, details):
        label, action = plan.target.label, 'create' if plan.target.is_new else 'update'
        if row.errors:
            self.result.add(row.line, 'error', label, action, errors=row.errors, notes=row.notes)
            return
        if not plan.change_count and not plan.target.is_new:
            self.result.add(row.line, 'unchanged', label, action, notes=row.notes)
            return
        if not plan.change_count and not row.get('start'):
            row.notes.append(issue('row_empty', 'empty row, no session created'))
            self.result.add(row.line, 'unchanged', label, action, notes=row.notes)
            return
        self.result.add(row.line, 'ok', label, action, changes=plan.change_count, notes=row.notes, details=details)
        self.plans.append(plan)

    def _describe_columns(self):
        result = self.result
        result.ignored_columns = [column for column in self.answer_columns if column not in self.used_columns]
        result.columns = describe('answers', self.request.user, self.table, self.options, self.study,
                                  unused=result.ignored_columns)
        nothing_matched = self.answer_columns and not self.used_columns and 'notes' not in self.columns
        if nothing_matched and result.summary['rows'] > result.summary['error']:
            raise ic.ImportFileError('no_answer_column', 'No column matches a question of these appointments.')

    def _save(self):
        record = Record()
        with transaction.atomic():
            for plan in self.plans:
                session = _create_session(plan.target, record) if plan.target.is_new else plan.target.session
                for form, to_save in plan.forms:
                    group = MetaDataGroup.objects.get(pk=form.group_id)
                    instance = form_instance(session, group, *form.place, create=True)
                    upsert_metadata_values(instance, to_save, frozen=form.entries)
                    record.saved(instance, to_save)
                if plan.notes is not None:
                    record.notes.append([session.pk, session.notes or '', plan.notes])
                    session.notes = plan.notes
                    session.save(update_fields=['notes'])
        self.result.undo = record.token(self.request.user, 'answers')
        self.result.log(self.request)


def _saved_answers(target, form):
    if target.is_new:
        return {}
    instance = form_instance(target.session, MetaDataGroup(pk=form.group_id), *form.place)
    return {value.definition_id: value.value for value in instance.values.all()} if instance is not None else {}


def _new_notes(target, given, mode):
    current = '' if target.is_new else (target.session.notes or '').strip()
    if not given or given == current or (current and mode == 'fill'):
        return None
    return given


def _notes_detail(target, notes):
    old = '' if target.is_new else (target.session.notes or '')
    return {'name': 'notes', 'field': True, 'new': notes[:MAX_SHOWN], 'old': old[:MAX_SHOWN]}


def _create_session(target, record):
    session = Session.objects.create(subject=target.subject, phase=target.phase, start_datetime=target.start)
    session.snapshot = build_session_snapshot(session)
    session.save(update_fields=['snapshot'])
    record.sessions.append(session.pk)
    return session
