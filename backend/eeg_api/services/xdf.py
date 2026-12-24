from __future__ import annotations

import os
import struct
import xml.etree.ElementTree as ET
from datetime import datetime, timezone as dt_timezone

PARSER_VERSION = 2
MAX_MARKERS = 20_000
MIN_DRIFT_S = 0.0005
MAX_CHANNEL_LABELS = 128
MAX_COUNT_BYTES = 2 * 1024 ** 3

VALUE_SIZES = {"float32": 4, "double64": 8, "int8": 1, "int16": 2, "int32": 4, "int64": 8}


class XdfError(Exception):
    pass


def _varlen(data: bytes, pos: int) -> tuple[int, int]:
    width = data[pos]
    if width not in (1, 4, 8):
        raise XdfError(f"invalid length field ({width})")
    end = pos + 1 + width
    if end > len(data):
        raise XdfError("truncated length field")
    return int.from_bytes(data[pos + 1:end], "little"), end


def _read_varlen(handle) -> int | None:
    first = handle.read(1)
    if not first:
        return None
    width = first[0]
    if width not in (1, 4, 8):
        raise XdfError(f"invalid chunk length field ({width}) at byte {handle.tell() - 1}")
    raw = handle.read(width)
    if len(raw) != width:
        raise XdfError("file ends inside a chunk header")
    return int.from_bytes(raw, "little")


def _xml(raw: bytes) -> ET.Element | None:
    try:
        return ET.fromstring(raw.decode("utf-8", errors="replace"))
    except ET.ParseError:
        return None


def _text(node: ET.Element | None, path: str, default: str = "") -> str:
    if node is None:
        return default
    found = node.find(path)
    return (found.text or "").strip() if found is not None and found.text else default


def _float(value, default=None):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _line(points):
    n = len(points)
    mx, my = sum(x for x, _ in points) / n, sum(y for _, y in points) / n
    sxx = sum((x - mx) ** 2 for x, _ in points)
    slope = sum((x - mx) * (y - my) for x, y in points) / sxx if sxx else 0.0
    return my, slope, mx


def _clock(offsets):
    mean = sum(value for _, value in offsets) / len(offsets) if offsets else 0.0
    if len(offsets) < 3:
        return mean, 0.0, 0.0
    middle, slope, center = _line(offsets)
    rest = sorted(abs(value - middle - slope * (at - center)) for at, value in offsets)
    limit = max(5 * rest[len(rest) // 2], 0.001)
    kept = [(at, value) for at, value in offsets if abs(value - middle - slope * (at - center)) <= limit]
    if len(kept) >= 3:
        middle, slope, center = _line(kept)
    span = max(at for at, _ in kept or offsets) - min(at for at, _ in kept or offsets)
    return (middle, slope, center) if abs(slope) * span > MIN_DRIFT_S else (mean, 0.0, 0.0)


def common_time(stream, moment):
    offset = stream.get("clock_offset_mean") or 0.0
    slope = stream.get("clock_slope") or 0.0
    return moment + offset + slope * (moment - stream["clock_center"]) if slope else moment + offset


def _parse_samples(content: bytes, stream: dict, keep_markers: bool) -> None:
    count, pos = _varlen(content, 0)
    fmt = stream["channel_format"]
    channels = stream["channel_count"]
    size = VALUE_SIZES.get(fmt)
    step = 1.0 / stream["nominal_srate"] if stream["nominal_srate"] > 0 else 0.0
    last = stream.get("_last_ts")
    for _ in range(count):
        if pos >= len(content):
            raise XdfError("truncated samples chunk")
        flag = content[pos]
        pos += 1
        if flag == 8:
            timestamp = struct.unpack_from("<d", content, pos)[0]
            pos += 8
        elif flag == 0:
            timestamp = (last + step) if last is not None else None
        else:
            raise XdfError(f"invalid timestamp field ({flag})")
        if fmt == "string":
            values = []
            for _c in range(channels):
                length, pos = _varlen(content, pos)
                values.append(content[pos:pos + length].decode("utf-8", errors="replace"))
                pos += length
            if keep_markers and len(stream["_markers"]) < MAX_MARKERS:
                stream["_markers"].append((timestamp, values[0] if channels == 1 else " | ".join(values)))
        else:
            if size is None:
                raise XdfError(f"unknown channel format {fmt}")
            pos += size * channels
        if timestamp is not None:
            if stream.get("_first_ts") is None:
                stream["_first_ts"] = timestamp
            last = timestamp
        stream["_counted"] += 1
    stream["_last_ts"] = last


def read_xdf(path: str) -> dict:
    file_size = os.path.getsize(path)
    streams: dict[int, dict] = {}
    header: dict = {}
    warnings: list[str] = []
    sample_chunks: dict[int, list[tuple[int, int]]] = {}
    chunk_count = 0
    truncated = False

    with open(path, "rb") as handle:
        if handle.read(4) != b"XDF:":
            raise XdfError("not an XDF file (the file does not start with 'XDF:')")
        while True:
            start = handle.tell()
            try:
                length = _read_varlen(handle)
            except XdfError as exc:
                warnings.append(f"file ends unexpectedly ({exc}); everything before was read")
                truncated = True
                break
            if length is None:
                break
            if length < 2:
                warnings.append(f"invalid chunk at byte {start}; everything before was read")
                truncated = True
                break
            tag_raw = handle.read(2)
            if len(tag_raw) < 2:
                truncated = True
                break
            tag = struct.unpack("<H", tag_raw)[0]
            content_len = length - 2
            content_start = handle.tell()
            if content_start + content_len > file_size:
                warnings.append(f"last chunk is incomplete (byte {start}); recording probably interrupted")
                truncated = True
                break
            chunk_count += 1
            if tag == 3:
                stream_id = struct.unpack("<I", handle.read(4))[0] if content_len >= 4 else None
                if stream_id is not None:
                    sample_chunks.setdefault(stream_id, []).append((content_start + 4, content_len - 4))
                handle.seek(content_start + content_len)
                continue
            content = handle.read(content_len)
            if tag == 1:
                root = _xml(content)
                header = {"version": _text(root, "version"), "datetime": _text(root, "datetime")}
            elif tag == 2 and len(content) >= 4:
                stream_id = struct.unpack_from("<I", content)[0]
                root = _xml(content[4:])
                labels, units = [], []
                if root is not None:
                    for channel in root.findall("./desc/channels/channel")[:MAX_CHANNEL_LABELS]:
                        labels.append(_text(channel, "label"))
                        units.append(_text(channel, "unit"))
                streams[stream_id] = {
                    "id": stream_id,
                    "name": _text(root, "name"),
                    "type": _text(root, "type"),
                    "channel_count": int(_float(_text(root, "channel_count"), 0) or 0),
                    "nominal_srate": _float(_text(root, "nominal_srate"), 0.0) or 0.0,
                    "channel_format": _text(root, "channel_format") or "float32",
                    "source_id": _text(root, "source_id"),
                    "hostname": _text(root, "hostname"),
                    "channels": labels if any(labels) else [],
                    **({"units": units} if any(units) else {}),
                    "footer": False, "clock_offsets": 0,
                    "_offsets": [], "_markers": [], "_counted": 0, "_first_ts": None, "_last_ts": None,
                }
            elif tag == 4 and len(content) >= 20:
                stream_id, collected, offset = struct.unpack_from("<Idd", content)
                if stream_id in streams:
                    streams[stream_id]["clock_offsets"] += 1
                    streams[stream_id]["_offsets"].append((collected, offset))
            elif tag == 6 and len(content) >= 4:
                stream_id = struct.unpack_from("<I", content)[0]
                root = _xml(content[4:])
                if stream_id in streams and root is not None:
                    streams[stream_id].update({
                        "footer": True,
                        "first_timestamp": _float(_text(root, "first_timestamp")),
                        "last_timestamp": _float(_text(root, "last_timestamp")),
                        "sample_count": int(_float(_text(root, "sample_count"), 0) or 0),
                    })

        for stream_id, chunks in sample_chunks.items():
            stream = streams.get(stream_id)
            if stream is None:
                warnings.append(f"samples of an unknown stream {stream_id}")
                continue
            is_string = stream["channel_format"] == "string"
            if not is_string and stream["footer"]:
                continue
            if not is_string and file_size > MAX_COUNT_BYTES:
                warnings.append(f"{stream['name']}: no footer and file too large to count the samples")
                continue
            for offset, length in chunks:
                handle.seek(offset)
                try:
                    _parse_samples(handle.read(length), stream, keep_markers=is_string)
                except (XdfError, struct.error, IndexError) as exc:
                    warnings.append(f"{stream['name']}: damaged samples ({exc})")
                    break

    result_streams = []
    for stream in sorted(streams.values(), key=lambda s: s["id"]):
        if not stream["footer"]:
            warnings.append(f"{stream['name'] or stream['id']}: no stream footer (recording not stopped properly?)")
            stream["sample_count"] = stream["_counted"]
            stream["first_timestamp"] = stream["_first_ts"]
            stream["last_timestamp"] = stream["_last_ts"]
        offsets = stream.pop("_offsets")
        offset, slope, center = _clock(offsets)
        stream["clock_offset_mean"] = round(offset, 6)
        if slope:
            stream.update(clock_slope=slope, clock_center=center)
        first, last = stream.get("first_timestamp"), stream.get("last_timestamp")
        duration = (last - first) if first is not None and last is not None else None
        stream["duration_s"] = round(duration, 3) if duration is not None else None
        if duration and stream["sample_count"] > 1:
            stream["effective_srate"] = round((stream["sample_count"] - 1) / duration, 3)
        else:
            stream["effective_srate"] = None
        markers = stream.pop("_markers")
        if stream["channel_format"] == "string":
            stream["marker_count"] = stream["_counted"] if stream["_counted"] else stream["sample_count"]
            stream["markers"] = [{"t": round(t, 6) if t is not None else None, "value": v} for t, v in markers]
            stream["markers_truncated"] = stream["marker_count"] > len(markers)
        for key in ("_counted", "_first_ts", "_last_ts"):
            stream.pop(key, None)
        result_streams.append(stream)

    starts = [common_time(s, s["first_timestamp"]) for s in result_streams if s.get("first_timestamp") is not None]
    ends = [common_time(s, s["last_timestamp"]) for s in result_streams if s.get("last_timestamp") is not None]
    start = min(starts) if starts else None
    for stream in result_streams:
        if stream.get("first_timestamp") is not None and start is not None:
            stream["starts_at_s"] = round(common_time(stream, stream["first_timestamp"]) - start, 3)
        for marker in stream.get("markers", []):
            if marker["t"] is not None and start is not None:
                marker["rel"] = round(common_time(stream, marker["t"]) - start, 4)

    return {
        "format": "xdf",
        "parser": PARSER_VERSION,
        "parsed_at": datetime.now(dt_timezone.utc).isoformat(timespec="seconds"),
        "file_size": file_size,
        "version": header.get("version", ""),
        "recorded_at": header.get("datetime", ""),
        "chunks": chunk_count,
        "truncated": truncated,
        "start_timestamp": start,
        "duration_s": round(max(ends) - start, 3) if ends and start is not None else None,
        "streams": result_streams,
        "warnings": warnings,
    }


def summary(metadata: dict | None) -> list[dict]:
    if not metadata or not isinstance(metadata.get("streams"), list):
        return []
    keys = ("id", "name", "type", "channel_count", "nominal_srate", "effective_srate", "sample_count",
            "duration_s", "hostname", "footer", "marker_count")
    return [{k: s.get(k) for k in keys if k in s} for s in metadata["streams"]]


def summary_text(metadata: dict | None) -> str:
    parts = []
    for s in summary(metadata):
        if "marker_count" in s:
            parts.append(f"{s.get('type')} {s.get('name')} ({s.get('marker_count')} markers)")
        else:
            rate = s.get("nominal_srate") or 0
            parts.append(f"{s.get('type')} {s.get('name')} ({s.get('channel_count')} ch, "
                         f"{rate:g} Hz, {s.get('duration_s')} s)")
    return "; ".join(parts)
