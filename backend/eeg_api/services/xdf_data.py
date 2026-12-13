from __future__ import annotations

import bisect
import csv
import io
import math
import os
import re
import struct

from eeg_api.services.xdf import XdfError, _read_varlen, _varlen

FORMAT_CODES = {"float32": "f", "double64": "d", "int8": "b", "int16": "h", "int32": "i", "int64": "q"}
MAX_CHANNELS = 8
DEFAULT_BUCKETS = 600
MIN_BUCKETS, MAX_BUCKETS = 20, 2000
MAX_PROCESSED = 200_000
MAX_SEGMENTS = 1000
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


def _round(value):
    return None if value is None else round(value, 4) + 0.0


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
    code = FORMAT_CODES.get(fmt)
    if code is None:
        raise XdfError(f"unknown channel format {fmt}")
    picked = _pick_channels(stream, channels)
    if not picked:
        raise XdfError("the stream has no channels")
    try:
        buckets = max(MIN_BUCKETS, min(MAX_BUCKETS, int(buckets or DEFAULT_BUCKETS)))
    except (TypeError, ValueError):
        buckets = DEFAULT_BUCKETS

    n_channels = int(stream["channel_count"])
    first, last = stream.get("first_timestamp"), stream.get("last_timestamp")
    offset = stream.get("clock_offset_mean") or 0.0
    origin = meta.get("start_timestamp")
    if origin is None:
        origin = (first or 0.0) + offset
    total = int(stream.get("sample_count") or 0)
    stride = max(1, math.ceil(total / MAX_PROCESSED)) if total else 1
    srate = stream.get("nominal_srate") or 0.0
    step = 1.0 / srate if srate > 0 else 0.0
    if first is None or last is None or last <= first:
        first, last = (first or 0.0), (first or 0.0) + 1.0
    shift = offset - origin
    w_start, w_end = clamp_window(first + shift, last + shift, start, end)
    windowed = (w_start, w_end) != (first + shift, last + shift)
    w_first, w_last = w_start - shift, w_end - shift
    share = (w_last - w_first) / (last - first)
    expected = (w_last - w_first) * srate if srate > 0 else total * share
    w_stride = max(1, math.ceil(expected / MAX_PROCESSED)) if expected else 1
    if windowed:
        buckets = max(MIN_BUCKETS, min(buckets, math.ceil(expected / w_stride) if expected else buckets))
    width = (w_last - w_first) / buckets

    marker_stream = _marker_stream(meta, marker_stream_id)
    markers = [dict(m) for m in (marker_stream or {}).get("markers", []) if m.get("rel") is not None]
    markers.sort(key=lambda m: m["rel"])
    label_markers(markers, events)
    all_markers = markers
    markers, left_out = split_disturbances(markers, exclude)
    out_starts = [low for low, _ in left_out]
    seg_starts = [m["rel"] for m in markers]

    k = len(picked)
    b_min = [[None] * buckets for _ in range(k)]
    b_max = [[None] * buckets for _ in range(k)]
    b_sum = [[0.0] * buckets for _ in range(k)]
    b_cnt = [[0] * buckets for _ in range(k)]
    n_seg = len(markers) + 1
    s_sum = [[0.0] * n_seg for _ in range(k)]
    s_cnt = [[0] * n_seg for _ in range(k)]

    unpack = struct.Struct("<" + code * n_channels).unpack_from
    value_size = struct.calcsize("<" + code) * n_channels
    unpack_ts = struct.Struct("<d").unpack_from
    index = 0
    processed = 0
    last_ts = None
    pairs = list(enumerate(picked))
    with open(path, "rb") as handle:
        for chunk_offset, length in sample_chunks(path, stream_id):
            handle.seek(chunk_offset)
            content = handle.read(length)
            try:
                count, pos = _varlen(content, 0)
                for _ in range(count):
                    flag = content[pos]
                    pos += 1
                    if flag == 8:
                        ts = unpack_ts(content, pos)[0]
                        pos += 8
                    elif flag == 0:
                        ts = (last_ts + step) if last_ts is not None else first
                    else:
                        raise XdfError(f"invalid timestamp field ({flag})")
                    last_ts = ts
                    for_segments = index % stride == 0
                    if windowed:
                        in_window = w_first <= ts <= w_last and index % w_stride == 0
                    else:
                        in_window = for_segments
                    if for_segments or in_window:
                        values = unpack(content, pos)
                        b = -1
                        if in_window:
                            b = int((ts - w_first) / width)
                            b = 0 if b < 0 else (buckets - 1 if b >= buckets else b)
                        seg = bisect.bisect_right(seg_starts, ts + shift)
                        counts = for_segments
                        if counts and left_out:
                            w = bisect.bisect_right(out_starts, ts + shift) - 1
                            counts = w < 0 or ts + shift > left_out[w][1]
                        for j, channel in pairs:
                            v = values[channel]
                            if v != v:
                                continue
                            if b >= 0:
                                low, high = b_min[j][b], b_max[j][b]
                                if low is None or v < low:
                                    b_min[j][b] = v
                                if high is None or v > high:
                                    b_max[j][b] = v
                                b_sum[j][b] += v
                                b_cnt[j][b] += 1
                            if counts:
                                s_sum[j][seg] += v
                                s_cnt[j][seg] += 1
                        processed += 1
                    pos += value_size
                    index += 1
            except (struct.error, IndexError):
                break

    labels = stream.get("channels") or []
    series = []
    for j, channel in enumerate(picked):
        series.append({
            "channel": channel,
            "label": labels[channel] if channel < len(labels) and labels[channel] else f"ch{channel + 1}",
            "min": [_round(v) for v in b_min[j]],
            "max": [_round(v) for v in b_max[j]],
            "mean": [_round(b_sum[j][b] / b_cnt[j][b]) if b_cnt[j][b] else None for b in range(buckets)],
        })

    stream_start = first + shift
    stream_end = last + shift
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
            "samples": max((s_cnt[j][i] for j in range(k)), default=0),
            "mean": [_round(s_sum[j][i] / s_cnt[j][i]) if s_cnt[j][i] else None for j in range(k)],
            **({"excluded_s": round(excluded_seconds(left_out, bounds[i], bounds[i + 1]), 4)} if exclude else {}),
        })

    return {
        "stream": {
            "id": stream_id, "name": stream.get("name"), "type": stream.get("type"),
            "channel_count": n_channels, "nominal_srate": srate, "channel_format": fmt,
            "channels": [labels[i] if i < len(labels) and labels[i] else f"ch{i + 1}" for i in range(n_channels)],
            "sample_count": total,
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
        "segments": segments[:MAX_SEGMENTS],
        "segments_truncated": len(segments) > MAX_SEGMENTS,
        "processed_samples": processed,
        "stride": w_stride if windowed else stride,
    }


def segments_csv(overview: dict, delimiter: str = ";") -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=delimiter)
    channel_labels = [s["label"] for s in overview["series"]]
    writer.writerow(["segment", "marker", "label", "start_s", "end_s", "samples"]
                    + [f"mean_{label}" for label in channel_labels])
    for seg in overview["segments"]:
        writer.writerow([seg["index"], seg["marker"] if seg["marker"] is not None else "", seg["label"],
                         seg["start_s"], seg["end_s"], seg["samples"]]
                        + ["" if v is None else v for v in seg["mean"]])
    return "﻿" + buffer.getvalue()
