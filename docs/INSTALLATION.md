# EEG Framework installieren

Diese Anleitung ist für alle, die das EEG Framework **benutzen** wollen. Programmierkenntnisse, Python oder
Node.js sind nicht nötig. Wer am Programm selbst arbeitet, liest [`DEVELOPER.md`](DEVELOPER.md).
English version: [`INSTALLATION.en.md`](INSTALLATION.en.md).

## Was Sie brauchen

* einen Rechner mit **Windows 10 oder 11** (64 Bit),
* eine der beiden Setup-Dateien. Beide installieren dasselbe Programm:
  * **`EEG-Framework-Installer.exe`** (klein): lädt das Programm während der Installation herunter und prüft es.
    Der Rechner braucht dafür **Internet**. Direkt:
    <https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe>
  * **`EEG-Framework-Offline-Installer.exe`** (etwa 50 MB): enthält alles, z. B. für den USB-Stick. Direkt:
    <https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Offline-Installer.exe>

  Alle Dateien: <https://github.com/JulianVulpius/eeg-framework/releases/latest>
* **Microsoft Edge** oder Google Chrome. Edge ist auf jedem Windows-Rechner vorhanden.

Administratorrechte braucht die Installation **nicht**. Sie gilt für das Windows-Konto, mit dem sie ausgeführt wird.

## Installieren

1. Die Setup-Datei herunterladen. Warnt der Browser, die Datei werde selten heruntergeladen: in **Edge** in der
   Download-Liste auf die drei Punkte **…** klicken, dann *Beibehalten*, *Mehr anzeigen* und *Trotzdem beibehalten*;
   in **Chrome** *Behalten* wählen. Die Warnung hat denselben Grund wie der Hinweis in Schritt 3.
2. Die Setup-Datei doppelklicken.
3. Zeigt Windows einen blauen Hinweis **„Der Computer wurde durch Windows geschützt“**: auf *Weitere
   Informationen* und dann *Trotzdem ausführen* klicken. Der Hinweis erscheint, weil die Setup-Datei keine gekaufte
   digitale Unterschrift trägt. Nehmen Sie die Datei nur von der Seite des Projekts oder von einer Person, der Sie
   vertrauen.
4. **Sprache wählen:** Deutsch oder English. Die Wahl gilt für das Setup **und** für das Programm: Startseite,
   Anmeldung, Handbuch und neue Konten beginnen in dieser Sprache. Jedes Konto kann seine Sprache später selbst
   wechseln (Sprachknopf oben rechts im Programm, *Deutsch* / *English*).
5. Mit **Weiter** durch die Seiten gehen, dann **Installieren**. Das dauert etwa eine Minute. Auf der Seite
   *Zusätzliche Aufgaben* ist *LabRecorder für LSL-Aufnahmen mitinstallieren* angehakt (wenn die Setup-Datei ihn
   enthält): LabRecorder ist freie Software (MIT-Lizenz) und nur für Aufnahmen mit LSL nötig. Das EEG Framework
   startet ihn dann selbst.
6. Auf der letzten Seite ist *EEG Framework starten* angehakt: **Fertigstellen** öffnet das Programm.

Danach gibt es im Startmenü den Eintrag **EEG Framework** und, wenn gewählt, ein Symbol auf dem Desktop.

## Der erste Start

Das EEG Framework öffnet sich in einem eigenen Fenster. Beim ersten Start richtet es seine Datenbank ein; die
Startseite zeigt die Schritte, das dauert einige Sekunden länger als später. Dann erscheint *Ersten Administrator
anlegen*: Name und Passwort wählen. Das ist Ihr Konto. Wie es weitergeht, zeigt das Programm selbst: das
Willkommensfenster, die Rundgänge und das Handbuch (**?** oben rechts oder die Taste **F1**).

**Fenster schließen beendet das EEG Framework.**

Im Startmenü liegt ein Ordner *EEG Framework* mit fünf Einträgen:

| Eintrag | Wozu |
|---|---|
| **EEG Framework** | der normale Start: nur dieser Rechner, nichts ist im Netz erreichbar |
| **EEG Framework im Labornetz (für Tablets)** | wenn Probanden an Tablets im selben Netz arbeiten sollen; das Programm öffnet sich im eigenen Fenster, oben steht **Labornetz**. Ein Klick zeigt die Adresse und einen QR-Code für die Tablets |
| **Datenordner öffnen** | zeigt, wo Datenbank, Medien und Sicherungen liegen |
| **Hilfe-Paket erstellen** | wenn etwas nicht klappt: eine Datei mit Protokollen für die Betreuung (siehe unten) |
| **EEG Framework entfernen** | entfernt das Programm; die Daten nur, wenn Sie es ausdrücklich ankreuzen |

**Welche Version habe ich?** Im Programm: **?** oben rechts, ganz unten im Hilfe-Menü.

## Wo liegen meine Daten?

Programm und Daten sind getrennt:

| Was | Wo |
|---|---|
| Programm | `%LOCALAPPDATA%\Programs\EEG Framework` |
| **Daten**: Datenbank, Medien, Aufnahmen, Sicherungen, Protokolle | `%LOCALAPPDATA%\EEG Framework\Daten` |

Den Datenordner öffnet der Eintrag **Datenordner öffnen** im Startmenü. `%LOCALAPPDATA%` ist ein Ordner Ihres
Windows-Kontos (meist `C:\Users\<Name>\AppData\Local`); er wird nicht mit OneDrive abgeglichen. So soll es für
Forschungsdaten sein.

**Sichern:** Das EEG Framework legt beim Start von selbst Sicherungen an (Ordner `backups` im Datenordner;
einstellbar unter *Verwaltung → Sicherungen*). Für eine Sicherung außerhalb des Rechners kopieren Sie den ganzen
Datenordner auf ein anderes Laufwerk, während das EEG Framework **geschlossen** ist.

**Sichern und zurückspielen in der App:** *Verwaltung → Sicherungen* zeigt alle Sicherungen, legt eine
neue an (*Sicherung erstellen*), lädt sie herunter und **bestellt** das Zurückspielen: Sie tippen den Namen der Sicherung
ein, schließen das EEG Framework und starten es wieder. Der Start spielt die Sicherung ein, bevor die App öffnet.
Der Stand von vorher bleibt als Kopie im Datenordner (Handbuch, Kapitel 9).

**Ohne die App zurückspielen:** Das EEG Framework schließen. Im Programmordner `restore.bat` doppelklicken: Es
zeigt die Sicherungen. Dann in einer Eingabeaufforderung im Programmordner `restore.bat <Name aus der Liste>`.

## Eine neue Version installieren (Update)

Das EEG Framework schließen und die neue Setup-Datei ausführen, wie bei der ersten Installation. Das Setup
ersetzt das Programm; **die Daten bleiben, wie sie sind**.

Beim ersten Start der neuen Version geschieht von selbst:

1. **Sicherung vor dem Update.** Bevor irgendetwas an der Datenbank geändert wird, legt das Programm eine Kopie von
   ihr an: `eeg_backup_vor_update_von_<alte Version>_<Datum>.zip` im Datenordner unter `backups`. Diese Sicherung
   wird nie automatisch gelöscht. Klappt sie nicht (z. B. kein Platz), startet das Programm nicht und ändert nichts.
2. Dann bringt es die Datenbank auf den neuen Stand.

Läuft das EEG Framework noch, sagt das Setup das und wartet, bis es geschlossen ist.

**Nie eine ältere Version über eine neuere installieren.** Sollte es doch geschehen, startet das ältere Programm
nicht: Es meldet „Diese Daten wurden zuletzt mit Version … benutzt“ und verändert nichts. Die genannte (oder eine
neuere) Version installieren, dann geht es weiter.

**Datenordner aus der Entwicklung vor Version 1.0** lassen sich nicht übernehmen. Der Start meldet dann „This
database comes from a development version before 1.0“ und ändert nichts. Abhilfe: den Ordner `Daten` umbenennen;
das Programm beginnt dann mit einem leeren Datenordner.

## Deinstallieren

*Windows-Einstellungen → Apps → Installierte Apps → EEG Framework → Deinstallieren* (oder der Eintrag im
Startmenü). Entfernt wird **das Programm** (und die gemerkte Anmeldung des Fensters).

Ein Fenster fragt danach, was mit den Daten passieren soll:

- **Nichts ankreuzen, *Weiter*:** Die Daten bleiben. Am Ende nennt ein Hinweis den Ordner, und eine neue
  Installation findet alles wieder.
- ***Auch alle lokalen Daten löschen* ankreuzen:** Nach einer zweiten Rückfrage wird der ganze Datenordner
  gelöscht, **auch die Sicherungen darin**. Das lässt sich nicht rückgängig machen. Eine Sicherung, die Sie
  behalten wollen, kopieren Sie vorher heraus.

Daten auf einem gemeinsamen Server werden nie gelöscht. Verteilt eine IT-Abteilung die Deinstallation ohne
Fenster (`/VERYSILENT`), bleiben die Daten immer liegen.

## Auf einen anderen Rechner umziehen

1. Auf dem alten Rechner das EEG Framework schließen und den Datenordner kopieren (z. B. auf einen USB-Stick).
2. Auf dem neuen Rechner das EEG Framework installieren, einmal starten und wieder schließen.
3. Den Inhalt des kopierten Datenordners in den Datenordner des neuen Rechners kopieren (vorhandene Dateien
   ersetzen) und das EEG Framework starten.

## Wenn etwas nicht klappt

**Zuerst: das Hilfe-Paket.** Startmenü → *Hilfe-Paket erstellen*. Es legt die Datei
`EEG-Framework-Hilfepaket_<Datum>.zip` auf den Desktop und zeigt sie an. Darin: Version, Ordner, der Zustand der
Datenbank **in Zahlen** und die Protokolle der letzten Starts. **Nicht** darin: die Datenbank, Antworten, Medien,
Aufnahmen, Kennwörter, Einstellungen; E-Mail-Adressen sind aus den Protokollen entfernt. Protokolle können
Kontonamen und Kennungen von Probanden nennen. Deshalb einmal hineinsehen (`LIESMICH.txt`, bei einer Installation
auf Englisch `README.txt`), dann die Datei der Person schicken, die das EEG Framework
betreut. Das geht auch, wenn das Programm selbst nicht mehr startet. Läuft das Programm, gibt es dasselbe Paket
auch darin: *Verwaltung → Testzentrum → Hilfe und Übung* oder im Hilfe-Menü (**?**) *Hilfe-Paket herunterladen*
(mit dem Recht *Einstellungen: Ansehen*).

| Was passiert | Was hilft |
|---|---|
| Beim Start steht „Diese Daten wurden zuletzt mit Version … benutzt“. | Es ist eine ältere Version installiert als die, mit der die Daten zuletzt benutzt wurden. Die genannte oder eine neuere Version installieren. An den Daten wurde nichts verändert. |
| Beim Start scheitert „Sicherung vor dem Update“. | Meist fehlt Platz auf dem Laufwerk. Platz schaffen und neu starten – solange die Sicherung nicht gelingt, wird die Datenbank nicht angefasst. |
| Windows zeigt „Der Computer wurde durch Windows geschützt“ und „Unbekannter Herausgeber“. | *Weitere Informationen* → *Trotzdem ausführen* (siehe oben). Der Hinweis kommt, weil die Setup-Datei nicht signiert ist; ein Zertifikat dafür kostet Geld. |
| Ein Virenschutz hält die Setup-Datei zurück. | Die Datei ist neu und unbekannt. Die IT-Betreuung bitten, sie freizugeben, oder die Datei direkt (USB-Stick) statt per Download übergeben. |
| Das Setup sagt, das EEG Framework laufe noch. | Das Fenster des EEG Frameworks schließen, im Setup *OK* wählen. |
| Das Programm beginnt in der falschen Sprache. | Für den Moment: der Sprachknopf oben rechts (*Deutsch* / *English*), auch auf der Anmeldeseite. Auf Dauer: die Setup-Datei noch einmal ausführen und auf der ersten Seite die andere Sprache wählen – die Daten bleiben, die Einträge im Startmenü wechseln die Sprache mit. Nach der Anmeldung gilt die Sprache des Kontos. |
| Nach dem Start bleibt die Startseite mit einer Fehlermeldung stehen. | Die Meldung nennt den Schritt und eine Protokolldatei im Datenordner (`logs`). Fenster schließen, noch einmal starten; bleibt es dabei, Meldung und Datei an die Betreuung geben. |
| „Ein Teil läuft schon oder ein Port ist belegt.“ | Ein anderes Programm benutzt Port 8000 oder 8001, oder ein altes Fenster ist noch offen. Alte Fenster schließen; sonst den Rechner neu starten. |
| Es öffnet sich ein schwarzes Fenster und der normale Browser statt des eigenen Fensters. | Auf dem Rechner fehlen Edge und Chrome. Das Programm arbeitet trotzdem – im schwarzen Fenster läuft es, der Browser zeigt die App. |
| Windows meldet „MSVCP140.dll wurde nicht gefunden“, oder *Geräte & Aufnahme* zeigt, dass LSL nicht geladen werden kann. | Dem Rechner fehlt die Laufzeit „Microsoft Visual C++ Redistributable“ (fast jeder Windows-Rechner hat sie, weil viele Programme sie mitbringen). Sie ist kostenlos von Microsoft: `https://aka.ms/vs/17/release/vc_redist.x64.exe` – die Installation braucht Administratorrechte, also die IT-Betreuung bitten. Alles außer LSL arbeitet auch ohne sie. |
| Ich nehme mit LabRecorder auf (LSL). | Mit dem Haken im Setup ist LabRecorder dabei: in der Präsentation oder unter *Geräte & Aufnahme* auf **LabRecorder starten** klicken – die App startet ihn mit eingeschalteter Fernsteuerung. Ohne den Haken: LabRecorder (kostenlos, MIT-Lizenz) nach `tools\LabRecorder` im Programmordner entpacken oder den Pfad unter *Geräte & Aufnahme → Einstellungen* eintragen. Die Aufnahmen liegen im Datenordner unter `lsl_recordings`. |
| Tablets im Labor sollen mitarbeiten (Labornetz). | Startmenü → *EEG Framework im Labornetz (für Tablets)*. Beim ersten Mal fragt die Windows-Firewall – für *Private Netzwerke* zulassen. Mehr im Handbuch, Kapitel 10. |

## Für die Betreuung: die Setup-Datei bauen

Die Setup-Dateien baut `installer_bauen.bat` im Projektordner oder der Ablauf auf GitHub nach einem Tag
`v<Version>`. Die Schritte stehen in [`DEVELOPER.md`](DEVELOPER.md), Abschnitt 6.
