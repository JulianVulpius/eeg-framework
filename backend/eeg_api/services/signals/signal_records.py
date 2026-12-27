import math
import os
import re
from collections import defaultdict
from datetime import date
from functools import cached_property

from eeg_api.services.analysis.trigger_analysis import normalize_value
from eeg_api.services.signals.channel_names import SILENT_COLUMNS, STATUS_COLUMNS
from eeg_api.services.signals.signal_writer import SignalWriter, signal_kind
from eeg_api.services.signals.xdf import XdfError
from eeg_api.services.signals.xdf_samples import MICROVOLTS, np

BLOCK_BYTES = 4_000_000
FIELD_WIDTHS = (16, 80, 8, 8, 8, 8, 8, 80, 8, 32)


def convert_records(path, target):
    with open(path, 'rb') as handle, open(target, 'wb') as output:
        header = _Header(handle, os.path.getsize(path))
        if header.records < 1:
            raise XdfError('the file has no values')
        conversion = _Conversion(header, SignalWriter(output))
        handle.seek(header.length)
        step = max(1, BLOCK_BYTES // header.record_bytes)
        for first in range(0, header.records, step):
            count = min(step, header.records - first)
            raw = handle.read(count * header.record_bytes)
            conversion.add(first, np.frombuffer(raw, dtype=np.uint8).reshape(count, header.record_bytes))
        conversion.finish()


def missing_records(path):
    with open(path, 'rb') as handle:
        header = _Header(handle, os.path.getsize(path))
    return max(0, header.announced - header.there), header.announced


def record_day(path):
    try:
        with open(path, 'rb') as handle:
            text = handle.read(176).decode('latin-1')
        day, month, year = (int(part) for part in text[168:176].split('.'))
        return date(year + (1900 if year >= 85 else 2000), month, day).isoformat()
    except (OSError, ValueError):
        return ''


class _Header:

    def __init__(self, handle, file_size):
        try:
            self._read(handle)
        except ValueError:
            raise XdfError('the header of the file is damaged')
        self.record_bytes = sum(channel.samples for channel in self.channels) * self.width
        if self.record_bytes <= 0 or self.length < 256 * (len(self.channels) + 1):
            raise XdfError('the header of the file is damaged')
        self.there = (file_size - self.length) // self.record_bytes
        self.records = self.there if self.announced < 0 else min(self.announced, self.there)

    def _read(self, handle):
        text = handle.read(256).decode('latin-1')
        self.width = 3 if text[:1] == '\xff' else 2
        self.has_gaps = text[192:197][3:5] == '+D'
        self.length, self.announced = int(text[184:192]), int(text[236:244])
        self.seconds, count = float(text[244:252]), int(text[252:256])
        text = handle.read(count * 256).decode('latin-1')
        if count < 1 or len(text) != count * 256:
            raise ValueError
        self.channels = []
        start = 0
        for fields in zip(*_field_columns(text, count)):
            channel = _Channel(fields, start, self.width)
            self.channels.append(channel)
            start += channel.samples * self.width


def _field_columns(text, count):
    at = 0
    for width in FIELD_WIDTHS:
        yield [text[at + index * width:at + (index + 1) * width].strip() for index in range(count)]
        at += count * width


class _Channel:

    def __init__(self, fields, start, width):
        self.label, _transducer, self.unit, low, high, digital_low, digital_high, _filter, samples, _reserved = fields
        self.low, self.high = float(low), float(high)
        self.digital_low, self.digital_high = float(digital_low), float(digital_high)
        self.samples = int(samples)
        self.start = start
        self.width = width
        self.kind = signal_kind(self.label)

    @property
    def is_note(self):
        return self.label.lower().endswith('annotations')

    @property
    def is_status(self):
        return self.label.lower() in STATUS_COLUMNS

    @property
    def is_signal(self):
        return bool(self.samples) and not self.is_note and self.label.lower() not in SILENT_COLUMNS

    @property
    def name(self):
        return re.sub(r'^eeg\s+(?=\D)', '', self.label, flags=re.I)

    @cached_property
    def factor(self):
        digital_range = self.digital_high - self.digital_low
        return (self.high - self.low) / digital_range if digital_range else 1.0

    def raw(self, block):
        return block[:, self.start:self.start + self.samples * self.width]

    def digital(self, block):
        raw = self.raw(block)
        if self.width == 2:
            return raw.copy().view('<i2').astype(np.int32)
        low, middle, high = np.moveaxis(raw.reshape(len(block), self.samples, 3).astype(np.int32), -1, 0)
        value = low | middle << 8 | high << 16
        return np.where(value >= 1 << 23, value - (1 << 24), value)

    def physical(self, block):
        return (self.digital(block) - self.digital_low) * self.factor + self.low

    def codes(self, block):
        unscaled = (self.low, self.high) == (self.digital_low, self.digital_high)
        if self.width == 3 and unscaled:
            return self.digital(block) & 0xFFFF
        return np.rint(self.physical(block))


class _Conversion:

    def __init__(self, header, writer):
        self.header = header
        self.writer = writer
        self.notes = [channel for channel in header.channels if channel.is_note]
        self.status = [channel for channel in header.channels if channel.is_status]
        self.streams = self._open_streams()
        self.last_code = dict.fromkeys(self.status, 0.0)
        self.origin = None
        self.markers = []

    def _open_streams(self):
        signals = [channel for channel in self.header.channels if channel.is_signal and 0 < self.header.seconds < math.inf]
        if not signals:
            raise XdfError('the file has no values')
        if all(channel.kind != 'EEG' for channel in signals):
            for channel in signals:
                channel.kind = 'EEG' if channel.kind == 'Misc' else channel.kind
        groups = defaultdict(list)
        for channel in signals:
            groups[(channel.kind, channel.samples)].append(channel)
        eeg_first = sorted(groups.items(), key=lambda group: group[0][0] != 'EEG')
        for stream_id, ((kind, samples), members) in enumerate(eeg_first, start=1):
            self.writer.stream(stream_id, kind, kind, [channel.name for channel in members], samples / self.header.seconds)
        return [members for _key, members in eeg_first]

    def add(self, first, block):
        begins = (first + np.arange(len(block))) * self.header.seconds
        for channel in self.notes:
            self._read_notes(channel, block, begins)
        self._write(block, begins)
        for channel in self.status:
            self._read_status(channel, block, begins)

    def finish(self):
        sources = [channel.label for channel in self.status + self.notes]
        self.writer.finish(sources[0] if sources else '', self.markers)

    def _read_notes(self, channel, block, begins):
        for row, raw in enumerate(channel.raw(block)):
            entries = _annotations(raw)
            if entries and channel is self.notes[0]:
                begin = entries[0][0]
                if self.origin is None:
                    self.origin = begin - begins[row]
                if self.header.has_gaps:
                    begins[row] = begin - self.origin
            self.markers += [(onset - (self.origin or 0.0), text) for onset, texts in entries for text in texts if text]

    def _write(self, block, begins):
        jumps = np.flatnonzero(np.abs(np.diff(begins) - self.header.seconds) > 1e-6) + 1
        edges = [0, *jumps, len(block)]
        for stream_id, members in enumerate(self.streams, start=1):
            values = np.stack([channel.physical(block) * _microvolts(channel) for channel in members], axis=-1)
            for start, end in zip(edges[:-1], edges[1:]):
                self.writer.run(stream_id, float(begins[start]), values[start:end].reshape(-1, len(members)))

    def _read_status(self, channel, block, begins):
        codes = np.nan_to_num(channel.codes(block).reshape(-1).astype(np.float64), nan=0.0, posinf=0.0, neginf=0.0)
        if not len(codes):
            return
        times = (begins[:, None] + np.arange(channel.samples) * self.header.seconds / channel.samples).reshape(-1)
        before = np.concatenate(([self.last_code[channel]], codes[:-1]))
        self.markers += [
            (float(times[at]), normalize_value(codes[at])) for at in np.flatnonzero((codes != 0) & (codes != before))
        ]
        self.last_code[channel] = float(codes[-1])


def _microvolts(channel):
    return MICROVOLTS.get(channel.unit.lower(), 1.0) if channel.kind == 'EEG' else 1.0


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
