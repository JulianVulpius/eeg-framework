# Messen mit Unicorn und Uhr – kurze Anleitung

## Das brauchen Sie

Für EEG mit dem g.tec Unicorn und Puls von einer Smartwatch, ohne LSL und ohne LabRecorder: Der Unicorn Recorder nimmt das EEG auf, die App schickt die Marker dorthin und speichert den Puls in der Sitzung.

- den Unicorn mit dem Programm **Unicorn Recorder**
- das EEG Framework. Sendet die Uhr über das WLAN, starten Sie es über den Startmenü-Eintrag **EEG Framework im Labornetz (für Tablets)**: Beim normalen Start ist das Programm im Netz nicht erreichbar.
- eine Playlist und eine Marker-Gruppe (fertig unter *Marker-Management → Marker-Gruppen* → **Aus Vorlage …** → *Standard-Marker*)
- für den Puls: eine Uhr, ein Brustgurt oder ein Handy, das seine Werte an den Laptop schickt

## Einmal einrichten

1. **Marker-Eingang im Unicorn Recorder einschalten:** Empfang über das Netzwerk (UDP), Port **1000**. Die App sendet jeden Marker an denselben Rechner, Port 1000.
2. **Uhr mit dem Laptop verbinden:** Beide müssen im selben Netz sein, und das Programm muss über **EEG Framework im Labornetz (für Tablets)** gestartet sein. Die App der Uhr sendet an `ws://<Laptop>:8001/ws/heartrate`. Fragt die Windows-Firewall, den Zugriff für *Private Netzwerke* zulassen.
3. **Termin vorbereiten:** Soll die EEG-Datei bei der Sitzung liegen, braucht der Termin eine Seite mit dem Baustein *Upload einer Aufnahme*.

## Vor jeder Messung

1. Unicorn einschalten, im Unicorn Recorder verbinden und das Signal prüfen.
2. *Sitzung starten*: Studie, Proband und Termin wählen.
3. *Puls & Signale live* öffnen. Sobald die Uhr sendet, steht dort **VERBUNDEN**. Sitzung wählen und **Aufzeichnung starten**.

   ![Puls & Signale live, bevor die Uhr sendet: oben rechts steht WARTE AUF DATEN](../bilder/de/puls-live.png)
4. Im Unicorn Recorder die Aufnahme starten.
5. *Präsentation* öffnen, am besten am zweiten Bildschirm: Sitzung, Playlist und Marker-Gruppe wählen. Die Vorprüfung zeigt, was noch fehlt. Dann **Start**.

Das Marker-Protokoll bestätigt jeden Marker als gesendet. Ob er angekommen ist, zeigt der Unicorn Recorder.

## Nach der Messung

1. Aufnahme im Unicorn Recorder stoppen und speichern.
2. In *Puls & Signale live* die Aufzeichnung stoppen.
3. Die EEG-Datei in der Sitzung hochladen: auf der Seite mit dem Baustein *Upload einer Aufnahme*.
4. Der Bericht der Sitzung zeigt Puls und Marker auf einer Zeitachse.

## Wie genau ist das?

Puls und Marker tragen die Uhr des Laptops. Die Genauigkeit ist so gut wie die Übertragung, bei Bluetooth einige zehn Millisekunden. Müssen zwei Geräte auf Millisekunden zusammenpassen, nehmen Sie mit LSL auf (*Biosignale & LSL*).

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| Vorprüfung: „Engine nicht verbunden“ | Das Programm schließen und neu starten. |
| Marker stehen im Protokoll, aber nicht in der EEG-Datei | Ist der Marker-Eingang (UDP) im Unicorn Recorder eingeschaltet, mit Port 1000? |
| *Puls & Signale live* bleibt bei „WARTE AUF DATEN“ | Ist das Programm über **EEG Framework im Labornetz (für Tablets)** gestartet? Sind Uhr und Laptop im selben Netz? Erlaubt die Windows-Firewall den Zugriff auf Port 8001? |
| Sie messen etwas anderes als Puls | Jedes ankommende Signal bekommt einen Knopf. Name und Einheit kommen aus *Stammdaten → Biosignal-Arten*. Aufgezeichnet wird das gewählte Signal. |

Ausführlich: Handbuch, Kapitel 5, „Zwei Wege aufzunehmen“ (**?** → *Handbuch öffnen*).
