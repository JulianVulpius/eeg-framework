from __future__ import annotations

import json
import re
import struct

from eeg_api.models import BiosignalStream, Recording, Session
from eeg_api.server_messages import translate
from eeg_api.services.coded_error import CodedError
from eeg_api.services.signals.biosignal import session_markers, stream_window
from eeg_api.services.signals.channel_names import is_extra_channel
from eeg_api.services.signals.eeg_bands import BandPowerError, read_channels
from eeg_api.services.signals.lsl_import import current_metadata, lsl_events
from eeg_api.services.signals.signal_files import has_signal, signal_path
from eeg_api.services.signals.signal_markers import marker_stream, placed_markers
from eeg_api.services.signals.xdf import MAX_MARKERS, XdfError, common_time
from eeg_api.services.signals.xdf_samples import missing_samples, np

SIGNALS = ('eeg', 'pulse', 'any')
MAX_RECORDINGS = 500
MAX_SAMPLES = 6_000_000
MAX_VALUES = 40_000_000
MAX_MARKER_NAMES = 200
MAX_CHANNEL_NAMES = 200
PULSE_TYPES = {'hr', 'ppg', 'ecg', 'bpm', 'pulse'}
_KEY = re.compile(r'^(x)(\d{1,18})-(\d{1,10})$|^(b)(\d{1,18})$')
_MESSAGE = re.compile(r'^(?:\[[^\]]*\]\s*)?(?:Start:\s*)?(.*?)\s*$', re.S)


class RecordingDataError(CodedError):
    pass


def signal_of(stream_type):
    kind = str(stream_type or '').strip().casefold()
    if kind == 'eeg':
        return 'eeg'
    if 'heart' in kind or kind in PULSE_TYPES:
        return 'pulse'
    return 'other'


def marker_name(value, message):
    match = _MESSAGE.match(str(message or ''))
    name = (match.group(1) if match else '').strip()
    return (name or str(value if value is not None else '')).strip()[:150]


def _stream_signal(stream):
    kind = signal_of(stream.modality.identifier)
    return signal_of(stream.modality.name) if kind == 'other' else kind


def _stream_channel(stream):
    return 'heart_rate' if _stream_signal(stream) == 'pulse' else stream.modality.identifier


def _wanted(signal, stream_signal):
    return signal == 'any' or signal == stream_signal


def _labels(stream, picked):
    given = stream.get('channels') or []
    names, seen = [], set()
    for index in picked:
        name = str(given[index]).strip() if index < len(given) and str(given[index]).strip() else f'ch{index + 1}'
        base, number = name, 2
        while name in seen:
            name = f'{base} {number}'
            number += 1
        seen.add(name)
        names.append(name)
    return names


def _picked(stream):
    every = list(range(int(stream.get('channel_count') or 0)))
    if signal_of(stream.get('type')) != 'eeg':
        return every
    names = stream.get('channels') or []
    return [i for i in every if not (i < len(names) and is_extra_channel(names[i]))] or every


def _xdf_streams(recording):
    meta = current_metadata(recording)
    return meta, [stream for stream in meta.get('streams') or []
                  if stream.get('channel_format') != 'string' and stream.get('id') is not None]


def _xdf_markers(meta, events):
    return [{'time': marker['rel'], 'value': '' if marker.get('value') is None else str(marker['value']),
             'label': marker_name(marker.get('value'), marker.get('label'))}
            for marker in placed_markers(marker_stream(meta, None), events)]


def _db_markers(stream):
    first, last = stream_window(stream)
    origin = stream.started_at
    return [{'time': round((marker['client_time'] - origin).total_seconds(), 4), 'value': str(marker['trigger_value'] or ''),
             'label': marker_name(marker['trigger_value'], marker['message'])}
            for marker in session_markers(stream.session, first, last)]


def _entry(session, **values):
    return {'session_id': session.id, 'subject': session.subject.identifier, 'group': session.phase.event_group.name,
            'phase_order': session.phase.order, 'phase': session.phase.page_group.name, **values}


class _RecordingList:

    def __init__(self, signal):
        self.signal = signal if signal in SIGNALS else 'any'
        self.entries = []
        self.marker_names = {}
        self.warnings = []
        self.truncated = False

    def add(self, session):
        found = self._from_files(session)
        found += self._from_database(session, already={entry['signal'] for entry in found})
        free = MAX_RECORDINGS - len(self.entries)
        self.entries += found[:free]
        self.truncated = len(found) > free

    def result(self):
        channels = dict.fromkeys(name for entry in self.entries for name in entry['channels'])
        return {'recordings': self.entries, 'markers': list(self.marker_names), 'channels': list(channels)[:MAX_CHANNEL_NAMES],
                'warnings': self.warnings[:20], 'truncated': self.truncated, 'max': MAX_RECORDINGS}

    def _from_files(self, session):
        entries = []
        for recording in session.recordings.all():
            if not has_signal(recording):
                continue
            meta, streams = _xdf_streams(recording)
            if meta.get('error'):
                self._warn(session, meta['error'])
                continue
            wanted = [stream for stream in streams if _wanted(self.signal, signal_of(stream.get('type')))]
            if wanted:
                self._remember(_xdf_markers(meta, lsl_events(session.id)))
                if (marker_stream(meta, None) or {}).get('markers_truncated'):
                    self._warn(session, f'only the first {MAX_MARKERS} markers of the file are used')
                entries += [_file_entry(session, recording, stream) for stream in wanted]
        return entries

    def _from_database(self, session, already):
        entries = []
        for stream in session.biosignal_streams.all():
            signal = _stream_signal(stream)
            count = stream.samples.count() if _wanted(self.signal, signal) and signal not in already else 0
            if count:
                self._remember(_db_markers(stream))
                entries.append(_database_entry(session, stream, signal, count))
        return entries

    def _remember(self, markers):
        for marker in markers:
            for name in (marker['label'], marker['value']):
                if name and len(self.marker_names) < MAX_MARKER_NAMES:
                    self.marker_names.setdefault(name, True)

    def _warn(self, session, text):
        self.warnings.append(f'{session.subject.identifier}: {translate(text)}')


def _file_entry(session, recording, stream):
    return _entry(session, key=f"x{recording.id}-{int(stream['id'])}", file=recording.file.name.rsplit('/', 1)[-1],
                  signal=signal_of(stream.get('type')), type=stream.get('type') or '',
                  channels=_labels(stream, _picked(stream)), srate=float(stream.get('nominal_srate') or 0.0),
                  samples=int(stream.get('sample_count') or 0), duration_s=stream.get('duration_s'))


def _database_entry(session, stream, signal, count):
    first, last = stream_window(stream)
    return _entry(session, key=f'b{stream.id}', file=stream.source or stream.modality.name, signal=signal,
                  type=stream.modality.identifier, channels=[_stream_channel(stream)], srate=0.0, samples=count,
                  duration_s=round((last - first).total_seconds(), 3))


def list_recordings(sessions, signal='any'):
    found = _RecordingList(signal)
    for session in sessions:
        found.add(session)
        if found.truncated:
            break
    return found.result()


def _load_xdf(recording_id, stream_id, sessions):
    recording = Recording.objects.filter(pk=recording_id, session__in=sessions).select_related('session').first()
    if recording is None or not has_signal(recording):
        raise RecordingDataError('NOT_FOUND', 'This recording does not exist (any more).')
    meta, streams = _xdf_streams(recording)
    stream = next((entry for entry in streams if int(entry['id']) == stream_id), None)
    if stream is None:
        raise RecordingDataError('NOT_FOUND', 'This signal is not in the recording (any more).')
    picked = _picked(stream)
    if int(stream.get('sample_count') or 0) * max(1, len(picked)) > MAX_VALUES:
        raise RecordingDataError('TOO_LONG', f'The recording is too long (more than {MAX_VALUES} values).')
    report = {}
    try:
        times, values = read_channels(signal_path(recording), stream, picked, max_samples=MAX_SAMPLES, report=report)
    except (BandPowerError, XdfError, OSError, ValueError) as exc:
        raise RecordingDataError('UNREADABLE', str(exc))
    missing = missing_samples(stream, report)
    if missing:
        raise RecordingDataError('UNREADABLE', f'The file is damaged: {missing} values cannot be read.')
    origin = meta.get('start_timestamp')
    if origin is None:
        origin = common_time(stream, float(times[0])) if len(times) else 0.0
    times = common_time(stream, times) - origin
    if len(times) > 1 and bool(np.any(np.diff(times) < 0)):
        order = np.argsort(times, kind='stable')
        times, values = times[order], values[order]
    signal = signal_of(stream.get('type'))
    srate = float(stream.get('nominal_srate') or 0.0)
    return ({'signal': signal, 'type': stream.get('type') or '', 'srate': srate, 'unit': 'µV' if signal == 'eeg' else '',
             'channels': _labels(stream, picked), 'markers': _xdf_markers(meta, lsl_events(recording.session_id))},
            times, values)


def _load_stream(stream_id, sessions):
    stream = BiosignalStream.objects.filter(pk=stream_id, session__in=sessions).select_related('modality', 'session').first()
    if stream is None:
        raise RecordingDataError('NOT_FOUND', 'This recording does not exist (any more).')
    if stream.samples.count() > MAX_SAMPLES:
        raise RecordingDataError('TOO_LONG', f'The recording is too long (more than {MAX_SAMPLES} values).')
    rows = stream.samples.order_by('timestamp', 'id').values_list('timestamp', 'value')
    pairs = [((moment - stream.started_at).total_seconds(), value) for moment, value in rows]
    times = np.array([t for t, _ in pairs], dtype=np.float64)
    values = np.array([v for _, v in pairs], dtype=np.float32).reshape(-1, 1)
    return ({'signal': _stream_signal(stream), 'type': stream.modality.identifier, 'srate': 0.0, 'unit': stream.unit,
             'channels': [_stream_channel(stream)], 'markers': _db_markers(stream)}, times, values)


def load_recording(key, sessions=None):
    match = _KEY.match(str(key or ''))
    if not match:
        raise RecordingDataError('NOT_FOUND', 'Unknown recording.')
    if np is None:
        raise RecordingDataError('NUMPY_MISSING', 'numpy is not installed.')
    sessions = Session.objects.all() if sessions is None else sessions
    if match.group(1):
        return _load_xdf(int(match.group(2)), int(match.group(3)), sessions)
    return _load_stream(int(match.group(5)), sessions)


def pack_recording(header, times, values):
    head = json.dumps({**header, 'samples': int(len(times))}, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    head += b' ' * (-(len(head) + 4) % 8)
    return b''.join((struct.pack('<I', len(head)), head, np.asarray(times, dtype='<f8').tobytes(),
                     np.ascontiguousarray(np.asarray(values, dtype='<f4').T).tobytes()))
