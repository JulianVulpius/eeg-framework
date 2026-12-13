from __future__ import annotations

from .lsl_inlet import LslInletSource

UNICORN_EEG = ["Fz", "C3", "Cz", "C4", "Pz", "PO7", "Oz", "PO8"]
UNICORN_EXTRA = ["AccX", "AccY", "AccZ", "GyrX", "GyrY", "GyrZ", "Battery", "Counter", "Validation"]


class UnicornSource(LslInletSource):
    kind = "unicorn"
    label = "g.tec Unicorn EEG (über Unicorn LSL)"
    modality = "EEG"
    description = ("Liest den LSL-Stream der App „Unicorn LSL“ (Unicorn Suite) für die Live-Ansicht. "
                   "Aufgezeichnet wird dieser Stream direkt von LabRecorder.")

    @classmethod
    def match(cls, stream: dict) -> bool:
        name = (stream.get("name") or "").lower()
        if name.startswith("un-") or "unicorn" in name:
            return True
        return stream.get("type", "").upper() == "EEG" and stream.get("channel_count") in (8, 17)

    @classmethod
    def default_labels(cls, count: int) -> list[str]:
        if count == len(UNICORN_EEG) + len(UNICORN_EXTRA):
            return UNICORN_EEG + UNICORN_EXTRA
        if count == len(UNICORN_EEG):
            return list(UNICORN_EEG)
        return super().default_labels(count)

    @classmethod
    def unit(cls) -> str:
        return "microvolts"
