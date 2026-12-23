# Was das EEG Framework kann

English: [FEATURES.md](FEATURES.md)

Das EEG Framework begleitet eine Laborstudie vom Plan bis zu den ausgewerteten Daten. Es läuft auf einem
Windows-Rechner, braucht weder Server noch Internet und kostet nichts. Diese Seite zeigt, was Sie damit tun können,
geordnet nach Aufgaben. Kursiv steht jeweils, wo Sie die Seite im Menü finden. Die einzelnen Schritte erklären das
[Handbuch](HANDBUCH.md) und die Rundgänge im Programm.

## Eine Studie planen

*Vorbereiten → Studien*

Zu einer Studie gehören ihre Gruppen, Termine, Probanden und Geräte. Jede Gruppe durchläuft ihre Termine in einer
festen Reihenfolge. So können zwei Gruppen dieselben Teile in anderer Reihenfolge sehen. Eine Studie lässt sich ohne
Probanden und Sitzungen kopieren, z. B. für einen Pilotversuch oder eine Folgestudie. Probanden legen Sie alle auf
einmal an. Auf Wunsch verteilt das Programm sie zufällig und gleichmäßig auf die Gruppen.

![Der Aufbau einer Studie: jede Spalte eine Gruppe](bilder/de/studie.png)

## Einen Termin aus fertigen Teilen bauen

*Vorbereiten → Termine*

Ein Termin ist die Folge von Seiten, die ein Proband an einem Stück durchläuft. Eine Seite besteht aus Bausteinen:
Text, Fragebogen, Präsentation, Bilder, Ton oder Video, Dokument mit Lesebestätigung, Geräte-Setup, Upload einer
Aufnahme oder eine eigene Aufgabe. Während Sie bauen, sehen Sie rechts sofort, was der Proband sieht. Fertige
Fragebögen, Texte, Marker und zwei vollständige Experimente übernehmen Sie mit **Aus Vorlage …**.

Derselbe Fragebogen kann vorher und nachher auf einer Seite stehen, das Programm speichert beide Antworten getrennt.
Eine Frage lässt sich so einstellen, dass sie nur nach einer passenden Antwort erscheint.

![Ein Termin mit seinen Seiten und der Ansicht der Probanden](bilder/de/termin-aufbauen.png)

## Eine Sitzung durchführen

*Durchführen → Sitzungen*

Sie wählen Studie und Proband, der nächste Termin steht schon da. Das Programm führt dann Seite für Seite durch die
Sitzung, ohne Menü und mit einem Balken für den Fortschritt. Es speichert die Antworten bei jedem Seitenwechsel. Eine
unterbrochene Sitzung geht mit *Fortsetzen* an derselben Stelle weiter. Im Probandenmodus lässt sich das Fenster nur mit
PIN oder Passwort verlassen.

![Die Seite Sitzungen](bilder/de/sitzung-starten.png)

## Stimuli zeigen und Marker setzen

*Durchführen → Präsentation*

Die Präsentation spielt eine Playlist aus Bildern, Tönen und Videos ab. Zu jedem Stimulus sendet sie einen Marker an die
EEG-Aufnahme. Vor dem Start zeigt eine Vorprüfung, was noch fehlt. Die Seite ist am Anfang aufgeräumt. Signale, Marker,
Ablauf und Protokoll öffnen Sie bei Bedarf daneben. Bei zwei Bildschirmen bekommt der Proband ein eigenes Fenster, das
nur die Stimuli zeigt.

Den Ablauf legen Sie einmal beim Planen fest, z. B. Pausen, Übergangsmarker oder eine gemischte Reihenfolge für jede
Sitzung. In der Präsentation ist er dann gesperrt. Weicht eine Sitzung doch einmal ab, steht das im Bericht.

![Präsentation mit Bühne, Filmstreifen und Fenstern](bilder/de/praesentation.png)

## EEG und Puls aufnehmen

*Durchführen → Geräte & Aufnahme*

Was aufgenommen wird, wählen Sie in der Präsentation. Auch mehreres zugleich ist möglich:

* **Einfach:** Der Unicorn Recorder nimmt das EEG auf und empfängt die Marker. Den Puls einer Uhr zeigt das Programm
  live und speichert ihn mit der Sitzung.
* **Ohne EEG:** Aufgenommen werden nur Puls und Marker.
* **Alles in einer Datei:** Mit LSL und LabRecorder landen EEG, Marker und weitere Geräte in einer XDF-Datei mit
  gemeinsamer Zeit. LabRecorder kommt mit dem Setup, und das Programm startet und stoppt ihn.

Aufnahmen des Unicorn Recorders (CSV und BDF) und EDF-Dateien anderer Geräte liest das Programm nach dem Hochladen
selbst. Jedes Gerät, das über LSL sendet, sehen Sie mit einem Klick live.

![Geräte & Aufnahme mit dem Puls der letzten Minuten](bilder/de/puls-live.png)

## Probanden am Handy oder zu Hause antworten lassen

*Durchführen → Sitzungen* und *Durchführen → Fragebogen für zu Hause*

**Am eigenen Handy:** Eine Einladung mit QR-Code öffnet genau einen Fragebogen, ohne Konto. Mit der Selbstanmeldung
scannt eine ganze Gruppe denselben QR-Code, willigt ein und wartet, bis das Team sie annimmt.

**Zu Hause:** Das Programm erstellt eine Datei mit dem Fragebogen eines Termins, und Sie schicken sie per E-Mail. Der
Proband füllt sie im Browser aus, ohne Konto und ohne Internet, und schickt eine Antwortdatei zurück. Das Programm
liest die Antwort in die Sitzung ein. In der Datei steht nur die Kennung des Probanden, nie der Name.

![Fragebogen für zu Hause](bilder/de/fragebogen-zu-hause.png)

## Jede Sitzung ansehen

*Durchführen → Sitzungen*

Die Liste zeigt, welche Sitzungen angefangen sind, wer als Nächstes dran ist und was abgeschlossen ist. Zu jeder sehen
Sie ausgefüllte Seiten, Aufnahmen und Probleme. Von hier öffnen und drucken Sie den Bericht einer Sitzung, eines
Probanden oder eines Termins.

![Der Bericht einer Sitzung](bilder/de/bericht.png)

## Sehen, wie die Studie läuft

*Auswerten → Studienauswertung*

Hier sehen Sie den Fortschritt je Proband und Termin. Zu jeder Frage gibt es Anzahl der Antworten, Mittelwert, Streuung
und Verteilung je Gruppe und Termin, zu den Messungen den mittleren Puls oder die EEG-Bandleistung je Stimulus. Jede
Tabelle lässt sich als CSV speichern.

![Studienauswertung: Fortschritt](bilder/de/auswertung.png)

## Eine eigene Analyse bauen

*Auswerten → Analysebaukasten*

Eine Analyse entsteht aus Bausteinen, von oben nach unten: Daten holen, filtern, rechnen, zusammenfassen, zwei Tabellen
verbinden, ein Diagramm zeichnen, einen Test rechnen. Unter jedem Baustein zeigt eine kleine Tabelle das Ergebnis. An
Tests gibt es t-Tests, Rangtests, einfaktorielle ANOVA, Chi-Quadrat-Test und Cronbachs Alpha. Alles Weitere rechnen Sie
mit der CSV-Datei in JASP, R oder SPSS. **Als Bericht speichern** legt die ganze Analyse in eine Datei.

Was der Baukasten nicht kann, übernehmen Add-ons. Auch eine KI kann sie für Sie schreiben. Add-ons rechnen mit
einer Tabelle, mit Dateien anderer Programme oder mit den Aufnahmen selbst, z. B. für die P300 oder die
Herzratenvariabilität. Auf Wunsch nutzen sie Python mit MNE, SciPy und NeuroKit2
([Add-ons für Aufnahmen](anleitungen/aufnahmen-auswerten.de.md)).

![Eine Analyse im Baukasten](bilder/de/analyse-baukasten.png)

## Die Daten mitnehmen

*Auswerten → Export* und *Auswerten → Daten importieren*

Der Export ist eine ZIP-Datei mit den Antworten als CSV, den Geräte-Setups, den Aufnahmen und auf Wunsch einem
BIDS-Datensatz. Namen und Geburtsdaten enthält er nicht. Der Import liest Probandenlisten und Antworten aus CSV oder
Excel. Bevor er etwas speichert, zeigt er für jede Zeile, was passieren würde.

## Festlegen, wer was darf

*Verwaltung → Konten & Rollen*

Jedes Konto hat eine Rolle, und jede Rolle hat Rechte je Bereich. Eine Studienrolle gilt nur für eine Studie. Auch
Probanden können ein Konto bekommen. Es zeigt nur ihre eigenen Termine und Daten.

Eine Rolle kann beim Anmelden einen zweiten Faktor verlangen, also einen Code aus einer kostenlosen App auf dem Handy.
Sie kann die Anmeldung auch auf das Labornetz beschränken. Die Anmeldung mit dem Hochschulkonto (Shibboleth) ist
vorbereitet.

![Rollen und ihre Rechte](bilder/de/rollen.png)

## Die Daten sichern

*Verwaltung → Sicherungen*

Alle Daten bleiben auf dem Rechner, in einem einzigen Datenordner. Das Programm sichert sie beim Start (normalerweise
einmal am Tag) und vor jedem Update. Zurückspielen können Sie eine Sicherung auf derselben Seite.

## Mit mehreren Laborrechnern arbeiten

*Verwaltung → Server & Rechner*

Normalerweise arbeitet jeder Rechner für sich. Mit einem Server im selben Netz teilen sich mehrere Laborrechner
Studien, Probanden und Sitzungen. Der Server ist ein Laptop im Labor oder ein Rechner der Hochschule mit der kostenlosen
Datenbank PostgreSQL. Vorhandene Daten ziehen mit um, und jeder Rechner kann später wieder allein arbeiten.

## Das Programm lernen

Die Startseite zeigt die Schritte einer Studie und den nächsten davon. Im Hilfemenü (**?**) finden Sie Rundgänge, die auf
die echten Knöpfe zeigen, kurze Anleitungen von ein bis zwei Seiten und das Handbuch. **F1** öffnet die Hilfe zur
aktuellen Seite. Das Programm und alle Hilfetexte gibt es auf Deutsch und Englisch.

![Die Startseite mit dem Wegweiser](bilder/de/startseite.png)

## Was es nicht kann

* Es läuft nur unter Windows 10 und 11.
* Es unterstützt das g.tec Unicorn und Smartwatches. Andere EEG-Geräte funktionieren nur, wenn sie über LSL senden.
* Es bereinigt keine EEG-Daten. Die Bandleistung ist ein grober Überblick ohne Filter und ohne Entfernung von
  Artefakten.
* Es hat keine Cloud und ist aus dem Internet nicht erreichbar. Tablets und weitere Laborrechner arbeiten im selben Netz.
