# So bindest du einen neuen Biomarker an

Stand: Iteration 10. Gilt für jedes Gerät, das Werte über die Zeit liefert (EDA, Atmung, Eye-Tracking,
Puls-Oximeter, fNIRS, Bewegung …). Ziel: Das Gerät erscheint auf der Seite **Geräte & Aufnahme**, lässt sich
dort starten, wird live angezeigt und landet über LabRecorder **in derselben XDF-Datei** wie EEG und Trigger –
mit gemeinsamer Zeitbasis.

## 0. Zuerst: braucht es LSL überhaupt?

Es gibt zwei Wege:

* **Einfach, ohne LSL.** Der Unicorn Recorder nimmt das EEG auf, die *Präsentation* schickt die Marker per UDP
  direkt dorthin. Jedes andere Signal, das langsam genug ist (Puls, Hautleitwert, Atmung, Temperatur), geht über
  die Seite **Geräte & Aufnahme**: Sie stempelt jeden Wert mit der Uhr des Laptops – derselben Uhr wie die
  Marker –, speichert ihn in der Sitzung und zeigt ihn im Bericht auf einer Zeitachse mit den Markern.
  Genauigkeit: so gut wie die Übertragung (bei Bluetooth einige zehn Millisekunden).
* **Alles in einer Datei, mit LSL** (der Rest dieses Dokuments): nötig, wenn zwei Geräte auf Millisekunden
  zusammenpassen müssen oder ein schnelles Signal mit dem EEG in eine XDF-Datei soll.

**Ein Signal ohne LSL anbinden – ohne Code in der App.** Das Gerät, ein Handy oder ein kleines Programm öffnet
`ws://<Laptop>:8001/ws/heartrate` und schickt je Wert eine Zeile JSON:

```json
{"kind": "EDA", "value": 3.21, "timestamp": 1765000000.25}
```

`kind` ist das Kürzel einer Signal-Art aus *Verwaltung → Labor-Listen → Biosignal-Arten* (dort stehen Name und Einheit; fehlt
sie, zeigt die Seite das Kürzel und sagt, was anzulegen ist). `timestamp` ist freiwillig (Uhr des Geräts, wird
mitgespeichert). Ohne `kind` oder mit `{"bpm": 72}` ist es der Puls – so senden die Uhr-Apps seit der ersten
Version. Beispiel in Python (`pip install websockets`):

```python
import asyncio, json, time, websockets

async def main():
    async with websockets.connect("ws://localhost:8001/ws/heartrate") as hub:
        while True:
            await hub.send(json.dumps({"kind": "EDA", "value": lies_sensor(), "timestamp": time.time()}))
            await asyncio.sleep(0.25)

asyncio.run(main())
```

Auf der Seite erscheint das Signal als weiterer Knopf; gewählt wird es angezeigt und – nach *Aufzeichnung starten*
– in die Sitzung geschrieben. Aufgezeichnet wird immer das gewählte Signal.

**Kein Geräte-Add-on.** Add-ons (Aufgaben in der Sitzung, Auswertungen) laufen abgeschottet und bekommen
absichtlich keinen Zugriff auf Bluetooth, USB oder das Netzwerk. Geräte über Add-ons anzubinden ist deshalb keine
Standardfunktion und nicht geplant: Der Zugriff ginge nur in manchen Browsern, bräuchte je Verbindung eine
Freigabe und würde die Abschottung öffnen. Wer ein Gerät anbinden will, das nicht von sich aus sendet, erweitert
den Code: ein kleines Programm wie oben (kein Eingriff in die App) oder eine Quelle in der Engine (Fall C unten).

## 1. Welcher Fall liegt vor?

| Fall | Beispiel | Was du tun musst |
|---|---|---|
| **A – Gerät hat eine eigene LSL-App** | Unicorn LSL, viele Eye-Tracker, OpenBCI GUI, Muse (BlueMuse) | Nichts für die Aufnahme: LabRecorder sieht den Stream sofort. Für die Live-Ansicht in der App: 10 Zeilen, siehe Abschnitt 3. |
| **B – Gerät/App sendet über das Netzwerk** | Smartwatch- oder Handy-App | Die App schickt JSON an `ws://<Laptop>:8001/ws/biomarker` (Protokoll unten). Kein Code in der Engine nötig. |
| **C – Die Engine liest das Gerät selbst** | Sensor am COM-Port, Bluetooth, Hersteller-SDK | `engine/sources/_template.py` kopieren und ausfüllen (Abschnitt 4). Fertiges Beispiel: `ble_heartrate.py` (Bluetooth-Herzfrequenzprofil). |

Faustregel: A vor B vor C. Eine vorhandene LSL-App des Herstellers ist fast immer genauer als Eigenbau.

## 2. Begriffe in 30 Sekunden

* **Stream**: eine Datenquelle mit Name, Typ (`EEG`, `HeartRate`, `EDA`, `Markers` …), Kanälen und Rate
  (Hz; `0` = unregelmäßig, z. B. ein Puls pro Herzschlag).
* **Zeitstempel**: jede Probe trägt die LSL-Zeit (`lsl_support.local_clock()`) des Augenblicks, in dem sie
  *gemessen* wurde – nicht, wann sie ankam. Wenn das Gerät eine eigene Uhr hat, rechne die Gerätezeit um
  (so macht es die Smartwatch-Brücke mit Ping/Pong).
* **source_id**: stabile Kennung des Streams. Bleibt sie gleich, verbindet sich LabRecorder nach einem
  Neustart der Quelle wieder von selbst.

## 3. Fall A: Gerät mit eigener LSL-App (Live-Ansicht)

Datei `engine/sources/mein_eyetracker.py`:

```python
from .lsl_inlet import LslInletSource


class MeinEyetrackerSource(LslInletSource):
    kind = "mein_eyetracker"
    label = "Eye-Tracker XY (über seine LSL-App)"
    modality = "EYE"
    description = "Liest den LSL-Stream der Hersteller-App für die Live-Ansicht."

    @classmethod
    def match(cls, stream):            # welche Streams vorgeschlagen werden
        return stream.get("type") == "Gaze"
```

Engine neu starten – fertig. `unicorn.py` ist ein vollständiges Beispiel (inkl. Kanalnamen, falls der
Stream keine mitliefert).

## 4. Fall C: eigene Quelle aus der Vorlage

1. `engine/sources/_template.py` kopieren, z. B. nach `engine/sources/eda_sensor.py`
   (Dateien mit `_` am Anfang werden ignoriert).
2. Ausfüllen:
   * `kind` (eindeutig, klein), `label`, `modality` (Kürzel wie in *Verwaltung → Labor-Listen → Biosignal-Arten*), `description`
   * `config_fields`: Einstellungen, die vor dem Start abgefragt werden (`text`, `number`, `select`, `stream`,
     `device` = Auswahl aus den Geräten, die `discover()` bzw. `discover_async()` findet: `{uid, name, rssi, suggested}`)
   * `requirement_error()`: Text, wenn auf diesem Rechner etwas fehlt (z. B. ein Paket) – die Quelle steht dann
     als „nicht verfügbar“ mit diesem Hinweis in der App, statt beim Start abzubrechen
   * `stream_spec()`: Name, LSL-Typ, Kanäle mit Einheit, Rate, `source_id`
   * `run(emit)`: Gerät öffnen, in einer Schleife lesen, `emit([[wert1, wert2]], [zeitstempel])` aufrufen.
     Blockierende Treiberaufrufe in einen Thread: `await asyncio.to_thread(geraet.read)`.
     Fehler, die die Versuchsleitung beheben kann: `raise SourceError("COM3 nicht gefunden")`.
   * `close()`: Verbindung schließen.
3. Engine neu starten. Die Quelle erscheint unter **Geräte & Aufnahme** im Fenster *Geräte*. Lässt sich die Datei
   nicht laden (z. B. Treiber fehlt), steht der Fehler dort – die Engine läuft trotzdem weiter.
4. Test schreiben (Vorbild: `engine/tests/test_live_and_sources.py`, Klasse `ManagerTests`) und ausführen:
   `venv\Scripts\python -m unittest discover -s tests -v` im Ordner `engine`.

Beispiel Bluetooth (`engine/sources/ble_heartrate.py`, Iteration 10): sucht Geräte mit dem Standard-Herzfrequenzprofil
(`discover_async`, läuft auf der Event-Schleife der Engine), verbindet sich, liest Herzfrequenz und RR-Intervalle
(Merkmal 0x2A37), gibt jedem Herzschlag den geschätzten Zeitpunkt und verbindet sich nach einem Abbruch selbst neu.
Das Paket `bleak` ist optional; ohne es meldet `requirement_error()` den Installationsbefehl.

Was die Engine dir abnimmt: LSL-Outlet anlegen (mit Kanalnamen und Einheiten), Proben mit falscher
Kanalzahl verwerfen und zählen, Rate messen, Live-Ansicht (reduziert), Status in der App, Aufräumen beim
Stoppen oder bei einem Fehler.

## 5. Fall B: Protokoll für Uhr-/Handy-Apps

Verbindung: `ws://<IP des Aufnahme-Laptops>:8001/ws/biomarker` (die Adresse steht auf der Seite
*Geräte & Aufnahme* bei der Quelle *Smartwatch*). Ein JSON-Objekt pro Nachricht:

```json
{"type": "hello", "device": "Galaxy Watch 6", "code": "482913"}
{"type": "sample", "value": 72, "ts": 1731650000123}
{"type": "sample", "values": [72, 0.98], "ts": 1731650000.123}
{"type": "samples", "items": [{"value": 71, "ts": 1731650000000}, {"value": 72, "ts": 1731650001000}]}
```

* `ts` = Messzeit auf dem Gerät, Epoch in Millisekunden oder Sekunden (optional, aber empfohlen).
* Die Engine schickt alle 5 s `{"type": "ping", "t0": …}`. Antwortet die App sofort mit
  `{"type": "pong", "t0": <t0 zurück>, "t1": <Gerätezeit in ms beim Empfang>}`, rechnet die Engine die
  Gerätezeiten exakt auf die LSL-Uhr um (Versatz und Laufzeit, die schnellste Messung zählt). Ohne Pong gilt
  die Ankunftszeit.
* Mehrere Werte pro Probe (`values`) brauchen dieselbe Kanalzahl, die beim Start der Quelle eingestellt ist
  (Feld *Kanäle*), sonst antwortet die Engine mit `{"type": "error", …}`.
* Alte Apps, die `{"bpm": 72}` an `/ws/heartrate` senden, funktionieren weiter und werden ebenfalls
  aufgezeichnet, solange die Smartwatch-Quelle läuft.
* Werte werden nur aufgezeichnet, während die Quelle *Smartwatch* gestartet ist.
* **Kopplungscode (optional, Iteration 9):** wird die Quelle mit *Kopplungscode verlangen: Ja* gestartet,
  zeigt die Seite einen 6-stelligen Code. Die App sendet ihn als `"code"` in der `hello`-Nachricht (auch
  später noch möglich). Die Antwort `{"type": "welcome", …, "pairing_required": true, "paired": true}`
  bestätigt die Kopplung. Ohne Kopplung antwortet die Engine auf Werte mit
  `{"type": "error", "code": "PAIRING_REQUIRED", …}` und verwirft sie; ein falscher Code ergibt `WRONG_CODE`,
  nach 5 falschen Codes von einer Adresse `TOO_MANY_ATTEMPTS`, bis auf der Seite *Neuer Code* gedrückt wird.
  Bereits gekoppelte Geräte bleiben bei einem neuen Code gekoppelt. Das alte `/ws/heartrate` kann sich nicht
  koppeln und wird bei verlangtem Code nicht aufgezeichnet.

## 6. Prüfen, ob alles stimmt

1. *Geräte & Aufnahme → Sichtbare Streams*: der neue Stream ist da, nicht als „doppelt“ markiert.
2. Live-Ansicht zeigt plausible Werte. EEG-Streams (Modalität `EEG`, feste Rate) bekommen automatisch die
   Signalqualität je Elektrode; Kanäle wie `AccX`, `Battery`, `Counter` werden dabei übersprungen.
3. Kurze Testaufnahme mit LabRecorder, Datei importieren: im Bericht stehen Stream, Zahl der Proben und
   Dauer; die effektive Rate sollte nahe der eingestellten liegen.
4. Zeitbasis prüfen: einen Trigger senden, während am Gerät etwas Eindeutiges passiert (Klatschen,
   Tastendruck), und in der XDF-Datei vergleichen (z. B. mit `pyxdf` oder MNE-Python).

## 7. Grenzen

* Eine Quelle läuft pro Engine einmal (eine Uhr, ein Unicorn-Stream). Für zwei gleiche Geräte eine zweite
  Klasse mit anderem `kind` anlegen.
* Die Engine wertet die Proben nicht aus. Im Sitzungsbericht zeigt *Inhalt ansehen* eine Übersicht der Werte
  und die Mittelwerte zwischen den Markern; genaue Analysen außerhalb (Analyse-Skript im ZIP-Export, pyxdf,
  MNE-Python, EEGLAB).
* Ohne *Kopplungscode verlangen* nimmt die Smartwatch-Brücke während sie läuft Werte von jedem Gerät im Netz an.
  Der Code schützt vor versehentlichen oder fremden Geräten, ist aber keine Verschlüsselung (das Labornetz
  bleibt HTTP/WS).
