from __future__ import annotations

import math
import os
import struct
import xml.etree.ElementTree as ET
from datetime import datetime, timezone as dt_timezone
from functools import cached_property

from eeg_api.services.plain_xml import parse_plain_xml

PARSER_VERSION = 3
MAX_MARKERS = 20_000
MIN_DRIFT_S = 0.0005
MAX_CHANNEL_LABELS = 128
MAX_COUNT_BYTES = 2 * 1024 ** 3
MAX_STREAM_CHANNELS = 10_000
MAX_RATE_HZ = 1_000_000

VALUE_SIZES = {"float32": 4, "double64": 8, "int8": 1, "int16": 2, "int32": 4, "int64": 8}
FILE_HEADER, STREAM_HEADER, SAMPLES, CLOCK_OFFSET, BOUNDARY, STREAM_FOOTER = 1, 2, 3, 4, 5, 6
STAMPED, FOLLOWS = 8, 0
OWN_MARKERS = "eegframework-markers"


class XdfError(Exception):
    pass


def varlen(data: bytes, pos: int) -> tuple[int, int]:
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
        return parse_plain_xml(raw.decode("utf-8", errors="replace"))
    except ET.ParseError:
        return None


def _text(node: ET.Element | None, path: str, default: str = "") -> str:
    if node is None:
        return default
    found = node.find(path)
    return (found.text or "").strip() if found is not None and found.text else default


def _float(value, default=None):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


def _within(number, limit):
    return number if 0 < number <= limit else 0


def _line(points):
    n = len(points)
    mx, my = sum(x for x, _ in points) / n, sum(y for _, y in points) / n
    sxx = sum((x - mx) * (x - mx) for x, _ in points)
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


class _Stream:

    def __init__(self, stream_id: int, root: ET.Element | None):
        labels, units = _channel_texts(root, "label"), _channel_texts(root, "unit")
        self.info = {
            "id": stream_id,
            "name": _text(root, "name"),
            "type": _text(root, "type"),
            "channel_count": _within(_whole(_text(root, "channel_count")), MAX_STREAM_CHANNELS),
            "nominal_srate": float(_within(_float(_text(root, "nominal_srate"), 0.0), MAX_RATE_HZ)),
            "channel_format": _text(root, "channel_format") or "float32",
            "source_id": _text(root, "source_id"),
            "hostname": _text(root, "hostname"),
            "channels": labels if any(labels) else [],
            **({"units": units} if any(units) else {}),
            "footer": False,
            "clock_offsets": 0,
        }
        self.offsets: list[tuple[float, float]] = []
        self.markers: list[tuple[float | None, str]] = []
        self.has_samples = False
        self.counted = 0
        self.first = None
        self.last = None

    @property
    def has_markers(self) -> bool:
        return self.info["channel_format"] == "string"

    def add_offset(self, collected: float, offset: float) -> None:
        if math.isfinite(collected) and math.isfinite(offset):
            self.info["clock_offsets"] += 1
            self.offsets.append((collected, offset))

    def add_footer(self, root: ET.Element) -> None:
        self.info.update(footer=True, first_timestamp=_float(_text(root, "first_timestamp")),
                         last_timestamp=_float(_text(root, "last_timestamp")),
                         sample_count=_whole(_text(root, "sample_count")))

    def count_samples(self, content: bytes) -> None:
        rate = self.info["nominal_srate"]
        step = 1.0 / rate if rate > 0 else 0.0
        last = self.last
        count, pos = varlen(content, 0)
        for _ in range(count):
            if pos >= len(content):
                raise XdfError("truncated samples chunk")
            flag = content[pos]
            pos += 1
            if flag == STAMPED:
                timestamp = struct.unpack_from("<d", content, pos)[0]
                if not math.isfinite(timestamp):
                    raise XdfError(f"invalid timestamp field ({timestamp})")
                pos += 8
            elif flag == FOLLOWS:
                timestamp = None if last is None else last + step
            else:
                raise XdfError(f"invalid timestamp field ({flag})")
            pos = self._read_marker(content, pos, timestamp) if self.has_markers else pos + self._sample_bytes
            if timestamp is not None:
                self.first = timestamp if self.first is None else self.first
                last = timestamp
            self.counted += 1
        self.last = last

    @cached_property
    def _sample_bytes(self) -> int:
        channel_format = self.info["channel_format"]
        if channel_format not in VALUE_SIZES:
            raise XdfError(f"unknown channel format {channel_format}")
        return VALUE_SIZES[channel_format] * self.info["channel_count"]

    def _read_marker(self, content: bytes, pos: int, timestamp: float | None) -> int:
        values = []
        for _ in range(self.info["channel_count"]):
            length, pos = varlen(content, pos)
            values.append(content[pos:pos + length].decode("utf-8", errors="replace").replace("\x00", ""))
            pos += length
        if len(self.markers) < MAX_MARKERS:
            self.markers.append((timestamp, " | ".join(values)))
        return pos

    def result(self) -> dict:
        info = self.info
        if not info["footer"]:
            info.update(sample_count=self.counted, first_timestamp=self.first, last_timestamp=self.last)
        elif not self.has_samples and not info["sample_count"]:
            info.update(first_timestamp=None, last_timestamp=None)
        offset, slope, center = _clock(self.offsets)
        info["clock_offset_mean"] = round(offset, 6)
        if slope:
            info.update(clock_slope=slope, clock_center=center)
        first, last = info["first_timestamp"], info["last_timestamp"]
        duration = last - first if first is not None and last is not None else None
        info["duration_s"] = round(duration, 3) if duration is not None else None
        can_count = duration and info["sample_count"] > 1
        info["effective_srate"] = round((info["sample_count"] - 1) / duration, 3) if can_count else None
        if self.has_markers:
            info["marker_count"] = self.counted or info["sample_count"]
            info["markers"] = [{"t": round(t, 6) if t is not None else None, "value": value} for t, value in self.markers]
            info["markers_truncated"] = info["marker_count"] > len(self.markers)
        return info


def _channel_texts(root: ET.Element | None, field: str) -> list[str]:
    channels = [] if root is None else root.findall("./desc/channels/channel")
    return [_text(channel, field) for channel in channels[:MAX_CHANNEL_LABELS]]


def _whole(text: str) -> int:
    return int(_float(text, 0))


class _Reader:

    def __init__(self, handle, file_size: int):
        self.handle = handle
        self.file_size = file_size
        self.header: dict = {}
        self.streams: dict[int, _Stream] = {}
        self.sample_places: dict[int, list[tuple[int, int]]] = {}
        self.warnings: list[str] = []
        self.chunk_count = 0
        self.truncated = False
        if handle.read(4) != b"XDF:":
            raise XdfError("not an XDF file (the file does not start with 'XDF:')")

    def read(self) -> None:
        for tag, start, length in self.chunks():
            if tag == SAMPLES:
                self.note_samples(start, length)
            else:
                self._read_chunk(tag, self.handle.read(length))
        for stream_id, places in self.sample_places.items():
            self._count_samples(stream_id, places)

    def chunks(self):
        while True:
            start = self.handle.tell()
            try:
                length = _read_varlen(self.handle)
            except XdfError as exc:
                self._stop(f"file ends unexpectedly ({exc}); everything before was read")
                return
            if length is None:
                return
            if length < 2:
                self._stop(f"invalid chunk at byte {start}; everything before was read")
                return
            tag = self.handle.read(2)
            if len(tag) < 2:
                self._stop()
                return
            content_start, content_length = self.handle.tell(), length - 2
            if content_start + content_length > self.file_size:
                self._stop(f"last chunk is incomplete (byte {start}); recording probably interrupted")
                return
            self.chunk_count += 1
            yield int.from_bytes(tag, "little"), content_start, content_length
            self.handle.seek(content_start + content_length)

    def _stop(self, warning: str = "") -> None:
        self.truncated = True
        if warning:
            self.warnings.append(warning)

    def note_samples(self, start: int, length: int) -> None:
        if length >= 4:
            stream_id = int.from_bytes(self.handle.read(4), "little")
            self.sample_places.setdefault(stream_id, []).append((start + 4, length - 4))

    def _read_chunk(self, tag: int, content: bytes) -> None:
        if tag == FILE_HEADER:
            root = _xml(content)
            self.header = {"version": _text(root, "version"), "datetime": _text(root, "datetime")}
            return
        if len(content) < 4:
            return
        stream_id = int.from_bytes(content[:4], "little")
        if tag == STREAM_HEADER:
            self.streams[stream_id] = _Stream(stream_id, _xml(content[4:]))
        elif tag == CLOCK_OFFSET and len(content) >= 20 and stream_id in self.streams:
            self.streams[stream_id].add_offset(*struct.unpack_from("<dd", content, 4))
        elif tag == STREAM_FOOTER and stream_id in self.streams:
            root = _xml(content[4:])
            if root is not None:
                self.streams[stream_id].add_footer(root)

    def _count_samples(self, stream_id: int, places: list[tuple[int, int]]) -> None:
        stream = self.streams.get(stream_id)
        if stream is None:
            self.warnings.append(f"samples of an unknown stream {stream_id}")
            return
        stream.has_samples = True
        name = stream.info["name"]
        if not stream.has_markers:
            if stream.info["footer"]:
                return
            if self.file_size > MAX_COUNT_BYTES:
                self.warnings.append(f"{name}: no footer and file too large to count the samples")
                return
        for start, length in places:
            self.handle.seek(start)
            try:
                stream.count_samples(self.handle.read(length))
            except (XdfError, struct.error, IndexError) as exc:
                self.warnings.append(f"{name}: damaged samples ({exc})")
                return


def sample_places(path: str, stream_id: int) -> list[tuple[int, int]]:
    with open(path, "rb") as handle:
        reader = _Reader(handle, os.path.getsize(path))
        for tag, start, length in reader.chunks():
            if tag == SAMPLES:
                reader.note_samples(start, length)
    return reader.sample_places.get(stream_id, [])


def read_xdf(path: str) -> dict:
    file_size = os.path.getsize(path)
    with open(path, "rb") as handle:
        reader = _Reader(handle, file_size)
        reader.read()
    streams = []
    for _stream_id, stream in sorted(reader.streams.items()):
        if not stream.info["footer"]:
            name = stream.info["name"] or stream.info["id"]
            reader.warnings.append(f"{name}: no stream footer (recording not stopped properly?)")
        streams.append(stream.result())
    start, end = _span(streams)
    if start is not None:
        _place_on_common_time(streams, start)
    return {
        "format": "xdf",
        "parser": PARSER_VERSION,
        "parsed_at": datetime.now(dt_timezone.utc).isoformat(timespec="seconds"),
        "file_size": file_size,
        "version": reader.header.get("version", ""),
        "recorded_at": reader.header.get("datetime", ""),
        "chunks": reader.chunk_count,
        "truncated": reader.truncated,
        "start_timestamp": start,
        "duration_s": round(end - start, 3) if end is not None and start is not None else None,
        "streams": streams,
        "warnings": reader.warnings,
    }


def _span(streams: list[dict]) -> tuple[float | None, float | None]:
    starts = [common_time(stream, stream["first_timestamp"]) for stream in streams if stream["first_timestamp"] is not None]
    ends = [common_time(stream, stream["last_timestamp"]) for stream in streams if stream["last_timestamp"] is not None]
    return min(starts, default=None), max(ends, default=None)


def _place_on_common_time(streams: list[dict], start: float) -> None:
    for stream in streams:
        if stream["first_timestamp"] is not None:
            stream["starts_at_s"] = round(common_time(stream, stream["first_timestamp"]) - start, 3)
        for marker in stream.get("markers", []):
            if marker["t"] is not None:
                marker["rel"] = round(common_time(stream, marker["t"]) - start, 4)


def summary(metadata: dict | None) -> list[dict]:
    if not metadata or not isinstance(metadata.get("streams"), list):
        return []
    keys = ("id", "name", "type", "channel_count", "nominal_srate", "effective_srate", "sample_count",
            "duration_s", "hostname", "footer", "marker_count")
    return [{k: stream.get(k) for k in keys if k in stream} for stream in metadata["streams"]]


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
