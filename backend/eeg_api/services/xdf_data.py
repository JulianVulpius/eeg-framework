from __future__ import annotations

import bisect
import math
import os
import re
import struct

from eeg_api.services.csv_output import csv_text
from eeg_api.services.xdf import XdfError, _read_varlen, _varlen, common_time

try:
    import numpy as np
except ImportError:                    # pragma: no cover
    np = None

FORMAT_CODES = {"float32": "f", "double64": "d", "int8": "b", "int16": "h", "int32": "i", "int64": "q"}
NUMPY_DTYPES = {"f": "<f4", "d": "<f8", "b": "i1", "h": "<i2", "i": "<i4", "q": "<i8"}
MICROVOLTS = {"uv": 1.0, "µv": 1.0, "μv": 1.0, "microvolt": 1.0, "microvolts": 1.0, "mv": 1e3, "millivolt": 1e3,
              "millivolts": 1e3, "v": 1e6, "volt": 1e6, "volts": 1e6, "nv": 1e-3, "nanovolt": 1e-3, "nanovolts": 1e-3}
MAX_CHANNELS = 8
DEFAULT_BUCKETS = 600
MIN_BUCKETS, MAX_BUCKETS = 20, 2000
MAX_SEGMENTS = 1000
MAX_SHOWN_MARKERS = 2000
LABEL_TOLERANCE_S = 0.001
MIN_WINDOW_S = 0.1
MAX_EXCLUDE_BUFFER_S = 30.0
DEFAULT_EXCLUDE_BUFFER_S = 1.0
_END_WORDS = re.compile(r"\b(ende|end|stopp?)\b", re.IGNORECASE)


def sample_chunks(path: str, stream_id: int) -> list[tuple[int, int]]:
    chunks = []
    size = os.path.getsize(path)
    with open(path, "rb") as handle:
        if handle.read(4) != b"XDF:":
            raise XdfError("not an XDF file")
        while True:
            try:
                length = _read_varlen(handle)
            except XdfError:
                break
            if length is None or length < 2:
                break
            tag_raw = handle.read(2)
            if len(tag_raw) < 2:
                break
            start = handle.tell()
            content_len = length - 2
            if start + content_len > size:
                break
            if struct.unpack("<H", tag_raw)[0] == 3 and content_len >= 4:
                if struct.unpack("<I", handle.read(4))[0] == stream_id:
                    chunks.append((start + 4, content_len - 4))
            handle.seek(start + content_len)
    return chunks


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
        return (rows["t"], rows["v"]) if (rows["flag"] == 8).all() else None
    if size == count * plain.itemsize:
        rows = np.frombuffer(content, plain, count, pos)
        return (None, rows["v"]) if (rows["flag"] == 0).all() else None
    if size == stamped.itemsize + (count - 1) * plain.itemsize and content[pos] == 8:
        head = np.frombuffer(content, stamped, 1, pos)
        rows = np.frombuffer(content, plain, count - 1, pos + stamped.itemsize)
        return (float(head["t"][0]), np.concatenate((head["v"], rows["v"]))) if (rows["flag"] == 0).all() else None
    return None


def _mixed_chunk(content, pos, count, value_size, step, last, first):
    times, raw = [], bytearray()
    for _ in range(count):
        if pos >= len(content):
            return times, raw, True
        flag = content[pos]
        pos += 1
        if flag == 8:
            if pos + 8 > len(content):
                return times, raw, True
            last = struct.unpack_from("<d", content, pos)[0]
            pos += 8
        elif flag == 0:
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
    if np is None:
        raise XdfError("numpy is not installed (folder backend: venv\\Scripts\\python.exe -m pip install -r requirements.txt)")
    code = FORMAT_CODES.get(stream.get("channel_format"))
    if code is None:
        raise XdfError(f"unknown channel format {stream.get('channel_format')}")
    n_channels = int(stream["channel_count"])
    dtype = np.dtype(NUMPY_DTYPES[code])
    srate = float(stream.get("nominal_srate") or 0.0)
    step = 1.0 / srate if srate > 0 else 0.0
    first = stream.get("first_timestamp") or 0.0
    factors = microvolt_factors(stream)
    report = {} if report is None else report
    report.update(read=0, damaged=False)
    last = None
    with open(path, "rb") as handle:
        for chunk_offset, length in sample_chunks(path, int(stream["id"])):
            handle.seek(chunk_offset)
            content = handle.read(length)
            damaged = False
            try:
                count, pos = _varlen(content, 0)
            except (XdfError, IndexError):
                report["damaged"] = True
                return
            if not count:
                continue
            found = _uniform_chunk(content, pos, count, dtype, n_channels)
            if found is None:
                times, raw, damaged = _mixed_chunk(content, pos, count, dtype.itemsize * n_channels, step, last, first)
                times = np.array(times, dtype=np.float64)
                values = np.frombuffer(bytes(raw), dtype=dtype).reshape(-1, n_channels)
            else:
                stamps, values = found
                if isinstance(stamps, np.ndarray):
                    times = stamps.astype(np.float64)
                else:
                    begin = stamps if stamps is not None else first if last is None else last + step
                    times = begin + step * np.arange(count)
            if len(times):
                last = float(times[-1])
                report["read"] += len(times)
                if factors is not None:
                    values = values * factors
                yield times, values if picked is None else values[:, picked]
            if damaged:
                report["damaged"] = True
                return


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


def _round(value):
    if value is None:
        return None
    return (round(value, 4) if abs(value) >= 1 else float(f"{value:.4g}")) + 0.0


def _pick_channels(stream: dict, channels) -> list[int]:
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


def marker_streams(meta: dict) -> list[dict]:
    return [s for s in meta.get("streams") or [] if s.get("channel_format") == "string"]


def _marker_stream(meta: dict, marker_stream_id) -> dict | None:
    candidates = marker_streams(meta)
    if marker_stream_id not in (None, ""):
        try:
            wanted = int(marker_stream_id)
        except (TypeError, ValueError):
            raise XdfError(f"invalid marker stream '{marker_stream_id}'")
        found = next((s for s in candidates if s.get("id") == wanted), None)
        if found is None:
            raise XdfError(f"stream {wanted} is not a marker stream of this file")
        return found
    own = next((s for s in candidates if str(s.get("source_id", "")).startswith("eegframework-markers")), None)
    return own or (candidates[0] if candidates else None)


def label_markers(markers: list[dict], events) -> None:
    logged = sorted((e["lsl_time"], str(e.get("trigger_value", "")), e.get("message") or "")
                    for e in events if e.get("lsl_time") is not None)
    times = [t for t, _, _ in logged]
    for marker in markers:
        t = marker.get("t")
        if t is None:
            continue
        i = bisect.bisect_left(times, t - LABEL_TOLERANCE_S)
        while i < len(logged) and logged[i][0] <= t + LABEL_TOLERANCE_S:
            if logged[i][1] == str(marker.get("value")):
                marker["label"] = logged[i][2]
                break
            i += 1


def _seconds(value, name):
    if value in (None, ""):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise XdfError(f"invalid {name} '{value}'")
    if number != number or number in (float("inf"), float("-inf")):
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


def exclusion(text, buffer_s=None):
    text = str(text or "").strip()[:60]
    if not text:
        return None
    if buffer_s in (None, ""):
        buffer_s = DEFAULT_EXCLUDE_BUFFER_S
    try:
        buffer_s = float(str(buffer_s).replace(",", "."))
    except (TypeError, ValueError):
        raise XdfError("the buffer around a disturbance must be a number of seconds")
    if not (0.0 <= buffer_s <= MAX_EXCLUDE_BUFFER_S):
        raise XdfError(f"the buffer around a disturbance must lie between 0 and {MAX_EXCLUDE_BUFFER_S:g} seconds")
    return {"text": text, "buffer": buffer_s}


def split_disturbances(markers: list[dict], exclude) -> tuple[list[dict], list[tuple[float, float]]]:
    if not exclude:
        return markers, []
    wanted, buffer_s = exclude["text"].casefold(), exclude["buffer"]
    kept, windows, open_at = [], [], None
    for marker in markers:
        label = str(marker.get("label") or "")
        if wanted not in label.casefold() and str(marker.get("value", "")).strip().casefold() != wanted:
            kept.append(marker)
            continue
        at = marker["rel"]
        if _END_WORDS.search(label):
            windows.append(((at if open_at is None else open_at) - buffer_s, at + buffer_s))
            open_at = None
        else:
            if open_at is not None:
                windows.append((open_at - buffer_s, open_at + buffer_s))
            open_at = at
    if open_at is not None:
        windows.append((open_at - buffer_s, open_at + buffer_s))
    merged = []
    for low, high in sorted(windows):
        if merged and low <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], high))
        else:
            merged.append((low, high))
    return kept, merged


def excluded_seconds(windows, start_s: float, end_s: float) -> float:
    return sum(max(0.0, min(high, end_s) - max(low, start_s)) for low, high in windows)


def stream_overview(path: str, meta: dict, stream_id, channels=None, buckets=DEFAULT_BUCKETS,
                    marker_stream_id=None, events=(), start=None, end=None, exclude=None) -> dict:
    try:
        stream_id = int(stream_id)
    except (TypeError, ValueError):
        raise XdfError("choose a stream")
    stream = next((s for s in meta.get("streams") or [] if s.get("id") == stream_id), None)
    if stream is None:
        raise XdfError(f"stream {stream_id} is not in the file")
    fmt = stream.get("channel_format")
    if fmt == "string":
        raise XdfError("a marker stream has no values to draw")
    if fmt not in FORMAT_CODES:
        raise XdfError(f"unknown channel format {fmt}")
    picked = _pick_channels(stream, channels)
    if not picked:
        raise XdfError("the stream has no channels")
    try:
        buckets = max(MIN_BUCKETS, min(MAX_BUCKETS, int(buckets or DEFAULT_BUCKETS)))
    except (TypeError, ValueError):
        buckets = DEFAULT_BUCKETS

    first, last = stream.get("first_timestamp"), stream.get("last_timestamp")
    total = int(stream.get("sample_count") or 0)
    srate = stream.get("nominal_srate") or 0.0
    if first is None or last is None or last <= first:
        first, last = (first or 0.0), (first or 0.0) + 1.0
    origin = meta.get("start_timestamp")
    if origin is None:
        origin = common_time(stream, first)
    stream_start, stream_end = common_time(stream, first) - origin, common_time(stream, last) - origin
    w_start, w_end = clamp_window(stream_start, stream_end, start, end)
    windowed = (w_start, w_end) != (stream_start, stream_end)
    if windowed:
        expected = (w_end - w_start) * srate if srate > 0 else total * (w_end - w_start) / (stream_end - stream_start)
        buckets = max(MIN_BUCKETS, min(buckets, math.ceil(expected) if expected else buckets))
    width = (w_end - w_start) / buckets

    marker_stream = _marker_stream(meta, marker_stream_id)
    markers = [dict(m) for m in (marker_stream or {}).get("markers", []) if m.get("rel") is not None]
    markers.sort(key=lambda m: m["rel"])
    label_markers(markers, events)
    all_markers = markers
    markers, left_out = split_disturbances(markers, exclude)
    seg_starts = [m["rel"] for m in markers]

    k, n_seg, report = len(picked), len(markers) + 1, {}
    if np is not None:
        b_min, b_max = np.full((k, buckets), np.inf), np.full((k, buckets), -np.inf)
        b_sum, b_cnt = np.zeros((k, buckets)), np.zeros((k, buckets), dtype=np.int64)
        s_sum, s_cnt = np.zeros((k, n_seg)), np.zeros((k, n_seg), dtype=np.int64)
        borders, out_starts = np.array(seg_starts, dtype=float), np.array([low for low, _ in left_out], dtype=float)
        out_ends = np.array([high for _, high in left_out], dtype=float)
    for times, values in sample_blocks(path, stream, picked, report):
        rel = common_time(stream, times) - origin
        segment = np.searchsorted(borders, rel, side="right")
        counts = np.ones(len(rel), dtype=bool)
        if left_out:
            window = np.searchsorted(out_starts, rel, side="right") - 1
            counts = (window < 0) | (rel > out_ends[window])
        shown = (rel >= w_start) & (rel <= w_end) if windowed else np.ones(len(rel), dtype=bool)
        bucket = np.clip((rel - w_start) / width + 1e-6, 0, buckets - 1).astype(np.int64)
        for j in range(k):
            column = values[:, j].astype(np.float64)
            finite = np.isfinite(column)
            use = finite & counts
            s_sum[j] += np.bincount(segment[use], weights=column[use], minlength=n_seg)
            s_cnt[j] += np.bincount(segment[use], minlength=n_seg)
            use = finite & shown
            at, part = bucket[use], column[use]
            np.minimum.at(b_min[j], at, part)
            np.maximum.at(b_max[j], at, part)
            b_sum[j] += np.bincount(at, weights=part, minlength=buckets)
            b_cnt[j] += np.bincount(at, minlength=buckets)

    labels = stream.get("channels") or []
    names = [labels[i] if i < len(labels) and labels[i] else f"ch{i + 1}" for i in range(int(stream["channel_count"]))]

    def given(numbers, amounts):
        return [_round(float(number)) if amount else None for number, amount in zip(numbers, amounts)]

    series = [{"channel": channel, "label": names[channel], "min": given(b_min[j], b_cnt[j]),
               "max": given(b_max[j], b_cnt[j]), "mean": given(b_sum[j] / np.maximum(b_cnt[j], 1), b_cnt[j])}
              for j, channel in enumerate(picked)]
    means = [given(s_sum[j] / np.maximum(s_cnt[j], 1), s_cnt[j]) for j in range(k)]

    bounds = [stream_start] + seg_starts + [stream_end]
    segments = []
    for i in range(n_seg):
        marker = markers[i - 1] if i else None
        segments.append({
            "index": i,
            "marker": marker["value"] if marker else None,
            "label": (marker or {}).get("label", ""),
            "start_s": round(bounds[i], 4),
            "end_s": round(bounds[i + 1], 4),
            "samples": int(s_cnt[:, i].max()),
            "mean": [means[j][i] for j in range(k)],
            **({"excluded_s": round(excluded_seconds(left_out, bounds[i], bounds[i + 1]), 4)} if exclude else {}),
        })

    return {
        "stream": {
            "id": stream_id, "name": stream.get("name"), "type": stream.get("type"),
            "channel_count": len(names), "nominal_srate": srate, "channel_format": fmt,
            "channels": names, "sample_count": total,
        },
        "picked": picked,
        "start_s": round(stream_start, 4),
        "end_s": round(stream_end, 4),
        "window": {"start_s": round(w_start, 4), "end_s": round(w_end, 4), "zoomed": windowed},
        "bucket_s": width,
        "t": [round(w_start + (b + 0.5) * width, 4) for b in range(buckets)],
        "series": series,
        "marker_stream": {"id": marker_stream["id"], "name": marker_stream.get("name")} if marker_stream else None,
        "marker_streams": [{"id": s["id"], "name": s.get("name")} for s in marker_streams(meta)],
        "markers": [{"rel": m["rel"], "value": m.get("value"), "label": m.get("label", "")} for m in all_markers],
        **({"excluded": [[round(low, 4), round(high, 4)] for low, high in left_out],
            "disturbance_markers": len(all_markers) - len(markers)} if exclude else {}),
        "segments": segments,
        "segments_truncated": False,
        "missing_samples": missing_samples(stream, report),
    }


def for_display(result: dict) -> dict:
    segments = result["segments"]
    shown = {**result, "segments": segments[:MAX_SEGMENTS], "segments_truncated": len(segments) > MAX_SEGMENTS}
    if "markers" in result:
        shown["markers"] = result["markers"][:MAX_SHOWN_MARKERS]
    return shown


def segments_csv(overview: dict, delimiter: str = ";") -> str:
    header = ["segment", "marker", "label", "start_s", "end_s", "samples", *(f"mean_{s['label']}" for s in overview["series"])]
    return csv_text(header, ([seg["index"], seg["marker"], seg["label"], seg["start_s"], seg["end_s"], seg["samples"],
                              *seg["mean"]] for seg in overview["segments"]), delimiter)
