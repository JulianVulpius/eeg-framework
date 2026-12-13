from __future__ import annotations

import array
import bisect
import gzip
import io
import json
import math
import re
import struct

from eeg_api.services.xdf import XdfError, _varlen
from eeg_api.services.xdf_data import FORMAT_CODES, sample_chunks

BIDS_VERSION = "1.10.0"
POWER_LINE_HZ = 50
IRREGULAR_PHYSIO_HZ = 1.0
NA = "n/a"

_MISC_RULES = (
    (re.compile(r"^(acc|accel)", re.I), "g"),
    (re.compile(r"^(gyr|gyro)", re.I), "deg/s"),
    (re.compile(r"^(bat|battery)", re.I), "%"),
    (re.compile(r"^(count|counter|valid|validation|sample|index)", re.I), NA),
)
_TRIGGER = re.compile(r"^(trig|trigger|marker|stim|status)", re.I)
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
            return NA if value != value else repr(round(value, 6))
        return str(value).replace("\t", " ").replace("\n", " ")
    lines = ["\t".join(header)] + ["\t".join(cell(v) for v in row) for row in rows]
    return ("\n".join(lines) + "\n").encode("utf-8")


def json_bytes(data: dict) -> bytes:
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _shift(stream: dict, origin: float | None) -> float:
    offset = stream.get("clock_offset_mean") or 0.0
    if origin is None:
        origin = (stream.get("first_timestamp") or 0.0) + offset
    return offset - origin


def read_markers(path: str, stream: dict) -> list[dict]:
    stream_id = stream["id"]
    channels = int(stream.get("channel_count") or 1)
    step = 1.0 / stream["nominal_srate"] if (stream.get("nominal_srate") or 0) > 0 else 0.0
    markers = []
    last = None
    with open(path, "rb") as handle:
        for offset, length in sample_chunks(path, stream_id):
            handle.seek(offset)
            content = handle.read(length)
            try:
                count, pos = _varlen(content, 0)
                for _ in range(count):
                    flag = content[pos]
                    pos += 1
                    if flag == 8:
                        ts = struct.unpack_from("<d", content, pos)[0]
                        pos += 8
                    elif flag == 0:
                        ts = (last + step) if last is not None else None
                    else:
                        raise XdfError(f"invalid timestamp field ({flag})")
                    values = []
                    for _c in range(channels):
                        size, pos = _varlen(content, pos)
                        values.append(content[pos:pos + size].decode("utf-8", errors="replace"))
                        pos += size
                    if ts is not None:
                        last = ts
                        markers.append({"t": ts, "value": values[0] if channels == 1 else " | ".join(values)})
            except (struct.error, IndexError):
                break
    return markers


def iter_samples(path: str, stream: dict):
    fmt = stream.get("channel_format")
    code = FORMAT_CODES.get(fmt)
    if code is None:
        raise XdfError(f"stream {stream.get('id')}: format {fmt} cannot be exported as numbers")
    n_channels = int(stream["channel_count"])
    value_size = struct.calcsize("<" + code) * n_channels
    unpack = struct.Struct("<" + code * n_channels).unpack_from
    as_float32 = fmt == "float32"
    pack = struct.Struct("<" + "f" * n_channels).pack
    step = 1.0 / stream["nominal_srate"] if (stream.get("nominal_srate") or 0) > 0 else 0.0
    unpack_ts = struct.Struct("<d").unpack_from
    last = stream.get("first_timestamp")
    first_sample = True
    with open(path, "rb") as handle:
        for offset, length in sample_chunks(path, stream["id"]):
            handle.seek(offset)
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
                        ts = last if first_sample else last + step
                    else:
                        raise XdfError(f"invalid timestamp field ({flag})")
                    first_sample = False
                    last = ts
                    if pos + value_size > len(content):
                        raise IndexError
                    if as_float32:
                        raw = content[pos:pos + value_size]
                    else:
                        raw = pack(*unpack(content, pos))
                    pos += value_size
                    yield ts, raw
            except (struct.error, IndexError):
                return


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
        bv_unit = "µV" if unit == "uV" else ("" if unit == NA else unit)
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


def place_events(markers: list[dict], times: array.array, srate: float) -> tuple[list[dict], int]:
    events = []
    skipped = 0
    if not times:
        return events, len(markers)
    first, last = times[0], times[-1]
    tolerance = 1.0 / srate if srate > 0 else 0.0
    for marker in sorted(markers, key=lambda m: m["rel"]):
        rel = marker["rel"]
        if rel < first - tolerance or rel > last + tolerance:
            skipped += 1
            continue
        i = bisect.bisect_left(times, rel)
        if i >= len(times) or (i > 0 and rel - times[i - 1] <= times[i] - rel):
            i -= 1
        events.append({"onset": round(rel - first, 6), "sample": i, "value": marker["value"],
                       "label": marker.get("label") or "", "stream": marker.get("stream") or ""})
    return events, skipped


def events_files(events: list[dict]) -> tuple[bytes, bytes]:
    rows = []
    for event in events:
        label = event["label"] or f"marker {event['value']}"
        rows.append([f"{event['onset']:.6f}", NA, label, event["value"], event["sample"], event["stream"] or NA])
    data = tsv(["onset", "duration", "trial_type", "value", "sample", "marker_stream"], rows)
    sidecar = json_bytes({
        "onset": {"Description": "Time of the marker in seconds from the first sample of the EEG file "
                                 "(common LSL time axis of the XDF file).", "Units": "s"},
        "duration": {"Description": "Not recorded (markers are points in time); the time until the next "
                                    "marker is the stimulus duration in a presentation."},
        "trial_type": {"Description": "Text of the presentation log for this marker (e.g. the stimulus), "
                                      "otherwise 'marker <value>'."},
        "value": {"Description": "Marker value as sent to LSL (trigger code)."},
        "sample": {"Description": "Index of the nearest EEG sample (0 = first sample of the file)."},
        "marker_stream": {"Description": "Name of the LSL marker stream the marker comes from."},
    })
    return data, sidecar


def write_eeg(open_entry, prefix: str, path: str, stream: dict, origin, names: list[str],
              markers: list[dict], final_channels: dict | None = None, info: dict | None = None) -> dict:
    info = info or {}
    srate = float(stream.get("nominal_srate") or 0)
    if srate <= 0:
        raise XdfError(f"stream {stream.get('name')}: EEG without a fixed sampling rate cannot be exported")
    stem = prefix.rsplit("/", 1)[-1]
    shift = _shift(stream, origin)
    times = array.array("d")
    with open_entry(f"{prefix}_eeg.eeg") as out:
        buffer = []
        size = 0
        for ts, raw in iter_samples(path, stream):
            times.append(ts + shift)
            buffer.append(raw)
            size += len(raw)
            if size >= 1 << 20:
                out.write(b"".join(buffer))
                buffer, size = [], 0
        if buffer:
            out.write(b"".join(buffer))
    n = len(times)
    if n == 0:
        raise XdfError(f"stream {stream.get('name')}: no samples")

    kinds = [channel_kind(name, stream.get("type", "EEG")) for name in names]
    units = [unit for _type, unit in kinds]
    events, skipped = place_events(markers, times, srate)
    with open_entry(f"{prefix}_eeg.vhdr") as out:
        out.write(vhdr_text(f"{stem}_eeg.eeg", f"{stem}_eeg.vmrk", names, units, srate).encode("utf-8"))
    with open_entry(f"{prefix}_eeg.vmrk") as out:
        out.write(vmrk_text(f"{stem}_eeg.eeg", events).encode("utf-8"))

    rows = []
    for name, (bids_type, unit) in zip(names, kinds):
        status, description = channel_status(name, final_channels)
        rows.append([name, bids_type, unit, srate, status, description])
    with open_entry(f"{prefix}_channels.tsv") as out:
        out.write(tsv(["name", "type", "units", "sampling_frequency", "status", "status_description"], rows))

    counts = {t: sum(1 for k, _u in kinds if k == t) for t in ("EEG", "MISC", "TRIG")}
    sidecar = {
        "TaskName": info.get("task_name") or "task",
        "TaskDescription": info.get("task_description") or NA,
        "SamplingFrequency": srate,
        "EEGReference": info.get("reference") or NA,
        "PowerLineFrequency": POWER_LINE_HZ,
        "SoftwareFilters": NA,
        "HardwareFilters": NA,
        "EEGChannelCount": counts["EEG"],
        "MISCChannelCount": counts["MISC"],
        "TriggerChannelCount": counts["TRIG"],
        "RecordingDuration": round(n / srate, 6),
        "RecordingType": "continuous",
    }
    if info.get("manufacturer"):
        sidecar["Manufacturer"] = info["manufacturer"]
    if info.get("model"):
        sidecar["ManufacturersModelName"] = info["model"]
    name = str(stream.get("name") or "")
    if name.upper().startswith("UN-"):
        sidecar["DeviceSerialNumber"] = name
    sidecar["SoftwareVersions"] = "LSL / LabRecorder (XDF), converted by the EEG Framework"
    with open_entry(f"{prefix}_eeg.json") as out:
        out.write(json_bytes(sidecar))

    data, events_sidecar = events_files(events)
    with open_entry(f"{prefix}_events.tsv") as out:
        out.write(data)
    with open_entry(f"{prefix}_events.json") as out:
        out.write(events_sidecar)
    effective = (n - 1) / (times[-1] - times[0]) if n > 1 and times[-1] > times[0] else None
    return {"samples": n, "start_rel": times[0], "duration_s": n / srate, "events": len(events),
            "markers_outside": skipped, "effective_srate": effective}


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
            result.append([a + (b - a) * w if a == a and b == b else (a if w < 0.5 else b)
                           for a, b in zip(values[j], values[j + 1])])
    return result


def write_physio(open_entry, prefix: str, path: str, stream: dict, origin, reference_rel: float | None,
                 recording_label: str, units: list[str] | None = None, description: str = "") -> dict:
    n_channels = int(stream["channel_count"])
    shift = _shift(stream, origin)
    unpack = struct.Struct("<" + "f" * n_channels).unpack
    times, values = [], []
    for ts, raw in iter_samples(path, stream):
        times.append(ts + shift)
        values.append(list(unpack(raw)))
    if not times:
        return {"samples": 0}
    srate = float(stream.get("nominal_srate") or 0)
    irregular = srate <= 0
    if irregular:
        rate = IRREGULAR_PHYSIO_HZ
        start = math.ceil(min(times) * rate) / rate
        rows = resample(times, values, start, max(times), rate)
    else:
        rate = srate
        start = times[0]
        rows = values
    labels = stream.get("channels") or []
    columns = []
    for i in range(n_channels):
        label = re.sub(r"[^A-Za-z0-9_]", "", str(labels[i] if i < len(labels) else "")) or f"ch{i + 1}"
        while label in columns:
            label += "x"
        columns.append(label)
    text = io.StringIO()
    for row in rows:
        text.write("\t".join(NA if v != v else repr(round(v, 4)) for v in row) + "\n")
    name = f"{prefix}_recording-{recording_label}_physio"
    with open_entry(f"{name}.tsv.gz") as out:
        out.write(gzip.compress(text.getvalue().encode("utf-8"), mtime=0))
    sidecar = {
        "SamplingFrequency": rate,
        "StartTime": round(start - (reference_rel if reference_rel is not None else start), 6),
        "Columns": columns,
        "Description": (description or f"LSL stream {stream.get('name')} ({stream.get('type')})")
                       + ("; irregular samples, linearly interpolated onto a 1 Hz grid (original values: "
                          "XDF file in sourcedata/)" if irregular else ""),
    }
    for i, column in enumerate(columns):
        unit = (units or [None] * n_channels)[i] if units and i < len(units) else None
        if unit:
            sidecar[column] = {"Units": unit}
    with open_entry(f"{name}.json") as out:
        out.write(json_bytes(sidecar))
    return {"samples": len(rows), "irregular": irregular}


def dataset_description(name: str, generated_by: str = "EEG Framework") -> bytes:
    return json_bytes({
        "Name": name,
        "BIDSVersion": BIDS_VERSION,
        "DatasetType": "raw",
        "GeneratedBy": [{"Name": generated_by, "Description": "BIDS export of LSL recordings (XDF)"}],
    })
