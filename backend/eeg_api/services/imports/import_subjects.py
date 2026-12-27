from dataclasses import dataclass

from django.utils import timezone

from eeg_api.models import Event, EventGroup, EventSubjectAssignment, SubjectProfile
from eeg_api.permissions import can_in_scope, own_row_allowed, user_can
from eeg_api.query_params import record_by_id
from eeg_api.same_text import fold
from eeg_api.services.imports.import_csv import ImportFileError, find_columns, parse_date, parse_gender, strip_prefix
from eeg_api.services.imports.import_columns import describe, used_columns
from eeg_api.services.imports.import_result import (
    ImportOptionError, ImportResult, chosen_mode, chosen_study, issue, same_name,
)
from eeg_api.services.imports.import_table import TableImport
from eeg_api.services.imports.import_undo import UNDO_FIELDS, field_values

PERSONAL_FIELDS = ('firstname', 'lastname', 'birthday')
MAX_IDENTIFIER = 100
MAX_NAME = 150


@dataclass
class _Plan:
    identifier: str
    subject: SubjectProfile | None
    changes: dict
    study: Event | None
    group: EventGroup | None
    needs_assignment: bool

    @property
    def action(self):
        return 'create' if self.subject is None else 'update'

    @property
    def change_count(self):
        return len(self.changes) + (1 if self.needs_assignment else 0)

    @property
    def label(self):
        if self.study is None:
            return self.identifier
        group = f' / {self.group.name}' if self.group else ''
        return f'{self.identifier} → {self.study.name}{group}'

    def details(self):
        return [{'name': field, 'field': True, 'new': str(value), 'old': self._old(field)}
                for field, value in self.changes.items()]

    def _old(self, field):
        return '' if self.subject is None else str(getattr(self.subject, field) or '')


def import_subjects(request, table, filename, options, dry_run=True):
    return _SubjectImport(request, table, filename, options, dry_run).run()


class _SubjectImport(TableImport):

    def __init__(self, request, table, filename, options, dry_run):
        columns = find_columns(table.header)
        if 'subject' not in columns:
            raise ImportFileError('need_subject_column',
                                  "A column 'identifier' (or subject, pseudonym, Kennung) is needed.")
        super().__init__(request, table, columns, ImportResult('subjects', table, filename, chosen_mode(options), dry_run))
        self.user = request.user
        self.may_edit_personal = user_can(self.user, 'personal_data', 'edit')
        if not self.may_edit_personal and any(field in columns for field in PERSONAL_FIELDS):
            self.result.warnings.append('personal_data')
        self.default_study, self.default_group = _chosen_study_and_group(options)
        known = used_columns('subjects', columns)
        self.result.ignored_columns = [name for name in table.header if name and name not in known]
        self.result.columns = describe('subjects', self.user, table, options, unused=self.result.ignored_columns)
        self.by_identifier, self.by_folded_identifier = {}, {}
        for subject in SubjectProfile.objects.all():
            self.by_identifier[subject.identifier] = subject
            self.by_folded_identifier.setdefault(fold(subject.identifier), subject)
        self.studies = list(Event.objects.all())
        self.groups = list(EventGroup.objects.select_related('event'))

    def read(self, row):
        identifier = self._identifier(row)
        if not identifier:
            self.result.add(row.line, 'error', errors=[issue('identifier_empty', 'identifier is empty')])
            return
        self._check_identifier(row, identifier)
        fields = self._fields(row)
        study = self._study(row)
        group = self._group(row, study)
        if study is not None and not can_in_scope(self.user, 'studies', 'edit', (study.pk, group.pk if group else None)):
            row.errors.append(issue('no_right_assign', 'no right to assign subjects in this study'))
        subject = self.by_identifier.get(identifier) or self.by_folded_identifier.get(fold(identifier))
        if subject is not None and not own_row_allowed(self.user, subject, 'edit'):
            self.result.add(row.line, 'error', identifier, errors=[issue('no_right_row', 'no right to change this row')])
            return
        changes = fields if subject is None else self._changes(row, subject, fields)
        self._report(row, _Plan(identifier, subject, changes, study, group, _needs_assignment(subject, study, group)))

    def _identifier(self, row):
        identifier = row.get('subject')
        return identifier if fold(identifier) in self.by_folded_identifier else strip_prefix(identifier, 'sub-')

    def _check_identifier(self, row, identifier):
        if len(identifier) > MAX_IDENTIFIER:
            row.errors.append(issue('identifier_long', f'identifier longer than {MAX_IDENTIFIER} characters'))
        first_line = self.line_of.setdefault(fold(identifier), row.line)
        if first_line != row.line:
            row.errors.append(issue('identifier_twice', 'identifier appears twice in the file', line=first_line))

    def _fields(self, row):
        fields = {'gender': _gender(row)}
        if self.may_edit_personal:
            fields['birthday'] = _birthday(row)
            fields['firstname'] = _name(row, 'firstname')
            fields['lastname'] = _name(row, 'lastname')
        return {field: value for field, value in fields.items() if value not in (None, '')}

    def _study(self, row):
        name = row.get('study')
        if not name:
            return self.default_study
        found = [study for study in self.studies if same_name(study.name, name)]
        if len(found) == 1:
            return found[0]
        code, problem = ('study_ambiguous', 'is not unique') if found else ('study_not_found', 'not found')
        row.errors.append(issue(code, f"study '{name}' {problem}", study=name))
        return None

    def _group(self, row, study):
        name = row.get('group')
        if study is None:
            if name:
                row.errors.append(issue('group_needs_study', f"group '{name}' needs a study", group=name))
            return None
        default = self.default_group if self.default_group and self.default_group.event_id == study.pk else None
        if not name:
            return default
        groups = [group for group in self.groups if group.event_id == study.pk]
        found = next((group for group in groups if same_name(group.name, name)), None)
        if found is None:
            row.errors.append(issue('group_not_found', f"group '{name}' not found in '{study.name}'", group=name,
                                    study=study.name, known=', '.join(group.name for group in groups) or '-'))
        return found or default

    def _changes(self, row, subject, fields):
        changes = {}
        for field, value in fields.items():
            current = getattr(subject, field)
            if current == value:
                continue
            if current in (None, '') or self.result.mode == 'overwrite':
                changes[field] = value
            else:
                row.notes.append(issue('field_kept', f'{field} kept', field=field))
        return changes

    def _report(self, row, plan):
        if row.errors:
            self.result.add(row.line, 'error', plan.label, plan.action, errors=row.errors, notes=row.notes)
        elif plan.subject is not None and not plan.change_count:
            self.result.add(row.line, 'unchanged', plan.label, plan.action, notes=row.notes)
        else:
            self.result.add(row.line, 'ok', plan.label, plan.action, changes=max(plan.change_count, 1),
                            notes=row.notes, details=plan.details())
            self.plans.append(plan)

    def save_plan(self, plan, record):
        subject = _create(plan, record) if plan.subject is None else _update(plan, record)
        if plan.needs_assignment:
            _assign(plan, subject, record)


def _chosen_study_and_group(options):
    study = chosen_study(options)
    if options.get('group') in (None, ''):
        return study, None
    group = record_by_id(EventGroup, options['group'])
    if group is None:
        raise ImportOptionError('group_unknown', 'Unknown group.')
    if study is not None and group.event_id != study.pk:
        raise ImportOptionError('group_other_study', 'The group does not belong to the study.')
    return study or group.event, group


def _gender(row):
    try:
        return parse_gender(row.get('gender'))
    except ValueError as exc:
        row.errors.append(issue('gender_invalid', f'gender: {exc}', value=row.get('gender')))
        return None


def _birthday(row):
    try:
        birthday = parse_date(row.get('birthday'))
        if birthday and birthday > timezone.localdate():
            raise ValueError('lies in the future')
        return birthday
    except ValueError as exc:
        row.errors.append(issue('birthday_invalid', f'birthday: {exc}', value=row.get('birthday')))
        return None


def _name(row, field):
    name = row.get(field)
    if len(name) > MAX_NAME:
        row.errors.append(issue('name_long', f'{field}: longer than {MAX_NAME} characters', field=field))
    return name


def _needs_assignment(subject, study, group):
    if study is None:
        return False
    wanted = {} if group is None else {'group': group}
    return subject is None or not EventSubjectAssignment.objects.filter(event=study, subject=subject, **wanted).exists()


def _create(plan, record):
    subject = SubjectProfile.objects.create(identifier=plan.identifier, **plan.changes)
    record.subjects.append([subject.pk, field_values(subject, UNDO_FIELDS)])
    return subject


def _update(plan, record):
    subject, changes = plan.subject, plan.changes
    if changes:
        before = field_values(subject, changes)
        for field, value in changes.items():
            setattr(subject, field, value)
        subject.save()
        after = field_values(subject, changes)
        record.fields += [[subject.pk, field, before[field], after[field]] for field in changes]
    return subject


def _assign(plan, subject, record):
    without_group = EventSubjectAssignment.objects.filter(event=plan.study, subject=subject, group=None).first()
    if without_group is not None:
        without_group.group = plan.group
        without_group.save(update_fields=['group'])
        record.moved.append([without_group.pk, plan.group.pk])
        return
    assignment, created = EventSubjectAssignment.objects.get_or_create(event=plan.study, subject=subject, group=plan.group)
    if created:
        record.assignments.append(assignment.pk)
