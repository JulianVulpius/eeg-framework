from __future__ import annotations

import math
import struct
import uuid
from xml.sax.saxutils import escape

from eeg_api.services.signals.xdf import (
    BOUNDARY, CLOCK_OFFSET, FILE_HEADER, FOLLOWS, OWN_MARKERS, SAMPLES, STAMPED, STREAM_FOOTER, STREAM_HEADER,
)

FORMAT_CODES = {"float32": "<f", "double64": "<d", "int8": "<b", "int16": "<h", "int32": "<i", "int64": "<q"}


def length_field(n: int) -> bytes:
    if n < 256:
        return b"\x01" + bytes([n])
    if n < 2 ** 32:
        return b"\x04" + struct.pack("<I", n)
    return b"\x08" + struct.pack("<Q", n)


def chunk(tag: int, content: bytes) -> bytes:
    return length_field(len(content) + 2) + struct.pack("<H", tag) + content


class XdfWriter:
    def __init__(self, recorded_at: str = "2026-11-15T10:30:00+0100"):
        self.parts = [b"XDF:", chunk(FILE_HEADER, (
            '<?xml version="1.0"?><info><version>1.0</version>'
            f"<datetime>{escape(recorded_at)}</datetime></info>").encode())]
        self.streams: dict[int, dict] = {}

    def stream(self, stream_id: int, name: str, type_: str, channels: list[str], srate: float,
               fmt: str = "float32", source_id: str = "", hostname: str = "labpc") -> None:
        self.streams[stream_id] = {"fmt": fmt, "count": len(channels), "n": 0, "first": None, "last": None,
                                   "srate": srate}
        labels = "".join(f"<channel><label>{escape(channel)}</label></channel>" for channel in channels)
        xml = ('<?xml version="1.0"?><info>'
               f"<name>{escape(name)}</name><type>{escape(type_)}</type>"
               f"<channel_count>{len(channels)}</channel_count><nominal_srate>{srate}</nominal_srate>"
               f"<channel_format>{fmt}</channel_format><source_id>{escape(source_id)}</source_id>"
               f"<hostname>{escape(hostname)}</hostname><desc><channels>{labels}</channels></desc></info>")
        self.parts.append(chunk(STREAM_HEADER, struct.pack("<I", stream_id) + xml.encode()))

    def samples(self, stream_id: int, rows: list, timestamps: list) -> None:
        info = self.streams[stream_id]
        body = [struct.pack("<I", stream_id), length_field(len(rows))]
        for row, ts in zip(rows, timestamps):
            body.append(bytes([FOLLOWS]) if ts is None else struct.pack("<Bd", STAMPED, ts))
            if info["fmt"] == "string":
                for value in row:
                    raw = str(value).encode("utf-8")
                    body.append(length_field(len(raw)) + raw)
            else:
                code = FORMAT_CODES[info["fmt"]]
                body.append(b"".join(struct.pack(code, v) for v in row))
            if ts is None and info["last"] is not None and info["srate"] > 0:
                ts = info["last"] + 1.0 / info["srate"]
            if ts is not None:
                info["first"] = ts if info["first"] is None else info["first"]
                info["last"] = ts
            info["n"] += 1
        self.parts.append(chunk(SAMPLES, b"".join(body)))

    def clock_offset(self, stream_id: int, collected: float, offset: float) -> None:
        self.parts.append(chunk(CLOCK_OFFSET, struct.pack("<Idd", stream_id, collected, offset)))

    def boundary(self) -> None:
        self.parts.append(chunk(BOUNDARY, uuid.uuid4().bytes))

    def footer(self, stream_id: int) -> None:
        info = self.streams[stream_id]
        xml = ('<?xml version="1.0"?><info>'
               f"<first_timestamp>{info['first']}</first_timestamp><last_timestamp>{info['last']}</last_timestamp>"
               f"<sample_count>{info['n']}</sample_count><clock_offsets></clock_offsets></info>")
        self.parts.append(chunk(STREAM_FOOTER, struct.pack("<I", stream_id) + xml.encode()))

    def bytes(self) -> bytes:
        return b"".join(self.parts)


def demo_recording(seconds: float = 60.0, rate: float = 250.0, start: float = 1000.0,
                   markers: list[tuple[float, str]] | None = None, with_footers: bool = True,
                   marker_source: str = f"{OWN_MARKERS}-labpc") -> bytes:
    writer = XdfWriter()
    eeg = ["Fz", "C3", "Cz", "C4", "Pz", "PO7", "Oz", "PO8"]
    writer.stream(1, "UN-2021.05.36", "EEG", eeg, rate, "float32", "unicorn-test")
    writer.stream(2, "EEGFramework-Markers", "Markers", ["trigger"], 0.0, "string", marker_source)
    writer.stream(3, "Smartwatch-HR", "HeartRate", ["heart_rate"], 0.0, "float32", "eegframework-smartwatch-labpc")
    n = int(seconds * rate)
    block = int(rate)
    for begin in range(0, n, block):
        rows = [[10 * math.sin(2 * math.pi * 10 * (i / rate) + shift) for shift in range(len(eeg))]
                for i in range(begin, min(begin + block, n))]
        stamps = [start + begin / rate] + [None] * (len(rows) - 1)
        writer.samples(1, rows, stamps)
        writer.clock_offset(1, start + begin / rate, 0.0)
    markers = markers if markers is not None else [(start + 5.0 + 10 * i, str(i % 3 + 1)) for i in range(int(seconds // 10))]
    if markers:
        writer.samples(2, [[v] for _, v in markers], [t for t, _ in markers])
    beats = [start + i for i in range(int(seconds))]
    writer.samples(3, [[70 + (i % 5)] for i in range(len(beats))], beats)
    if with_footers:
        writer.boundary()
        for stream_id in (1, 2, 3):
            writer.footer(stream_id)
    return writer.bytes()
