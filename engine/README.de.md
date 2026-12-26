# engine: die Messung

English: [README.md](README.md)

Alles, was mit Geräten und genauer Zeit zu tun hat: Marker während einer Präsentation, das Lab Streaming Layer (LSL),
LabRecorder, das Unicorn-EEG, der Puls von Smartwatches und die Live-Ansicht. Die Engine ist ein eigenes Programm neben dem
Backend. So kommen Marker auch dann pünktlich an, wenn gerade ein Export läuft. Um das Programm zu benutzen, müssen Sie
hier nichts tun.

**Für Entwickler:** `sources/` enthält je Gerät eine Quelle, `tests/` die Tests. Wie man die Engine einrichtet, steht im
[Entwicklerhandbuch](../docs/DEVELOPER.md), wie man ein Gerät anbindet, in
[biomarker-adapter.md](../docs/biomarker-adapter.md) und was die Dateien tun, in
[docs/ai/modules.md](../docs/ai/modules.md).
