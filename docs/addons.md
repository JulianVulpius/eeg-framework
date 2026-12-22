# Eigene Komponenten mit einer KI bauen (Add-ons)

Neben den eingebauten Komponenten (Text, Fragebogen, Medien, Dokument, Galerie, Upload, Geräte-Setup) kann das
Studienteam eigene Bausteine einsetzen: kleine Aufgaben wie einen Reaktionstest, einen Schieberegler, eine
Bildbewertung oder eine Ruhephase. Programmieren muss dafür niemand – eine KI schreibt den Code nach einer
Vorlage, die App prüft ihn, und ein Testlauf zeigt, ob alles funktioniert.

## Schritt für Schritt

1. **Events → Bausteine → Hinzufügen**, als Typ **Add-on** wählen.
2. Im Feld **„Was soll der Baustein tun?“** in normalen Worten beschreiben, was gebraucht wird (die
   Beispiele zum Anklicken zeigen, wie genau), zum Beispiel:
   > Ein Stroop-Test: 24 Durchgänge, das Wort ROT, GRÜN, BLAU oder GELB erscheint in einer zufälligen Farbe.
   > Die Person drückt R, G, B oder Y für die Farbe der Schrift. Speichere die mittlere Reaktionszeit für
   > passende und für nicht passende Durchgänge und die Zahl der Fehler. Marker 30 beim Wort, 31 beim Tastendruck.
3. **„KI-Vorlage kopieren“** klicken – die Beschreibung steht schon darin – und in eine KI einfügen: ChatGPT,
   Gemini, Copilot, die KI der Hochschule, ein lokales Modell (z. B. über Ollama oder LM Studio); auch kostenlose
   oder kleine Modelle reichen meist. (Geht das Kopieren nicht – im Labornetz ohne https –, erscheint der Text zum
   Markieren; oder **„Vorlage herunterladen“** und die Datei öffnen.) Die Vorlage folgt der Sprache der App. Wer
   das Feld leer lässt, bekommt die Vorlage mit einem Platzhalter in **Abschnitt 1** und ersetzt ihn in der KI.
4. Die Antwort der KI in das Feld **„Code des Add-ons“** einfügen (Text vor und nach dem Code entfernt die App
   selbst) oder die gespeicherte `.html`-Datei mit **„HTML-Datei laden“** öffnen.
5. Die App prüft sofort: grün = erkannt, rot = so nicht verwendbar, gelbe Hinweise = läuft, aber etwas fehlt oder
   ist gesperrt. Bei Problemen **„Probleme für die KI kopieren“** und der KI als nächste Nachricht geben – sie
   liefert dann eine korrigierte Datei.
6. **Einstellungen** wählen (z. B. Anzahl Durchgänge – welche es gibt, legt das Add-on selbst fest), bei Bedarf
   **Bilder oder Töne** aus der Mediathek zuordnen, **„Testlauf“** starten. Im Testlauf wird nichts gespeichert;
   unter dem Add-on stehen die gemeldeten Werte und das Protokoll (Marker, Zwischenstände, Fehler mit
   Zeilennummer). Fehler aus dem Testlauf lassen sich ebenfalls für die KI kopieren. Bei jedem Marker steht die
   gemessene Verzögerung vom Aufruf im Add-on bis zur App (meist unter 1 ms), mit „Marker wirklich senden (Engine)“ auch der
   Rundlauf zur Engine.
7. **Speichern** und den Baustein wie jeden anderen auf eine Seite setzen (Events → Seiten).

Beispiele zum Ausprobieren und als Vorbild für eigene Wünsche: **„Beispiel laden …“** (Reaktionstest mit
Markern, Schieberegler/VAS, Ruhephase mit Countdown, Bildbewertung mit Bildern aus der Mediathek). Die Dateien
liegen auch in `frontend/src/addons/examples/`.

## Was in der Sitzung passiert

* Das Add-on startet, wenn seine Seite im Runner erscheint, und läuft **abgeschottet**: kein Zugriff auf die App,
  ihre Anmeldung oder ihre Daten, kein Internet. Es kann nur Werte melden, Marker anfordern und „fertig“ sagen.
* **Ergebnisse** landen wie Fragebogen-Antworten im eigenen Formular „Add-on: <Name>“ – im Sitzungsbericht, im
  Export (Spalten `Add-on: <Name> - <Wert>`), im Import und in der Studienauswertung. Automatisch dazu kommen
  „Abgeschlossen um“ und „Dauer (s)“. Lange Listen (z. B. alle Einzeldurchgänge) zeigt der Bericht gekürzt, der
  Export vollständig.
* **Marker** gehen über die Engine an die Aufnahme-Software und den LSL-Marker-Stream – wie bei der
  Reizpräsentation. Sie stehen als Lauf „Add-on: <Name>“ im Bericht (mit CSV), zählen beim Marker-Abgleich der
  XDF-Datei und benennen die Abschnitte in der Biosignal-Auswertung. Die Leiste über dem Add-on zeigt, ob die
  Engine verbunden ist; ohne Verbindung werden Marker als „nicht gesendet“ protokolliert.
* **„Weiter“** geht standardmäßig erst, wenn das Add-on fertig gemeldet hat (abschaltbar). Beim erneuten Öffnen
  einer Sitzung zeigt ein fertiges Add-on „Schon abgeschlossen“ und kann noch einmal durchgeführt werden.
* **Vollbild** und **Neu starten** stehen über dem Add-on. Probanden, die zu Hause unter „Meine Daten“ ausfüllen,
  bekommen das Add-on ohne Marker.
* **Wächter** (Iteration 13): Das Add-on meldet sich jede Sekunde. Bleibt das 5 Sekunden aus, zeigt die App „reagiert
  nicht“ mit „Neu starten“ und vermerkt es im Marker-Protokoll. Grenze: In Chrome und Edge läuft das Add-on im
  selben Prozess wie die App – eine Endlosschleife friert dort die ganze Seite ein, und auch der Wächter steht still.
  Dann hilft nur Neuladen (die Sitzung lässt sich fortsetzen). Deshalb warnt schon die Prüfung vor typischen
  Endlosschleifen, und neue Add-ons gehören zuerst in den Testlauf.
* Jede Sitzung speichert den Code, mit dem sie lief: spätere Änderungen am Add-on ändern alte Sitzungen nicht.

## Für Neugierige: wie ein Add-on aufgebaut ist

Eine einzige HTML-Datei. Im `<head>` beschreibt ein JSON-Block, was das Add-on speichert, einstellen lässt und
sendet:

```html
<script type="application/json" id="eeg-addon">
{
  "name": "Reaktionstest",
  "description": "Ein Kreis erscheint, die Person drückt die Leertaste.",
  "outputs":  [{"key": "rt_mean_ms", "label": "Mittlere Reaktionszeit (ms)", "type": "number"}],
  "settings": [{"key": "trials", "label": "Anzahl Durchgänge", "type": "integer", "default": 10, "min": 1, "max": 100}],
  "triggers": [{"code": "1", "label": "Kreis erscheint"}],
  "height": 480
}
</script>
```

| Feld | Bedeutung |
|---|---|
| `outputs` | was gespeichert wird; `type`: `number`, `integer`, `text`, `boolean`, `json` (Liste/Objekt) |
| `settings` | was das Studienteam je Komponente einstellt; `type`: `integer`, `number`, `text`, `boolean`, `choice` (mit `options`) |
| `triggers` | Marker-Codes (1–20 Zeichen, ohne Leerzeichen) mit Beschriftung |
| `height` | Höhe im Runner in Pixeln (200–1600, Standard 480) |

Im Code stellt die App das Objekt `eeg` bereit:

| Aufruf | Wirkung |
|---|---|
| `eeg.settings.trials` | eingestellter Wert |
| `eeg.save({ key: wert })` | Zwischenstand speichern |
| `eeg.complete({ key: wert })` | Endergebnis speichern und „fertig“ melden (einmal) |
| `eeg.trigger('1', 'Kreis erscheint')` | Marker senden; liefert ein Promise mit `{ ok, sent }` |
| `eeg.media` | zugeordnete Bilder/Töne: `[{ name, type: 'image' \| 'audio', url }]` |
| `eeg.next()` | zur nächsten Seite (wenn erlaubt) |
| `eeg.log('Text')` | Zeile im Protokoll des Testlaufs |
| `eeg.mode` | `'run'` in der Sitzung, `'test'` im Testlauf |
| `eeg.language` | Sprache der App: `'de'` oder `'en'` |
| `eeg.session` | Nummer der Sitzung (im Testlauf 0) – z. B. um eine Reihenfolge von Sitzung zu Sitzung zu wechseln |

Gesperrt sind: Laden aus dem Internet (CDN-Bibliotheken, Schriften, Bilder), `fetch`/`XMLHttpRequest`/`WebSocket`,
`localStorage`/`sessionStorage`/Cookies, `alert`/`confirm`/`prompt`, Links auf andere Seiten. Größe höchstens
300 KB, Bilder/Töne zusammen höchstens 15 MB.

## Wenn es hakt

| Problem | Lösung |
|---|---|
| Rot: „Der Beschreibungs-Block fehlt“ | Die KI hat den JSON-Block vergessen: „Probleme für die KI kopieren“ und zurückgeben. |
| Rot: „kein gültiges JSON“ | Meist ein Komma nach dem letzten Eintrag oder einfache Anführungszeichen – zurück an die KI. |
| Gelb: „lädt etwas aus dem Internet“ | Die KI hat eine Bibliothek eingebunden (z. B. jQuery). Der KI sagen: ohne Bibliotheken, alles in der Datei. |
| Testlauf zeigt nichts / Fehler „eeg is not defined“ | Die Datei hat `eeg` selbst angelegt oder ist kaputt – Fehler aus dem Testlauf kopieren und an die KI geben. |
| Tasten reagieren nicht | Einmal in das Add-on klicken (es braucht den Fokus); im Vollbild klappt es sofort. |
| Gelb: „while(true) oder for(;;)“ / „wartet in einer Schleife“ | Die KI hat eine Schleife gebaut, die die Seite blockieren kann. Hinweis für die KI kopieren: „Bitte ohne Endlosschleife und zum Warten setTimeout verwenden.“ |
| Seite friert ein | Fast immer eine Endlosschleife im Add-on. Tab schließen oder neu laden; Fehler beschreiben und die KI um eine Version ohne solche Schleife bitten. |
| Marker „nicht gesendet“ | Engine-Fenster läuft nicht (`start.bat`) – siehe DEVELOPER.md, Abschnitt 3. |
| Werte fehlen im Export | Der `key` in `eeg.save`/`eeg.complete` muss genau so in `outputs` stehen; der Testlauf markiert unbekannte Werte rot. |

## Datenschutz

Die KI-Vorlage enthält keine Daten der Studie – nur Regeln und Beispielcode. In die Beschreibung für die KI
gehören keine Namen oder andere personenbezogenen Angaben. Das Add-on selbst sieht keine Daten der App (auch keine
Probandenkennung) und kann nichts ins Internet senden; es bekommt nur die eingestellten Werte und die zugeordneten
Bilder/Töne.

## Add-ons für den Analyse-Baukasten

Auch der **Analyse-Baukasten** (*Auswerten → Analyse-Baukasten*) nimmt Add-ons: eine HTML-Datei, die nicht in
der Sitzung läuft, sondern rechnet. Es gibt drei Arten:

* **liest Dateien ein** (`"kind": "source"`): der erste Baustein einer Analyse – z. B. **„LabChart-Text einlesen“**
  für die Text-Exporte von LabChart Lightning aus dem EMG-Praktikum (*File → Export → Export Recording* als .txt).
  Es rechnet pro Datei, Abschnitt (LabChart-Block und/oder Kommentar) und Kanal Mittelwert, RMS, Maximum und
  Minimum. Mehrere Dateien auf einmal gehen auch.
* **Baustein** (`"kind": "step"`): bekommt die Tabelle des Bausteins darüber und gibt eine neue zurück – z. B.
  **„Prozent vom Maximum“** (% MVC, auf Wunsch je Proband oder je Datei).
* **liest Aufnahmen** (`"kind": "recording"`): bekommt die Messwerte jeder Aufnahme, eine nach der anderen – z. B.
  **„Reaktion auf Marker“**. Mehr dazu unten bei *Add-ons für Aufnahmen*.

So geht es:

1. Auf der Seite *Analyse-Baukasten* unten bei **Add-ons**: ein Beispiel mit einem Klick hinzufügen, oder
   **„KI-Vorlage kopieren“**, in eine KI einfügen, oben beschreiben, was gerechnet werden soll, und die Antwort als
   `.html`-Datei speichern → **„Add-on-Datei hochladen“**. Die App prüft die Datei sofort.
2. In einer Analyse: Datenquelle **„Datei mit einem Add-on einlesen“**, das Add-on wählen, **„Dateien wählen und
   einlesen“**. Die Tabelle, die das Add-on daraus macht, wird mit der Analyse gespeichert (höchstens 5000 Zeilen);
   die Datei selbst nicht. Ändern sich die Einstellungen, die Dateien noch einmal einlesen.
3. Add-on-Bausteine erscheinen bei **„+ Baustein hinzufügen“** unter den eingebauten Bausteinen.

Für Neugierige: Im `<head>` steht ein Block `<script type="application/json" id="eeg-analysis">` mit `name`,
`description`, `kind`, bei Dateien `accept` (z. B. `".txt"`) und `settings` – die Typen der Komponenten-Add-ons
plus `"column"` (die Person wählt eine Spalte; `"numbers": true` nur Zahlenspalten, `"optional": true` darf leer
bleiben). Der Code ruft einmal `eeg.analysis(function (input) { … })` auf; `input.table` ist die Tabelle darüber,
`input.files` die gewählten Dateien als Text, `input.settings` die Einstellungen. Zurück kommt
`{ columns: [{ key, label, type }], rows: [...], warnings: [...] }`; bei einem Problem `throw new Error("…")` – die
App zeigt den Satz an. Das Add-on läuft abgeschottet ohne Internet und sieht nur die Daten, die es bekommt. Die
Beispiele liegen in `frontend/src/addons/analysis/`.

**Ein eigenes Diagramm**: Ein Add-on darf neben der Tabelle die Daten für *ein* Diagramm zurückgeben –
`chart: { kind: "line" | "bar", title, x: [Beschriftungen], xLabel, yLabel, series: [{ label, values: [Zahlen] }] }`,
höchstens 2000 Punkte und 8 Reihen. Die App zeichnet es über der Tabelle; das Add-on selbst zeichnet nie und bleibt
abgeschottet. Passt das Diagramm nicht, erscheint ein Hinweis – die Tabelle bleibt. Das Beispiel „LabChart-Text
einlesen“ zeigt so die Messkurve der ersten Datei (Einstellung *Kurve zeigen*; verdichtet auf höchstens 1000 Punkte,
pro Zeitabschnitt der Wert mit dem größten Ausschlag). Ein Beispiel, das Sie schon hinzugefügt haben, bringt der
Knopf *… – neue Fassung* (mit dem Kreispfeil) bei den Add-ons auf den Stand.

### Der Assistent „Add-on mit KI erstellen“

Am einfachsten geht es mit dem Assistenten auf der Seite *Analyse-Baukasten* (bei den Add-ons): **beschreiben** →
**Auftrag für die KI kopieren** → **Antwort der KI einfügen** (kein Speichern als Datei nötig) → **ausprobieren und
speichern**. Meldet die App ein Problem, kopiert *Problem für die KI kopieren* einen Text, den Sie der KI
zurückgeben. In die KI gehören nur der Auftrag und höchstens ein paar unverfängliche Beispielzeilen – keine
Forschungsdaten, keine Namen. Die Rundgänge 20 und 21 üben das Hinzufügen und das Erstellen.

## Add-ons für Aufnahmen

Schritt für Schritt steht das in der kurzen Anleitung [Add-ons für Aufnahmen](anleitungen/aufnahmen-auswerten.de.md).
Hier stehen die Einzelheiten für alle, die in den Code schauen.

Im Block `eeg-analysis` steht `"kind": "recording"` und `"signal": "eeg"`, `"pulse"` oder `"any"`. Zu den Typen der
Einstellungen kommen `"marker"` (ein Marker, der in den Aufnahmen vorkommt) und `"channel"` (ein Kanal).

Die Funktion wird **einmal je Aufnahme** aufgerufen. `input.recording` enthält:

| Feld | Inhalt |
| --- | --- |
| `signal`, `type` | `"eeg"`, `"pulse"` oder `"other"`; der Typ des Datenstroms, z. B. `"EEG"` |
| `srate`, `unit`, `duration` | Abtastrate in Hz (0 = unregelmäßig, so beim Puls), Einheit (`"µV"` beim EEG), Dauer in Sekunden |
| `channels`, `data` | Namen der Kanäle und je Kanal ein `Float32Array` |
| `times` | `Float64Array`: Zeit jedes Messwerts in Sekunden seit Beginn der Aufnahme |
| `markers` | `[{ time, value, label }]`, nach der Zeit sortiert |
| `number` | laufende Nummer der Aufnahme (1, 2, 3 …) |
| `channel(name)`, `markersOf(name)`, `indexAt(sekunden)`, `between(kanal, von, bis)` | kleine Helfer |

Wer aufgenommen wurde, steht nicht darin. Proband, Gruppe, Termin, Sitzung und Datei schreibt die App danach vor jede
Zeile; heißt eine Spalte des Add-ons genauso, bekommt sie die Endung `_addon`.

Beim EEG kommen nur die Elektroden, nicht die Zusatzkanäle des Unicorn (Lage, Batterie, Zähler). Grenzen: 40 Millionen
Messwerte je Aufnahme (8 Kanäle bei 250 Hz: gut fünf Stunden), 500 Aufnahmen auf einmal, 20 000 Zeilen im Ergebnis.

**Mehr als eine Tabelle:** `tables: [{ name, columns, rows }]`, höchstens 8. **Bilder:** `pictures: [{ name, svg }]`
(auch `src` mit einer `data:image/…`-Adresse), höchstens 12 je Aufnahme.

### In Python

Der Code steht in `<script type="text/python">`, im Block dazu `"language": "python"` und `"libraries": [...]`
(`numpy`, `scipy`, `pandas`, `matplotlib`, `scikit-learn`, `statsmodels`, `pywavelets`, `mne`, `neurokit2`). Was der Code
importiert, ergänzt die App von selbst.

```python
def analyse(recording, settings):
    raw = recording.to_mne()
    raw.filter(0.5, 30)
    return {'rows': [{'kanal': name} for name in raw.ch_names]}
```

* `recording` hat dieselben Felder wie oben, die Helfer heißen `markers_of` und `index_at`. `recording.data` ist ein
  numpy-Array (Kanäle × Messwerte) in µV.
* `recording.to_mne()` gibt ein `mne.io.Raw` zurück: in Volt, mit Elektrodenpositionen (10-20) und den Markern als
  Annotations. Die Zeiten der Marker richten sich nach dem Messwert, auf den sie fallen; Lücken und eine leicht
  abweichende Abtastrate verschieben sie deshalb nicht.
* Zurück kommt ein DataFrame, eine Liste von Zeilen oder ein dict mit `columns`, `rows`, `tables`, `pictures`, `chart`,
  `warnings`. `pictures` nimmt Matplotlib-Figuren.
* Für Bausteine heißt die Funktion `analyse(table, settings)` (`table` = DataFrame), für Dateien `analyse(files, settings)`.

Das Python kommt von [Pyodide](https://pyodide.org) und läuft im Browser. Welche Dateien zum Paket gehören, steht mit
Adresse und Prüfsumme in `backend/eeg_api/resources/python_pack.json`; `tools/python_paket.py` schreibt diese Liste neu.
