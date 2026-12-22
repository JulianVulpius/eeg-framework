# Add-ons mit KI erstellen – kurze Anleitung

## Was ist ein Add-on?

Ein Add-on ist ein **zusätzlicher Baustein** für den Analyse-Baukasten: eine einzige Datei, die eine KI schreibt. Sie beschreiben in normalen Worten, was Sie brauchen; programmieren müssen Sie nicht.

Drei Arten:

- **Baustein:** rechnet mit einer Tabelle, z. B. eine neue Spalte.
- **Liest Dateien ein:** macht aus Dateien eines anderen Programms eine Tabelle, z. B. aus LabChart.
- **Liest Aufnahmen:** rechnet mit den Messwerten Ihrer EEG- oder Pulsaufnahmen. Dafür gibt es eine eigene Anleitung: **Add-ons für Aufnahmen**.

**Sie brauchen:**

- das EEG Framework
- eine KI Ihrer Wahl, z. B. ChatGPT, Gemini, Copilot, Claude oder die KI Ihrer Hochschule
- etwa 10 Minuten

## Ein fertiges Add-on hinzufügen und nutzen

1. Im Menü **Analyse-Baukasten** öffnen und nach unten zu **Add-ons** gehen.
2. Bei **Beispiele** ein Add-on anklicken, z. B. *Prozent vom Maximum* – oder eine Add-on-Datei von jemand anderem mit **Add-on-Datei hochladen** hinzufügen. Es steht danach in der Liste.
3. Eine Analyse öffnen und auf **+ Baustein hinzufügen** klicken. Die Add-ons stehen in der Auswahl ganz unten, mit gestricheltem Rand.
4. Das Add-on anklicken und einstellen, z. B. die Spalte wählen. Darunter erscheint das Ergebnis.

Ein Add-on, das **Dateien einliest**, wählen Sie im ersten Baustein *Daten*: Art *Datei mit einem Add-on einlesen*, dann **Dateien wählen und einlesen**.

## Ein eigenes Add-on mit KI erstellen

Im Analyse-Baukasten bei **Add-ons**: **Add-on mit KI erstellen**. Der Assistent hat vier Schritte.

**1. Beschreiben**

- Wählen, was das Add-on tun soll: *Mit einer Tabelle rechnen* oder *Dateien einlesen*.
- In das Feld schreiben, was Sie brauchen. Die Beispiele zum Anklicken zeigen, wie genau das sein sollte.
- Bei Dateien: die ersten Zeilen einer solchen Datei einfügen. Vorher Namen und persönliche Daten ersetzen, z. B. durch „P-001“.

**2. KI fragen**

- Auf **Auftrag für die KI kopieren** klicken.
- Die KI in einem neuen Fenster öffnen, den Auftrag einfügen (Strg+V) und absenden.
- Die KI antwortet mit einem langen Stück Code. Die ganze Antwort kopieren.

**3. Antwort einfügen**

- Zurück im Assistenten die Antwort einfügen (Strg+V). Text der KI davor oder danach stört nicht.
- Die App prüft sofort. Steht dort **Add-on erkannt** mit einem grünen Haken, geht es weiter.

**4. Ausprobieren und speichern**

- Die App probiert das Add-on an einer kleinen Beispiel-Tabelle aus (bei Dateien: an Ihrer Datei) und zeigt das Ergebnis.
- Passt es, auf **Add-on speichern** klicken. Das Add-on steht danach in der Liste und in jeder Analyse.

Üben ohne echte KI: in Schritt 3 **Beispiel-Antwort einfügen (zum Üben)**.

## Gut beschreiben

Drei Angaben machen die Beschreibung genau:

1. **Was kommt hinein?** Welche Spalten oder welche Dateien?
2. **Was soll herauskommen?** Eine neue Spalte? Eine Zeile pro Datei?
3. **Ein Beispiel mit Zahlen:** „vorher 50, nachher 60 ergibt 20“.

Sagen Sie auch, was mit leeren Feldern passieren soll und was einstellbar sein soll.

| Zu ungenau | Besser |
| --- | --- |
| „Rechne die Veränderung aus.“ | „Ich wähle zwei Spalten mit Zahlen: vorher und nachher. Rechne für jede Zeile aus, um wie viel Prozent sich der Wert geändert hat. Beispiel: vorher 50, nachher 60 ergibt 20. Fehlt ein Wert, bleibt das Feld leer.“ |
| „Lies meine Pulsdaten ein.“ | „Lies CSV-Dateien ein. Jede Datei hat eine Kopfzeile und die Spalten Zeit und Puls, getrennt durch Semikolon. Gib pro Datei eine Zeile aus: Dateiname, Anzahl der Werte, mittlerer, höchster und niedrigster Puls.“ |

**Wichtig:** In die KI gehören nur der Auftrag und höchstens ein paar unverfängliche Beispielzeilen. Keine Forschungsdaten, keine Namen von Probanden.

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| Die App meldet in Schritt 3 ein Problem | Auf **Problem für die KI kopieren** klicken, das in die KI einfügen und absenden. Die neue Antwort wieder einfügen. |
| Das Ausprobieren in Schritt 4 schlägt fehl | Genauso: Problem kopieren, der KI zurückgeben, neue Antwort in Schritt 3 einfügen. |
| Das Add-on rechnet etwas anderes als gewollt | Der KI schreiben, was falsch ist, am besten mit einem Zahlenbeispiel. Oder die Beschreibung in Schritt 1 genauer fassen. |
| Die KI antwortet mit Erklärungen statt Code | Schreiben: „Antworte nur mit der vollständigen HTML-Datei.“ |
| Das Kopieren klappt nicht | Im Assistenten auf **Auftrag ansehen** klicken, den Text markieren (Strg+A) und kopieren (Strg+C). |
| Das Add-on soll wieder weg | In der Liste der Add-ons auf **Löschen** klicken. Das geht nur bei eigenen Add-ons. |

**Ist das sicher?** Ein Add-on läuft abgeschottet im Browser. Es hat kein Internet und sieht nur die Tabelle oder Datei, die Sie ihm geben. Die App prüft jede Datei, bevor sie gespeichert wird.

Ausführlich: Handbuch, Kapitel 7a (Taste **F1** im Analyse-Baukasten) und `docs/addons.md` auf der Seite des Projekts (https://github.com/JulianVulpius/eeg-framework).
