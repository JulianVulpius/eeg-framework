# Zwei fertige Experimente – kurze Anleitung

## Die zwei Experimente

Zwei ganze Experimente, vom Termin über die Messung bis zur Auswertung – als erste eigene Studie oder für die Lehre.

| Experiment | Die Frage | Dauer pro Person |
| --- | --- | --- |
| **Alpha bei geschlossenen Augen** | Wird der Alpha-Rhythmus im EEG stärker, wenn die Augen zu sind? | etwa 10 Minuten |
| **Reize vergleichen** | Geht eine bessere Bewertung eines Bildes oder Tons mit einem anderen EEG einher? | je nach Zahl der Reize |

Üben ohne Messung: Die Übungs-Vorlagen **Alpha bei geschlossenen Augen** und **Reize vergleichen** im *Analyse-Baukasten* unter **Neue Analyse** werten erfundene Daten aus.

## Der Weg (bei beiden gleich)

1. **Experiment übernehmen.** *Vorbereiten → Termine* → **Aus Vorlage …** und beim Experiment **Übernehmen**. Es entsteht ein Termin mit Begrüßung, kurzer Frage nach dem Befinden, Geräte-Setup, der Aufgabe und der Seite für die Aufnahme.
2. **Studie fertig machen.** *Vorbereiten → Studien* → **Neue Studie**. Im Reiter *Aufbau* den Termin über das Suchfeld hinzufügen und bei *Gerät* das Unicorn wählen, dann Probanden wie in der Anleitung „Die erste Studie“.
3. **Messen.** *Sitzungen*, den Probanden wählen und die Seiten durchgehen. Die Aufnahme läuft über *Geräte & Aufnahme*. Die Aufgabe sendet ihre **Marker von selbst**.
4. **Aufnahme hochladen.** Auf der letzten Seite des Termins die Aufnahme (XDF-Datei) hochladen.
5. **Auswerten.** *Analyse-Baukasten → Neue Analyse*, die Vorlage mit dem Namen des Experiments wählen und im ersten Baustein die Studie wählen.

## Experiment 1: Alpha bei geschlossenen Augen

Die Aufgabe **Ruhe-EEG** zeigt ein Kreuz und wechselt zwischen *Augen auf* und *Augen zu*. Ein Ton kündigt den Wechsel an. Voreingestellt sind vier Abschnitte von je 60 Sekunden.

Die Vorlage **Alpha bei geschlossenen Augen** im Baukasten rechnet so:

1. Der Alpha-Anteil jedes Abschnitts, nur die Abschnitte mit *Augen*.
2. **Zusammenfassen**: pro Person und Bedingung ein Mittelwert.
3. **Diagramm**: die Mittelwerte mit Fehlerbalken.
4. **Umformen**: eine Zeile pro Person, eine Spalte je Bedingung.
5. **Test**: dieselben Personen zweimal (gepaarter t-Test).

Zu erwarten ist mehr Alpha bei geschlossenen Augen; bei einzelnen Personen fehlt der Effekt.

## Experiment 2: Reize vergleichen

Die Aufgabe **Reize bewerten und ordnen** zeigt Bilder oder spielt Töne. Nach jedem Reiz kommt eine Bewertung, am Ende eine Rangliste zum Ziehen.

Vor der ersten Messung:

1. *Vorbereiten → Termine*, den Termin des Experiments öffnen und auf den Baustein **Vorlage – Reize bewerten und ordnen** klicken.
2. Unter **Bilder und Töne für das Add-on** die Reize aus der Mediathek zuordnen. Mindestens fünf sind sinnvoll.
3. Die Einstellungen prüfen: Reihenfolge (zufällig, wie zugeordnet oder reihum), die Frage, weitere Fragen, die Dauer der Ruhemessung.
4. Mit **Testlauf** ausprobieren.

Die Vorlage **Reize vergleichen** im Baukasten rechnet so:

1. Im Baustein **Umformen** die Spalte **Reize: Einzelwerte** wählen. Aus der Liste wird eine Zeile pro Person und Reiz.
2. **Verbinden** holt den Alpha-Anteil des Reizes aus derselben Sitzung dazu.
3. **Bezug zur Ruhe**: Alpha minus die Ruhe derselben Person.
4. **Zusammenfassen** rechnet für jede Person, wie gut Bewertung und Alpha zusammenpassen (ρ).
5. **Test**: Sind die ρ aller Personen im Mittel von 0 verschieden?

**Wichtig:** Nicht die Punkte aller Personen zusammen testen. Die Werte einer Person hängen zusammen; ein Test über alle Punkte wirkt sicherer, als er ist. Die Übungs-Vorlage *Reize vergleichen* zeigt das an einem Beispiel.

Mit wenigen Reizen ist das ρ einer einzelnen Person sehr unsicher. Aussagekräftig wird das Ergebnis erst mit vielen Personen.

## Weitere fertige Aufgaben

*Vorbereiten → Termine → Bausteine → Aus Vorlage …* bietet acht Aufgaben. **Hinzufügen** macht daraus einen Baustein für jede Seite.

| Aufgabe | Was sie misst | Marker |
| --- | --- | --- |
| Ruhe-EEG | Ruhe mit offenen und geschlossenen Augen | 21, 22, 29 |
| Atemführung | Atmen im Takt, z. B. 6 pro Minute | 71, 72, 73, 79 |
| Oddball (Töne) | Reaktion auf seltene Töne (P300) | 31, 32, 33 |
| Go/No-Go | Reaktionshemmung | 41, 42, 43 |
| Stroop | Farbe gegen Wort | 51, 52, 53, 54 |
| n-back | Arbeitsgedächtnis | 61, 62, 63 |
| Reize bewerten und ordnen | Bewertung und Rangliste | 80 bis 84, 89 |
| Paarvergleich | Jeder Reiz gegen jeden | 85, 86 |

Jede Aufgabe speichert ihre **Einzelwerte** (jeden Durchgang) als Liste. Der Baukasten klappt sie mit **Umformen → Liste aufklappen** zu Zeilen auf.

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| In der Aufnahme fehlen die Marker | Lief die Aufnahme über *Geräte & Aufnahme*, bevor die Aufgabe begann? Im **Testlauf** der Aufgabe lässt sich „Marker wirklich senden“ einschalten. |
| Die Vorlage meldet „Die Spalte … gibt es hier nicht (mehr)“ | Die Marker heißen wie in der Sprache der Sitzung („Augen auf“ oder „Eyes open“). Lief die Sitzung auf Englisch, die Analyse mit englischer Oberfläche anlegen – oder im Baustein **Filtern** das Wort und im **Test** die beiden Spalten neu wählen. |
| Kein Ton | Lautstärke prüfen. Der Browser spielt erst nach dem Klick auf **Start**. |
| Im Baukasten steht „In dieser Spalte steht keine Liste“ | Bei **Umformen** die Spalte mit den Einzelwerten wählen, nicht eine Zahlenspalte. |
| Die Rangliste lässt sich nicht ziehen | Am Griff (drei Striche) anfassen. Mit der Tastatur gehen die Pfeile nach oben und unten. |

Ausführlich: Handbuch, Kapitel 3b und 7a.
