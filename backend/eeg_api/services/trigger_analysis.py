import csv
import io
import math

from eeg_api.models import TriggerEvent
from eeg_api.services.channel_names import COUNTER_COLUMNS, DELTA_COLUMNS, TRIGGER_COLUMNS
from eeg_api.services.csv_output import csv_text
from eeg_api.services.marker_alignment import DEFAULT_TOLERANCE_MS, align

DEFAULT_SAMPLING_RATE = 250.0
NO_MARK = {'', '0', 'nan', 'none', 'null', 'na', 'n/a', '-'}

RESULT_COLUMNS = [
    'result', 'trigger_value', 'file_time_s', 'file_sample', 'laptop_time', 'deviation_ms',
    'run_id', 'playlist', 'sequence', 'message', 'log_status',
]


class TriggerAnalysisError(Exception):
    def __init__(self, code, message, **extra):
        super().__init__(message)
        self.code = code
        self.message = message
        self.extra = extra


def normalize_value(value):
    text = str(value).strip()
    try:
        number = float(text.replace(',', '.'))
    except ValueError:
        return text
    if math.isfinite(number) and number.is_integer():
        return str(int(number))
    return text


def mark_value(text):
    value = normalize_value(str(text or '').strip().strip('"'))
    return '' if value.casefold() in NO_MARK else value


def sniff_delimiter(header_line):
    known = {*TRIGGER_COLUMNS, *COUNTER_COLUMNS, *DELTA_COLUMNS}

    def fit(delimiter):
        cells = next(csv.reader([header_line], delimiter=delimiter), [])
        return sum(cell.strip().lower() in known for cell in cells), header_line.count(delimiter)
    return max((',', ';', '\t'), key=fit)


def read_file_triggers(handle):
    first = handle.readline()
    if not first:
        raise TriggerAnalysisError('EMPTY_FILE', 'The file is empty.')
    delimiter = sniff_delimiter(first)
    header = [cell.strip().strip('"') for cell in next(csv.reader([first], delimiter=delimiter))]
    marker, counter, delta = (_find(header, names) for names in (TRIGGER_COLUMNS, COUNTER_COLUMNS, DELTA_COLUMNS))
    if marker is None:
        raise TriggerAnalysisError('NO_TRIGGER_COLUMN', 'The file has no marker column (e.g. TRIG).', columns=header[:40])

    triggers, previous, samples, first_count = [], '', 0, None
    gap_sum, gaps = 0.0, 0
    for row in csv.reader(handle, delimiter=delimiter):
        if len(row) <= marker:
            continue
        index, count, gap = samples, _number(row, counter, delimiter), _number(row, delta, delimiter)
        samples += 1
        if count is not None:
            first_count = count if first_count is None else first_count
            index = round(count - first_count)
        if gap is not None and gap > 0 and samples > 1:
            gap_sum, gaps = gap_sum + gap, gaps + 1
        value = mark_value(row[marker])
        if value and value != previous:
            triggers.append((index, value))
        previous = value
    return {
        'triggers': triggers,
        'samples': samples,
        'columns': header,
        'trigger_column': header[marker],
        'estimated_rate': round(1000.0 / (gap_sum / gaps), 1) if gaps else None,
    }


def _find(header, names):
    return next((index for index, name in enumerate(header) if name.lower() in names), None)


def _number(row, column, delimiter):
    if column is None or column >= len(row):
        return None
    text = row[column].strip()
    try:
        number = float(text.replace(',', '.') if delimiter == ';' else text)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _laptop_seconds(event):
    raw = (event.engine_wall_ns or '').strip()
    if raw.isdigit():
        return int(raw) / 1e9
    return event.client_time.timestamp()


def session_log_triggers(session):
    events = (TriggerEvent.objects
              .filter(run__session=session, kind=TriggerEvent.Kind.TRIGGER)
              .select_related('run').order_by('client_time', 'run_id', 'sequence'))
    return [
        {
            't': _laptop_seconds(e), 'value': normalize_value(e.trigger_value), 'status': e.status or '',
            'run_id': e.run_id, 'playlist': e.run.playlist_name, 'sequence': e.sequence, 'message': e.message,
        }
        for e in events
    ]


def _record_triggers(recording, required):
    from eeg_api.services.signal_files import file_triggers
    from eeg_api.services.xdf import XdfError
    try:
        parsed = file_triggers(recording)
    except (XdfError, OSError) as exc:
        if not required:
            return None
        raise TriggerAnalysisError('NO_FILE', f'The file cannot be read: {exc}')
    if parsed is None and required:
        raise TriggerAnalysisError('NO_TRIGGER_COLUMN', 'The file has no marker column (e.g. TRIG).', columns=[])
    return parsed


def analyze_recording(recording, sampling_rate=None, tolerance_ms=None):
    if not recording.file or not recording.file.name:
        raise TriggerAnalysisError('NO_FILE', 'This recording has no file.')
    try:
        raw = recording.file.open('rb')
    except (FileNotFoundError, OSError, ValueError):
        raise TriggerAnalysisError('NO_FILE', 'The file of this recording was not found.')
    records = recording.file.name.lower().endswith(('.bdf', '.edf'))
    try:
        parsed = _record_triggers(recording, required=records)
        if parsed is None:
            with io.TextIOWrapper(raw, encoding='utf-8-sig', errors='replace', newline='') as handle:
                parsed = read_file_triggers(handle)
    finally:
        try:
            raw.close()
        except Exception:
            pass

    known = parsed['estimated_rate'] or DEFAULT_SAMPLING_RATE
    rate = known if records or not sampling_rate else float(sampling_rate)
    if not 1 <= rate <= 100_000:
        raise TriggerAnalysisError('BAD_RATE', 'Sampling rate must be between 1 and 100000 Hz.')
    tolerance = float(tolerance_ms) if tolerance_ms else DEFAULT_TOLERANCE_MS
    if not 1 <= tolerance <= 5000:
        raise TriggerAnalysisError('BAD_TOLERANCE', 'Tolerance must be between 1 and 5000 ms.')

    log = session_log_triggers(recording.session)
    rows, summary = align(parsed['triggers'], log, rate, tolerance)
    summary.update({
        'recording_id': recording.id,
        'file': recording.file.name.rsplit('/', 1)[-1],
        'samples': parsed['samples'],
        'duration_s': round(parsed['samples'] / rate, 1),
        'trigger_column': parsed['trigger_column'],
        'sampling_rate': rate,
        'estimated_rate': parsed['estimated_rate'],
        'runs': sorted({e['run_id'] for e in log}),
    })
    return {'summary': summary, 'rows': rows}


def rows_csv(rows, delimiter=';'):
    return csv_text(RESULT_COLUMNS, ([row.get(c) for c in RESULT_COLUMNS] for row in rows), delimiter)
