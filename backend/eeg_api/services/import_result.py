from collections import Counter

from eeg_api.models import Event
from eeg_api.query_params import parse_id
from eeg_api.services.audit_log import log_action

MODES = ('fill', 'overwrite')
MAX_REPORTED_ROWS = 500
MAX_SHOWN = 200
SUMMARY_KEYS = ('rows', 'ok', 'unchanged', 'error', 'create', 'update', 'changes', 'replaced')


class ImportOptionError(Exception):

    def __init__(self, code, text, **params):
        super().__init__(text)
        self.code = code
        self.params = {key: str(value) for key, value in params.items()}


class RowProblem(Exception):

    def __init__(self, code, text, **params):
        super().__init__(text)
        self.issue = issue(code, text, **params)


def issue(code, text, **params):
    return {'code': code, 'params': {key: str(value) for key, value in params.items()}, 'text': text}


def fold(text):
    return str(text or '').strip().casefold()


def same_name(first, second):
    return fold(first) == fold(second)


def chosen_mode(options):
    mode = str(options.get('mode') or 'fill')
    if mode not in MODES:
        raise ImportOptionError('mode_invalid', f"mode must be one of: {', '.join(MODES)}")
    return mode


def record_by_id(model, value):
    pk = parse_id(value)
    return model.objects.filter(pk=pk).first() if pk is not None else None


def chosen_study(options):
    value = options.get('event')
    if value in (None, ''):
        return None
    study = record_by_id(Event, value)
    if study is None:
        raise ImportOptionError('study_unknown', 'Unknown study.')
    return study


class Row:

    def __init__(self, line, values, columns):
        self.line = line
        self.values = values
        self.columns = columns
        self.errors = []
        self.notes = []

    def get(self, field):
        return self.values.get(self.columns[field], '').strip() if field in self.columns else ''


class ImportResult:

    def __init__(self, kind, table, filename, mode, dry_run):
        self.kind = kind
        self.dry_run = dry_run
        self.mode = mode
        self.filename = filename
        self.delimiter = table.delimiter
        self.row_count = len(table.rows)
        self.rows = []
        self.summary = Counter()
        self.ignored_columns = []
        self.warnings = []
        self.columns = {}
        self.undo = ''
        self.failed = []

    def add(self, line, status, target='', action='', changes=0, errors=(), notes=(), details=()):
        replaced = sum(1 for entry in details if entry['old'])
        self.summary['rows'] += 1
        self.summary[status] += 1
        if status == 'ok':
            self.summary[action] += 1
            self.summary['changes'] += changes
            self.summary['replaced'] += replaced
        if status == 'error':
            self.failed.append((line, list(errors)))
        if len(self.rows) < MAX_REPORTED_ROWS:
            self.rows.append({
                'line': line, 'status': status, 'target': target, 'action': action, 'changes': changes,
                'errors': list(errors), 'notes': list(notes), 'details': list(details), 'replaced': replaced,
            })

    def totals(self):
        return {key: self.summary.get(key, 0) for key in SUMMARY_KEYS}

    def as_dict(self):
        return {
            'kind': self.kind, 'dry_run': self.dry_run, 'mode': self.mode,
            'file': {'name': self.filename, 'rows': self.row_count, 'delimiter': self.delimiter},
            'summary': self.totals(),
            'rows': self.rows, 'rows_truncated': self.summary['rows'] > len(self.rows),
            'ignored_columns': self.ignored_columns, 'warnings': self.warnings, 'columns': self.columns,
            'undo': self.undo,
        }

    def log(self, request):
        log_action(request, 'import', label=f'Import ({self.kind})', target_type='Import',
                   details={'file': self.filename, 'mode': self.mode, 'summary': self.totals()})
