from __future__ import annotations

from . import REGISTRY
from .lsl_inlet import LslInletSource

MODALITIES = {
    "eeg": "EEG", "heartrate": "HR", "heart rate": "HR", "hr": "HR", "bpm": "HR", "ppg": "PPG", "eda": "EDA", "gsr": "EDA",
    "resp": "RESP", "respiration": "RESP", "accelerometer": "MOTION", "acc": "MOTION", "gyroscope": "MOTION",
    "motion": "MOTION", "mocap": "MOTION", "gaze": "EYE", "eyetracker": "EYE", "pupil": "EYE",
}


class AnyStreamSource(LslInletSource):
    kind = "lsl"
    label = "LSL"
    several = True
    description = ("Zeigt einen sichtbaren LSL-Stream in der Live-Ansicht. "
                   "Aufgezeichnet wird dieser Stream direkt von LabRecorder.")

    def _helper(self):
        return next((cls for cls in REGISTRY.values()
                     if issubclass(cls, LslInletSource) and not cls.several and cls.match(self.stream or {})), None)

    def default_labels(self, count: int) -> list[str]:
        helper = self._helper()
        return helper.default_labels(count) if helper else LslInletSource.default_labels(count)

    async def prepare(self) -> None:
        await super().prepare()
        self.modality = MODALITIES.get(str(self.stream.get("type") or "").strip().lower(), "OTHER")
