# Tests des EEG Frameworks

Diese Anleitung erklärt die automatischen Tests: welche es gibt, was sie prüfen und was Sie tun, wenn einer rot
wird. Sie ist für alle, die etwas am Programm ändern. Programmieren müssen Sie dafür nicht können.

---

## Das Wichtigste zuerst

1. Öffnen Sie in der App *Verwaltung → Testzentrum* und klicken Sie auf **Testseite öffnen**. Läuft die App nicht,
   starten Sie `tools\testen.bat`.
2. Kreuzen Sie die Tests an und klicken Sie auf *Ausgewählte Tests starten*. Jeder Schritt wird grün oder rot.

Die Testseite hat ein eigenes Fenster und bleibt offen, wenn Sie die App schließen. `test.bat` startet dieselben
Tests in der Kommandozeile. Testseite und Einrichtung erscheinen in der Sprache von Windows, die Protokolle der Tests
sind immer auf Deutsch.

| Wann | Welche Tests | Dauer |
|---|---|---|
| nach jeder Änderung an Text, Einstellung, Batchdatei oder Code | **Schnelltest** | 1 bis 2 Min. |
| vor einer Weitergabe und vor einer neuen Studie | **Alles** | 15 bis 20 Min. |
| ab und zu, etwa einmal im Monat | **Selbsttest** (prüft, ob die Tests selbst noch funktionieren) | etwa 40 Min. |

* **Grün** heißt, dass Sie weiterarbeiten können.
* **Rot** heißt, dass etwas nicht mehr stimmt. Was Sie dann tun, steht unter
  [Wenn ein Test rot ist](#wenn-ein-test-rot-ist).
* **Übersprungen** heißt, dass eine Voraussetzung fehlt, z. B. der Testbrowser. Die Meldung nennt den Befehl, der
  sie installiert.

Die Tests verändern **nie** die echten Daten. Sie arbeiten mit einer eigenen Datenbank, eigenen Ordnern und beim
Selbsttest mit einer Kopie des Projekts. Alle Werkzeuge sind kostenlos (Django, Vitest, Playwright, coverage.py).

---

## Warum so genau getestet wird

* **Forschungsdaten lassen sich nicht wiederholen.** Ein Fehler, der Antworten nicht speichert oder eine Sicherung
  unbrauchbar macht, kostet echte Messungen.
* **Datenschutz ist Pflicht.** Eine vergessene Rechteprüfung genügt, und im Labornetz kann jeder Namen oder Antworten
  lesen. Deshalb fragen die Tests jede Adresse des Servers mit jeder Rolle ab.
* **Die häufigsten Fehler sind winzig.** Ein fehlendes Komma in `de.json` oder eine Batchdatei mit falschen
  Zeilenenden sieht man nicht, aber die App startet nicht mehr. Die Tests nennen Datei, Zeile und was zu tun ist.
* **Auswertungen hängen an Spaltennamen.** Eine umbenannte Exportspalte erzeugt keine Fehlermeldung, nur falsche
  Ergebnisse. Deshalb stehen die Spaltennamen in einer [Golden-Datei](#golden-dateien).
* **Niemand überwacht den Laborrechner.** Die Tests finden Fehler vor der Studie und nicht mittendrin.

---

## Die Tests in Zahlen

`tools/testzahlen.py` zählt die Testfunktionen im Code und trägt die Zahlen hier ein. Die Projektprüfungen melden,
wenn eine Zahl veraltet ist. Ein Test, der für jede Seite, Rolle oder Sprache läuft, zählt nur einmal. Die
Testläufe selbst melden deshalb größere Zahlen.

| Teil | Dateien | Tests |
|---|---|---|
| Projektprüfungen und Werkzeugtests | <!--n:projekt_dateien-->11<!--/n--> | <!--n:projekt_tests-->132<!--/n--> |
| Backend | <!--n:backend_dateien-->88<!--/n--> | <!--n:backend_tests-->990<!--/n--> |
| Frontend: Logik | <!--n:logik_dateien-->93<!--/n--> | <!--n:logik_tests-->672<!--/n--> |
| Frontend: Sicherheitsnetz | <!--n:sicherheit_dateien-->20<!--/n--> | <!--n:sicherheit_tests-->136<!--/n--> |
| Klicktests | <!--n:klick_dateien-->42<!--/n--> | <!--n:klick_tests-->184<!--/n--> |
| Engine | <!--n:engine_dateien-->15<!--/n--> | <!--n:engine_tests-->95<!--/n--> |
| Selbsttest | 1 | <!--n:proben-->357<!--/n--> Proben |

---

## Welche Tests es gibt

`test.bat` ohne Angabe zeigt ein Menü. Mit Angabe läuft ein Test direkt, z. B. `test.bat schnell`.

| Nr. | Name (`test.bat …`) | Dauer | Was wird geprüft | Wann |
|---|---|---|---|---|
| 1 | **Schnelltest** (`schnell`) | 1 bis 2 Min. | Projektprüfungen, Sicherheitsnetz des Backends, alle Logik- und Sicherheitstests des Frontends | nach jeder Änderung |
| 2 | **Backend** (`backend`) | 3 bis 5 Min. | Projektprüfungen und alle Backend-Tests | nach Änderungen am Server |
| 3 | **Frontend** (`frontend`) | 2 bis 3 Min. | Projektprüfungen, alle Frontend-Tests, Build und Code-Stil (ESLint) | nach Änderungen an Oberfläche oder Texten |
| 4 | **Klicktests** (`klick`) | 5 bis 10 Min. | ein echter Browser: jede Seite in beiden Sprachen, dunkel und auf dem Tablet, jede Rolle, ganze Abläufe | nach größeren Änderungen |
| 5 | **Engine** (`engine`) | 1 Min. | Marker, LSL, simulierte Geräte, Pakete | nach Änderungen an der Engine |
| 6 | **Alles** (`alles`) | 15 bis 20 Min. | 1 bis 5 zusammen | vor einer Weitergabe |
| 7 | **Selbsttest** (`selbsttest`) | etwa 40 Min. | <!--n:proben-->357<!--/n--> eingebaute Fehler müssen auffallen | nach Änderungen an Tests |
| 8 | **Abdeckung** (`abdeckung`) | 5 Min. | welchen Code die Tests ausführen (Bericht im Browser) | vor neuen Tests |
| 9 | **Golden-Dateien aktualisieren** (`golden`) | Sekunden | schreibt die aktuellen Exportspalten in die Golden-Datei | nur nach einer gewollten Änderung |

Die Testseite bietet die Tests 1 bis 8 an, dazu zwei weitere:

| Name (`test.bat …`) | Dauer | Was wird geprüft |
|---|---|---|
| **Einrichtung prüfen** (`einrichtung`) | etwa 10 s | Python, Node.js, Pakete, Datenbank, Testbrowser und Desktop-Symbol. Ändert nichts |
| **Startprobe** (`startprobe`) | etwa 1 Min. | Startet alle Teile im schwarzen Fenster und im eigenen Fenster, fragt sie ab und beendet sie wieder. Danach darf nichts mehr laufen. Die App muss dafür geschlossen sein |

Zwei Tests für das Setup-Programm stehen nicht im Menü, weil sie etwas bauen. Auch dafür muss die App geschlossen
sein:

| Name (`test.bat …`) | Dauer | Was wird geprüft |
|---|---|---|
| **Paketprobe** (`paket`) | 1 bis 2 Min. | Packt den Ordner, den das Setup installiert, und startet ihn allein: ohne Node.js, mit eigenem Python und leerem Datenordner. Nichts darf im Programmordner landen. Geprüft werden außerdem das Hilfepaket, die Sicherung vor einem Update und der Schutz vor einer älteren Version |
| **Setup-Programm bauen** (`installer`) | 3 bis 10 Min. | Paketprobe, dann baut Inno Setup die Setup-Datei. Ein zweites Setup mit eigenem Namen wird installiert, gestartet, aktualisiert und wieder entfernt |

`test.bat installer-werkzeug` lädt dafür einmal das kostenlose Inno Setup (13,7 MB) und prüft seine Prüfsumme und
Signatur.

**Weitere Befehle:**

| Befehl | Was er macht |
|---|---|
| `test.bat backend eeg_api.tests.forms` | startet nur die Backend-Tests eines Themas, mit `eeg_api.tests.forms.test_conditions` nur eine Datei |
| `test.bat hook` und `test.bat hook-aus` | schaltet den [Git-Hook](#git-hook) ein und aus |
| `test.bat pakete` | packt die Python-Pakete des Backends für einen anderen Rechner (siehe [Tests aus der Ferne](#tests-aus-der-ferne)) |
| `test.bat audit` | sucht bekannte Sicherheitslücken in den Frontend-Paketen (braucht Internet) |
| `test.bat audit-fix` | installiert die Updates, die `package.json` erlaubt, und startet Frontend-Tests und Build. Starten Sie danach `test.bat alles` |

**Ergebnisse.** Jeder Lauf legt den Ordner `test-results\<Datum_Uhrzeit>_<Name>\` an, mit einem Protokoll je
Schritt und `zusammenfassung.txt`. `test-results\letzter-lauf.txt` enthält immer die letzte Zusammenfassung. Die
neuesten 20 Läufe bleiben erhalten. Der Rückgabewert von `test.bat` ist 0 (alles grün), 1 (Fehler) oder 2 (etwas
übersprungen).

**Voraussetzungen.** `test.bat` prüft sie selbst: die Python-Umgebungen (`setup.bat`), die Frontend-Pakete
(`npm install`), für Klicktests den Testbrowser (`npx playwright install chromium` im Ordner `frontend`) und für
die Abdeckung `backend\requirements-test.txt`.

Ohne `test.bat` starten Sie die Tests einzeln im jeweiligen Ordner:

```bat
cd backend
venv\Scripts\python.exe manage.py test eeg_api                      :: alle Backend-Tests
venv\Scripts\python.exe manage.py test eeg_api.tests.system.test_safety_net :: nur das Sicherheitsnetz
cd ..\frontend
npm test                                 :: alle Frontend-Tests
npm run test:safety                      :: nur das Sicherheitsnetz des Frontends
npm run test:e2e                         :: Klicktests (Bericht: npm run test:e2e:report)
cd ..\engine
venv\Scripts\python.exe -m unittest discover -s tests
venv\Scripts\python.exe -m unittest discover -s tests -p test_live_and_sources.py :: nur eine Datei
cd ..
python tools\project_checks.py           :: Projektprüfungen
```

---

## Was die Tests prüfen

Die Tests bilden Schichten: viele schnelle Prüfungen ohne Server und wenige langsame, die wie ein Mensch durch die App
klicken. Jede Schicht findet andere Fehler.

### 1. Projektprüfungen: `tools/project_checks.py` (<!--n:projekt_tests-->132<!--/n--> Tests, etwa 30 s)

Sie prüfen Dateien, die von Hand bearbeitet werden, und brauchen keine Pakete:

| Prüfung | Findet z. B. |
|---|---|
| Batchdateien haben Windows-Zeilenenden, keine BOM und keine Umlaute | eine `.bat`, die mit einem Unix-Editor gespeichert wurde |
| Alle Sprungmarken und genannten Dateien sind vorhanden | eine umbenannte Marke in `start.bat` |
| Jeder Start in `start.bat` aktualisiert vorher die Datenbank | Serverfehler nach einem Update |
| Python und JSON sind gültig, alle Texte sind UTF-8 | ein fehlendes Komma in `de.json` |
| Keine Konfliktmarken und keine vergessenen Haltepunkte | `<<<<<<<`, `debugger`, `breakpoint()` |
| Anforderungsdateien sind gültig und passen zusammen | `waitress=3.0.2` mit nur einem `=` |
| Deutsch und Englisch haben dieselben Texte | einen Text in nur einer Sprache |
| Links und Befehle in den Anleitungen stimmen, und kein Befehl ruft die `pip.exe` des venv direkt auf | eine umbenannte Anleitung |
| `.gitignore` schützt Datenbank, Medien, Sicherungen und Passwörter | Studiendaten im nächsten Commit |
| Kein Teil greift nach oben: ein Dienst nicht auf eine Ansicht, ein Helfer nicht auf eine Komponente | einen Umbau, nach dem niemand mehr weiß, was woran hängt |
| Zeilen und Funktionen in Python bleiben kurz (130 Zeichen, 90 Zeilen, 20 Verzweigungen) | eine Funktion, die alles auf einmal macht |
| Der Git-Hook behält seine Unix-Zeilenenden | einen Hook, den git nicht starten kann |

Dazu gehören die **Werkzeugtests** in `tools/werkzeugtests/` für Einrichten, Starten, Testseite, eigenes Fenster,
Setup-Programm, Updateschutz, Hilfepaket, Sprache und die Server der Klicktests. Sie installieren nichts und fassen
das echte Projekt nicht an. Einzeln starten Sie sie z. B. mit `python tools\werkzeugtests installer fenster`.

### 2. Sicherheitsnetz des Backends: `system/test_safety_net.py` (<!--n:sicherheitsnetz_tests-->26<!--/n--> Tests)

Es gilt für das ganze Backend und liest alle Adressen selbst aus. Eine neue Adresse wird also von Anfang an
mitgeprüft.

* **Code:** Jedes Modul lässt sich laden, kein Modell ist ohne Migration, Migrationen haben keine Konflikte.
* **Anmeldung:** Ohne Anmeldung antwortet jede Adresse mit 401, außer den wenigen, die als öffentlich eingetragen
  sind.
* **Rechte:** Jede Ansicht prüft Rechte. „Nur Auswertung“ kann nichts ändern, „Versuchsleitung“ nichts löschen, ein
  Probandenkonto erreicht nur „Meine Daten“, und im Probandenmodus ist nur die eine Sitzung erreichbar.
* **Standardrollen:** Eine neue Installation hat genau die beschriebenen Rechte.
* **Sicherheit:** Schutz vor fremden Seiten, Passwortregeln, zufälliger Schlüssel, keine Debug-Seiten im Labornetz.
* **Labornetz:** Jede Seite der App lässt sich dort neu laden.
* **Weiteres:** Pakete passen zu `requirements.txt`, Exportspalten sind unverändert, alle Mailvorlagen sind
  vollständig, und eine Sicherung lässt sich zurückspielen.

### 3. Rauchtest mit Demodaten: `system/test_smoke_api.py` (<!--n:rauchtest_tests-->5<!--/n--> Tests)

Der Test legt die Demostudie an und öffnet jede lesbare Adresse:

* Als Administrator gibt es **nirgends einen Serverfehler**.
* Als „Nur Auswertung“ taucht **nirgends ein Name oder Geburtsdatum** auf.
* Unsinn in der Adresse oder im Inhalt einer Anfrage (`undefined`, `-1`, eine 20-stellige Zahl) führt zu einer
  Meldung und nie zu einem Serverfehler. Die Felder liest der Test selbst aus dem Code. Geprüft werden Eingaben
  zentral in `eeg_api/query_params.py`.
* `demo_data.bat --delete` entfernt die Demo wieder, ohne fremde Probanden zu löschen.

`system/test_speed.py` prüft mit denselben Daten die Geschwindigkeit: Mit zwölf weiteren Sitzungen samt Aufnahme darf eine
Adresse höchstens vier Datenbankabfragen mehr brauchen.

### 4. Übrige Backend-Tests

Sie prüfen einzelne Funktionen mit Beispielen: Sitzungen, Gruppen, Fragetypen, Aufnahmen, Marker, Geräte, Exporte,
Importe, Auswertung, Add-ons, Mails, Konten, Rechte, Sicherungen, Vorlagen, Selbstanmeldung und den Betrieb mit
einem Server. Sie liegen nach Themen in Ordnern, zum Beispiel
`tests/forms/` für Fragebögen. Eine Übersicht gibt die [Abdeckungskarte](#abdeckungskarte).

Drei Gruppen halten die Regeln fest, an denen Forschungsdaten hängen:

* **Nur eigene Einträge:** `test_own_entries`, `test_subject_mode` und `test_foreign_accounts_and_forms` legen
  zwei Personen mit eigenen Daten an und rufen jede Adresse als eine der beiden auf. Nirgends dürfen Daten der anderen
  auftauchen.
* **Zeit:** `test_time_axis` vergleicht Aufnahmen mit einer von Hand gerechneten Zeitachse, auch bei zwei Uhren,
  Lücken und Drift.
* **Hin und zurück:** `test_export_rows` und `test_import_rules` prüfen Werte statt Spaltennamen. Ein eigener Export
  darf beim Einlesen nichts ändern.

### 5. Sicherheitsnetz des Frontends: `tests/unit/safety/` (<!--n:sicherheit_dateien-->20<!--/n--> Dateien, <!--n:sicherheit_tests-->136<!--/n--> Tests)

Diese Tests lesen die Dateien direkt. Sie prüfen Regeln, die für alle Seiten gelten, und Stellen, die zusammenpassen
müssen:

| Datei | Prüft |
|---|---|
| `i18n` | Beide Sprachen haben dieselben Texte und Platzhalter, jeder Text lässt sich anzeigen, und jeder verlangte Text ist da |
| `components` | Alle Komponenten lassen sich übersetzen und benutzen im Template nur Namen, die es gibt. Datumsfelder, Reiter und Diagramme kommen immer aus demselben Baustein |
| `same-as-server` | Oberfläche und Server meinen dasselbe: Einstellungen, Grenzen, Bausteine, Vorlagen |
| `choices-have-texts` | Jede Auswahl einer Liste hat ihren Text in beiden Sprachen |
| `symbols` | Symbole sind gezeichnet, kein Schriftzeichen steht an ihrer Stelle |
| `project` | Lizenz, Name und Testseite stimmen, und der Code enthält keine Kommentare |
| `navigation` | Jeder Menüpunkt öffnet eine Seite und hat einen Rechtebereich, jeder Rundgang findet seine Elemente |
| `api-paths` | Jede Adresse, die das Frontend aufruft, gibt es im Backend oder in der Engine |
| `accessibility` | Knöpfe, Links, Felder und Bilder haben einen Namen für Bildschirmleser, Reiter sind echte Reiter |
| `editor` | Alte Textbausteine behalten ihre Listen |
| `unsaved-input` | Eingaben gehen nicht versehentlich verloren, auch nicht durch die Hilfe |
| `help-topics` | F1 und jeder Verweis führen zu einem Kapitel, das es gibt. Beide Handbücher haben dieselben Kapitel mit gleich vielen Absätzen, Listenpunkten und Tabellenzeilen |
| `doc-labels` | Die Anleitungen nennen Knöpfe und Menüs genau so wie die App. Namen von Windows, Browser oder Setup stehen in `doc-labels.exceptions.json` |
| `doc-pictures` | Deutsch und Englisch haben dieselben Bilder, und kein Bild liegt ungenutzt herum |
| `wording` | Einfache Wörter, durchgehend „Sie“, lesbare Farben im hellen und dunklen Design |
| `appearance` | Alle Seiten sehen einheitlich aus: Datum, Seitenkopf, Listen |
| `lists` | Listen und Dialoge nennen, was sie enthalten, die Spalte „Ersteller“ erscheint nur bei mehreren |
| `take-home-file` | Der Fragebogen für zu Hause hält seine Regeln ein |
| `analysis-builder`, `analysis-statistics` | Die Vorlagen des Analysebaukastens nutzen jeden Baustein und jeden Test, die Statistik stimmt mit SciPy überein |

### 6. Logik und Seiten des Frontends: `tests/unit/` (<!--n:logik_dateien-->93<!--/n--> Dateien, <!--n:logik_tests-->672<!--/n--> Tests)

Sie liegen nach denselben Themen in Ordnern wie die Backend-Tests und laufen ohne Browser, in Sekunden. Es gibt zwei
Arten:

* **Rechenlogik:** Zeitplan der Präsentation, Randomisierung, Fragebogenwerte, Signalqualität, Filter, Statistik,
  Rundgänge, Schnellsuche und Fehlermeldungen.
* **Ganze Seiten:** Der Test baut die Seite auf, tippt und klickt, zum Beispiel `sessions/control-page` (Präsentation),
  `signals/recording-cards` (Aufnahmen), `accounts/rights-on-pages` (welche Knöpfe ein Recht zeigt) und `ui/dialog`
  (Rückfrage vor verworfenen Eingaben). Das Hilfsmittel dafür ist `mountPage.js`. Nur Server, Engine und Browser sind
  durch Attrappen ersetzt.

`conditions.json` im Golden-Ordner des Backends beschreibt die Bedingungen der Folgefragen. Backend, App und der
Fragebogen für zu Hause rechnen dieselben Fälle und müssen dasselbe Ergebnis liefern.

### 7. Build und Code-Stil

Der Build ist derselbe wie bei `start.bat lan` und landet in einem Testordner. ESLint liest die App, die Tests und
die Skripte und muss ohne Meldung durchlaufen. Meist steckt hinter einer Meldung eine
unbenutzte Variable oder ein Tippfehler im Template. In `src/` gelten außerdem Grenzen, damit der Code lesbar bleibt:
150 Zeichen je Zeile, 550 Zeilen je Datei, 20 Verzweigungen je Funktion und keine Auswahl in einer Auswahl
(`frontend/eslint.config.js`, Abschnitt `app/readable`).

### 8. Engine: `engine/tests/` (<!--n:engine_dateien-->15<!--/n--> Dateien, <!--n:engine_tests-->95<!--/n--> Tests)

Sie prüfen Live-Ansicht, Signalqualität, simulierte Quellen (Testsignal, Uhr, Unicorn, Brustgurt), Marker über LSL,
die Steuerung von LabRecorder, das Markerprotokoll und **wer was darf**: Ein Tablet im Labornetz sieht den Stand,
kann aber keine Marker senden und nichts steuern.

### 9. Klicktests: `frontend/e2e/` (<!--n:klick_dateien-->42<!--/n--> Dateien, <!--n:klick_tests-->184<!--/n--> Tests)

Ein echter Browser (Chromium) klickt durch die App. Dafür laufen zwei Testserver: einer mit der Demostudie und
einer mit einer Datenbank wie nach einer neuen Installation.

| Datei | Prüft |
|---|---|
| `pages` | jede Seite auf Deutsch und Englisch, dunkel und auf dem Tablet, ohne Fehler |
| `roles`, `rechte`, `einzelrechte`, `bereiche`, `anmeldung`, `zugang` | jede Rolle, einzelne Rechte, jeder Bereich allein mit allen Seiten, ausgeblendete Bereiche, Anmeldung und zweiter Faktor, Einladungen und Selbstanmeldung |
| `erststart` | eine neue Installation nur durch Klicken: erstes Konto, Fragebogen, Studie, Proband, Sitzung, Bericht |
| `aufbau`, `sitzungen`, `workflow` | Termine und Studien aufbauen, Sitzungen starten, unterbrechen und fortsetzen, Berichte, Export |
| `regie`, `aufnahme`, `ablauf`, `marker` | Präsentation, Probandenfenster, Geräte und Aufnahme, Verlassen und Fortsetzen, jeder Marker vom Stimulus bis zum Bericht |
| `fragebogen` | der ganze Weg des Fragebogens für zu Hause |
| `baukasten`, `baukasten-verbinden`, `baukasten-statistik`, `aufnahmen-addons` | Analysebaukasten, fertige Aufgaben und Experimente, Add-ons, Anleitungen des Labors |
| `tours`, `einsteiger`, `notizen`, `wegweiser`, `hilfe`, `anleitungen` | Rundgänge, Lernpfad, Wegweiser, Hilfe neben der Seite, Anleitungen |
| `sicherungen`, `server`, `labornetz` | Sicherungen in der App, *Server & Rechner*, Labornetz, Hilfepaket |
| `safeguards`, `editor`, `fragetypen`, `kleine-hilfen` | Schnellsuche, Rückfrage vor verworfenen Eingaben, Kopien, Editor, Fragetypen, Formulare |
| `aufgeraeumt`, `einheitlich`, `version`, `testseite` | Menü, einheitliche Listen und Seitenköpfe, Version, Testseite |

Auf jeder geöffneten Seite prüfen die Klicktests außerdem:

* **Barrierefreiheit:** Namen für Knöpfe, Felder und Bilder, keine doppelten `id`.
* **Lesbarkeit:** Kontrast jedes Textes mindestens 4,5 : 1, bei großer Schrift 3 : 1.
* **Platz:** Kein Feld und kein Knopf ist abgeschnitten oder schmaler als 44 Pixel, keine Seite breiter als das
  Fenster.

Jede Seite muss innerhalb von 15 Sekunden erscheinen. Sonst meldet der Test sie und prüft die nächste. Bei Fehlern gibt es
Bildschirmfotos und eine Aufzeichnung: `npm run test:e2e:report` im Ordner `frontend`.

### 10. Selbsttest: `tools/sabotage.py` (<!--n:proben-->357<!--/n--> Proben)

Ein Test, der nie fehlschlägt, ist wertlos. Deshalb baut der Selbsttest nacheinander typische Fehler in eine Kopie
des Projekts ein und prüft, dass der passende Test jeden davon meldet.

| Bereich | Beispiele für eingebaute Fehler |
|---|---|
| Texte | ein gelöschter Text, ein vergessenes Komma, ein übersetzter Platzhalter, ein Text, der duzt |
| Oberfläche | ein offenes HTML-Tag, eine umbenannte Variable, ein Knopf nur mit Symbol, eine zu blasse Farbe |
| Rechte und Datenschutz | eine Adresse ohne Anmeldung, eine abgeschaltete Rechteprüfung, ein sichtbarer Vorname, ein Import in eine fremde Sitzung |
| Daten | eine umbenannte Exportspalte, eine Kopie mit Probanden, ein Formular, das eine Kategorie verliert |
| Messung | ein Marker mit falscher Zeit, ein verlorener Block des Protokolls, eine Aufnahme, die nicht wächst |
| Sicherungen und Updates | ein Update ohne Sicherung, eine Wiederherstellung ohne Bestätigung, ein älteres Programm auf neuen Daten |
| Start und Setup | ein Start ohne `migrate`, ein Setup mit den Daten dieses Rechners, ein Fenster, das Programme zurücklässt |
| Hilfe | ein umbenanntes Kapitel, eine Zeile in nur einem Handbuch |

Die Proben stehen in `tools/sabotage.py` und, wenn nur ein Text ausgetauscht wird, in `tools/sabotage_proben.json`.
Jede endet mit einem von vier Ergebnissen: **erkannt**, **NICHT erkannt** (hier fehlt ein Test), **nicht anwendbar**
(die Stelle im Code gibt es nicht mehr, die Probe muss angepasst werden) oder **übersprungen** (eine Voraussetzung
fehlt).

### 11. Abdeckung

Der Bericht zeigt, welche Zeilen die Tests ausführen. Rote Stellen zeigen, wo neue Tests am meisten bringen. Auch
100 % heißt nicht, dass alles richtig geprüft ist.

---

## Nachgerechnet mit anderen Programmen

Am 26.12.2026 haben wir die Berechnungen mit Zufallsdaten gegen fremde Bibliotheken verglichen (SciPy, pingouin, pandas,
neurokit2, MNE, pyxdf, pyedflib und die BIDS-Prüfer). Dieser Vergleich läuft nicht mit den Tests, weil er große Pakete
braucht. Wiederholen Sie ihn, wenn Sie eine Formel ändern.

| Berechnung | Fälle | größte Abweichung | verglichen mit |
|---|---|---|---|
| t-Tests (Welch, gepaart, gegen einen Wert) | je 1500 | unter 1e-6 | SciPy, pingouin |
| Mann-Whitney, Wilcoxon | je 2000 | 4e-14 | SciPy, pingouin |
| ANOVA, Chi-Quadrat mit Cramérs V, Cronbachs Alpha | je 1500 | unter 1e-6 | SciPy, pingouin |
| Pearson, Spearman, Kendall | je 1500 | unter 1e-7 | SciPy |
| Mittelwert, SD, Median, Quantile, Ränge | 2500 | 0 | NumPy, pandas |
| Bandleistung im EEG | 150 Aufnahmen | 6e-6 | `scipy.signal.welch` |
| Werte aus XDF, BDF und EDF | 280 Dateien | Rundung | pyxdf, MNE, pyedflib |
| Zeitachse mit abweichender Uhr | 200 Dateien | 0,5 ms | pyxdf |
| Puls und RMSSD pro Abschnitt | 200 | 0 | neurokit2 |
| BIDS-Export | 7 Aufnahmen | 1e-10 | MNE, BIDS-Validator |

Der Vergleich hat sieben Fehler gezeigt, zum Beispiel ein p-Wert bei lauter gleichen Kommazahlen. Sie sind behoben, und
jeder hat einen eigenen Test. Eine Abweichung bleibt: Springt die Uhr eines Geräts bei einzelnen Messungen grob, weicht
die Zeitachse bis zu 34 ms von pyxdf ab. Von der wahren Zeit war die App dann höchstens 102 ms entfernt, pyxdf 115 ms.

### Was sonst noch von Hand geprüft wurde

Auch diese Prüfungen vom 26.12.2026 gehören nicht zu den Testläufen. Sie lohnen sich vor einer größeren Studie oder einem
neuen Release.

| Prüfung | So geht sie | Was sie gezeigt hat |
|---|---|---|
| Andere Tage | Tests mit verstellter Uhr: 29. Februar, Zeitumstellung, Silvester, 2031, dazu andere Zeitzonen | in der Nacht der Zeitumstellung wurde der Puls doppelt gespeichert (behoben) |
| Kleine Fehler im Code | ein Programm vertauscht Rechenzeichen und Vergleiche, und die Tests müssen es merken | mehrere Lücken in den Tests und einen Fehler im BIDS-Export (behoben) |
| Dauerlauf der Engine | drei Stunden EEG, Uhr und Marker, dazu Verbindungen, die abreißen | kein verlorener EEG-Wert, der Speicher bleibt bei etwa 80 MB. Eine nachgestellte Rechneruhr hätte Pulswerte bis zu 40 Sekunden lang falsch gestempelt (behoben) |
| Wackliges Netz | Antworten verzögern, Fehler einstreuen, Verbindung trennen, Zufallsklicks | der gesperrte Probandenmodus konnte sich beim Start wieder öffnen (behoben) |
| Bedienung ohne Maus und mit Bildschirmleser | jede Seite mit axe-core | nur Kleinigkeiten bei der Reihenfolge der Überschriften |
| Update | Daten von Version 1.0.0 mit dem neuen Programm öffnen und wiederherstellen | gleiche Exporte bis auf gewollte Änderungen |

---

## Was die Tests nicht prüfen

* **Echte Geräte** wie Unicorn, Uhr, Brustgurt, LabRecorder und das echte Labornetz. Machen Sie vor einer Studie
  immer eine Probemessung.
* **Genaue Zeiten** der Marker auf echter Hardware. Die misst die Markeranalyse einer echten Aufnahme.
* **Verständlichkeit** von Texten und Anleitungen. Das zeigt nur ein Versuch mit jemandem, der die App nicht kennt.
* **Bedienung mit einem echten Bildschirmleser** und nur mit der Tastatur.
* **Andere Browser** als Chromium und sehr große Datenmengen.
* **Mailversand** über einen echten Mailserver.
* **Die Setup-Datei auf einem fremden Rechner** ohne Python, mit dem Virenschutz der Hochschule und dem blauen
  Hinweis von SmartScreen.

---

## Tests aus der Ferne

So laufen Tests, wenn am Laptop nur ein Doppelklick möglich ist:

1. Schreiben Sie die gewünschten Tests in `test-results\testauftrag.txt`, einen je Zeile (z. B. `alles`). Zeilen
   mit `;` am Anfang sind Bemerkungen.
2. Doppelklicken Sie auf `tools\testlauf.bat`. Danach steht in `test-results\testauftrag-fertig.txt` je Zeile der
   Rückgabewert. Ohne Auftragsdatei läuft `alles`.
3. Das Fenster schließt sich zwei Minuten nach dem Ende von selbst.

`test.bat pakete` packt die reinen Python-Pakete des Backends in `test-results\backend-pakete.zip`. Auf einem
anderen Rechner mit Python 3.12 oder neuer genügt es, sie zu entpacken:
`PYTHONPATH=<Ordner> python manage.py test eeg_api`. Pakete mit kompilierten Teilen wie numpy stehen nur in der
Liste.

---

## Git-Hook

Der Hook startet die Projektprüfungen vor jedem Commit. Sind sie rot, bricht der Commit mit den Meldungen ab.

```bat
test.bat hook          :: einschalten
test.bat hook-aus      :: ausschalten
git commit --no-verify :: nur dieses eine Mal ohne Prüfung
```

Er dauert nur wenige Sekunden. Die übrigen Tests gehören nicht dazu, weil sie jeden Commit lange aufhalten würden.

---

## Wenn ein Test rot ist

1. **Lesen Sie die Zusammenfassung** am Ende des Laufs. Sie nennt den roten Schritt, die Ursache mit Datei und
   Zeile und was zu tun ist. Ein zweiter Versuch hilft selten, denn die Tests hängen nicht vom Zufall ab.
2. **Öffnen Sie bei Bedarf das Protokoll** `test-results\<Lauf>\<Nr>_<Schritt>.log` und suchen Sie nach „FAIL“,
   „ERROR“ oder „FEHLER“.
3. **Prüfen Sie Ihre letzte Änderung.** Meist ist sie die Ursache. `git diff` zeigt sie, `git checkout -- <Datei>`
   nimmt sie zurück.
4. **Kommen Sie nicht weiter,** schicken Sie `zusammenfassung.txt` und das Protokoll an die Person, die das
   Programm betreut, oder an eine KI.
5. **Löschen Sie nie einen Test, nur damit er grün wird.** Ändert sich eine Regel wirklich, passen Sie den Test
   bewusst an und schreiben den Grund auf.

**Typische Meldungen:**

| Meldung | Ursache | Was hilft |
|---|---|---|
| „Die Pakete … passen nicht zu requirements.txt“ | Paket fehlt oder hat die falsche Version | im Ordner `backend` oder `engine`: `venv\Scripts\python.exe -m pip install -r requirements.txt` |
| „Fatal error in launcher“ | der Projektordner wurde umbenannt | immer `venv\Scripts\python.exe -m pip …` benutzen |
| „Eine Textdatei ist kein gültiges JSON“ | Komma oder Anführungszeichen in `de.json` oder `en.json` | die genannte Zeile und die davor prüfen |
| „Diese Texte kann die App nicht anzeigen“ | `{`, `}` oder `@` im Text | als `{'{'}`, `{'}'}` oder `{'@'}` schreiben |
| „Das Programm verlangt Texte, die es nicht gibt“ | Text fehlt oder Schlüssel ist vertippt | Text in beiden Sprachen ergänzen |
| „Diese Namen stehen im template …“ | Variable umbenannt oder gelöscht | Namen im Template anpassen |
| „Das Frontend ruft Adressen auf, die das Backend nicht kennt“ | Adresse nur auf einer Seite umbenannt | beide Seiten gleich benennen |
| „… ohne Anmeldung“ oder „… darf hier etwas ändern“ | Rechte einer Ansicht verändert | die Ansicht, `eeg_api/permissions.py` und `permission_check.py` prüfen, hier geht es um Datenschutz |
| „Höchstens 90 Zeilen und 20 Verzweigungen je Funktion“ oder „complexity“ (ESLint) | eine Funktion ist zu groß geworden | in kleine Funktionen mit sprechenden Namen aufteilen |
| „… keine passende Migration“ | Modell geändert | `venv\Scripts\python.exe manage.py makemigrations` |
| „Spalten exportierter Dateien haben sich geändert“ | Exportspalte umbenannt | zurücknehmen, oder wenn gewollt `test.bat golden` |
| „Personenbezogene Daten für eine Rolle ohne …“ | Namen ohne Recht sichtbar | `serializers/subject.py` prüfen, hier geht es um Datenschutz |
| „Diese Seiten der App zeigen im Labornetzmodus … etwas anderes“ | eine Seite heißt wie eine Adresse des Servers | Seite umbenennen oder `SERVER_PREFIXES` in `backend/core/urls.py` anpassen |
| „Unsinn in der Adresse bringt den Server zum Absturz“ | ein Wert geht ungeprüft an die Datenbank | mit `id_param` oder `filter_by_ids` aus `eeg_api/query_params.py` lesen |
| Klicktest: „nach 15 s ist von der App nichts zu sehen“ | Seite hängt oder Server antwortet nicht | Bildschirmfoto im Bericht ansehen |
| Klicktests: „übersprungen: Testbrowser“ | Chromium für Playwright fehlt | `npx playwright install chromium` im Ordner `frontend` |
| Klicktests: „Port 8010 ist belegt“ | ein alter Testserver läuft noch | Fenster schließen oder Rechner neu starten |

---

## Golden-Dateien

`backend/eeg_api/tests/golden/export_columns.json` enthält die Spaltennamen aller Exporte und Importvorlagen. Haben
Sie eine Spalte **absichtlich** geändert:

1. Sagen Sie allen Bescheid, die mit den Daten arbeiten.
2. Starten Sie `test.bat golden`. Die Datei bekommt die neuen Namen.
3. Nennen Sie die Änderung in der Dokumentation.

---

## Tests ergänzen

* **Gefundener Fehler:** Er bekommt einen Test, der ohne die Korrektur rot wäre. Ist er allen Tests durchgerutscht,
  kommt eine Probe in `tools/sabotage_proben.json` dazu: Datei, alter Text, neuer Text und der Test, der rot werden
  muss.
* **Neue Funktion:** Schreiben Sie Tests in `backend/eeg_api/tests/` oder `frontend/tests/unit/`. Jede
  Datei liegt im Ordner ihres Themas und heißt nach dem, was sie prüft. Hilfen im Backend sind `fixtures.py` (Konten,
  Studie), `fixture_files.py` (Dateien) und `api_routes.py`, im Frontend `support.js` und für ganze Seiten
  `mountPage.js`. Prüfen Sie, was eine Seite tut, und nicht, wie ihr Quelltext aussieht. Schreiben Sie danach die
  Zahlen dieser Anleitung neu: `python tools\testzahlen.py --schreiben`. Sonst sind die Projektprüfungen rot.
* **Neue Adresse im Backend:** Setzen Sie den Bereich in `BASENAME_AREAS` oder `permission_area`. Öffentliche
  Adressen brauchen einen Eintrag in `PUBLIC_VIEWS` und eine Begründung in [datenschutz.md](datenschutz.md).
* **Neue Seite:** Sie braucht Texte in beiden Sprachen und einen Menüeintrag mit Rechtebereich. Die Klicktests
  öffnen sie von selbst. Ihre Adresse darf nicht mit `api/`, `media/`, `static/` oder `django-admin/` beginnen.
  Nummern aus der Adresse liest `queryId()` aus `src/utils/ui/routeQuery.js`.
* **Neuer Filter im Backend:** Lesen Sie Nummern mit `id_param` oder `filter_by_ids`. Der Rauchtest ruft ihn von
  selbst mit Unsinn auf.
* **Neuer Sicherheitstest im Frontend:** Lesen Sie Dateien über `support.js`, damit der Selbsttest ihn auf seine
  Kopie richten kann.

---

## Abdeckungskarte

Backend-Tests (`backend/eeg_api/tests/`) und Frontend-Tests (`frontend/tests/unit/`) haben dieselben Ordner. Wer etwas
an einem Thema ändert, startet dessen Ordner und die Klicktests daneben.

| Ordner | Was er prüft | Klicktests und Sonstiges |
|---|---|---|
| `accounts` | Anmeldung, zweiter Faktor, Rollen und Rechte, nur eigene Einträge, Probandenkonten, Mails, erster Start | roles, rechte, einzelrechte, bereiche, anmeldung, zugang, erststart |
| `studies` | Studien, Termine, Geräte einer Studie, Stimuli, Marker, Vorlagen, Kopien, Löschen, Lernpfad, Wegweiser | aufbau, planung, safeguards, notizen, wegweiser |
| `participants` | Fragebogen für zu Hause, Links für viele, Selbstanmeldung, Zufallsgruppen | fragebogen, viele-auf-einmal, zugang |
| `sessions` | Sitzungen starten, unterbrechen und beenden, Präsentation und ihr Ablauf, Berichte | sitzungen, workflow, ablauf, regie, marker |
| `forms` | Fragetypen, Folgefragen, Pflichtformulare, Zusatzangaben, Formulare als Datei | fragetypen, planung, kleine-hilfen, zusatzangaben |
| `signals` | Aufnahmen, XDF, LSL, Zeitachse, Frequenzbänder, Störungen, Live-Ansicht | aufnahme, planung, Engine-Tests |
| `analysis` | Studienauswertung, Analysebaukasten, Statistik, Markeranalyse | baukasten, baukasten-verbinden, baukasten-statistik |
| `addons` | Add-ons für Präsentation und Auswertung, Python-Paket | aufnahmen-addons, baukasten |
| `exports`, `imports` (im Frontend `files`) | Tabellen, BIDS und Excel, Import mit Vorschau und Rücknahme | export, import-hilfen, workflow, Golden-Datei |
| `system` | Sicherung, Update, Server und Labornetz, Systemprüfung, Hilfepaket, Aufbewahrung, Protokoll, Geschwindigkeit | sicherungen, server, labornetz, testseite, Startprobe, Paketprobe |
| `help` (nur Frontend) | Handbuch, Anleitungen, Rundgänge, Hilfe neben der Seite, Schnellsuche | hilfe, anleitungen, tours, einsteiger |
| `ui` (nur Frontend) | Dialoge, Listen, Menü, Datum, Meldungen, Adressen der App | pages, einheitlich, aufgeraeumt |

Einrichten, Starten, eigenes Fenster und Setup-Programme prüfen die Werkzeugtests.

Siehe auch: [DEVELOPER.md](DEVELOPER.md), [HANDBUCH.md](HANDBUCH.md) und [datenschutz.md](datenschutz.md).
