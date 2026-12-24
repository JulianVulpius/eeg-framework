from __future__ import annotations

import csv
import hashlib
import logging
import os
import re
import struct
import tempfile
import time
from datetime import date
from itertools import islice
from pathlib import Path

from django.conf import settings

from eeg_api.services.analysis_cache import MAX_AGE_DAYS
from eeg_api.services.channel_names import COUNTER_COLUMNS, DELTA_COLUMNS, SILENT_COLUMNS, STATUS_COLUMNS, TIME_COLUMNS
from eeg_api.services.eeg_bands import np
from eeg_api.services.trigger_analysis import (
    DEFAULT_SAMPLING_RATE, _sniff_delimiter, align, mark_value, normalize_value, session_log_triggers)
from eeg_api.services.xdf import PARSER_VERSION, XdfError, read_xdf
from eeg_api.services.xdf_data import MICROVOLTS
from eeg_api.services.xdf_writer import XdfWriter, _chunk, _varlen

logger = logging.getLogger(__name__)

VERSION = 3
TABLES, RECORDS = ('.csv', '.tsv', '.txt'), ('.bdf', '.edf')
SUFFIXES = (*TABLES, *RECORDS)
MAX_CACHE_BYTES = 4 * 1024 ** 3
BLOCK_ROWS = 20_000
CHUNK_SAMPLES = 5_000
ELECTRODE = re.compile(r'^(?:fp|af|fc|ft|cp|tp|po|f|c|t|p|o|i|n)(?:z|\d{1,2})h?(?:[-/ ].*)?$', re.I)
EEG_NAME = re.compile(r'^eeg(?:\b|[ _-]?\d)', re.I)
MOTION = re.compile(r'^(?:acc|gyr|mag)', re.I)
BODY = re.compile(r'^(ecg|ekg|emg|eog|ppg|hr|pulse|bpm)\b', re.I)
HEART = re.compile(r'\b(?:heart ?rate|hr|pulse?|bpm|ppg|ecg|ekg)\b', re.I)
PROBE_ROWS = 200
TIME_UNITS = ((0.05, 1.0), (50.0, 1e-3), (5e4, 1e-6), (float('inf'), 1e-9))
PIECE_S = 2.0


class NoSignalFile(XdfError):
    pass


def suffix(name):
    return os.path.splitext(str(name or ''))[1].lower()


def _signal_of(label):
    name = str(label).strip()
    if EEG_NAME.match(name) or ELECTRODE.match(name):
        return 'EEG'
    if MOTION.match(name):
        return 'Motion'
    body = BODY.match(name)
    return ('ECG' if body.group(1).lower() == 'ekg' else body.group(1).upper()) if body else 'Misc'


class _File(list):
    def __init__(self, handle):
        super().__init__()
        self.handle = handle

    def append(self, part):
        self.handle.write(part)


class SignalWriter(XdfWriter):
    def __init__(self, handle):
        super().__init__(recorded_at='')
        started, self.parts = self.parts, _File(handle)
        for part in started:
            self.parts.append(part)

    def run(self, stream_id, start, values):
        info = self.streams[stream_id]
        values = np.asarray(values, dtype='<f4')
        rest = np.dtype([('flag', 'u1'), ('values', '<f4', (values.shape[1],))])
        for at in range(0, len(values), CHUNK_SAMPLES):
            part = values[at:at + CHUNK_SAMPLES]
            stamp = start + at / info['srate']
            packed = np.zeros(len(part) - 1, dtype=rest)
            packed['values'] = part[1:]
            self.parts.append(_chunk(3, b''.join((
                struct.pack('<I', stream_id), _varlen(len(part)), b'\x08', struct.pack('<d', stamp), part[0].tobytes(),
                packed.tobytes()))))
            info['first'] = stamp if info['first'] is None else info['first']
            info['last'] = stamp + (len(part) - 1) / info['srate']
            info['n'] += len(part)


def _write_markers(writer, stream_id, name, markers):
    writer.stream(stream_id, name, 'Markers', ['marker'], 0.0, 'string', '')
    for at in range(0, len(markers), CHUNK_SAMPLES):
        part = markers[at:at + CHUNK_SAMPLES]
        writer.samples(stream_id, [[value] for _time, value in part], [moment for moment, _value in part])


def _edges(times, values, previous=0.0):
    values = np.nan_to_num(np.asarray(values, dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    before = np.concatenate(([previous], values[:-1])) if len(values) else values
    at = np.flatnonzero((values != 0) & (values != before))
    return [(float(times[i]), normalize_value(values[i])) for i in at], float(values[-1]) if len(values) else previous


def _cells(line, delimiter):
    return next(csv.reader([line], delimiter=delimiter)) if '"' in line else line.rstrip('\r\n').split(delimiter)


def _header(first):
    delimiter = _sniff_delimiter(first)
    return delimiter, [cell.strip() for cell in _cells(first, delimiter)]


def _marks(times, lines, delimiter, column, previous):
    found = []
    for moment, line in zip(times, lines):
        cells = _cells(line, delimiter)
        value = mark_value(cells[column]) if column < len(cells) else ''
        if value and value != previous and moment == moment:
            found.append((float(moment), value))
        previous = value
    return found, previous


def _with_numbers(lines, delimiter, columns):
    counts = dict.fromkeys(columns, 0)
    for line in lines[:PROBE_ROWS]:
        cells = _cells(line, delimiter)
        for column in list(counts):
            text = cells[column].strip() if column < len(cells) else ''
            if not text or text.casefold() in ('nan', 'null', 'n/a', 'na'):
                continue
            try:
                float(text.replace(',', '.'))
                counts[column] += 1
            except ValueError:
                del counts[column]
    return [column for column, amount in counts.items() if amount]


def _column(names, wanted):
    return next((index for index, name in enumerate(names) if name.split('(')[0].strip().lower() in wanted), None)


def _numbers(lines, delimiter, columns):
    if delimiter != ',':
        lines = [line.replace(',', '.') for line in lines]
    try:
        rows = np.loadtxt(lines, delimiter=delimiter, usecols=columns, ndmin=2, dtype=np.float64, comments=None, quotechar='"')
        if len(rows) == len(lines):
            return rows
    except (ValueError, IndexError):
        pass
    rows = np.full((len(lines), len(columns)), np.nan)
    for index, line in enumerate(lines):
        cells = _cells(line, delimiter)
        for position, column in enumerate(columns):
            try:
                rows[index, position] = float(cells[column])
            except (IndexError, ValueError):
                pass
    return rows


def _seconds(moments):
    steps = np.diff(moments)
    steps = steps[np.isfinite(steps) & (steps >= 0)]
    if not (steps > 0).any():
        return None
    typical = float(np.median(steps[steps > 0]))
    step = float(steps[steps <= 3 * typical].mean())
    unit = next(unit for limit, unit in TIME_UNITS if step < limit)
    return unit, 1.0 / (step * unit), typical * unit


def _tidy_rate(rate):
    whole = round(rate)
    return float(whole) if whole and abs(rate - whole) / whole < 0.01 else round(rate, 4)


def _counted(raw, last):
    steps = np.diff(raw, prepend=last)
    steps = np.where(np.isfinite(steps) & (steps >= 1) & (steps < 1e7), steps, 1.0)
    return np.cumsum(steps)


def _pieces(times, rate, longest_step, last):
    jumps = np.diff(times)
    edges = [0, *(np.flatnonzero((jumps > longest_step) | (jumps < 0)) + 1), len(times)]
    size = max(1, int(rate * PIECE_S))
    for begin, stop in zip(edges[:-1], edges[1:]):
        for start in range(begin, stop, size):
            end = min(start + size, stop)
            moment = float(np.mean(times[start:end] - np.arange(end - start) / rate))
            if last is not None:
                moment = max(moment, last + 0.5 / rate)
            last = moment + (end - start - 1) / rate
            yield start, end, moment, last


def convert_table(path, target):
    with open(path, encoding='utf-8-sig', errors='replace', newline='') as handle, open(target, 'wb') as output:
        first = handle.readline()
        delimiter, names = _header(first)
        lowered = [name.lower() for name in names]
        kinds = [None if name.split('(')[0].strip() in SILENT_COLUMNS or not name else _signal_of(name) for name in lowered]
        eeg = [index for index, kind in enumerate(kinds) if kind == 'EEG']
        if not eeg:
            raise NoSignalFile('no EEG columns')
        trigger, counter = _column(names, STATUS_COLUMNS), _column(names, COUNTER_COLUMNS)
        delta, moment = _column(names, DELTA_COLUMNS), _column(names, TIME_COLUMNS)
        extra = [index for index in (counter, delta, moment) if index is not None]
        columns = place = None
        others = []

        writer = SignalWriter(output)
        rate = unit = longest_step = None
        last_time, previous, markers = None, '', []
        last_count, origin, counted = None, None, 0.0
        while lines := [line for line in islice(handle, BLOCK_ROWS) if line.strip()]:
            if columns is None:
                rest = _with_numbers(lines, delimiter, [index for index, kind in enumerate(kinds) if kind not in (None, 'EEG')])
                others = [(kind, [index for index in rest if kinds[index] == kind])
                          for kind in dict.fromkeys(kinds[index] for index in rest)]
                columns = eeg + rest + extra
                place = {index: position for position, index in enumerate(columns)}
            rows = _numbers(lines, delimiter, columns)
            if rate is None:
                known = _seconds(rows[:, place[moment]]) if moment is not None else None
                if known:
                    unit, rate = known[0], _tidy_rate(known[1])
                    longest_step = 1.5 * max(known[2], 1 / rate)
                elif counter is not None or delta is not None:
                    rate = DEFAULT_SAMPLING_RATE
                    if delta is not None:
                        gaps = rows[:, place[delta]]
                        gaps = gaps[np.isfinite(gaps) & (gaps > 0)]
                        measured = 1000.0 / float(gaps.mean()) if len(gaps) else rate
                        rate = rate if abs(measured - rate) / rate < 0.1 else _tidy_rate(measured)
                else:
                    raise XdfError('the file does not say how many values there are per second')
                longest_step = longest_step or 1.5 / rate
                alive = [index for index in eeg if np.isfinite(rows[:, place[index]]).any()] or eeg
                shown = [place[index] for index in alive]
                writer.stream(1, 'EEG', 'EEG', [names[index] for index in alive], rate)
                for number, (kind, members) in enumerate(others, start=2):
                    writer.stream(number, kind, kind, [names[index] for index in members], rate)
            if unit is not None:
                times = rows[:, place[moment]] * unit
                if origin is None:
                    origin = float(times[np.isfinite(times)][0])
                times = times - origin
            else:
                if counter is not None:
                    raw = rows[:, place[counter]]
                    index = counted + _counted(raw, raw[0] - 1 if last_count is None else last_count)
                    last_count = raw[-1] if np.isfinite(raw[-1]) else None
                else:
                    index = counted + np.arange(1, len(rows) + 1)
                counted = float(index[-1])
                times = (index - 1) / rate
            if trigger is not None:
                found, previous = _marks(times, lines, delimiter, trigger, previous)
                markers += found
            good = (np.isfinite(rows[:, shown]).mean(axis=1) >= 0.5) & np.isfinite(times)
            rows, times = rows[good], times[good]
            if not len(rows):
                continue
            for start, end, moment_s, last_time in _pieces(times, rate, longest_step, last_time):
                writer.run(1, moment_s, rows[start:end][:, shown])
                for number, (_kind, members) in enumerate(others, start=2):
                    writer.run(number, moment_s, rows[start:end][:, [place[index] for index in members]])
        if rate is None or not writer.streams[1]['n']:
            raise XdfError('the file has no values')
        _finish(writer, names[trigger] if trigger is not None else '', markers)


def _finish(writer, name, markers):
    numeric = [stream_id for stream_id, info in writer.streams.items() if info['n']]
    if name:
        markers.sort(key=lambda marker: marker[0])
        _write_markers(writer, 99, name, markers)
        numeric.append(99)
    for stream_id in numeric:
        writer.footer(stream_id)


def _annotations(raw):
    found = []
    for entry in bytes(raw).split(b'\x00'):
        if b'\x14' not in entry:
            continue
        head, *texts = entry.split(b'\x14')
        try:
            onset = float(head.split(b'\x15')[0])
        except ValueError:
            continue
        found.append((onset, [text.decode('utf-8', 'replace').strip() for text in texts[:-1]]))
    return found


def _missing_records(path):
    with open(path, 'rb') as handle:
        fixed = handle.read(256).decode('latin-1')
        header_bytes, records, count = int(fixed[184:192]), int(fixed[236:244]), int(fixed[252:256])
        raw = handle.read(count * 256).decode('latin-1')
    width = 3 if fixed[:1] == '\xff' else 2
    amounts = [int(raw[count * 216 + index * 8:count * 216 + (index + 1) * 8]) for index in range(count)]
    there = (os.path.getsize(path) - header_bytes) // (sum(amounts) * width)
    return max(0, records - there), records


def convert_records(path, target):
    size = os.path.getsize(path)
    with open(path, 'rb') as handle, open(target, 'wb') as output:
        fixed = handle.read(256)
        try:
            text = fixed.decode('latin-1')
            header_bytes, records, seconds, count = int(text[184:192]), int(text[236:244]), float(text[244:252]), int(text[252:256])
            raw = handle.read(count * 256).decode('latin-1')
            if len(raw) != count * 256 or count < 1:
                raise ValueError
            fields, at = [], 0
            for width in (16, 80, 8, 8, 8, 8, 8, 80, 8, 32):
                fields.append([raw[at + index * width:at + (index + 1) * width].strip() for index in range(count)])
                at += count * width
            labels, _transducer, units, low, high, digital_low, digital_high, _filter, samples, _rest = fields
            samples = [int(value) for value in samples]
            scale = [(float(low[i]), float(high[i]), float(digital_low[i]), float(digital_high[i])) for i in range(count)]
        except ValueError:
            raise XdfError('the header of the file is damaged')
        width = 3 if fixed[:1] == b'\xff' else 2
        record_bytes = sum(samples) * width
        if record_bytes <= 0 or header_bytes < 256 * (count + 1):
            raise XdfError('the header of the file is damaged')
        there = (size - header_bytes) // record_bytes
        records = there if records < 0 else min(records, there)
        if records < 1:
            raise XdfError('the file has no values')
        starts = [sum(samples[:index]) * width for index in range(count)]
        notes = [index for index in range(count) if labels[index].lower().endswith('annotations')]
        status = [index for index in range(count) if labels[index].lower() in STATUS_COLUMNS]
        shown = [index for index in range(count) if index not in notes and labels[index].lower() not in SILENT_COLUMNS
                 and samples[index] and seconds > 0]
        kinds = {index: _signal_of(labels[index]) for index in shown}
        if 'EEG' not in kinds.values():
            kinds = {index: 'EEG' if kind == 'Misc' else kind for index, kind in kinds.items()}
        groups = {}
        for index in shown:
            groups.setdefault((kinds[index], samples[index]), []).append(index)
        if not groups:
            raise XdfError('the file has no values')

        writer = SignalWriter(output)
        streams = {}
        for number, ((kind, amount), members) in enumerate(sorted(groups.items(), key=lambda item: item[0][0] != 'EEG'), start=1):
            names = [re.sub(r'^eeg\s+(?=\D)', '', labels[index], flags=re.I) for index in members]
            writer.stream(number, kind, kind, names, amount / seconds)
            streams[number] = members

        def digital(block, index):
            part = block[:, starts[index]:starts[index] + samples[index] * width]
            if width == 2:
                return part.copy().view('<i2').astype(np.int32)
            part = part.reshape(len(block), samples[index], 3).astype(np.int32)
            value = part[:, :, 0] | part[:, :, 1] << 8 | part[:, :, 2] << 16
            return np.where(value >= 1 << 23, value - (1 << 24), value)

        def physical(values, index):
            bottom, top, digital_bottom, digital_top = scale[index]
            factor = (top - bottom) / (digital_top - digital_bottom) if digital_top != digital_bottom else 1.0
            unit = MICROVOLTS.get(units[index].lower(), 1.0) if kinds.get(index) == 'EEG' else 1.0
            return ((values - digital_bottom) * factor + bottom) * unit

        handle.seek(header_bytes)
        markers, previous, gapped = [], {index: 0.0 for index in status}, fixed[192:197].decode('latin-1')[3:5] == '+D'
        step = max(1, int(4_000_000 // record_bytes))
        origin = None
        for at in range(0, records, step):
            amount = min(step, records - at)
            block = np.frombuffer(handle.read(amount * record_bytes), dtype=np.uint8).reshape(amount, record_bytes)
            begins = (at + np.arange(amount)) * seconds
            for note in notes:
                for row in range(amount):
                    entries = _annotations(block[row, starts[note]:starts[note] + samples[note] * width])
                    if entries and note == notes[0]:
                        origin = entries[0][0] - begins[row] if origin is None else origin
                        if gapped:
                            begins[row] = entries[0][0] - origin
                    markers += [(onset - (origin or 0.0), text) for onset, texts in entries for text in texts if text]
            joined = np.flatnonzero(np.abs(np.diff(begins) - seconds) > 1e-6) + 1
            parts = [0, *joined, amount]
            for stream_id, members in streams.items():
                values = np.stack([physical(digital(block, index), index) for index in members], axis=-1)
                for start, end in zip(parts[:-1], parts[1:]):
                    writer.run(stream_id, float(begins[start]), values[start:end].reshape(-1, len(members)))
            for index in status:
                plain = scale[index][:2] == scale[index][2:]
                values = digital(block, index)
                values = values & 0xFFFF if width == 3 and plain else np.rint(physical(values, index))
                times = (begins[:, None] + np.arange(samples[index]) * seconds / samples[index]).reshape(-1)
                found, previous[index] = _edges(times, values.reshape(-1), previous[index])
                markers += found
        named = [labels[index] for index in status + notes]
        _finish(writer, named[0] if named else '', markers)


def _folder():
    chosen = getattr(settings, 'ANALYSIS_CACHE_DIR', None)
    return Path(chosen or os.path.join(tempfile.gettempdir(), 'eeg_framework_signals')) / 'signals'


def _remove(entry):
    try:
        entry.unlink(missing_ok=True)
    except OSError:
        logger.warning('The converted copy %s could not be removed.', entry)


def _prune(folder):
    entries, total, oldest = [], 0, time.time() - MAX_AGE_DAYS * 86400
    for entry in folder.glob('*'):
        try:
            entries.append((entry.stat().st_atime, entry.stat().st_size, entry))
        except OSError:
            continue
    for index, (used, size, entry) in enumerate(sorted(entries, key=lambda item: item[0], reverse=True)):
        if entry.suffix != '.xdf':
            if used < time.time() - 3600:
                _remove(entry)
            continue
        total += size
        if used < oldest or index and total > MAX_CACHE_BYTES:
            _remove(entry)


def _short(text):
    return hashlib.sha256(text.encode()).hexdigest()[:20]


def _copy_name(path):
    stat = os.stat(path)
    return f"{_short(os.path.abspath(path))}-{_short(f'{VERSION}|{stat.st_size}|{stat.st_mtime_ns}')}.xdf"


def forget(path):
    if suffix(path) not in SUFFIXES:
        return
    current = _copy_name(path) if os.path.isfile(path) else None
    for entry in _folder().glob(f'{_short(os.path.abspath(path))}-*.xdf'):
        if entry.name != current:
            _remove(entry)


def converted(path):
    if np is None:
        raise XdfError('numpy is not installed.')
    folder = _folder()
    target = folder / _copy_name(path)
    if target.is_file():
        os.utime(target, (time.time(), target.stat().st_mtime))
        return str(target)
    folder.mkdir(parents=True, exist_ok=True)
    handle, part = tempfile.mkstemp(suffix='.part', dir=folder)
    os.close(handle)
    try:
        (convert_records if suffix(path) in RECORDS else convert_table)(path, part)
        try:
            os.replace(part, target)
        except PermissionError:
            if not target.is_file():
                raise
    except (UnicodeError, ValueError, IndexError, struct.error) as exc:
        raise XdfError(f'the file cannot be read: {exc}')
    finally:
        if os.path.exists(part):
            os.unlink(part)
    _prune(folder)
    return str(target)


def record_day(path):
    try:
        with open(path, 'rb') as handle:
            fixed = handle.read(176).decode('latin-1')
        day, month, year = (int(part) for part in fixed[168:176].split('.'))
        return date(year + (1900 if year >= 85 else 2000), month, day).isoformat()
    except (OSError, ValueError):
        return ''


def heart_columns(path):
    if suffix(path) not in TABLES:
        return False
    with open(path, encoding='utf-8-sig', errors='replace', newline='') as handle:
        _delimiter, names = _header(handle.readline())
    return any(HEART.search(re.sub(r'[\W_]+', ' ', name)) for name in names)


def is_xdf(recording):
    return bool(recording.file) and suffix(recording.file.name) == '.xdf'


def may_have_signal(recording):
    return is_xdf(recording) or bool(recording.file) and suffix(recording.file.name) in SUFFIXES \
        and recording.recording_type != recording.RecordingType.GENERIC


def has_signal(recording):
    if is_xdf(recording):
        return True
    if not may_have_signal(recording):
        return False
    if not recording.metadata:
        from eeg_api.services.lsl_import import refresh_metadata
        refresh_metadata(recording)
    return bool((recording.metadata or {}).get('streams'))


def signal_path(recording):
    path = recording.file.path
    return path if is_xdf(recording) else converted(path)


def _name_markers(meta, session):
    stream = next((entry for entry in meta['streams'] if entry.get('channel_format') == 'string'), None)
    log = session_log_triggers(session)
    if stream is None or not stream.get('markers'):
        return {'marker_stream': stream.get('name') if stream else None, 'markers': 0, 'triggers_total': len(log), 'matched': 0}
    rate = next((entry['nominal_srate'] for entry in meta['streams'] if entry.get('nominal_srate')), DEFAULT_SAMPLING_RATE)
    samples = [(int(round(marker['rel'] * rate)), normalize_value(marker['value'])) for marker in stream['markers']]
    rows, summary = align(samples, log, rate)
    names = {(row['trigger_value'], row['file_sample']): row['message'] for row in rows
             if row['result'] == 'ok' and row['message']}
    for marker, (sample, value) in zip(stream['markers'], samples):
        if (value, sample) in names:
            marker['label'] = names[(value, sample)]
    return {'marker_stream': stream.get('name'), 'markers': stream.get('marker_count', 0), 'triggers_total': len(log),
            'matched': summary['matched'], 'max_deviation_ms': summary['deviation_max_ms'], 'names_unclear': summary['unclear'],
            'markers_truncated': bool(stream.get('markers_truncated'))}


def read_signal(recording):
    kind = suffix(recording.file.name)[1:]
    try:
        meta = read_xdf(converted(recording.file.path))
    except NoSignalFile:
        return {'format': kind}
    except (XdfError, OSError, ValueError) as exc:
        return {'format': 'xdf', 'source': kind, 'error': str(exc)}
    check = {'triggers_without_lsl_time': 0, 'max_deviation_ms': None, 'markers_truncated': False,
             **_name_markers(meta, recording.session)}
    if suffix(recording.file.name) in RECORDS:
        missing, announced = _missing_records(recording.file.path)
        if missing:
            meta['truncated'] = True
            meta['warnings'].append(f'the file ends early: {missing} of {announced} data blocks are missing '
                                    '(copy or recording interrupted?)')
    meta.update(source=kind, file_size=os.path.getsize(recording.file.path), recorded_at='',
                trigger_check={**check, 'checked_at': meta['parsed_at'], 'triggers_in_file_window': check['triggers_total']})
    return meta


def file_triggers(recording):
    meta = recording.metadata if isinstance(recording.metadata, dict) else {}
    if not meta.get('streams') or meta.get('parser', PARSER_VERSION) < PARSER_VERSION:
        meta = read_signal(recording)
    if not meta.get('streams'):
        raise XdfError(meta.get('error') or 'no streams')
    signal = next(entry for entry in meta['streams'] if entry.get('channel_format') != 'string')
    markers = next((entry for entry in meta['streams'] if entry.get('channel_format') == 'string'), None)
    if markers is None:
        return None
    rate = signal['nominal_srate']
    return {'triggers': [(int(round(marker['rel'] * rate)), normalize_value(marker['value'])) for marker in markers['markers']],
            'samples': signal['sample_count'], 'columns': signal.get('channels') or [], 'trigger_column': markers.get('name') or '',
            'estimated_rate': rate}


def carry_labels(items, stream):
    names = {(marker.get('t'), str(marker.get('value'))): marker['label'] for marker in stream.get('markers', []) if marker.get('label')}
    for item in items:
        name = names.get((round(item['t'], 6), str(item.get('value'))))
        if name and not item.get('label'):
            item['label'] = name
