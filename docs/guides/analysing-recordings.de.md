# Add-ons für Aufnahmen

## Was bringt das?

Ein Add-on für Aufnahmen rechnet mit den Messwerten selbst, also mit jedem Kanal Ihres EEGs oder jedem Pulsschlag. So bekommen Sie Werte, die der Baukasten allein nicht berechnet, zum Beispiel die Reaktion auf einen Marker (P300), die Herzratenvariabilität oder die Qualität jedes Kanals.

Sie wählen eine Studie und ein Add-on. Die App geht dann alle Aufnahmen nacheinander durch und macht daraus eine Tabelle, mit der Sie im Baukasten wie gewohnt weiterrechnen.

![Der Baustein „Daten“ wertet Aufnahmen mit einem Add-on aus](../images/de/recording-addon.png)

## Ein fertiges Add-on benutzen

1. Öffnen Sie im Menü den **Analysebaukasten**, klicken Sie auf **Neue Analyse** und wählen Sie die Vorlage *Aufnahmen mit einem Add-on*.
2. Solange kein Add-on gewählt ist, bietet der erste Baustein die fertigen an, die noch fehlen. Klicken Sie eines an, z. B. *Reaktion auf Marker*.
3. Bei **Studie** steht zuerst die *Beispielaufnahme (erfunden)*. Für *Reaktion auf Marker* gehört dazu der Marker *Ziel*. Klicken Sie auf **Auswerten** und sehen Sie sich an, was herauskommt.
4. Wählen Sie danach Ihre Studie. Darunter steht, wie viele Aufnahmen gefunden wurden. Den **Marker** wählen Sie aus einer Liste. Sie enthält nur Marker, die in den Aufnahmen vorkommen.
5. Klicken Sie auf **Neu auswerten**. Tabelle und Bilder werden mit der Analyse gespeichert.

| Fertiges Add-on | Was es ausrechnet | Braucht |
| --- | --- | --- |
| Reaktion auf Marker | die gemittelte Kurve nach einem Marker, dazu Zeitpunkt und Höhe des höchsten Ausschlags je Kanal | EEG mit Markern |
| Puls pro Abschnitt | mittlerer Puls und RMSSD zwischen zwei Markern, bei einem Stimulus bis zu seinem Ende, ohne Übergänge und Pausen | Pulsaufnahme |
| Signalqualität | Netzbrummen, Schwankung und Lücken je Kanal | EEG |
| Reaktion auf Marker (MNE) | wie oben, gefiltert und gezeichnet mit MNE | EEG, Python-Paket |

Den RMSSD gibt es nur, wenn das Gerät die Abstände zwischen den Schlägen sendet. Die meisten Brustgurte tun das, viele Uhren nicht.

## Ein eigenes Add-on mit KI erstellen

Klicken Sie unten auf der Seite *Analysebaukasten* bei **Add-ons** auf **Add-on mit KI erstellen**.

1. Wählen Sie **Aufnahmen auswerten** und dann ein Thema: *Puls und HRV*, *Frequenzbänder*, *Reaktion auf Marker (P300)*, *Signalqualität* oder *Etwas anderes*. Die Beschreibung füllt sich von selbst. Ändern Sie sie, bis sie passt.
2. Klicken Sie auf **Auftrag für die KI kopieren**, fügen Sie den Auftrag in eine KI Ihrer Wahl ein und senden Sie ihn ab.
3. Kopieren Sie die ganze Antwort zurück in die App.
4. Die App probiert das Add-on an der Beispielaufnahme aus. Weil dort die Lösung bekannt ist, sehen Sie sofort, ob richtig gerechnet wurde: *Richtig gerechnet: … etwa 300 ms, das Add-on sagt 312 ms.*
5. Passt das Ergebnis, klicken Sie auf **Add-on speichern**. Danach steht das Add-on im Baustein *Daten* zur Auswahl.

Steht dort **Bitte prüfen**, geben Sie den Satz der KI zurück und fügen ihre neue Antwort ein.

**Geben Sie der KI nur den Auftrag**, keine Aufnahmen und keine Namen. Der Auftrag beschreibt nur, wie die Daten aufgebaut sind.

## So beschreiben Sie es gut

Sagen Sie der KI vier Dinge:

1. **Welcher Zeitraum?** „von 200 ms vor bis 800 ms nach dem Marker“ oder „zwischen zwei Markern“
2. **Was passiert vorher?** Filter (z. B. 0,5 bis 30 Hz), Baseline, Abschnitte mit Störungen weglassen
3. **Was wird ausgerechnet?** Mittelwert, höchster Ausschlag, Leistung in einem Band
4. **Was ist einstellbar?** Marker, Kanal, Grenzen

Erkundigen Sie sich im Zweifel, welche Methode in Ihrem Fach üblich ist, und nennen Sie sie beim Namen. Die KI schreibt den Code. Ob die Methode zu Ihrer Frage passt, entscheiden Sie.

## Mit Python und bekannten Bibliotheken

Setzen Sie im Assistenten den Haken **Mit Python-Bibliotheken schreiben lassen**, dann darf die KI MNE, SciPy, NeuroKit2, pandas und Matplotlib benutzen. Das lohnt sich für Filter, Statistik und fertige EEG-Werkzeuge.

Dafür braucht jeder Computer einmal ein Zusatzpaket (69 MB). Fehlt es, bietet die App zwei Wege an:

- **Aus dem Internet holen**
- **Aus einer Datei (USB-Stick)**: Klicken Sie auf einem Computer, der das Paket schon hat, auf **Paket für andere Computer speichern** und nehmen Sie die Datei mit.

Danach läuft alles ohne Internet. Der erste Lauf dauert etwas länger, weil Python erst starten muss. Das Paket hinzufügen darf, wer die Einstellungen ändern darf.

## Für die Arbeit oder den Bericht

Unter dem Knopf steht, wann gerechnet wurde, mit welchem Add-on (Fassung und Prüfsumme) und mit welchen Bibliotheken. Dieselben Angaben enthält **Als Bericht speichern**. Nennen Sie sie in Ihrer Arbeit, dann können andere die Rechnung wiederholen.

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| „In dieser Auswahl gibt es keine EEG-Aufnahme …“ | Gehört zu den Sitzungen eine Datei, die die App lesen kann (XDF, CSV, BDF oder EDF)? Unter *Sitzungen* steht neben dem Kopfhörersymbol die Zahl der Aufnahmen. Wählen Sie sonst eine andere Gruppe oder einen anderen Termin. |
| Der Marker steht nicht in der Liste, oder es gibt nur ein Textfeld | In der Aufnahme fehlt der Datenstrom mit den Markern. Haken Sie bei der Messung mit LabRecorder auch *EEGFramework-Markers* an. |
| Einige Aufnahmen ließen sich nicht auswerten | Der Hinweis unter dem Knopf nennt jede davon mit dem Grund. Die übrigen sind ausgewertet. |
| „Die Auswahl hat sich geändert“ | Die Tabelle gehört noch zur alten Auswahl. Klicken Sie auf **Neu auswerten**. |
| Das Add-on rechnet sehr lange | **Abbrechen** geht jederzeit. Nach fünf Minuten an einer Aufnahme bricht die App von selbst ab. |
| Das Ergebnis ist zu groß | Das Add-on gibt Rohdaten zurück. Bitten Sie die KI, die Werte zusammenzufassen: wenige Zeilen pro Aufnahme. |

**Ist das sicher?** Das Add-on läuft abgeschottet im Browser und ohne Internet. Es bekommt Messwerte, Zeiten, Kanalnamen und Marker, erfährt aber nicht, von wem sie stammen. Proband, Gruppe und Termin schreibt die App erst danach in die Tabelle. Ihre Aufnahmen werden nur gelesen, nie verändert. Wer solche Add-ons benutzen oder hinzufügen darf, legen Sie unter *Verwaltung → Konten & Rollen → Rollen* fest, im Bereich *Add-ons mit Zugriff auf Aufnahmen*.

Ausführlich: Handbuch, Kapitel 7a (Taste **F1** im Analysebaukasten).
