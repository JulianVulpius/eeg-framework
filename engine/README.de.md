# engine: die Messung

English: [README.md](README.md)

Alles, was mit Geräten und genauer Zeit zu tun hat: Marker während einer Präsentation, das Lab Streaming Layer (LSL),
LabRecorder, das Unicorn-EEG, der Puls von Smartwatches und die Live-Ansicht. Die Engine ist ein eigenes Programm neben dem
Backend. So bleiben Marker pünktlich, auch während ein Export läuft. Um das Programm zu benutzen, müssen Sie hier nichts
tun.

**Für Entwickler:** `sources/` enthält je Gerät eine Quelle, `tests/` die Tests. So richten Sie es ein:
[Entwicklerhandbuch](../docs/DEVELOPER.md). So binden Sie ein Gerät an:
[biomarker-adapter.md](../docs/biomarker-adapter.md). Jede Datei im Einzelnen:
[docs/ai/modules.md](../docs/ai/modules.md).
