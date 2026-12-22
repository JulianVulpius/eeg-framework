# Erste Installation – kurze Anleitung

## Was man braucht

- Windows 10 oder 11 und etwa 5 Minuten. Administratorrechte braucht es nicht, das Programm kostet nichts.
- **`EEG-Framework-Installer.exe`** (blaues Symbol mit Pulslinie), direkt: https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe – alle Dateien: https://github.com/JulianVulpius/eeg-framework/releases/latest. Es lädt das Programm bei der Installation herunter; der Rechner braucht dafür Internet.
- Ohne Internet: **`EEG-Framework-Offline-Installer.exe`** (etwa 50 MB, alles darin).

## Installieren

1. Die Setup-Datei herunterladen. Warnt der Browser: in Edge in der Download-Liste **…** → **Beibehalten** → **Mehr anzeigen** → **Trotzdem beibehalten**, in Chrome **Behalten**.
2. Die Setup-Datei doppelklicken.
3. Zeigt Windows „Der Computer wurde durch Windows geschützt“: **Weitere Informationen**, dann **Trotzdem ausführen**. Beide Meldungen kommen, weil die Datei nicht kostenpflichtig signiert ist.
4. **Sprache wählen** (Deutsch oder English).
5. **Weiter** bis **Installieren** (etwa eine Minute), dann **Fertigstellen**. Das Programm startet.

Später startet es über das Startmenü: **EEG Framework**. LabRecorder für Aufnahmen über LSL installiert das Setup mit (der Haken ist schon gesetzt).

## Erster Start

1. Das Programm richtet sich ein (ein paar Sekunden).
2. **„Ersten Administrator anlegen“:** Name und Passwort eingeben (mindestens 8 Zeichen, nicht nur Zahlen), dann **Administrator anlegen**. Dieses Konto darf alles.
3. Das **Willkommen-Fenster** bietet den **Lernpfad** an: Sie bauen selbst eine kleine Studie, etwa 40 Minuten, jederzeit unterbrechbar. *Später* überspringt ihn; fortsetzen über das **?** oben rechts.

Hilfe gibt es über das **?** oben rechts oder **F1**. Das Fenster zu schließen beendet das Programm; die Daten bleiben gespeichert.

## Ganz von vorne anfangen (zum Testen)

Nur wenn das Programm schon einmal installiert war und Sie den ersten Start noch einmal sehen wollen. Die alten Daten werden beiseitegelegt, nicht gelöscht.

1. **Das EEG Framework schließen.**
2. **Programm entfernen:** Windows-Taste, `EEG Framework entfernen` tippen, Enter, mit **Ja** bestätigen. Auf die Frage nach den Daten nichts ankreuzen, *Weiter*, dann **OK**. Oder über *Einstellungen → Apps → Installierte Apps → EEG Framework → … → Deinstallieren*.
3. **Alte Daten beiseitelegen:** Windows-Taste + **R**, `%LOCALAPPDATA%\EEG Framework`, Enter. Den Ordner **Daten** anklicken, **F2**, `Daten_alt`, Enter.
4. **Installieren** wie oben. Der erste Start legt einen leeren Datenordner an; danach kommen Administrator, Willkommen-Fenster und Rundgänge wie bei einem Neuling. Die Version steht unter dem **?** oben rechts, ganz unten.

**Zurück zum alten Stand:** Programm schließen, den neuen Ordner `Daten` löschen, `Daten_alt` in `Daten` umbenennen.

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| Der Virenschutz hält die Datei zurück | Die Datei per USB-Stick weitergeben oder die IT bitten, sie freizugeben. |
| „Ein Teil läuft schon oder ein Port ist belegt“ | Alte Fenster des Programms schließen. Hilft das nicht: Rechner neu starten. |
| Die Startseite bleibt mit einer Fehlermeldung stehen | Fenster schließen und noch einmal starten. |
| Das Programm ist in der falschen Sprache | Oben rechts auf *Deutsch* / *English* klicken. |
| Es klappt immer noch nicht | Startmenü → **Hilfe-Paket erstellen**. Die Datei auf dem Desktop an die Betreuung schicken. Sie enthält keine Forschungsdaten und keine Passwörter. |

Ausführlich: die Installationsanleitung auf der Seite des Projekts, https://github.com/JulianVulpius/eeg-framework/blob/main/docs/INSTALLATION.md
