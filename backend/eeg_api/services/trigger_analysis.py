import bisect
import csv
import io
import math
from collections import Counter, defaultdict
from datetime import datetime, timezone as dt_timezone

from django.utils import timezone

from eeg_api.models import TriggerEvent

TRIGGER_COLUMNS = ('trig', 'trigger', 'triggers', 'marker', 'markers', 'event', 'events')
COUNTER_COLUMNS = ('cnt', 'counter', 'sample', 'samples', 'sample_index')
DELTA_COLUMNS = ('dt',)
DEFAULT_SAMPLING_RATE = 250.0
DEFAULT_TOLERANCE_MS = 100.0
COARSE_WINDOW_S = 0.5
VOTE_BIN_S = 0.05
NOT_SENT = {'not_sent', 'udp_failed'}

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


def _sniff_delimiter(header_line):
    counts = {d: header_line.count(d) for d in (',', ';', '\t')}
    return max(counts, key=counts.get) if max(counts.values()) else ','


def _find(header, names):
    for i, name in enumerate(header):
        if name.lower() in names:
            return i
    return None


def read_file_triggers(handle):
    first = handle.readline()
    if not first:
        raise TriggerAnalysisError('EMPTY_FILE', 'The file is empty.')
    delimiter = _sniff_delimiter(first)
    header = [c.strip().strip('"') for c in next(csv.reader([first], delimiter=delimiter))]
    trig = _find(header, TRIGGER_COLUMNS)
    if trig is None:
        raise TriggerAnalysisError('NO_TRIGGER_COLUMN', 'The file has no marker column (e.g. TRIG).',
                                   columns=header[:40])
    counter = _find(header, COUNTER_COLUMNS)
    delta = _find(header, DELTA_COLUMNS)
    decimal_comma = delimiter == ';'

    def number(text):
        text = text.strip()
        if decimal_comma:
            text = text.replace(',', '.')
        return float(text)

    triggers, previous, rows = [], 0.0, 0
    first_count = None
    delta_sum, delta_n = 0.0, 0
    for row in csv.reader(handle, delimiter=delimiter):
        if len(row) <= trig:
            continue
        index = rows
        rows += 1
        if counter is not None and len(row) > counter:
            try:
                count = number(row[counter])
                if first_count is None:
                    first_count = count
                index = int(round(count - first_count))
            except ValueError:
                pass
        if delta is not None and len(row) > delta and rows > 1:
            try:
                d = number(row[delta])
                if d > 0:
                    delta_sum += d
                    delta_n += 1
            except ValueError:
                pass
        try:
            value = number(row[trig])
        except ValueError:
            value = 0.0
        if not math.isfinite(value) or value == 0:
            previous = 0.0
            continue
        if value != previous:
            triggers.append((index, normalize_value(value)))
        previous = value

    return {
        'triggers': triggers,
        'samples': rows,
        'columns': header,
        'trigger_column': header[trig],
        'estimated_rate': round(1000.0 / (delta_sum / delta_n), 1) if delta_n else None,
    }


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


def _match(log, by_value, predict, tolerance):
    used = defaultdict(set)
    pairs = {}
    for i, entry in enumerate(log):
        times = by_value.get(entry['value'])
        if not times:
            continue
        p = predict(entry['t'])
        pos = bisect.bisect_left(times, p)
        best, best_d = None, None
        for j in (pos - 2, pos - 1, pos, pos + 1, pos + 2):
            if 0 <= j < len(times) and j not in used[entry['value']]:
                d = abs(times[j] - p)
                if d <= tolerance and (best_d is None or d < best_d):
                    best, best_d = j, d
        if best is not None:
            used[entry['value']].add(best)
            pairs[i] = (entry['value'], best)
    return pairs


def _fit(points):
    n = len(points)
    mx = sum(x for x, _ in points) / n
    my = sum(y for _, y in points) / n
    sxx = sum((x - mx) ** 2 for x, _ in points)
    if sxx == 0:
        return my - mx, 1.0
    b = sum((x - mx) * (y - my) for x, y in points) / sxx
    return my - b * mx, b


def align(file_triggers, log, rate, tolerance_ms=DEFAULT_TOLERANCE_MS):
    tolerance = tolerance_ms / 1000.0
    file_times = [(sample / rate, value, sample) for sample, value in file_triggers]
    by_value = defaultdict(list)
    for t, value, _sample in file_times:
        by_value[value].append(t)
    sent = [e for e in log if e['status'] not in NOT_SENT]
    x0 = sent[0]['t'] if sent else (log[0]['t'] if log else 0.0)

    votes, diffs = Counter(), defaultdict(list)
    for e in sent:
        for ft in by_value.get(e['value'], ()):
            d = ft - (e['t'] - x0)
            b = round(d / VOTE_BIN_S)
            votes[b] += 1
            diffs[b].append(d)
    a, slope = None, 1.0
    if votes:
        best = max(votes, key=lambda b: (votes[b - 1] + votes[b] + votes[b + 1], votes[b]))
        near = sorted(diffs[best - 1] + diffs[best] + diffs[best + 1])
        a = near[len(near) // 2]
        coarse = _match(sent, by_value, lambda t: a + (t - x0), COARSE_WINDOW_S)
        if len(coarse) >= 3:
            points = [(sent[i]['t'] - x0, by_value[v][j]) for i, (v, j) in coarse.items()]
            a, slope = _fit(points)
            if not 0.99 < slope < 1.01:
                slope = 1.0
                a = sorted(y - x for x, y in points)[len(points) // 2]

    predict = (lambda t: a + slope * (t - x0)) if a is not None else None
    pairs = _match(log, by_value, predict, tolerance) if predict else {}

    rows, matched_file = [], set()
    deviations = []
    for i, e in enumerate(log):
        base = {
            'trigger_value': e['value'], 'laptop_time': _iso(e['t']), 'run_id': e['run_id'],
            'playlist': e['playlist'], 'sequence': e['sequence'], 'message': e['message'], 'log_status': e['status'],
        }
        expected = predict(e['t']) if predict else None
        if i in pairs:
            value, j = pairs[i]
            ft = by_value[value][j]
            matched_file.add((value, j))
            deviation = round((ft - expected) * 1000, 1)
            deviations.append(deviation)
            rows.append({**base, 'result': 'ok', 'file_time_s': round(ft, 3),
                         'file_sample': int(round(ft * rate)), 'deviation_ms': deviation})
        else:
            rows.append({**base, 'result': 'not_sent' if e['status'] in NOT_SENT else 'missing',
                         'file_time_s': round(expected, 3) if expected is not None else None,
                         'file_sample': None, 'deviation_ms': None})
    index_in_value = defaultdict(int)
    for t, value, sample in file_times:
        j = index_in_value[value]
        index_in_value[value] += 1
        if (value, j) not in matched_file:
            rows.append({'result': 'extra', 'trigger_value': value, 'file_time_s': round(t, 3), 'file_sample': sample,
                         'laptop_time': _iso(x0 + (t - a) / slope) if a is not None else '',
                         'deviation_ms': None, 'run_id': None, 'playlist': '', 'sequence': None,
                         'message': '', 'log_status': ''})
    rows.sort(key=lambda r: (r['file_time_s'] is None, r['file_time_s'] if r['file_time_s'] is not None else 0))

    counts = Counter(r['result'] for r in rows)
    abs_dev = [abs(d) for d in deviations]
    summary = {
        'file_triggers': len(file_times),
        'log_triggers': len(log),
        'log_sent': len(sent),
        'matched': counts['ok'],
        'missing': counts['missing'],
        'not_sent': counts['not_sent'],
        'extra': counts['extra'],
        'aligned': a is not None,
        'file_start': _iso(x0 - a / slope) if a is not None else None,
        'drift_ppm': round((slope - 1) * 1e6, 1) if a is not None else None,
        'deviation_mean_ms': round(sum(abs_dev) / len(abs_dev), 1) if abs_dev else None,
        'deviation_max_ms': round(max(abs_dev), 1) if abs_dev else None,
        'sample_ms': round(1000 / rate, 2),
        'tolerance_ms': tolerance_ms,
    }
    return rows, summary


def _iso(seconds):
    moment = datetime.fromtimestamp(seconds, tz=dt_timezone.utc)
    return timezone.localtime(moment).isoformat(timespec='milliseconds')


def _record_triggers(recording):
    from eeg_api.services.signal_files import file_triggers
    from eeg_api.services.xdf import XdfError
    try:
        parsed = file_triggers(recording)
    except (XdfError, OSError) as exc:
        raise TriggerAnalysisError('NO_FILE', f'The file cannot be read: {exc}')
    if parsed is None:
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
        if records:
            parsed = _record_triggers(recording)
        else:
            with io.TextIOWrapper(raw, encoding='utf-8-sig', errors='replace', newline='') as handle:
                parsed = read_file_triggers(handle)
    finally:
        try:
            raw.close()
        except Exception:
            pass

    rate = parsed['estimated_rate'] if records else float(sampling_rate) if sampling_rate else DEFAULT_SAMPLING_RATE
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
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=delimiter)
    writer.writerow(RESULT_COLUMNS)
    for row in rows:
        writer.writerow(['' if row.get(c) is None else row.get(c) for c in RESULT_COLUMNS])
    return '﻿' + buffer.getvalue()
