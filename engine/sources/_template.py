from __future__ import annotations

import socket

import lsl_support

from .base import BiomarkerSource, SourceError, StreamSpec


class MyDeviceSource(BiomarkerSource):
    kind = "my_device"
    label = "Mein Gerät (EDA)"
    modality = "EDA"
    description = "Hautleitwert über die serielle Schnittstelle."
    needs_lsl = True
    config_fields = [
        {"key": "port", "label": "COM-Port", "type": "text", "default": "COM3"},
        {"key": "rate", "label": "Abtastrate (Hz)", "type": "number", "default": 32, "min": 1, "max": 1000},
    ]

    @classmethod
    def discover(cls) -> list[dict]:
        return []

    def stream_spec(self) -> StreamSpec:
        return StreamSpec(
            name="MyDevice-EDA",
            type="EDA",
            channels=[{"label": "eda", "unit": "microsiemens"}],
            nominal_srate=float(self.config["rate"]),
            source_id=f"my-device-{socket.gethostname()}",
        )

    async def run(self, emit) -> None:
        if not self.config.get("port"):
            raise SourceError("no port given")
        while True:
            value = 0.0
            emit([[value]], [lsl_support.local_clock()])
            await self.sleep(1.0 / float(self.config["rate"]))

    async def close(self) -> None:
        pass

    def info(self) -> dict:
        return {}
