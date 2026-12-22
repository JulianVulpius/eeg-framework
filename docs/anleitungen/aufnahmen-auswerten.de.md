# Add-ons für Aufnahmen – kurze Anleitung

## Was bringt das?

Ein Add-on für Aufnahmen rechnet mit den Messwerten selbst: mit jedem Kanal Ihres EEGs oder jedem Pulsschlag. So bekommen Sie Werte, die der Baukasten nicht von allein kennt – zum Beispiel die Reaktion auf einen Marker (P300), die Herzratenvariabilität oder die Qualität jedes Kanals.

Sie wählen Studie und Add-on, die App geht eine Aufnahme nach der anderen durch und macht daraus eine Tabelle. Mit ihr rechnen Sie im Baukasten weiter wie immer.

![Der Baustein „Daten“ wertet Aufnahmen mit einem Add-on aus](../bilder/de/aufnahme-addon.png)

## Ein fertiges Add-on benutzen

1. Im Menü **Analyse-Baukasten** öffnen, dann **Neue Analyse** und die Vorlage *Aufnahmen mit einem Add-on*.
2. Gibt es noch kein Add-on für Aufnahmen, bietet der erste Baustein vier fertige an. Klicken Sie eines an, z. B. *Reaktion auf Marker*.
3. Bei **Studie** steht zuerst die *Beispielaufnahme (erfunden)*. Klicken Sie auf **Auswerten** und sehen Sie sich an, was herauskommt.
4. Danach Ihre Studie wählen. Darunter steht, wie viele Aufnahmen gefunden wurden. Den **Marker** wählen Sie aus der Liste der Marker, die wirklich vorkommen.
5. Noch einmal auf **Auswerten** klicken. Tabelle und Bilder werden mit der Analyse gespeichert.

| Fertiges Add-on | Was es ausrechnet | Braucht |
| --- | --- | --- |
| Reaktion auf Marker | gemittelte Kurve nach einem Marker, Zeitpunkt und Höhe des höchsten Ausschlags je Kanal | EEG mit Markern |
| Puls pro Abschnitt | mittlerer Puls und RMSSD zwischen zwei Markern | Pulsaufnahme |
| Signalqualität | Netzbrummen, Schwankung und Lücken je Kanal | EEG |
| Reaktion auf Marker (MNE) | wie oben, gefiltert und gezeichnet mit MNE | EEG, Python-Paket |

Den RMSSD gibt es nur, wenn das Gerät die Abstände zwischen den Schlägen sendet. Das tun die meisten Brustgurte, viele Uhren nicht.

## Ein eigenes Add-on mit KI erstellen

Unten auf der Seite *Analyse-Baukasten* bei **Add-ons**: **Add-on mit KI erstellen**.

1. **Aufnahmen auswerten** wählen, dann das Thema: *Puls und HRV*, *Frequenzbänder*, *Reaktion auf Marker*, *Signalqualität* oder *Etwas anderes*. Die Beschreibung füllt sich von selbst. Ändern Sie sie, bis sie passt.
2. **Auftrag für die KI kopieren**, in eine KI Ihrer Wahl einfügen und absenden.
3. Die ganze Antwort zurück in die App kopieren.
4. Die App probiert das Add-on an der Beispielaufnahme aus. Darin ist die Lösung bekannt. Deshalb sagt die App Ihnen gleich, ob das Ergebnis stimmt: *Richtig gerechnet: … etwa 300 ms, das Add-on sagt 312 ms.*

Steht dort **Bitte prüfen**, geben Sie den Satz der KI zurück und fügen ihre neue Antwort ein.

**In die KI gehört nur der Auftrag.** Keine Aufnahmen, keine Namen. Der Auftrag beschreibt nur, wie die Daten aufgebaut sind.

## Gut beschreiben

Sagen Sie der KI vier Dinge:

1. **Welche Zeit?** „von 200 ms vor bis 800 ms nach dem Marker“ oder „zwischen zwei Markern“
2. **Was vorher?** Filter (z. B. 0,5 bis 30 Hz), Baseline, Abschnitte mit Störungen weglassen
3. **Was ausrechnen?** Mittelwert, höchster Ausschlag, Leistung in einem Band
4. **Was ist einstellbar?** Marker, Kanal, Grenzen

Fragen Sie im Zweifel, welche Methode in Ihrem Fach üblich ist, und nennen Sie sie beim Namen. Die KI schreibt den Code. Ob die Methode zur Frage passt, entscheiden Sie.

## Mit Python und bekannten Bibliotheken

Setzen Sie im Assistenten den Haken **Mit Python-Bibliotheken schreiben lassen**, darf die KI MNE, SciPy, NeuroKit2, pandas und Matplotlib benutzen. Das lohnt sich für Filter, Statistik und fertige EEG-Werkzeuge.

Dafür braucht jeder Computer einmal ein Zusatzpaket (69 MB). Fehlt es, sagt die App das und bietet zwei Wege an:

- **Aus dem Internet holen**
- **Aus einer Datei (USB-Stick)**: Auf einem Computer mit Paket **Paket für andere Computer speichern** klicken und die Datei mitnehmen.

Danach läuft alles ohne Internet. Der erste Lauf dauert etwas länger, weil Python erst startet. Hinzufügen darf das Paket, wer die Einstellungen ändern darf.

## Für die Arbeit oder den Bericht

Unter dem Knopf steht, wann, mit welchem Add-on (Fassung und Prüfsumme) und mit welchen Bibliotheken gerechnet wurde. Dieselben Angaben stehen in **Als Bericht speichern**. Nennen Sie sie in Ihrer Arbeit, dann kann jeder die Rechnung wiederholen.

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| „In dieser Auswahl gibt es keine EEG-Aufnahme“ | Hängt an den Sitzungen eine XDF-Datei? Unter *Sitzungen* zeigt ein Kopfhörer die Zahl der Aufnahmen. Sonst eine andere Gruppe oder einen anderen Termin wählen. |
| Der Marker steht nicht in der Liste | In der Aufnahme fehlt der Marker-Datenstrom. Bei der Messung mit LabRecorder auch *EEGFramework-Markers* anhaken. |
| Einige Aufnahmen ließen sich nicht auswerten | Der Hinweis unter dem Knopf nennt jede mit ihrem Grund. Die übrigen sind ausgewertet. |
| „Die Auswahl hat sich geändert“ | Die Tabelle gehört noch zur alten Auswahl. **Neu auswerten** klicken. |
| Das Add-on rechnet sehr lange | **Abbrechen** geht jederzeit. Nach fünf Minuten an einer Aufnahme bricht die App von selbst ab. |
| Das Ergebnis ist zu groß | Das Add-on gibt Rohdaten zurück. Die KI bitten, zusammenzufassen: wenige Zeilen pro Aufnahme. |

**Ist das sicher?** Das Add-on läuft abgeschottet im Browser, ohne Internet. Es bekommt Messwerte, Zeiten, Kanalnamen und Marker, aber nicht, von wem sie stammen. Proband, Gruppe und Termin schreibt die App erst danach in die Tabelle. Ihre Aufnahmen werden nur gelesen, nie verändert. Wer solche Add-ons benutzen oder hinzufügen darf, steht unter *Verwaltung → Rollen* beim Bereich *Add-ons mit Zugriff auf Aufnahmen*.

Ausführlich: Handbuch, Kapitel 7a (Taste **F1** im Analyse-Baukasten).
