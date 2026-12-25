from __future__ import annotations

from eeg_api.services.analysis.analysis_cache import cached, fingerprint
from eeg_api.services.coded_error import CodedError
from eeg_api.services.exports.csv_output import csv_text
from eeg_api.services.signals.channel_names import is_extra_channel
from eeg_api.services.signals.frequency_bands import BAND_KEYS, BANDS, band_tuples
from eeg_api.services.signals.signal_markers import Segments, marker_streams
from eeg_api.services.signals.xdf import XdfError, common_time
from eeg_api.services.signals.xdf_data import MAX_CHANNELS, channel_names, chosen_stream, picked_channels
from eeg_api.services.signals.xdf_samples import FORMAT_CODES, NUMPY_MISSING, find_gaps, missing_samples, np, sample_blocks

WINDOWS_S = (1.0, 2.0, 4.0)
DEFAULT_WINDOW_S = 2.0
MAX_SAMPLES = 3_000_000
VERSION = 3


class BandPowerError(CodedError, XdfError):
    pass


def default_channels(stream: dict) -> list[int]:
    labels = stream.get("channels") or []
    count = int(stream.get("channel_count") or 0)
    picked = []
    for index in range(count):
        if index < len(labels) and is_extra_channel(labels[index]):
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


def _too_long(max_samples: int) -> BandPowerError:
    return BandPowerError("TOO_LONG", f"the stream is too long for the band power here (more than {max_samples} "
                                      "samples); use the analysis script")


def read_channels(path: str, stream: dict, picked: list[int], max_samples: int = MAX_SAMPLES, report=None):
    if stream.get("channel_format") not in FORMAT_CODES:
        raise BandPowerError("FORMAT", f"unknown channel format {stream.get('channel_format')}")
    times, blocks, total = [], [], 0
    for moments, values in sample_blocks(path, stream, picked, report):
        total += len(moments)
        if total > max_samples:
            raise _too_long(max_samples)
        times.append(moments)
        blocks.append(values.astype(np.float32))
    if not blocks:
        return np.zeros(0), np.zeros((0, len(picked)), dtype=np.float32)
    return np.concatenate(times), np.concatenate(blocks)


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
    return absolute, [value / total if value is not None and total > 0 else None for value in absolute]


class _Signal:

    def __init__(self, meta: dict, stream: dict, times, values):
        first, last = _ends(stream, times)
        origin = meta.get("start_timestamp")
        if origin is None:
            origin = common_time(stream, first)
        self.srate = float(stream["nominal_srate"])
        self.start_s = common_time(stream, first) - origin
        self.end_s = common_time(stream, last) - origin
        self.t, self.values = _in_order(common_time(stream, times) - origin, values)

    def index_of(self, moments, side: str = "left") -> list[int]:
        return [int(index) for index in np.searchsorted(self.t, moments, side=side)]


def _ends(stream: dict, times) -> tuple[float, float]:
    first, last = stream.get("first_timestamp"), stream.get("last_timestamp")
    if len(times):
        first = float(times[0]) if first is None else first
        last = float(times[-1]) if last is None or last <= first else last
    first = first or 0.0
    return first, last if last is not None and last > first else first


def _in_order(t, values):
    if len(t) < 2 or not bool(np.any(np.diff(t) < 0)):
        return t, values
    order = np.argsort(t, kind="stable")
    return t[order], values[order]


class _Spectra:

    def __init__(self, signal: _Signal, left_out, window_s: float, bands, is_custom: bool):
        srate = signal.srate
        self.signal = signal
        self.samples_per_window = int(round(window_s * srate))
        self.resolution = srate / self.samples_per_window
        self.masks = band_masks(srate, self.samples_per_window, bands)
        self.whole = range_mask(srate, self.samples_per_window, bands) if is_custom else None
        disturbed = zip(signal.index_of([low for low, _high in left_out]),
                        signal.index_of([high for _low, high in left_out], side="right"))
        self.gaps = sorted([*disturbed, *((at, at) for at, _lost in find_gaps(signal.t, srate))])

    def describe(self, begin: int, end: int) -> dict:
        pieces = self._pieces(begin, end)
        absolute, relative, windows = [], [], 0
        for channel in range(self.signal.values.shape[1]):
            psd, used = self._spectrum(pieces, channel)
            windows = max(windows, used)
            if psd is None:
                absolute.append(None)
                relative.append(None)
                continue
            power, share = band_values(psd, self.masks, self.resolution, self.whole)
            absolute.append([_significant(value) for value in power])
            relative.append([_share(value) for value in share])
        return {"samples": sum(high - low for low, high in pieces), "windows": windows,
                "absolute": absolute, "relative": relative}

    def _pieces(self, begin: int, end: int) -> list[tuple[int, int]]:
        pieces, at = [], begin
        for low, high in self.gaps:
            if high <= at:
                continue
            if low >= end:
                break
            if low > at:
                pieces.append((at, min(low, end)))
            at = max(at, high)
        if at < end:
            pieces.append((at, end))
        return pieces

    def _spectrum(self, pieces: list[tuple[int, int]], channel: int):
        found = [welch(self.signal.values[low:high, channel], self.signal.srate, self.samples_per_window)
                 for low, high in pieces]
        found = [(psd, windows) for psd, windows in found if psd is not None]
        if len(found) < 2:
            return found[0] if found else (None, 0)
        windows = sum(used for _psd, used in found)
        return sum(psd * used for psd, used in found) / windows, windows


def _significant(value):
    return None if value is None else float(f"{value:.6g}") + 0.0


def _share(value):
    return None if value is None else round(value, 4) + 0.0


def _check_stream(stream: dict, bands, is_custom: bool) -> None:
    if stream.get("channel_format") == "string":
        raise BandPowerError("MARKERS", "a marker stream has no values")
    srate = float(stream.get("nominal_srate") or 0.0)
    needed = 2 * (min(high for _key, _low, high in bands) if is_custom else bands[-1][2])
    if srate < needed:
        raise BandPowerError("SRATE", f"band power needs a regularly sampled stream with at least {needed:g} Hz "
                                      f"(this one: {srate:g} Hz)")


def band_power(path: str, meta: dict, stream_id, channels=None, marker_stream_id=None, events=(),
               window_s=DEFAULT_WINDOW_S, bands=None, exclude=None) -> dict:
    if np is None:
        raise BandPowerError("NUMPY_MISSING", NUMPY_MISSING)
    is_custom, limits = bool(bands), band_tuples(bands)
    window_s = check_window(window_s)
    stream = chosen_stream(meta, stream_id)
    _check_stream(stream, limits, is_custom)
    picked = picked_channels(stream, channels) if channels else default_channels(stream)
    if not picked:
        raise XdfError("the stream has no channels")
    if int(stream.get("sample_count") or 0) > MAX_SAMPLES:
        raise _too_long(MAX_SAMPLES)

    report = {}
    signal = _Signal(meta, stream, *read_channels(path, stream, picked, report=report))
    segments = Segments(meta, marker_stream_id, events, exclude)
    spectra = _Spectra(signal, segments.left_out, window_s, limits, is_custom)
    cuts = [0, *signal.index_of(segments.starts), len(signal.t)]
    names, own_names = channel_names(stream), {band["key"]: band.get("name", "") for band in bands or []}
    return {
        "stream": {"id": stream["id"], "name": stream.get("name"), "type": stream.get("type"),
                   "nominal_srate": signal.srate, "channel_count": int(stream["channel_count"]), "channels": names},
        "picked": picked,
        "labels": [names[index] for index in picked],
        "bands": [{"key": key, "name": own_names.get(key, ""), "low": low, "high": high} for key, low, high in limits],
        "custom_bands": is_custom,
        "window_s": window_s,
        "resolution_hz": round(spectra.resolution, 4),
        "unit": "µV²" if str(stream.get("type") or "").upper() == "EEG" else "",
        "start_s": round(signal.start_s, 4),
        "end_s": round(signal.end_s, 4),
        **segments.streams(),
        "segments": segments.rows(signal.start_s, signal.end_s, lambda i: spectra.describe(cuts[i], cuts[i + 1])),
        "segments_truncated": False,
        "missing_samples": missing_samples(stream, report),
        "whole": {"start_s": round(signal.start_s, 4), "end_s": round(signal.end_s, 4),
                  **spectra.describe(0, len(signal.t))},
    }


def events_key(events) -> str:
    return fingerprint(sorted((event.get("lsl_time"), str(event.get("trigger_value", "")), event.get("message") or "")
                              for event in events))


def meta_key(meta: dict) -> str:
    return fingerprint([meta.get("start_timestamp"), marker_streams(meta)])


def cached_band_power(cache_dir, path: str, meta: dict, stream_id, channels=None, marker_stream_id=None,
                      events=(), window_s=DEFAULT_WINDOW_S, bands=None, exclude=None) -> dict:
    params = {
        "v": VERSION, "stream": str(stream_id), "channels": [str(channel) for channel in channels or []],
        "markers": str(marker_stream_id or ""), "window": str(window_s or DEFAULT_WINDOW_S),
        "events": events_key(events), "meta": meta_key(meta),
    }
    if bands:
        params["bands"] = [[band["key"], band.get("name", ""), float(band["low"]), float(band["high"])] for band in bands]
    if exclude:
        params["exclude"] = [exclude["text"].casefold(), float(exclude["buffer"])]
    return cached(cache_dir, "bands", path, params,
                  lambda: band_power(path, meta, stream_id, channels=channels, marker_stream_id=marker_stream_id,
                                     events=events, window_s=window_s, bands=bands, exclude=exclude))


def bands_csv(result: dict, delimiter: str = ";") -> str:
    keys = [band["key"] for band in result.get("bands") or []] or list(BAND_KEYS)
    header = (["segment", "marker", "label", "start_s", "end_s", "samples", "windows", "channel"]
              + [f"abs_{key}" for key in keys] + [f"rel_{key}" for key in keys])
    parts = [(seg["index"], seg["marker"], seg["label"], seg) for seg in result["segments"]]
    parts.append(("all", None, "", result["whole"]))
    return csv_text(header, (
        [index, marker, label, seg["start_s"], seg["end_s"], seg["samples"], seg["windows"], channel,
         *(seg["absolute"][j] or [None] * len(keys)), *(seg["relative"][j] or [None] * len(keys))]
        for index, marker, label, seg in parts for j, channel in enumerate(result["labels"])), delimiter)
