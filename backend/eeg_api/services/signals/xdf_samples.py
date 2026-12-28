from __future__ import annotations

import struct

from eeg_api.services.signals.xdf import FOLLOWS, STAMPED, XdfError, sample_places, varlen

try:
    import numpy as np
except ImportError:                    # pragma: no cover
    np = None

NUMPY_MISSING = ("numpy is not installed "
                 "(folder backend: venv\\Scripts\\python.exe -m pip install -r requirements.txt)")
FORMAT_CODES = {"float32": "f", "double64": "d", "int8": "b", "int16": "h", "int32": "i", "int64": "q"}
NUMPY_DTYPES = {"f": "<f4", "d": "<f8", "b": "i1", "h": "<i2", "i": "<i4", "q": "<i8"}
LONGEST_HOLD_S = 3.0
SHORTEST_HOLD_S = 1e-9
MICROVOLTS = {"uv": 1.0, "µv": 1.0, "μv": 1.0, "microvolt": 1.0, "microvolts": 1.0, "mv": 1e3, "millivolt": 1e3,
              "millivolts": 1e3, "v": 1e6, "volt": 1e6, "volts": 1e6, "nv": 1e-3, "nanovolt": 1e-3, "nanovolts": 1e-3}


def need_numpy() -> None:
    if np is None:
        raise XdfError(NUMPY_MISSING)


def microvolt_factors(stream):
    units = stream.get("units") or []
    if str(stream.get("type") or "").upper() != "EEG" or not units:
        return None
    count = int(stream["channel_count"])
    factors = [MICROVOLTS.get(str(units[i]).strip().lower(), 1.0) if i < len(units) else 1.0 for i in range(count)]
    return np.array(factors) if any(factor != 1.0 for factor in factors) else None


def _uniform_chunk(content, pos, count, dtype, n_channels):
    plain = np.dtype([("flag", "u1"), ("v", dtype, (n_channels,))])
    stamped = np.dtype([("flag", "u1"), ("t", "<f8"), ("v", dtype, (n_channels,))])
    size = len(content) - pos
    if size == count * stamped.itemsize:
        rows = np.frombuffer(content, stamped, count, pos)
        return (rows["t"], rows["v"]) if (rows["flag"] == STAMPED).all() else None
    if size == count * plain.itemsize:
        rows = np.frombuffer(content, plain, count, pos)
        return (None, rows["v"]) if (rows["flag"] == FOLLOWS).all() else None
    if size == stamped.itemsize + (count - 1) * plain.itemsize and content[pos] == STAMPED:
        head = np.frombuffer(content, stamped, 1, pos)
        rows = np.frombuffer(content, plain, count - 1, pos + stamped.itemsize)
        return (float(head["t"][0]), np.concatenate((head["v"], rows["v"]))) if (rows["flag"] == FOLLOWS).all() else None
    return None


def _mixed_chunk(content, pos, count, value_size, step, last, first):
    times, raw = [], bytearray()
    for _ in range(count):
        if pos >= len(content):
            return times, raw, True
        flag = content[pos]
        pos += 1
        if flag == STAMPED:
            if pos + 8 > len(content):
                return times, raw, True
            last = struct.unpack_from("<d", content, pos)[0]
            pos += 8
        elif flag == FOLLOWS:
            last = (last + step) if last is not None else first
        else:
            raise XdfError(f"invalid timestamp field ({flag})")
        if pos + value_size > len(content):
            return times, raw, True
        raw += content[pos:pos + value_size]
        times.append(last)
        pos += value_size
    return times, raw, False


def sample_blocks(path, stream, picked=None, report=None):
    need_numpy()
    code = FORMAT_CODES.get(stream.get("channel_format"))
    if code is None:
        raise XdfError(f"unknown channel format {stream.get('channel_format')}")
    chunk_reader = _ChunkReader(stream, np.dtype(NUMPY_DTYPES[code]))
    factors = microvolt_factors(stream)
    report = {} if report is None else report
    report.update(read=0, damaged=False)
    with open(path, "rb") as handle:
        for start, length in sample_places(path, int(stream["id"])):
            handle.seek(start)
            times, values = chunk_reader.read(handle.read(length))
            if len(times):
                report["read"] += len(times)
                if factors is not None:
                    values = values * factors
                yield times, values if picked is None else values[:, picked]
            if chunk_reader.damaged:
                report["damaged"] = True
                return


class _ChunkReader:

    def __init__(self, stream, dtype):
        rate = float(stream.get("nominal_srate") or 0.0)
        self.step = 1.0 / rate if rate > 0 else 0.0
        self.first = stream.get("first_timestamp") or 0.0
        self.channel_count = int(stream["channel_count"])
        self.dtype = dtype
        self.last = None
        self.damaged = False

    def read(self, content):
        try:
            count, pos = varlen(content, 0)
        except (XdfError, IndexError):
            self.damaged = True
            return (), None
        if not count:
            return (), None
        uniform = _uniform_chunk(content, pos, count, self.dtype, self.channel_count)
        times, values = self._mixed(content, pos, count) if uniform is None else (self._times(uniform[0], count), uniform[1])
        if not np.isfinite(times).all():
            self.damaged = True
            return (), None
        if len(times):
            self.last = float(times[-1])
        return times, values

    def _times(self, stamps, count):
        if isinstance(stamps, np.ndarray):
            return stamps.astype(np.float64)
        if stamps is None:
            stamps = self.first if self.last is None else self.last + self.step
        return stamps + self.step * np.arange(count)

    def _mixed(self, content, pos, count):
        value_size = self.dtype.itemsize * self.channel_count
        times, raw, self.damaged = _mixed_chunk(content, pos, count, value_size, self.step, self.last, self.first)
        values = np.frombuffer(bytes(raw), dtype=self.dtype).reshape(-1, self.channel_count)
        return np.array(times, dtype=np.float64), values


def in_time_order(times, values, srate):
    if len(times) < 2 or not bool((np.diff(times) < 0).any()):
        return times, values
    if srate > 0:
        return np.maximum.accumulate(times), values
    order = np.argsort(times, kind="stable")
    return times[order], values[order]


def hold_seconds(times):
    if len(times) < 2:
        return np.ones(len(times))
    order = np.argsort(times, kind="stable")
    until_next = np.diff(times[order])
    holds = np.empty(len(times))
    holds[order] = np.clip(np.append(until_next, until_next[-1]), SHORTEST_HOLD_S, LONGEST_HOLD_S)
    return holds


def weighted_blocks(path, stream, picked=None, report=None):
    blocks = sample_blocks(path, stream, picked, report)
    if float(stream.get("nominal_srate") or 0.0) > 0:
        yield from ((times, values, np.ones(len(times))) for times, values in blocks)
        return
    blocks = list(blocks)
    holds, at = hold_seconds(np.concatenate([times for times, _values in blocks] or [np.zeros(0)])), 0
    for times, values in blocks:
        yield times, values, holds[at:at + len(times)]
        at += len(times)


def missing_samples(stream, report):
    expected = int(stream.get("sample_count") or 0)
    return max(0, expected - report["read"]) if report["damaged"] or expected - report["read"] > 1 else 0


def find_gaps(times, srate):
    if srate <= 0 or len(times) < 2:
        return []
    step = 1.0 / srate
    wide = np.flatnonzero(np.diff(times) > 1.5 * step) + 1
    if not len(wide):
        return []
    around = max(2, int(srate))
    lag = times - np.arange(len(times)) * step
    gaps = []
    for at in wide:
        lost = float(lag[at:at + around].min() - lag[max(0, at - around):at].max())
        if lost > step:
            gaps.append((int(at), lost))
    return gaps
