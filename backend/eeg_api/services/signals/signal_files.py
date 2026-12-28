from __future__ import annotations

import hashlib
import logging
import os
import re
import struct
import tempfile
import time
from pathlib import Path

from django.conf import settings

from eeg_api.services.analysis.analysis_cache import MAX_AGE_DAYS
from eeg_api.services.analysis.trigger_analysis import DEFAULT_SAMPLING_RATE, normalize_value, session_log_triggers
from eeg_api.services.signals.marker_alignment import align
from eeg_api.services.signals.signal_records import convert_records, missing_records
from eeg_api.services.signals.signal_tables import NoSignalFile, column_names, convert_table
from eeg_api.services.signals.xdf import PARSER_VERSION, XdfError, read_xdf
from eeg_api.services.signals.xdf_samples import np

logger = logging.getLogger(__name__)

VERSION = 3
TABLES, RECORDS = ('.csv', '.tsv', '.txt'), ('.bdf', '.edf')
SUFFIXES = (*TABLES, *RECORDS)
MAX_CACHE_BYTES = 4 * 1024 ** 3
HEART = re.compile(r'\b(?:heart ?rate|hr|pulse?|bpm|ppg|ecg|ekg)\b', re.I)


def suffix(name):
    return os.path.splitext(str(name or ''))[1].lower()


def recording_path(recording):
    try:
        path = recording.file.path
    except (ValueError, NotImplementedError):
        return None
    return path if os.path.isfile(path) else None


def _folder():
    chosen = settings.ANALYSIS_CACHE_DIR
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


def heart_columns(path):
    if suffix(path) not in TABLES:
        return False
    with open(path, encoding='utf-8-sig', errors='replace', newline='') as handle:
        _delimiter, names = column_names(handle.readline())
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
        from eeg_api.services.signals.lsl_import import refresh_metadata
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
    names = {(row['file_sample'], row['trigger_value']): (row['message'], row['run_id']) for row in rows
             if row['result'] == 'ok' and row['message']}
    for marker, place in zip(stream['markers'], samples):
        if place in names:
            marker['label'], marker['run'] = names[place]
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
        missing, announced = missing_records(recording.file.path)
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
            'samples': signal['sample_count'], 'columns': signal.get('channels') or [],
            'trigger_column': markers.get('name') or '',
            'estimated_rate': rate}


def carry_labels(items, stream):
    names = {(marker.get('t'), str(marker.get('value'))): marker['label'] for marker in stream.get('markers', [])
             if marker.get('label')}
    for item in items:
        name = names.get((round(item['t'], 6), str(item.get('value'))))
        if name and not item.get('label'):
            item['label'] = name
