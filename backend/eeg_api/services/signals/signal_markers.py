from __future__ import annotations

import bisect
import re

from eeg_api.services.signals.xdf import OWN_MARKERS, XdfError

LABEL_TOLERANCE_S = 0.001
MAX_EXCLUDE_BUFFER_S = 30.0
DEFAULT_EXCLUDE_BUFFER_S = 1.0
_END_WORDS = re.compile(r"\b(ende|end|stopp?)\b", re.IGNORECASE)


class Segments:

    def __init__(self, meta: dict, marker_stream_id=None, events=(), exclude=None):
        self.meta = meta
        self.exclude = exclude
        self.marker_stream = marker_stream(meta, marker_stream_id)
        self.all_markers = placed_markers(self.marker_stream, events)
        self.markers, self.left_out = split_disturbances(self.all_markers, exclude)
        self.starts = [marker["rel"] for marker in self.markers]

    def __len__(self) -> int:
        return len(self.markers) + 1

    def rows(self, start_s: float, end_s: float, values_of) -> list[dict]:
        bounds = [start_s, *self.starts, end_s]
        rows = []
        for index, marker in enumerate([None, *self.markers]):
            begin, end = bounds[index], bounds[index + 1]
            row = {"index": index, "marker": marker["value"] if marker else None,
                   "label": marker.get("label", "") if marker else "",
                   "start_s": round(begin, 4), "end_s": round(end, 4), **values_of(index)}
            if self.exclude:
                row["excluded_s"] = round(excluded_seconds(self.left_out, begin, end), 4)
            rows.append(row)
        return rows

    def streams(self) -> dict:
        chosen = self.marker_stream
        return {
            "marker_stream": {"id": chosen["id"], "name": chosen.get("name")} if chosen else None,
            "marker_streams": [{"id": stream["id"], "name": stream.get("name")} for stream in marker_streams(self.meta)],
        }


def marker_streams(meta: dict) -> list[dict]:
    return [stream for stream in meta.get("streams") or [] if stream.get("channel_format") == "string"]


def is_foreign(stream: dict) -> bool:
    return not str(stream.get("source_id", "")).startswith(OWN_MARKERS)


def marker_stream(meta: dict, marker_stream_id) -> dict | None:
    candidates = marker_streams(meta)
    if marker_stream_id in (None, ""):
        return min(candidates, key=is_foreign, default=None)
    try:
        wanted = int(marker_stream_id)
    except (TypeError, ValueError):
        raise XdfError(f"invalid marker stream '{marker_stream_id}'")
    found = next((candidate for candidate in candidates if candidate.get("id") == wanted), None)
    if found is None:
        raise XdfError(f"stream {wanted} is not a marker stream of this file")
    return found


def placed_markers(stream: dict | None, events=()) -> list[dict]:
    markers = [dict(marker) for marker in (stream or {}).get("markers", []) if marker.get("rel") is not None]
    markers.sort(key=lambda marker: marker["rel"])
    label_markers(markers, events)
    return markers


def label_markers(markers: list[dict], events) -> None:
    logged = sorted((event["lsl_time"], str(event.get("trigger_value", "")), event.get("message") or "", event.get("run_id"))
                    for event in events if event.get("lsl_time") is not None)
    times = [entry[0] for entry in logged]
    for marker in markers:
        t = marker.get("t")
        if t is None:
            continue
        i = bisect.bisect_left(times, t - LABEL_TOLERANCE_S)
        while i < len(logged) and logged[i][0] <= t + LABEL_TOLERANCE_S:
            if logged[i][1] == str(marker.get("value")):
                marker["label"], marker["run"] = logged[i][2:]
                break
            i += 1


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
    kept, disturbances, wanted = [], [], exclude["text"].casefold()
    for marker in markers:
        (disturbances if _names_disturbance(marker, wanted) else kept).append(marker)
    return kept, _merged(_windows(disturbances, exclude["buffer"]))


def _names_disturbance(marker: dict, wanted: str) -> bool:
    in_label = wanted in str(marker.get("label") or "").casefold()
    return in_label or str(marker.get("value", "")).strip().casefold() == wanted


def _windows(disturbances: list[dict], buffer_s: float) -> list[tuple[float, float]]:
    windows, begin = [], None
    for marker in disturbances:
        at = marker["rel"]
        if _END_WORDS.search(str(marker.get("label") or "")):
            windows.append(((at if begin is None else begin) - buffer_s, at + buffer_s))
            begin = None
            continue
        if begin is not None:
            windows.append((begin - buffer_s, begin + buffer_s))
        begin = at
    if begin is not None:
        windows.append((begin - buffer_s, begin + buffer_s))
    return windows


def _merged(windows: list[tuple[float, float]]) -> list[tuple[float, float]]:
    merged = []
    for low, high in sorted(windows):
        if merged and low <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], high))
        else:
            merged.append((low, high))
    return merged


def excluded_seconds(windows, start_s: float, end_s: float) -> float:
    return sum(max(0.0, min(high, end_s) - max(low, start_s)) for low, high in windows)
