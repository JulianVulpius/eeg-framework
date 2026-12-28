from __future__ import annotations

import math
import re

from eeg_api.services.exports.csv_output import csv_text
from eeg_api.services.signals.signal_markers import Segments
from eeg_api.services.signals.xdf import XdfError, common_time
from eeg_api.services.signals.xdf_samples import FORMAT_CODES, SHORTEST_HOLD_S, missing_samples, need_numpy, np, weighted_blocks

MAX_CHANNELS = 8
DEFAULT_BUCKETS = 600
MIN_BUCKETS, MAX_BUCKETS = 20, 2000
MAX_SEGMENTS = 1000
MAX_SHOWN_MARKERS = 2000
MIN_WINDOW_S = 0.1
PULSE_LABEL = re.compile(r"heart|herz|puls|(?<![a-z])(?:hr|bpm|rr)(?![a-z])", re.I)


def chosen_stream(meta: dict, stream_id) -> dict:
    try:
        wanted = int(stream_id)
    except (TypeError, ValueError):
        raise XdfError("choose a stream")
    stream = next((entry for entry in meta.get("streams") or [] if entry.get("id") == wanted), None)
    if stream is None:
        raise XdfError(f"stream {wanted} is not in the file")
    return stream


def channel_names(stream: dict) -> list[str]:
    labels = stream.get("channels") or []
    count = int(stream["channel_count"])
    return [labels[i] if i < len(labels) and labels[i] else f"ch{i + 1}" for i in range(count)]


def picked_channels(stream: dict, channels) -> list[int]:
    count = int(stream.get("channel_count") or 0)
    if not channels:
        return list(range(min(count, MAX_CHANNELS)))
    picked = []
    for value in channels:
        try:
            index = int(value)
        except (TypeError, ValueError):
            raise XdfError(f"invalid channel '{value}'")
        if not 0 <= index < count:
            raise XdfError(f"channel {index} does not exist (the stream has {count})")
        if index not in picked:
            picked.append(index)
    if len(picked) > MAX_CHANNELS:
        raise XdfError(f"at most {MAX_CHANNELS} channels at once")
    return picked


def _seconds(value, name):
    if value in (None, ""):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise XdfError(f"invalid {name} '{value}'")
    if not math.isfinite(number):
        raise XdfError(f"invalid {name} '{value}'")
    return number


def clamp_window(full_start: float, full_end: float, start=None, end=None) -> tuple[float, float]:
    start, end = _seconds(start, "start"), _seconds(end, "end")
    w_start = full_start if start is None else max(full_start, min(start, full_end))
    w_end = full_end if end is None else min(full_end, max(end, full_start))
    if start is not None and end is not None and end <= start:
        raise XdfError("the end of the time window must be after its start")
    full = full_end - full_start
    if w_end - w_start < min(MIN_WINDOW_S, full):
        middle = (w_start + w_end) / 2
        half = min(MIN_WINDOW_S, full) / 2
        w_start, w_end = middle - half, middle + half
        if w_start < full_start:
            w_start, w_end = full_start, full_start + 2 * half
        if w_end > full_end:
            w_start, w_end = full_end - 2 * half, full_end
    return w_start, w_end


def _bucket_count(buckets) -> int:
    try:
        return max(MIN_BUCKETS, min(MAX_BUCKETS, int(buckets or DEFAULT_BUCKETS)))
    except (TypeError, ValueError):
        return DEFAULT_BUCKETS


class _TimeAxis:

    def __init__(self, meta: dict, stream: dict, start, end, buckets):
        first, last = stream.get("first_timestamp"), stream.get("last_timestamp")
        self.stream = stream
        self.origin = meta.get("start_timestamp")
        if self.origin is None:
            self.origin = common_time(stream, first or 0.0)
        if first is None:
            self.full = (0.0, meta.get("duration_s") or 1.0)
        else:
            self.full = (self.place(first), self.place(last if last is not None and last > first else first + 1.0))
        self.start, self.end = clamp_window(*self.full, start, end)
        self.zoomed = (self.start, self.end) != self.full
        self.buckets = self._fitting(_bucket_count(buckets)) if self.zoomed else _bucket_count(buckets)
        self.width = (self.end - self.start) / self.buckets

    def place(self, moments):
        return common_time(self.stream, moments) - self.origin

    def bucket_of(self, rel):
        return np.clip((rel - self.start) / self.width + 1e-6, 0, self.buckets - 1).astype(np.int64)

    def shows(self, rel):
        return (rel >= self.start) & (rel <= self.end) if self.zoomed else np.ones(len(rel), dtype=bool)

    def middles(self) -> list[float]:
        return [round(self.start + (bucket + 0.5) * self.width, 4) for bucket in range(self.buckets)]

    def _fitting(self, buckets: int) -> int:
        srate, span = self.stream.get("nominal_srate") or 0.0, self.end - self.start
        if srate > 0:
            expected = span * srate
        else:
            expected = int(self.stream.get("sample_count") or 0) * span / (self.full[1] - self.full[0])
        return max(MIN_BUCKETS, min(buckets, math.ceil(expected) if expected else buckets))


class _Curves:

    def __init__(self, axis: _TimeAxis, segments: Segments, channel_count: int, floors: list[float]):
        self.axis = axis
        self.floors = floors
        shape, in_segments = (channel_count, axis.buckets), (channel_count, len(segments))
        self.low, self.high = np.full(shape, np.inf), np.full(shape, -np.inf)
        self.sums, self.counts = np.zeros(shape), np.zeros(shape, dtype=np.int64)
        self.segment_sums, self.segment_weights = np.zeros(in_segments), np.zeros(in_segments)
        self.segment_counts = np.zeros(in_segments, dtype=np.int64)
        self.segment_starts = np.array(segments.starts, dtype=float)
        self.out_starts = np.array([low for low, _high in segments.left_out], dtype=float)
        self.out_ends = np.array([high for _low, high in segments.left_out], dtype=float)

    def add(self, times, values, weights) -> None:
        rel = self.axis.place(times)
        segment = np.searchsorted(self.segment_starts, rel, side="right")
        counts, shown, bucket = self._undisturbed(rel), self.axis.shows(rel), self.axis.bucket_of(rel)
        for j in range(len(self.sums)):
            column = values[:, j].astype(np.float64)
            finite = np.isfinite(column)
            self._add_to_segments(j, segment, column, weights, finite & counts & (column > self.floors[j]))
            self._add_to_buckets(j, bucket, column, finite & shown)

    def series(self, j: int) -> dict:
        counts = self.counts[j]
        return {"min": _rounded(self.low[j], counts), "max": _rounded(self.high[j], counts),
                "mean": _rounded(self.sums[j] / np.maximum(counts, 1), counts)}

    def segment_means(self) -> list[list]:
        return [_rounded(sums / np.maximum(weights, SHORTEST_HOLD_S), counts)
                for sums, weights, counts in zip(self.segment_sums, self.segment_weights, self.segment_counts)]

    def _undisturbed(self, rel):
        if not len(self.out_starts):
            return np.ones(len(rel), dtype=bool)
        window = np.searchsorted(self.out_starts, rel, side="right") - 1
        return (window < 0) | (rel > self.out_ends[window])

    def _add_to_segments(self, j: int, segment, column, weights, use) -> None:
        size, at, weights = self.segment_sums.shape[1], segment[use], weights[use]
        self.segment_sums[j] += np.bincount(at, weights=column[use] * weights, minlength=size)
        self.segment_weights[j] += np.bincount(at, weights=weights, minlength=size)
        self.segment_counts[j] += np.bincount(at, minlength=size)

    def _add_to_buckets(self, j: int, bucket, column, use) -> None:
        at, values = bucket[use], column[use]
        np.minimum.at(self.low[j], at, values)
        np.maximum.at(self.high[j], at, values)
        self.sums[j] += np.bincount(at, weights=values, minlength=self.axis.buckets)
        self.counts[j] += np.bincount(at, minlength=self.axis.buckets)


def _rounded(numbers, amounts) -> list[float | None]:
    return [_shortened(float(number)) if amount else None for number, amount in zip(numbers, amounts)]


def _shortened(value: float) -> float:
    return (round(value, 4) if abs(value) >= 1 else float(f"{value:.4g}")) + 0.0


def _pulse_channels(stream: dict) -> set[int]:
    kind = str(stream.get("type") or "").casefold()
    if "heart" not in kind and kind not in ("hr", "bpm"):
        return set()
    return {channel for channel, name in enumerate(channel_names(stream)) if PULSE_LABEL.search(str(name))} or {0}


def stream_overview(path: str, meta: dict, stream_id, channels=None, buckets=DEFAULT_BUCKETS,
                    marker_stream_id=None, events=(), start=None, end=None, exclude=None) -> dict:
    stream = chosen_stream(meta, stream_id)
    channel_format = stream.get("channel_format")
    if channel_format == "string":
        raise XdfError("a marker stream has no values to draw")
    if channel_format not in FORMAT_CODES:
        raise XdfError(f"unknown channel format {channel_format}")
    picked = picked_channels(stream, channels)
    if not picked:
        raise XdfError("the stream has no channels")
    need_numpy()

    axis = _TimeAxis(meta, stream, start, end, buckets)
    segments = Segments(meta, marker_stream_id, events, exclude)
    pulse = _pulse_channels(stream)
    floors = [0.0 if channel in pulse else -np.inf for channel in picked]
    curves, report = _Curves(axis, segments, len(picked), floors), {}
    for times, values, weights in weighted_blocks(path, stream, picked, report):
        curves.add(times, values, weights)

    names, means = channel_names(stream), curves.segment_means()
    left_out = {} if not exclude else {
        "excluded": [[round(low, 4), round(high, 4)] for low, high in segments.left_out],
        "disturbance_markers": len(segments.all_markers) - len(segments.markers),
    }
    return {
        "stream": {
            "id": stream["id"], "name": stream.get("name"), "type": stream.get("type"),
            "channel_count": len(names), "nominal_srate": stream.get("nominal_srate") or 0.0,
            "channel_format": channel_format, "channels": names, "sample_count": int(stream.get("sample_count") or 0),
        },
        "picked": picked,
        "start_s": round(axis.full[0], 4),
        "end_s": round(axis.full[1], 4),
        "window": {"start_s": round(axis.start, 4), "end_s": round(axis.end, 4), "zoomed": axis.zoomed},
        "bucket_s": axis.width,
        "t": axis.middles(),
        "series": [{"channel": channel, "label": names[channel], **curves.series(j)} for j, channel in enumerate(picked)],
        **segments.streams(),
        "markers": [{"rel": marker["rel"], "value": marker.get("value"), "label": marker.get("label", "")}
                    for marker in segments.all_markers],
        **left_out,
        "segments": segments.rows(*axis.full, lambda i: {"samples": int(curves.segment_counts[:, i].max()),
                                                         "weight": float(curves.segment_weights[:, i].max()),
                                                         "mean": [mean[i] for mean in means]}),
        "segments_truncated": False,
        "missing_samples": missing_samples(stream, report),
    }


def for_display(result: dict) -> dict:
    segments = result["segments"]
    shown = {**result, "segments": segments[:MAX_SEGMENTS], "segments_truncated": len(segments) > MAX_SEGMENTS}
    if "markers" in result:
        shown["markers"] = result["markers"][:MAX_SHOWN_MARKERS]
    return shown


def segments_csv(overview: dict) -> str:
    fields = ["marker", "label", "start_s", "end_s", "samples"]
    header = ["segment", *fields, *(f"mean_{series['label']}" for series in overview["series"])]
    rows = ([segment["index"], *(segment[field] for field in fields), *segment["mean"]] for segment in overview["segments"])
    return csv_text(header, rows)
