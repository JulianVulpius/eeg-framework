# Add-ons: eigene Aufgaben und Auswertungen

Mit Add-ons ergänzen Sie das EEG Framework um eigene Teile. Ein Add-on ist eine einzige HTML-Datei. Eine
KI kann sie für Sie schreiben, programmieren müssen Sie nicht. Es gibt zwei Sorten:

| Sorte | Wo es läuft | Beispiele |
|---|---|---|
| **Aufgabe** | als Baustein auf einer Seite der Sitzung | Reaktionstest, Ruhe-EEG, Reize bewerten und ordnen |
| **Auswertung** | als Baustein im Analysebaukasten | LabChart-Datei einlesen, Prozent vom Maximum, Reaktion auf Marker |

Die kurzen Anleitungen reichen für den Alltag: [Add-ons mit KI erstellen](anleitungen/addons-mit-ki.de.md) und
[Add-ons für Aufnahmen](anleitungen/aufnahmen-auswerten.de.md). Diese Seite beschreibt alles genauer, auch für Leute, die in
den Code schauen.

## Eine Aufgabe für die Sitzung erstellen

Acht fertige Aufgaben bringt das Programm schon mit (*Vorbereiten → Termine → Bausteine → Aus Vorlage …*). Eine eigene
entsteht so:

1. Öffnen Sie *Vorbereiten → Termine → Bausteine*, klicken Sie auf **Neuer Baustein** und wählen Sie als Typ **Add-on**.
2. Beschreiben Sie bei **Was soll der Baustein tun?** in eigenen Worten, was Sie brauchen. Die Beispiele zum Anklicken
   zeigen, wie genau die Beschreibung sein sollte. Zum Beispiel:
   > Ein Stroop-Test: 24 Durchgänge, das Wort ROT, GRÜN, BLAU oder GELB erscheint in einer zufälligen Farbe. Die Person
   > drückt R, G, B oder Y für die Farbe der Schrift. Speichere die mittlere Reaktionszeit für passende und für nicht
   > passende Durchgänge und die Zahl der Fehler. Marker 30 beim Wort, 31 beim Tastendruck.
3. Klicken Sie auf **KI-Vorlage kopieren** und fügen Sie die Vorlage in eine KI ein. Ihre Beschreibung steht schon darin.
   Geeignet sind ChatGPT, Gemini, Copilot, Claude, die KI Ihrer Hochschule oder ein Modell auf dem eigenen Rechner. Auch
   kostenlose Modelle reichen meist. Im Labornetz lässt der Browser das Kopieren nicht zu. Dann erscheint der Text zum
   Markieren, oder Sie nehmen **Vorlage herunterladen**.
4. Fügen Sie die Antwort der KI bei **Code des Add-ons** ein. Text vor und nach dem Code entfernt die App selbst. Eine
   gespeicherte Datei öffnen Sie mit **HTML-Datei laden**.
5. Die App prüft sofort. Grün heißt: erkannt. Rot heißt: So lässt sich das Add-on nicht verwenden. Gelb heißt: Es läuft, aber
   etwas fehlt oder ist gesperrt. Klicken Sie bei Problemen auf **Probleme für die KI kopieren** und geben Sie den Text der KI.
   Sie liefert dann eine verbesserte Datei.
6. Stellen Sie das Add-on ein, z. B. die Zahl der Durchgänge. Was sich einstellen lässt, legt das Add-on selbst fest. Laden
   Sie bei Bedarf unter *Bilder und Töne für das Add-on* Dateien hoch.
7. Starten Sie den **Testlauf**. Dabei wird nichts gespeichert. Unter dem Add-on stehen die gemeldeten Werte und das
   Protokoll mit Markern, Zwischenständen und Fehlern. Auch Fehler aus dem Testlauf können Sie für die KI kopieren. Bei jedem
   Marker steht, wie lange er bis zur App gebraucht hat (meist unter 1 ms). Mit **Marker wirklich senden (Engine)** sehen Sie
   zusätzlich den Weg zur Engine und zurück.
8. Speichern Sie den Baustein und setzen Sie ihn wie jeden anderen auf eine Seite.

Zum Ausprobieren und als Vorbild gibt es **Beispiel laden …**: ein Reaktionstest mit Markern und alle fertigen Aufgaben.
Das Beispiel liegt in `frontend/src/addons/examples/`, die Aufgaben in `frontend/src/addons/tasks/`. Für einen Schieberegler
brauchen Sie kein Add-on: Jede Skalenfrage ab 12 Punkten erscheint als Regler, z. B. von 0 bis 100.

## Was in der Sitzung passiert

* **Start:** Das Add-on startet, wenn seine Seite in der Sitzung erscheint. Es läuft **abgeschottet**, also ohne Zugriff auf
  die App, ihre Anmeldung oder ihre Daten und ohne Internet. Es kann nur Werte melden, Marker anfordern und „fertig“ sagen.
* **Ergebnisse:** Sie werden wie Fragebogenantworten im eigenen Formular „Add-on: &lt;Name&gt;“ gespeichert. Sie finden sie im
  Bericht, im Export (Spalten `Add-on: <Name> - <Wert>`), im Import und in der Studienauswertung. „Abgeschlossen um“ und „Dauer
  (s)“ kommen von selbst dazu. Lange Listen kürzt der Bericht, der Export enthält sie vollständig.
* **Marker:** Sie gehen über die Engine an das Aufnahmeprogramm und an den LSL-Markerstream, genau wie bei der
  Präsentation. Im Bericht stehen sie als Lauf „Add-on: &lt;Name&gt;“ (auch als CSV). Sie zählen beim
  Markerabgleich der XDF-Datei mit und benennen die Abschnitte in der Auswertung der Biosignale. Über dem Add-on
  sehen Sie, ob die Engine verbunden ist. Ohne Verbindung stehen die Marker als „nicht gesendet“ im Protokoll.
* **Weiter:** Der Knopf lässt sich normalerweise erst anklicken, wenn das Add-on „fertig“ gemeldet hat. Diese Sperre
  können Sie abschalten. Öffnen Sie die Sitzung später noch einmal, zeigt ein fertiges Add-on „Schon abgeschlossen“. Sie
  können es trotzdem wiederholen.
* **Vollbild und Neu starten** stehen über dem Add-on. Probanden, die ihre Sitzung unter *Meine Daten* zu Hause ausfüllen,
  bekommen das Add-on ohne Marker.
* **Wächter:** Das Add-on meldet sich jede Sekunde. Bleibt das 5 Sekunden aus, zeigt die App „reagiert nicht“ mit *Neu
  starten* und vermerkt es im Markerprotokoll. Gegen eine Endlosschleife hilft das nicht, denn in Chrome und Edge friert sie die
  ganze Seite ein. Dann müssen Sie die Seite neu laden, die Sitzung geht danach weiter. Die Prüfung warnt vor typischen
  Endlosschleifen. Testen Sie neue Add-ons deshalb immer zuerst im Testlauf.
* **Alte Sitzungen bleiben gleich:** Jede Sitzung speichert den Code, mit dem sie lief. Spätere Änderungen am Add-on ändern
  sie nicht.

## So ist eine Aufgabe aufgebaut

Im `<head>` beschreibt ein JSON-Block, was das Add-on speichert, einstellen lässt und sendet:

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
| `outputs` | was gespeichert wird. `type` ist `number`, `integer`, `text`, `boolean` oder `json` (Liste oder Objekt) |
| `settings` | was das Studienteam einstellt. `type` ist `integer`, `number`, `text`, `boolean` oder `choice` (mit `options`) |
| `triggers` | die Marker: ein Code mit 1 bis 20 Zeichen ohne Leerzeichen und eine Beschriftung |
| `height` | Höhe in der Sitzung in Pixeln (200 bis 1600, normalerweise 480) |

Im Code stellt die App das Objekt `eeg` bereit:

| Aufruf | Wirkung |
|---|---|
| `eeg.settings.trials` | liefert den eingestellten Wert |
| `eeg.save({ key: wert })` | speichert einen Zwischenstand |
| `eeg.complete({ key: wert })` | speichert das Endergebnis und meldet „fertig“ (einmal aufrufen) |
| `eeg.trigger('1', 'Kreis erscheint')` | sendet einen Marker und liefert ein Promise mit `{ ok, sent }` |
| `eeg.media` | liefert die zugeordneten Bilder und Töne: `[{ name, type: 'image' \| 'audio', url }]` |
| `eeg.next()` | geht zur nächsten Seite, wenn es erlaubt ist |
| `eeg.log('Text')` | schreibt eine Zeile in das Protokoll des Testlaufs |
| `eeg.mode` | ist `'run'` in der Sitzung und `'test'` im Testlauf |
| `eeg.language` | Sprache der App: `'de'` oder `'en'` |
| `eeg.session` | laufende Nummer der Sitzung unter allen Sitzungen dieses Termins in der Gruppe (im Testlauf 0), z. B. um die Reihenfolge von Sitzung zu Sitzung zu wechseln |

**Gesperrt sind** das Laden aus dem Internet (Bibliotheken, Schriften, Bilder), `fetch`, `XMLHttpRequest`, `WebSocket`,
`localStorage`, `sessionStorage`, Cookies, `alert`, `confirm`, `prompt` und Links auf andere Seiten. Eine Datei darf höchstens
300 KB groß sein, Bilder und Töne zusammen höchstens 15 MB.

## Wenn es hakt

| Problem | Lösung |
|---|---|
| Rot: „Der Beschreibungsblock fehlt“ | Die KI hat den JSON-Block vergessen. Klicken Sie auf **Probleme für die KI kopieren** und geben Sie ihr den Text. |
| Rot: „kein gültiges JSON“ | Meist steht ein Komma nach dem letzten Eintrag, oder die Anführungszeichen sind einfach statt doppelt. Geben Sie das Problem der KI zurück. |
| Gelb: „lädt etwas aus dem Internet“ | Die KI hat eine Bibliothek eingebunden. Schreiben Sie ihr: „Bitte ohne Bibliotheken, alles in der einen Datei.“ |
| Der Testlauf zeigt nichts oder „eeg is not defined“ | Die Datei hat `eeg` selbst angelegt oder ist beschädigt. Kopieren Sie den Fehler aus dem Testlauf und geben Sie ihn der KI. |
| Tasten reagieren nicht | Klicken Sie einmal in das Add-on. Im Vollbild klappt es sofort. |
| Gelb: „while(true) oder for(;;)“ | Eine Schleife kann die Seite blockieren. Schreiben Sie der KI: „Bitte ohne Endlosschleife und zum Warten setTimeout verwenden.“ |
| Die Seite friert ein | Fast immer ist es eine Endlosschleife im Add-on. Laden Sie die Seite neu und bitten Sie die KI um eine Fassung ohne solche Schleife. |
| Marker „nicht gesendet“ | Die Engine läuft nicht. Schließen Sie das EEG Framework und starten Sie es neu. |
| Werte fehlen im Export | Der `key` in `eeg.save` und `eeg.complete` muss genau so in `outputs` stehen. Der Testlauf markiert unbekannte Werte rot. |

## Datenschutz

Die KI-Vorlage enthält nur Regeln und Beispielcode, keine Daten der Studie. Schreiben Sie auch in die Beschreibung keine Namen
oder andere personenbezogene Angaben. Das Add-on sieht keine Daten der App, auch keine Kennung, und kann nichts ins Internet
senden. Es bekommt nur seine Einstellungen und die zugeordneten Bilder und Töne.

## Add-ons für den Analysebaukasten

Im *Analysebaukasten* (*Auswerten → Analysebaukasten*) rechnen Add-ons, statt etwas zu zeigen. Es gibt drei Arten:

* **Liest Dateien ein** (`"kind": "source"`): Der erste Baustein einer Analyse. Ein Beispiel ist *LabChart-Text einlesen* für die
  Textexporte von LabChart Lightning aus dem EMG-Praktikum (dort *File → Export → Export Recording* als .txt). Es rechnet je
  Datei, Abschnitt und Kanal Mittelwert, RMS, Maximum und Minimum, auch für mehrere Dateien auf einmal.
* **Baustein** (`"kind": "step"`): Er bekommt die Tabelle des Bausteins darüber und gibt eine neue zurück. Ein Beispiel ist
  *Prozent vom Maximum* (% MVC, auf Wunsch je Proband oder je Datei).
* **Liest Aufnahmen** (`"kind": "recording"`): Er bekommt die Messwerte jeder Aufnahme, eine nach der anderen. Ein Beispiel ist
  *Reaktion auf Marker*. Mehr dazu steht unten.

So fügen Sie eins hinzu:

1. Gehen Sie auf der Seite *Analysebaukasten* nach unten zu **Add-ons**. Klicken Sie auf ein Beispiel, laden Sie eine Datei mit
   **Add-on-Datei hochladen** oder erstellen Sie ein eigenes mit **Add-on mit KI erstellen**. Der Assistent führt Sie durch vier
   Schritte: beschreiben, KI fragen, Antwort einfügen, ausprobieren und speichern.
2. Liest das Add-on Dateien ein, wählen Sie in der Analyse bei *Daten* die Art *Datei mit einem Add-on einlesen*, dann das
   Add-on und **Dateien wählen und einlesen**. Die Tabelle wird mit der Analyse gespeichert (höchstens 5000 Zeilen), die Datei
   selbst nicht. Ändern Sie die Einstellungen, lesen Sie die Dateien noch einmal ein.
3. Bausteine finden Sie bei **+ Baustein hinzufügen** unter den eingebauten.

**Aufbau:** Im `<head>` steht ein Block `<script type="application/json" id="eeg-analysis">` mit `name`, `description`, `kind`,
bei Dateien `accept` (z. B. `".txt"`) und `settings`. Für die Einstellungen gibt es dieselben Typen wie bei Aufgaben und dazu
`"column"`: Die Person wählt eine Spalte. `"numbers": true` erlaubt nur Spalten mit Zahlen, mit `"optional": true` darf das Feld
leer bleiben. Der Code ruft einmal `eeg.analysis(function (input) { … })` auf:

| Feld | Inhalt |
|---|---|
| `input.table` | die Tabelle des Bausteins darüber |
| `input.files` | die gewählten Dateien als Text |
| `input.settings` | die Einstellungen |

Zurück kommt `{ columns: [{ key, label, type }], rows: [...], warnings: [...] }`. Bei einem Problem schreibt der Code
`throw new Error("…")`, und die App zeigt den Satz an. Die Beispiele liegen in `frontend/src/addons/analysis/`.

**Diagramm:** Neben der Tabelle darf ein Add-on die Daten für *ein* Diagramm zurückgeben:
`chart: { kind: "line" | "bar", title, x: [Beschriftungen], xLabel, yLabel, series: [{ label, values: [Zahlen] }] }`, höchstens
2000 Punkte und 8 Reihen. Die App zeichnet es über der Tabelle, das Add-on zeichnet nie selbst. Passt das Diagramm nicht,
erscheint ein Hinweis, und die Tabelle bleibt.

**Neue Fassung:** Gibt es für ein Beispiel, das Sie schon hinzugefügt haben, eine neuere Fassung, erscheint bei den Add-ons
ein Hinweis. Ein Klick aktualisiert das Beispiel.

## Add-ons für Aufnahmen

Schritt für Schritt steht das in der Anleitung [Add-ons für Aufnahmen](anleitungen/aufnahmen-auswerten.de.md). Hier stehen
die Einzelheiten.

Im Block `eeg-analysis` steht `"kind": "recording"` und `"signal": "eeg"`, `"pulse"` oder `"any"`. Zu den Typen der
Einstellungen kommen `"marker"` (ein Marker, der in den Aufnahmen vorkommt) und `"channel"` (ein Kanal).

Die Funktion wird **einmal je Aufnahme** aufgerufen. `input.recording` enthält:

| Feld | Inhalt |
| --- | --- |
| `signal`, `type` | `"eeg"`, `"pulse"` oder `"other"` und der Typ des Datenstroms, z. B. `"EEG"` |
| `srate`, `unit`, `duration` | Abtastrate in Hz (0 = unregelmäßig, so beim Puls), Einheit (`"µV"` beim EEG), Dauer in Sekunden |
| `channels`, `data` | Namen der Kanäle und je Kanal ein `Float32Array` |
| `times` | `Float64Array`: Zeit jedes Messwerts in Sekunden seit Beginn der Aufnahme |
| `markers` | `[{ time, value, label }]`, nach der Zeit sortiert |
| `number` | laufende Nummer der Aufnahme (1, 2, 3 …) |
| `channel(name)`, `markersOf(name)`, `indexAt(sekunden)`, `between(kanal, von, bis)` | kleine Helfer |

Wer aufgenommen wurde, steht nicht darin. Proband, Gruppe, Termin, Sitzung und Datei schreibt die App danach vor jede
Zeile. Heißt eine Spalte des Add-ons genauso, bekommt sie die Endung `_addon`.

Beim EEG bekommt das Add-on nur die Elektroden, nicht die Zusatzkanäle des Unicorn (Lage, Batterie, Zähler). Grenzen: 40
Millionen Messwerte je Aufnahme (8 Kanäle bei 250 Hz: gut fünf Stunden), 500 Aufnahmen auf einmal, 20 000 Zeilen im
Ergebnis.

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
  Annotations. Die Zeiten der Marker richten sich nach dem Messwert, auf den sie fallen. Lücken und eine leicht
  abweichende Abtastrate verschieben sie deshalb nicht.
* Zurück kommt ein DataFrame, eine Liste von Zeilen oder ein dict mit `columns`, `rows`, `tables`, `pictures`, `chart`,
  `warnings`. `pictures` nimmt Matplotlib-Figuren.
* Für Bausteine heißt die Funktion `analyse(table, settings)` (`table` = DataFrame), für Dateien `analyse(files, settings)`.

Das Python kommt von [Pyodide](https://pyodide.org) und läuft im Browser. Welche Dateien zum Paket gehören, steht mit
Adresse und Prüfsumme in `backend/eeg_api/resources/python_pack.json`. `tools/python_paket.py` schreibt diese Liste neu.
