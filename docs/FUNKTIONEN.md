# Was das EEG Framework kann

English: [FEATURES.md](FEATURES.md)

Das EEG Framework führt eine Laborstudie vom Plan bis zu den ausgewerteten Daten. Es läuft auf einem
Windows-Rechner, braucht keinen Server und kein Internet und kostet nichts. Diese Seite nennt, was Sie damit tun
können, geordnet nach Aufgaben. Der Menüpfad jeder Aufgabe steht kursiv. Jeden Schritt erklären das
[Handbuch](HANDBUCH.md) und die Rundgänge im Programm.

## Eine Studie planen

*Vorbereiten → Studien*

Eine Studie enthält ihre Gruppen, Termine, Probanden und Geräte. Jede Gruppe durchläuft ihre Termine in fester
Reihenfolge; so sehen zwei Gruppen dieselben Teile in anderer Reihenfolge. Eine Studie lässt sich ohne Probanden
und Sitzungen kopieren, z. B. für einen Pilotversuch oder eine Folgestudie. Probanden legen Sie auf einmal an, so viele
Sie brauchen; das Programm verteilt sie auf Wunsch zufällig und gleichmäßig auf die Gruppen.

![Der Aufbau einer Studie: jede Spalte eine Gruppe](bilder/de/studie.png)

## Einen Termin aus fertigen Teilen bauen

*Vorbereiten → Termine*

Ein Termin ist die Folge von Seiten, die ein Proband an einem Stück durchläuft. Eine Seite besteht aus Bausteinen:
Text, Fragebogen, Präsentation, Bild, Ton oder Video, ein Dokument mit Lesebestätigung, das Geräte-Setup, der Upload
einer Aufnahme oder eine eigene Aufgabe. Beim Bauen steht rechts sofort, was der Proband sieht. Fertige Fragebögen, Texte, Marker-Sätze und zwei vollständige Experimente
übernehmen Sie mit **Aus Vorlage …**.

![Ein Termin mit seinen Seiten und der Ansicht der Probanden](bilder/de/termin-aufbauen.png)

## Eine Sitzung durchführen

*Durchführen → Sitzungen*

Studie und Proband wählen, der nächste Termin steht schon da. Das Programm führt dann Seite für Seite durch die
Sitzung, ohne Menü und mit einem Balken für den Fortschritt. Antworten werden bei jedem Seitenwechsel gespeichert, und
eine unterbrochene Sitzung geht mit *Fortsetzen* an derselben Stelle weiter. Im Probandenmodus lässt sich das Fenster
nur mit PIN oder Passwort verlassen.

![Die Seite Sitzungen](bilder/de/sitzung-starten.png)

## Stimuli zeigen und Marker setzen

*Durchführen → Präsentation*

Die Präsentation spielt eine Playlist aus Bildern, Tönen und Videos ab und sendet zu jedem Stimulus einen Marker
an die EEG-Aufnahme. Eine Vorprüfung nennt vor dem Start, was noch fehlt. Die Seite ist am Anfang aufgeräumt; Signale,
Marker, Ablauf und Protokoll öffnen Sie bei Bedarf daneben. Mit zwei Bildschirmen bekommt der Proband ein eigenes
Fenster, in dem nur die Stimuli stehen.

![Präsentation mit Bühne, Filmstreifen und Fenstern](bilder/de/praesentation.png)

## EEG und Puls aufnehmen

*Durchführen → Geräte & Aufnahme*

Was aufgenommen wird, wählen Sie in der Präsentation. Es geht auch mehreres zugleich:

* Einfach: Der Unicorn Recorder nimmt das EEG auf und empfängt die Marker; der Puls einer Uhr wird live gezeigt
  und mit der Sitzung gespeichert.
* Nur Puls und Marker, ganz ohne EEG.
* Alles in einer Datei: Mit LSL und LabRecorder landen EEG, Marker und weitere Geräte in einer XDF-Datei mit
  gemeinsamer Zeitbasis. Das Setup installiert LabRecorder, und das Programm startet und stoppt ihn.

![Geräte & Aufnahme mit dem Puls der letzten Minuten](bilder/de/puls-live.png)

## Probanden zu Hause antworten lassen

*Durchführen → Fragebogen für zu Hause*

Das Programm erstellt eine Datei mit dem Fragebogen eines Termins. Sie schicken sie per E-Mail, der Proband füllt
sie im Browser aus, ohne Konto und ohne Internet, und schickt eine Antwortdatei zurück. Das Programm liest die
Antwort in die Sitzung ein. In der Datei steht die Kennung des Probanden, nie der Name.

![Fragebogen für zu Hause](bilder/de/fragebogen-zu-hause.png)

## Jede Sitzung ansehen

*Durchführen → Sitzungen*

Unter dem Start steht die Liste: was angefangen ist, wer als Nächstes dran ist und was abgeschlossen ist, jeweils mit
ausgefüllten Seiten, Aufnahmen und Problemen. Von dort öffnen Sie den
Bericht einer Sitzung, eines Probanden oder eines Termins und drucken ihn.

![Der Bericht einer Sitzung](bilder/de/bericht.png)

## Sehen, wie die Studie läuft

*Auswerten → Studienauswertung*

Fortschritt je Proband und Termin; zu jeder Frage Anzahl der Antworten, Mittelwert, Streuung und Verteilung je
Gruppe und Termin; mittlerer Puls oder EEG-Bandleistung je Stimulus. Jede Tabelle lässt sich als CSV speichern.

![Studienauswertung: Fortschritt](bilder/de/auswertung.png)

## Eine eigene Analyse bauen

*Auswerten → Analyse-Baukasten*

Eine Analyse entsteht aus Bausteinen, von oben nach unten: Daten holen, filtern, rechnen, zusammenfassen, zwei
Tabellen verbinden, ein Diagramm zeichnen, einen Test rechnen. Unter jedem Baustein zeigt eine kleine Tabelle das
Ergebnis. Vorhandene Tests: t-Tests, Rangtests, einfaktorielle ANOVA, Chi-Quadrat-Test und Cronbachs Alpha. Alles
Weitere rechnen Sie mit der CSV-Datei in JASP, R oder SPSS. **Als Bericht speichern** legt die ganze Analyse in
eine Datei.

Was der Baukasten nicht kann, bringen Add-ons mit – auch von einer KI geschrieben. Sie rechnen mit einer Tabelle, mit
Dateien anderer Programme oder mit den Aufnahmen selbst, z. B. für die P300 oder die Herzratenvariabilität. Wer möchte,
holt Python mit MNE, SciPy und NeuroKit2 dazu ([Add-ons für Aufnahmen](anleitungen/aufnahmen-auswerten.de.md)).

![Eine Analyse im Baukasten](bilder/de/analyse-baukasten.png)

## Die Daten mitnehmen

*Auswerten → Export* und *Auswerten → Daten importieren*

Der Export ist eine ZIP-Datei mit den Antworten als CSV, den Geräte-Setups, den Aufnahmen und auf Wunsch einem
BIDS-Datensatz. Er enthält keine Namen und kein Geburtsdatum. Der Import liest Probandenlisten und Antworten aus
CSV oder Excel und zeigt für jede Zeile, was passieren würde, bevor etwas gespeichert wird.

## Festlegen, wer was darf

*Verwaltung → Konten & Rollen*

Jedes Konto hat eine Rolle, und jede Rolle hat Rechte je Bereich. Eine Studienrolle gibt Rechte nur für eine
Studie. Probanden können ein Konto bekommen, das nur ihre eigenen Termine und Daten zeigt. Für einen einzelnen
Fragebogen reicht eine Einladung mit QR-Code fürs eigene Handy, ohne Konto. Mit der Selbstanmeldung scannt eine ganze
Gruppe denselben QR-Code, willigt ein und wartet, bis das Team sie annimmt.

Eine Rolle kann beim Anmelden einen zweiten Faktor verlangen, einen Code aus einer kostenlosen App auf dem Handy. Sie
kann die Anmeldung auch auf das Labornetz beschränken. Die Anmeldung mit dem Hochschul-Konto (Shibboleth) ist
vorbereitet.

![Rollen und ihre Rechte](bilder/de/rollen.png)

## Die Daten sichern

*Verwaltung → Sicherungen*

Alle Daten bleiben auf dem Rechner, in einem Datenordner. Das Programm sichert beim Start, in der Voreinstellung
einmal am Tag, und vor jedem Update. Eine Sicherung spielen Sie auf derselben Seite zurück.

## Mit mehreren Laborrechnern arbeiten

*Verwaltung → Server & Rechner*

Jeder Rechner kann allein arbeiten. Mit einem Server im selben Netz teilen sich mehrere Laborrechner Studien, Probanden
und Sitzungen. Der Server ist ein eigener Laptop im Labor oder ein Server der Hochschule mit der kostenlosen Datenbank
PostgreSQL. Vorhandene Daten ziehen mit um, und jeder Rechner kann später wieder allein arbeiten.

## Das Programm lernen

Die Startseite zeigt die Schritte einer Studie und markiert den nächsten. Das Hilfe-Menü (**?**) enthält
Rundgänge, die auf die echten Knöpfe zeigen, kurze Anleitungen von ein bis zwei Seiten und das Handbuch. **F1**
öffnet die Hilfe zur aktuellen Seite. Das Programm und alle Hilfetexte gibt es auf Deutsch und Englisch.

![Die Startseite mit dem Wegweiser](bilder/de/startseite.png)

## Was es nicht kann

* Es läuft nur unter Windows 10 und 11.
* Es unterstützt das g.tec Unicorn und Smartwatches. Andere EEG-Geräte gehen nur, wenn sie über LSL senden.
* Es bereinigt keine EEG-Daten. Die Bandleistung ist ein grober Überblick ohne Filter und ohne Entfernung von
  Artefakten.
* Es hat keine Cloud. Es ist aus dem Internet nicht erreichbar; Tablets und weitere Laborrechner arbeiten im selben Netz.
