# Datenschutz: welche Daten das Programm speichert

Diese Seite beschreibt, welche personenbezogenen Daten das EEG Framework speichert, wo sie liegen, wer sie sieht und wie
sie gelöscht werden. Sie hilft beim Verzeichnis der Verarbeitungstätigkeiten (Art. 30 DSGVO) und beim Gespräch mit der
oder dem Datenschutzbeauftragten Ihrer Einrichtung. Sie ist eine technische Beschreibung, **keine Rechtsberatung**. Es
gilt das Recht Ihres Landes. English version: [`privacy.md`](privacy.md).

## Das Wichtigste

* Alle Daten bleiben auf dem Laborrechner oder auf einem Server im selben Netz. Es gibt keine Cloud, und nichts geht an
  Dritte.
* Verwenden Sie in Studien nur **Kennungen**. Name und Geburtsdatum sind freiwillig. Nur Rollen mit dem Recht
  *Personenbezogene Daten* sehen sie.
* Exporte enthalten keine Namen und kein Geburtsdatum.
* Forschungsdaten werden nie automatisch gelöscht.
* Die Datenbank ist nicht verschlüsselt. Verschlüsseln Sie deshalb das Laufwerk mit BitLocker und schützen Sie das
  Windows-Konto mit einem Passwort.

## 1. Wo die Daten liegen

Ist das Programm installiert, liegen alle Daten im Datenordner `%LOCALAPPDATA%\EEG Framework\Daten`. Im Projektordner für
Entwickler verteilen sie sich auf den Hauptordner und die Ordner `backend` und `engine`.

| Datei oder Ordner | Inhalt |
|---|---|
| `db.sqlite3` | die Datenbank: Studien, Probanden, Sitzungen, Antworten, Konten, Protokoll, Postausgang, Einstellungen |
| `media\` | hochgeladene Dateien: Aufnahmen, Dokumente, Stimuli. In `media\_trash\` liegen ersetzte und gelöschte Aufnahmen und Dateien der Mediathek |
| `lsl_recordings\` | XDF-Dateien von LabRecorder. Nach dem Import liegen die Originale in `imported\` |
| `backups\` | Sicherungen mit Datenbank, Medien und Aufnahmen |
| `db_before_restore_*`, `media_before_restore_*` | der Stand vor dem Zurückspielen einer Sicherung, bis Sie ihn von Hand löschen |
| `recording.json` | nur während einer Aufnahme mit LabRecorder: Dateiname und Kennung des Probanden, damit ein Neustart sie wiederfindet |
| `outbox\` | E-Mails als `.eml`-Dateien, wenn das Programm sie nicht selbst verschickt |
| `logs\` | Fehlerprotokolle und Markerprotokolle: Zeitpunkte, Adressen und Markerwerte, keine Antworten. Sie können Kontonamen, Studien und Kennungen von Probanden nennen, zum Beispiel in einem Dateinamen |
| `cache\` | Zwischenergebnisse der Auswertungen: berechnete Zahlen, die Texte der Marker und umgewandelte Kopien hochgeladener CSV-, BDF- und EDF-Dateien, keine Kennungen. Wird eine Aufnahme gelöscht, verschwindet ihre Kopie sofort. Was 90 Tage nicht gebraucht wurde, löscht das Programm |
| `python-paket\` | das freiwillige Python-Paket für Add-ons, keine Daten |
| `.secret_key` | der Schlüssel dieser Installation für Anmeldungen. Geben Sie ihn nicht weiter |

## 1a. Mit einem Server

Arbeiten mehrere Laborrechner zusammen, liegen Datenbank und Dateien auf einem Server im selben Netz.

| Ort | Inhalt |
|---|---|
| PostgreSQL auf dem Server | dieselbe Datenbank wie oben, gemeinsam für alle Laborrechner |
| gemeinsamer Ordner auf dem Server | hochgeladene Dateien (sonst `media\`) |
| `server.json` im Datenordner jedes Laborrechners | Adresse, Benutzer und **Passwort** der Datenbank im Klartext |
| Datenordner jedes Laborrechners | eigene Sicherungen der gemeinsamen Datenbank und der Stand vor dem Verbinden |

* **Wer betreibt den Server?** Steht er im Labor, ist das Labor für Updates, die Verschlüsselung des Laufwerks, Sicherungen
  außerhalb des Raums und einen abgeschlossenen Raum verantwortlich. Steht er bei der IT, können deren Administratoren
  technisch auf die Daten zugreifen. Das gehört in das Verzeichnis der Verarbeitungstätigkeiten.
* **Zugang:** Der Server ist nur aus dem Labornetz erreichbar, nie aus dem Internet. Er lässt nur den Datenbankbenutzer
  zu, der für das EEG Framework angelegt wurde. Der Browser spricht nie direkt mit ihm. Anmeldung und Rechte des
  Programms gelten unverändert.
* **Laufwerke der Laborrechner verschlüsseln** (BitLocker): Mit dem Passwort aus `server.json` ließe sich die Datenbank im
  Labornetz lesen, ohne dass die Rechte des Programms greifen.
* **Übertragung:** Das Passwort geht nie lesbar durch das Netz. Die Daten sind nur verschlüsselt, wenn der Server ein
  Zertifikat hat (*Nur verschlüsselt verbinden*).
* **Alter Stand:** Nach einem Umzug liegen die bisherigen Daten weiter auf dem Laborrechner. Löschen Sie sie, sobald Sie
  geprüft haben, dass alles angekommen ist.

## 2. Welche personenbezogenen Daten es gibt

| Daten | Wo oder was genau | Wer sie sieht |
|---|---|---|
| Kennung des Probanden (z. B. P-001) | Proband, Sitzungen, Export | wer das Recht *Probanden* oder *Sitzungen* hat, mit einer Studienrolle nur in der eigenen Studie |
| Vorname, Nachname, Geburtsdatum | Proband | nur mit dem Recht *Personenbezogene Daten: Ansehen*. Alle anderen bekommen leere Felder |
| Geschlecht, Alter bei der Sitzung | Proband, Export | wer exportieren darf. Das Alter wird berechnet, das Geburtsdatum wird nicht exportiert |
| Antworten aus Fragebögen, Notizen | Sitzungen | wer das Recht *Sitzungen*, *Berichte* oder *Export* hat, mit einer Studienrolle nur in der eigenen Studie |
| Zusatzformulare (z. B. Händigkeit, Sehhilfe, Medikamente) | Proband | wer die Kennung sieht oder das Recht *Studien*, *Berichte* oder *Export* hat. Die Person selbst sieht sie unter *Meine Daten* |
| Biosignale (EEG, Herzfrequenz) | Aufnahmen | wie die Antworten |
| Lesebestätigungen von Dokumenten | Sitzung (Zeitpunkt und Konto) | wie die Sitzung |
| Benutzerkonten | Benutzername, E-Mail-Adresse, Rollen, Sprache, auf Wunsch der zweite Faktor und die Kennung der Hochschule | wer Konten verwalten darf. Den Schlüssel des zweiten Faktors zeigt das Programm nur beim Einrichten |
| Probandenkonten (freiwillig) | Konto, verknüpft mit dem Probanden | wer Konten verwalten darf. Die Person selbst sieht nur ihre eigenen Daten |
| Einladungen | Code, Gültigkeit, Zeitpunkt des ersten Öffnens, zugehörige Sitzung | wer Sitzungen bearbeiten darf |
| Selbstanmeldung | Nummer, Zeitpunkt und Text der Einwilligung, bis zur Annahme die abgefragten Angaben | Namen und Geburtsdatum nur mit dem Recht *Personenbezogene Daten: Ansehen* |
| Protokoll | Benutzername, IP-Adresse, Aktion, betroffener Eintrag | wer das Protokoll lesen darf |
| Postausgang | Empfänger, Betreff und Text der E-Mail, nie ein Passwort | wer das Protokoll lesen darf |

## 3. Aufbewahren und löschen

* **Protokoll und Postausgang:** Die Frist stellen Sie in Tagen ein (*Verwaltung → Protokoll & E-Mails*, 0 heißt
  unbegrenzt). Ältere Einträge löscht das Programm beim Start oder mit dem Knopf *Jetzt bereinigen*. Vorher können Sie das
  Protokoll als CSV speichern. Auch die Bereinigung steht danach im Protokoll.
* **Forschungsdaten** (Sitzungen, Antworten, Aufnahmen, Lesebestätigungen) löscht das Programm **nie von selbst**. Von
  Hand löschen Sie sie einzeln. Der Dialog zeigt vorher, was alles mitgelöscht wird, und verlangt bei einer Sitzung die
  Kennung des Probanden. Gelöschte und geleerte Angaben überschreibt das Programm in seiner
  Datenbankdatei sofort. Bei PostgreSQL verschwinden sie, sobald der Datenbankserver den Platz neu benutzt.
* **Papierkorb:** Gelöschte und ersetzte Aufnahmen und gelöschte Dateien der Mediathek liegen zunächst in `media\_trash\`.
  Beim Start leert das Programm, was länger als 90 Tage dort liegt. Es zählt der Tag des Löschens. Die Frist stellen Sie
  neben der des Protokolls ein, 0 heißt nie. Das Protokoll nennt danach die Zahl der Dateien. Was schon dort
  lag, als das Programm diese Frist bekam, bleibt noch einmal die ganze Frist. Dasselbe gilt, wenn das Programm 30 Tage
  oder länger nicht in Betrieb war oder die Uhr des Rechners falsch ging. Sofort endgültig entfernt die Dateien
  `manage.py cleanup_orphans --empty-trash`. Nennen Sie bei Löschanfragen auch diese Frist.
* **Probanden** lassen sich nur löschen, wenn sie keine Sitzungen mehr haben. Das schützt die Forschungsdaten. Sollen
  Name und Geburtsdatum verschwinden, leeren Sie stattdessen diese beiden Felder. Die Kennung bleibt.
* **Konten** werden deaktiviert statt gelöscht. So bleibt lesbar, wer etwas angelegt hat.
* **Sicherungen** enthalten alle Daten, aber keine laufenden Anmeldungen. Legen Sie sie nur auf verschlüsselten Laufwerken
  ab. Von den automatischen Sicherungen behält das Programm nur die eingestellte Anzahl (*Verwaltung → Sicherungen*). Von
  Hand angelegte Sicherungen löschen Sie selbst, wenn die Aufbewahrungsfrist der Studie vorbei ist. Gelöschte Daten
  stecken in älteren Sicherungen, bis diese wegfallen. Nennen Sie bei Löschanfragen (Art. 17 DSGVO) deshalb diese Frist
  oder löschen Sie die betroffenen Sicherungen. In neuen Sicherungen fehlen gelöschte Daten und der Ordner `_trash`. In
  Sicherungen von vor Januar 2027 können noch Reste gelöschter Angaben stehen.
* **Nach dem Zurückspielen** bleibt der Stand davor als `db_before_restore_*` und `media_before_restore_*` liegen, bei
  einem Server als `eeg_backup_before_restore_*.zip` im Ordner `backups` und als Kopie neben dem gemeinsamen Ordner. Er
  enthält alle Daten. Löschen Sie ihn, wenn Sie das Ergebnis geprüft haben. Nach einem Stromausfall beim Zurückspielen kann
  auch ein Ordner `media_restore_*` übrig bleiben.
* **Übungsstudien** der Rundgänge enthalten nur erfundene Kennungen (`UEB-…`) und sind nur für das eigene Konto und für
  Administratoren sichtbar. *Übungsstudie löschen* entfernt sie vollständig. Echte Daten gehören nicht hinein.
* **Außerhalb der App:** Löschen Sie die XDF-Originale in `lsl_recordings\imported\` und alte Markerprotokolle von Hand, wenn
  Sie sie nicht mehr brauchen. Beim Fragebogen für zu Hause bleiben die Eingaben im Browser des Probanden, bis er *Neu beginnen*
  wählt, und die Antwortdatei bleibt bei seinen Downloads.

## 4. Schutz vor fremdem Zugriff

* **Anmeldung:** Jede Seite und jede Datei verlangt eine Anmeldung. Nach mehreren falschen Passwörtern, auch im
  angemeldeten Konto, wird das Konto vorübergehend gesperrt, bei Inaktivität meldet das Programm ab (*Verwaltung →
  Einstellungen*). Das Abmelden gilt für alle offenen Fenster dieses Browsers. Wer das Fenster ohne Abmelden schließt, bleibt
  bis zu zwölf Stunden angemeldet. An gemeinsam genutzten Rechnern schalten Sie dort *Beim Schließen des Fensters abmelden* ein.
  Startpasswörter müssen beim ersten Anmelden geändert werden.
* **Rechte:** Jede Rolle hat je Bereich eine Stufe: keine, ansehen, bearbeiten oder löschen. Studienrollen gelten nur für eine
  Studie. Ein Konto, das nur Studienrollen hat, sieht auch nur diese Studien mit ihren Probanden, Sitzungen und Aufnahmen.
  Eine Rolle des Kontos gilt für alle Studien. Vorlagen wie Fragebögen, Stimuli und Dateien der Mediathek sehen alle, die
  mit Studien arbeiten. Geprüft wird auf dem Server, nicht nur im Browser.
* **Zweiter Faktor:** Ein Code aus einer Authenticator-App ist für jedes Konto möglich und lässt sich je Rolle verlangen. Der
  Schlüssel liegt lesbar in der Datenbank und damit in jeder Sicherung. Wiederherstellungscodes liegen dort nur als Prüfwert.
* **Ort der Anmeldung:** Rollen lassen sich auf das Labornetz oder den Rechner selbst beschränken. Das Programm prüft das bei
  jeder Anfrage.
* **Einladung ohne Konto:** Ein Code öffnet den Fragebogen genau einer Sitzung und sonst nichts. Name und Kennung
  erscheinen dort nicht. Ist alles ausgefüllt, gilt der Code nicht mehr. Ein liegen gebliebener Zettel mit dem Code
  verrät dann nichts mehr. Die Tabelle mit den Links für viele Probanden enthält Kennungen und gültige Zugänge. Bewahren
  Sie sie wie ein Passwort auf und löschen Sie sie nach dem Verschicken. Im Protokoll steht nur, wie viele Links es waren.
* **E-Mails an Probanden:** Das Programm verschickt keine E-Mails an Probanden und kennt ihre Adressen nicht. Die Entwürfe
  für das Mailprogramm haben keinen Empfänger, den tragen Sie selbst ein. Aus gespeicherten E-Mails übernimmt das Programm
  nur die Antwortdatei oder den Antwortcode. Absender, Text und andere Anhänge speichert es nicht.
* **Selbstanmeldung:** Wer den QR-Code einer Studie hat, sieht deren Namen und den Text der Einwilligung und kann sich
  anmelden. Ohne Einwilligung nimmt der Server nichts an. Ein Proband entsteht erst, wenn das Team die Person annimmt.
  Ablehnen löscht alle Angaben sofort. Wer nie angenommen wurde, wird beim ersten Start des Programms gelöscht, der mehr
  als 30 Tage nach dem Ende des Links liegt. Je Link können höchstens 200 Personen warten. Das Protokoll nennt nur die
  Nummer.
* **Eigener Zugang für Probanden** (Port 8002): Dort kann sich das Team nicht anmelden. Ein Gäste-WLAN braucht nur diesen
  Port.
* **Probandenmodus:** Der Browser bleibt auf die laufende Sitzung und die beim Start gewählten Seiten beschränkt. Ohne
  andere Wahl fehlen die Seiten der Versuchsleitung. Beenden lässt sich das nur mit PIN oder Passwort.
* **Hochschulanmeldung** (Shibboleth): Die Hochschule übergibt nur eine Kennung. Probanden melden sich damit nicht an, sonst
  wäre ihre echte Identität mit den Studiendaten verknüpft.
* **Protokoll:** Es hält Anmeldungen, Sperren, Konten, Rollen, Studienrollen, Löschungen, Exporte, Importe, Einstellungen und
  Änderungen an Forschungsdaten fest: geänderte Antworten, Notizen, Gruppen und Angaben zu Probanden, ersetzte Aufnahmen. Es
  nennt die Frage oder das Feld, nicht den Wert. Bei Sitzungen, Antworten, Probanden und Aufnahmen steht außerdem, wer sie
  angelegt und wer sie zuletzt geändert hat.

**Was ohne Anmeldung erreichbar ist:** die Anmeldeseite mit dem zweiten Schritt und der Hochschulanmeldung, die Eingabe eines
Einladungscodes, das Absenden einer Selbstanmeldung und der Stand der eigenen Anmeldung. Solange es noch kein Konto gibt,
lässt sich ohne Anmeldung auch der erste Administrator anlegen.

**Grenzen:**

* Im Labornetzmodus überträgt das Programm ohne Verschlüsselung (HTTP). Benutzen Sie ihn nur in einem Netz, dem Sie vertrauen.
* Die Engine hat keine Anmeldung. Im Labornetzmodus kann jedes Gerät im Netz ihren Stand lesen, z. B. LSL-Datenströme und die
  Live-Ansicht der Herzfrequenz. Namen stehen dort nicht, höchstens die Kennung im Dateinamen einer laufenden Aufnahme. Marker
  und Aufnahmen steuert nur der Laborrechner.
* LSL-Datenströme sind im Labornetz grundsätzlich für alle Geräte sichtbar.
* Add-ons sperrt das Programm vom Internet ab. Eine Verbindungsart (WebRTC) können Chrome und Edge aber nicht vollständig
  sperren, und ein absichtlich schädliches Add-on könnte sie nutzen. Verwenden Sie nur Add-ons, deren Herkunft Sie kennen.

## 5. Export und Weitergabe

* **Export** (*Auswerten → Export*): Er enthält Kennung, Geschlecht, Alter bei der Sitzung, Antworten, Geräte, Aufnahmen und
  Marker. Namen und Geburtsdatum enthält er nicht. Jeder Export steht im Protokoll. Aufnahmedateien können selbst Angaben zu
  Personen enthalten, z. B. im Dateinamen oder in den Kopfzeilen. Prüfen Sie sie, bevor Sie sie weitergeben.
* **BIDS-Export:** Die Kennung besteht hier nur aus Buchstaben und Ziffern. Geschlecht und Alter sind dabei, Namen,
  Geburtsdaten und Aufnahmezeiten nicht. Die Originale in `sourcedata/` heißen nach Kennung und Termin, ihr Inhalt bleibt
  unverändert. XDF-Dateien enthalten die Kopfzeilen von LabRecorder, u. a. Rechnername und Datum. BDF- und EDF-Dateien
  haben im Kopf ein Feld für die Person, das manche Aufnahmeprogramme mit Namen füllen. Setzen Sie vor einer
  Veröffentlichung den Haken *Originaldateien weglassen*.
* **Import** (*Auswerten → Daten importieren*): Namen und Geburtsdatum übernimmt das Programm nur mit dem Recht
  *Personenbezogene Daten: Bearbeiten*. Jede Datei wird zuerst geprüft. Im Protokoll stehen Dateiname und Zahl der Einträge,
  nicht die Inhalte. Die hochgeladene Datei wird nicht gespeichert. Der Browser merkt sich nur, welche Spalte was bedeutet, keine
  Inhalte. Die bisherigen Werte zum Zurücknehmen liegen nur in der geöffneten Seite. Bewahren Sie Ihre Quelldatei sicher auf oder löschen Sie
  sie, wenn sie Namen enthält.
* **Studienauswertung und Tabellen als CSV:** Sie enthalten Kennungen und Werte, aber keine Namen. Behandeln Sie sie wie den
  Export. Die CSV-Datei der Zusatzformulare enthält alle Antworten zu den Probanden, z. B. zu Medikamenten. Behandeln Sie sie
  wie personenbezogene Daten.
* **Add-ons in Sitzungen** laufen abgeschottet und ohne Internet (siehe *Grenzen* in Abschnitt 4). Sie bekommen ihre
  Einstellungen, die zugeordneten Bilder und Töne, die Sprache und die laufende Nummer der Sitzung, aber keine Kennung.
  Ihre Ergebnisse werden wie Antworten gespeichert.
* **Add-ons im Analysebaukasten** bekommen die Tabelle oder die Dateien, die Sie ihnen geben, auch die Kennungen darin.
* **Add-ons mit Zugriff auf Aufnahmen** bekommen Messwerte, Zeiten, Kanalnamen und Marker, aber weder Kennung noch Gruppe,
  Termin oder Dateinamen. EEG-Daten können eine Person trotzdem wiedererkennbar machen. Behandeln Sie die Ergebnisse deshalb
  wie den Export und schreiben Sie keine Namen in Marker. Wer solche Add-ons benutzen oder hinzufügen darf, regelt der Bereich
  *Add-ons mit Zugriff auf Aufnahmen*.
* **KI:** Das Programm sendet nichts an eine KI. Sie kopieren nur einen Auftrag, der keine Studiendaten enthält. Schreiben Sie
  keine personenbezogenen Angaben hinein.
* **Internet:** Das Programm braucht keins. Nur auf Ihren Klick lädt es das Python-Paket für Add-ons
  (cdn.jsdelivr.net und files.pythonhosted.org). Dabei überträgt es nichts aus Ihren Studien.
* **Bluetooth:** Die Gerätesuche zeigt Namen und Adressen von Geräten in der Nähe an, speichert sie aber nicht. Verbunden wird
  nur das gewählte Gerät.
