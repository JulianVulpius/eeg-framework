from __future__ import annotations

import math
import re
import threading
from collections import deque

BUCKET_SECONDS = 0.02
RAW_UP_TO_HZ = 50
MAX_PENDING = 1500

LINE_HZ = 50.0
QUALITY_WINDOW_S = 2.0
QUALITY_EVERY_S = 1.0
HIGHPASS_HZ = 1.0
FLAT_UV = 0.3
NOISY_CHECK_UV = 50.0
NOISY_BAD_UV = 100.0
LINE_SHARE_CHECK = 0.5
LINE_SHARE_BAD = 0.8
NON_EEG = re.compile(r"^(acc|gyr|bat|count|valid|trig|marker|sample|index|time)", re.I)
BATTERY = re.compile(r"^bat", re.I)


def line_share(values, srate: float, line_hz: float = LINE_HZ) -> float:
    n = len(values)
    if n < 8 or srate <= 2 * line_hz:
        return 0.0
    mean = sum(values) / n
    variance = sum((v - mean) ** 2 for v in values) / n
    if variance <= 0:
        return 0.0
    coeff = 2.0 * math.cos(2.0 * math.pi * line_hz / srate)
    s1 = s2 = 0.0
    for v in values:
        s0 = (v - mean) + coeff * s1 - s2
        s2, s1 = s1, s0
    power = s1 * s1 + s2 * s2 - coeff * s1 * s2
    amplitude = 2.0 * math.sqrt(max(power, 0.0)) / n
    return min(1.0, (amplitude * amplitude / 2.0) / variance)


def assess(values, srate: float, line_hz: float = LINE_HZ) -> dict:
    n = len(values)
    if n == 0:
        return {"status": "unknown", "reason": "", "rms": None, "line": None}
    mean = sum(values) / n
    rms = math.sqrt(sum((v - mean) ** 2 for v in values) / n)
    share = line_share(values, srate, line_hz)
    status, reason = "good", ""
    if rms < FLAT_UV:
        status, reason = "bad", "flat"
    elif rms > NOISY_BAD_UV:
        status, reason = "bad", "noisy"
    elif share > LINE_SHARE_BAD and rms > 20.0:
        status, reason = "bad", "line"
    elif rms > NOISY_CHECK_UV:
        status, reason = "check", "noisy"
    elif share > LINE_SHARE_CHECK:
        status, reason = "check", "line"
    return {"status": status, "reason": reason, "rms": round(rms, 2), "line": round(share, 3)}


def _round(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number != number or number in (float("inf"), float("-inf")):
        return None
    return round(number, 4)


class LiveStream:
    def __init__(self, key: str, name: str, channels: list[str], nominal_srate: float = 0.0,
                 unit: str = "", kind: str = "", modality: str = ""):
        self.key = key
        self.name = name
        self.channels = list(channels)
        self.nominal_srate = float(nominal_srate or 0)
        self.unit = unit
        self.kind = kind
        self.modality = modality
        self.reduce = self.nominal_srate > RAW_UP_TO_HZ
        eeg = str(modality).upper() == "EEG" and self.nominal_srate > 0
        self.quality_idx = [i for i, label in enumerate(self.channels) if not NON_EEG.match(str(label))] if eeg else []
        self.battery_idx = next((i for i, label in enumerate(self.channels) if BATTERY.match(str(label))), None) \
            if eeg else None
        self.quality: dict | None = None
        self._quality_new = False
        self._next_quality: float | None = None
        self._battery = None
        if self.quality_idx:
            size = max(8, int(QUALITY_WINDOW_S * self.nominal_srate))
            rc = 1.0 / (2.0 * math.pi * HIGHPASS_HZ)
            self._alpha = rc / (rc + 1.0 / self.nominal_srate)
            self._hp = {i: [None, 0.0] for i in self.quality_idx}
            self._windows = {i: deque(maxlen=size) for i in self.quality_idx}
        self._lock = threading.Lock()
        self._pending: list[tuple[float, list, list]] = []
        self._bucket_start: float | None = None
        self._mins: list | None = None
        self._maxs: list | None = None
        self.dropped = 0

    def meta(self) -> dict:
        return {"key": self.key, "name": self.name, "channels": self.channels, "unit": self.unit,
                "nominal_srate": self.nominal_srate, "reduced": self.reduce, "kind": self.kind,
                "modality": self.modality, "quality": bool(self.quality_idx)}

    def _track_quality(self, values, timestamp) -> None:
        alpha = self._alpha
        for i in self.quality_idx:
            if i >= len(values):
                continue
            try:
                x = float(values[i])
            except (TypeError, ValueError):
                continue
            if x != x:
                continue
            state = self._hp[i]
            if state[0] is None:
                state[0] = x
            y = alpha * (state[1] + x - state[0])
            state[0], state[1] = x, y
            self._windows[i].append(y)
        if self.battery_idx is not None and self.battery_idx < len(values):
            self._battery = values[self.battery_idx]
        if self._next_quality is None:
            self._next_quality = timestamp + QUALITY_EVERY_S
        elif timestamp >= self._next_quality:
            self._next_quality = timestamp + QUALITY_EVERY_S
            self._compute_quality()

    def _compute_quality(self) -> None:
        channels = []
        for i in self.quality_idx:
            window = self._windows[i]
            if len(window) < window.maxlen // 2:
                return
            item = assess(list(window), self.nominal_srate)
            item.update({"index": i, "label": str(self.channels[i])})
            channels.append(item)
        battery = _round(self._battery) if self._battery is not None else None
        self.quality = {"channels": channels, "battery": battery, "window_s": QUALITY_WINDOW_S, "line_hz": LINE_HZ}
        self._quality_new = True

    def add(self, samples: list, timestamps: list[float]) -> None:
        with self._lock:
            for sample, timestamp in zip(samples, timestamps):
                values = sample if isinstance(sample, (list, tuple)) else [sample]
                if self.quality_idx:
                    self._track_quality(values, timestamp)
                if not self.reduce:
                    row = [_round(v) for v in values]
                    self._append(timestamp, row, row)
                    continue
                if self._bucket_start is None:
                    self._start_bucket(timestamp, values)
                elif timestamp - self._bucket_start >= BUCKET_SECONDS:
                    self._close_bucket()
                    self._start_bucket(timestamp, values)
                else:
                    self._extend_bucket(values)

    def _start_bucket(self, timestamp, values):
        self._bucket_start = timestamp
        self._mins = [float(v) for v in values]
        self._maxs = [float(v) for v in values]

    def _extend_bucket(self, values):
        for i, v in enumerate(values[:len(self._mins)]):
            if v < self._mins[i]:
                self._mins[i] = v
            if v > self._maxs[i]:
                self._maxs[i] = v

    def _close_bucket(self):
        if self._bucket_start is not None:
            self._append(self._bucket_start, [_round(v) for v in self._mins], [_round(v) for v in self._maxs])
        self._bucket_start = None

    def _append(self, timestamp, mins, maxs):
        self._pending.append((round(timestamp, 4), mins, maxs))
        if len(self._pending) > MAX_PENDING:
            overflow = len(self._pending) - MAX_PENDING
            del self._pending[:overflow]
            self.dropped += overflow

    def drain(self) -> dict | None:
        with self._lock:
            quality = self.quality if self._quality_new else None
            self._quality_new = False
            if not self._pending and quality is None:
                return None
            items, self._pending = self._pending, []
        chunk = {"t": [i[0] for i in items], "min": [i[1] for i in items], "max": [i[2] for i in items]}
        if quality is not None:
            chunk["quality"] = quality
        return chunk


class LiveHub:
    def __init__(self):
        self._streams: dict[str, LiveStream] = {}
        self._lock = threading.Lock()
        self.version = 0

    def add_stream(self, stream: LiveStream) -> LiveStream:
        with self._lock:
            self._streams[stream.key] = stream
            self.version += 1
        return stream

    def remove_stream(self, key: str) -> None:
        with self._lock:
            if self._streams.pop(key, None) is not None:
                self.version += 1

    def get(self, key: str) -> LiveStream | None:
        return self._streams.get(key)

    def meta(self) -> list[dict]:
        with self._lock:
            return [stream.meta() for stream in self._streams.values()]

    def drain_all(self) -> dict:
        with self._lock:
            streams = list(self._streams.values())
        data = {}
        for stream in streams:
            chunk = stream.drain()
            if chunk:
                data[stream.key] = chunk
        return data


hub = LiveHub()
