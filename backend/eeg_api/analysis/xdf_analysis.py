#!/usr/bin/env python3
from __future__ import annotations

import argparse
import bisect
import csv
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
LONGEST_HOLD_S = 3.0
SHORTEST_HOLD_S = 1e-9
MICROVOLTS = {"v": 1e6, "volt": 1e6, "volts": 1e6, "mv": 1e3, "millivolt": 1e3, "millivolts": 1e3, "nv": 1e-3, "nanovolt": 1e-3,
              "nanovolts": 1e-3}
PULSE_LABEL = re.compile(r"heart|herz|puls|(?<![a-z])(?:hr|bpm|rr)(?![a-z])", re.I)
OWN_MARKERS = "eegframework-markers"


def find_xdf_files(paths) -> list[Path]:
    found = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            found.extend(sorted(entry for entry in path.rglob("*") if entry.suffix.lower() == ".xdf"))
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
    labels, units = [], []
    try:
        for channel in info["desc"][0]["channels"][0]["channel"]:
            labels.append(_first(channel, "label"))
            units.append(str(_first(channel, "unit")).strip().lower())
    except (KeyError, IndexError, TypeError):
        pass
    count = int(float(_first(info, "channel_count", 0) or 0))
    if len(labels) != count:
        labels = [f"ch{i + 1}" for i in range(count)]
    return {
        "name": _first(info, "name"), "type": _first(info, "type"),
        "channel_count": count, "nominal_srate": float(_first(info, "nominal_srate", 0) or 0),
        "channel_format": _first(info, "channel_format"), "source_id": _first(info, "source_id"),
        "labels": labels, "units": [*units, *[""] * count][:count],
    }


def is_marker_stream(stream: dict) -> bool:
    return stream_info(stream)["channel_format"] == "string"


def markers_of(streams: list) -> list[tuple[float, str, str]]:
    marker_streams = [stream for stream in streams if is_marker_stream(stream)]
    own = [stream for stream in marker_streams if str(stream_info(stream)["source_id"]).startswith(OWN_MARKERS)]
    result = []
    for stream in own or marker_streams:
        name = stream_info(stream)["name"]
        for t, row in zip(stream.get("time_stamps", []), stream.get("time_series", [])):
            values = [row] if isinstance(row, str) else row
            result.append((float(t), str(values[0]) if len(values) else "", name))
    result.sort(key=lambda marker: marker[0])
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


def values_of(stream: dict):
    info = stream_info(stream)
    values = np.asarray(stream["time_series"], dtype=float).reshape(len(stream["time_stamps"]), -1)
    kind = info["type"].casefold()
    if kind == "eeg":
        return values * np.array([MICROVOLTS.get(unit, 1.0) for unit in info["units"]])
    if "heart" in kind or kind in ("hr", "bpm"):
        pulse = np.array([bool(PULSE_LABEL.search(str(label))) for label in info["labels"]], dtype=bool)
        pulse[:1] |= not pulse.any()
        return np.where((values > 0) | ~pulse, values, np.nan)
    return values


def hold_seconds(stamps):
    if len(stamps) < 2:
        return np.ones(len(stamps))
    until_next = np.diff(stamps)
    return np.clip(np.append(until_next, until_next[-1]), SHORTEST_HOLD_S, LONGEST_HOLD_S)


def segment_means(timestamps, values, marker_times, srate=0.0) -> list[dict]:
    if not len(timestamps):
        return []
    stamps, samples = np.asarray(timestamps, dtype=float), np.asarray(values, dtype=float)
    samples = samples.reshape(len(stamps), -1)
    weights = np.ones(len(stamps))
    if srate <= 0:
        order = np.argsort(stamps, kind="stable")
        stamps, samples = stamps[order], samples[order]
        weights = hold_seconds(stamps)
    marker_times = sorted(float(moment) for moment in marker_times)
    bounds = [float(stamps[0]), *marker_times, float(stamps[-1])]
    edges = [0, *(int(place) for place in np.searchsorted(stamps, marker_times, side="left")), len(stamps)]
    segments = []
    for index, (begin, end) in enumerate(zip(edges[:-1], edges[1:])):
        segments.append({"index": index, "start_s": bounds[index], "end_s": bounds[index + 1], "samples": end - begin,
                         "mean": [_weighted_mean(column, weights[begin:end]) for column in samples[begin:end].T]})
    return segments


def _weighted_mean(column, weights):
    given = ~np.isnan(column)
    return float(np.average(column[given], weights=weights[given])) if given.any() else None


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
    data = values_of(stream).T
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


class Tables:

    def __init__(self, export_root: Path):
        self.export_root = export_root
        self.labels = presentation_labels(export_root)
        self.streams, self.markers, self.segments = [], [], []

    def add(self, path: Path, streams: list, markers: list) -> None:
        file = str(path.relative_to(self.export_root)) if path.is_relative_to(self.export_root) else str(path)
        origin = min((float(stream["time_stamps"][0]) for stream in streams if len(stream.get("time_stamps", []))), default=0.0)
        for moment, value, stream_name in markers:
            label = label_for(moment, value, self.labels)
            self.markers.append([file, stream_name, _time(moment - origin), value, label])
        for stream in streams:
            self._add_stream(file, stream, markers, origin)

    def _add_stream(self, file: str, stream: dict, markers: list, origin: float) -> None:
        info, stamps = stream_info(stream), stream.get("time_stamps", [])
        duration = float(stamps[-1]) - float(stamps[0]) if len(stamps) > 1 else 0.0
        self.streams.append([file, info["name"], info["type"], info["channel_count"], _fmt(info["nominal_srate"]),
                             len(stamps), _time(duration)])
        if info["channel_format"] == "string" or not len(stamps):
            return
        for segment in segment_means(stamps, values_of(stream), [moment for moment, _value, _name in markers],
                                     info["nominal_srate"]):
            value = label = ""
            if segment["index"]:
                moment, value, _name = markers[segment["index"] - 1]
                label = label_for(moment, value, self.labels)
            start, end = _time(segment["start_s"] - origin), _time(segment["end_s"] - origin)
            for channel, mean in zip(info["labels"], segment["mean"]):
                self.segments.append([file, info["name"], segment["index"], value, label, start, end, segment["samples"],
                                      channel, _fmt(mean)])

    def write(self, out: Path) -> None:
        _write(out / "streams.csv", ["file", "stream", "type", "channels", "nominal_srate", "samples", "duration_s"],
               self.streams)
        _write(out / "markers.csv", ["file", "marker_stream", "time_s", "value", "label"], self.markers)
        _write(out / "segment_means.csv", ["file", "stream", "segment", "marker", "label", "start_s", "end_s",
                                           "samples", "channel", "mean"], self.segments)


def analyse(files, out: Path, export_root: Path, fif: bool = False, loader=load) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    tables, fif_written = Tables(export_root), 0
    for path in files:
        try:
            streams = loader(path)
        except Exception as exc:
            print(f"! {path}: {exc}", file=sys.stderr)
            continue
        markers = markers_of(streams)
        tables.add(path, streams, markers)
        for stream in streams if fif else []:
            info = stream_info(stream)
            if info["type"].upper() == "EEG" and len(stream.get("time_stamps", [])):
                fif_written += to_fif(stream, markers, out / f"{_safe(path.stem)}_{_safe(info['name'])}_raw.fif")
    tables.write(out)
    return {"files": len(files), "streams": len(tables.streams), "markers": len(tables.markers),
            "segment_rows": len(tables.segments), "fif": fif_written}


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
