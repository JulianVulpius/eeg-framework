# backend: speichert die Daten

English: [README.md](README.md)

Ein kleiner Server, der auf dem Laborrechner läuft (Django mit SQLite oder, wenn mehrere Rechner ihre Daten teilen, mit
PostgreSQL). Er speichert Studien, Probanden und Antworten, prüft die Rechte jedes Kontos, erstellt Berichte und Exporte
und legt Sicherungen an. Um das Programm zu benutzen, müssen Sie hier nichts tun. Der Installer bringt alles mit.

**Für Entwickler:** `eeg_api/` enthält Modelle, Schnittstellen und Dienste, `core/` die Einstellungen, `serve.py` den
Webserver einer installierten Kopie. So richten Sie es ein: [Entwicklerhandbuch](../docs/DEVELOPER.md). Warum es so gebaut
ist: [Designnotizen](../docs/ENTWICKLUNG.md). Jede Datei im Einzelnen: [docs/ai/modules.md](../docs/ai/modules.md).
