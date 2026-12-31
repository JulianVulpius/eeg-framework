# Was das EEG Framework kann

English: [FEATURES.md](FEATURES.md)

Diese Seite zeigt, was Sie mit dem EEG Framework tun können, geordnet nach Aufgaben. Unter jeder Überschrift steht
kursiv der Weg im Menü. Die einzelnen Schritte erklärt das [Handbuch](MANUAL.de.md). Was das Programm nicht kann, steht
[am Ende](#was-es-nicht-kann).

## Eine Studie planen

*Vorbereiten → Studien*

Zu einer Studie gehören ihre Gruppen, Termine, Probanden und Geräte. Jede Gruppe durchläuft ihre Termine in einer
festen Reihenfolge. So können zwei Gruppen dieselben Teile in unterschiedlicher Reihenfolge durchlaufen. Probanden
legen Sie auf einmal an, und auf Wunsch verteilt das Programm sie zufällig und gleichmäßig auf die Gruppen. Eine
Studie lässt sich ohne Probanden und Sitzungen kopieren, z. B. für einen Pilotversuch oder eine Folgestudie.

![Der Aufbau einer Studie: jede Spalte eine Gruppe](images/de/study.png)

## Einen Termin aus fertigen Teilen bauen

*Vorbereiten → Termine*

Ein Termin ist die Folge von Seiten, die ein Proband an einem Stück durchläuft. Eine Seite besteht aus Bausteinen:
Text, Fragebogen, Präsentation, Bilder, Ton oder Video, Dokument mit Lesebestätigung, Geräte-Setup, Upload einer
Aufnahme oder eine eigene Aufgabe. Während Sie bauen, sehen Sie rechts sofort, was der Proband sieht. Fertige
Fragebögen, Texte, Marker, acht Aufgaben wie Oddball oder Stroop und zwei vollständige Experimente übernehmen Sie mit
**Aus Vorlage …**.

Denselben Fragebogen können Sie z. B. vor und nach einer Messung einsetzen. Das Programm speichert beide Antworten
getrennt. Eine Frage lässt sich so einstellen, dass sie nur nach einer bestimmten Antwort auf eine andere Frage
erscheint.

![Ein Termin mit seinen Seiten und der Ansicht der Probanden](images/de/appointment-design.png)

## Eine Sitzung durchführen

*Durchführen → Sitzungen*

Sie wählen Studie und Proband, der nächste Termin ist schon eingetragen. Das Programm führt dann Seite für Seite durch
die Sitzung, ohne Menü und mit einem Fortschrittsbalken. Es speichert die Antworten bei jedem Seitenwechsel. Eine
unterbrochene Sitzung geht mit *Fortsetzen* an derselben Stelle weiter. Notizen schreiben Sie, ohne die Seite zu
verlassen, und am Ende führt ein Knopf zum nächsten Probanden. Im Probandenmodus lässt sich das Fenster nur mit
PIN oder Passwort verlassen.

![Die Seite Sitzungen](images/de/start-session.png)

## Stimuli zeigen und Marker setzen

*Durchführen → Präsentation*

Die Präsentation spielt eine Playlist aus Bildern, Tönen und Videos ab. Zu jedem Stimulus sendet sie einen Marker an
die EEG-Aufnahme. Vor dem Start zeigt eine Vorprüfung, was noch fehlt. Bei zwei Bildschirmen bekommt der Proband ein
eigenes Fenster, das nur die Stimuli zeigt.

Den Ablauf legen Sie einmal beim Planen fest, z. B. Pausen, Übergangsmarker oder eine für jede Sitzung neu gemischte
Reihenfolge. In der Präsentation ist er dann gesperrt. Weicht eine Sitzung doch einmal ab, steht das im Bericht.

![Präsentation mit Bühne, Filmstreifen und Fenstern](images/de/presentation.png)

## EEG und Puls aufnehmen

*Durchführen → Geräte & Aufnahme*

Was aufgenommen wird, wählen Sie in der Präsentation. Auch mehreres zugleich ist möglich:

* **Einfach:** Der Unicorn Recorder nimmt das EEG auf und empfängt die Marker. Den Puls einer Uhr zeigt das Programm
  live und speichert ihn mit der Sitzung.
* **Ohne EEG:** Aufgenommen werden nur Puls und Marker.
* **Alles in einer Datei:** Über LSL, eine gemeinsame Zeitbasis für Messgeräte, zeichnet LabRecorder EEG, Marker und
  weitere Geräte in einer XDF-Datei auf. LabRecorder ist im Setup enthalten, und das Programm startet und stoppt ihn.

Aufnahmen des Unicorn Recorders (CSV und BDF) und EDF-Dateien anderer Geräte liest das Programm nach dem Hochladen
selbst. Die Signale jedes Geräts, das über LSL sendet, sehen Sie mit einem Klick live.

![Geräte & Aufnahme mit dem Puls der letzten Minuten](images/de/live-heart-rate.png)

## Probanden am Handy oder zu Hause antworten lassen

*Durchführen → Sitzungen* und *Durchführen → Fragebogen für zu Hause*

**Am eigenen Handy:** Eine Einladung mit QR-Code öffnet genau einen Fragebogen, ohne Konto. Mit der Selbstanmeldung
scannt eine ganze Gruppe denselben QR-Code, willigt ein und wartet, bis das Team sie annimmt.

**Zu Hause:** Das Programm erstellt eine Datei mit dem Fragebogen eines Termins, und Sie schicken sie per E-Mail. Der
Proband füllt sie im Browser aus, ohne Konto und ohne Internet, und schickt eine Antwortdatei zurück. Das Programm
liest die Antwort in die Sitzung ein. In der Datei steht nur die Kennung des Probanden, nie der Name. Für viele
Probanden legt es fertige E-Mail-Entwürfe dazu. Statt der Dateien gibt es im Labornetz oder unter einer öffentlichen
Adresse auch eine Tabelle mit einem Link je Proband.

![Fragebogen für zu Hause](images/de/questionnaire-at-home.png)

## Jede Sitzung ansehen

*Durchführen → Sitzungen*

Die Liste zeigt, welche Sitzungen angefangen oder abgeschlossen sind und wer als Nächstes dran ist. Zu jeder Sitzung
sehen Sie, welche Seiten ausgefüllt sind, welche Aufnahmen es gibt und ob es Probleme gab. Von hier aus öffnen und
drucken Sie den Bericht einer Sitzung, eines Probanden oder eines Termins. Lief eine Sitzung unter der falschen Kennung,
ordnen Sie sie mit allen Daten dem richtigen Probanden zu.

![Der Bericht einer Sitzung](images/de/report.png)

## Sehen, wie die Studie läuft

*Auswerten → Studienauswertung*

Hier sehen Sie den Fortschritt je Proband und Termin. Zu jeder Frage zeigt die Seite die Zahl der Antworten,
Mittelwert, Streuung und Verteilung je Gruppe und Termin, zu den Messungen den mittleren Puls oder die EEG-Bandleistung
je Stimulus. Jede Tabelle lässt sich als CSV-Datei speichern.

![Studienauswertung: Fortschritt](images/de/analysis.png)

## Eine eigene Analyse bauen

*Auswerten → Analysebaukasten*

Eine Analyse setzen Sie von oben nach unten aus Bausteinen zusammen: Daten laden, filtern, rechnen, zusammenfassen, zwei
Tabellen verbinden, ein Diagramm zeichnen, einen statistischen Test rechnen. Unter jedem Baustein zeigt eine kleine
Tabelle das Ergebnis. Zur Wahl stehen t-Tests, Rangtests, die einfaktorielle ANOVA, der Chi-Quadrat-Test und Cronbachs
Alpha. Alles Weitere rechnen Sie mit der CSV-Datei in JASP, R oder SPSS. **Als Bericht speichern** schreibt die ganze
Analyse in eine Datei.

Was der Baukasten nicht kann, übernehmen Add-ons. Auch eine KI kann sie für Sie schreiben. Add-ons rechnen mit
einer Tabelle, mit Dateien anderer Programme oder mit den Aufnahmen selbst, z. B. für die P300 oder die
Herzratenvariabilität. Auf Wunsch nutzen sie Python mit MNE, SciPy und NeuroKit2
([Add-ons für Aufnahmen](guides/analysing-recordings.de.md)).

![Eine Analyse im Baukasten](images/de/analysis-builder.png)

## Daten exportieren und importieren

*Auswerten → Export* und *Auswerten → Daten importieren*

Die Antworten exportieren Sie als Excel- oder CSV-Datei, mit einer Zeile je Sitzung, je Proband oder je Antwort. Eine
Erklärung der Spalten nennt zu jeder Zahl die Frage und die Bedeutung. Das ZIP enthält auch Geräte-Setups und
Aufnahmen. Aufnahmen gibt es auf Wunsch als BIDS-Datensatz, eine verbreitete Ordnerstruktur für Hirnforschungsdaten.
Namen und Geburtsdaten stehen nicht in den Tabellen.

Der Import liest Probandenlisten, Papierbögen und Online-Umfragen aus CSV oder Excel. Heißen die Spalten anders,
ordnen Sie sie in der App zu. Bevor er etwas speichert, zeigt er für jede Zeile den alten und den neuen Wert. Ein
Import lässt sich zurücknehmen.

## Festlegen, wer was darf

*Verwaltung → Konten & Rollen*

Ein Konto hat eine oder mehrere Rollen, und jede Rolle hat Rechte je Bereich. Eine Studienrolle gilt nur für eine
Studie. Auch Probanden können ein Konto bekommen. Es zeigt nur ihre eigenen Termine und Daten.

Für jede Rolle können Sie beim Anmelden einen zweiten Faktor verlangen, also einen Code aus einer kostenlosen App auf dem
Handy, oder die Anmeldung auf das Labornetz beschränken. Die Anmeldung mit dem Hochschulkonto (Shibboleth) ist
vorbereitet, einrichten muss sie die IT.

![Rollen und ihre Rechte](images/de/roles.png)

## Die Daten sichern

*Verwaltung → Sicherungen*

Alle Daten bleiben auf dem Rechner, in einem einzigen Datenordner. Das Programm sichert sie beim Start (voreingestellt
einmal am Tag) und vor jedem Update. Auf derselben Seite spielen Sie eine Sicherung zurück.

## Mit mehreren Laborrechnern arbeiten

*Verwaltung → Server & Rechner*

Normalerweise arbeitet jeder Rechner für sich. Mit einem Server im selben Netz teilen sich mehrere Laborrechner
Studien, Probanden und Sitzungen. Der Server ist ein Laptop im Labor oder ein Rechner der Hochschule mit der kostenlosen
Datenbank PostgreSQL. Vorhandene Daten ziehen mit um, und jeder Rechner kann später wieder allein arbeiten.

## Das Programm lernen

Die Startseite zeigt, welche Schritte einer Studie erledigt sind und welcher als Nächstes kommt. Im Hilfemenü (**?**)
finden Sie Rundgänge, die auf die echten Knöpfe zeigen, kurze Anleitungen von ein bis zwei Seiten und das Handbuch.
**F1** öffnet die Hilfe zur aktuellen Seite. Das Programm, die Kurzanleitungen und das Handbuch gibt es auf Deutsch
und Englisch.

![Die Startseite mit dem Wegweiser](images/de/start-page.png)

## Was es nicht kann

* Es läuft nur unter Windows 10 und 11.
* Es unterstützt das g.tec Unicorn, Smartwatches und Brustgurte. Andere EEG-Geräte funktionieren nur, wenn sie über LSL
  senden.
* Es bereinigt keine EEG-Daten. Die Bandleistung ist ein grober Überblick ohne Filter und ohne Entfernung von
  Artefakten.
* Es speichert nichts in einer Cloud. Aus dem Internet ist es nur erreichbar, wenn die IT dafür eine öffentliche Adresse
  einrichtet. Sonst müssen Tablets, Handys und weitere Laborrechner im selben Netz sein.
