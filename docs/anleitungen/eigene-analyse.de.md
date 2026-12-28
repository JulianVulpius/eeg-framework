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

Zum Üben gibt es den Rundgang **Eigene Analyse bauen** (**?** oben rechts → *Rundgänge*). Ohne eigene Messung nehmen Sie die drei Übungsvorlagen mit erfundenen Daten unter **Neue Analyse**: *Übung: Fragebogen und Messung verbinden*, *Übung: Alpha bei geschlossenen Augen* und *Übung: Reize vergleichen*. Im letzten Baustein *Test* wählen Sie die Spalten selbst.

## Die Bausteine

**+ Baustein hinzufügen** zeigt alle Bausteine mit einem Satz, was sie tun. ↑ und ↓ ändern die Reihenfolge, das Kreuz entfernt einen Baustein. Einzelheiten zu jedem Baustein: Handbuch, Kapitel 7a.

## Häufige Aufgaben

**Einen Skalenwert berechnen.** Nehmen Sie den Baustein *Neue Spalte berechnen* mit der Rechnung *Mittelwert mehrerer Spalten* und kreuzen Sie die Fragen der Skala an. Fehlt eine Antwort, bleibt der Wert leer. Soll er trotzdem berechnet werden, tragen Sie ein, wie viele Antworten mindestens da sein müssen.

**Fragebogen und Messung zusammenbringen.** Wählen Sie als *Daten* die Herzfrequenz oder das EEG. Holen Sie dann im Baustein *Verbinden* den Fragebogen als zweite Tabelle dazu. Die App verbindet beide über die Sitzung.

**Verteilungen vergleichen.** Nehmen Sie den Baustein *Diagramm* mit der Art *Boxplot*. Er braucht die einzelnen Zeilen und gehört deshalb vor das Zusammenfassen.

**Einen Zusammenhang zeigen.** Nehmen Sie den Baustein *Diagramm* mit der Art *Punktwolke* und wählen Sie zwei Spalten mit Zahlen. Darunter steht die Korrelation r. Nahe 0 gibt es keinen geradlinigen Zusammenhang, nahe 1 oder −1 einen starken. Was die Ursache ist, sagt sie nicht.

**Zwei Gruppen vergleichen.** Wählen Sie im Baustein *Test* den Wert und die Spalte mit den Gruppen. Der Test braucht verschiedene Personen in beiden Gruppen und eine Zeile pro Person. Bei mehreren Zeilen pro Person kommt vorher *Zusammenfassen*. Das Ergebnis steht als ganzer Satz da, mit p und der Effektstärke d.

**Dieselben Personen in zwei Bedingungen vergleichen.** Erst *Zusammenfassen* pro Person und Bedingung, dann *Umformen → Breit* (eine Spalte je Bedingung), dann *Test → Dieselben Personen zweimal*. So rechnet auch die Vorlage *Alpha bei geschlossenen Augen*.

**Störungen auslassen.** Tragen Sie im Baustein *Daten* (EEG) bei *Störungen auslassen* das Wort der Marker ein, z. B. „Störung“. Die Zeit von einem solchen Marker bis zum nächsten mit „Ende“ zählt dann nicht mit. Die passenden Tasten bringt die Vorlage *Marker mit Störungen* mit.

## Welcher Test passt?

| Die Frage | Test |
| --- | --- |
| Zwei Gruppen verschiedener Personen, Messwerte | Welch-t-Test |
| Zwei Gruppen verschiedener Personen, aber Ränge, kurze Skalen oder schiefe Werte | Mann-Whitney-U-Test |
| Dieselben Personen zweimal, Messwerte | gepaarter t-Test |
| Dieselben Personen zweimal, Ränge oder schiefe Werte | Wilcoxon-Test |
| Mehr als zwei Gruppen verschiedener Personen | einfaktorielle ANOVA. Sie sagt, *dass* sich Gruppen unterscheiden, nicht welche |
| Dieselben Personen mehr als zweimal | je zwei Bedingungen vergleichen oder mit der CSV-Datei in JASP, R oder SPSS (Messwiederholung) |
| Eine Gruppe gegen einen festen Wert, z. B. gegen 0 | Einstichproben-t-Test |
| Zwei Merkmale mit Kategorien, z. B. Gruppe und ja/nein | Chi-Quadrat-Test |
| Passen die Fragen einer Skala zusammen? | Cronbachs Alpha |

Jeder Test braucht **eine Zeile pro Person**. Mehrere Tests in einer Analyse erhöhen die Gefahr eines Zufallstreffers. Der Baukasten weist Sie auf beides hin, und auch darauf, wenn dieselben Personen in mehreren Gruppen stehen.

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| Unter einem Baustein steht eine rote Meldung | Sie sagt, was fehlt, meist eine Auswahl. Die Bausteine darunter warten so lange. |
| „Die Spalte … gibt es hier nicht mehr“ | Ein Baustein darüber hat sie entfernt oder umbenannt. Wählen Sie die Spalte neu oder ändern Sie den Baustein darüber. |
| Die Tabelle ist leer | Hat die Studie schon Sitzungen? Filtert ein Baustein zu streng? |
| „Die zweite Tabelle hat … mehrere Zeilen“ beim Verbinden | Wählen Sie für die zweite Tabelle einen Termin. Oder tauschen Sie die Tabellen: die Messung als *Daten*, der Fragebogen kommt dazu. |
| Sie wollen die Analyse einer anderen Person ändern | Das kann nur, wer sie angelegt hat oder die Stufe *Löschen* hat. Mit **Als eigene Kopie speichern** bekommen Sie eine eigene. |

Ausführlich: Handbuch, Kapitel 7a (Taste **F1** im Analysebaukasten).
