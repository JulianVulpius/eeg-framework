# Erste Installation

## Was Sie brauchen

- Windows 10 oder 11 und etwa 5 Minuten. Administratorrechte sind nicht nötig, und das Programm kostet nichts.
- **`EEG-Framework-Installer.exe`** (blaues Symbol mit Pulslinie): https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe
- Der Rechner braucht bei der Installation Internet. Ohne Internet nehmen Sie **`EEG-Framework-Offline-Installer.exe`** (etwa 50 MB, alles darin) von der Seite mit allen Dateien: https://github.com/JulianVulpius/eeg-framework/releases/latest

## Installieren

1. Laden Sie die Setup-Datei herunter. Warnt der Browser, wählen Sie in Edge in der Downloadliste **…** → **Beibehalten** → **Mehr anzeigen** → **Trotzdem beibehalten**, in Chrome **Behalten**.
2. Doppelklicken Sie auf die Setup-Datei.
3. Zeigt Windows „Der Computer wurde durch Windows geschützt“, klicken Sie auf **Weitere Informationen** und dann auf **Trotzdem ausführen**. Beide Meldungen kommen, weil die Datei nicht kostenpflichtig signiert ist.
4. **Wählen Sie die Sprache** (Deutsch oder English).
5. Klicken Sie auf **Weiter** bis **Installieren** (etwa eine Minute), dann auf **Fertigstellen**. Das Programm startet.

Später starten Sie das Programm im Startmenü mit **EEG Framework**. Das Setup installiert auch LabRecorder für Aufnahmen über LSL. Der Haken dafür ist schon gesetzt.

## Erster Start

1. Das Programm richtet sich ein (ein paar Sekunden).
2. **„Ersten Administrator anlegen“:** Geben Sie Name und Passwort ein (mindestens 8 Zeichen, nicht nur Zahlen) und klicken Sie auf **Administrator anlegen**. Dieses Konto darf alles.
3. Das **Willkommensfenster** bietet den **Lernpfad** an. Darin bauen Sie selbst eine kleine Studie. Das dauert etwa 40 Minuten, und Sie können jederzeit unterbrechen. *Später* überspringt ihn. Fortsetzen können Sie ihn über das **?** oben rechts.

Hilfe gibt es über das **?** oben rechts oder mit **F1**. Wenn Sie das Fenster schließen, endet das Programm. Ihre Daten bleiben gespeichert.

## Ganz von vorne anfangen (zum Testen)

Das brauchen Sie nur, wenn das Programm schon einmal installiert war und Sie den ersten Start noch einmal sehen möchten. Die alten Daten werden dabei nur umbenannt, nicht gelöscht.

1. **Schließen Sie das EEG Framework.**
2. **Entfernen Sie das Programm:** Drücken Sie die Windows-Taste, tippen Sie `EEG Framework entfernen`, drücken Sie Enter und bestätigen Sie mit **Ja**. Kreuzen Sie bei der Frage nach den Daten nichts an, klicken Sie auf *Weiter* und dann auf **OK**. Es geht auch über *Einstellungen → Apps → Installierte Apps → EEG Framework → … → Deinstallieren*.
3. **Benennen Sie den Datenordner um:** Drücken Sie Windows-Taste + **R**, geben Sie `%LOCALAPPDATA%\EEG Framework` ein und drücken Sie Enter. Klicken Sie den Ordner **Daten** an, drücken Sie **F2** und nennen Sie ihn `Daten_alt`.
4. **Installieren** Sie wie oben. Der erste Start legt einen leeren Datenordner an. Danach kommen Administrator, Willkommensfenster und Rundgänge wie beim allerersten Mal. Die Version steht ganz unten im Menü **?** oben rechts.

**Zurück zum alten Stand:** Schließen Sie das Programm, löschen Sie den neuen Ordner `Daten` und benennen Sie `Daten_alt` wieder in `Daten` um.

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| Der Virenschutz hält die Datei zurück | Geben Sie die Datei per USB-Stick weiter oder bitten Sie die IT, sie freizugeben. |
| „Ein Teil läuft schon oder ein Port ist belegt“ | Schließen Sie alte Fenster des Programms. Hilft das nicht, starten Sie den Rechner neu. |
| Die Startseite bleibt mit einer Fehlermeldung stehen | Schließen Sie das Fenster und starten Sie noch einmal. |
| Das Programm ist in der falschen Sprache | Klicken Sie oben rechts auf *Deutsch* oder *English*. |
| Es klappt immer noch nicht | Startmenü → **Hilfepaket erstellen**. Schicken Sie die Datei auf dem Desktop an die Person, die das Programm betreut. Sie enthält keine Forschungsdaten und keine Passwörter. |

Ausführlich steht alles in der Installationsanleitung auf der Seite des Projekts: https://github.com/JulianVulpius/eeg-framework/blob/main/docs/INSTALLATION.md
