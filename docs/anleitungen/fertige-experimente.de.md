# Zwei fertige Experimente

## Die zwei Experimente

Das EEG Framework bringt zwei ganze Experimente mit, vom Termin über die Messung bis zur Auswertung. Sie eignen sich als erste eigene Studie oder für die Lehre.

| Experiment | Die Frage | Dauer pro Person |
| --- | --- | --- |
| **Alpha bei geschlossenen Augen** | Wird der Alpha-Rhythmus im EEG stärker, wenn die Augen zu sind? | etwa 10 Minuten |
| **Reize vergleichen** | Hängt die Bewertung eines Bildes oder Tons mit dem EEG zusammen? | je nach Zahl der Reize |

Sie können auch ohne Messung üben: Die Vorlagen **Übung: Alpha bei geschlossenen Augen** und **Übung: Reize vergleichen** im *Analysebaukasten* unter **Neue Analyse** werten erfundene Daten aus. Im letzten Baustein *Test* wählen Sie die Spalten selbst, bei *Reize vergleichen* zum Beispiel ρ (Spearman).

## Der Weg (bei beiden gleich)

1. **Experiment übernehmen.** Öffnen Sie *Vorbereiten → Termine* → **Aus Vorlage …** und klicken Sie beim Experiment auf **Übernehmen**. So entsteht ein Termin mit Begrüßung, kurzer Frage nach dem Befinden, Geräte-Setup, der Aufgabe und einer Seite für die Aufnahme. Dafür brauchen Sie die Rechte *Studien: Bearbeiten* und *Formulare: Bearbeiten*.
2. **Studie anlegen.** Gehen Sie zu *Vorbereiten → Studien* → **Neue Studie**. Fügen Sie im Reiter *Aufbau* den Termin über das Suchfeld hinzu und wählen Sie bei *Gerät* das Unicorn. Die Probanden legen Sie an wie in der Anleitung „Die erste Studie“.
3. **Messen.** Starten Sie zuerst die Aufnahme, unter *Geräte & Aufnahme* oder im Unicorn Recorder. Starten Sie dann unter *Sitzungen* die Sitzung des Probanden und gehen Sie die Seiten durch. Die Aufgabe sendet ihre **Marker von selbst**. Beenden Sie die Aufnahme erst nach der Aufgabe.
4. **Aufnahme hochladen.** Laden Sie auf der letzten Seite des Termins die Aufnahme hoch (XDF, CSV, BDF oder EDF).
5. **Auswerten.** Öffnen Sie *Analysebaukasten → Neue Analyse*, nehmen Sie die Vorlage mit dem Namen des Experiments und wählen Sie im ersten Baustein die Studie.

## Experiment 1: Alpha bei geschlossenen Augen

Die Aufgabe **Ruhe-EEG** zeigt ein Kreuz und wechselt zwischen *Augen auf* und *Augen zu*. Ein Ton kündigt den Wechsel an. Voreingestellt sind vier Abschnitte von je 60 Sekunden.

Die Vorlage **Alpha bei geschlossenen Augen** im Baukasten rechnet so:

1. **Daten**: der Alpha-Anteil jedes Abschnitts. Behalten werden nur die Abschnitte *Augen auf* und *Augen zu*.
2. **Zusammenfassen**: ein Mittelwert pro Person und Bedingung.
3. **Diagramm**: die Mittelwerte mit Fehlerbalken.
4. **Umformen**: eine Zeile pro Person, eine Spalte je Bedingung.
5. **Test**: dieselben Personen zweimal (gepaarter t-Test).

Zu erwarten ist mehr Alpha bei geschlossenen Augen. Bei einzelnen Personen fehlt der Effekt.

## Experiment 2: Reize vergleichen

Die Aufgabe **Reize bewerten und ordnen** zeigt Bilder oder spielt Töne. Nach jedem Reiz folgt eine Bewertung, am Ende eine Rangliste.

Vor der ersten Messung:

1. Öffnen Sie unter *Vorbereiten → Termine* den Termin des Experiments und klicken Sie auf den Baustein **Vorlage: Reize bewerten und ordnen**.
2. Gehen Sie im Fenster nach unten bis **Bilder und Töne für das Add-on** und laden Sie Ihre Dateien dort hoch. Sinnvoll sind mindestens fünf. Dateien aus *Vorbereiten → Stimuli* gehören zu Präsentationen und stehen hier nicht zur Auswahl.
3. Prüfen Sie die Einstellungen: Reihenfolge (zufällig, wie zugeordnet oder reihum), die Frage, weitere Fragen und die Dauer der Ruhemessung.
4. Probieren Sie alles mit **Testlauf** aus und klicken Sie dann auf **Speichern**.

Die Vorlage **Reize vergleichen** im Baukasten rechnet so:

1. **Umformen** klappt die Spalte **Reize: Einzelwerte** auf. Aus der Liste wird eine Zeile pro Person und Reiz.
2. **Verbinden** holt den Alpha-Anteil des Reizes aus derselben Sitzung dazu.
3. **Bezug zur Ruhe** zieht vom Alpha die Ruhe derselben Person ab.
4. **Zusammenfassen** rechnet für jede Person, wie gut Bewertung und Alpha zusammenpassen (ρ).
5. **Test** prüft, ob ρ im Mittel über alle Personen von 0 abweicht.

**Wichtig:** Testen Sie nicht die Punkte aller Personen zusammen. Die Werte einer Person hängen miteinander zusammen, und ein Test über alle Punkte wirkt deshalb sicherer, als er ist. Die Übungsvorlage *Reize vergleichen* zeigt das an einem Beispiel.

Mit wenigen Reizen ist das ρ einer einzelnen Person sehr unsicher. Aussagekräftig wird das Ergebnis erst mit vielen Personen.

## Weitere fertige Aufgaben

*Vorbereiten → Termine → Bausteine → Aus Vorlage …* bietet acht Aufgaben. **Hinzufügen** macht daraus einen Baustein, den Sie in jede Seite einbauen können.

| Aufgabe | Was sie misst | Marker |
| --- | --- | --- |
| Ruhe-EEG | Ruhe mit offenen und geschlossenen Augen | 21, 22, 29 |
| Atemführung | Atmen im Takt, z. B. 6 Atemzüge pro Minute | 71, 72, 73, 79 |
| Oddball (Töne) | Reaktion auf seltene Töne (P300) | 31, 32, 33 |
| Go/No-Go | Reaktionshemmung | 41, 42, 43 |
| Stroop | Farbe gegen Wort | 51, 52, 53, 54 |
| n-back | Arbeitsgedächtnis | 61, 62, 63 |
| Reize bewerten und ordnen | Bewertung und Rangliste | 80 bis 84, 89 |
| Paarvergleich | jeder Reiz gegen jeden | 85, 86 |

Jede Aufgabe speichert die **Einzelwerte** aller Durchgänge als Liste. Im Baukasten macht **Umformen → Liste aufklappen** daraus einzelne Zeilen.

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| In der Aufnahme fehlen die Marker | Lief die Aufnahme unter *Geräte & Aufnahme* schon, bevor die Aufgabe begann? Im **Testlauf** der Aufgabe lässt sich „Marker wirklich senden“ einschalten. |
| Die Vorlage zeigt „Keine Zeilen“ oder meldet „Die Spalte … gibt es hier nicht mehr“ | Die Marker haben Namen in der Sprache der Sitzung („Augen auf“ oder „Eyes open“). Lief die Sitzung auf Englisch, legen Sie die Analyse mit englischer Oberfläche an. Oder Sie wählen im Baustein **Zeilen filtern** das Wort und im **Test** die beiden Spalten neu. |
| Kein Ton | Prüfen Sie die Lautstärke. Der Browser spielt Töne erst nach dem Klick auf **Start** ab. |
| Im Baukasten steht „In dieser Spalte steht keine Liste“ | Wählen Sie bei **Umformen** die Spalte mit den Einzelwerten, nicht eine Spalte mit Zahlen. |
| Die Rangliste lässt sich nicht ziehen | Fassen Sie den Eintrag am Griff an (drei Striche). Oder klicken Sie rechts auf die Pfeile. |

Ausführlich: Handbuch, Kapitel 3b und 7a.
