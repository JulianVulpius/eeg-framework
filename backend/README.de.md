# backend: speichert die Daten

English: [README.md](README.md)

Ein kleiner Server, der auf dem Laborrechner läuft (Django mit SQLite oder, wenn sich mehrere Rechner die Daten teilen,
mit PostgreSQL). Er speichert Studien, Probanden und Antworten, prüft die Rechte jedes Kontos, erstellt Berichte und
Exporte und legt Sicherungen an. Um das Programm zu benutzen, müssen Sie hier nichts tun. Der Installer bringt alles
mit.

**Für Entwickler:** `eeg_api/` enthält Modelle, Schnittstellen und Dienste, `core/` die Einstellungen, `serve.py` den
Webserver für das installierte Programm und das Labornetz. Wie man das Backend einrichtet, steht im
[Entwicklerhandbuch](../docs/DEVELOPER.md), warum es so gebaut ist, in den [Notizen zum Aufbau](../docs/ENTWICKLUNG.md)
und was die Dateien tun, in [modules.md](../docs/modules.md).
