# Tests des EEG Framework – warum, was und wie

Diese Anleitung erklärt die automatischen Tests: warum so genau getestet wird, welche Testsuites es gibt, was jede
Schicht prüft, wie gut die Tests sind (Bewertung) und was zu tun ist, wenn ein Test rot wird. Sie ist für alle
geschrieben, die etwas am Projekt ändern – auch ohne Programmierkenntnisse.

---

## Das Wichtigste in 30 Sekunden

**Am einfachsten:** in der App *Verwaltung → Testzentrum* → **Testseite öffnen**. Die **Testseite** öffnet sich in einem eigenen Fenster, das offen bleibt, wenn die App
geschlossen wird: Tests ankreuzen, *Ausgewählte Tests starten*, zusehen, wie jeder Schritt grün oder rot wird. Ohne
laufende App: `tools\testen.bat`. `test.bat` (Menü im schwarzen Fenster) startet dieselben Tests und bleibt für die
Kommandozeile. Seite und Einrichtung sprechen die Sprache von Windows; Schritte und Protokolle der Tests bleiben
deutsch.

| Wann? | Was tun? | Dauer |
|---|---|---|
| Nach **jeder** Änderung (Text, Einstellung, Batch-Datei, Code) | `test.bat` doppelklicken, **1** (Schnelltest) wählen | 1–2 Min. |
| Vor einem Update auf dem Labor-Laptop, vor einer neuen Studie | `test.bat` → **6** (Alles) | 15–20 Min. |
| Ab und zu (z. B. monatlich) | `test.bat` → **7** (Selbsttest): prüft, ob die Tests selbst noch funktionieren | 5–8 Min. |

* **Grün** („Alles in Ordnung“) – weiterarbeiten.
* **Rot** („FEHLGESCHLAGEN“) – nicht ignorieren, siehe [Wenn ein Test rot ist](#wenn-ein-test-rot-ist--schritt-für-schritt).
* **Übersprungen** – eine Voraussetzung fehlt (z. B. der Testbrowser). Die Meldung nennt den Befehl, der sie
  installiert; im Menü bietet `test.bat` an, das gleich zu erledigen.

Die Tests verändern **nie** die echten Daten: Sie arbeiten mit einer eigenen Testdatenbank (im Arbeitsspeicher bzw.
in `frontend\e2e\.data`), eigenen Medienordnern und – beim Selbsttest – mit einer Kopie des Projekts.
Alle verwendeten Werkzeuge sind kostenlos (Django-Testrunner, Vitest, Playwright, coverage.py).

---

## Warum so penibel getestet wird

1. **Forschungsdaten sind unwiederbringlich.** Eine Sitzung mit einer Probandin lässt sich nicht wiederholen. Ein
   Fehler, der Antworten nicht speichert, einen Export verfälscht oder eine Sicherung unbrauchbar macht, kostet echte
   Messungen. Deshalb prüfen Tests auch Dinge, die „eigentlich nie kaputtgehen“ – etwa, ob eine Sicherung, die die App
   schreibt, sich auch wieder einspielen lässt.
2. **Datenschutz ist eine Pflicht, kein Extra.** Ein einziges vergessenes Recht oder eine falsche Zeile in einer
   Ansicht genügt, und im Labornetz kann jede Person Namen, Geburtsdaten oder Antworten lesen. Darum fragt das
   Sicherheitsnetz **jede** Adresse der Programmierschnittstelle (API) mit jeder Rolle ab – rund 1.500 Einzelanfragen
   bei jedem Lauf – und prüft mit echten Demo-Daten, dass Namen nur mit dem Recht „Personendaten“ erscheinen.
3. **Die häufigsten Fehler sind winzig und unsichtbar.** Ein fehlendes Komma in `de.json`, ein `@` in einem Text,
   eine Batch-Datei mit Unix-Zeilenenden, ein umbenannter Menüeintrag: Das sieht man der Datei nicht an, aber die App
   startet nicht mehr oder eine Seite bleibt leer. Genau solche Änderungen machen auch Nicht-Programmierer – und
   genau die werden automatisch gefunden, mit Datei, Zeile und einem Satz, was zu tun ist.
4. **Fehler zeigen sich sonst zu spät.** Eine kaputte Seite fällt erst auf, wenn jemand sie öffnet – womöglich
   mitten in einer Sitzung, mit der Probandin daneben. Tests öffnen alle Seiten, bevor das passiert.
5. **Auswertungen hängen an Spaltennamen.** Auswertungsskripte und Excel-Tabellen erwarten die Spalten des Exports
   genau so, wie sie sind. Eine umbenannte Spalte erzeugt keine Fehlermeldung – nur falsche oder leere Ergebnisse.
   Deshalb sind die Spaltennamen in einer „Golden-Datei“ festgehalten.
6. **Niemand überwacht den Labor-Laptop.** Es gibt keine IT-Abteilung, die Fehlerprotokolle liest. Die Tests sind
   diese Überwachung – vor jeder Änderung statt nach dem Schaden.
7. **Es ist schon passiert.** In Iteration 14 zeigte die Anleitung `pip` über die pip.exe des venv. Nach dem
   Umbenennen des Projektordners funktionierte diese nicht mehr („Fatal error in launcher“), das Paket waitress fehlte,
   und damit liefen weder die Klicktests noch der Labornetz-Modus. Aufgefallen ist das nur zufällig. Heute meldet es
   der Schnelltest sofort („Pakete passen nicht zu requirements.txt“), und die Projektprüfung verbietet die pip.exe in
   allen Anleitungen. Die neuen Texttests fanden beim ersten Lauf außerdem vier Texte, die die App gar nicht anzeigen
   konnte (geschweifte Klammern in Beispielen) – sie waren seit Wochen unbemerkt.
8. **Der erste vollständige Lauf fand sofort echte Fehler.** Die neuen Klicktests öffneten jede Seite
   so, wie es eine Person mit einem Lesezeichen tut – und fanden zwei Fehler, die beim normalen Durchklicken nie
   auffallen: Im Labornetz-Modus (`start.bat lan`) zeigte ein **Neuladen** der Seite „Benutzer“ (`/admin/users`) die
   Anmeldeseite von Django statt der App, weil Djangos eigene Verwaltung dieselbe Adresse belegte. Und die Berichtsseiten
   ohne ausgewählte Sitzung schickten `?event=undefined` an den Server, der mit einem **Serverfehler (500)** abstürzte.
   Beides ist jetzt behoben, und beides prüfen jetzt eigene Tests – auch für jede künftige Seite und jeden künftigen
   Filter. Der lange Klicktest hing außerdem drei Minuten an der einen kaputten Seite und brach dann ab; seitdem hat
   jede Seite höchstens 15 Sekunden, und ein Fehler auf einer Seite verdeckt nicht mehr die übrigen.
9. **Tests sind billig, Ausfälle teuer.** Ein Schnelltest kostet zwei Minuten. Ein ausgefallener Studientag kostet
   Termine, Geld für Probanden und Vertrauen.

**Der Selbsttest prüft die Prüfer.** Ein Test, der nie fehlschlägt, ist wertlos. Deshalb baut `test.bat` → 7
absichtlich <!--n:proben-->149<!--/n--> typische Fehler in eine Kopie des Projekts ein und kontrolliert, dass jeder davon gemeldet wird.

---

**Die Testsuite in Zahlen** – gezählt von `tools/testzahlen.py`, nicht von Hand (die Projektprüfungen melden, wenn
eine Zahl hier veraltet ist). Gezählt werden Testfunktionen im Quelltext: Ein Test, der für jede Seite, jede Rolle oder
jede Sprache läuft, zählt einmal – die Testläufe selbst melden deshalb größere Zahlen.

| Teil | Dateien | Tests |
|---|---|---|
| Projektprüfungen und Werkzeugtests | <!--n:projekt_dateien-->11<!--/n--> | <!--n:projekt_tests-->127<!--/n--> |
| Backend | <!--n:backend_dateien-->61<!--/n--> | <!--n:backend_tests-->662<!--/n--> |
| Frontend: Logik | <!--n:logik_dateien-->51<!--/n--> | <!--n:logik_tests-->534<!--/n--> |
| Frontend: Sicherheitsnetz | <!--n:sicherheit_dateien-->16<!--/n--> | <!--n:sicherheit_tests-->109<!--/n--> |
| Klicktests | <!--n:klick_dateien-->34<!--/n--> | <!--n:klick_tests-->151<!--/n--> |
| Engine | <!--n:engine_dateien-->10<!--/n--> | <!--n:engine_tests-->68<!--/n--> |
| Selbsttest | 1 | <!--n:proben-->149<!--/n--> Proben |

## Die Testsuites zum Aussuchen

`test.bat` ohne Angabe zeigt ein Menü; mit Angabe läuft die Suite direkt (z. B. `test.bat schnell`).

| Nr. | Suite (`test.bat …`) | Dauer | Was wird geprüft | Wann |
|---|---|---|---|---|
| 1 | **Schnelltest** (`schnell`) | 1–2 Min. | Projektprüfungen, Backend-Sicherheitsnetz, alle Frontend-Logik- und Sicherheitstests | nach jeder Änderung |
| 2 | **Backend** (`backend`) | 3–5 Min. | Projektprüfungen + alle <!--n:backend_dateien-->61<!--/n--> Backend-Testdateien (<!--n:backend_tests-->662<!--/n--> Tests) inkl. Rauchtest mit Demo-Daten | nach Änderungen am Server-Code |
| 3 | **Frontend** (`frontend`) | 2–3 Min. | Projektprüfungen, alle Frontend-Tests, Build wie `start.bat lan`, Code-Stil (ESLint) | nach Änderungen an Oberfläche/Texten |
| 4 | **Klicktests** (`klick`) | 5–10 Min. | ein echter Browser: jede Seite auf Deutsch und Englisch, im dunklen Design und auf dem Tablet, jede Rolle, Demo-Ablauf, Touren, Fragebögen, eine neue Installation von Anfang bis Ende | vor Updates, nach größeren Änderungen |
| 5 | **Engine** (`engine`) | 1 Min. | Marker, LSL, Smartwatch-/Unicorn-Quellen (simuliert), installierte Pakete | nach Änderungen an der Engine |
| 6 | **Alles** (`alles`) | etwa 10 Min. | 1–5 zusammen | vor einem Update im Labor |
| 7 | **Selbsttest** (`selbsttest`) | etwa 40 Min. | <!--n:proben-->149<!--/n--> eingebaute Fehler müssen gefunden werden | monatlich, nach Änderungen an Tests |
| 8 | **Abdeckung** (`abdeckung`) | 5 Min. | welcher Programmcode von Tests ausgeführt wird (Bericht im Browser) | zur Bewertung, vor neuen Tests |
| 9 | **Golden-Dateien aktualisieren** (`golden`) | Sek. | schreibt die aktuellen Exportspalten in die Golden-Datei | nur nach **gewollter** Spaltenänderung |

Nur bestimmte Backend-Tests: `test.bat backend eeg_api.tests.test_auth` (beliebige Django-Testnamen).

**Die Testseite:** *Verwaltung → Testzentrum* in der App oder `tools\testen.bat`. Sie bietet die
Suites 1–8 mit Kästchen zum Ankreuzen an („Alles“ schließt 1–5 ein), dazu zwei neue:

| Suite (`test.bat …`) | Dauer | Was wird geprüft | Wann |
|---|---|---|---|
| **Einrichtung prüfen** (`einrichtung`) | ca. 10 s | Ist alles eingerichtet? Python, Node.js, beide Python-Umgebungen, Pakete auf dem Stand von `requirements.txt` / `package.json`, Datenbank, Testbrowser, Desktop-Symbole. Ändert nichts. Neue Migrationen nach einem Update sind nur ein Hinweis – der nächste Start bringt die Datenbank auf Stand | nach einem Update, auf einem neuen Rechner |
| **Startprobe** (`startprobe`) | ca. 1 Min. | zwei Schritte: startet Backend, Engine und Oberfläche im Konsolenfenster, fragt jeden Teil ab und beendet alles wieder; dann dasselbe wie das Desktop-Symbol *EEG Framework starten* im **eigenen Fenster** – der echte Browser öffnet Startseite und App, das Fenster wird geschlossen, danach darf nichts mehr laufen | nach einem Update; die App muss dafür beendet sein |

Die Seite wählt nur aus und zeigt an – jede Suite läuft weiter über `tools\run_tests.py` und schreibt dieselben
Ordner in `test-results\`. Sie ist nur auf diesem Rechner erreichbar (lauscht auf 127.0.0.1, verlangt den
Schlüssel der Sitzung, startet nichts außer den angebotenen Suites). Was etwas verändert (Golden-Dateien,
`audit-fix`, Git-Hook), bleibt bei `test.bat`.

**Weitere Befehle (nicht im Menü, Iteration 17):**

| Befehl | macht |
|---|---|
| `test.bat hook` | schaltet den **Git-Hook** ein: vor jedem Commit laufen die Projektprüfungen (siehe [Git-Hook](#git-hook)) |
| `test.bat hook-aus` | schaltet ihn wieder aus |
| `test.bat pakete` | packt die Python-Pakete des Backends in `test-results\backend-pakete.zip` (siehe [Tests aus der Ferne](#tests-aus-der-ferne)) |
| `test.bat audit` | `npm audit` der Frontend-Pakete: bekannte Sicherheitslücken (nur Hinweis, braucht Internet) |
| `test.bat audit-fix` | `npm audit fix`: installiert die kostenlosen Updates, die `package.json` schon erlaubt (kein `--force`), danach laufen Frontend-Tests und Build; zum Schluss `test.bat alles`. Was übrig bleibt, braucht eine neue Hauptversion – das ist ein Hinweis, kein Fehler |

**Ergebnisse:** Jeder Lauf legt `test-results\<Datum_Uhrzeit>_<Suite>\` an – eine Protokolldatei je Schritt und
`zusammenfassung.txt`; `test-results\letzter-lauf.txt` enthält immer die letzte Zusammenfassung. Die neuesten 20
Läufe bleiben erhalten. **Rückgabewert** von `test.bat` (für Automatisierung): 0 = alles grün, 1 = Fehler,
2 = keine Fehler, aber etwas übersprungen.

**Voraussetzungen**, die `test.bat` selbst prüft und erklärt: Python-Umgebungen (`setup.bat`), Frontend-Pakete
(`npm install`), für Klicktests das Paket waitress und der kostenlose Testbrowser
(`cd frontend` → `npx playwright install chromium`), für den Abdeckungsbericht die Pakete coverage
(`backend\requirements-test.txt`) und `@vitest/coverage-v8`.

Ohne `test.bat` geht alles auch einzeln (im jeweiligen Ordner):

```bat
cd backend
venv\Scripts\python.exe manage.py test eeg_api                      :: alle Backend-Tests
venv\Scripts\python.exe manage.py test eeg_api.tests.test_safety_net :: nur das Sicherheitsnetz
cd ..\frontend
npm test                                 :: alle Frontend-Tests (Logik + Sicherheit)
npm run test:safety                      :: nur die Sicherheitstests des Frontends
npm run test:e2e                         :: Klicktests (Bericht: npm run test:e2e:report)
cd ..\engine
venv\Scripts\python.exe -m unittest discover -s tests
cd ..
python tools\project_checks.py           :: Projektprüfungen (braucht keine Pakete)
```

---

## Was die einzelnen Schichten prüfen

Die Tests sind wie eine Pyramide aufgebaut: unten viele schnelle Prüfungen ohne Server, oben wenige langsame, die
wie ein Mensch durch die App klicken. Jede Schicht fängt andere Fehler.

**Das Setup-Programm** hat zwei eigene Suites. Sie stehen nicht im Menü und nicht in „Alles“, weil
sie etwas bauen und das EEG Framework dafür beendet sein muss:

| Suite (`test.bat …`) | Dauer | Was wird geprüft | Wann |
|---|---|---|---|
| **Paketprobe** (`paket`) | ca. 1 Min. | schnürt den Ordner, den das Setup installiert (`build\paket`: Programm, eigenes Python, Pakete, gebaute Oberfläche), und startet ihn **allein** – mit seinem eigenen Python, ohne Node.js im Suchpfad, mit einem Datenordner, den es noch nicht gibt. Jeder Teil muss antworten, nichts darf im Programmordner landen. Seit Iteration 24 außerdem: Hilfe-Paket ohne Daten, Sicherung vor einem Update, kein Start eines älteren Programms auf neueren Daten | nach Änderungen an Start, Einstellungen oder `requirements.txt` |
| **Setup-Programm bauen** (`installer`) | ca. 3 Min. | Paketprobe, dann baut Inno Setup die Setup-Datei; ein zweites Setup mit eigener Identität wird ohne Rückfragen installiert, gestartet wie vom Startmenü, aktualisiert und wieder entfernt (die **Installationsprobe**) | vor jeder Weitergabe einer Setup-Datei |

`test.bat installer-werkzeug` lädt einmal das kostenlose Inno Setup (13,7 MB) nach `build\werkzeug` – der einzige
Download; er wird gegen eine feste Prüfsumme und die Signatur des Herstellers geprüft und nur dann entpackt.

### 1. Projektprüfungen – `tools/project_checks.py` (<!--n:projekt_tests-->127<!--/n--> Prüfungen und Werkzeugtests, ca. 30 s, ohne Pakete)

Die erste Verteidigungslinie für Dateien, die von Hand bearbeitet werden:

**Werkzeugtests:** `project_checks.py` lädt zusätzlich die Tests der Ein-Klick-Werkzeuge
(Einrichten, Starten, Testseite, das eigene Fenster, das Setup-Programm, Update-Schutz und Hilfe-Paket, die im Setup gewählte Sprache, die
zwei Server der Klicktests). Jeder Bereich hat ein eigenes Modul in `tools/werkzeugtests/` (`test_einrichten.py`, `test_starten.py`,
`test_testfenster.py`, `test_fenster.py`, `test_installer.py`, `test_update.py`, `test_sprache.py`,
`test_klicktests.py`, Gemeinsames in `hilfen.py`). Allein: `python tools\werkzeugtests` oder nur einzelne Bereiche,
z. B. `python tools\werkzeugtests installer fenster`. Ein Modul, das sich nicht laden lässt, wird zum roten Test
(Probe „Ein Werkzeug lässt sich nicht mehr laden“) – seine Tests können nicht still wegfallen. Sie laufen damit in jeder Suite, im Git-Hook und im Selbsttest;
sie installieren nichts und fassen das echte Projekt nicht an. Sie starten kleine Programme und warten auf Ports –
deshalb dauern die Projektprüfungen auf dem Laptop jetzt etwa 18 statt 4 Sekunden. Der Selbsttest lässt die
Werkzeugtests bei Proben weg, die die Werkzeuge nicht berühren (`EEG_SKIP_TOOL_TESTS=1`).

| Prüfung | findet z. B. |
|---|---|
| Batch-Dateien: Windows-Zeilenenden (CRLF), keine BOM, keine Umlaute | `.bat`, die mit einem Unix-Editor gespeichert wurde; erste Zeile „wird nicht erkannt“ |
| Sprungmarken (`goto`/`call :marke`) existieren | umbenannte `:serve`-Marke in `start.bat` |
| in Batch-Dateien genannte Dateien existieren | `start.bat` ruft ein umbenanntes Skript auf |
| keine pip.exe des venv in Anleitungen, Code und Texten | genau der Fehler aus Iteration 14 („Fatal error in launcher“) |
| `manage.py`-Befehle und `npm run`-Befehle in Anleitungen existieren | veraltete Befehle in README/DEVELOPER |
| Links in der Dokumentation zeigen auf vorhandene Dateien | umbenannte Anleitung |
| alle Python-Dateien sind syntaktisch korrekt | fehlender Doppelpunkt, falsche Einrückung |
| alle JSON-Dateien sind gültig (mit Zeile und Spalte) | Komma vergessen/zu viel in `de.json` |
| alle Textdateien sind UTF-8 (ohne BOM bei Code) | Datei als „ANSI“ gespeichert – Umlaute kaputt |
| keine Konfliktmarken (`<<<<<<<`) und keine vergessenen Haltepunkte (`debugger`, `breakpoint()`) | Reste von Zusammenführen/Fehlersuche |
| requirements-Dateien gültig, ohne Doppelte, gleiche Versionen in Backend und Engine | `waitress=3.0.2` (ein `=` fehlt) – `setup.bat` würde scheitern |
| Deutsch und Englisch haben dieselben Texte | Text nur in einer Sprache ergänzt |
| `.gitignore` schützt Datenbank, Medien, Sicherungen, Passwörter, Testergebnisse | Studiendaten landen beim nächsten Commit in git |
| Git-Hook mit Unix-Zeilenenden und `#!/bin/sh`, `.gitattributes` hält ihn so (neu in Iteration 17) | Hook mit Windows-Zeilenenden gespeichert – git kann ihn nicht starten |
| jeder Start des Servers in `start.bat` bringt vorher die Datenbank auf Stand (`migrate`, neu in Iteration 18) | nach einem Update startet der Entwicklungsserver mit alter Datenbank – jede Seite mit neuen Feldern meldet einen Serverfehler |

### 2. Backend-Sicherheitsnetz – `backend/eeg_api/tests/test_safety_net.py` (<!--n:sicherheitsnetz_tests-->26<!--/n--> Tests)

Regeln, die für das **ganze** Backend gelten. Alle Adressen werden automatisch aus der URL-Konfiguration gelesen
(`api_routes.py`) – eine neue Adresse wird also geprüft, ohne dass jemand sie irgendwo einträgt.

* **Code-Gesundheit:** jedes Modul lässt sich laden; Django-Systemcheck ohne Fehler; **kein Modell ohne Migration**
  (sonst bricht der nächste Start ab); Migrationen ohne Konflikte und ohne doppelte Nummern.
* **Anmeldung:** ohne Anmeldung antwortet jede Adresse mit 401 – außer genau drei (Anmeldestatus, erster
  Administrator, Anmeldung). Wird eine weitere Adresse öffentlich, schlägt der Test an.
* **Rechte überall:** jede Ansicht nutzt die Rechteprüfung (`AreaPermission`); keine überschreibt sie; jede
  Router-Adresse hat einen Rechte-Bereich; alle Rechte-Tabellen nennen nur bekannte Bereiche.
* **Rollen-Invarianten über alle Adressen:** „Nur Auswertung“ kann nichts ändern; „Versuchsleitung“ kann nichts
  löschen; die Verwaltung (Konten, Rollen, Protokoll, E-Mails, Einstellungen) bleibt den Administratoren; ein
  Probandenkonto erreicht nur „Meine Daten“; mit Startpasswort geht nur der Passwortwechsel; im Probandenmodus
  erreicht das Tablet nur den Runner der einen Sitzung.
* **Standardrollen:** die Rechte der vier Standardrollen einer neuen Installation sind wie dokumentiert.
* **Sicherheitseinstellungen:** Rechteprüfung als Standard, Schutz-Middleware (CSRF, Anmeldung, Einbetten), kein
  offener Fremdzugriff (CORS), Passwortregeln, zufälliger Schlüssel, **im Labornetz-Modus keine Debug-Seiten**.
* **Adressen im Labornetz-Modus (neu in Iteration 16):** in einem eigenen Prozess, gestartet wie `serve.py`, muss
  **jede Seite der App** (aus `frontend/src/router/index.js`) bei der App ankommen – nicht bei der API, den Dateien
  oder Djangos eigener Verwaltung (jetzt unter `/django-admin/`). Umgekehrt müssen API, Dateien und Django-Verwaltung
  ihre Adressen behalten. Fängt den Fehler „Neuladen von /admin/users zeigt die Django-Anmeldung“.
* **Pakete:** die installierten Versionen sind die aus `requirements.txt` (hätte das fehlende waitress gemeldet).
* **Golden-Datei:** die Spalten aller exportierten Dateien und Import-Vorlagen (14 Listen) sind unverändert.
* **E-Mail-Vorlagen:** alle lassen sich übersetzen, Deutsch und Englisch sind vollständig.
* **Sicherung → Wiederherstellung:** eine Sicherung, die die App schreibt, lässt sich mit `restore.bat`
  zurückspielen; der vorherige Stand bleibt erhalten.

### 3. Rauchtest mit Demo-Daten – `backend/eeg_api/tests/test_smoke_api.py` (<!--n:rauchtest_tests-->5<!--/n--> Tests)

Die Demo-Studie von `demo_data.bat` wird angelegt (Gruppen, Fragebogen, Stimuli, Probanden, durchgeführte
Sitzungen mit Antworten, Geräte, EEG-Datei, Präsentationsprotokoll). Dann wird **jede lesbare Adresse** geöffnet –
Listen und die Details des jeweils ersten Eintrags, dazu Exporte, Auswertung und Import-Vorlagen:

* als Administrator darf **nirgends ein Serverfehler** auftreten;
* als „Nur Auswertung“ darf **nirgends ein Name oder Geburtsdatum** auftauchen (Datenschutz);
* `demo_data.bat --delete` entfernt die Demo wieder, ohne fremde Probanden zu löschen;
* **Unsinn in der Adresse** (neu in Iteration 16): jede Adresse wird zusätzlich mit unsinnigen Werten für **alle**
  Angaben aufgerufen, die die API aus der Adresse liest (`undefined`, `-1`, `1.5`, eine 20-stellige Zahl; dazu
  Datensatznummern wie `/api/sessions/undefined/`). Erlaubt sind eine Meldung (400) oder „nicht gefunden“ (404) –
  **nie ein Serverfehler**. Die Liste der Angaben liest der Test selbst aus dem Code der Ansichten, ein neuer Filter
  wird also ohne Zutun mitgeprüft. Zahlen aus der Adresse prüft der Server zentral in `eeg_api/query_params.py`.
* **Unsinn im Inhalt von Schreib-Anfragen** (neu in Iteration 17): jede Adresse zum Speichern (POST/PUT/PATCH) bekommt
  für **jedes Feld**, das ihre Ansicht aus dem Inhalt liest, Unsinn: `"undefined"`, eine Liste, ein Objekt, eine
  20-stellige Zahl – einmal allein und einmal zusammen mit **sinnvollen Werten der Demo-Studie** für die übrigen
  Felder, damit die Anfrage an den anderen Prüfungen vorbeikommt und das Feld wirklich erreicht. Erlaubt ist eine
  Meldung (400/404), **nie ein Serverfehler**. Die Felder liest der Test aus dem Code der Ansichten. Gefunden und
  behoben: über ein Dutzend Stellen (Antworten speichern mit `group_id`, Sitzung neu starten mit Ort, Add-on-Protokoll,
  Probandenmodus, Ansicht als Rolle, Formular-Prüfungen und Suche der Tabellen, Galerie-Reihenfolge, XDF-Import, Konto
  verknüpfen, Anmeldung, eigenes Konto, Testmail, die Rechteprüfung der Studienrollen). Geprüft wird zentral in
  `query_params.py` (`body_id`, `body_ids`, `body_text`).

Die Demo-Daten stehen als Basisklasse `DemoDataCase` bereit; `test_iteration18.py` nutzt sie für
das **Abfragen-Budget**: jede lesbare Adresse wird zweimal gezählt – mit der Demo-Studie und mit zwölf weiteren
Probanden und Sitzungen. Braucht eine Adresse danach mehr als vier Datenbank-Abfragen zusätzlich, fragt sie die
Datenbank einmal je Datensatz (das bremst mit jeder weiteren Sitzung) – der Test nennt Adresse und Zahlen.

### 4. Backend-Funktionstests (alle übrigen Dateien)

Sie prüfen einzelne Funktionen mit Beispielen: Sitzungsstart und Snapshots, Phasen, Zuordnungen, Fragetypen,
Aufnahmen und Papierkorb, Trigger, Geräte, LSL/XDF, Bandleistung, Exporte und BIDS, Importe, Auswertung, Add-ons,
E-Mails, Konten und Rechte, Aufbewahrung, Sicherung, Kopien (Baustein, Seite, Seitengruppe, Studie ohne Probanden),
Fehlermeldungen aus dem Browser, Abfragen-Budget, der Wegweiser der Startseite – was als erledigt
zählt und was als Nächstes kommt; die Spalte „Ersteller“, Antworten von zu
Hause im Export und die Meldungen des Servers auf Deutsch; Sicherungen in der App, die bestellte
Wiederherstellung beim nächsten Start und die Content-Security-Policy; Regeln für Passwörter und
Benutzernamen, persönliche Einstellungen, der Stand der Rundgänge, „Lernpfad aufräumen“ und Vorlagen;
Antworten, die allein stehen, der Labor-Standard der Darstellung und ein Formular als Datei.
Welche Datei was abdeckt: siehe
[Abdeckungskarte](#abdeckungskarte).

### 5. Frontend-Sicherheitstests – `frontend/tests/unit/safety/` (<!--n:sicherheit_dateien-->16<!--/n--> Dateien, <!--n:sicherheit_tests-->109<!--/n--> Tests)

Sie lesen die Dateien direkt (ohne Browser) und vergleichen Stellen, die zusammenpassen müssen:

| Datei | prüft |
|---|---|
| `i18n.test.js` | `de.json`/`en.json` gültig; gleiche Texte in beiden Sprachen; keine leeren Texte; **gleiche Platzhalter** (`{count}`); jeder Text ist für vue-i18n darstellbar (echter Compiler: `{`, `}`, `@`); **jeder Text, den das Programm verlangt, existiert**; Texte aller Touren und Rechte-Bereiche |
| `components.test.js` | alle 131 Komponenten lassen sich übersetzen (Template, Script, Style); **im Template werden nur Namen benutzt, die das Script kennt** (umbenannte Variable = Fehler beim Öffnen der Seite); jede importierte Datei existiert; seit Iteration 28: kein Ja/Nein-Attribut hängt an einem Text, der leer beginnt (sonst ist der Knopf immer gesperrt) |
| `navigation.test.js` | jede Router-Seite existiert; jeder Menüeintrag öffnet eine Seite, hat einen Rechte-Bereich und Texte; Rechte-Listen von Frontend und Backend sind gleich; jede Tour findet ihre Seite und ihr Element (`data-tour`) |
| `api-paths.test.js` | **jede Adresse, die das Frontend aufruft, gibt es im Backend** (aus `urls.py` und den Ansichten gelesen) bzw. in der Engine (inkl. HTTP-Methode und Live-Verbindungen); alle API-Adressen enden mit `/` |
| `accessibility.test.js` | **Barrierefreiheit in jedem Template:** Knöpfe und Links haben einen Namen (Text, `aria-label` oder `title` – ein Knopf nur mit Symbol fällt auf), jedes Feld eine Beschriftung (auch die automatische von `utils/a11yLabels.js`), jedes Bild ein `alt`, keine feste `id` in einer Schleife; seit Iteration 28: Reiter sind Reiter (`BaseTabs` oder `role="tab"` mit `aria-selected`), keine Reihe einfacher Knöpfe mit `tab-btn` |
| `editor.test.js` | **Textbausteine behalten ihre Listen:** jede Komponente mit dem Editor (`<QuillEditor>`) und der Textbaustein im Runner wandeln gespeicherten Text zuerst mit `toQuill2Html()` um (`utils/editorHtml.js`) – sonst verliert der Editor Quill 2 die Aufzählungen alter Textbausteine |
| `unsaved-input.test.js` | **Eingaben gehen nicht versehentlich verloren:** der Dialog (`BaseModal`) bemerkt Eingaben in einem Formular und fragt, bevor Esc, das Kreuz oder ein Klick daneben ihn schließen; kein anderer Dialog baut sein eigenes Fenster an dieser Rückfrage vorbei; der Runner warnt, bevor ein Tab mit ungespeicherten Antworten geschlossen oder neu geladen wird; **Hilfe kostet keine Eingaben**: F1 und „Hilfe zu dieser Seite“ öffnen die Leiste neben der Seite, nichts im Hilfe-Menü verlässt die Seite, und die Leiste nimmt einem offenen Dialog den Fokus nicht weg |
| `help-topics.test.js` | **Hilfe führt nie ins Leere:** jeder Anker von „Hilfe zu dieser Seite“ (F1, `config/helpTopics.js`) und jeder Schritt des Wegweisers (`utils/roadmap.js`) zeigt auf ein Kapitel, das es in `docs/HANDBUCH.md` gibt; jede Seite des Menüs hat ein eigenes Kapitel; jeder Verweis zwischen Kapiteln im Handbuch findet sein Ziel. **Zwei Sprachen**: `docs/MANUAL.md` hat dieselben Kapitel in derselben Reihenfolge unter denselben Ankern (jede englische Überschrift nennt den Anker des deutschen Kapitels), je Kapitel gleich viele Tabellenzeilen, Listenpunkte und Absätze – so fällt auf, wenn nur ein Handbuch ergänzt wurde –, und seine Verweise finden ihr Ziel |
| `doc-labels.test.js` | **Die Dokumente nennen Knöpfe und Menüs so wie die App:** jeder fett gesetzte Name und jeder Menüpfad (`*A → B*`) in README, Funktionsübersicht, Installationsanleitung, Handbuch/Manual und den kurzen Anleitungen steht in `de.json` bzw. `en.json` (auch als Anfang eines längeren Textes, z. B. „Sicherheit“ für „Sicherheit: Passwörter …“). Was nicht zur App gehört (Windows, Browser, Setup, Tasten, betonte Wörter), steht in `doc-labels.exceptions.json`; eine Ausnahme, die niemand mehr braucht, macht den Test rot |
| `doc-pictures.test.js` | **Bilder der Dokumente:** Deutsch und Englisch haben dieselben Bilder in einer Größe (1280 × 800); jedes Bild eines Dokuments liegt in `docs/bilder` in der Sprache des Dokuments, und kein Bild liegt dort ungenutzt; die App zeigt nur Bilder aus diesem Ordner (alles andere bleibt Text); die heruntergeladene Anleitung und die Anleitungsdatei neben dem Setup tragen ihre Bilder in der Datei |
| `wording.test.js` | **Einfache Wörter und lesbare Farben:** kein Text nennt mehr die Namen der Datenbank (*Event*, *Seiten-Gruppe*, *Phase*, *Metadaten*, *Session* …; englisch *Page Group*, *Metadata* …) – die Meldung nennt den Schlüssel; Deutsch siezt überall, auch in den E-Mails des Servers; Menü und Kategorien benennen dieselben Dinge gleich, kein Bereich heißt wie eine seiner Seiten; kein fest eingebautes „Search...“; kein Spaltenkopf mit fest eingebautem Namen (Iteration 27: über der Liste der Studien stand „Session/Locations“). **Farben:** jede Textfarbe erreicht auf den Flächen, auf denen Text steht, 4,5 : 1 (WCAG AA), im hellen und im dunklen Design; weißer Text auf gefüllten Knöpfen auch beim Darüberfahren; Statustext nimmt die Farben für Text (`--success-text`), nicht die Füllfarben |
| `appearance.test.js` | **Ein Bild auf jeder Seite:** Tag und Uhrzeit folgen der Sprache der App (21.10.2026, 13:30 bzw. 2026-10-21, 13:30), ein Tag ohne Uhrzeit wird von keiner Zeitzone verschoben, keine Seite fragt den Browser nach seinem Datumsformat; mitgelieferte Biosignal-Arten heißen in der Sprache des Kontos; der Text unter einem Seitentitel ist ein `page-lead`, keine Seite zentriert sich selbst, Listen haben eine Überschrift erster Ebene; eine breite Liste vergrößert ihren Rahmen und behält die Zeilenknöpfe am rechten Rand; kein sichtbares Datei-Feld des Browsers; Abstands-Klassen aus Templates gibt es als Stil; kein violetter Knopf Symbole werden gezeichnet, nicht getippt: kein Pfeil-Zeichen in Seiten, Bausteinen und Stilen, und Handbuch und Anleitungen zeichnen ihre Pfeile als Symbol. (Diese zwei Tests und in `analysis-builder.test.js` „die Übungs-Vorlagen nutzen jeden Baustein, jede Berechnung, jedes Diagramm und jeden Test einmal“ stehen seit dem 06.12. auch im Sicherheitsordner, weil der Selbsttest nur dort sucht.) |
| `lists.test.js` | **Listen sagen, was sie enthalten:** jede Art von Eintrag hat in beiden Sprachen einen Text für „neu“ und „bearbeiten“ (*Neue Studie*, *Studie bearbeiten*), jede benannte Seite gibt es im Router, kein Dialog fällt auf „Neuer Eintrag“ zurück; die Spalte „Ersteller“ erscheint erst ab zwei verschiedenen Erstellern, Kopf und Zelle gemeinsam; die mitgelieferten Beschreibungen (Baustein-Typen, Biosignal-Arten, Rollen) stimmen mit der Erstinstallation überein, sind übersetzt und weichen einem selbst geschriebenen Text; unter 900 px startet das Menü geschlossen; die Zeilenknöpfe der Sitzungen bleiben am rechten Rand. |

### 6. Frontend-Logiktests – `frontend/tests/unit/*.test.js` (<!--n:logik_dateien-->51<!--/n--> Dateien, <!--n:logik_tests-->534<!--/n--> Tests)

Reine Rechenlogik der Oberfläche: Zeitplan und Trigger-Codes der Präsentation, Randomisierung, Dauerformate,
Fragebogenwerte, XDF-Viewer, Signalqualität, Importmeldungen, Filter, Auswertung, Add-ons, Bandleistung, Touren,
Sicherungsanzeige, Datensatznummern aus der Adresse (Berichtsseiten, Iteration 16); Bedingungen der
Fragen-Auswertung, Engine-Stand auf Tablets und der Markdown-Leser des Handbuchs – auch dass er kein HTML aus dem Text
durchlässt; Schnellsuche (Treffer, Reihenfolge, Rechte, Probanden nur über den Code), genaue
Fehlermeldungen des API-Clients, Fehlermeldung an den Server (höchstens fünf je Sitzung, keine doppelten), Kopien und
der Runner ohne Sitzung; der Wegweiser der Startseite (Texte, Zahlen, Verweise je Recht, gewählte
Studie) und das Kapitel zu einer Seite für „Hilfe zu dieser Seite“; die Schnellsuche findet Seiten
auch unter ihren alten Namen, und die Standard-Bausteintypen heißen in der Sprache des Kontos; die
Schnellsuche findet Geräte, die Listen lesen
den Ersteller, den der Server schickt; was die Seite *Sicherungen* zeigt und erlaubt, die Tastatur
der Reiter.

**Gezeichnete Komponenten (Iteration 28, `rendered.test.js`):** Die meisten Tests der Seiten lesen die `.vue`-Dateien
als Text und suchen Wörter darin – schnell, aber blind dafür, was das Template daraus macht. `rendered.test.js` zeichnet
Komponenten wirklich, mit dem Server-Renderer von Vue (`vue/server-renderer`, Teil von `vue` – kein neues Paket, kein
Browser): die Reiter (Rollen, `aria-selected`, Tab-Reihenfolge, Ids) und die Seite *Sicherungen*. Was beim Klicken passiert, bleibt bei den Klicktests.

### 7. Build und Code-Stil (Suite „Frontend“)

Der Build entspricht dem von `start.bat lan` (in einen Testordner, die echte `dist` bleibt unberührt). ESLint ist
eine **echte Prüfung**: Der Stand ist ohne Meldungen, und eine neue Meldung macht die Suites
„Frontend“ und „Alles“ rot. Die Meldung nennt Datei, Zeile und Regel; meist ist es eine unbenutzte Variable oder ein
Tippfehler im Template.

### 8. Engine-Tests – `engine/tests/` (<!--n:engine_dateien-->10<!--/n--> Dateien, <!--n:engine_tests-->68<!--/n--> Tests)

Live-Ansicht und Signalqualität, Quellen (Testsignal, Smartwatch-Bridge, Unicorn, Bluetooth-Herzfrequenz),
LSL-Einstellungen und Marker, LabRecorder-Fernsteuerung (gegen einen nachgebauten Server), ein Test mit echtem
pylsl, die installierten Engine-Pakete passen zu `requirements.txt` und **wer was darf**
(`engine/access.py`): ein Tablet im Labornetz sieht den Stand der Engine, kann aber keine Trigger senden und nichts
steuern; fremde Seiten, Adressen aus dem Internet und Anfragen ohne Browser-Seite bekommen nichts; der
Kopplungscode der Smartwatch-Brücke bleibt am Laborrechner.

### 9. Klicktests – `frontend/e2e/` (Playwright, <!--n:klick_dateien-->34<!--/n--> Dateien, <!--n:klick_tests-->151<!--/n--> Tests)

Ein echter Browser (Chromium) gegen einen eigenen Testserver (Port 8010, eigene Datenbank, Demo-Studie) und einen zweiten (Port 8011, Daten in `e2e/.data/leer`) mit einer Datenbank wie nach einer neuen
Installation – nur was die Migrationen mitbringen, keine Demo-Studie. Der zweite startet, sobald der erste
antwortet (der erste baut die Oberfläche und leert `e2e/.data`):

| Datei | prüft |
|---|---|
| `pages.spec.js` | **jede Seite** öffnet sich auf **Deutsch und Englisch** ohne JavaScript-Fehler, ohne Fehlermeldung in der Konsole, ohne Serverfehler, ohne rohe Textschlüssel, ohne „Seite existiert nicht“; auch **im dunklen Design** und **auf einem Tablet hochkant** (768 × 1024), und auf jeder Seite werden Kontrast und Platz gemessen (siehe unten) |
| `roles.spec.js` | je Standardrolle ein neues Konto (Startpasswort → eigenes Passwort): jede Seite des Menüs funktioniert, die Verwaltung bleibt gesperrt (Seite und API), „Nur Auswertung“ hat keine „Neu“-Knöpfe und kann nichts speichern |
| `workflow.spec.js` | Demo-Studie: Die Liste zeigt die Sitzungen, Einzel-, Gesamt- und Phasenbericht, Berichte ohne Auswahl erklären, was fehlt (mit Weg zurück), Export mit den dokumentierten Spalten und ohne Namen, Auswertung |
| `regie.spec.js` | *Präsentation* und *Geräte & Aufnahme* als Regiepult: am Anfang ist nur ein Fenster offen, *Alles öffnen* zeigt alle, der Browser merkt es sich; die schmale Menüleiste; die Vorprüfung führt zu dem, was fehlt, und Playlist und Marker-Gruppe gehören danach zusammen; das Probandenfenster zeigt nur die Stimuli, ohne Knöpfe, und wird es mitten im Durchlauf geschlossen, läuft er ohne verlorenen Marker weiter; ein Stimulus ohne Dauer lässt sich auch mit schwarzem Bild verlassen; ein Knopf nimmt den Puls auf, auch von einem Brustgurt über Bluetooth |
| `sitzungen.spec.js` | die Seite *Sitzungen*: eine Sitzung aus *Als Nächstes* starten, unterbrechen und an derselben Stelle fortsetzen; Gruppe und Kennung stehen nur im Menü der Versuchsleitung; Ja/Nein ohne Antwort hält auf; Abschnitte, Suche und Filter; die alte Adresse führt auf die neue Seite; Datumsfeld mit Tippen, Kalender und falscher Eingabe; auf dem Handy ragt nichts heraus, *Speichern* bleibt in langen Dialogen sichtbar |
| `aufbau.spec.js` | die Vorschau (Auge) zeigt einen Termin Seite für Seite wie in der Sitzung, Eingaben werden nicht gespeichert und nicht nachgefragt; die Seite eines Termins: neue Seiten, neuer Text-Baustein, Reihenfolge ändern, Vorschau daneben, alles steht danach so auf dem Server; der Reiter *Aufbau* einer Studie zeigt jede Gruppe mit ihren Terminen, die Vorprüfung der Präsentation nur, was fehlt |
| `aufgeraeumt.spec.js` | die aufgeräumte Oberfläche: Startseite nur mit Wegweiser, Menü mit *Durchführen*, *Vorbereiten* und *Auswerten*, zusammengehörende Seiten als Reiter darüber, Hell/Dunkel im Benutzermenü; Kategorien als eine Seite mit Auswahl, die Schnellsuche findet weiter jede Liste; die fünf Reiter einer Studie; die ID-Spalte als Einstellung des Kontos; *Sitzungen* und *Studienauswertung* wählen die einzige Studie selbst; die Liste der Sitzungen mit einem Export-Knopf und eingeklappten Filtern; die Präsentation mit drei Feldern, Marker-Karten erst mit Marker-Gruppe; die Kurzanleitung *Messen mit Unicorn und Uhr*; der Rundgang *Termin aufbauen* von Anfang bis Ende mit echten Klicks |
| `tours.spec.js` | das Hilfe-Menü zeigt genau drei Dinge (Hilfe zu dieser Seite, *Diese Seite erklären*, *Als Nächstes*), der Lernpfad mit 15 Rundgängen steht auf der Seite *Anleitungen*; die Rundgänge mit echten Klicks in der Übungsstudie; *Diese Seite erklären* findet auf acht Seiten jedes Element; die Taste **?** öffnet die Tastenkürzel und von dort das Glossar |
| `metadata.spec.js` | neue Fragetypen, Pflichtformulare, Sicherungseinstellungen |
| `editor.spec.js` | ein alter Textbaustein (Listen von Quill 1) behält im echten Editor Aufzählung, Nummerierung und Einrückung – auch nach dem Speichern |
| `safeguards.spec.js` | Schnellsuche mit Maus und Tastatur (Strg+K, Pfeile, Enter; ein Proband über seinen Code), die Rückfrage vor verworfenen Eingaben in einem Dialog, „Kopie anlegen“ an einem Baustein, „Studie kopieren“ (Aufbau ja, Probanden und Sitzungen nein), der Runner ohne Sitzung |
| `testseite.spec.js` | Die Testseite: die echte Seite im echten Browser kreuzt „Einrichtung prüfen“ an, startet und sieht Schritt und Ergebnis; ohne Schlüssel antwortet die Seite mit 403; „Testseite beenden“ |
| `wegweiser.spec.js` | Der Wegweiser der Startseite mit der Demo-Studie: Stand und Zahlen jedes Schritts wie vom Server gemeldet, genau ein nächster Schritt, sein Knopf führt zur richtigen Seite; einklappen bleibt nach dem Neuladen; „Im Handbuch nachlesen“ öffnet das richtige Kapitel des Handbuchs, **?** → *Hilfe zu dieser Seite* und **F1** zeigen es in der Leiste neben der Seite (seit Iteration 25; die Seite bleibt, F1 schließt wieder); Verweise im Handbuch springen, ohne die Suche zu leeren |
| `fragebogen.spec.js` | Der Fragebogen für zu Hause, der ganze Weg: die Seite erstellt die Datei für einen Probanden der Demo-Studie; die Datei wird wie ein E-Mail-Anhang geöffnet (`file://`), Pflichtfragen halten auf, eine Pause (Datei schließen und wieder öffnen) verliert nichts, am Ende entsteht die Antwortdatei; die Seite prüft und speichert sie, die Antworten stehen im Bericht der Sitzung. Dazu: der zurückgeschickte Fragebogen statt der Antwortdatei wird benannt, ein Antwort-Code aus einem E-Mail-Text wird gelesen, eine vorhandene Antwort bleibt ohne den Haken „ersetzen“, nach dem Zurücksetzen gilt die alte Datei nicht mehr; Menü, Launcher-Verweis und **F1** führen zur Seite bzw. zu ihrem Kapitel |
| `version.spec.js` | Hilfe-Menü und *Verwaltung → Einstellungen* zeigen die Version aus der Datei `VERSION` |
| `erststart.spec.js` | **Eine neue Installation, nur durch Klicken:** erstes Konto auf der Seite „Ersten Administrator anlegen“, Willkommen, Wegweiser „Noch keine Studie“, das Menü in einfachen Wörtern; Unicorn und Smartwatch sind schon da; ein Fragebogen mit einer Frage (Skala); eine Studie, im Reiter *Aufbau* ein neuer Termin mit Gerät, auf seiner Seite eine Seite mit dem Fragebogen; unter *Sitzungen* ein neuer Proband (die einzige Gruppe und der einzige Termin sind schon gewählt), die Sitzung mit einer Antwort, der Bericht mit der Antwort, die Liste der Sitzungen und der Wegweiser mit „Abgeschlossen: 1 von 1“. Keine Testdaten über die API |
| `hilfe.spec.js` | **Hilfe neben der Seite:** F1 mitten in einem Dialog mit Eingaben – Seite, Dialog, Eingabe und Fokus bleiben, es lässt sich weitertippen, der Dialog rückt zur Seite statt unter die Leiste; die Leiste wird über dem Dialog mit der Maus bedient. Verweise zwischen Kapiteln bleiben in der Leiste, *Ganzes Handbuch öffnen* öffnet ein eigenes Fenster am selben Kapitel, beim Seitenwechsel bleibt das Gelesene stehen, bis F1 das Kapitel der neuen Seite verlangt; Esc und F1 schließen; ein schmales Fenster legt die Leiste über die Seite. **Zwei Sprachen:** ein englisches Konto liest das englische Kapitel unter demselben Anker (Leiste und Handbuch-Seite). Vor der Anmeldung: Sprache des Browsers, die im Setup gewählte Sprache geht vor und wird gezeigt, nicht als Wahl gemerkt; wer umschaltet, behält seine Wahl |

**Robust bei Fehlern:** Jede Seite hat höchstens 15 Sekunden, um die App zu zeigen; sonst wird sie
mit Grund gemeldet (z. B. „zeigt eine Seite von Django statt der App“) und die nächste Seite geprüft. Stürzt der
Browser-Tab ab, geht es in einem neuen Tab weiter. Lassen sich drei Seiten nacheinander gar nicht öffnen (Testserver
weg?) oder läuft die Zeit des Tests ab, werden die übrigen Seiten als „nicht geprüft“ aufgezählt, statt dass der
ganze Test ohne Ergebnis abbricht.

**Barrierefreiheit:** Auf jeder geöffneten Seite prüft der Klicktest zusätzlich, was ein
Bildschirmleser braucht – an der fertig gezeichneten Seite, also auch für Inhalte aus Daten: Knöpfe und Links mit
Namen, Felder mit Beschriftung, Bilder mit `alt`, keine doppelten `id`s. Funde stehen als „Barrierefreiheit: …“ mit
Element und Bereich in der Meldung.

**Lesbarkeit und Platz:** Auf jeder geöffneten Seite misst der Klicktest außerdem den **Kontrast
jedes Textes** zu dem, was wirklich darunter liegt (auch halbdurchsichtige Schichten; Platzhalter leerer Felder
zählen mit; ausgeschaltete Knöpfe und Text auf Bildern nicht) – mindestens 4,5 : 1, große Schrift 3 : 1 – und ob
**jedes Feld und jeder Knopf Platz hat**: nicht schmaler als 44 px, nicht abgeschnitten, nicht außerhalb des
Fensters, die Seite nicht breiter als das Fenster (Tabellen dürfen seitlich rollen). Funde stehen als
„Lesbarkeit: …“ bzw. „Platz: …“ mit Farbpaar oder Element in der Meldung.

Bei Fehlern speichert Playwright Bildschirmfotos und eine Aufzeichnung: `cd frontend` → `npm run test:e2e:report`.

### 10. Selbsttest – `tools/sabotage.py` (<!--n:proben-->149<!--/n--> Sabotage-Proben)

Eine Kopie des Projekts wird angelegt; nacheinander wird je ein typischer Fehler eingebaut und nur der Test
ausgeführt, der ihn finden muss. Zuerst wird geprüft, dass diese Tests auf der unveränderten Kopie grün sind.

| Bereich | eingebauter Fehler | muss melden |
|---|---|---|
| Texte | Text in `en.json` gelöscht · Komma in `de.json` vergessen · Platzhalter mitübersetzt · E-Mail-Adresse (`@`) im Text | Texttests / Projektprüfung |
| Oberfläche | HTML-Tag nicht geschlossen · Variable nur im Script umbenannt · Komponente umbenannt · `data-tour` entfernt · Menüeintrag vertippt · API-Adresse vertippt | Komponenten-, Navigations-, API-Tests |
| Dateien von Hand | Python-Doppelpunkt fehlt · pip.exe in Anleitung · `start.bat` mit Unix-Zeilenenden · Sprungmarke umbenannt · `=` fehlt in `requirements.txt` · verlinkte Anleitung umbenannt | Projektprüfungen |
| Backend | Adresse ohne Anmeldung (`public = True`) · Rechteprüfung abgeschaltet · „Nur Auswertung“ bekommt Löschrecht · Modell ohne Migration · Exportspalte umbenannt · E-Mail-Vorlage ohne `{% endif %}` · Ansicht stürzt mit Daten ab · Vornamen ohne Recht sichtbar | Sicherheitsnetz / Rauchtest |
| Funde des ersten Laufs | Djangos Verwaltung wieder unter `/admin/` (verdeckt die Verwaltung der App) · ein neuer Filter nimmt `?subject=` ungeprüft an | Labornetz-Adressen / Unsinn in der Adresse |
| Iteration 17 | ein Knopf zeigt nur noch ein Symbol (kein Name für Bildschirmleser) · Antworten speichern nimmt `group_id` ungeprüft an · die Engine nimmt Trigger von jedem Gerät im Labornetz an · der Editor bekommt alte Textbausteine ohne Umwandlung | Barrierefreiheit / Unsinn in Schreib-Anfragen / Engine-Zugriff / Textbausteine behalten ihre Listen |
| Iteration 18 | der Stand der Sitzungen fragt die Datenbank wieder einmal je Sitzung · eine Studie wird samt ihren Probanden kopiert · `start.bat` startet den Server ohne `migrate` · ein Dialog schließt bei Escape wieder sofort | Abfragen-Budget / Kopie-Tests / Projektprüfung / Eingaben gehen nicht verloren |
| Iteration 19 | die Testseite startet Tests ohne den Schlüssel der Sitzung · das Desktop-Symbol startet die Server ohne `migrate` | Werkzeugtests (laufen mit den Projektprüfungen) |
| Iteration 20 | ein Kapitel des Handbuchs wird umbenannt · ein Bereich des Menüs verliert seine Hilfe · der Wegweiser meldet die Sitzungen als erledigt, sobald eine einzige fertig ist | Hilfe führt nie ins Leere / Wegweiser-Tests |
| Iteration 21 | das Fenster wird geschlossen, aber Backend, Engine und Oberfläche laufen weiter · die Startseite des Fensters antwortet auch fremden Webseiten · das Symbol „starten“ öffnet wieder das Konsolenfenster | Werkzeugtests (laufen mit den Projektprüfungen) |
| Iteration 27 | eine neue Meldung des Servers bekommt keinen deutschen Text · die Spalte „Ersteller“ der Seiten ist wieder leer · Antworten von zu Hause erscheinen im Export als im Labor ausgefüllt · ein Spaltenkopf bekommt wieder einen fest eingebauten Namen | `test_iteration27.py` / `wording.test.js` |
| Iteration 28 | eine Wiederherstellung wird ohne den eingetippten Namen bestellt · der Start führt eine bestellte Wiederherstellung nicht aus · die Content-Security-Policy erlaubt wieder `eval` · hochgeladene HTML-Dateien laufen wieder als Seite der App · die Reiter einer Studie sind wieder einfache Knöpfe · eine Zahl in dieser Datei wird von Hand geändert · ein Werkzeug lässt sich nicht laden und seine Tests fallen still weg · ein Knopf hängt an einem Text, der leer beginnt | `test_iteration28.py` / Barrierefreiheit / Komponenten / Projektprüfungen / Werkzeugtests |
| Iteration 31 | die Kopie eines Formulars macht alle Fragen zur Pflicht · die Kategorie einer Frage geht in der Formular-Datei verloren · die Sicherungs-Erinnerung übergeht den Abstand der automatischen Sicherung | `test_iteration31.py` |
| Iteration 30 | „Nichts davon“ lässt sich mit anderen Antworten mischen · der Runner wählt bei „Nichts davon“ die anderen nicht ab · der Fragebogen für zu Hause lässt „Nichts davon“ neben anderen stehen · der Labor-Standard der Darstellung wird übergangen · ein importiertes Formular nimmt eine gleichnamige Frage mit anderen Einstellungen · die Vorschau eines Formular-Imports legt das Formular schon an | `test_iteration30.py` / Sicherheitsnetz (`take-home-file.test.js`, liest die sabotierte Kopie) |
| Iteration 29 | die Passwortregeln der Einstellungen werden umgangen · der erste Administrator darf einen zu kurzen Benutzernamen haben · persönliche Einstellungen nehmen jeden Wert an · „Lernpfad aufräumen“ löscht auch Fragen anderer Konten · ein Rundgang springt weiter, obwohl der Schritt schon erledigt war · LabRecorder wird ohne Fernsteuerung gestartet · das Setup landet nicht mehr im Projektordner | Sicherheitsnetz / `test_iteration29.py` / `iteration29.test.js` / Engine `test_iteration29.py` / Werkzeugtests (`CompleteInstallerTests`) |
| Iteration 26 | ein Menüpunkt heißt wieder wie in der Datenbank („Events“) · ein deutscher Text duzt · ein Suchfeld zeigt wieder „Search...“ · die blasse Textfarbe wird wieder zu hell · grüne Knöpfe bekommen wieder das helle Grün · eine neue Installation bekommt ihre Geräte, obwohl das Labor schon eigene hat · die Kanäle des Unicorn stehen falsch · eine E-Mail duzt · vor den Klicktests wird nur einer der zwei Ports geprüft · der Server der neuen Installation bekommt doch die Demo-Studie | `wording.test.js` / `test_iteration26.py` / Werkzeugtests (`ClickTestServerTests`) |
| Iteration 25 | ein Kapitel des englischen Handbuchs verliert seinen Anker · das deutsche Handbuch bekommt eine Zeile, das englische nicht · F1 öffnet wieder das Handbuch statt der Leiste · die Leiste nimmt einem offenen Dialog den Fokus weg · das Setup fragt nicht mehr nach der Sprache · der Start gibt die gewählte Sprache nicht weiter · ein Satz der Konsole bleibt in einer englischen Installation deutsch · neue Konten übernehmen die Sprache der Installation nicht · die Anmeldeseite erfährt sie nicht | Hilfe führt nie ins Leere / Eingaben gehen nicht verloren / Werkzeugtests (`LanguageTests`) / `test_iteration25.py` |
| Iteration 24 | ein Programm, das älter ist als seine Daten, startet trotzdem · ein Update ändert die Datenbank, ohne sie vorher zu sichern · das Hilfe-Paket nimmt E-Mail-Adressen aus den Protokollen mit · die Sicherung vor einem Update zählt als automatische und wird aufgeräumt · die App nennt ihre Version nicht mehr | Werkzeugtests (`UpdateTests`) / `test_iteration24.py` |
| Iteration 23 | das Setup-Programm packt Datenbank und Schlüssel dieses Rechners mit ein · das Setup verlangt Administratorrechte · die installierte Fassung lauscht im Netz · nach dem Installieren zeigen die Pakete auf das Python des Bau-Rechners · die geladene Datei (Inno Setup) wird nicht mehr gegen ihre Prüfsumme geprüft · eine installierte Fassung legt die Datenbank wieder in den Programmordner | Werkzeugtests (laufen mit den Projektprüfungen) / `test_iteration23.py` |
| Iteration 22 | die Datei für zu Hause nimmt auch die Seiten nur für das Team mit · eine Antwortdatei wird angenommen, ohne den Schlüssel der Sitzung zu prüfen · ein Link im Text des Fragebogens darf ein Programm starten (`javascript:`) · der Fragebogen lässt Pflichtfragen ohne Antwort durch | Tests des Fragebogens für zu Hause (Backend) / Regeln der Datei (Sicherheitsnetz der Oberfläche) |

Ergebnis je Probe: **erkannt** (gut) · **NICHT erkannt** (das Netz ist dort blind – Test ergänzen!) ·
**nicht anwendbar** (die Stelle im Code gibt es nicht mehr – Probe in `tools/sabotage.py` anpassen) ·
**übersprungen** (Voraussetzung fehlt oder der Test ist schon ohne Fehler rot).

### 11. Abdeckung (Suite „Abdeckung“)

Misst, welche Zeilen des Programmcodes beim Testen ausgeführt werden (Backend mit coverage.py, Frontend mit
`@vitest/coverage-v8`) und erzeugt HTML-Berichte zum Öffnen im Browser. Abdeckung ist ein Wegweiser, kein Ziel:
100 % ausgeführter Code heißt nicht, dass alles richtig geprüft ist – aber 0 % heißt sicher, dass nichts geprüft
wird. Rote Stellen im Bericht zeigen, wo neue Tests am meisten bringen.

---

## Was (noch) nicht automatisch geprüft wird

* **Echte Geräte:** Unicorn-EEG, Smartwatches/Brustgurte, LabRecorder und das echte Labornetz – sie werden simuliert.
  Vor einer Studie deshalb wie gewohnt eine Probemessung (siehe [HANDBUCH.md](HANDBUCH.md)).
* **Aussehen:** ob etwas schön oder gut lesbar ist, ob Knöpfe auf kleinen Tablets passen.
* **Verständlichkeit:** ob Wegweiser, Handbuch und Meldungen für Menschen ohne IT-Kenntnisse wirklich klar sind
  – das zeigt nur ein Versuch mit einer Person, die die App noch nicht kennt.
* **Barrierefreiheit mit einem echten Bildschirmleser:** geprüft werden Namen, Beschriftungen, `alt` und `id`s
  – nicht Lesereihenfolge, Kontraste und Bedienung nur mit der Tastatur.
* **Andere Browser** als Chromium, **sehr große Datenmengen**.
* **Genaue Zeitmessung** der Trigger auf der echten Hardware (die Logik ist getestet, die Latenz misst die
  Trigger-Analyse einer echten Aufnahme).
* **E-Mail-Versand** über einen echten Mailserver (getestet wird bis zur fertigen Nachricht).
* **Windows-Verhalten der Batch-Dateien** über die statischen Prüfungen hinaus.
* **Die Setup-Datei auf einem fremden Rechner**: Die Installationsprobe läuft auf dem Rechner, auf dem
  gebaut wird – dort gibt es Python, Edge und alle Laufzeit-Bibliotheken von Windows. Ob die Installation auf einem
  Rechner **ohne** Python, mit Virenschutz der Universität und mit dem blauen SmartScreen-Hinweis gelingt, zeigt nur
  ein Versuch dort .

---

## Tests aus der Ferne

Tests können auch angestoßen werden, ohne dass jemand am Laptop tippt, etwa wenn bei der Fehlersuche
geholfen wird und nur Dateien und ein Doppelklick möglich sind:

1. In `test-results\testauftrag.txt` stehen die gewünschten Suites, eine je Zeile (z. B. `alles`, `selbsttest`,
   `audit`); Zeilen mit `;` am Anfang sind Bemerkungen.
2. Doppelklick auf `tools\testlauf.bat`: es ruft `test.bat` für jede Zeile auf und schreibt danach
   `test-results\testauftrag-fertig.txt` mit je einer Zeile `Suite = Rückgabewert` (0 = grün, 1 = rot,
   2 = etwas übersprungen). Ohne Auftragsdatei läuft `alles`.
3. Das Fenster schließt sich zwei Minuten nach dem Ende von selbst. Protokolle wie immer in `test-results\`.

`test.bat pakete` packt die reinen Python-Pakete des Backends (Django, Django REST framework, waitress …) in
`test-results\backend-pakete.zip` mit einer Liste `paket-liste.json`. Auf einem zweiten Rechner mit Python 3.12+
genügt Entpacken, um die Backend-Tests ohne `pip install` laufen zu lassen
(`PYTHONPATH=<entpackter Ordner> python manage.py test eeg_api`). Pakete mit kompilierten Teilen (numpy, coverage)
werden nur aufgelistet, nicht gepackt. Es wird nichts installiert oder verändert.

---

## Git-Hook

Wer mit git arbeitet, kann die Projektprüfungen (Batch-Dateien, Texte in beiden Sprachen, requirements, Links,
Python-Syntax, vergessene Haltepunkte) **vor jedem Commit** automatisch laufen lassen:

```bat
test.bat hook          :: einschalten (git config core.hooksPath tools/githooks)
test.bat hook-aus      :: ausschalten
git commit --no-verify :: nur dieses eine Mal ohne Prüfung (Ausnahme!)
```

Sind die Prüfungen rot, bricht der Commit mit den Meldungen ab – der Fehler landet gar nicht erst in git. Der Hook
(`tools/githooks/pre-commit`) braucht wenige Sekunden und nutzt das Python von `backend\venv`. Er ist ein
Shell-Skript und muss Unix-Zeilenenden behalten; dafür sorgt `.gitattributes`, und die Projektprüfungen kontrollieren
es. Warum nur die Projektprüfungen und nicht mehr: alles, was länger als ein paar Sekunden dauert, wird bei jedem
Commit lästig und dann mit `--no-verify` umgangen – die vollständigen Suites gehören vor ein Update im Labor.

---

## Wenn ein Test rot ist – Schritt für Schritt

1. **Nicht ignorieren und nicht einfach nochmal starten.** Die Tests haben ihre eigene Datenbank und sind nicht
   vom Zufall abhängig: rot heißt fast immer, dass etwas wirklich nicht mehr so funktioniert wie geprüft.
2. **Die Zusammenfassung lesen.** Am Ende des Laufs stehen der fehlgeschlagene Schritt und die wichtigsten
   Meldungen. Die Meldungen der neuen Tests sind deutsch und sagen, **was** falsch ist (mit Datei und Zeile) und
   **was zu tun** ist.
3. **Bei Bedarf das Protokoll öffnen:** `test-results\<Lauf>\<Nr>_<Schritt>.log` – nach „FAIL“, „ERROR“ oder
   „FEHLER“ suchen.
4. **Die letzte eigene Änderung prüfen.** Meist ist sie die Ursache. Rückgängig machen (git: `git diff` zeigt sie,
   `git checkout -- <Datei>` nimmt sie zurück) und den Test wiederholen.
5. **Typische Meldungen:**

| Meldung | Ursache | Abhilfe |
|---|---|---|
| „Die Pakete … passen nicht zu requirements.txt“ | Paket fehlt oder falsche Version | im Ordner `backend` bzw. `engine`: `venv\Scripts\python.exe -m pip install -r requirements.txt` |
| „Fatal error in launcher“ beim Installieren | pip.exe des venv nach Ordnerumbenennung | immer `venv\Scripts\python.exe -m pip …` verwenden |
| „Eine Textdatei ist kein gültiges JSON“ | Komma/Anführungszeichen in `de.json`/`en.json` | genannte Zeile und die davor prüfen |
| „Diese Texte kann die App nicht anzeigen“ | `{`, `}` oder `@` im Text | als `{'{'}`, `{'}'}`, `{'@'}` schreiben |
| „Das Programm verlangt Texte, die es nicht gibt“ / „rohe Textschlüssel“ | Text fehlt oder Schlüssel vertippt | Text in beiden Sprachen ergänzen |
| „Diese Namen stehen im template …“ | Variable umbenannt/gelöscht | Namen im Template anpassen |
| „Das Frontend ruft Adressen auf, die das Backend nicht kennt“ | Adresse auf einer Seite umbenannt | beide Seiten gleich benennen |
| „… ohne Anmeldung“ / „… darf hier etwas ändern“ | Rechte einer Ansicht verändert | `eeg_api/permissions.py`, Ansicht prüfen – **Datenschutz!** |
| „… keine passende Migration“ | Modell geändert | `venv\Scripts\python.exe manage.py makemigrations` oder Änderung zurücknehmen |
| „Spalten exportierter Dateien haben sich geändert“ | Exportspalte umbenannt | rückgängig machen – oder (gewollt) `test.bat golden` + dokumentieren |
| „Personenbezogene Daten für eine Rolle ohne …“ | Namen ohne Recht sichtbar | `serializers/subject.py` prüfen – **Datenschutz!** |
| „Diese Seiten der App zeigen im Labornetz-Modus … etwas anderes“ | eine Seite heißt wie eine Adresse des Servers (`api/`, `media/`, `static/`, `django-admin/`) | Seite umbenennen oder `SERVER_PREFIXES` in `backend/core/urls.py` anpassen |
| „Unsinn in der Adresse bringt den Server zum Absturz“ | eine Ansicht gibt einen Wert aus der Adresse ungeprüft an die Datenbank | Wert mit `id_param` / `filter_by_ids` aus `eeg_api/query_params.py` lesen |
| Klicktest „zeigt eine Seite von Django statt der App“ | wie oben: Adresse belegt | siehe Labornetz-Modus |
| Klicktest „nach 15 s ist von der App nichts zu sehen“ | Seite hängt, Server antwortet nicht, Weiterleitung ins Leere | Bildschirmfoto im Bericht (`npm run test:e2e:report`) ansehen |
| Klicktests „übersprungen: Testbrowser“ | Chromium für Playwright fehlt | `cd frontend` → `npx playwright install chromium` |
| Klicktests „Port 8010 ist belegt“ | alter Testserver läuft noch | Fenster schließen, Laptop neu starten |

6. **Unklar?** `zusammenfassung.txt` und das Protokoll des roten Schritts an die zuständige Person (oder an Claude)
   schicken.
7. **Niemals einen Test löschen oder abschwächen, nur damit er grün wird.** Der Test ist der Rauchmelder, nicht
   das Feuer. Ändert sich eine Regel wirklich (z. B. eine neue öffentliche Adresse), wird der Test bewusst angepasst
   und der Grund dokumentiert.

---

## Golden-Dateien

`backend/eeg_api/tests/golden/export_columns.json` hält die Spaltennamen aller exportierten Dateien und
Import-Vorlagen fest (Export breit/lang, Geräte, Dateien, Biosignale, Marker, Import-Vorlagen, Auswertung,
Trigger-Analyse, Audit-Log, Präsentationsprotokoll). Wurde eine Spalte **absichtlich** geändert:

1. Alle, die mit den Daten arbeiten, informieren (Skripte, Excel-Vorlagen anpassen).
2. `test.bat golden` ausführen (fragt nach) – die Datei wird mit den neuen Namen überschrieben.
3. Die Änderung in der Dokumentation nennen; mit git ist sie in der Golden-Datei genau sichtbar.

---

## Tests ergänzen (für Entwickler)

* **Jeder gefundene Fehler bekommt einen Test**, der ohne die Korrektur rot wäre.
* **Neue Adresse im Backend:** wird von Anmeldungs- und Rollenprüfungen automatisch erfasst. Bereich in
  `BASENAME_AREAS` oder `permission_area` setzen, sonst meldet das Sicherheitsnetz die Adresse. Öffentliche Adressen
  nur nach Absprache (`PUBLIC_VIEWS` + Begründung in [datenschutz.md](datenschutz.md)).
* **Neue Funktion:** Funktionstests in `backend/eeg_api/tests/test_iterationNN.py` bzw.
  `frontend/tests/unit/iterationNN.test.js`; Hilfen: `fixtures.py` (Studie, Medienordner), `test_auth.make_user`,
  `api_routes.py`, `frontend/tests/unit/safety/support.js`.
* **Neue Seite:** Texte in beiden Sprachen, Menüeintrag mit Rechte-Bereich; Touren über `data-tour`. Die Klicktests
  öffnen jede neue Seite von selbst. Ihre Adresse darf nicht mit `api/`, `media/`, `static/` oder `django-admin/`
  beginnen (prüft das Sicherheitsnetz). Braucht die Seite eine Nummer aus der Adresse (`?sessionId=7`), mit
  `queryId()` aus `src/utils/routeQuery.js` lesen und ohne Nummer einen Hinweis zeigen statt den Server zu fragen.
* **Neuer Filter im Backend** (`?subject=…`): Nummern mit `id_param` / `filter_by_ids` aus `eeg_api/query_params.py`
  lesen – der Rauchtest ruft jeden Filter von selbst mit Unsinn auf.
* **Neue Exportspalte:** `test.bat golden` (siehe oben).
* **Neue Art von Fehler, die durchgerutscht ist:** zusätzlich eine Probe in `tools/sabotage.py`, damit der
  Selbsttest künftig zeigt, dass sie gefunden wird.
* Die Sicherheitstests des Frontends lesen Dateien über `EEG_CHECK_ROOT` – so kann der Selbsttest sie auf eine
  sabotierte Kopie richten. Neue Sicherheitstests deshalb über `support.js` lesen, nicht über Importe der App.

---

## Abdeckungskarte

| Bereich | Backend | Frontend | Klicktests / Sonstiges |
|---|---|---|---|
| Anmeldung, Konten, Passwort | test_auth, test_iteration6, test_iteration9 | permissions | roles.spec, Sicherheitsnetz (Anmeldung) |
| Rollen und Rechte, Studienrollen | test_auth, test_iteration6, test_iteration14 | permissions, safety/navigation | roles.spec, Sicherheitsnetz (alle Adressen, Standardrollen) |
| Probandenkonten, Probandenmodus | test_auth, test_iteration6, test_iteration14 | – | Sicherheitsnetz (Probandenkonto, Kiosk) |
| Studien, Phasen, Gruppen, Zuordnung | test_phases, test_assignments, test_sessions | assignments, random | Rauchtest, tours.spec |
| Sitzungen, Runner, Snapshots | test_sessions, test_presentation, test_question_types | presentation, iteration9 | tours.spec, Rauchtest |
| Textbausteine und Editor (Quill 2, alte Listen) | – | iteration17, safety/editor | editor.spec, Selbsttest |
| Kopien (Baustein, Seite, Seitengruppe, Studie) | test_iteration18 | iteration18 | safeguards.spec, Selbsttest |
| Schnellsuche | – | iteration18 | safeguards.spec |
| Ungespeicherte Eingaben (Dialoge, Runner) | – | iteration18, safety/unsaved-input | safeguards.spec, Selbsttest |
| Fehlermeldungen, Fehler im Browser | test_iteration18 | iteration18 | – |
| Geschwindigkeit bei vielen Sitzungen (Abfragen-Budget) | test_iteration18 | – | Selbsttest |
| Wegweiser der Startseite | test_iteration20 | iteration20 | wegweiser.spec, Selbsttest |
| Hilfe zu dieser Seite (F1), Verweise ins und im Handbuch | – | iteration20, safety/help-topics | wegweiser.spec, Selbsttest |
| Einrichten, Starten, Testseite (Ein-Klick-Werkzeuge) | – (tools/werkzeugtests/ bei den Projektprüfungen) | – | testseite.spec, Startprobe, Selbsttest |
| Eigenes Fenster (Startseite, Schließen beendet alles) | – (tools/werkzeugtests/test_fenster.py) | – | Startprobe (Fensterprobe), Selbsttest |
| Fragebögen, Metadaten, Pflichtformulare | test_metadata, test_question_types, test_iteration14 | metadataValues, iteration14 | metadata.spec |
| Stimuli, Trigger, Trigger-Analyse | test_stimuli, test_triggers, test_trigger_analysis | presentation, triggerAnalysis | pages.spec |
| Geräte, Aufnahmen, Papierkorb, Löschen | test_devices, test_recordings, test_deletion | – | Rauchtest |
| Biosignale, LSL, XDF, Bandleistung | test_biosignals, test_iteration8, test_iteration10, test_iteration13 | biosignal, lsl, iteration10, iteration13 | Engine-Tests |
| Export, BIDS, Import | test_export, test_iteration10, test_iteration11, test_iteration14 | iteration11 | workflow.spec, Golden-Datei |
| Auswertung | test_iteration11, test_iteration13 | iteration11, iteration13 | workflow.spec |
| Add-ons | test_iteration12, test_iteration13 | iteration12, iteration13 | – |
| E-Mails, Zugangsblatt | test_iteration7 | qrcode | Sicherheitsnetz (Vorlagen) |
| Datenschutz (Namen, Aufbewahrung, Protokoll) | test_iteration6, test_iteration9 | – | Rauchtest (Namen), workflow.spec (Export) |
| Sicherung, Wiederherstellung, Speicherplatz | test_iteration9, test_iteration14, test_iteration15, test_iteration28 (in der App, bestellte Wiederherstellung) | iteration14, iteration15, iteration28, rendered | Sicherheitsnetz (Rundweg), Selbsttest |
| Content-Security-Policy, hochgeladene Dateien | test_iteration28 | – | pages.spec (jede Seite ohne Meldung in der Konsole), Selbsttest |
| Reiter (Studie, Geräte-Metadaten) | – | iteration28, rendered, safety/accessibility | erststart.spec, Selbsttest |
| Passwortregeln, Benutzernamen, persönliche Einstellungen | test_iteration29, test_safety_net | iteration29, toast | notizen.spec, Selbsttest |
| Rundgänge: ein Lernpfad, nächster Rundgang, *Diese Seite erklären*, Mitmach-Rundgänge, Lernpfad aufräumen | test_iteration29 (Zustand, Aufräumen) | iteration14, iteration29, iteration33, iteration34 | tours.spec, notizen.spec, einsteiger.spec, Selbsttest |
| Vorlagen | test_iteration29 | – | notizen.spec, pages.spec |
| LabRecorder starten | – | iteration29 (Vorprüfung) | Engine test_iteration29, Selbsttest |
| Komplett-Setup im Projektordner, LabRecorder im Setup | – | – | Werkzeugtests (`CompleteInstallerTests`), Selbsttest |
| Labornetz-Server | test_iteration14 | iteration14 (Engine-Adresse) | Sicherheitsnetz (Debug aus, Adressen der Seiten) |
| Berichte (Einzel, Gesamt, Phase) | test_sessions, Rauchtest (Unsinn in der Adresse) | iteration16 | workflow.spec, pages.spec |
| Texte, Sprachen | – | safety/i18n, rendered (Englisch) | pages.spec (DE/EN), Projektprüfungen |
| Zahlen in dieser Datei | – | – | Projektprüfungen (`tools/testzahlen.py`) |
| Touren | test_iteration14 | iteration14, safety/navigation | tours.spec |
| Batch-Dateien, Anleitungen, requirements | – | – | Projektprüfungen, Paketprüfung |
| Rechte pro Reiter, nur eigene Einträge, Verwaltung in eigenen Bereichen, Ende von Rollen | test_iteration68, test_safety_net (Standardrollen) | iteration68, safety/navigation | Selbsttest |
| Ein Desktop-Symbol mit dem Logo der App, Werkzeuge in zwei Sprachen, Testseite als eigenes Fenster | test_iteration68 (Testzentrum) | iteration68 | Werkzeugtests (`test_einrichten`, `test_ohne_konsole`, `test_sprache`), Selbsttest |
| Vorschau, Seite eines Termins, Reiter *Aufbau* einer Studie, Vorprüfung zeigt nur Offenes | test_preview | – | Klicktests (`aufbau.spec.js`) |
| Hilfe und Menü aufgeräumt: Hilfe-Menü mit drei Einträgen, ein Lernpfad, keine Liste der Funktionen, Startseite nur mit Wegweiser, Kategorien als ein Menüpunkt, ID-Spalte als Einstellung | test_iteration29 (Zustand der Rundgänge, Einstellungen) | iteration14, iteration20, iteration29, iteration33–35, iteration65 | tours.spec, notizen.spec, wegweiser.spec, Selbsttest |
| Einheitlicher Seitenkopf, ein Datumsformat, breite Listen, Datei-Feld in der App-Sprache, Biosignal-Arten in der Sprache des Kontos | – | safety/appearance | Klicktests (`einheitlich.spec.js`) |
| Knopf und Dialog nennen den Eintrag, Ersteller-Spalte nur bei mehreren Erstellern, mitgelieferte Beschreibungen in der Sprache der App, Menü im schmalen Fenster zu | – | safety/lists | Klicktests (`einheitlich.spec.js`) |
| Setup, das herunterlädt, Entwickler-Setup, Release | – | – | Werkzeugtests (`ReleaseTests`) |
| Präsentation und Geräte als Regiepult, Probandenfenster, Pulsbild | – | iteration72 | Klicktests (`regie.spec.js`, `aufnahme.spec.js`) |
| Seite *Sitzungen*, ruhige Sitzungsansicht, Ja/Nein und Rangfolge ohne Vorauswahl, Datumsfeld, Vorschaubilder | test_iteration74 | iteration74 | Klicktests (`sitzungen.spec.js`) |
| Kurze Wege: Studie, Termin und Fragebogen auf je einer Seite, alles wird sofort gespeichert, Listen mit Suche, Sortierung und Gedächtnis, Probanden als Reihe, Baustein *Präsentation*, Ende einer Sitzung, Lösch-Vorschau mit Verweisen, Menü in Reitern | test_iteration75 | iteration75 | Klicktests (`aufbau.spec.js`, `erststart.spec.js`, `iteration30.spec.js`, `metadata.spec.js`) |
| Keine Kommentare im Code, Lizenz und Quellcode-Link | – | iteration68 | – |

Siehe auch: [DEVELOPER.md](DEVELOPER.md) (Einrichtung, Abschnitt Tests) · [HANDBUCH.md](HANDBUCH.md) (Bedienung) ·
[datenschutz.md](datenschutz.md).
