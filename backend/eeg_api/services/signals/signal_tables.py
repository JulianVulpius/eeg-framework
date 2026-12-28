import csv
from itertools import islice

from eeg_api.services.analysis.trigger_analysis import DEFAULT_SAMPLING_RATE, mark_value, sniff_delimiter
from eeg_api.services.signals.channel_names import (
    COUNTER_COLUMNS, DELTA_COLUMNS, SILENT_COLUMNS, STATUS_COLUMNS, TIME_COLUMNS,
)
from eeg_api.services.signals.signal_writer import SignalWriter, signal_kind
from eeg_api.services.signals.xdf import XdfError
from eeg_api.services.signals.xdf_samples import np

BLOCK_ROWS = 20_000
PROBE_ROWS = 200
PIECE_S = 2.0
SHARE_INSIDE_BUNDLES = 0.01
EMPTY = ('nan', 'null', 'n/a', 'na')
TIME_UNITS = ((0.05, 1.0), (50.0, 1e-3), (5e4, 1e-6), (float('inf'), 1e-9))


class NoSignalFile(XdfError):
    pass


def convert_table(path, target):
    with open(path, encoding='utf-8-sig', errors='replace', newline='') as handle, open(target, 'wb') as output:
        conversion = _Conversion(_Columns(handle.readline()), SignalWriter(output))
        while lines := [line for line in islice(handle, BLOCK_ROWS) if line.strip()]:
            conversion.add(lines)
        conversion.finish()


def column_names(first_line):
    delimiter = sniff_delimiter(first_line)
    return delimiter, [cell.strip() for cell in _cells(first_line, delimiter)]


class _Columns:

    def __init__(self, first_line):
        self.delimiter, self.names = column_names(first_line)
        self.kinds = [None if not name or _plain(name) in SILENT_COLUMNS else signal_kind(name.lower()) for name in self.names]
        self.eeg = [index for index, kind in enumerate(self.kinds) if kind == 'EEG']
        if not self.eeg:
            raise NoSignalFile('no EEG columns')
        self.trigger = self._find(STATUS_COLUMNS)
        self.counter = self._find(COUNTER_COLUMNS)
        self.delta = self._find(DELTA_COLUMNS)
        self.time = self._find(TIME_COLUMNS)
        self.others = {}
        self.position = {}

    def _find(self, wanted):
        return next((index for index, name in enumerate(self.names) if _plain(name) in wanted), None)

    def choose(self, lines):
        candidates = [index for index, kind in enumerate(self.kinds) if kind not in (None, 'EEG')]
        for index in self._with_numbers(lines, candidates):
            self.others.setdefault(self.kinds[index], []).append(index)
        clocks = [index for index in (self.counter, self.delta, self.time) if index is not None]
        used = [*self.eeg, *sorted(index for members in self.others.values() for index in members), *clocks]
        self.position = {column: position for position, column in enumerate(used)}

    def _with_numbers(self, lines, candidates):
        numbers = dict.fromkeys(candidates, 0)
        for line in lines[:PROBE_ROWS]:
            cells = _cells(line, self.delimiter)
            for column in list(numbers):
                text = cells[column].strip() if column < len(cells) else ''
                if not text or text.casefold() in EMPTY:
                    continue
                if _is_number(text.replace(',', '.')):
                    numbers[column] += 1
                else:
                    del numbers[column]
        return [column for column, count in numbers.items() if count]

    def numbers(self, lines):
        if self.delimiter != ',':
            lines = [line.replace(',', '.') for line in lines]
        used = list(self.position)
        try:
            rows = np.loadtxt(lines, delimiter=self.delimiter, usecols=used, ndmin=2, dtype=np.float64, comments=None,
                              quotechar='"')
            if len(rows) == len(lines):
                return rows
        except (ValueError, IndexError):
            pass
        return self._numbers_one_by_one(lines, used)

    def _numbers_one_by_one(self, lines, used):
        rows = np.full((len(lines), len(used)), np.nan)
        for index, line in enumerate(lines):
            cells = _cells(line, self.delimiter)
            for position, column in enumerate(used):
                try:
                    rows[index, position] = float(cells[column])
                except (IndexError, ValueError):
                    pass
        return rows

    def of(self, rows, column):
        return rows[:, self.position[column]]

    def triggers(self, lines, times, previous):
        found = []
        for moment, line in zip(times, lines):
            cells = _cells(line, self.delimiter)
            value = mark_value(cells[self.trigger]) if self.trigger < len(cells) else ''
            if value and value != previous and moment == moment:
                found.append((float(moment), value))
            previous = value
        return found, previous


class _Clock:

    def __init__(self, columns, rows):
        self.columns = columns
        self.unit = self.origin = self.last_count = None
        self.counted = 0.0
        measured = _measured_steps(columns.of(rows, columns.time)) if columns.time is not None else None
        if measured:
            self.unit, rate, usual_step = measured
            self.rate = _tidy_rate(rate)
        elif columns.delta is not None:
            self.rate = _rate_of_gaps(columns.of(rows, columns.delta))
        elif columns.counter is not None:
            self.rate = DEFAULT_SAMPLING_RATE
        else:
            self.rate = 0.0
        if not self.rate:
            raise XdfError('the file does not say how many values there are per second')
        self.longest_step = 1.5 * max(usual_step, 1 / self.rate) if measured else 1.5 / self.rate

    def times(self, rows):
        if self.unit is not None:
            return self._from_time_column(rows)
        return (self._sample_numbers(rows) - 1) / self.rate

    def _from_time_column(self, rows):
        times = self.columns.of(rows, self.columns.time) * self.unit
        if self.origin is None:
            self.origin = float(times[np.isfinite(times)][0])
        return times - self.origin

    def _sample_numbers(self, rows):
        if self.columns.counter is None:
            numbers = self.counted + np.arange(1, len(rows) + 1)
        else:
            counter = self.columns.of(rows, self.columns.counter)
            before = counter[0] - 1 if self.last_count is None else self.last_count
            steps = np.diff(counter, prepend=before)
            numbers = self.counted + np.cumsum(np.where(np.isfinite(steps) & (steps >= 1) & (steps < 1e7), steps, 1.0))
            self.last_count = counter[-1] if np.isfinite(counter[-1]) else None
        self.counted = float(numbers[-1])
        return numbers


class _Conversion:

    def __init__(self, columns, writer):
        self.columns = columns
        self.writer = writer
        self.clock = None
        self.streams = []
        self.markers = []
        self.marker_value = ''
        self.last_time = None

    def add(self, lines):
        if self.clock is None:
            self.columns.choose(lines)
        rows = self.columns.numbers(lines)
        if self.clock is None:
            self.clock = _Clock(self.columns, rows)
            self._open_streams(rows)
        times = self.clock.times(rows)
        if self.columns.trigger is not None:
            found, self.marker_value = self.columns.triggers(lines, times, self.marker_value)
            self.markers += found
        _stream, eeg = self.streams[0]
        usable = (np.isfinite(rows[:, eeg]).mean(axis=1) >= 0.5) & np.isfinite(times)
        if usable.any():
            self._write(times[usable], rows[usable])

    def finish(self):
        if self.clock is None or not self.writer.streams[1]['n']:
            raise XdfError('the file has no values')
        trigger = self.columns.trigger
        self.writer.finish(self.columns.names[trigger] if trigger is not None else '', self.markers)

    def _open_streams(self, rows):
        connected = [column for column in self.columns.eeg if np.isfinite(self.columns.of(rows, column)).any()]
        members_of = {'EEG': connected or self.columns.eeg, **self.columns.others}
        for stream_id, (kind, members) in enumerate(members_of.items(), start=1):
            self.writer.stream(stream_id, kind, kind, [self.columns.names[column] for column in members], self.clock.rate)
            self.streams.append((stream_id, [self.columns.position[column] for column in members]))

    def _write(self, times, rows):
        for start, end, moment in self._pieces(times):
            for stream_id, positions in self.streams:
                self.writer.run(stream_id, moment, rows[start:end][:, positions])

    def _pieces(self, times):
        rate = self.clock.rate
        jumps = np.diff(times)
        edges = [0, *(np.flatnonzero((jumps > self.clock.longest_step) | (jumps < 0)) + 1), len(times)]
        size = max(1, int(rate * PIECE_S))
        for begin, stop in zip(edges[:-1], edges[1:]):
            for start in range(begin, stop, size):
                end = min(start + size, stop)
                moment = float(np.mean(times[start:end] - np.arange(end - start) / rate))
                if self.last_time is not None:
                    moment = max(moment, self.last_time + 0.5 / rate)
                self.last_time = moment + (end - start - 1) / rate
                yield start, end, moment


def _cells(line, delimiter):
    return next(csv.reader([line], delimiter=delimiter)) if '"' in line else line.rstrip('\r\n').split(delimiter)


def _plain(name):
    return name.lower().split('(')[0].strip()


def _is_number(text):
    try:
        float(text)
    except ValueError:
        return False
    return True


def _measured_steps(moments):
    steps = np.diff(moments)
    steps = steps[np.isfinite(steps)]
    forward = steps[steps > 0]
    if not len(forward):
        return None
    usual = _steps_without_pauses(steps, np.percentile(forward, 90))
    if usual.sum() < SHARE_INSIDE_BUNDLES * steps.sum():
        usual = _steps_without_pauses(steps, np.percentile(forward, 99))
    step = float(usual.mean())
    if step <= 0:
        return None
    unit = next(unit for limit, unit in TIME_UNITS if step < limit)
    return unit, 1.0 / (step * unit), float(np.median(forward)) * unit


def _steps_without_pauses(steps, longest_usual):
    return steps[np.abs(steps) <= 3 * longest_usual]


def _rate_of_gaps(gaps_ms):
    gaps_ms = gaps_ms[np.isfinite(gaps_ms) & (gaps_ms > 0)]
    if not len(gaps_ms):
        return DEFAULT_SAMPLING_RATE
    rate = 1000.0 / float(gaps_ms.mean())
    close_to_default = abs(rate - DEFAULT_SAMPLING_RATE) / DEFAULT_SAMPLING_RATE < 0.1
    return DEFAULT_SAMPLING_RATE if close_to_default else _tidy_rate(rate)


def _tidy_rate(rate):
    whole = round(rate)
    return float(whole) if whole and abs(rate - whole) / whole < 0.01 else round(rate, 4)
