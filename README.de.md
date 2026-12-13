# EEG Framework

Ein kostenloses Programm für Studien mit EEG und anderen Biosignalen: Studie aufbauen, Sitzungen durchführen,
messen, auswerten. Es läuft auf einem Windows-Rechner im Labor, ohne Server, Administratorrechte oder Abo. Das
Programm spricht Deutsch und Englisch.

English version: [README.md](README.md)

![Die Startseite zeigt, was erledigt ist und was als Nächstes kommt](docs/bilder/de/startseite.png)

## Herunterladen

**[EEG-Framework-Installer.exe herunterladen](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe)**
(etwa 2 MB, für Rechner mit Internet)

Kein Internet am Laborrechner? Dann die
[Offline-Version](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Offline-Installer.exe)
(etwa 50 MB, alles darin, z. B. für einen USB-Stick).

Sie brauchen Windows 10 oder 11 und etwa 5 Minuten. Die Dateien und Ordner über diesem Text sind der Quelltext
des Programms. Zum Benutzen brauchen Sie davon nichts.

## Installieren in sechs Schritten

1. **Herunterladen.** Auf den Link oben klicken. Die Datei landet im Ordner *Downloads*. Der Browser warnt
   vielleicht, die Datei werde selten heruntergeladen, weil das Programm neu ist und keine gekaufte Signatur
   trägt. In Edge: in der Download-Liste auf die drei Punkte **…** klicken, dann *Beibehalten*, *Mehr anzeigen*,
   *Trotzdem beibehalten*. In Chrome: die Datei in der Download-Liste behalten (der Knopf heißt je nach Version
   anders).
2. **Starten.** Im Ordner *Downloads* doppelt auf **EEG-Framework-Installer** klicken (blaues Symbol mit
   Pulslinie).
3. **Windows-Hinweis.** Erscheint „Der Computer wurde durch Windows geschützt“: auf *Weitere Informationen*
   klicken, dann auf *Trotzdem ausführen*. Der Grund ist dieselbe fehlende Signatur.
4. **Installieren.** Sprache wählen (Deutsch oder English), *Weiter* bis *Installieren* klicken, dann
   *Fertigstellen*. Die Installation lädt das Programm herunter und prüft es. Das dauert etwa eine Minute, mit
   langsamem Internet länger. Danach startet das Programm.
5. **Erstes Konto.** Name und Passwort eingeben (mindestens 8 Zeichen, nicht nur Zahlen) und auf **Administrator
   anlegen** klicken. Dieses Konto darf alles. Weitere Konten legen Sie später im Programm an.
6. **Lernpfad.** Das Willkommen-Fenster bietet den Lernpfad an: Sie bauen mit den echten Knöpfen eine kleine
   Übungsstudie, in etwa 45 Minuten, und können an jeder Stelle aufhören. *Später* überspringt ihn.

Ab jetzt starten Sie das Programm über das Startmenü: **EEG Framework**. Das Fenster zu schließen beendet das
Programm. Ihre Daten bleiben gespeichert.

## Hilfe im Programm

| Sie möchten | So geht es |
| --- | --- |
| Schritt für Schritt eine erste Studie bauen | **?** oben rechts, dann der Eintrag unter *Als Nächstes* |
| eine kurze Anleitung lesen | **?** → *Kurze Anleitungen* |
| wissen, was die aktuelle Seite kann | **F1** drücken: Das passende Kapitel des Handbuchs öffnet sich neben der Seite |
| einen kurzen Rundgang über die aktuelle Seite | **?** → *Diese Seite erklären* |

Zum Lesen außerhalb des Programms: [Was das Programm kann](docs/FUNKTIONEN.md),
[Kurzanleitungen](docs/anleitungen/), [Handbuch](docs/HANDBUCH.md), [Installation im Detail](docs/INSTALLATION.md).

## Was das Programm kann

- **Studie aufbauen:** Gruppen, Termine, Seiten mit Texten, Fragebögen und Aufgaben. Zwei ganze Experimente und
  acht Aufgaben sind dabei.
- **Sitzung durchführen:** Das Programm führt Versuchsleitung und Proband Seite für Seite durch den Termin und
  speichert bei jedem Schritt.
- **Messen:** EEG vom g.tec Unicorn und Puls von einer Smartwatch, mit Markern auf derselben Zeitachse.
- **Auswerten und exportieren:** Berichte je Sitzung, ein Analyse-Baukasten für Statistik und Diagramme, Export
  für Excel, JASP, SPSS und R.
- **Daten schützen:** Rollen legen fest, wer was sieht, jede Änderung wird protokolliert, Sicherungen laufen von
  selbst.

Mit Bildern: [Was das Programm kann](docs/FUNKTIONEN.md).

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| Der Browser oder Windows warnt vor der Datei | Siehe Schritt 1 und 3 oben. |
| Der Virenschutz hält die Datei zurück | Die Datei per USB-Stick weitergeben oder die IT bitten, sie freizugeben. |
| „Ein Teil läuft schon oder ein Port ist belegt“ | Alte Fenster des Programms schließen. Hilft das nicht: Rechner neu starten. |
| Die Startseite bleibt mit einer Fehlermeldung stehen | Fenster schließen und noch einmal starten. |
| Das Programm ist in der falschen Sprache | Oben rechts auf *Deutsch* / *English* klicken. |
| Es klappt immer noch nicht | Startmenü → **Hilfe-Paket erstellen**. Die Datei vom Desktop an die Betreuung schicken. Sie enthält keine Forschungsdaten und keine Passwörter. |

Einen Fehler melden oder eine Frage stellen: unter [Issues](https://github.com/JulianVulpius/eeg-framework/issues)
(braucht ein kostenloses GitHub-Konto).

## Was liegt wo?

| Ordner oder Datei | Inhalt |
| --- | --- |
| [`docs/`](docs/) | Handbuch, Installationsanleitung, Kurzanleitungen, Bilder, Unterlagen für Entwickler |
| [`frontend/`](frontend/) | die Oberfläche: alles, was Sie im Fenster des Programms sehen |
| [`backend/`](backend/) | speichert die Daten, prüft Rechte, erstellt Berichte und Exporte |
| [`engine/`](engine/) | die Messung: EEG, Uhr, Marker, LSL und LabRecorder |
| [`tools/`](tools/) | Hilfsprogramme: Start, Einrichtung, Tests, Bau der Setup-Dateien |
| `*.bat` | Startdateien für Entwickler, erklärt im [Entwicklerhandbuch](docs/DEVELOPER.md) |
| [`LICENSE`](LICENSE), [`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md) | die Lizenz des Programms und der verwendeten Software |
| [`CITATION.cff`](CITATION.cff), [`VERSION`](VERSION) | Angaben zum Zitieren, die Versionsnummer |

## Für Entwickler

[`EEG-Framework-Dev-Installer.exe`](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Dev-Installer.exe)
installiert fehlendes Git, Python und Node.js, holt dieses Repository und richtet es ein. Von Hand:

```bat
git clone https://github.com/JulianVulpius/eeg-framework.git
cd eeg-framework
setup.bat
```

- [Entwicklerhandbuch](docs/DEVELOPER.md) (Englisch): Einrichten, Starten, Tests, Release, Projektregeln.
- [Design-Notizen](docs/ENTWICKLUNG.md) (Englisch): warum jeder Teil so gebaut ist. Der Code selbst trägt keine
  Kommentare.
- [Tests](docs/TESTS.md): was jeder Testlauf prüft und was zu tun ist, wenn einer rot wird.
- [Datenmodell](docs/datamodel.md), [Add-ons](docs/addons.md), [Datenschutz](docs/datenschutz.md).

## Lizenz

Copyright (C) 2026 Julian Vulpius

Das EEG Framework ist freie Software unter der [GNU Affero General Public License 3.0 oder später](LICENSE). Sie
dürfen es benutzen, weitergeben und verändern. Jede veränderte Fassung bleibt ebenfalls frei. Es wird ohne
Gewährleistung bereitgestellt. Die verwendete Software behält ihre eigenen Lizenzen:
[Hinweise zu Drittsoftware](THIRD-PARTY-NOTICES.md).

## Zitieren

Wenn Sie das EEG Framework in der Forschung verwenden, zitieren Sie es bitte. GitHubs *Cite this repository*
nutzt [CITATION.cff](CITATION.cff):

> Vulpius, J. (2026). *EEG Framework* (Version 1.0.0) [Computer software]. https://github.com/JulianVulpius/eeg-framework
