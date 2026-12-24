#!/usr/bin/env python3
from __future__ import annotations

import argparse
import bisect
import csv
import math
import re
import sys
from pathlib import Path

try:
    import numpy as np
except ImportError:                     # pragma: no cover
    np = None

HERE = Path(__file__).resolve().parent
EXPORT_ROOT = HERE.parent
LABEL_TOLERANCE_S = 0.005
OWN_MARKERS = "eegframework-markers"


def find_xdf_files(paths) -> list[Path]:
    found = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            found.extend(sorted(p for p in path.rglob("*") if p.suffix.lower() == ".xdf"))
        elif path.suffix.lower() == ".xdf" and path.is_file():
            found.append(path)
    unique = []
    for path in found:
        if path not in unique:
            unique.append(path)
    return unique


def load(path: Path):
    import pyxdf
    streams, _header = pyxdf.load_xdf(str(path), synchronize_clocks=True, dejitter_timestamps=True)
    return streams


def _first(info: dict, key: str, default=""):
    value = info.get(key, [default])
    if isinstance(value, list):
        value = value[0] if value else default
    return default if value is None else value


def stream_info(stream: dict) -> dict:
    info = stream.get("info", {})
    labels = []
    try:
        for channel in info["desc"][0]["channels"][0]["channel"]:
            labels.append(_first(channel, "label"))
    except (KeyError, IndexError, TypeError):
        pass
    count = int(float(_first(info, "channel_count", 0) or 0))
    if len(labels) != count:
        labels = [f"ch{i + 1}" for i in range(count)]
    return {
        "name": _first(info, "name"), "type": _first(info, "type"),
        "channel_count": count, "nominal_srate": float(_first(info, "nominal_srate", 0) or 0),
        "channel_format": _first(info, "channel_format"), "source_id": _first(info, "source_id"),
        "labels": labels,
    }


def is_marker_stream(stream: dict) -> bool:
    return stream_info(stream)["channel_format"] == "string"


def markers_of(streams: list) -> list[tuple[float, str, str]]:
    marker_streams = [s for s in streams if is_marker_stream(s)]
    own = [s for s in marker_streams if str(stream_info(s)["source_id"]).startswith(OWN_MARKERS)]
    result = []
    for stream in own or marker_streams:
        name = stream_info(stream)["name"]
        for t, row in zip(stream.get("time_stamps", []), stream.get("time_series", [])):
            value = row if isinstance(row, str) else (row[0] if len(row) else "")
            result.append((float(t), str(value), name))
    result.sort(key=lambda m: m[0])
    return result


def _plain(text: str) -> str:
    return text[1:] if re.match(r"''*[=+\-@]", text) else text


def presentation_labels(export_root: Path) -> list[tuple[float, str, str]]:
    path = export_root / "markers.csv"
    if not path.is_file():
        return []
    labels = []
    with open(path, encoding="utf-8-sig", newline="") as handle:
        sample = handle.read(2048)
        handle.seek(0)
        delimiter = ";" if sample.count(";") >= sample.count(",") else ","
        for row in csv.DictReader(handle, delimiter=delimiter):
            try:
                lsl_time = float((row.get("lsl_time") or "").replace(",", "."))
            except ValueError:
                continue
            message = row.get("message") or ""
            labels.append((lsl_time, _plain(row.get("trigger_value") or ""), _plain(message)))
    labels.sort()
    return labels


def label_for(t: float, value: str, labels) -> str:
    times = [lt for lt, _, _ in labels]
    i = bisect.bisect_left(times, t - LABEL_TOLERANCE_S)
    while i < len(labels) and labels[i][0] <= t + LABEL_TOLERANCE_S:
        if labels[i][1] == value:
            return labels[i][2]
        i += 1
    return ""


def segment_means(timestamps, values, marker_times) -> list[dict]:
    marker_times = sorted(float(t) for t in marker_times)
    n = len(timestamps)
    if n == 0:
        return []
    start, end = float(timestamps[0]), float(timestamps[-1])
    bounds = [start] + marker_times + [end]
    segments = []
    if np is not None:
        ts = np.asarray(timestamps, dtype=float)
        data = np.asarray(values, dtype=float)
        if data.ndim == 1:
            data = data[:, None]
        cut = np.searchsorted(ts, marker_times, side="left")
        edges = [0] + [int(c) for c in cut] + [n]
        for i in range(len(edges) - 1):
            part = data[edges[i]:edges[i + 1]]
            counts = np.sum(~np.isnan(part), axis=0) if len(part) else np.zeros(data.shape[1], dtype=int)
            with np.errstate(invalid="ignore", divide="ignore"):
                sums = np.nansum(part, axis=0) if len(part) else np.zeros(data.shape[1])
                means = [float(s / c) if c else None for s, c in zip(sums, counts)]
            segments.append({"index": i, "start_s": bounds[i], "end_s": bounds[i + 1],
                             "samples": int(edges[i + 1] - edges[i]), "mean": means})
        return segments
    rows = [list(r) if isinstance(r, (list, tuple)) else [r] for r in values]
    width = len(rows[0]) if rows else 0
    sums = [[0.0] * width for _ in range(len(marker_times) + 1)]
    counts = [[0] * width for _ in range(len(marker_times) + 1)]
    sizes = [0] * (len(marker_times) + 1)
    for t, row in zip(timestamps, rows):
        seg = bisect.bisect_right(marker_times, float(t))
        sizes[seg] += 1
        for c, v in enumerate(row):
            v = float(v)
            if not math.isnan(v):
                sums[seg][c] += v
                counts[seg][c] += 1
    for i in range(len(marker_times) + 1):
        segments.append({"index": i, "start_s": bounds[i], "end_s": bounds[i + 1], "samples": sizes[i],
                         "mean": [sums[i][c] / counts[i][c] if counts[i][c] else None for c in range(width)]})
    return segments


def _fmt(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.6g}".replace(".", ",")
    return str(value)


def _time(value) -> str:
    return f"{value:.4f}".replace(".", ",")


def _safe(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", text).strip("_") or "stream"


def to_fif(stream: dict, markers, target: Path) -> bool:
    try:
        import mne
    except ImportError:
        return False
    info = stream_info(stream)
    if info["nominal_srate"] <= 0:
        return False
    data = np.asarray(stream["time_series"], dtype=float).T
    if info["type"].upper() == "EEG":
        data = data * 1e-6
    raw = mne.io.RawArray(data, mne.create_info(info["labels"], info["nominal_srate"],
                                                ch_types="eeg" if info["type"].upper() == "EEG" else "misc"),
                          verbose="error")
    stamps = np.asarray(stream["time_stamps"], dtype=float)
    inside = [(t, value) for t, value, _ in markers if stamps[0] <= t <= stamps[-1]]
    onsets = [int(np.searchsorted(stamps, t)) / info["nominal_srate"] for t, _ in inside]
    descriptions = [value for _, value in inside]
    if onsets:
        raw.set_annotations(mne.Annotations(onsets, [0.0] * len(onsets), descriptions))
    raw.save(str(target), overwrite=True, verbose="error")
    return True


def analyse(files, out: Path, export_root: Path, fif: bool = False, loader=load) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    labels = presentation_labels(export_root)
    stream_rows, marker_rows, segment_rows = [], [], []
    fif_written = 0
    for path in files:
        try:
            streams = loader(path)
        except Exception as exc:
            print(f"! {path}: {exc}", file=sys.stderr)
            continue
        starts = [float(s["time_stamps"][0]) for s in streams if len(s.get("time_stamps", []))]
        origin = min(starts) if starts else 0.0
        markers = markers_of(streams)
        rel_name = str(path.relative_to(export_root)) if path.is_relative_to(export_root) else str(path)
        for t, value, stream_name in markers:
            marker_rows.append([rel_name, stream_name, _time(t - origin), value, label_for(t, value, labels)])
        for stream in streams:
            info = stream_info(stream)
            ts = stream.get("time_stamps", [])
            duration = float(ts[-1]) - float(ts[0]) if len(ts) > 1 else 0.0
            stream_rows.append([rel_name, info["name"], info["type"], info["channel_count"],
                                _fmt(info["nominal_srate"]), len(ts), _time(duration)])
            if info["channel_format"] == "string" or not len(ts):
                continue
            for seg in segment_means(ts, stream["time_series"], [t for t, _, _ in markers]):
                marker = markers[seg["index"] - 1] if seg["index"] else None
                for label, mean in zip(info["labels"], seg["mean"]):
                    segment_rows.append([
                        rel_name, info["name"], seg["index"], marker[1] if marker else "",
                        label_for(marker[0], marker[1], labels) if marker else "",
                        _time(seg["start_s"] - origin), _time(seg["end_s"] - origin), seg["samples"], label, _fmt(mean),
                    ])
            if fif and np is not None and info["type"].upper() == "EEG":
                target = out / f"{_safe(path.stem)}_{_safe(info['name'])}_raw.fif"
                if to_fif(stream, markers, target):
                    fif_written += 1
    _write(out / "streams.csv", ["file", "stream", "type", "channels", "nominal_srate", "samples", "duration_s"],
           stream_rows)
    _write(out / "markers.csv", ["file", "marker_stream", "time_s", "value", "label"], marker_rows)
    _write(out / "segment_means.csv", ["file", "stream", "segment", "marker", "label", "start_s", "end_s",
                                       "samples", "channel", "mean"], segment_rows)
    return {"files": len(files), "streams": len(stream_rows), "markers": len(marker_rows),
            "segment_rows": len(segment_rows), "fif": fif_written}


def _write(path: Path, header, rows) -> None:
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(header)
        writer.writerows(rows)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Segment means, markers and stream list of XDF recordings.")
    parser.add_argument("paths", nargs="*", help="XDF files or folders (default: files/ of the export)")
    parser.add_argument("--out", default=str(HERE / "results"), help="result folder (default: analysis/results)")
    parser.add_argument("--fif", action="store_true", help="also save EEG streams as MNE .fif (needs mne)")
    args = parser.parse_args(argv)
    files = find_xdf_files(args.paths or [EXPORT_ROOT / "files"])
    if not files:
        print("No .xdf files found.")
        return 1
    try:
        import pyxdf  # noqa: F401
    except ImportError:
        print("pyxdf is missing: pip install pyxdf numpy")
        return 2
    result = analyse(files, Path(args.out), EXPORT_ROOT, fif=args.fif)
    print(f"{result['files']} file(s), {result['streams']} streams, {result['markers']} markers -> {args.out}")
    if args.fif and not result["fif"]:
        print("No .fif written (mne missing or no EEG stream): pip install mne")
    return 0


if __name__ == "__main__":
    sys.exit(main())
