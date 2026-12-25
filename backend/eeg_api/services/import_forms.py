from collections import defaultdict

from django.contrib.contenttypes.models import ContentType
from django.db import transaction

from eeg_api.models import MetaDataGroupInstance, Session
from eeg_api.permissions import MODEL_AREAS, can_in_scope, own_row_allowed, scope_of
from eeg_api.query_params import parse_id
from eeg_api.services import import_csv as ic
from eeg_api.services.answer_values import upsert_metadata_values
from eeg_api.services.form_columns import as_entry, column_lookup
from eeg_api.services.import_answers import chosen_appointment
from eeg_api.services.import_columns import EXPORT_COLUMNS, describe
from eeg_api.services.import_result import ImportResult, Row, RowProblem, chosen_mode, chosen_study, fold, issue
from eeg_api.services.import_sessions import SessionMatcher
from eeg_api.services.import_undo import Record
from eeg_api.services.import_values import ValuePlan, answers_in, find_question
from eeg_api.services.table_forms import MANUAL, NAME_FIELDS, latest_forms, questions_of, session_form, table_form, table_of

SESSION_COLUMNS = ['session_id', 'subject', 'study', 'group', 'page_group']


def import_session_forms(request, table, filename, options, dry_run=True):
    return _SessionFormImport(request, table, filename, options, dry_run).run()


def import_table_forms(request, table, filename, options, dry_run=True):
    return _TableFormImport(request, table, filename, options, dry_run).run()


class _FormImport:
    twice = ('', '')

    def __init__(self, request, table, group, content_type, result):
        self.request, self.table, self.group = request, table, group
        self.content_type = content_type
        self.result = result
        self.definitions = {definition.id: definition for definition in questions_of(group)}
        self.entries = {pk: as_entry(definition) for pk, definition in self.definitions.items()}
        self.answer_columns = {}
        self.existing = {}
        self.line_of = {}
        self.plans = []

    def run(self):
        for line, values in self.table.rows:
            self._read(Row(line, values, self.columns))
        if self.plans and not self.result.dry_run:
            self._save()
        return self.result

    def find(self, row):
        raise NotImplementedError

    def _read(self, row):
        label = ''
        try:
            obj, label = self.find(row)
            self._refuse_twice(row, obj)
            self._check_right(obj)
        except RowProblem as problem:
            self.result.add(row.line, 'error', label, errors=[problem.issue])
            return
        self._read_answers(row, obj, label)

    def _refuse_twice(self, row, obj):
        first_line = self.line_of.setdefault(obj.pk, row.line)
        if first_line != row.line:
            raise RowProblem(*self.twice, line=first_line)

    def _check_right(self, obj):
        pass

    def _read_answers(self, row, obj, label):
        instance = self.existing.get(obj.pk)
        saved = {value.definition_id: value.value for value in instance.values.all()} if instance else {}
        raw, names = answers_in(row, self.answer_columns, self.entries)
        plan = ValuePlan(row, self.result.mode, saved, name_of=lambda pk: names.get(pk, str(pk)))
        plan.read(raw, self.definitions)
        kept, action = plan.counts['kept'], 'update' if instance else 'create'
        if kept:
            row.notes.append(issue('kept', f'{kept} value(s) kept (mode fill)', n=kept))
        if row.errors:
            self.result.add(row.line, 'error', label, action, errors=row.errors, notes=row.notes)
        elif not plan.to_save:
            self.result.add(row.line, 'unchanged', label, action, notes=row.notes)
        else:
            self.result.add(row.line, 'ok', label, action, changes=len(plan.to_save), notes=row.notes, details=plan.details())
            self.plans.append((obj, instance, plan.to_save))

    def _match_columns(self, not_answers):
        prefix = f'{self.group.name} - '
        lookup = column_lookup(list(self.entries.values()), ('', prefix))
        column_of = {}
        for column in self.table.header:
            question = find_question(lookup, self.entries, column) if column and column not in not_answers else None
            if question and (question not in column_of or fold(column).startswith(fold(prefix))):
                column_of[question] = column
        if not column_of:
            raise ic.ImportFileError('no_form_column', f"No column matches a question of '{self.group.name}'.",
                                     form=self.group.name)
        self.answer_columns = {column: question for question, column in column_of.items()}

    def _save(self):
        record = Record()
        with transaction.atomic():
            for obj, instance, to_save in self.plans:
                if instance is None:
                    instance = MetaDataGroupInstance.objects.create(
                        group=self.group, content_type=self.content_type, object_id=obj.pk, creation_source=MANUAL)
                upsert_metadata_values(instance, to_save)
                record.saved(instance, to_save)
        self.result.undo = record.token(self.request.user, self.result.kind)
        self.result.log(self.request)


class _SessionFormImport(_FormImport):
    twice = ('session_twice', 'this session appears twice in the file')

    def __init__(self, request, table, filename, options, dry_run):
        group = session_form(options.get('group_id'))
        result = ImportResult('session-forms', table, filename, chosen_mode(options), dry_run)
        super().__init__(request, table, group, ContentType.objects.get_for_model(Session), result)
        questions = column_lookup(list(self.entries.values()))
        self.columns = ic.find_columns([column for column in table.header
                                        if column in SESSION_COLUMNS or fold(column) not in questions])
        if 'session_id' not in self.columns and 'subject' not in self.columns:
            raise ic.ImportFileError('need_session_column',
                                     "A column 'session_id' or 'subject' (with 'page_group') is needed.")
        self._match_columns(SESSION_COLUMNS)
        known = {*self.columns.values(), *EXPORT_COLUMNS, *self.answer_columns}
        result.ignored_columns = [column for column in table.header if column and column not in known]
        study = chosen_study(options)
        result.columns = describe('session-forms', request.user, table, options, study, self.entries.values(), group.name,
                                  unused=result.ignored_columns)
        self.existing = latest_forms(self.content_type, group)
        self.matcher = SessionMatcher(request.user, study, chosen_appointment(options))

    def find(self, row):
        target = self.matcher.find(row)
        return target.session, target.label


class _TableFormImport(_FormImport):
    twice = ('row_twice', 'this row appears twice in the file')

    def __init__(self, request, table, filename, options, dry_run):
        content_type = table_of(options.get('model'))
        group = table_form(content_type, options.get('group_id'))
        self.name_field = NAME_FIELDS[content_type.model]
        result = ImportResult('table-forms', table, filename, chosen_mode(options), dry_run)
        self.columns = _key_columns(table.header, self.name_field)
        super().__init__(request, table, group, content_type, result)
        self._match_columns(self.columns.values())
        known = {*self.columns.values(), *self.answer_columns}
        result.ignored_columns = [column for column in table.header if column and column not in known]
        result.columns = describe('table-forms', request.user, table, options, None, self.entries.values(), group.name,
                                  self.name_field, unused=result.ignored_columns)
        self.by_id, self.by_name = {}, defaultdict(list)
        for obj in content_type.model_class().objects.all():
            self.by_id[obj.pk] = obj
            self.by_name[fold(getattr(obj, self.name_field))].append(obj)
        self.existing = latest_forms(content_type, group)

    def find(self, row):
        obj = self._object(row)
        return obj, f'{getattr(obj, self.name_field)} (#{obj.pk})'

    def _object(self, row):
        number, name = row.get('id'), row.get('name')
        if number:
            obj = self.by_id.get(parse_id(number.removesuffix('.0')))
            if obj is None:
                raise RowProblem('row_unknown', f'id {number} does not exist', value=number)
            return obj
        if not name:
            raise RowProblem('row_missing', 'neither id nor name given')
        found = self.by_name.get(fold(name), [])
        if not found:
            raise RowProblem('row_unknown', f"'{name}' does not exist", value=name)
        if len(found) > 1:
            raise RowProblem('row_ambiguous', f"'{name}' exists {len(found)} times, use the column id", value=name,
                             n=len(found))
        return found[0]

    def _check_right(self, obj):
        user, area = self.request.user, MODEL_AREAS.get(self.content_type.model, 'metadata')
        if not can_in_scope(user, area, 'edit', scope_of(obj)) or not own_row_allowed(user, obj, 'edit'):
            raise RowProblem('no_right_row', 'no right to change this row')


def _key_columns(header, name_field):
    by_name = {}
    for column in header:
        by_name.setdefault(fold(column), column)
    columns = {'id': by_name.get('id'), 'name': by_name.get(name_field) or by_name.get('name')}
    if not any(columns.values()):
        raise ic.ImportFileError('need_table_column', f"A column 'id' or '{name_field}' is needed.", column=name_field)
    return {field: column for field, column in columns.items() if column}
