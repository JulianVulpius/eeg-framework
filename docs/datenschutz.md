# Datenschutz: welche Daten die App speichert und wie lange

Diese Seite beschreibt, welche personenbezogenen Daten das EEG Framework speichert, wo sie liegen und welche
Werkzeuge die App für Datensparsamkeit, Zugriffsschutz und Löschung bietet. Sie ist eine technische
Beschreibung als Grundlage für das Verzeichnis der Verarbeitungstätigkeiten und die Abstimmung mit dem
Datenschutzbeauftragten der Einrichtung - **keine Rechtsberatung**.

## 1. Wo die Daten liegen

Alles bleibt auf dem Laptop/Server, auf dem die App läuft. Es gibt keine Cloud-Dienste und keine Übertragung
an Dritte.

| Ort | Inhalt |
|---|---|
| `backend\db.sqlite3` | Datenbank: Studien, Probandenprofile, Sitzungen, Antworten, Konten, Audit-Log, Postausgang, Einstellungen |
| `media\` | hochgeladene Dateien: EEG-/XDF-Aufnahmen, Dokumente, Stimuli, Mediathek; `media\_trash\` = ersetzte/gelöschte Aufnahmen |
| `lsl_recordings\` | XDF-Dateien von LabRecorder vor dem Import; `imported\` = Originale nach dem Import |
| `outbox\` | E-Mails als `.eml` (Modus `file`) |
| `engine\logs\` | Trigger-Protokolle (Zeitstempel und Triggerwerte, keine Namen) |
| `backups\` | Sicherungen (`backup.bat`, automatische Sicherung beim Start): Datenbank, `media\` und XDF-Dateien |
| `backend\db_before_restore_*.sqlite3`, `media_before_restore_*\` | Stand vor einer Wiederherstellung (`restore.bat`), bis er von Hand gelöscht wird |
| `backend\logs\` | Fehlerprotokoll des stabilen Servers (Iteration 14): Fehlermeldungen, Adressen der Anfragen, keine Inhalte |
| `backend\.secret_key` | Schlüssel dieser Installation für Anmeldesitzungen (Iteration 14) - nicht weitergeben, nicht in git |

## 2. Welche personenbezogenen Daten

| Daten | Wo | Zugriff |
|---|---|---|
| Probanden-Kennung (z. B. S001) | Probandenprofil, Sitzungen, Export | alle mit Recht *Probanden* bzw. *Sitzungen* |
| Vorname, Nachname, Geburtsdatum | Probandenprofil | nur mit Recht *Personenbezogene Daten: Ansehen*; sonst liefert die API leere Felder |
| Geschlecht, Alter zur Sitzung | Profil, Export (`age_at_session` wird berechnet, das Geburtsdatum wird nicht exportiert) | Export-Recht |
| Antworten aus Fragebögen, Notizen | Sitzungen | Rechte *Sitzungen*/*Berichte* (auch nur für eine Studie über Studienrollen) |
| Zusatzformulare zu Probanden (Iteration 14, z. B. Händigkeit, Sehhilfe, Medikamente) | Probandenprofil | nur mit Recht *Probanden* (lesen und bearbeiten); die Person selbst sieht sie unter *Meine Daten* |
| Biosignale (EEG, Herzfrequenz …) | Aufnahmen, Biosignal-Tabelle | wie oben |
| Lesebestätigungen von Dokumenten | Sitzung (Zeitpunkt, bestätigendes Konto) | wie oben |
| Benutzerkonten | Benutzername, E-Mail-Adresse, Rollen, Sprache | Administration (*Benutzer*) |
| Probandenkonten (optional) | Konto mit E-Mail-Adresse, verknüpft mit dem Profil | Administration; die Person selbst sieht unter *Meine Daten* nur ihre eigenen Daten |
| Audit-Log | Benutzername, IP-Adresse, Aktion, Ziel | Administration |
| Postausgang | Empfängeradresse, Betreff, Text der Mitteilung (nie ein Passwort) | Administration |

Empfehlung: In Studien nur die **Kennung** verwenden und Namen/Geburtsdatum nur eintragen, wenn sie für die
Studie gebraucht werden. Rollen ohne *Personenbezogene Daten* sehen dann ausschließlich Kennungen.

## 3. Aufbewahrung und Löschung

* **Audit-Log und Postausgang** (*Administration → Einstellungen → Aufbewahrung*): Frist in Tagen
  (0 = unbegrenzt, sonst 30-3650). Ältere Einträge löscht `start.bat` bei jedem Start
  (`manage.py cleanup_logs`) oder der Knopf *Jetzt bereinigen*; beim Postausgang auch die `.eml`-Datei. Vorher
  kann das Audit-Log als CSV gesichert werden. Die Bereinigung selbst wird im Audit-Log vermerkt.
* **Forschungsdaten** (Sitzungen, Antworten, Aufnahmen, Lesebestätigungen) werden **nie automatisch**
  gelöscht. Löschen geht einzeln über den Löschdialog (zeigt vorher alles, was mitgelöscht wird; eine Sitzung
  braucht die Eingabe der Probanden-Kennung). Dateien gelöschter Aufnahmen landen in `media\_trash\` und werden
  erst mit `manage.py cleanup_orphans --empty-trash` endgültig entfernt.
* **Probandenprofil löschen**: geht nur, wenn keine Sitzungen mehr darauf zeigen (Schutz der Forschungsdaten).
  Für eine Anonymisierung stattdessen Namen und Geburtsdatum leeren; die Kennung bleibt.
* **Konten** werden deaktiviert statt gelöscht, damit *erstellt von*/Audit-Log lesbar bleiben.
* **Sicherungen** enthalten alle Daten: nur auf verschlüsselten Laufwerken ablegen und alte Sicherungen nach
  der Aufbewahrungsfrist der Studie löschen. Die **automatische Sicherung** (Iteration 14, *Administration →
  Einstellungen*) behält nur die eingestellte Anzahl automatischer Sicherungen (Standard 14) und löscht ältere
  selbst; von Hand angelegte Sicherungen bleiben, bis sie von Hand gelöscht werden. Gelöschte Daten sind in älteren
  Sicherungen noch enthalten, bis diese wegfallen - bei Löschanfragen (Art. 17 DSGVO) die Frist der Sicherungen
  angeben oder die betroffenen Sicherungen löschen.
* **Wiederherstellung** (`restore.bat`): der Stand davor bleibt als `db_before_restore_*` / `media_before_restore_*`
  erhalten und enthält damit alle Daten - nach der Prüfung löschen.
* **Übungsstudien** der Rundgänge (Iteration 14) enthalten nur erfundene Kennungen (`UEB-…`) und Übungsantworten;
  sie sind nur für das eigene Konto (und die Administration) sichtbar und werden mit *Übungsstudie löschen*
  vollständig entfernt. Echte Probandendaten gehören nicht hinein.
* Außerhalb der App: XDF-Originale in `lsl_recordings\imported\` und Trigger-Protokolle in `engine\logs\`
  von Hand löschen, wenn sie nicht mehr gebraucht werden.

## 4. Zugriffsschutz

* Anmeldung für jede Seite und jede Datei (`/media/` nur für angemeldete Konten).
* Rechte je Bereich und Stufe (keine / ansehen / bearbeiten / löschen), Studienrollen für einzelne Studien.
* Sperre nach falschen Passwörtern und automatische Abmeldung bei Inaktivität (beides einstellbar unter
  *Administration → Einstellungen*); Startpasswörter müssen bei der ersten Anmeldung geändert werden.
* Probandenmodus (Kiosk): der Browser ist auf die laufende Sitzung beschränkt, Verlassen nur mit PIN/Passwort.
* Audit-Log für heikle Aktionen (Anmeldungen, Sperren, Konten, Rollen, Löschungen, Exporte, Importe,
  Einstellungen).
* Seit Iteration 14 hat jede Installation einen eigenen geheimen Schlüssel (`backend\.secret_key`, wird beim
  ersten Start erzeugt); der stabile Server (`start.bat lan`) zeigt keine Fehlerdetails im Browser.
* Zusatzformulare zu Probanden sind nur mit dem Recht *Probanden* lesbar, auch wenn ein Konto sonst Formulare lesen
  darf (Liste, Suche, CSV).
* **Grenzen:** Der Labornetz-Modus (`start.bat lan`) nutzt HTTP ohne Verschlüsselung - nur in einem
  vertrauenswürdigen Netz verwenden. Seit Iteration 17 zeigt die Engine im Labornetz-Modus ihren Stand (LSL-Streams,
  Quellen, Live-Ansicht der Herzrate) auch Tablets im Labornetz; die Engine hat keine Anmeldung, lesen kann das also
  jedes Gerät im Labornetz, das die App-Adresse vorgibt. Namen stehen dort nicht (nur die Probanden-Kennung im
  Dateinamen einer laufenden Aufnahme), der Kopplungscode der Smartwatch-Brücke bleibt am Laborrechner, Trigger und
  Aufnahmen steuert nur der Laborrechner. LSL-Streams selbst sind im Labornetz ohnehin für alle Geräte sichtbar
  (Modus *Labor*). Die Datenbank selbst ist nicht verschlüsselt: Laptop mit Festplattenverschlüsselung (BitLocker)
  und gesperrtem Windows-Konto betreiben.

## 5. Export und Weitergabe

* Der Export (*Sitzungen → Export*) enthält Kennung, Geschlecht, Alter zur Sitzung, Antworten, Geräte,
  Aufnahmen und Marker - keine Namen und kein Geburtsdatum. Jeder Export steht im Audit-Log.
* Aufnahmedateien können selbst personenbezogene Angaben enthalten (z. B. Dateinamen oder Kopfzeilen der
  Aufnahmesoftware): vor einer Weitergabe prüfen.
* Der BIDS-Export (Iteration 10) nutzt als Probanden-Kennung das Pseudonym (nur Buchstaben und Ziffern) und
  enthält Geschlecht und Alter, aber keine Namen, Geburtsdaten oder Aufnahmezeiten. Die Original-XDF-Dateien in
  `sourcedata/` enthalten die Kopfzeilen von LabRecorder (u. a. Rechnername und Datum der Aufnahme) - vor einer
  Veröffentlichung prüfen oder `sourcedata/` weglassen.
* **Import** (*Sitzungen → Daten importieren*, Iteration 11): Namen und Geburtsdatum aus einer Probandenliste werden
  nur mit dem Recht *Personenbezogene Daten: Bearbeiten* übernommen, sonst ignoriert (mit Hinweis); Studien- und
  Gruppenzuordnungen nur mit *Studien: Bearbeiten* für diese Studie. Antworten und Ergebnisse nur für Sitzungen, die
  das Konto bearbeiten darf. Jede Datei wird erst geprüft; jeder Import steht mit Dateiname und Zählung (ohne Inhalte)
  im Audit-Log. Die hochgeladene Datei selbst wird nicht gespeichert - die Quelldatei (z. B. eine Excel-Liste mit
  Namen) nach dem Import sicher ablegen oder löschen.
* **Add-ons** (eigene Bausteine, Iteration 12) laufen in einem abgeschotteten Rahmen: ohne Zugriff auf die App,
  ihre Anmeldung und ihre Daten (auch keine Probandenkennung) und ohne Internet. Sie bekommen nur die eingestellten
  Werte und die zugeordneten Bilder/Töne; ihre Ergebnisse werden wie Fragebogen-Antworten gespeichert. Die
  KI-Vorlage enthält keine Studiendaten – in die Beschreibung für eine externe KI gehören keine personenbezogenen
  Angaben. Den Code eines Add-ons sieht jedes Konto mit dem Recht *Studien: Ansehen*.
* Die **Studienauswertung** zeigt Kennungen und zusammengefasste Werte (keine Namen); ihre CSV-Dateien sind wie der
  Export zu behandeln.
* **CSV der Zusatzformulare einer Tabelle** (Iteration 14): bei Probanden mit Kennung und allen Formularantworten -
  nur mit Recht *Probanden*, wie personenbezogene Daten behandeln. Der passende Import prüft die Rechte je Zeile.
* **Zwischenspeicher der Auswertungen** (Iteration 13): Bandleistung und Abschnittsmittelwerte von XDF-Dateien liegen
  als kleine JSON-Dateien im Ordner `cache/` neben `media/` – nur berechnete Zahlen und die Texte der Marker
  (Reiznamen), keine Namen oder Kennungen. Einträge, die 90 Tage nicht gebraucht wurden, löscht die App selbst; der
  Ordner kann jederzeit gelöscht werden (er gehört nicht zur Sicherung). Wird eine Aufnahme gelöscht, verschwinden
  ihre Einträge spätestens nach dieser Frist.
* Der **Excel-Import** (Iteration 13) liest nur die Zellwerte des ersten sichtbaren Tabellenblatts; die Datei selbst
  wird wie bei CSV nicht gespeichert.
* Die Bluetooth-Herzfrequenz-Quelle verbindet sich nur mit dem gewählten Gerät (oder dem ersten mit
  Herzfrequenz-Profil); die Gerätesuche zeigt Namen und Adressen von Bluetooth-Geräten in der Nähe nur an und
  speichert sie nicht.
