from eeg_api.services.forms.table_forms import NAME_FIELDS, entries_of, session_form, table_form, table_of
from eeg_api.services.imports.import_csv import ImportFileError, plain
from eeg_api.services.imports.import_answers import import_answers
from eeg_api.services.imports.import_columns import ERROR_COLUMNS, Table, describe
from eeg_api.services.imports.import_forms import import_session_forms, import_table_forms
from eeg_api.services.imports.import_result import ImportOptionError, chosen_study
from eeg_api.services.imports.import_subjects import import_subjects

IMPORTERS = {'subjects': import_subjects, 'answers': import_answers, 'session-forms': import_session_forms,
             'table-forms': import_table_forms}
KINDS = tuple(IMPORTERS)


def run_import(kind, request, raw, filename, options, dry_run=True):
    table = Table(raw, options)
    try:
        result = IMPORTERS[kind](request, table, filename, options, dry_run=dry_run)
    except ImportFileError as exc:
        if exc.code != 'per_subject_table':
            exc.columns = _columns_of_problem(kind, request.user, table, options)
        raise
    return _failed_rows(table, result) if options.get('failed_rows') else result.as_dict()


def _failed_rows(table, result):
    header = [column for column in table.original if column and plain(column) not in ERROR_COLUMNS]
    return {'header': header, 'rows': [
        {'cells': [table.records[line].get(column, '') for column in header], 'errors': errors}
        for line, errors in result.failed]}


def _columns_of_problem(kind, user, table, options):
    try:
        study = chosen_study(options)
        if kind in ('subjects', 'answers'):
            return describe(kind, user, table, options, study)
        if kind == 'session-forms':
            group = session_form(options.get('group_id'))
            return describe(kind, user, table, options, study, entries_of(group), group.name)
        content_type = table_of(options.get('model'))
        group = table_form(content_type, options.get('group_id'))
        return describe(kind, user, table, options, None, entries_of(group), group.name, NAME_FIELDS[content_type.model])
    except ImportOptionError:
        return {}
