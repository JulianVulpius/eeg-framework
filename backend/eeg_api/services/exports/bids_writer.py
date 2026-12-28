from __future__ import annotations

import bisect
import gzip
import json
import math
import re
import struct

from eeg_api.services.signals.xdf import FOLLOWS, STAMPED, XdfError, common_time, sample_places, varlen
from eeg_api.services.signals.xdf_samples import FORMAT_CODES, find_gaps, missing_samples, np, sample_blocks

BIDS_VERSION = "1.10.0"
POWER_LINE_HZ = 50
IRREGULAR_PHYSIO_HZ = 1.0
NA = "n/a"

_MISC_RULES = (
    (re.compile(r"^(acc|accel)", re.I), "g"),
    (re.compile(r"^(gyr|gyro)", re.I), "deg/s"),
    (re.compile(r"^(bat|battery)", re.I), "%"),
    (re.compile(r"^(cnt\b|count|counter|valid|validation|sample|index)", re.I), NA),
)
_TRIGGER = re.compile(r"^(trig|trigger|marker|stim|sti\b|status)", re.I)
_GENERIC_NAME = re.compile(r"^\s*(eeg|ch|chan|channel|ex|e)?[\s_-]*\d+\s*$", re.I)
_STATUS = {"GOOD": "good", "OK": "good"}


def bids_label(text, fallback: str = "x") -> str:
    value = re.sub(r"[^A-Za-z0-9]", "", str(text or ""))
    return value or fallback


def unique_label(base: str, used: set, extra) -> str:
    label = base
    if label in used:
        label = f"{base}{bids_label(extra, '2')}"
        n = 2
        while label in used:
            label = f"{base}{bids_label(extra, '')}{n}"
            n += 1
    used.add(label)
    return label


def channel_kind(name: str, stream_type: str = "EEG") -> tuple[str, str]:
    for pattern, unit in _MISC_RULES:
        if pattern.search(name or ""):
            return "MISC", unit
    if _TRIGGER.search(name or ""):
        return "TRIG", NA
    if str(stream_type).upper() in ("EEG", ""):
        return "EEG", "uV"
    return "MISC", NA


def channel_names(stream_labels: list, count: int, setup_names: list | None = None) -> list[str]:
    labels = [str(stream_labels[i]).strip() if i < len(stream_labels or []) and stream_labels[i] else ""
              for i in range(count)]
    setup = [str(n) for n in (setup_names or []) if str(n).strip()]
    result = []
    used = set()
    next_setup = 0
    for i, label in enumerate(labels):
        kind, _unit = channel_kind(label)
        if (not label or _GENERIC_NAME.match(label)) and kind == "EEG" and next_setup < len(setup):
            label = setup[next_setup]
            next_setup += 1
        elif kind == "EEG" and label and next_setup < len(setup) and label == setup[next_setup]:
            next_setup += 1
        label = label or f"ch{i + 1}"
        unique, n = label, 2
        while unique in used:
            unique, n = f"{label}_{n}", n + 1
        used.add(unique)
        result.append(unique)
    return result


def channel_status(name: str, final_channels: dict | None) -> tuple[str, str]:
    if not final_channels or name not in final_channels:
        return NA, NA
    raw = str(final_channels.get(name) or "").strip()
    if not raw:
        return NA, NA
    status = _STATUS.get(raw.upper(), "bad")
    return status, (NA if status == "good" else f"device setup: {raw}")


def tsv(header: list[str], rows) -> bytes:
    def cell(value):
        if value is None or value == "":
            return NA
        if isinstance(value, float):
            return NA if math.isnan(value) else repr(round(value, 6))
        return str(value).replace("\t", " ").replace("\n", " ")
    lines = ["\t".join(header)] + ["\t".join(cell(v) for v in row) for row in rows]
    return ("\n".join(lines) + "\n").encode("utf-8")


def json_bytes(data: dict) -> bytes:
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _relative(stream: dict, origin: float | None):
    if origin is None:
        origin = common_time(stream, stream.get("first_timestamp") or 0.0)
    return lambda times: common_time(stream, times) - origin


def read_markers(path: str, stream: dict) -> list[dict]:
    rate = stream.get("nominal_srate") or 0
    step = 1.0 / rate if rate > 0 else 0.0
    markers, last = [], None
    with open(path, "rb") as handle:
        for offset, length in sample_places(path, stream["id"]):
            handle.seek(offset)
            for moment, values in _text_samples(handle.read(length), int(stream.get("channel_count") or 1)):
                if moment is None:
                    if last is None:
                        continue
                    moment = last + step
                last = moment
                markers.append({"t": moment, "value": " | ".join(values)})
    return markers


def _text_samples(content: bytes, channels: int):
    try:
        count, at = varlen(content, 0)
        for _ in range(count):
            flag, moment = content[at], None
            at += 1
            if flag == STAMPED:
                moment = struct.unpack_from("<d", content, at)[0]
                at += 8
            elif flag != FOLLOWS:
                raise XdfError(f"invalid timestamp field ({flag})")
            values = []
            for _channel in range(channels):
                size, at = varlen(content, at)
                values.append(content[at:at + size].decode("utf-8", errors="replace"))
                at += size
            yield moment, values
    except (struct.error, IndexError):
        return


def float_blocks(path: str, stream: dict, report: dict):
    if stream.get("channel_format") not in FORMAT_CODES:
        raise XdfError(f"stream {stream.get('id')}: format {stream.get('channel_format')} cannot be exported as numbers")
    for times, values in sample_blocks(path, stream, report=report):
        yield times, np.ascontiguousarray(values, dtype="<f4")


def _bv_text(value) -> str:
    return str(value).replace("\r", " ").replace("\n", " ").replace(",", r"\1")


def vhdr_text(data_file: str, marker_file: str, names: list[str], units: list[str], srate: float) -> str:
    interval_us = 1e6 / srate
    lines = [
        "Brain Vision Data Exchange Header File Version 1.0",
        "; Data created by the EEG Framework (BIDS export)",
        "",
        "[Common Infos]",
        "Codepage=UTF-8",
        f"DataFile={data_file}",
        f"MarkerFile={marker_file}",
        "DataFormat=BINARY",
        "; Data orientation: MULTIPLEXED=ch1,pt1, ch2,pt1 ...",
        "DataOrientation=MULTIPLEXED",
        f"NumberOfChannels={len(names)}",
        "; Sampling interval in microseconds",
        f"SamplingInterval={interval_us:.10g}",
        "",
        "[Binary Infos]",
        "BinaryFormat=IEEE_FLOAT_32",
        "",
        "[Channel Infos]",
        "; Each entry: Ch<Channel number>=<Name>,<Reference channel name>,<Resolution in \"Unit\">,<Unit>",
    ]
    for i, (name, unit) in enumerate(zip(names, units), start=1):
        bv_unit = {"uV": "µV"}.get(unit, unit)
        lines.append(f"Ch{i}={_bv_text(name)},,1,{bv_unit}")
    return "\n".join(lines) + "\n"


def vmrk_text(data_file: str, events: list[dict]) -> str:
    lines = [
        "Brain Vision Data Exchange Marker File, Version 1.0",
        "",
        "[Common Infos]",
        "Codepage=UTF-8",
        f"DataFile={data_file}",
        "",
        "[Marker Infos]",
        "; Each entry: Mk<Marker number>=<Type>,<Description>,<Position in data points>,",
        "; <Size in data points>, <Channel number (0 = marker is related to all channels)>",
        "Mk1=New Segment,,1,1,0",
    ]
    for i, event in enumerate(events, start=2):
        lines.append(f"Mk{i}=Stimulus,{_bv_text(event['value'])},{event['sample'] + 1},1,0")
    return "\n".join(lines) + "\n"


def place_events(markers: list[dict], times: list[float], srate: float) -> tuple[list[dict], int]:
    events = []
    skipped = 0
    if not times:
        return events, len(markers)
    first, last = times[0], times[-1]
    tolerance = 1.0 / srate if srate > 0 else 0.0
    for marker in sorted(markers, key=lambda entry: entry["rel"]):
        rel = marker["rel"]
        if rel < first - tolerance or rel > last + tolerance:
            skipped += 1
            continue
        i = bisect.bisect_left(times, rel)
        if i >= len(times) or (i > 0 and rel - times[i - 1] <= times[i] - rel):
            i -= 1
        events.append({"onset": round(i / srate, 6) if srate > 0 else round(rel - first, 6), "sample": i,
                       "value": marker["value"],
                       "label": marker.get("label") or "", "stream": marker.get("stream") or ""})
    return events, skipped


def events_files(events: list[dict]) -> tuple[bytes, bytes]:
    rows = []
    for event in events:
        label = event["label"] or f"marker {event['value']}"
        rows.append([f"{event['onset']:.6f}", NA, label, event["value"], event["sample"], event["stream"] or NA])
    data = tsv(["onset", "duration", "trial_type", "value", "sample", "marker_stream"], rows)
    sidecar = json_bytes({
        "onset": {"Description": "Position of the marker in the EEG file in seconds (sample / SamplingFrequency).",
                  "Units": "s"},
        "duration": {"Description": "Not recorded (markers are points in time). In a presentation a stimulus lasts "
                                    "from 'Start: name' to 'End: name', other markers can lie in between."},
        "trial_type": {"Description": "Text of the presentation log for this marker (e.g. the stimulus), "
                                      "otherwise 'marker <value>'."},
        "value": {"Description": "Marker value in the recording (trigger code)."},
        "sample": {"Description": "Index of the nearest EEG sample (0 = first sample of the file)."},
        "marker_stream": {"Description": "Name of the marker stream or marker channel the marker comes from."},
    })
    return data, sidecar


def write_eeg(open_entry, prefix: str, path: str, stream: dict, origin, names: list[str],
              markers: list[dict], final_channels: dict | None = None, info: dict | None = None) -> dict:
    srate = float(stream.get("nominal_srate") or 0)
    if srate <= 0:
        raise XdfError(f"stream {stream.get('name')}: EEG without a fixed sampling rate cannot be exported")
    report = {}
    moments = _write_samples(open_entry, f"{prefix}_eeg.eeg", path, stream, origin, report)
    times = moments.tolist()
    events, outside = place_events(markers, times, srate)
    kinds = [channel_kind(name, stream.get("type", "EEG")) for name in names]
    stem = prefix.rsplit("/", 1)[-1]
    header = vhdr_text(f"{stem}_eeg.eeg", f"{stem}_eeg.vmrk", names, [unit for _kind, unit in kinds], srate)
    channels = [[name, kind, unit, srate, *channel_status(name, final_channels)] for name, (kind, unit) in zip(names, kinds)]
    events_table, events_sidecar = events_files(events)
    for ending, content in (
        ("eeg.vhdr", header.encode("utf-8")),
        ("eeg.vmrk", vmrk_text(f"{stem}_eeg.eeg", events).encode("utf-8")),
        ("channels.tsv", tsv(["name", "type", "units", "sampling_frequency", "status", "status_description"], channels)),
        ("eeg.json", json_bytes(_eeg_sidecar(stream, srate, len(times), [kind for kind, _unit in kinds], info or {}))),
        ("events.tsv", events_table),
        ("events.json", events_sidecar),
    ):
        with open_entry(f"{prefix}_{ending}") as out:
            out.write(content)
    gaps = find_gaps(moments, srate)
    span = times[-1] - times[0]
    return {"samples": len(times), "start_rel": times[0], "duration_s": len(times) / srate, "events": len(events),
            "markers_outside": outside, "effective_srate": (len(times) - 1) / span if span > 0 else None, "gaps": len(gaps),
            "gap_seconds": round(sum(lost for _at, lost in gaps), 3), "missing": missing_samples(stream, report)}


def _write_samples(open_entry, name: str, path: str, stream: dict, origin, report: dict):
    relative, parts = _relative(stream, origin), []
    with open_entry(name) as out:
        for moments, values in float_blocks(path, stream, report):
            parts.append(relative(moments))
            out.write(values.tobytes())
    if not parts:
        raise XdfError(f"stream {stream.get('name')}: no samples")
    return np.concatenate(parts)


def _eeg_sidecar(stream: dict, srate: float, samples: int, kinds: list[str], info: dict) -> dict:
    sidecar = {
        "TaskName": info.get("task_name") or "task",
        "TaskDescription": info.get("task_description") or NA,
        "SamplingFrequency": srate,
        "EEGReference": info.get("reference") or NA,
        "PowerLineFrequency": POWER_LINE_HZ,
        "SoftwareFilters": NA,
        "HardwareFilters": NA,
        "EEGChannelCount": kinds.count("EEG"),
        "MiscChannelCount": kinds.count("MISC"),
        "TriggerChannelCount": kinds.count("TRIG"),
        "RecordingDuration": round(samples / srate, 6),
        "RecordingType": "continuous",
    }
    name = str(stream.get("name") or "")
    optional = {"Manufacturer": info.get("manufacturer"), "ManufacturersModelName": info.get("model"),
                "DeviceSerialNumber": name if name.upper().startswith("UN-") else ""}
    sidecar.update({key: value for key, value in optional.items() if value})
    recorded_as = f"{info['source'].upper()} file" if info.get("source") else "LSL / LabRecorder (XDF)"
    sidecar["SoftwareVersions"] = f"{recorded_as}, converted by the EEG Framework"
    return sidecar


def _between(before: float, after: float, share: float) -> float:
    if math.isnan(before) or math.isnan(after):
        return before if share < 0.5 else after
    return before + (after - before) * share


def resample(times: list[float], values: list[list[float]], start: float, end: float, rate: float):
    if not times:
        return []
    order = sorted(range(len(times)), key=times.__getitem__)
    times = [times[i] for i in order]
    values = [values[i] for i in order]
    steps = int(math.floor((end - start) * rate + 1e-9)) + 1
    result = []
    j = 0
    for k in range(max(steps, 0)):
        t = start + k / rate
        while j + 1 < len(times) and times[j + 1] < t:
            j += 1
        if t <= times[0]:
            result.append(list(values[0]))
        elif j + 1 >= len(times):
            result.append(list(values[-1]))
        else:
            t0, t1 = times[j], times[j + 1]
            w = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
            result.append([_between(a, b, w) for a, b in zip(values[j], values[j + 1])])
    return result


def write_physio(open_entry, prefix: str, path: str, stream: dict, origin, reference_rel: float | None,
                 recording_label: str, units: list[str] | None = None, originals: bool = True) -> dict:
    relative, report = _relative(stream, origin), {}
    times, rows = [], []
    for moments, block in float_blocks(path, stream, report):
        times.extend(relative(moments).tolist())
        rows.extend(block.tolist())
    if not times:
        return {"samples": 0}
    rate, start = float(stream.get("nominal_srate") or 0), times[0]
    irregular = rate <= 0
    if irregular:
        rate = IRREGULAR_PHYSIO_HZ
        start = math.ceil(min(times) * rate) / rate
        rows = resample(times, rows, start, max(times), rate)
    columns = _column_names(stream.get("channels") or [], int(stream["channel_count"]))
    sidecar = {
        "SamplingFrequency": rate,
        "StartTime": round(start - (reference_rel if reference_rel is not None else start), 6),
        "Columns": columns,
        "Description": f"Stream {stream.get('name')} ({stream.get('type')})" + _resampling_note(irregular, originals),
    }
    sidecar.update({column: {"Units": unit} for column, unit in zip(columns, units or []) if unit})
    name = f"{prefix}_recording-{recording_label}_physio"
    with open_entry(f"{name}.tsv.gz") as out:
        out.write(_zipped_table(rows))
    with open_entry(f"{name}.json") as out:
        out.write(json_bytes(sidecar))
    return {"samples": len(rows), "irregular": irregular, "missing": missing_samples(stream, report)}


def _column_names(labels: list, count: int) -> list[str]:
    columns = []
    for index in range(count):
        label = re.sub(r"[^A-Za-z0-9_]", "", str(labels[index] if index < len(labels) else "")) or f"ch{index + 1}"
        while label in columns:
            label += "x"
        columns.append(label)
    return columns


def _resampling_note(irregular: bool, originals: bool) -> str:
    if not irregular:
        return ""
    source = " (original values: XDF file in sourcedata/)" if originals else ""
    return f"; irregular samples, linearly interpolated onto a 1 Hz grid{source}"


def _digits(value: float) -> float:
    return round(value, 4) if abs(value) >= 1000 else float(f"{value:.7g}")


def _zipped_table(rows: list[list[float]]) -> bytes:
    lines = ("\t".join(NA if math.isnan(value) else repr(_digits(value)) for value in row) + "\n" for row in rows)
    return gzip.compress("".join(lines).encode("utf-8"), mtime=0)


def dataset_description(name: str) -> bytes:
    return json_bytes({
        "Name": name,
        "BIDSVersion": BIDS_VERSION,
        "DatasetType": "raw",
        "GeneratedBy": [{"Name": "EEG Framework", "Description": "BIDS export of recordings (XDF, CSV, BDF, EDF)"}],
    })
