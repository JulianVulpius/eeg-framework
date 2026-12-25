from __future__ import annotations

import csv
import io
import re
from datetime import date

from eeg_api.services import xlsx_reader
from eeg_api.services.csv_output import unguarded

MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5000

COLUMN_ALIASES = {
    'session_id': ('session_id', 'session', 'sitzung', 'sitzung_id', 'sitzungs_id', 'ses'),
    'subject': ('subject', 'identifier', 'pseudonym', 'proband', 'probandin', 'kennung', 'participant_id',
                'participant', 'sub', 'teilnehmer', 'teilnehmerin', 'code', 'vp', 'vpn', 'vp_nr', 'vp_code', 'versuchsperson',
                'probandencode', 'probandennummer', 'teilnehmercode', 'subject_id', 'participant_code'),
    'study': ('study', 'studie', 'event'),
    'group': ('group', 'gruppe', 'event_group', 'arm'),
    'page_group': ('page_group', 'phase', 'phase_name', 'phasenname', 'termin'),
    'start': ('start', 'datum', 'date', 'start_datetime', 'zeitpunkt'),
    'notes': ('notes', 'notizen', 'notiz', 'bemerkung', 'bemerkungen'),
    'gender': ('gender', 'sex', 'geschlecht', 'geschl.', 'geschl'),
    'birthday': ('birthday', 'geburtstag', 'geburtsdatum', 'birth_date', 'date_of_birth', 'dob', 'geb.', 'geb', 'geb._datum'),
    'firstname': ('firstname', 'first_name', 'vorname'),
    'lastname': ('lastname', 'last_name', 'nachname', 'name'),
}

_GENDER = {
    'M': ('m', 'male', 'mann', 'maennlich', 'männlich', 'man', 'männl', 'maennl'),
    'F': ('f', 'w', 'female', 'frau', 'weiblich', 'woman', 'weibl'),
    'O': ('o', 'd', 'x', 'other', 'divers', 'andere', 'anderes', 'diverse'),
}
_DATE_PATTERNS = (
    (re.compile(r'^(\d{4})-(\d{1,2})-(\d{1,2})$'), ('y', 'm', 'd')),
    (re.compile(r'^(\d{4})/(\d{1,2})/(\d{1,2})$'), ('y', 'm', 'd')),
    (re.compile(r'^(\d{1,2})\.(\d{1,2})\.(\d{4})$'), ('d', 'm', 'y')),
)


class ImportFileError(Exception):

    def __init__(self, code, text, **params):
        super().__init__(text)
        self.code = code
        self.params = {key: str(value) for key, value in params.items()}


def plain(text) -> str:
    return re.sub(r'\s+', ' ', str(text or '')).strip().rstrip('.:?!*').strip().casefold()


def _key(text) -> str:
    return re.sub(r'[\s\-]+', '_', str(text or '').strip().lower())


_KNOWN_COLUMNS = {'id'} | {alias for aliases in COLUMN_ALIASES.values() for alias in aliases}


def _delimiter(first):
    def fit(delimiter):
        cells = next(csv.reader([first], delimiter=delimiter), [])
        return sum(_key(cell) in _KNOWN_COLUMNS for cell in cells), first.count(delimiter)
    return max((';', ',', '\t'), key=fit)


def read_table(raw: bytes):
    if raw is None or not raw.strip():
        raise ImportFileError('file_empty', 'The file is empty.')
    if len(raw) > MAX_BYTES:
        raise ImportFileError('file_too_large', f'The file is larger than {MAX_BYTES // (1024 * 1024)} MB.',
                              mb=MAX_BYTES // (1024 * 1024))
    if xlsx_reader.is_xlsx(raw) or xlsx_reader.is_ole(raw):
        try:
            records = xlsx_reader.read_xlsx(raw)
        except xlsx_reader.XlsxError as exc:
            raise ImportFileError(exc.code, str(exc), **exc.params)
        return _table(records, 'xlsx')
    for encoding in ('utf-8-sig', 'cp1252'):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:                                             # pragma: no cover
        raise ImportFileError('not_text', 'The file is not a text (CSV) file.')
    delimiter = _delimiter(text.splitlines()[0] if text.splitlines() else '')
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    try:
        records = [(reader.line_num, record) for record in reader]
    except csv.Error as exc:
        raise ImportFileError('csv_invalid', f'The file could not be read as CSV: {exc}', message=exc)
    return _table(records, delimiter)


def _table(records, delimiter):
    if not records:
        raise ImportFileError('file_empty', 'The file is empty.')
    header = [unguarded(str(name).strip()) for name in records[0][1]]
    if not any(header):
        raise ImportFileError('header_missing', 'The first line must contain the column names.')
    seen = set()
    for name in header:
        if name and name in seen:
            raise ImportFileError('column_twice', f"The column '{name}' appears twice.", column=name)
        seen.add(name)
    rows = []
    for line, record in records[1:]:
        if not any(str(cell).strip() for cell in record):
            continue
        if len(rows) >= MAX_ROWS:
            raise ImportFileError('too_many_rows', f'At most {MAX_ROWS} rows per file.', max=MAX_ROWS)
        values = {name: (unguarded(str(record[i]).strip()) if i < len(record) else '') for i, name in enumerate(header) if name}
        rows.append((line, values))
    if not rows:
        raise ImportFileError('no_rows', 'The file has no data rows.')
    return header, rows, delimiter


def find_columns(header) -> dict:
    keys = {_key(name): name for name in header if name}
    found = {}
    for field, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in keys:
                found[field] = keys[alias]
                break
    return found


def parse_gender(value):
    text = str(value or '').strip().lower().rstrip('.')
    if not text:
        return None
    for code, words in _GENDER.items():
        if text in words:
            return code
    raise ValueError(f"unknown sex '{value}' (use M, F or O)")


def parse_date(value, today=None, allow_future=False):
    text = str(value or '').strip()
    if not text:
        return None
    text = text.split(' ')[0].split('T')[0]
    for pattern, order in _DATE_PATTERNS:
        match = pattern.match(text)
        if match:
            parts = dict(zip(order, (int(part) for part in match.groups())))
            try:
                result = date(parts['y'], parts['m'], parts['d'])
            except ValueError:
                raise ValueError(f"invalid date '{value}'")
            if result.year < 1900 or (not allow_future and result > (today or date.today())):
                raise ValueError(f"implausible date '{value}'")
            return result
    raise ValueError(f"unknown date format '{value}' (use YYYY-MM-DD or DD.MM.YYYY)")


def strip_prefix(value, prefix):
    text = str(value or '').strip()
    return text[len(prefix):] if text.lower().startswith(prefix) else text


def split_answer_column(column, labels):
    best = None
    for label in labels:
        prefix = f"{label} - "
        if column.startswith(prefix) and len(column) > len(prefix):
            if best is None or len(label) > len(best[0]):
                best = (label, column[len(prefix):])
    return best


_RANKING_COLUMN = re.compile(r'^(.*) \[(.+)\]$')


def ranking_part(question):
    match = _RANKING_COLUMN.match(question)
    return (match.group(1), match.group(2)) if match else None


def ranking_from_ranks(ranks: dict, choices: list):
    filled = {option: str(value).strip() for option, value in ranks.items() if str(value).strip()}
    if not filled:
        return None
    try:
        numbers = {option: float(value.replace(',', '.')) for option, value in filled.items()}
        if not all(rank.is_integer() for rank in numbers.values()):
            raise ValueError
    except ValueError:
        raise ValueError('ranks must be whole numbers (1 = first)')
    expected = [str(c) for c in choices]
    if sorted(numbers) != sorted(expected):
        missing = [c for c in expected if c not in numbers]
        raise ValueError(f"every option needs a rank; missing: {', '.join(missing)}")
    if sorted(numbers.values()) != list(range(1, len(expected) + 1)):
        raise ValueError(f"ranks must be 1 to {len(expected)}, each once")
    return [option for option, _rank in sorted(numbers.items(), key=lambda item: item[1])]


TICKED = {'1', 'x', 'ja', 'yes', 'true', 'wahr', 'y', 'j'}
NOT_TICKED = {'0', 'nein', 'no', 'false', 'falsch', 'n', '-'}


def multi_from_flags(flags: dict, choices: list):
    filled = {option: str(value).strip().lower() for option, value in flags.items() if str(value).strip()}
    if not filled:
        return None
    unknown = [option for option in filled if option not in [str(c) for c in choices]]
    if unknown:
        raise ValueError(f"unknown options: {', '.join(unknown)}")
    wrong = [option for option, value in filled.items() if value not in TICKED | NOT_TICKED]
    if wrong:
        raise ValueError(f"use 1 (ticked) or 0 (not ticked): {', '.join(wrong)}")
    return [str(c) for c in choices if filled.get(str(c)) in TICKED]
