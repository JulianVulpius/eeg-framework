from __future__ import annotations

import csv
import io
import re
import struct
import unicodedata
from array import array

from eeg_api.services.analysis_cache import cached, fingerprint
from eeg_api.services.xdf import XdfError, _varlen
from eeg_api.services.xdf_data import (
    FORMAT_CODES, MAX_CHANNELS, MAX_SEGMENTS, _marker_stream, _pick_channels, excluded_seconds, label_markers,
    marker_streams, sample_chunks, split_disturbances,
)

try:
    import numpy as np
except ImportError:                    # pragma: no cover
    np = None

BANDS = (("delta", 1.0, 4.0), ("theta", 4.0, 8.0), ("alpha", 8.0, 13.0), ("beta", 13.0, 30.0),
         ("gamma", 30.0, 45.0))
BAND_KEYS = tuple(key for key, _, _ in BANDS)
MAX_CUSTOM_BANDS = 12
MAX_BAND_HZ = 500.0
WINDOWS_S = (1.0, 2.0, 4.0)
DEFAULT_WINDOW_S = 2.0
MIN_SRATE = 2 * BANDS[-1][2]
MAX_SAMPLES = 3_000_000
VERSION = 1
NUMPY_DTYPES = {"f": "<f4", "d": "<f8", "b": "i1", "h": "<i2", "i": "<i4", "q": "<i8"}
EXTRA_CHANNEL_WORDS = ("acc", "gyr", "battery", "counter", "validation", "trigger", "marker", "timestamp",
                       "sample", "packet")


class BandPowerError(XdfError):

    def __init__(self, code: str, text: str):
        super().__init__(text)
        self.code = code


def default_channels(stream: dict) -> list[int]:
    labels = stream.get("channels") or []
    count = int(stream.get("channel_count") or 0)
    picked = []
    for index in range(count):
        label = str(labels[index] if index < len(labels) else "").strip().lower()
        if label and any(label.startswith(word) for word in EXTRA_CHANNEL_WORDS):
            continue
        picked.append(index)
        if len(picked) == MAX_CHANNELS:
            break
    return picked or list(range(min(count, MAX_CHANNELS)))


def check_window(window_s) -> float:
    if window_s in (None, ""):
        return DEFAULT_WINDOW_S
    try:
        value = float(window_s)
    except (TypeError, ValueError):
        raise BandPowerError("WINDOW", f"invalid window length '{window_s}'")
    if value not in WINDOWS_S:
        raise BandPowerError("WINDOW", "the window length must be 1, 2 or 4 seconds")
    return value


def read_channels(path: str, stream: dict, picked: list[int], max_samples: int = MAX_SAMPLES):
    code = FORMAT_CODES.get(stream.get("channel_format"))
    if code is None:
        raise BandPowerError("FORMAT", f"unknown channel format {stream.get('channel_format')}")
    n_channels = int(stream["channel_count"])
    value_size = struct.calcsize("<" + code) * n_channels
    dtype = np.dtype(NUMPY_DTYPES[code])
    srate = float(stream.get("nominal_srate") or 0.0)
    step = 1.0 / srate if srate > 0 else 0.0
    first = stream.get("first_timestamp")
    unpack_ts = struct.Struct("<d").unpack_from
    times = array("d")
    blocks = []
    last_ts = None
    total = 0
    damaged = False
    with open(path, "rb") as handle:
        for chunk_offset, length in sample_chunks(path, int(stream["id"])):
            handle.seek(chunk_offset)
            content = handle.read(length)
            raw = bytearray()
            try:
                count, pos = _varlen(content, 0)
                if total + count > max_samples:
                    raise BandPowerError("TOO_LONG", f"the stream is too long for the band power here (more than "
                                                     f"{max_samples} samples); use the analysis script")
                for _ in range(count):
                    flag = content[pos]
                    pos += 1
                    if flag == 8:
                        ts = unpack_ts(content, pos)[0]
                        pos += 8
                    elif flag == 0:
                        ts = (last_ts + step) if last_ts is not None else (first or 0.0)
                    else:
                        raise XdfError(f"invalid timestamp field ({flag})")
                    end = pos + value_size
                    if end > len(content):
                        damaged = True
                        break
                    raw += content[pos:end]
                    times.append(ts)
                    last_ts = ts
                    pos = end
            except (struct.error, IndexError):
                damaged = True
            if raw:
                block = np.frombuffer(bytes(raw), dtype=dtype).reshape(-1, n_channels)[:, picked]
                blocks.append(block.astype(np.float32))
                total += len(block)
            if damaged:
                break
    values = np.concatenate(blocks) if blocks else np.zeros((0, len(picked)), dtype=np.float32)
    return np.array(times, dtype=np.float64), values


def _hann(n: int):
    return 0.5 - 0.5 * np.cos(2.0 * np.pi * np.arange(n) / n)


def welch(x, srate: float, nperseg: int):
    x = np.asarray(x, dtype=np.float64)
    if nperseg < 2 or len(x) < nperseg:
        return None, 0
    frames = np.lib.stride_tricks.sliding_window_view(x, nperseg)[::max(1, nperseg // 2)]
    frames = frames[~np.isnan(frames).any(axis=1)]
    if not len(frames):
        return None, 0
    window = _hann(nperseg)
    frames = (frames - frames.mean(axis=1, keepdims=True)) * window
    power = np.abs(np.fft.rfft(frames, axis=1)) ** 2 / (srate * float((window ** 2).sum()))
    if nperseg % 2 == 0:
        power[:, 1:-1] *= 2
    else:
        power[:, 1:] *= 2
    return power.mean(axis=0), len(frames)


def band_key(name) -> str:
    text = "".join(c for c in unicodedata.normalize("NFKD", str(name or "")) if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")[:40]


def custom_bands(entries) -> tuple[list[dict], list[str]]:
    def field(entry, name):
        return entry.get(name) if isinstance(entry, dict) else getattr(entry, name, None)

    good, left_out, seen = [], [], set()
    for entry in entries:
        name = str(field(entry, "name") or "").strip()
        key = band_key(name)
        try:
            low, high = float(field(entry, "low_hz")), float(field(entry, "high_hz"))
        except (TypeError, ValueError):
            low = high = float("nan")
        if not key or key in seen or not (0 <= low < high <= MAX_BAND_HZ):
            left_out.append(name or "?")
            continue
        seen.add(key)
        good.append({"key": key, "name": name, "low": low, "high": high})
    good.sort(key=lambda band: (band["low"], band["high"]))
    left_out.extend(band["name"] for band in good[MAX_CUSTOM_BANDS:])
    return good[:MAX_CUSTOM_BANDS], left_out


def classic_bands() -> list[dict]:
    return [{"key": key, "name": "", "low": low, "high": high} for key, low, high in BANDS]


def bands_in_use() -> dict:
    from eeg_api.models import FrequencyBand, SystemSettings
    wanted = bool(SystemSettings.load().bands_from_masterdata)
    if wanted:
        bands, left_out = custom_bands(FrequencyBand.objects.all().order_by("id"))
        if bands:
            return {"custom": True, "bands": bands, "left_out": left_out, "wanted": True}
        return {"custom": False, "bands": classic_bands(), "left_out": left_out, "wanted": True}
    return {"custom": False, "bands": classic_bands(), "left_out": [], "wanted": False}


def band_tuples(bands) -> tuple:
    if not bands:
        return BANDS
    return tuple((b["key"], float(b["low"]), float(b["high"])) if isinstance(b, dict) else (b[0], float(b[1]), float(b[2]))
                 for b in bands)


def band_masks(srate: float, nperseg: int, bands=BANDS):
    freqs = np.fft.rfftfreq(nperseg, 1.0 / srate)
    return [((freqs >= low) & (freqs < high)) if high <= srate / 2 else None for _, low, high in bands]


def range_mask(srate: float, nperseg: int, bands):
    fitting = [(low, high) for _, low, high in bands if high <= srate / 2]
    if not fitting:
        return None
    freqs = np.fft.rfftfreq(nperseg, 1.0 / srate)
    return (freqs >= min(low for low, _ in fitting)) & (freqs < max(high for _, high in fitting))


def band_values(psd, masks, df: float, whole=None) -> tuple[list[float | None], list[float | None]]:
    absolute = [None if mask is None else float(psd[mask].sum() * df) for mask in masks]
    total = sum(value for value in absolute if value is not None) if whole is None else float(psd[whole].sum() * df)
    absolute = [value if value is None or value >= total * 1e-9 else 0.0 for value in absolute]
    return absolute, [(None if value is None else value / total if total > 0 else None) for value in absolute]


def _significant(value):
    return None if value is None else float(f"{value:.6g}") + 0.0


def _share(value):
    return None if value is None else round(value, 4) + 0.0


def band_power(path: str, meta: dict, stream_id, channels=None, marker_stream_id=None, events=(),
               window_s=DEFAULT_WINDOW_S, bands=None, exclude=None) -> dict:
    own = bool(bands)
    band_names = {b["key"]: b.get("name", "") for b in bands or [] if isinstance(b, dict)}
    bands = band_tuples(bands)
    if np is None:
        raise BandPowerError("NUMPY_MISSING", "numpy is not installed (folder backend: venv\\Scripts\\python.exe -m pip install -r requirements.txt)")
    window_s = check_window(window_s)
    try:
        stream_id = int(stream_id)
    except (TypeError, ValueError):
        raise XdfError("choose a stream")
    stream = next((s for s in meta.get("streams") or [] if s.get("id") == stream_id), None)
    if stream is None:
        raise XdfError(f"stream {stream_id} is not in the file")
    if stream.get("channel_format") == "string":
        raise BandPowerError("MARKERS", "a marker stream has no values")
    srate = float(stream.get("nominal_srate") or 0.0)
    needed = 2 * (min(high for _, _, high in bands) if own else bands[-1][2])
    if srate < needed:
        raise BandPowerError("SRATE", f"band power needs a regularly sampled stream with at least {needed:g} Hz "
                                      f"(this one: {srate:g} Hz)")
    picked = _pick_channels(stream, channels) if channels else default_channels(stream)
    if not picked:
        raise XdfError("the stream has no channels")
    if int(stream.get("sample_count") or 0) > MAX_SAMPLES:
        raise BandPowerError("TOO_LONG", f"the stream is too long for the band power here (more than {MAX_SAMPLES} "
                                         "samples); use the analysis script")

    times, values = read_channels(path, stream, picked)
    first, last = stream.get("first_timestamp"), stream.get("last_timestamp")
    if len(times):
        first = float(times[0]) if first is None else first
        last = float(times[-1]) if last is None or last <= first else last
    first = first or 0.0
    last = last if last is not None and last > first else first
    offset = stream.get("clock_offset_mean") or 0.0
    origin = meta.get("start_timestamp")
    if origin is None:
        origin = first + offset
    shift = offset - origin
    t = times + shift
    if len(t) > 1 and bool(np.any(np.diff(t) < 0)):
        order = np.argsort(t, kind="stable")
        t, values = t[order], values[order]

    marker_stream = _marker_stream(meta, marker_stream_id)
    markers = [dict(m) for m in (marker_stream or {}).get("markers", []) if m.get("rel") is not None]
    markers.sort(key=lambda m: m["rel"])
    label_markers(markers, events)
    markers, left_out = split_disturbances(markers, exclude)
    seg_starts = [m["rel"] for m in markers]
    out_cuts = [(int(np.searchsorted(t, low, side="left")), int(np.searchsorted(t, high, side="right")))
                for low, high in left_out]

    def pieces(begin: int, end: int) -> list[tuple[int, int]]:
        parts, at = [], begin
        for low, high in out_cuts:
            if high <= at:
                continue
            if low >= end:
                break
            if low > at:
                parts.append((at, min(low, end)))
            at = max(at, high)
        if at < end:
            parts.append((at, end))
        return parts

    nperseg = int(round(window_s * srate))
    masks = band_masks(srate, nperseg, bands)
    whole = range_mask(srate, nperseg, bands) if own else None
    df = srate / nperseg
    cuts = [0] + [int(i) for i in np.searchsorted(t, seg_starts, side="left")] + [len(t)]
    bounds = [first + shift] + seg_starts + [last + shift]

    def spectrum(begin: int, end: int, j: int):
        if not out_cuts:
            return welch(values[begin:end, j], srate, nperseg)
        total, used = None, 0
        for low, high in pieces(begin, end):
            psd, n = welch(values[low:high, j], srate, nperseg)
            if psd is None:
                continue
            total = psd * n if total is None else total + psd * n
            used += n
        return (total / used if used else None), used

    def describe(begin: int, end: int) -> dict:
        absolute, relative, windows = [], [], 0
        for j in range(len(picked)):
            psd, used = spectrum(begin, end, j)
            windows = max(windows, used)
            if psd is None:
                absolute.append(None)
                relative.append(None)
                continue
            power, share = band_values(psd, masks, df, whole)
            absolute.append([_significant(v) for v in power])
            relative.append([_share(v) for v in share])
        samples = sum(high - low for low, high in pieces(begin, end)) if out_cuts else end - begin
        return {"samples": samples, "windows": windows, "absolute": absolute, "relative": relative}

    segments = []
    for i in range(min(len(markers) + 1, MAX_SEGMENTS)):
        marker = markers[i - 1] if i else None
        segments.append({
            "index": i,
            "marker": marker["value"] if marker else None,
            "label": (marker or {}).get("label", ""),
            "start_s": round(bounds[i], 4),
            "end_s": round(bounds[i + 1], 4),
            **describe(cuts[i], cuts[i + 1]),
            **({"excluded_s": round(excluded_seconds(left_out, bounds[i], bounds[i + 1]), 4)} if exclude else {}),
        })

    labels = stream.get("channels") or []
    names = [labels[i] if i < len(labels) and labels[i] else f"ch{i + 1}" for i in range(int(stream["channel_count"]))]
    is_eeg = str(stream.get("type") or "").upper() == "EEG"
    return {
        "stream": {"id": stream_id, "name": stream.get("name"), "type": stream.get("type"), "nominal_srate": srate,
                   "channel_count": int(stream["channel_count"]), "channels": names},
        "picked": picked,
        "labels": [names[i] for i in picked],
        "bands": [{"key": key, "name": band_names.get(key, ""), "low": low, "high": high} for key, low, high in bands],
        "custom_bands": own,
        "window_s": window_s,
        "resolution_hz": round(df, 4),
        "unit": "µV²" if is_eeg else "",
        "start_s": round(bounds[0], 4),
        "end_s": round(bounds[-1], 4),
        "marker_stream": {"id": marker_stream["id"], "name": marker_stream.get("name")} if marker_stream else None,
        "marker_streams": [{"id": s["id"], "name": s.get("name")} for s in marker_streams(meta)],
        "segments": segments,
        "segments_truncated": len(markers) + 1 > MAX_SEGMENTS,
        "whole": {"start_s": round(bounds[0], 4), "end_s": round(bounds[-1], 4), **describe(0, len(t))},
    }


def events_key(events) -> str:
    return fingerprint(sorted((e.get("lsl_time"), str(e.get("trigger_value", "")), e.get("message") or "")
                              for e in events))


def meta_key(meta: dict) -> str:
    return fingerprint([meta.get("start_timestamp"), marker_streams(meta)])


def cached_band_power(cache_dir, path: str, meta: dict, stream_id, channels=None, marker_stream_id=None,
                      events=(), window_s=DEFAULT_WINDOW_S, bands=None, exclude=None) -> dict:
    params = {
        "v": VERSION, "stream": str(stream_id), "channels": [str(c) for c in channels or []],
        "markers": str(marker_stream_id or ""), "window": str(window_s or DEFAULT_WINDOW_S),
        "events": events_key(events), "meta": meta_key(meta),
    }
    if bands:
        params["bands"] = [[b["key"], b.get("name", ""), float(b["low"]), float(b["high"])] for b in bands]
    if exclude:
        params["exclude"] = [exclude["text"].casefold(), float(exclude["buffer"])]
    return cached(cache_dir, "bands", path, params,
                  lambda: band_power(path, meta, stream_id, channels=channels, marker_stream_id=marker_stream_id,
                                     events=events, window_s=window_s, bands=bands, exclude=exclude))


def bands_csv(result: dict, delimiter: str = ";") -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=delimiter)
    keys = [band["key"] for band in result.get("bands") or []] or list(BAND_KEYS)
    writer.writerow(["segment", "marker", "label", "start_s", "end_s", "samples", "windows", "channel"]
                    + [f"abs_{key}" for key in keys] + [f"rel_{key}" for key in keys])
    rows = [(seg["index"], seg["marker"], seg["label"], seg) for seg in result["segments"]]
    rows.append(("all", None, "", result["whole"]))
    for index, marker, label, seg in rows:
        for j, channel in enumerate(result["labels"]):
            absolute = (seg["absolute"][j] or [None] * len(keys))
            relative = (seg["relative"][j] or [None] * len(keys))
            writer.writerow([index, "" if marker is None else marker, label, seg["start_s"], seg["end_s"],
                             seg["samples"], seg["windows"], channel]
                            + ["" if v is None else v for v in absolute] + ["" if v is None else v for v in relative])
    return "﻿" + buffer.getvalue()
