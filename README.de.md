# EEG Framework

Ein kostenloses Programm für Laborstudien mit Fragebögen, Bildern, Tönen, EEG und Puls. Sie planen die Studie, führen
die Sitzungen durch, zeichnen die Messdaten auf und werten sie aus, alles in einem Programm.

Es ist für Studierende und Laborpersonal gemacht. Programmierkenntnisse, Administratorrechte, einen Server oder ein Abo
brauchen Sie nicht. Es läuft auf einem Rechner mit Windows 10 oder 11, auf Deutsch und Englisch. Auf Wunsch greifen
mehrere Laborrechner auf dieselben Daten zu. Das EEG Framework ist freie Software unter der [AGPL](LICENSE).

English version: [README.md](README.md)

![Die Startseite zeigt, was erledigt ist und was als Nächstes kommt](docs/images/de/start-page.png)

## Herunterladen

**[EEG-Framework-Installer.exe herunterladen](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe)**
(etwa 2 MB, für Rechner mit Internet)

Hat der Laborrechner kein Internet, nehmen Sie die
[Offline-Version](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Offline-Installer.exe)
(etwa 50 MB, enthält alles).

Die übrigen Dateien und Ordner auf dieser Projektseite sind der Quelltext. Um das Programm zu benutzen, brauchen Sie sie
nicht.

## Was das Programm kann

- **Studie aufbauen:** Gruppen, Termine und Seiten mit Texten, Fragebögen und Aufgaben. Zwei vollständige
  Experimente und acht fertige Aufgaben sind enthalten.
- **Sitzung durchführen:** Das Programm führt Versuchsleitung und Probanden Seite für Seite durch den Termin und
  speichert die Antworten bei jedem Seitenwechsel.
- **Probanden einbeziehen:** Sie antworten im Labor, am eigenen Handy oder zu Hause. Über einen QR-Code kann sich eine
  ganze Gruppe für eine Studie anmelden.
- **Messen:** EEG mit dem g.tec Unicorn und Puls mit einer Smartwatch, auf Wunsch zusammen in einer Datei auf derselben
  Zeitachse. Marker halten fest, wann ein Stimulus begann. Andere EEG-Geräte funktionieren nur, wenn sie über LSL
  (Lab Streaming Layer) senden.
- **Auswerten und exportieren:** Berichte je Sitzung, ein Analysebaukasten für Statistik und Diagramme, Add-ons für
  alles Weitere, Export für Excel, JASP, SPSS und R.
- **Daten schützen:** Eine Cloud gibt es nicht, die Daten bleiben auf Ihrem Rechner oder Ihrem Server. Rollen legen
  fest, wer was sieht. Ein Protokoll hält Exporte, Löschungen und Änderungen an Forschungsdaten fest, und Sicherungen
  laufen von selbst.

Ausführlicher, mit Bildern und den Grenzen: [Was das Programm kann](docs/FEATURES.de.md).

## Installieren in sechs Schritten

Das dauert etwa 5 Minuten.

1. **Herunterladen.** Klicken Sie auf den Link oben. Warnt der Browser, die Datei werde selten heruntergeladen, klicken
   Sie in Edge in der Downloadliste auf **…**, dann auf *Beibehalten*, *Mehr anzeigen* und *Trotzdem beibehalten*. In
   Chrome wählen Sie *Behalten* (der Knopf heißt je nach Version etwas anders).
2. **Starten.** Doppelklicken Sie im Ordner *Downloads* auf **EEG-Framework-Installer** (blaues Symbol mit Pulslinie).
3. **Hinweis von Windows.** Erscheint „Der Computer wurde durch Windows geschützt“, klicken Sie auf *Weitere
   Informationen* und dann auf *Trotzdem ausführen*. Beide Warnungen erscheinen, weil das Programm neu ist und keine
   kostenpflichtige digitale Signatur hat.
4. **Installieren.** Wählen Sie die Sprache und klicken Sie auf *Weiter*, bis der Knopf *Installieren* erscheint, und
   dann darauf. Das dauert etwa eine Minute, bei langsamem Internet länger. *Fertigstellen* startet das Programm.
5. **Erstes Konto.** Geben Sie Name und Passwort ein (mindestens 8 Zeichen, nicht nur Ziffern) und klicken Sie auf
   **Administrator anlegen**. Dieses Konto darf alles. Weitere Konten legen Sie später im Programm an.
6. **Lernpfad.** Das Willkommensfenster bietet den Lernpfad an. Darin bauen Sie Schritt für Schritt eine kleine Studie
   auf und führen die erste Sitzung durch. Das dauert etwa 40 Minuten, und Sie können jederzeit unterbrechen. Mit
   *Später* überspringen Sie ihn.

Ab jetzt starten Sie das Programm im Startmenü mit **EEG Framework**. Wenn Sie das Fenster schließen, endet es. Ihre
Daten bleiben gespeichert. Update, Umzug auf einen anderen Rechner und Deinstallieren:
[Installation im Detail](docs/INSTALLATION.de.md).

## Hilfe

Im Programm öffnet **F1** das passende Kapitel des Handbuchs neben der Seite. Unter **?** oben rechts finden Sie
Rundgänge und kurze Anleitungen. Alles lässt sich auch hier lesen:

- [Kurzanleitungen](docs/guides/), jede ein bis zwei Seiten lang
- [Handbuch](docs/MANUAL.de.md)
- [Datenschutz](docs/privacy.de.md): welche Daten das Programm speichert, wo sie liegen und wer sie sieht

Klappt etwas nicht, hilft meist die Tabelle in der
[Installationsanleitung](docs/INSTALLATION.de.md#wenn-etwas-nicht-klappt). Sonst wählen Sie im Startmenü **Hilfepaket
erstellen** und schicken die Datei, die auf dem Desktop entsteht, an die Person, die das Programm betreut. Sie enthält
keine Antworten und keine Passwörter, kann aber Kennungen von Probanden nennen.

Fehler melden und Fragen stellen können Sie auch unter [Issues](https://github.com/JulianVulpius/eeg-framework/issues).
Dafür brauchen Sie ein kostenloses GitHub-Konto. Die Seite ist öffentlich: Schreiben Sie nichts über Probanden hinein und
hängen Sie kein Hilfepaket an.

## Was liegt wo?

| Ordner oder Datei | Inhalt |
| --- | --- |
| [`docs/`](docs/) | Handbuch, Installationsanleitung, Kurzanleitungen, Bilder, Unterlagen für Entwickler |
| [`frontend/`](frontend/) | die Oberfläche: alles, was Sie im Fenster des Programms sehen |
| [`backend/`](backend/) | speichert die Daten, prüft Rechte, erstellt Berichte und Exporte |
| [`engine/`](engine/) | die Messung: EEG, Uhr, Marker, LSL und LabRecorder |
| [`tools/`](tools/) | Hilfsprogramme: Start, Einrichtung, Tests, Bau der Setup-Dateien |
| [`scripts/`](scripts/), `*.bat` | Startdateien für Entwickler, erklärt im [Entwicklerhandbuch](docs/DEVELOPER.md) |

## Für Entwickler

[`EEG-Framework-Dev-Installer.exe`](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Dev-Installer.exe)
installiert Git, Python und Node.js, falls sie fehlen, lädt dieses Repository herunter und richtet es ein. Von Hand geht
es so:

```bat
git clone https://github.com/JulianVulpius/eeg-framework.git
cd eeg-framework
setup.bat
```

Danach hilft das [Entwicklerhandbuch](docs/DEVELOPER.md) (Englisch): Einrichten, Starten, Tests, Release, Projektregeln.
Alle weiteren Unterlagen nennt die [Übersicht](docs/README.de.md#für-entwickler).

## Lizenz

Copyright (C) 2026 Julian Vulpius

Das EEG Framework ist freie Software unter der [GNU Affero General Public License 3.0 oder später](LICENSE). Sie
dürfen es benutzen, weitergeben und verändern. Wenn Sie eine veränderte Fassung weitergeben oder
anderen über ein Netz bereitstellen, gilt dafür dieselbe Lizenz. Eine Gewährleistung gibt es nicht. Für die verwendete
Software gelten deren eigene Lizenzen: [Hinweise zu Drittsoftware](THIRD-PARTY-NOTICES.md).

## Zitieren

Wenn Sie das EEG Framework in der Forschung verwenden, zitieren Sie es bitte. Die Angabe steht auf GitHub auch unter
*Cite this repository* (aus [CITATION.cff](CITATION.cff)):

> Vulpius, J. (2026). *EEG Framework* (Version 1.1.0) [Computer software]. https://github.com/JulianVulpius/eeg-framework
