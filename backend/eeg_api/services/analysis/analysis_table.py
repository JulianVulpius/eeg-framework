import re

from eeg_api.services.analysis import stats
from eeg_api.services.exports.export_rows import ExportRows

BASE_COLUMNS = (
    ('subject', 'text'), ('group', 'text'), ('phase_order', 'number'), ('page_group', 'text'), ('start', 'text'),
    ('gender', 'text'), ('age_at_session', 'number'), ('location', 'text'), ('session_id', 'number'),
)
MAX_SESSIONS = 5000


def _is_number(value):
    return stats.to_number(value) is not None and not re.match(r'\s*0\d', str(value))


def _base_cell(value, kind):
    if kind == 'number':
        return stats.to_number(value)
    return '' if value is None else str(value)


def _answer_cell(value, kind):
    if value in (None, ''):
        return None
    return stats.to_number(value) if kind == 'number' else str(value)


def answers_table(sessions):
    sessions = list(sessions)
    truncated = len(sessions) > MAX_SESSIONS
    export = ExportRows(sessions[:MAX_SESSIONS])
    columns = [{'key': key, 'label': key, 'type': kind, 'base': True} for key, kind in BASE_COLUMNS]
    answer_keys = []
    for index, (form, question) in enumerate(export.answer_columns, start=1):
        key = f'a{index}'
        given = [row.get((form, question)) for row in export.wide]
        given = [value for value in given if value not in (None, '')]
        kind = 'number' if given and all(_is_number(value) for value in given) else 'text'
        columns.append({'key': key, 'label': question, 'type': kind, 'form': form, 'question': question})
        answer_keys.append((key, (form, question), kind))
    rows = []
    for session, wide in zip(export.sessions, export.wide):
        base = {key: _base_cell(wide.get(key), kind) for key, kind in BASE_COLUMNS}
        answers = {key: _answer_cell(wide.get(source), kind) for key, source, kind in answer_keys}
        rows.append({**base, 'phase_order': session.phase.order, **answers})
    return {'columns': columns, 'rows': rows, 'sessions': len(rows), 'truncated': truncated}
