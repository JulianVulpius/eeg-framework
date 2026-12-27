import re
import struct

from eeg_api.services.signals.xdf import SAMPLES, STAMPED
from eeg_api.services.signals.xdf_samples import np
from eeg_api.services.signals.xdf_writer import XdfWriter, chunk, length_field

CHUNK_SAMPLES = 5_000
MARKER_STREAM = 99
ELECTRODE = re.compile(r'^(?:fp|af|fc|ft|cp|tp|po|f|c|t|p|o|i|n)(?:z|\d{1,2})h?(?:[-/ ].*)?$', re.I)
EEG_NAME = re.compile(r'^eeg(?:\b|[ _-]?\d)', re.I)
MOTION = re.compile(r'^(?:acc|gyr|mag)', re.I)
BODY = re.compile(r'^(ecg|ekg|emg|eog|ppg|hr|pulse|bpm)\b', re.I)


def signal_kind(label):
    name = str(label).strip()
    if EEG_NAME.match(name) or ELECTRODE.match(name):
        return 'EEG'
    if MOTION.match(name):
        return 'Motion'
    body = BODY.match(name)
    if not body:
        return 'Misc'
    kind = body.group(1).upper()
    return 'ECG' if kind == 'EKG' else kind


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
        following = np.dtype([('flag', 'u1'), ('values', '<f4', (values.shape[1],))])
        for at in range(0, len(values), CHUNK_SAMPLES):
            part = values[at:at + CHUNK_SAMPLES]
            stamp = start + at / info['srate']
            packed = np.zeros(len(part) - 1, dtype=following)
            packed['values'] = part[1:]
            self.parts.append(chunk(SAMPLES, b''.join((
                struct.pack('<I', stream_id), length_field(len(part)), struct.pack('<Bd', STAMPED, stamp), part[0].tobytes(),
                packed.tobytes()))))
            info['first'] = stamp if info['first'] is None else info['first']
            info['last'] = stamp + (len(part) - 1) / info['srate']
            info['n'] += len(part)

    def finish(self, marker_name, markers):
        filled = [stream_id for stream_id, info in self.streams.items() if info['n']]
        if marker_name:
            self._markers(marker_name, sorted(markers, key=lambda marker: marker[0]))
            filled.append(MARKER_STREAM)
        for stream_id in filled:
            self.footer(stream_id)

    def _markers(self, name, markers):
        self.stream(MARKER_STREAM, name, 'Markers', ['marker'], 0.0, 'string', '')
        for at in range(0, len(markers), CHUNK_SAMPLES):
            part = markers[at:at + CHUNK_SAMPLES]
            self.samples(MARKER_STREAM, [[value] for _time, value in part], [moment for moment, _value in part])
