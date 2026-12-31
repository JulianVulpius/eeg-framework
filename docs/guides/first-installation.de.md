# Erste Installation

## Was Sie brauchen

- Windows 10 oder 11 und etwa 5 Minuten. Administratorrechte sind nicht nötig, und das Programm kostet nichts.
- Ein Windows-Konto, das am Laborrechner alle benutzen. Ein anderes Windows-Konto sieht weder das Programm noch die Daten. Im Programm hat trotzdem jede Person ihr eigenes Konto.
- **`EEG-Framework-Installer.exe`** (blaues Symbol mit Pulslinie): [https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe)
- Der Rechner braucht bei der Installation Internet. Ohne Internet nehmen Sie **`EEG-Framework-Offline-Installer.exe`** (etwa 50 MB, enthält alles Nötige) von der Seite mit allen Dateien: [https://github.com/JulianVulpius/eeg-framework/releases/latest](https://github.com/JulianVulpius/eeg-framework/releases/latest)

## Installieren

1. Laden Sie die Setup-Datei herunter. Warnt der Browser, wählen Sie in Edge in der Downloadliste **…** → **Beibehalten** → **Mehr anzeigen** → **Trotzdem beibehalten**, in Chrome **Behalten**.
2. Doppelklicken Sie im Ordner *Downloads* auf die Setup-Datei.
3. Zeigt Windows „Der Computer wurde durch Windows geschützt“, klicken Sie auf **Weitere Informationen** und dann auf **Trotzdem ausführen**. Beide Meldungen erscheinen, weil die Datei keine kostenpflichtige digitale Signatur hat.
4. **Wählen Sie die Sprache** (Deutsch oder English).
5. Klicken Sie auf **Weiter**, bis der Knopf **Installieren** erscheint, und dann darauf. Das dauert etwa eine Minute. Mit **Fertigstellen** startet das Programm.

Später starten Sie das Programm im Startmenü mit **EEG Framework**. Das Setup installiert auch LabRecorder für Aufnahmen über LSL, der Haken dafür ist schon gesetzt.

## Erster Start

1. Das Programm richtet sich ein (ein paar Sekunden).
2. **„Ersten Administrator anlegen“:** Geben Sie Name und Passwort ein (mindestens 8 Zeichen, nicht nur Ziffern) und klicken Sie auf **Administrator anlegen**. Dieses Konto darf alles.
3. Das **Willkommensfenster** bietet den **Lernpfad** an. Darin bauen Sie Schritt für Schritt eine kleine Studie auf und führen die erste Sitzung durch. Das dauert etwa 40 Minuten, und Sie können jederzeit unterbrechen. Mit *Später* überspringen Sie ihn. Weitermachen können Sie über das **?** oben rechts.

Hilfe öffnet das **?** oben rechts oder die Taste **F1**. Wenn Sie das Fenster schließen, endet das Programm. Ihre Daten bleiben gespeichert.

## Was Ihr Labor festlegen sollte

- **Wer betreut das Programm bei Ihnen?** Bestimmen Sie eine Person und sagen Sie es allen. Hinweise in der App und in den Anleitungen verweisen auf sie.
- **Ein zweites Administratorkonto:** Legen Sie unter *Verwaltung → Konten & Rollen* ein zweites Konto mit der Rolle *Administrator* an. Dann hilft jemand weiter, wenn das erste Passwort verloren geht.
- **Neue Versionen:** Das Programm meldet sie nicht. Sehen Sie ab und zu auf der Seite mit allen Dateien nach (oben unter *Was Sie brauchen*).

## Ganz von vorne anfangen (zum Testen)

Das brauchen Sie nur, wenn das Programm schon einmal installiert war und Sie den ersten Start noch einmal sehen möchten. Die alten Daten werden dabei nur umbenannt, nicht gelöscht.

1. **Schließen Sie das EEG Framework.**
2. **Entfernen Sie das Programm:** Drücken Sie die Windows-Taste, tippen Sie `EEG Framework entfernen`, drücken Sie Enter und bestätigen Sie mit **Ja**. Kreuzen Sie bei der Frage nach den Daten nichts an, klicken Sie auf *Weiter* und dann auf **OK**. Es geht auch über *Einstellungen → Apps → Installierte Apps → EEG Framework → … → Deinstallieren*.
3. **Benennen Sie den Datenordner um:** Drücken Sie Windows-Taste + **R**, geben Sie `%LOCALAPPDATA%\EEG Framework` ein und drücken Sie Enter. Klicken Sie den Ordner **Daten** an, drücken Sie **F2** und nennen Sie ihn `Daten_alt`.
4. **Installieren** Sie wie oben. Der erste Start legt einen leeren Datenordner an. Danach kommen Administrator, Willkommensfenster und Rundgänge wie beim allerersten Mal. Die Version steht unten im Menü **?** oben rechts.

**Zurück zum alten Stand:** Schließen Sie das Programm, löschen Sie den neuen Ordner `Daten` und benennen Sie `Daten_alt` wieder in `Daten` um.

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| Der Virenschutz hält die Datei zurück | Bitten Sie die IT, die Datei freizugeben, oder kopieren Sie sie mit einem USB-Stick auf den Rechner. |
| „Ein Teil läuft schon oder ein Port ist belegt“ | Schließen Sie alte Fenster des Programms. Hilft das nicht, starten Sie den Rechner neu. |
| Das Fenster bleibt beim Start mit einer Fehlermeldung stehen | Schließen Sie das Fenster und starten Sie noch einmal. |
| Das Programm erscheint in der falschen Sprache | Klicken Sie oben rechts auf *Deutsch* oder *English*. |
| Es klappt immer noch nicht | Startmenü → **Hilfepaket erstellen**. Schicken Sie die Datei, die auf dem Desktop entsteht, an die Person, die das Programm betreut. Sie enthält keine Antworten und keine Passwörter, kann aber Kennungen von Probanden nennen. |

Ausführlich: [https://github.com/JulianVulpius/eeg-framework/blob/main/docs/INSTALLATION.de.md](https://github.com/JulianVulpius/eeg-framework/blob/main/docs/INSTALLATION.de.md)
