from __future__ import annotations

import asyncio

import lsl_support

from .base import BiomarkerSource, SourceError, StreamSpec


class LslInletSource(BiomarkerSource):
    kind = None
    publishes_lsl = False
    needs_lsl = True
    config_fields = [
        {"key": "stream", "label": "LSL stream", "type": "stream", "default": ""},
    ]

    def __init__(self, config=None):
        super().__init__(config)
        self.inlet = None
        self.stream: dict | None = None

    @classmethod
    def match(cls, stream: dict) -> bool:
        return stream.get("channel_format") != "string"

    @classmethod
    def default_labels(cls, count: int) -> list[str]:
        return [f"ch{i + 1}" for i in range(count)]

    @classmethod
    def unit(cls) -> str:
        return ""

    @classmethod
    def discover(cls) -> list[dict]:
        items = [stream for stream in lsl_support.resolve_streams(1.0) if stream["channel_format"] != "string"]
        for item in items:
            item["suggested"] = cls.match(item)
        items.sort(key=lambda item: not item["suggested"])
        return items

    async def prepare(self) -> None:
        if not lsl_support.LSL_AVAILABLE:
            raise SourceError(f"LSL is not available ({lsl_support.LSL_IMPORT_ERROR})")
        wanted = str(self.config.get("stream") or "")
        infos = await asyncio.to_thread(lsl_support.pylsl.resolve_streams, 2.0)
        chosen = None
        for info in infos:
            item = lsl_support.describe(info)
            if item["channel_format"] == "string":
                continue
            if (wanted and wanted in (item["uid"], item["source_id"])) or (not wanted and self.match(item)):
                chosen, self.stream = info, item
                break
        if chosen is None:
            raise SourceError("stream not visible (any more): refresh the list, is the device app running?"
                              if wanted else "no matching LSL stream found. Is the device app streaming?")
        self.inlet = lsl_support.pylsl.StreamInlet(chosen, max_buflen=30, recover=True)
        full = await asyncio.to_thread(self.inlet.info, 3.0)
        labels = lsl_support.channel_labels(full)
        count = self.stream["channel_count"]
        if len(labels) != count or not any(labels):
            labels = self.default_labels(count)
        self.spec = StreamSpec(
            name=self.stream["name"], type=self.stream["type"],
            channels=[{"label": label, "unit": self.unit()} for label in labels],
            nominal_srate=self.stream["nominal_srate"], channel_format=self.stream["channel_format"],
            source_id=self.stream["source_id"],
        )

    async def run(self, emit) -> None:
        inlet = self.inlet
        while True:
            samples, timestamps = await asyncio.to_thread(inlet.pull_chunk, 0.2, 2048)
            if samples:
                emit(samples, list(timestamps))
            else:
                await asyncio.sleep(0)

    async def close(self) -> None:
        self.inlet = None

    def info(self) -> dict:
        if not self.stream:
            return {}
        return {"stream": {k: self.stream.get(k) for k in ("name", "type", "hostname", "source_id")},
                "recorded_by": "LabRecorder (device stream)"}
