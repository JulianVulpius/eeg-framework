# Eigene Analyse bauen

## Was ist der Analysebaukasten?

Im Analysebaukasten setzen Sie eine Auswertung aus **Bausteinen** zusammen, von oben nach unten. Unter jedem Baustein zeigt eine kleine Tabelle, was der Schritt aus den Daten gemacht hat.

![Eine Analyse im Baukasten: Bausteine von oben nach unten, unter jedem das Ergebnis](../bilder/de/analyse-baukasten.png)

Der Baukasten **beschreibt** die Daten (Anzahl, Mittelwert, Streuung), zeichnet Diagramme und rechnet die gängigen **Tests** (t-Tests, Rangtests, ANOVA, Chi-Quadrat, Cronbachs Alpha). Alles Weitere rechnen Sie mit der CSV-Datei, z. B. in JASP.

## Die erste Analyse in fünf Schritten

1. Öffnen Sie im Menü den **Analysebaukasten** und klicken Sie auf **Neue Analyse**.
2. Wählen Sie eine **Vorlage**, z. B. *Fragebogen pro Gruppe und Termin*, und klicken Sie auf **Anlegen**. Den Namen ändern Sie danach ganz oben in der Analyse.
3. Wählen Sie im ersten Baustein **Daten** die Studie. Darunter erscheint die Tabelle: eine Zeile pro Sitzung, eine Spalte pro Frage.
4. Wählen Sie im Baustein **Zusammenfassen**, welcher Wert zusammengefasst wird. Darunter erscheinen Anzahl, Mittelwert und Streuung pro Gruppe.
5. Der Baustein **Diagramm** zeigt das Ergebnis als Bild. **Ergebnis als CSV** speichert die letzte Tabelle. **Als Bericht speichern** speichert die ganze Analyse in einer Datei, die Sie weitergeben oder drucken können.

Jede Änderung wird von selbst gespeichert.

Zum Üben gibt es den Rundgang **Eigene Analyse bauen** (**?** oben rechts → *Rundgänge*). Ohne eigene Messung helfen drei Übungsvorlagen unter **Neue Analyse**, die mit erfundenen Daten rechnen: *Übung: Fragebogen und Messung verbinden*, *Übung: Alpha bei geschlossenen Augen* und *Übung: Reize vergleichen*. Im letzten Baustein *Test* wählen Sie die Spalten selbst.

## Die Bausteine

| Baustein | Was er tut |
| --- | --- |
| **Daten** | Bestimmt, woher die Zahlen kommen: Fragebogen, Herzfrequenz, EEG-Bandleistung (ein Band oder alle), Aufnahmen für ein Add-on, eine Datei für ein Add-on oder erfundene Übungsdaten |
| **Zeilen filtern** | Behält nur Zeilen, die eine Bedingung erfüllen, z. B. nur eine Gruppe oder *ohne Ausreißer* |
| **Spalten auswählen** | Behält nur die Spalten, die Sie brauchen, und benennt sie auf Wunsch um |
| **Neue Spalte berechnen** | Berechnet Mittelwert oder Summe mehrerer Spalten (z. B. einen Skalenwert), Differenz, Verhältnis, z-Wert, Rang oder Bezug zur Ruhe, polt Skalen um, bildet Klassen, kodiert Werte um oder markiert Ausreißer |
| **Umformen** | *Breit*: eine Zeile pro Person, eine Spalte je Bedingung. *Lang*: mehrere Spalten untereinander. *Liste aufklappen*: die Einzelwerte eines Add-ons als Zeilen |
| **Zusammenfassen** | Rechnet pro Gruppe Anzahl, Mittelwert, Standardabweichung, Median, Minimum und Maximum oder den Zusammenhang zweier Spalten |
| **Verbinden** | Holt die Spalten einer zweiten Tabelle dazu, z. B. zu jeder Messung die Antworten des Fragebogens. Auch das Ergebnis einer anderen Analyse geht |
| **Sortieren** | Ordnet die Zeilen nach einer Spalte |
| **Diagramm** | Zeichnet Balken, Linie, Boxplot, Mittelwerte mit Fehlerbalken, Histogramm oder Punktwolke (mit Korrelation). Darunter steht **Als Bild speichern** |
| **Test** | Prüft, ob sich Gruppen unterscheiden, ob sich etwas verändert hat oder ob zwei Merkmale zusammenhängen (siehe „Welcher Test passt?“) |
| **Add-on** | Ein zusätzlicher Baustein aus einer Datei, z. B. von einer KI geschrieben |

**+ Baustein hinzufügen** fügt einen Baustein an, ↑ und ↓ ändern die Reihenfolge, das Kreuz entfernt ihn.

## Häufige Aufgaben

**Einen Skalenwert berechnen.** Nehmen Sie den Baustein *Neue Spalte berechnen* mit der Rechnung *Mittelwert mehrerer Spalten* und kreuzen Sie die Fragen der Skala an. Fehlt eine Antwort, bleibt der Wert leer. Soll er trotzdem berechnet werden, tragen Sie ein, wie viele Antworten mindestens da sein müssen.

**Fragebogen und Messung zusammenbringen.** Wählen Sie als *Daten* die Herzfrequenz oder das EEG. Holen Sie dann im Baustein *Verbinden* den Fragebogen als zweite Tabelle dazu. Die App verbindet beide über die Sitzung.

**Verteilungen vergleichen.** Nehmen Sie den Baustein *Diagramm* mit der Art *Boxplot*. Er braucht die einzelnen Zeilen und gehört deshalb vor das Zusammenfassen.

**Einen Zusammenhang zeigen.** Nehmen Sie den Baustein *Diagramm* mit der Art *Punktwolke* und wählen Sie zwei Spalten mit Zahlen. Darunter steht die Korrelation r. Nahe 0 gibt es keinen geradlinigen Zusammenhang, nahe 1 oder −1 einen starken. Was die Ursache ist, sagt sie nicht.

**Zwei Gruppen vergleichen.** Wählen Sie im Baustein *Test* den Wert und die Spalte mit den Gruppen. Der Test braucht eine Zeile pro Person. Bei mehreren Zeilen pro Person kommt vorher *Zusammenfassen*. Das Ergebnis steht als ganzer Satz da, mit p und der Effektstärke d.

**Dieselben Personen in zwei Bedingungen vergleichen.** Erst *Zusammenfassen* pro Person und Bedingung, dann *Umformen → Breit* (eine Spalte je Bedingung), dann *Test → Dieselben Personen zweimal*. So rechnet auch die Vorlage *Alpha bei geschlossenen Augen*.

**Störungen auslassen.** Tragen Sie im Baustein *Daten* (EEG) bei *Störungen auslassen* das Wort der Marker ein, z. B. „Störung“. Die Zeit von einem solchen Marker bis zum nächsten mit „Ende“ zählt dann nicht mit. Die passenden Tasten bringt die Vorlage *Marker mit Störungen* mit.

## Welcher Test passt?

| Die Frage | Test |
| --- | --- |
| Zwei Gruppen verschiedener Personen, Messwerte | Welch-t-Test |
| Zwei Gruppen, aber Ränge, kurze Skalen oder schiefe Werte | Mann-Whitney-U-Test |
| Dieselben Personen zweimal, Messwerte | gepaarter t-Test |
| Dieselben Personen zweimal, Ränge oder schiefe Werte | Wilcoxon-Test |
| Mehr als zwei Gruppen | einfaktorielle ANOVA. Sie sagt, *dass* sich Gruppen unterscheiden, nicht welche |
| Eine Gruppe gegen einen festen Wert, z. B. gegen 0 | Einstichproben-t-Test |
| Zwei Merkmale mit Kategorien, z. B. Gruppe und ja/nein | Chi-Quadrat-Test |
| Passen die Fragen einer Skala zusammen? | Cronbachs Alpha |

Jeder Test braucht **eine Zeile pro Person**. Mehrere Tests in einer Analyse erhöhen die Gefahr eines Zufallstreffers. Der Baukasten weist Sie darauf hin.

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| Unter einem Baustein steht eine rote Meldung | Sie sagt, was fehlt, meist eine Auswahl. Die Bausteine darunter warten so lange. |
| „Die Spalte … gibt es hier nicht mehr“ | Ein Baustein darüber hat sie entfernt oder umbenannt. Wählen Sie die Spalte neu oder ändern Sie den Baustein darüber. |
| Die Tabelle ist leer | Hat die Studie schon Sitzungen? Filtert ein Baustein zu streng? |
| „Die zweite Tabelle hat … mehrere Zeilen“ beim Verbinden | Wählen Sie für die zweite Tabelle einen Termin. Oder tauschen Sie die Tabellen: die Messung als *Daten*, der Fragebogen kommt dazu. |
| Sie wollen die Analyse einer anderen Person ändern | Das kann nur, wer sie angelegt hat. Mit **Als eigene Kopie speichern** bekommen Sie eine eigene. |

Ausführlich: Handbuch, Kapitel 7a (Taste **F1** im Analysebaukasten).
