# Eigene Analyse bauen – kurze Anleitung

## Was ist der Analyse-Baukasten?

Im Analyse-Baukasten setzen Sie eine Auswertung aus **Bausteinen** zusammen, von oben nach unten. Unter jedem Baustein zeigt eine kleine Tabelle, was der Schritt aus den Daten gemacht hat.

![Eine Analyse im Baukasten: Bausteine von oben nach unten, unter jedem das Ergebnis](../bilder/de/analyse-baukasten.png)

Der Baukasten **beschreibt** die Daten (Anzahl, Mittelwert, Streuung), zeichnet Diagramme und rechnet die gängigen **Tests** (t-Tests, Rangtests, ANOVA, Chi-Quadrat, Cronbachs Alpha). Alles Weitere rechnen Sie mit der CSV-Datei, z. B. in JASP.

## Die erste Analyse in fünf Schritten

1. Im Menü **Analyse-Baukasten** öffnen, dann **Neue Analyse**.
2. Eine **Vorlage** wählen, z. B. *Fragebogen pro Gruppe und Termin*, einen Namen geben und anlegen.
3. Im ersten Baustein **Daten** die Studie wählen. Darunter erscheint die Tabelle: eine Zeile pro Sitzung, eine Spalte pro Frage.
4. Im Baustein **Zusammenfassen** wählen, welcher Wert zusammengefasst wird. Darunter erscheinen Anzahl, Mittelwert und Streuung pro Gruppe.
5. Der Baustein **Diagramm** zeigt das Ergebnis als Bild. **Ergebnis als CSV** speichert die letzte Tabelle, **Als Bericht speichern** die ganze Analyse in einer Datei zum Weitergeben und Drucken.

Jede Änderung wird von selbst gespeichert.

Zum Üben: der Rundgang **Eigene Analyse bauen** (**?** oben rechts → *Rundgänge*). Ohne eigene Messung: die Übungs-Vorlagen unter **Neue Analyse** – *Fragebogen und Messung verbinden*, *Alpha bei geschlossenen Augen* und *Reize vergleichen* rechnen mit erfundenen Daten.

## Die Bausteine

| Baustein | Was er tut |
| --- | --- |
| **Daten** | Woher die Zahlen kommen: Fragebogen, Herzfrequenz, EEG-Bandleistung (ein Band oder alle), Aufnahmen, mit denen ein Add-on rechnet, eine Datei, die ein Add-on einliest, oder erfundene Übungsdaten |
| **Zeilen filtern** | Nur Zeilen behalten, die eine Bedingung erfüllen, z. B. nur eine Gruppe – oder *ohne Ausreißer* |
| **Spalten auswählen** | Nur die Spalten behalten, die Sie brauchen, und sie auf Wunsch umbenennen |
| **Neue Spalte berechnen** | Mittelwert oder Summe mehrerer Spalten (z. B. ein Skalenwert), Differenz, Verhältnis, Umpolen, z-Wert, Rang, Bezug zur Ruhe, Klassen bilden, Umkodieren, Ausreißer markieren |
| **Umformen** | *Breit*: eine Zeile pro Person, eine Spalte je Bedingung. *Lang*: mehrere Spalten untereinander. *Liste aufklappen*: die Einzelwerte eines Add-ons als Zeilen |
| **Zusammenfassen** | Pro Gruppe: Anzahl, Mittelwert, Standardabweichung, Median, Minimum, Maximum – oder der Zusammenhang zweier Spalten je Gruppe |
| **Verbinden** | Die Spalten einer zweiten Tabelle dazuholen, z. B. zu jeder Messung die Antworten des Fragebogens – auch das Ergebnis einer anderen Analyse |
| **Sortieren** | Die Zeilen nach einer Spalte ordnen |
| **Diagramm** | Balken, Linie, Boxplot, Mittelwerte mit Fehlerbalken, Histogramm oder Punktwolke (mit Korrelation); darunter **Als Bild speichern** |
| **Test** | Prüfen, ob sich Gruppen unterscheiden, ob sich etwas von vorher zu nachher verändert hat oder ob zwei Merkmale zusammenhängen – siehe „Welcher Test passt?“ |
| **Add-on** | Ein zusätzlicher Baustein aus einer Datei, z. B. von einer KI geschrieben |

**+ Baustein hinzufügen** fügt einen Baustein an, ↑ und ↓ ändern die Reihenfolge, das Kreuz entfernt ihn.

## Häufige Aufgaben

**Einen Skalenwert rechnen.** Baustein *Neue Spalte berechnen*, Rechnung *Mittelwert mehrerer Spalten*, die Fragen der Skala ankreuzen. Fehlt eine Antwort, bleibt der Wert leer. Soll er trotzdem gerechnet werden, tragen Sie ein, wie viele Antworten mindestens da sein müssen.

**Fragebogen und Messung zusammenbringen.** Als *Daten* die Herzfrequenz oder das EEG wählen, dann im Baustein *Verbinden* den Fragebogen als zweite Tabelle. Die App verbindet über die Sitzung.

**Verteilungen vergleichen.** Baustein *Diagramm*, Art *Boxplot*. Er braucht die einzelnen Zeilen, also vor dem Zusammenfassen einsetzen.

**Einen Zusammenhang zeigen.** Baustein *Diagramm*, Art *Punktwolke*, zwei Spalten mit Zahlen wählen. Darunter steht die Korrelation r: nahe 0 = kein gerader Zusammenhang, nahe 1 oder −1 = ein starker. Was die Ursache ist, sagt sie nicht.

**Zwei Gruppen vergleichen.** Baustein *Test*, den Wert und die Spalte mit den Gruppen wählen. Der Test braucht eine Zeile pro Person – bei mehreren Zeilen pro Person vorher *Zusammenfassen*. Das Ergebnis steht als Satz da, mit p und der Effektstärke d.

**Dieselben Personen in zwei Bedingungen vergleichen.** Erst *Zusammenfassen* pro Person und Bedingung, dann *Umformen → Breit* (eine Spalte je Bedingung), dann *Test → Dieselben Personen zweimal*. So rechnet die Vorlage *Alpha bei geschlossenen Augen*.

**Störungen auslassen.** Im Baustein *Daten* (EEG) bei *Störungen auslassen* das Wort der Marker eintragen, z. B. „Störung“. Die Zeit von einem solchen Marker bis zum nächsten mit „Ende“ zählt nicht mit. Die passenden Tasten bringt die Vorlage *Marker mit Störungen*.

## Welcher Test passt?

| Die Frage | Test |
| --- | --- |
| Zwei Gruppen verschiedener Personen, Messwerte | Welch-t-Test |
| Zwei Gruppen, aber Ränge, kurze Skalen oder schiefe Werte | Mann-Whitney-U-Test |
| Dieselben Personen zweimal, Messwerte | gepaarter t-Test |
| Dieselben Personen zweimal, Ränge oder schiefe Werte | Wilcoxon-Test |
| Mehr als zwei Gruppen | einfaktorielle ANOVA – sie sagt, *dass* sich Gruppen unterscheiden, nicht welche |
| Eine Gruppe gegen einen festen Wert, z. B. gegen 0 | Einstichproben-t-Test |
| Zwei Merkmale mit Kategorien, z. B. Gruppe und ja/nein | Chi-Quadrat-Test |
| Passen die Fragen einer Skala zusammen? | Cronbachs Alpha |

Jeder Test braucht **eine Zeile pro Person**. Mehrere Tests in einer Analyse erhöhen die Gefahr eines Zufallstreffers – der Baukasten weist darauf hin.

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| Unter einem Baustein steht eine rote Meldung | Sie sagt, was fehlt, meist eine Auswahl. Die Bausteine darunter warten so lange. |
| „Die Spalte gibt es hier nicht (mehr)“ | Ein Baustein darüber hat sie entfernt. Die Spalte neu wählen oder den Baustein darüber ändern. |
| Die Tabelle ist leer | Hat die Studie schon Sitzungen? Filtert ein Baustein zu streng? |
| „Die zweite Tabelle hat mehrere Zeilen“ beim Verbinden | Für die zweite Tabelle einen Termin wählen oder die Tabellen tauschen: die Messung als *Daten*, den Fragebogen dazuholen. |
| Sie wollen die Analyse einer Kollegin ändern | Das kann nur, wer sie angelegt hat. Mit **Als eigene Kopie speichern** bekommen Sie eine eigene. |

Ausführlich: Handbuch, Kapitel 7a (Taste **F1** im Analyse-Baukasten).
