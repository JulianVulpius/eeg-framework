# EEG Framework

Ein kostenloses Programm für Studien mit EEG und anderen Biosignalen. Sie planen eine Studie, führen die Sitzungen
durch, messen und werten aus, alles in einem Programm.

Es läuft auf einem Windows-Rechner in Ihrem Labor. Einen Server, Administratorrechte oder ein Abo brauchen Sie nicht.
Auf Wunsch arbeiten mehrere Laborrechner mit gemeinsamen Daten. Das Programm spricht Deutsch und Englisch.

English version: [README.md](README.md)

![Die Startseite zeigt, was erledigt ist und was als Nächstes kommt](docs/bilder/de/startseite.png)

## Herunterladen

**[EEG-Framework-Installer.exe herunterladen](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe)**
(etwa 2 MB, für Rechner mit Internet)

Hat der Laborrechner kein Internet, nehmen Sie die
[Offline-Version](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Offline-Installer.exe)
(etwa 50 MB, alles darin, z. B. für einen USB-Stick).

Sie brauchen Windows 10 oder 11 und etwa 5 Minuten. Die Dateien und Ordner über diesem Text sind der Quelltext. Um das
Programm zu benutzen, brauchen Sie davon nichts.

## Installieren in sechs Schritten

1. **Herunterladen.** Klicken Sie auf den Link oben. Die Datei landet im Ordner *Downloads*. Vielleicht warnt der
   Browser, die Datei werde selten heruntergeladen. Das liegt daran, dass das Programm neu ist und keine gekaufte
   Signatur hat. Klicken Sie in Edge in der Downloadliste auf die drei Punkte **…**, dann auf *Beibehalten*,
   *Mehr anzeigen* und *Trotzdem beibehalten*. In Chrome behalten Sie die Datei in der Downloadliste (der Knopf
   heißt je nach Version anders).
2. **Starten.** Doppelklicken Sie im Ordner *Downloads* auf **EEG-Framework-Installer** (blaues Symbol mit
   Pulslinie).
3. **Hinweis von Windows.** Erscheint „Der Computer wurde durch Windows geschützt“, klicken Sie auf *Weitere
   Informationen* und dann auf *Trotzdem ausführen*. Der Grund ist dieselbe fehlende Signatur.
4. **Installieren.** Wählen Sie die Sprache (Deutsch oder English), klicken Sie auf *Weiter* bis *Installieren* und
   dann auf *Fertigstellen*. Der Installer lädt das Programm herunter und prüft es. Das dauert etwa eine Minute, mit
   langsamem Internet länger. Danach startet das Programm.
5. **Erstes Konto.** Geben Sie Name und Passwort ein (mindestens 8 Zeichen, nicht nur Zahlen) und klicken Sie auf
   **Administrator anlegen**. Dieses Konto darf alles. Weitere Konten legen Sie später im Programm an.
6. **Lernpfad.** Das Willkommensfenster bietet den Lernpfad an. Darin bauen Sie mit den echten Knöpfen eine kleine
   Übungsstudie. Das dauert etwa 40 Minuten, und Sie können an jeder Stelle aufhören. *Später* überspringt ihn.

Ab jetzt starten Sie das Programm im Startmenü mit **EEG Framework**. Wenn Sie das Fenster schließen, endet das
Programm. Ihre Daten bleiben gespeichert.

## Hilfe im Programm

| Sie möchten | So geht es |
| --- | --- |
| Schritt für Schritt eine erste Studie bauen | **?** oben rechts, dann der Eintrag unter *Als Nächstes* |
| eine kurze Anleitung lesen | **?** → *Kurze Anleitungen* |
| wissen, was die aktuelle Seite kann | **F1** drücken, das passende Kapitel des Handbuchs öffnet sich neben der Seite |
| einen kurzen Rundgang über die aktuelle Seite | **?** → *Diese Seite erklären* |

Zum Lesen außerhalb des Programms: [Was das Programm kann](docs/FUNKTIONEN.md),
[Kurzanleitungen](docs/anleitungen/), [Handbuch](docs/HANDBUCH.md), [Installation im Detail](docs/INSTALLATION.md).

## Was das Programm kann

- **Studie aufbauen:** Gruppen, Termine und Seiten mit Texten, Fragebögen und Aufgaben. Zwei ganze Experimente und
  acht Aufgaben sind dabei.
- **Sitzung durchführen:** Das Programm führt Versuchsleitung und Proband Seite für Seite durch den Termin. Es
  speichert bei jedem Schritt.
- **Probanden einbeziehen:** Sie antworten im Labor, am eigenen Handy oder zu Hause. Mit einem QR-Code kann sich
  eine ganze Gruppe für eine Studie anmelden.
- **Messen:** EEG vom g.tec Unicorn und Puls von einer Smartwatch, mit Markern auf derselben Zeitachse.
- **Auswerten und exportieren:** Berichte je Sitzung, ein Analysebaukasten für Statistik und Diagramme, Add-ons für
  alles Weitere, Export für Excel, JASP, SPSS und R.
- **Daten schützen:** Rollen legen fest, wer was sieht. Jede Änderung wird protokolliert, und Sicherungen laufen von
  selbst.

Mit Bildern: [Was das Programm kann](docs/FUNKTIONEN.md).

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| Der Browser oder Windows warnt vor der Datei | Siehe Schritt 1 und 3 oben. |
| Der Virenschutz hält die Datei zurück | Geben Sie die Datei per USB-Stick weiter oder bitten Sie die IT, sie freizugeben. |
| „Ein Teil läuft schon oder ein Port ist belegt“ | Schließen Sie alte Fenster des Programms. Hilft das nicht, starten Sie den Rechner neu. |
| Die Startseite bleibt mit einer Fehlermeldung stehen | Schließen Sie das Fenster und starten Sie noch einmal. |
| Das Programm ist in der falschen Sprache | Klicken Sie oben rechts auf *Deutsch* oder *English*. |
| Es klappt immer noch nicht | Startmenü → **Hilfepaket erstellen**. Schicken Sie die Datei vom Desktop an die Person, die das Programm betreut. Sie enthält keine Forschungsdaten und keine Passwörter. |

Fehler melden und Fragen stellen können Sie unter [Issues](https://github.com/JulianVulpius/eeg-framework/issues).
Dafür brauchen Sie ein kostenloses GitHub-Konto.

## Was liegt wo?

| Ordner oder Datei | Inhalt |
| --- | --- |
| [`docs/`](docs/) | Handbuch, Installationsanleitung, Kurzanleitungen, Bilder, Unterlagen für Entwickler |
| [`docs/ai/`](docs/ai/) | ausführliche Beschreibung aller Module und Tabellen, gedacht als Kontext für KI-Assistenten |
| [`frontend/`](frontend/) | die Oberfläche: alles, was Sie im Fenster des Programms sehen |
| [`backend/`](backend/) | speichert die Daten, prüft Rechte, erstellt Berichte und Exporte |
| [`engine/`](engine/) | die Messung: EEG, Uhr, Marker, LSL und LabRecorder |
| [`tools/`](tools/) | Hilfsprogramme: Start, Einrichtung, Tests, Bau der Setup-Dateien |
| `*.bat` | Startdateien für Entwickler, erklärt im [Entwicklerhandbuch](docs/DEVELOPER.md) |
| [`AGENTS.md`](AGENTS.md) | die Regeln des Projekts für KI-Assistenten, die am Code arbeiten |
| [`LICENSE`](LICENSE), [`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md) | die Lizenz des Programms und der verwendeten Software |
| [`CITATION.cff`](CITATION.cff), [`VERSION`](VERSION) | Angaben zum Zitieren, die Versionsnummer |

## Für Entwickler

[`EEG-Framework-Dev-Installer.exe`](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Dev-Installer.exe)
installiert fehlendes Git, Python und Node.js, holt dieses Repository und richtet es ein. Von Hand geht es so:

```bat
git clone https://github.com/JulianVulpius/eeg-framework.git
cd eeg-framework
setup.bat
```

- [Entwicklerhandbuch](docs/DEVELOPER.md) (Englisch): Einrichten, Starten, Tests, Release, Projektregeln.
- [Designnotizen](docs/ENTWICKLUNG.md) (Englisch): wie das Programm gebaut ist und warum.
- [Tests](docs/TESTS.md): was jeder Testlauf prüft und was zu tun ist, wenn einer rot wird.
- [Add-ons](docs/addons.md) und [Datenschutz](docs/datenschutz.md).
- [Referenz für KI-Assistenten](docs/ai/README.de.md): jedes Modul und jede Tabelle im Einzelnen. Der Code selbst
  hat keine Kommentare, die Gründe stehen dort.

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
