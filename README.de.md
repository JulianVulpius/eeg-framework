# EEG Framework

Ein kostenloses Programm für Studien mit EEG und anderen Biosignalen. Damit planen Sie eine Studie, führen die
Sitzungen durch, zeichnen die Messdaten auf und werten sie aus.

Es läuft auf einem Windows-Rechner in Ihrem Labor. Programmierkenntnisse, Administratorrechte, einen Server oder ein
Abo brauchen Sie nicht. Auf Wunsch greifen mehrere Laborrechner auf dieselben Daten zu. Das Programm gibt es auf
Deutsch und Englisch.

English version: [README.md](README.md)

![Die Startseite zeigt, was erledigt ist und was als Nächstes kommt](docs/bilder/de/startseite.png)

## Herunterladen

**[EEG-Framework-Installer.exe herunterladen](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe)**
(etwa 2 MB, für Rechner mit Internet)

Hat der Laborrechner kein Internet, nehmen Sie die
[Offline-Version](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Offline-Installer.exe)
(etwa 50 MB). Sie enthält alles und lässt sich z. B. mit einem USB-Stick übertragen.

Sie brauchen Windows 10 oder 11 und etwa 5 Minuten. Die übrigen Dateien und Ordner auf dieser Projektseite sind der
Quelltext. Um das Programm zu benutzen, brauchen Sie sie nicht.

## Installieren in sechs Schritten

1. **Herunterladen.** Klicken Sie auf den Link oben. Die Datei landet im Ordner *Downloads*. Vielleicht warnt der
   Browser, die Datei werde selten heruntergeladen. Das liegt daran, dass das Programm neu ist und keine
   kostenpflichtige digitale Signatur hat. Klicken Sie in Edge in der Downloadliste auf die drei Punkte **…**, dann
   auf *Beibehalten*, *Mehr anzeigen* und *Trotzdem beibehalten*. In Chrome wählen Sie in der Downloadliste
   *Behalten* (der Knopf heißt je nach Version etwas anders).
2. **Starten.** Doppelklicken Sie im Ordner *Downloads* auf **EEG-Framework-Installer** (blaues Symbol mit
   Pulslinie).
3. **Hinweis von Windows.** Erscheint „Der Computer wurde durch Windows geschützt“, klicken Sie auf *Weitere
   Informationen* und dann auf *Trotzdem ausführen*. Auch das liegt an der fehlenden Signatur.
4. **Installieren.** Wählen Sie die Sprache (Deutsch oder English) und klicken Sie auf *Weiter*, bis der Knopf
   *Installieren* erscheint. Nach dem Klick darauf lädt der Installer das Programm herunter und prüft es. Das dauert
   etwa eine Minute, bei langsamem Internet länger. Mit *Fertigstellen* startet das Programm.
5. **Erstes Konto.** Geben Sie Name und Passwort ein (mindestens 8 Zeichen, nicht nur Ziffern) und klicken Sie auf
   **Administrator anlegen**. Dieses Konto darf alles. Weitere Konten legen Sie später im Programm an.
6. **Lernpfad.** Das Willkommensfenster bietet den Lernpfad an. Darin bauen Sie Schritt für Schritt eine
   kleine Studie auf und führen die erste Sitzung durch. Das dauert etwa 40 Minuten, und Sie können jederzeit
   unterbrechen. Mit *Später* überspringen Sie den Lernpfad.

Ab jetzt starten Sie das Programm im Startmenü mit **EEG Framework**. Wenn Sie das Fenster schließen, endet das
Programm. Ihre Daten bleiben gespeichert.

## Hilfe im Programm

| Sie möchten | So geht es |
| --- | --- |
| Schritt für Schritt eine erste Studie aufbauen | **?** oben rechts, dann der Eintrag unter *Als Nächstes* |
| eine kurze Anleitung lesen | **?** → *Kurze Anleitungen* |
| wissen, was die aktuelle Seite kann | **F1** drücken. Das passende Kapitel des Handbuchs öffnet sich neben der Seite. |
| einen kurzen Rundgang durch die aktuelle Seite | **?** → *Diese Seite erklären* |

Diese Texte können Sie auch ohne das Programm lesen: [Was das Programm kann](docs/FUNKTIONEN.md),
[Kurzanleitungen](docs/anleitungen/), [Handbuch](docs/HANDBUCH.md), [Installation im Detail](docs/INSTALLATION.md).

## Was das Programm kann

- **Studie aufbauen:** Gruppen, Termine und Seiten mit Texten, Fragebögen und Aufgaben. Zwei vollständige
  Experimente und acht fertige Aufgaben sind schon enthalten.
- **Sitzung durchführen:** Das Programm führt Versuchsleitung und Probanden Seite für Seite durch den Termin
  und speichert die Antworten bei jedem Seitenwechsel.
- **Probanden einbeziehen:** Geantwortet wird im Labor, am eigenen Handy oder zu Hause. Über einen QR-Code
  kann sich eine ganze Gruppe für eine Studie anmelden.
- **Messen:** EEG mit dem g.tec Unicorn und Puls mit einer Smartwatch, beides auf derselben Zeitachse. Marker halten
  fest, wann ein Stimulus begann.
- **Auswerten und exportieren:** Berichte je Sitzung, ein Analysebaukasten für Statistik und Diagramme, Add-ons für
  alles Weitere, Export für Excel, JASP, SPSS und R.
- **Daten schützen:** Rollen legen fest, wer was sieht. Jede Änderung wird protokolliert, und Sicherungen laufen von
  selbst.

Ausführlicher und mit Bildern: [Was das Programm kann](docs/FUNKTIONEN.md).

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| Der Browser oder Windows warnt vor der Datei | Siehe Schritt 1 und 3 oben. |
| Der Virenschutz hält die Datei zurück | Bitten Sie die IT, die Datei freizugeben, oder kopieren Sie sie mit einem USB-Stick auf den Rechner. |
| „Ein Teil läuft schon oder ein Port ist belegt“ | Schließen Sie alte Fenster des Programms. Hilft das nicht, starten Sie den Rechner neu. |
| Das Programm bleibt beim Start mit einer Fehlermeldung stehen | Schließen Sie das Fenster und starten Sie noch einmal. |
| Das Programm erscheint in der falschen Sprache | Klicken Sie oben rechts auf *Deutsch* oder *English*. |
| Es klappt immer noch nicht | Startmenü → **Hilfepaket erstellen**. Schicken Sie die Datei, die auf dem Desktop entsteht, an die Person, die das Programm betreut. Sie enthält keine Antworten und keine Passwörter, kann aber Kennungen von Probanden nennen. |

Fehler melden und Fragen stellen können Sie unter [Issues](https://github.com/JulianVulpius/eeg-framework/issues).
Dafür brauchen Sie ein kostenloses GitHub-Konto.

## Was liegt wo?

| Ordner oder Datei | Inhalt |
| --- | --- |
| [`docs/`](docs/) | Handbuch, Installationsanleitung, Kurzanleitungen, Bilder, Unterlagen für Entwickler |
| [`docs/ai/`](docs/ai/) | ausführliche Beschreibung aller Module und Datenbanktabellen, gedacht als Kontext für KI-Assistenten |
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
installiert Git, Python und Node.js, falls sie fehlen, lädt dieses Repository herunter und richtet es ein. Von Hand geht
es so:

```bat
git clone https://github.com/JulianVulpius/eeg-framework.git
cd eeg-framework
setup.bat
```

- [Entwicklerhandbuch](docs/DEVELOPER.md) (Englisch): Einrichten, Starten, Tests, Release, Projektregeln.
- [Notizen zum Aufbau](docs/ENTWICKLUNG.md) (Englisch): wie das Programm gebaut ist und warum.
- [Tests](docs/TESTS.md): was jeder Testlauf prüft und was zu tun ist, wenn ein Test fehlschlägt.
- [Add-ons](docs/addons.md) und [Datenschutz](docs/datenschutz.md).
- [Referenz für KI-Assistenten](docs/ai/README.de.md) (Englisch): jedes Modul und jede Datenbanktabelle im Einzelnen.
  Der Code selbst hat keine Kommentare. Warum er so gebaut ist, steht dort.

## Lizenz

Copyright (C) 2026 Julian Vulpius

Das EEG Framework ist freie Software unter der [GNU Affero General Public License 3.0 oder später](LICENSE). Sie
dürfen es benutzen, weitergeben und verändern. Wenn Sie eine veränderte Fassung weitergeben oder
anderen über ein Netz bereitstellen, gilt dafür dieselbe Lizenz. Eine Gewährleistung gibt es nicht. Für die verwendete
Software gelten deren eigene Lizenzen: [Hinweise zu Drittsoftware](THIRD-PARTY-NOTICES.md).

## Zitieren

Wenn Sie das EEG Framework in der Forschung verwenden, zitieren Sie es bitte. Die Angabe finden Sie
auf GitHub auch unter *Cite this repository*, sie kommt aus [CITATION.cff](CITATION.cff):

> Vulpius, J. (2026). *EEG Framework* (Version 1.0.0) [Computer software]. https://github.com/JulianVulpius/eeg-framework
