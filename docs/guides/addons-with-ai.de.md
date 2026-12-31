# Add-ons mit KI erstellen

## Was ist ein Add-on?

Ein Add-on ist ein **zusätzlicher Baustein** für den Analysebaukasten. Es besteht aus einer einzigen Datei, und die schreibt eine KI für Sie. Sie beschreiben in normalen Worten, was Sie brauchen. Programmieren müssen Sie nicht.

Es gibt drei Arten:

- **Baustein:** rechnet mit einer Tabelle und ergänzt z. B. eine neue Spalte.
- **Liest Dateien ein:** macht aus Dateien eines anderen Programms eine Tabelle, z. B. aus LabChart.
- **Liest Aufnahmen:** rechnet mit den Messwerten Ihrer EEG- oder Pulsaufnahmen. Dafür gibt es eine eigene Anleitung: **Add-ons für Aufnahmen**.

**Sie brauchen:**

- das EEG Framework
- eine KI Ihrer Wahl, z. B. ChatGPT, Gemini, Copilot, Claude oder die KI Ihrer Hochschule
- etwa 10 Minuten

## Ein fertiges Add-on hinzufügen

1. Öffnen Sie im Menü den **Analysebaukasten** und gehen Sie nach unten zu **Add-ons**.
2. Klicken Sie bei **Beispiele** auf ein Add-on, z. B. *Prozent vom Maximum*. Hat Ihnen jemand eine Add-on-Datei gegeben, nehmen Sie **Add-on-Datei hochladen**. Danach steht das Add-on in der Liste.
3. Öffnen Sie eine Analyse und klicken Sie auf **+ Baustein hinzufügen**. Die Add-ons stehen in der Auswahl ganz unten und haben einen gestrichelten Rand.
4. Klicken Sie das Add-on an und stellen Sie es ein, z. B. welche Spalte es nehmen soll. Darunter erscheint das Ergebnis.

Ein Add-on, das **Dateien einliest**, wählen Sie im ersten Baustein *Daten*. Stellen Sie dort die Art *Datei mit einem Add-on einlesen* ein und wählen Sie daneben das Add-on. Dann erscheint der Knopf **Dateien wählen und einlesen**.

## Ein eigenes Add-on mit KI erstellen

Klicken Sie im Analysebaukasten bei **Add-ons** auf **Add-on mit KI erstellen**. Der Assistent führt Sie durch vier Schritte.

**1. Beschreiben**

- Wählen Sie, was das Add-on tun soll: *Mit einer Tabelle rechnen*, *Dateien einlesen* oder *Aufnahmen auswerten*.
- Schreiben Sie in das Feld, was Sie brauchen. Die Beispiele zum Anklicken zeigen, wie genau das sein sollte.
- Soll es Dateien einlesen, fügen Sie die ersten Zeilen einer solchen Datei ein. Ersetzen Sie vorher Namen und persönliche Daten, z. B. durch „P-001“.

**2. KI fragen**

- Klicken Sie auf **Auftrag für die KI kopieren**.
- Öffnen Sie die KI in einem neuen Fenster, fügen Sie den Auftrag ein (Strg+V) und senden Sie ihn ab.
- Die KI antwortet mit einem langen Stück Code. Kopieren Sie die ganze Antwort.

**3. Antwort einfügen**

- Fügen Sie die Antwort im Assistenten ein (Strg+V). Text der KI davor oder danach stört nicht.
- Die App prüft sie sofort. Steht dort **Add-on erkannt** mit einem grünen Haken, geht es weiter.

**4. Ausprobieren und speichern**

- Die App probiert das Add-on an einer kleinen Beispieltabelle aus (bei Dateien an Ihrer Datei) und zeigt das Ergebnis.
- Passt es, klicken Sie auf **Add-on speichern**. Danach steht es in der Liste und in jeder Analyse zur Verfügung.

Zum Üben brauchen Sie keine echte KI: Klicken Sie in Schritt 3 auf **Beispielantwort einfügen (zum Üben)**.

## So beschreiben Sie es gut

Drei Angaben machen die Beschreibung genau:

1. **Was kommt hinein?** Welche Spalten oder welche Dateien?
2. **Was soll herauskommen?** Eine neue Spalte? Eine Zeile pro Datei?
3. **Ein Beispiel mit Zahlen:** „vorher 50, nachher 60 ergibt 20“.

Sagen Sie auch, was mit leeren Feldern passieren soll und was man einstellen kann.

| Zu ungenau | Besser |
| --- | --- |
| „Rechne die Veränderung aus.“ | „Ich wähle zwei Spalten mit Zahlen: vorher und nachher. Rechne für jede Zeile aus, um wie viel Prozent sich der Wert geändert hat. Beispiel: vorher 50, nachher 60 ergibt 20. Fehlt ein Wert, bleibt das Feld leer.“ |
| „Lies meine Pulsdaten ein.“ | „Lies CSV-Dateien ein. Jede Datei hat eine Kopfzeile und die Spalten Zeit und Puls, getrennt durch Semikolon. Gib pro Datei eine Zeile aus: Dateiname, Anzahl der Werte, mittlerer, höchster und niedrigster Puls.“ |

**Wichtig:** Geben Sie der KI nur den Auftrag und höchstens ein paar harmlose Beispielzeilen. Forschungsdaten und Namen von Probanden gehören nicht hinein.

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| Die App meldet in Schritt 3 ein Problem | Klicken Sie auf **Problem für die KI kopieren**, fügen Sie es in die KI ein und senden Sie es ab. Fügen Sie dann die neue Antwort ein. |
| Das Ausprobieren in Schritt 4 schlägt fehl | Gehen Sie genauso vor: Problem kopieren, der KI geben, neue Antwort in Schritt 3 einfügen. |
| Das Add-on rechnet nicht, was Sie wollten | Schreiben Sie der KI, was falsch ist, am besten mit einem Zahlenbeispiel. Oder beschreiben Sie es in Schritt 1 genauer. |
| Die KI antwortet mit Erklärungen statt Code | Schreiben Sie: „Antworte nur mit der vollständigen HTML-Datei.“ |
| Das Kopieren klappt nicht | Klicken Sie im Assistenten auf **Auftrag ansehen**, markieren Sie den Text (Strg+A) und kopieren Sie ihn (Strg+C). |
| Sie möchten das Add-on wieder entfernen | Klicken Sie in der Liste der Add-ons auf **Löschen**. Add-ons anderer Personen löscht nur, wer beim Recht *Analysebaukasten* die Stufe *Löschen* hat. |

**Ist das sicher?** Ein Add-on läuft abgeschottet im Browser. Es hat kein Internet und sieht nur die Tabelle oder Datei, die Sie ihm geben. Außerdem prüft die App jede Datei, bevor sie gespeichert wird.

Ausführlich: Handbuch, Kapitel 7a (Taste **F1** im Analysebaukasten) und `docs/addons.de.md` auf der Seite des Projekts ([https://github.com/JulianVulpius/eeg-framework](https://github.com/JulianVulpius/eeg-framework)).
