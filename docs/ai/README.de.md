# docs/ai: Kontext für KI-Assistenten

English: [README.md](README.md)

Diese Dateien sind für KI-Assistenten geschrieben, die am Code arbeiten. Sie sind mit Absicht lang und ausführlich, denn
der Code selbst hat keine Kommentare. Einen Überblick für Menschen geben die [Notizen zum Aufbau](../ENTWICKLUNG.md) und
das [Entwicklerhandbuch](../DEVELOPER.md). Alle diese Dateien sind auf Englisch.

| Datei | Inhalt |
| --- | --- |
| [modules.md](modules.md) | was die Dateien tun und warum sie so gebaut sind, geordnet nach Backend, Engine, Oberfläche und Werkzeugen. Etwa die Hälfte der Dateien hat keinen Abschnitt |
| [datamodel.md](datamodel.md) | jede Tabelle der Datenbank, wie die Tabellen zusammenhängen und was beim Löschen passiert |

## So benutzen Sie diese Dateien

- **Mit einem Assistenten, der den Projektordner lesen kann** (Claude Code, Copilot, Cursor und andere): Sie müssen nichts
  tun. Der Assistent liest [AGENTS.md](../../AGENTS.md) und findet von dort aus diese Dateien.
- **Mit einem Chat im Browser:** Geben Sie der KI [AGENTS.md](../../AGENTS.md), die Datei, die Sie ändern möchten, und
  deren Abschnitt aus `modules.md`. Betrifft die Änderung die Datenbank, geben Sie auch `datamodel.md` mit.
- **Ohne KI:** Suchen Sie in `modules.md` nach dem Pfad einer Datei, z. B. `services/system/backups.py`. Der Abschnitt sagt, was
  die Datei tut und warum.

Soll eine KI ein Add-on schreiben, brauchen Sie diese Dateien nicht. Dafür hat das Programm eine eigene Vorlage, siehe
[Add-ons mit KI erstellen](../anleitungen/addons-mit-ki.de.md).

## Auf dem neuesten Stand halten

Wer eine Datei des Programms ändert, ändert auch ihren Abschnitt hier. Eine neue Datei bekommt einen neuen Abschnitt,
wenn ihr Name und ihr Code nicht alles sagen. Die Dateien beschreiben nur den jetzigen Stand. Frühere Fassungen finden sich in git.
