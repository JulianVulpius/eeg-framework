import re

from eeg_api.services import stats
from eeg_api.services.export import SessionExport

BASE_COLUMNS = (
    ('subject', 'text'), ('group', 'text'), ('phase_order', 'number'), ('page_group', 'text'), ('start', 'text'),
    ('gender', 'text'), ('age_at_session', 'number'), ('location', 'text'), ('session_id', 'number'),
)
MAX_SESSIONS = 5000


def _is_number(value):
    return stats.to_number(value) is not None and not re.match(r'\s*0\d', str(value))


def answers_table(sessions):
    sessions = list(sessions)
    truncated = len(sessions) > MAX_SESSIONS
    export = SessionExport(sessions[:MAX_SESSIONS])
    columns = [{'key': key, 'label': key, 'type': kind, 'base': True} for key, kind in BASE_COLUMNS]
    answer_keys = []
    for index, (form, question) in enumerate(export.answer_columns, start=1):
        key = f'a{index}'
        given = [row.get((form, question)) for row in export.wide_rows]
        given = [value for value in given if value not in (None, '')]
        kind = 'number' if given and all(_is_number(value) for value in given) else 'text'
        columns.append({'key': key, 'label': question, 'type': kind, 'form': form, 'question': question})
        answer_keys.append((key, (form, question), kind))
    rows = []
    for wide in export.wide_rows:
        row = {}
        for key, kind in BASE_COLUMNS:
            value = wide.get(key)
            row[key] = stats.to_number(value) if kind == 'number' else ('' if value is None else str(value))
        for key, source, kind in answer_keys:
            value = wide.get(source)
            if value in (None, ''):
                row[key] = None
            elif kind == 'number':
                row[key] = stats.to_number(value)
            else:
                row[key] = value if isinstance(value, str) else str(value)
        rows.append(row)
    return {'columns': columns, 'rows': rows, 'sessions': len(rows), 'truncated': truncated}
