# EEG Framework installieren

Diese Anleitung ist für alle, die das EEG Framework **benutzen** möchten. Programmierkenntnisse brauchen Sie nicht. Die
kurze Fassung auf einer Seite: [Erste Installation](guides/first-installation.de.md). Wer am Programm selbst
arbeitet, liest [`DEVELOPER.md`](DEVELOPER.md). English version: [`INSTALLATION.md`](INSTALLATION.md).

## Was Sie brauchen

* einen Rechner mit **Windows 10 oder 11** (64 Bit),
* **Microsoft Edge** oder Google Chrome. Edge ist auf jedem Windows-Rechner vorhanden.
* eine der beiden Setup-Dateien. Beide installieren dasselbe Programm:
  * **`EEG-Framework-Installer.exe`** ist klein und lädt das Programm bei der Installation herunter. Der Rechner
    braucht dafür **Internet**.
    <https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe>
  * **`EEG-Framework-Offline-Installer.exe`** enthält alles (etwa 50 MB), z. B. für den USB-Stick.
    <https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Offline-Installer.exe>

  Alle Dateien: <https://github.com/JulianVulpius/eeg-framework/releases/latest>

Administratorrechte brauchen Sie **nicht**. Installiert wird nur für das Windows-Konto, mit dem Sie gerade angemeldet
sind. Ein anderes Windows-Konto am selben Rechner sieht weder das Programm noch die Daten. Am Laborrechner sollten
deshalb alle dasselbe Windows-Konto benutzen. Im Programm hat trotzdem jede Person ihr eigenes Konto. Geht das bei Ihnen
nicht, hilft ein gemeinsamer Server ([Handbuch, Kapitel 9b](MANUAL.de.md#9b-mehrere-laborrechner-mit-einem-server)).

## Installieren

1. Laden Sie die Setup-Datei herunter. Vielleicht warnt der Browser, die Datei werde selten heruntergeladen. Klicken Sie
   dann in **Edge** in der Downloadliste auf die drei Punkte **…** und auf *Beibehalten*, *Mehr anzeigen* und *Trotzdem
   beibehalten*. In **Chrome** wählen Sie *Behalten*.
2. Doppelklicken Sie auf die Setup-Datei.
3. Zeigt Windows den blauen Hinweis **„Der Computer wurde durch Windows geschützt“**, klicken Sie auf *Weitere
   Informationen* und dann auf *Trotzdem ausführen*. Dieser Hinweis und die Warnung des Browsers haben denselben Grund:
   Die Setup-Datei hat keine kostenpflichtige digitale Signatur. Nehmen Sie die Datei deshalb nur von der Seite des Projekts
   oder von einer Person, der Sie vertrauen.
4. **Wählen Sie die Sprache:** Deutsch oder English. Sie gilt für das Setup und für das Programm. Später kann jedes
   Konto seine Sprache oben rechts mit *Deutsch* oder *English* selbst ändern.
5. Gehen Sie mit **Weiter** durch die Seiten und klicken Sie auf **Installieren**. Das dauert etwa eine Minute. Den
   vorgeschlagenen Ordner übernehmen Sie am besten. Auf der Seite *Zusätzliche Aufgaben* sind ein Symbol auf dem Desktop
   und *LabRecorder für LSL-Aufnahmen mitinstallieren* schon angehakt. LabRecorder ist freie Software (MIT-Lizenz). Sie
   brauchen ihn nur für Aufnahmen mit LSL.
6. Auf der letzten Seite ist *EEG Framework starten* angehakt. **Fertigstellen** öffnet das Programm.

## Der erste Start

Das EEG Framework öffnet sich in einem eigenen Fenster. Beim ersten Start richtet es seine Datenbank ein, das dauert ein
paar Sekunden länger als später. Danach erscheint *Ersten Administrator anlegen*. Geben Sie Name und Passwort ein.
Dieses Konto darf alles. Wie es weitergeht, zeigt das Programm selbst: mit dem Willkommensfenster, den Rundgängen und
dem Handbuch (**?** oben rechts oder die Taste **F1**).

**Wenn Sie das Fenster schließen, endet das EEG Framework.**

Im Startmenü liegt ein Ordner *EEG Framework* mit fünf Einträgen:

| Eintrag | Wozu |
|---|---|
| **EEG Framework** | Der normale Start. Nur dieser Rechner erreicht das Programm, im Netz ist nichts sichtbar. |
| **EEG Framework im Labornetz (für Tablets)** | Wenn Probanden an Tablets im selben Netz arbeiten sollen. Oben im Fenster steht dann **Labornetz**. Ein Klick darauf zeigt die Adresse und einen QR-Code für die Tablets. |
| **Datenordner öffnen** | Zeigt Datenbank, Medien und Sicherungen. |
| **Hilfepaket erstellen** | Wenn etwas nicht klappt. Es entsteht eine Datei mit Protokollen für die Person, die das Programm betreut (siehe unten). |
| **EEG Framework entfernen** | Entfernt das Programm. Die Daten löscht es nur, wenn Sie das ausdrücklich ankreuzen. |

**Welche Version habe ich?** Das steht im Programm unten im Hilfemenü (**?** oben rechts).

## Wo liegen meine Daten?

Programm und Daten sind getrennt:

| Was | Wo |
|---|---|
| Programm | `%LOCALAPPDATA%\Programs\EEG Framework` |
| **Daten**: Datenbank, Medien, Aufnahmen, Sicherungen, Protokolle | `%LOCALAPPDATA%\EEG Framework\Daten` |

Den Datenordner öffnen Sie im Startmenü mit **Datenordner öffnen**. `%LOCALAPPDATA%` ist ein Ordner Ihres Windows-Kontos,
meist `C:\Users\<Name>\AppData\Local`. OneDrive gleicht ihn nicht ab, und so soll es für Forschungsdaten auch sein.

**Sichern:** Das EEG Framework sichert seine Daten beim Start von selbst, voreingestellt einmal am Tag. Die Sicherungen
liegen im Datenordner unter `backups`. Kopieren Sie den ganzen Datenordner ab und zu auf ein anderes Laufwerk, während
das EEG Framework **geschlossen** ist.

**Zurückspielen in der App:** *Verwaltung → Sicherungen*, Schritt für Schritt im Handbuch, Kapitel 9.

**Zurückspielen ohne die App:** Schließen Sie das EEG Framework und doppelklicken Sie im Programmordner auf
`scripts\restore.bat`. Ein Fenster listet die vorhandenen Sicherungen auf. Geben Sie dann in einer Eingabeaufforderung im
Programmordner `scripts\restore.bat <Name aus der Liste>` ein. Der Stand davor bleibt als Kopie im Datenordner.

## Eine neue Version installieren (Update)

**Gibt es eine neue Version?** Das Programm sucht nicht selbst danach. Neue Versionen stehen auf der
[Seite mit allen Dateien](https://github.com/JulianVulpius/eeg-framework/releases/latest). Mit einem kostenlosen Konto bei
GitHub bekommen Sie eine Nachricht: Klicken Sie auf der [Projektseite](https://github.com/JulianVulpius/eeg-framework) auf
„Watch“ und „Custom“ und haken Sie „Releases“ an.

Schließen Sie das EEG Framework und führen Sie die neue Setup-Datei aus, genau wie bei der ersten Installation. Das Setup
ersetzt das Programm. **Ihre Daten bleiben, wie sie sind.** Läuft das EEG Framework noch, wartet das Setup, bis Sie es
schließen.

Beim ersten Start der neuen Version passiert von selbst Folgendes:

1. **Sicherung vor dem Update.** Bevor das Programm die Datenbank ändert, legt es im Datenordner unter `backups` eine Kopie
   an: `eeg_backup_before_update_from_<alte Version>_<Datum>.zip`. Diese Sicherung wird nie automatisch gelöscht. Klappt sie
   nicht (z. B. weil der Platz fehlt), startet das Programm nicht und ändert nichts.
2. **Datenbank aktualisieren.** Danach bringt das Programm die Datenbank auf den neuen Stand.

**Installieren Sie nie eine ältere Version über eine neuere.** Das ältere Programm startet dann nicht. Es meldet „Diese
Daten wurden zuletzt mit Version … benutzt“ und verändert nichts. Installieren Sie die genannte Version oder eine
neuere.

## Deinstallieren

Öffnen Sie *Windows-Einstellungen → Apps → Installierte Apps → EEG Framework → Deinstallieren* oder wählen Sie im Startmenü
*EEG Framework entfernen*. Entfernt werden **das Programm** und die Anmeldung, die sich sein Fenster gemerkt hat.

Danach fragt ein Fenster, was mit den Daten passieren soll:

- **Nichts ankreuzen und *Weiter*:** Die Daten bleiben. Am Ende nennt ein Hinweis den Ordner, und eine neue Installation
  findet alles wieder.
- ***Auch alle lokalen Daten löschen* ankreuzen:** Nach einer zweiten Rückfrage wird der ganze Datenordner gelöscht,
  **auch die Sicherungen darin**. Das lässt sich nicht rückgängig machen. Kopieren Sie vorher heraus, was Sie behalten
  möchten.

Daten auf einem gemeinsamen Server werden nie gelöscht. Deinstalliert die IT das Programm ohne Fenster
(`/VERYSILENT`), bleiben die Daten immer erhalten.

## Auf einen anderen Rechner umziehen

1. Schließen Sie auf dem alten Rechner das EEG Framework und kopieren Sie den Datenordner, z. B. auf einen USB-Stick.
2. Installieren Sie das EEG Framework auf dem neuen Rechner, starten Sie es einmal und schließen Sie es wieder.
3. Kopieren Sie den Inhalt des alten Datenordners in den Datenordner des neuen Rechners und ersetzen Sie dabei vorhandene
   Dateien. Starten Sie dann das EEG Framework.

## Wenn etwas nicht klappt

**Erstellen Sie zuerst ein Hilfepaket.** Öffnen Sie im Startmenü *Hilfepaket erstellen*. Auf dem Desktop entsteht die
Datei `EEG-Framework-Help-Package_<Datum>.zip`. Das klappt auch, wenn das Programm selbst nicht mehr startet. In der
laufenden App gibt es das Paket unter *Verwaltung → Testzentrum → Hilfe und Übung* (dafür brauchen Sie das Recht
*Einstellungen: Ansehen*).

- **Enthalten sind** Version, Ordner, der Zustand der Datenbank **in Zahlen** und die Protokolle der letzten Starts.
- **Nicht enthalten sind** Datenbank, Antworten, Medien, Aufnahmen, Passwörter und Einstellungen. E-Mail-Adressen sind
  aus den Protokollen entfernt.
- Die Protokolle können Kontonamen und Kennungen von Probanden nennen. Sehen Sie deshalb kurz hinein,
  bevor Sie die Datei an die Person schicken, die das Programm betreut. Was alles darin ist, erklärt `LIESMICH.txt` (bei
  einer Installation auf Englisch `README.txt`).

| Was passiert | Was hilft |
|---|---|
| Beim Start steht „Diese Daten wurden zuletzt mit Version … benutzt“. | Installieren Sie die genannte Version oder eine neuere. An den Daten wurde nichts verändert. |
| Beim Start scheitert „Sicherung vor dem Update“. | Meist fehlt Platz auf dem Laufwerk. Schaffen Sie Platz und starten Sie neu. Solange die Sicherung nicht gelingt, bleibt die Datenbank unberührt. |
| Das Setup meldet „Der Ordner ist nicht leer und enthält kein EEG Framework“. | Es installiert nur in einen leeren oder neuen Ordner oder über ein vorhandenes EEG Framework. So löscht es keine fremden Dateien. Nehmen Sie den vorgeschlagenen Ordner oder einen neuen. |
| Ein Virenschutz hält die Setup-Datei zurück. | Die Datei ist neu und deshalb unbekannt. Bitten Sie die IT, sie freizugeben, oder geben Sie sie per USB-Stick weiter. |
| Das Setup sagt, das EEG Framework laufe noch. | Schließen Sie das Fenster des EEG Frameworks und wählen Sie im Setup *OK*. |
| Das Programm erscheint in der falschen Sprache. | Klicken Sie oben rechts auf *Deutsch* oder *English*, das geht auch auf der Anmeldeseite. Dauerhaft ändern Sie die Sprache, indem Sie die Setup-Datei noch einmal ausführen und die andere Sprache wählen. Ihre Daten bleiben dabei erhalten. |
| Kein Administrator kommt mehr in das Programm, zum Beispiel weil niemand das Passwort kennt. | Öffnen Sie im Explorer den Ordner `%LOCALAPPDATA%\Programs\EEG Framework\backend`. Klicken Sie oben in die Adresszeile, tippen Sie `cmd` und drücken Sie Enter. Geben Sie in dem schwarzen Fenster `venv\Scripts\python.exe manage.py create_admin` ein. Das Programm fragt nach dem Benutzernamen (*User name*) und zweimal nach einem neuen Passwort (*Password*). Beim Tippen des Passworts ist nichts zu sehen. Das genannte Konto ist danach Administrator mit dem neuen Passwort und ohne zweiten Faktor. Gibt es den Namen noch nicht, entsteht ein neues Konto. |
| Das Programm bleibt beim Start mit einer Fehlermeldung stehen. | Die Meldung nennt den Schritt und eine Protokolldatei im Datenordner (`logs`). Schließen Sie das Fenster und starten Sie noch einmal. Hilft das nicht, schicken Sie Meldung und Datei an die Person, die das Programm betreut. |
| „Ein Teil läuft schon oder ein Port ist belegt.“ | Ein altes Fenster ist noch offen, oder ein anderes Programm benutzt Port 8000 oder 8001. Schließen Sie alte Fenster oder starten Sie den Rechner neu. |
| Es öffnen sich ein schwarzes Fenster und der normale Browser statt des eigenen Fensters. | Auf dem Rechner fehlen Edge und Chrome. Das Programm arbeitet trotzdem: Es läuft im schwarzen Fenster, und der Browser zeigt die App. |
| Windows meldet „MSVCP140.dll wurde nicht gefunden“, oder *Geräte & Aufnahme* zeigt, dass LSL nicht geladen werden kann. | Dem Rechner fehlt „Microsoft Visual C++ Redistributable“. Die meisten Rechner haben es schon. Es ist kostenlos von Microsoft: `https://aka.ms/vs/17/release/vc_redist.x64.exe`. Die Installation braucht Administratorrechte, fragen Sie also die IT. Alles außer LSL funktioniert auch ohne. |
| LabRecorder fehlt. | Führen Sie die Setup-Datei noch einmal aus und setzen Sie den Haken. Liegt LabRecorder schon in einem anderen Ordner, tragen Sie den Pfad unter *Geräte & Aufnahme → Technik* ein. |
