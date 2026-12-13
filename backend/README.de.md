# backend: speichert die Daten

English: [README.md](README.md)

Ein kleiner Server, der nur auf dem Laborrechner läuft (Django, SQLite). Er speichert Studien, Probanden und
Antworten, prüft die Rechte jedes Kontos, erstellt Berichte und Exporte und legt Sicherungen an. Zum Benutzen des
Programms tun Sie hier nichts: Der Installer bringt alles mit.

Für Entwickler: `eeg_api/` enthält Modelle, Schnittstellen und Dienste, `core/` die Einstellungen, `serve.py` den
Webserver einer installierten Kopie. Einrichten und Befehle: [docs/DEVELOPER.md](../docs/DEVELOPER.md). Warum es so
gebaut ist: [docs/ENTWICKLUNG.md](../docs/ENTWICKLUNG.md).
