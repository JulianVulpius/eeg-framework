from __future__ import annotations

import math
import random
import socket
import time

import lsl_support

from .base import BiomarkerSource, StreamSpec


class TestSignalSource(BiomarkerSource):
    __test__ = False
    kind = "test_signal"
    label = "Testsignal (ohne Gerät)"
    modality = "EEG"
    description = ("Künstliches Signal: 10-Hz-Sinus (Alpha), 1-Hz-Sinus und Rauschen. Zum Ausprobieren "
                   "von Live-Ansicht, LabRecorder und XDF-Import ohne Gerät.")
    needs_lsl = False
    config_fields = [
        {"key": "rate", "label": "Abtastrate (Hz)", "type": "number", "default": 250, "min": 1, "max": 1000},
        {"key": "channels", "label": "Kanäle", "type": "number", "default": 4, "min": 1, "max": 32},
    ]

    def stream_spec(self) -> StreamSpec:
        count = int(self.config["channels"])
        return StreamSpec(
            name="EEGFramework-Testsignal", type="EEG",
            channels=[{"label": f"T{i + 1}", "unit": "microvolts", "type": "EEG"} for i in range(count)],
            nominal_srate=float(self.config["rate"]),
            source_id=f"eegframework-testsignal-{socket.gethostname()}", manufacturer="EEG Framework",
        )

    @staticmethod
    def value(channel: int, t: float) -> float:
        return (20 * math.sin(2 * math.pi * 10 * t + channel)
                + 8 * math.sin(2 * math.pi * 1 * t) + random.gauss(0, 3))

    async def run(self, emit) -> None:
        rate = float(self.config["rate"])
        count = int(self.config["channels"])
        start_clock = lsl_support.local_clock()
        start = time.perf_counter()
        sent = 0
        while True:
            await self.sleep(0.04)
            due = int((time.perf_counter() - start) * rate)
            if due <= sent:
                continue
            times = [start_clock + i / rate for i in range(sent, due)]
            samples = [[self.value(channel, moment - start_clock) for channel in range(count)] for moment in times]
            emit(samples, times)
            sent = due
