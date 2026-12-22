# Messen mit Unicorn und Uhr – kurze Anleitung

## Das brauchen Sie

Für EEG mit dem g.tec Unicorn und Puls von einer Smartwatch, ohne LSL und ohne LabRecorder: Der Unicorn Recorder nimmt das EEG auf, die App schickt die Marker dorthin und speichert den Puls in der Sitzung.

- den Unicorn mit dem Programm **Unicorn Recorder**
- das EEG Framework. Sendet die Uhr über das WLAN, starten Sie es über den Startmenü-Eintrag **EEG Framework im Labornetz (für Tablets)**: Beim normalen Start ist das Programm im Netz nicht erreichbar.
- eine Playlist und eine Marker-Gruppe (fertig unter *Vorbereiten → Marker* → **Aus Vorlage …** → *Standard-Marker*)
- für den Puls: eine Uhr, ein Brustgurt oder ein Handy, das seine Werte an den Laptop schickt

## Einmal einrichten

1. **Marker-Eingang im Unicorn Recorder einschalten:** Empfang über das Netzwerk (UDP), Port **1000**. Dorthin sendet die App jeden Marker. Einen anderen Rechner oder Port stellen Sie in der *Präsentation* unter *Ziel ändern* ein. **Testmarker senden** zeigt, ob der Marker ankommt.
2. **Uhr mit dem Laptop verbinden:** Beide müssen im selben Netz sein, und das Programm muss über **EEG Framework im Labornetz (für Tablets)** gestartet sein. Die App der Uhr sendet an `ws://<Laptop>:8001/ws/heartrate`. Fragt die Windows-Firewall, den Zugriff für *Private Netzwerke* zulassen.
3. **Termin vorbereiten:** Soll die EEG-Datei bei der Sitzung liegen, braucht der Termin eine Seite mit dem Baustein *Upload einer Aufnahme*. Mit dem Baustein *Präsentation* auf einer Seite davor sind Playlist und Marker später schon gewählt.

## Vor jeder Messung

1. Unicorn einschalten, im Unicorn Recorder verbinden und das Signal prüfen.
2. *Sitzungen*: Studie und Proband wählen und starten.
3. In der Sitzung **Präsentation öffnen** klicken; Sitzung, Playlist und Marker sind dann gewählt. Ohne diesen Baustein: *Präsentation* im Menü öffnen und oben alle drei wählen. Mit zwei Bildschirmen: **Probandenfenster** klicken und das Fenster auf den zweiten Bildschirm ziehen.
4. Rechts im Fenster *Aufnahme* **EEG mit dem Unicorn Recorder** und **Puls der Uhr in die Sitzung** ankreuzen. Sobald die Uhr sendet, steht dort ihr Wert.
5. Im Unicorn Recorder die Aufnahme starten, dann in der Präsentation **Start**. Die Vorprüfung zeigt, was noch fehlt. Der Puls wird von selbst mit aufgezeichnet.

Das Marker-Protokoll bestätigt jeden Marker als gesendet. Ob er angekommen ist, zeigt der Unicorn Recorder.

## Nach der Messung

1. Aufnahme im Unicorn Recorder stoppen und speichern.
2. Die EEG-Datei in der Sitzung hochladen: auf der Seite mit dem Baustein *Upload einer Aufnahme*. Die Aufzeichnung des Pulses endet von selbst mit der Präsentation.
3. Der Bericht der Sitzung zeigt Puls und Marker auf einer Zeitachse.

## Wie genau ist das?

Puls und Marker tragen die Uhr des Laptops. Die Genauigkeit ist so gut wie die Übertragung, bei Bluetooth einige zehn Millisekunden. Müssen zwei Geräte auf Millisekunden zusammenpassen, nehmen Sie mit LSL auf (*Geräte & Aufnahme*).

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| Vorprüfung: „Engine nicht verbunden“ | Das Programm schließen und neu starten. |
| Marker stehen im Protokoll, aber nicht in der EEG-Datei | Ist der Marker-Eingang (UDP) im Unicorn Recorder eingeschaltet, mit dem Port aus dem Fenster *Aufnahme*? Mit **Testmarker senden** ausprobieren. |
| „Noch kein Signal von der Uhr“ | Ist das Programm über **EEG Framework im Labornetz (für Tablets)** gestartet? Sind Uhr und Laptop im selben Netz? Erlaubt die Windows-Firewall den Zugriff auf Port 8001? |
| Sie messen etwas anderes als Puls | Senden mehrere Signale, wählen Sie das richtige unter *Puls der Uhr in die Sitzung*. Alle Signale zeigt *Geräte & Aufnahme*. Name und Einheit kommen aus *Verwaltung → Labor-Listen → Biosignal-Arten*. |

Ausführlich: Handbuch, Kapitel 5, „Zwei Wege aufzunehmen“ (**?** → *Handbuch öffnen*).
