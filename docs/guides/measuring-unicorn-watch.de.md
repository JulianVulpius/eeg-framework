# Messen mit Unicorn und Uhr

## Das brauchen Sie

Diese Anleitung gilt für EEG mit dem g.tec Unicorn und den Puls einer Smartwatch. LSL und LabRecorder sind dafür nicht nötig: Der Unicorn Recorder nimmt das EEG auf. Die App schickt ihm die Marker und speichert den Puls in der Sitzung.

- das Unicorn mit dem Programm **Unicorn Recorder**
- das EEG Framework. Sendet die Uhr über das WLAN, starten Sie es im Startmenü mit **EEG Framework im Labornetz (für Tablets)**. Beim normalen Start ist das Programm im Netz nicht erreichbar.
- eine Playlist (*Vorbereiten → Stimuli*) und eine Markergruppe. Eine fertige Markergruppe gibt es unter *Vorbereiten → Marker* → **Aus Vorlage …** → *Standardmarker*. Den Knopf sieht nur, wer das Recht *Marker: Bearbeiten* hat.
- für den Puls eine Uhr, einen Brustgurt oder ein Handy, das seine Werte an den Laptop schickt

## Einmal einrichten

1. **Markereingang im Unicorn Recorder einschalten.** Wählen Sie den Empfang über das Netzwerk (UDP) und den Port **1000**. Dorthin sendet die App jeden Marker. Einen anderen Rechner oder Port stellen Sie in der *Präsentation* unter *Ziel ändern* ein. Klicken Sie dort zur Probe auf **Testmarker senden**. Der Marker muss im Unicorn Recorder erscheinen.
2. **Uhr mit dem Laptop verbinden.** Beide müssen im selben Netz sein, und das Programm muss mit **EEG Framework im Labornetz (für Tablets)** gestartet sein. Die App der Uhr sendet an `ws://<Laptop>:8001/ws/heartrate`. Für `<Laptop>` setzen Sie die Adresse des Laptops ein, sie steht oben rechts unter *Labornetz* (z. B. `192.168.0.20`). Fragt die Windows-Firewall, lassen Sie den Zugriff für *Private Netzwerke* zu. Eine Uhr oder ein Brustgurt mit Bluetooth braucht das alles nicht: Starten Sie die Verbindung unter *Geräte & Aufnahme* im Fenster *Geräte*.
3. **Termin vorbereiten.** Soll die EEG-Datei bei der Sitzung liegen, braucht der Termin eine Seite mit dem Baustein *Upload einer Aufnahme*. Liegt davor eine Seite mit dem Baustein *Präsentation*, sind Playlist und Marker später schon gewählt.

## Vor jeder Messung

1. Schalten Sie das Unicorn ein, verbinden Sie es im Unicorn Recorder und prüfen Sie das Signal.
2. Wählen Sie unter *Sitzungen* Studie und Proband und starten Sie die Sitzung.
3. Klicken Sie in der Sitzung auf **Präsentation öffnen**. Sitzung, Playlist und Marker sind dann schon gewählt. Hat der Termin diesen Baustein nicht, öffnen Sie *Präsentation* im Menü und wählen oben alle drei. Bei zwei Bildschirmen klicken Sie auf **Probandenfenster**, ziehen das Fenster auf den zweiten Bildschirm und klicken einmal hinein.
4. Kreuzen Sie rechts im Fenster *Aufnahme* **EEG mit dem Unicorn Recorder** und **Puls von der Uhr in die Sitzung** an. Sobald die Uhr sendet, steht dort ihr Wert. Ist sie für den Termin geplant, setzt die App ihren Haken dann selbst.
5. Starten Sie zuerst die Aufnahme im Unicorn Recorder und klicken Sie dann in der Präsentation auf **Start**. Die Vorprüfung zeigt, was noch fehlt. Der Puls wird von selbst mit aufgezeichnet.

Das Markerprotokoll bestätigt jeden Marker als gesendet. Ob er angekommen ist, sehen Sie im Unicorn Recorder.

## Nach der Messung

1. Stoppen und speichern Sie die Aufnahme im Unicorn Recorder.
2. Laden Sie die EEG-Datei in der Sitzung hoch, auf der Seite mit dem Baustein *Upload einer Aufnahme*. Die Aufnahme des Pulses endet von selbst mit der Präsentation. Dateien vieler Sitzungen übernehmen Sie auf einmal unter *Geräte & Aufnahme* im Fenster *Dateien*.
3. Der Bericht der Sitzung zeigt Puls und Marker auf einer Zeitachse. Die EEG-Datei liest die App selbst, als CSV oder BDF. Im Bericht stehen dann ihre Kanäle und ob alle Marker angekommen sind. *Inhalt ansehen* zeigt die Kurven.
4. Die Bandleistung und eigene Auswertungen finden Sie unter *Auswerten*, wie bei einer Aufnahme mit LabRecorder.

## Wie genau ist das?

Puls und Marker bekommen ihre Zeit vom Laptop. Sie sind so genau wie die Übertragung, bei Bluetooth also auf einige zehn Millisekunden. Müssen zwei Geräte auf Millisekunden zusammenpassen, nehmen Sie mit LSL auf (*Geräte & Aufnahme*).

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| Vorprüfung: „Engine nicht verbunden“ | Schließen Sie das Programm und starten Sie es neu. |
| Marker stehen im Protokoll, aber nicht in der EEG-Datei | Ist der Markereingang (UDP) im Unicorn Recorder eingeschaltet, mit dem Port aus dem Fenster *Aufnahme*? Probieren Sie es mit **Testmarker senden** aus. |
| „Noch kein Signal von der Uhr“ | Ist das Programm mit **EEG Framework im Labornetz (für Tablets)** gestartet? Sind Uhr und Laptop im selben Netz? Erlaubt die Windows-Firewall den Zugriff auf Port 8001? |
| Sie haben unter der falschen Kennung gemessen | *Durchführen → Sitzungen* → Menü **⋯** der Zeile → *Anderem Probanden zuordnen*. Antworten, Puls, Marker und Aufnahme gehen mit. |
| Sie messen etwas anderes als Puls | Kommen mehrere Signale an, wählen Sie das richtige unter *Puls von der Uhr in die Sitzung*. Alle Signale zeigt *Geräte & Aufnahme*. Name und Einheit legen Sie unter *Verwaltung → Laborlisten → Biosignalarten* fest. |

Ausführlich: Handbuch, Kapitel 5, „Zwei Wege für die Aufnahme“ (**?** → *Handbuch öffnen*).
