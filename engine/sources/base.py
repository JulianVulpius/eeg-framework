from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Callable


@dataclass
class StreamSpec:
    name: str
    type: str
    channels: list[dict] = field(default_factory=list)
    nominal_srate: float = 0.0
    channel_format: str = "float32"
    source_id: str = ""
    manufacturer: str = ""

    @property
    def channel_count(self) -> int:
        return len(self.channels)

    @property
    def labels(self) -> list[str]:
        return [str(c.get("label", f"ch{i + 1}")) for i, c in enumerate(self.channels)]

    @property
    def unit(self) -> str:
        units = {channel.get("unit", "") for channel in self.channels}
        return units.pop() if len(units) == 1 else ""

    def as_dict(self) -> dict:
        return {"name": self.name, "type": self.type, "channels": self.channels,
                "nominal_srate": self.nominal_srate, "channel_format": self.channel_format,
                "source_id": self.source_id, "channel_count": self.channel_count}


Emit = Callable[[list, "list[float] | None"], None]


class SourceError(Exception):
    pass


class BiomarkerSource:
    kind: str | None = None
    label: str = ""
    modality: str = "OTHER"
    description: str = ""
    publishes_lsl: bool = True
    needs_lsl: bool = True
    several: bool = False
    config_fields: list[dict] = []

    def __init__(self, config: dict | None = None):
        self.config = self.clean_config(config or {})
        self.spec: StreamSpec | None = None
        self.error: str | None = None

    @classmethod
    def clean_config(cls, config: dict) -> dict:
        result = {}
        for item in cls.config_fields:
            key = item["key"]
            value = config.get(key, item.get("default"))
            if item.get("type") == "number" and value not in (None, ""):
                try:
                    value = float(value)
                except (TypeError, ValueError):
                    raise SourceError(f"{item.get('label', key)}: not a number")
                if "min" in item and value < item["min"] or "max" in item and value > item["max"]:
                    raise SourceError(f"{item.get('label', key)}: {item.get('min')}-{item.get('max')}")
                if isinstance(item.get("default"), int) and value.is_integer():
                    value = int(value)
            allowed = [option["value"] for option in item.get("options") or []]
            if item.get("type") == "select" and allowed and value not in allowed:
                raise SourceError(f"{item.get('label', key)}: invalid choice")
            result[key] = value
        return result

    @classmethod
    def requirement_error(cls) -> str | None:
        return None

    @classmethod
    def discover(cls) -> list[dict]:
        return []

    def stream_spec(self) -> StreamSpec:
        raise NotImplementedError

    async def prepare(self) -> None:
        if self.publishes_lsl:
            self.spec = self.stream_spec()

    async def run(self, emit: Emit) -> None:
        raise NotImplementedError

    async def close(self) -> None:
        pass

    def info(self) -> dict:
        return {}

    @staticmethod
    async def sleep(seconds: float) -> None:
        await asyncio.sleep(seconds)

    @classmethod
    def describe_class(cls) -> dict:
        return {"kind": cls.kind, "label": cls.label or cls.kind, "modality": cls.modality,
                "description": cls.description, "publishes_lsl": cls.publishes_lsl,
                "needs_lsl": cls.needs_lsl, "config_fields": cls.config_fields}
