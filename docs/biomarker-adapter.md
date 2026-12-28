# Ein neues Gerät anbinden

Diese Anleitung gilt für jedes Gerät, das Werte über die Zeit liefert: Hautleitwert, Atmung, Eye-Tracking, Pulsoximeter,
fNIRS, Bewegung und andere. Am Ende erscheint das Gerät auf der Seite **Geräte & Aufnahme**, zeigt seine Werte live und
landet mit EEG und Markern **in derselben Datei**, mit gemeinsamer Zeit.

Schon eingebaut sind das g.tec Unicorn, Smartwatches und Brustgurte. Für sie brauchen Sie diese Anleitung nicht.

**Ihr Gerät sendet schon über LSL?** Dann brauchen Sie sie auch nicht. Öffnen Sie *Geräte & Aufnahme*, dort das Fenster
*Geräte*. Unter *Sichtbare Streams* zeigt **Live ansehen** das Signal, und LabRecorder nimmt es ohne weitere Schritte auf.

## 0. Brauchen Sie LSL überhaupt?

* **Ohne LSL (einfach).** Der Unicorn Recorder nimmt das EEG auf, und die *Präsentation* schickt die Marker direkt dorthin.
  Jedes langsame Signal (Puls, Hautleitwert, Atmung, Temperatur) nehmen Sie auf der Seite **Geräte & Aufnahme** auf. Jeder
  Wert bekommt dort die Uhrzeit des Laptops. Auch die Marker richten sich nach dieser Uhr, deshalb zeigt der Bericht beides
  auf einer Zeitachse. Die Genauigkeit ist so gut wie die Übertragung, bei Bluetooth also einige zehn Millisekunden.
* **Mit LSL (alles in einer Datei).** Das ist nötig, wenn zwei Geräte auf Millisekunden zusammenpassen müssen oder wenn ein
  schnelles Signal mit dem EEG in eine XDF-Datei soll. Darum geht es ab Abschnitt 1.

**Ein Signal ohne LSL senden.** Dafür müssen Sie am Programm nichts ändern. Das Gerät, ein Handy oder ein kleines Programm
öffnet `ws://<Laptop>:8001/ws/heartrate` und schickt für jeden Wert eine Zeile JSON:

```json
{"kind": "EDA", "value": 3.21, "timestamp": 1765000000.25}
```

* `kind` ist das Kürzel einer Signalart aus *Verwaltung → Laborlisten → Biosignalarten*. Dort stehen Name und Einheit. Fehlt
  die Art, zeigt die Seite das Kürzel und sagt, was Sie anlegen müssen. Ohne `kind` oder mit `{"bpm": 72}` ist es der Puls.
* `timestamp` ist freiwillig. Es ist die Zeit auf der Uhr des Geräts und wird mitgespeichert.
* Senden Sie nur mit einem Gerät je Signalart. Bei zweien warnt die Seite, trennen lassen sich die Werte später nicht.

Beispiel in Python (`pip install websockets`):

```python
import asyncio, json, time, websockets

async def main():
    async with websockets.connect("ws://localhost:8001/ws/heartrate") as hub:
        while True:
            await hub.send(json.dumps({"kind": "EDA", "value": lies_sensor(), "timestamp": time.time()}))
            await asyncio.sleep(0.25)

asyncio.run(main())
```

Das Signal erscheint dann auf der Seite. Aufgezeichnet wird immer das Signal, das Sie dort gewählt haben. Die Quelle *Smartwatch*
darf daneben laufen. In ihren eigenen Stream nimmt sie nur Werte auf, deren `kind` zu ihrem *LSL-Typ* passt.

**Warum nicht als Add-on?** Add-ons laufen abgeschottet und bekommen mit Absicht keinen Zugriff auf Bluetooth, USB oder das
Netzwerk. Der Zugriff ginge nur in manchen Browsern, bräuchte jedes Mal eine Freigabe und würde die Abschottung aufheben. Sendet
ein Gerät nicht von selbst, schreiben Sie ein kleines Programm wie oben oder eine Quelle für die Engine (Fall C).

## 1. Welcher Fall liegt vor?

| Fall | Beispiel | Was zu tun ist |
|---|---|---|
| **A: Das Gerät hat eine eigene LSL-App** | Unicorn LSL, viele Eye-Tracker, OpenBCI GUI, Muse (BlueMuse) | Nichts. LabRecorder und **Live ansehen** sehen den Stream sofort. Nur wenn er seine Kanäle nicht benennt, lohnen sich ein paar Zeilen (Abschnitt 3). |
| **B: Das Gerät oder seine App sendet über das Netzwerk** | App auf Smartwatch oder Handy | Die App schickt JSON an `ws://<Laptop>:8001/ws/biomarker` (Abschnitt 5). An der Engine müssen Sie nichts ändern. |
| **C: Die Engine liest das Gerät selbst** | Sensor am COM-Port, Bluetooth, SDK des Herstellers | Kopieren Sie `engine/sources/_template.py` und füllen Sie es aus (Abschnitt 4). Ein fertiges Beispiel ist `ble_heartrate.py`. |

Nehmen Sie im Zweifel A vor B und B vor C. Die LSL-App des Herstellers ist fast immer genauer als eine eigene Lösung.

## 2. Drei Begriffe

* **Stream:** eine Datenquelle mit Name, Typ (`EEG`, `HeartRate`, `EDA`, `Markers` …), Kanälen und Rate in Hz. Die Rate `0`
  heißt unregelmäßig, z. B. ein Wert pro Herzschlag.
* **Zeitstempel:** Jeder Wert trägt die LSL-Zeit (`lsl_support.local_clock()`) des Augenblicks, in dem er *gemessen*
  wurde, nicht die Zeit seiner Ankunft. Hat das Gerät eine eigene Uhr, rechnen Sie deren Zeit in die LSL-Zeit um. So
  macht es die Smartwatch-Brücke.
* **source_id:** die feste Kennung des Streams. Bleibt sie gleich, verbindet sich LabRecorder nach einem Neustart der Quelle
  von selbst wieder.

## 3. Fall A: Kanalnamen für ein Gerät mit eigener LSL-App

Nennt der Stream seine Kanäle nicht, zeigt die Live-Ansicht `ch1`, `ch2` und so weiter. Eine Datei wie
`engine/sources/mein_eyetracker.py` ergänzt die Namen:

```python
from .lsl_inlet import LslInletSource


class MeinEyetrackerSource(LslInletSource):
    kind = "mein_eyetracker"
    label = "Eye-Tracker (über seine LSL-App)"
    modality = "EYE"

    @classmethod
    def match(cls, stream):
        return stream.get("type") == "Gaze"

    @classmethod
    def default_labels(cls, count):
        return ["x", "y", "pupille"] if count == 3 else super().default_labels(count)
```

`match` sagt, für welche Streams die Namen gelten. Starten Sie danach die Engine neu. Ein vollständiges Beispiel ist
`unicorn.py`.

## 4. Fall C: eine eigene Quelle

1. Kopieren Sie `engine/sources/_template.py`, z. B. nach `engine/sources/eda_sensor.py`. Dateien mit `_` am Anfang übergeht
   die Engine.
2. Füllen Sie die Vorlage aus:
   * `kind` (eindeutig und klein geschrieben), `label`, `modality` (Kürzel aus *Verwaltung → Laborlisten → Biosignalarten*) und
     `description`
   * `config_fields`: Einstellungen, die vor dem Start abgefragt werden. Möglich sind `text`, `number`, `select`, `stream` und
     `device`, also eine Auswahl aus den Geräten, die `discover()` oder `discover_async()` findet
     (`{uid, name, rssi, suggested}`)
   * `requirement_error()`: ein Text, wenn auf diesem Rechner etwas fehlt, z. B. ein Paket. Die Quelle steht dann als „nicht
     verfügbar“ mit diesem Hinweis in der App
   * `stream_spec()`: Name, LSL-Typ, Kanäle mit Einheit, Rate und `source_id`
   * `run(emit)`: Hier öffnen Sie das Gerät, lesen in einer Schleife und rufen `emit([[wert1, wert2]], [zeitstempel])` auf.
     Aufrufe, die blockieren, gehören in einen Thread: `await asyncio.to_thread(geraet.read)`. Fehler, die die
     Versuchsleitung beheben kann, melden Sie mit `raise SourceError("COM3 not found")`
   * Texte: Schreiben Sie sie englisch und tragen Sie die deutsche Fassung in `engine/german.py` ein. Ein Text ohne Eintrag
     erscheint in beiden Sprachen so, wie er dasteht.
   * `close()`: schließt die Verbindung
3. Starten Sie die Engine neu. Die Quelle steht dann unter **Geräte & Aufnahme** im Fenster *Geräte*. Lässt sich die Datei nicht
   laden, steht der Fehler dort, und die Engine läuft trotzdem weiter.
4. Schreiben Sie einen Test nach dem Vorbild von `engine/tests/test_live_and_sources.py` (Klasse `ManagerTests`). Führen Sie ihn
   im Ordner `engine` aus: `venv\Scripts\python.exe -m unittest discover -s tests -v`.

**Das übernimmt die Engine für Sie:** den LSL-Stream mit Kanalnamen und Einheiten, das Aussortieren von Werten mit falscher
Kanalzahl, das Messen der Rate, die Live-Ansicht, den Stand in der App und das Aufräumen beim Stoppen oder bei einem Fehler.

**Ein Beispiel** ist `engine/sources/ble_heartrate.py`. Es sucht Bluetooth-Geräte mit dem üblichen Herzfrequenzprofil, liest Puls
und Abstände der Schläge, schätzt den Zeitpunkt jedes Schlags und verbindet sich nach einem Abbruch selbst neu. Fehlt das Paket
`bleak`, nennt `requirement_error()` den Befehl zum Installieren.

## 5. Fall B: was eine App sendet

Die App verbindet sich mit `ws://<IP des Laptops>:8001/ws/biomarker`. Die Adresse steht auf der Seite *Geräte & Aufnahme* bei der
Quelle *Smartwatch*. Jede Nachricht ist ein JSON-Objekt:

```json
{"type": "hello", "device": "Galaxy Watch 6", "code": "482913"}
{"type": "sample", "value": 72, "ts": 1731650000123}
{"type": "sample", "values": [72, 0.98], "ts": 1731650000.123}
{"type": "samples", "items": [{"value": 71, "ts": 1731650000000}, {"value": 72, "ts": 1731650001000}]}
```

* **`ts`** ist die Messzeit auf dem Gerät in Millisekunden oder Sekunden seit 1970. Sie ist freiwillig, aber empfohlen. Die Engine
  nutzt sie nur zusammen mit dem Abgleich der Uhren, sonst gilt die Ankunftszeit.
* **Uhren abgleichen:** Die Engine schickt gleich nach dem Verbinden und dann alle 5 Sekunden `{"type": "ping", "t0": …}`. Antwortet die App sofort mit
  `{"type": "pong", "t0": <t0 zurück>, "t1": <Gerätezeit in ms beim Empfang>}`, rechnet die Engine die Zeiten des Geräts genau auf
  die LSL-Uhr um. Ohne diese Antwort gilt die Ankunftszeit. Stellt sich die Uhr des Geräts während der Messung um, gilt die neue
  Zeit ab dem nächsten Abgleich, also nach höchstens 5 Sekunden. Verbindet sich die App nach einer Unterbrechung neu und sendet
  `hello` mit demselben Gerätenamen, gilt der letzte Abgleich noch 10 Minuten. So behalten auch nachgereichte Werte ihre Zeit.
* **Nachgereichte Werte** dürfen bis zu 10 Minuten alt sein. Ältere zeichnet die Engine nicht auf, zählt sie auf der Seite als
  verworfen und antwortet mit `TOO_OLD`. Liegt `ts` mehr als einen Tag zurück oder in der Zukunft, ist es keine brauchbare Uhrzeit,
  und es gilt die Ankunftszeit. Senden Sie gespeicherte Werte erst, nachdem Ihre App den ersten `ping` beantwortet hat. Ohne
  Abgleich bekommen sie alle die Ankunftszeit.
* **Mehrere Werte** (`values`) brauchen dieselbe Zahl von Kanälen, die bei der Quelle eingestellt ist (Feld *Kanäle*). Sonst
  antwortet die Engine mit `{"type": "error", …}`.
* **Nur bei laufender Quelle:** In den LSL-Stream kommen Werte nur, während die Quelle *Smartwatch* gestartet ist.
* **Höchstens 1 MB je Nachricht:** Bei einer größeren Nachricht trennt die Engine die Verbindung, weil sie sonst die Marker
  aufhält. Teilen Sie gespeicherte Werte auf mehrere Nachrichten auf.
* **Webseiten:** Eine Seite aus dem Internet darf keine Werte senden, eine als Datei geöffnete Seite auch nicht. Eine eigene
  Webseite im Labornetz geht über ihre IP-Adresse, sonst tragen Sie ihre Adresse in `ENGINE_ALLOWED_ORIGINS` ein.
* **`/ws/heartrate`:** Auch Werte von dieser Adresse kommen in den Stream, solange die Quelle läuft. Nennt ein Wert seine Art
  (`kind`), muss sie zum *LSL-Typ* der Quelle passen: `HR` zu `HeartRate`, `EDA` zu `EDA`. Beim Typ `Other` zählt jede Art.
  Senden Sie jeden Wert nur an eine der beiden Adressen. Sonst zählt er doppelt, und die Seite warnt wie bei zwei Geräten.
* **Kopplungscode (freiwillig):** Starten Sie die Quelle mit *Kopplungscode verlangen: Ja*, zeigt die Seite einen sechsstelligen
  Code. Die App sendet ihn als `"code"` in der `hello`-Nachricht. Die Antwort
  `{"type": "welcome", …, "pairing_required": true, "paired": true}` bestätigt das. Ohne Kopplung verwirft die Engine die Werte und
  antwortet mit `PAIRING_REQUIRED`, ein falscher Code ergibt `WRONG_CODE`. Nach 5 falschen Codes von einer Adresse folgt
  `TOO_MANY_ATTEMPTS`, bis jemand auf der Seite *Neuer Code* klickt. Gekoppelte Geräte bleiben gekoppelt. Über `/ws/heartrate` ist
  keine Kopplung möglich, deshalb zeichnet die Engine dort bei verlangtem Code nichts auf.

## 6. Prüfen, ob alles stimmt

1. Unter *Geräte & Aufnahme → Sichtbare Streams* steht der neue Stream und ist nicht als „doppelt“ markiert.
2. Die Live-Ansicht zeigt glaubhafte Werte. Bei EEG mit fester Rate kommt die Signalqualität je Elektrode von selbst
   dazu. Kanäle wie `AccX`, `Battery` oder `Counter` werden dabei übergangen.
3. Machen Sie mit LabRecorder eine kurze Testaufnahme und importieren Sie die Datei. Im Bericht stehen Stream, Zahl der Werte und
   Dauer. Die tatsächliche Rate sollte nahe an der eingestellten liegen.
4. Prüfen Sie die Zeit: Senden Sie einen Marker, während am Gerät etwas Eindeutiges passiert, z. B. ein Klatschen. Vergleichen Sie
   beides in der XDF-Datei, z. B. mit `pyxdf` oder MNE-Python.

## 7. Grenzen

* Eine eigene Quelle läuft nur einmal. Für zwei gleiche Geräte legen Sie eine zweite Klasse mit anderem `kind` an. Fertige
  LSL-Streams können Sie beliebig viele zugleich live ansehen.
* Die Engine wertet nichts aus. Der Bericht zeigt unter *Inhalt ansehen* eine Übersicht und die Mittelwerte zwischen den Markern.
  Genaue Analysen machen Sie außerhalb, z. B. mit dem Analyseskript im Export, MNE-Python oder EEGLAB.
* Ohne Kopplungscode nimmt die Smartwatch-Brücke Werte von jedem Gerät im Netz an. Der Code schützt vor fremden Geräten,
  verschlüsselt aber nichts.
