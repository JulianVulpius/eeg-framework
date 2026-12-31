# Handbuch EEG Framework

Dieses Handbuch erklärt jede Seite der App, geordnet nach den Aufgaben im Labor. Installation:
[`INSTALLATION.de.md`](INSTALLATION.de.md). Datenschutz: [`privacy.de.md`](privacy.de.md). Eigene Bausteine:
[`addons.de.md`](addons.de.md). Für Entwickler: [`DEVELOPER.md`](DEVELOPER.md). English: [`MANUAL.md`](MANUAL.md).

---

## Einstieg: der Weg zur ersten Studie

Unbekannte Wörter erklärt das [Glossar](#glossar) am Ende.

![Die Startseite mit dem Wegweiser: Er zeigt die Schritte einer Studie und den nächsten Schritt](images/de/start-page.png)

**Vier Hilfen:**

| Hilfe | Wo | Wofür |
|---|---|---|
| **Wegweiser** | Startseite (Klick auf *EEG Framework* oben links) | Zeigt für Ihre Studie, was erledigt ist und was als Nächstes kommt. Ein Klick führt auf die passende Seite. |
| **Hilfe zu dieser Seite** | Taste **F1** oder **?** oben rechts | Öffnet das Kapitel dieses Handbuchs zur aktuellen Seite in einer Leiste neben der Seite. Das ganze Handbuch mit Inhaltsverzeichnis und Suche öffnet **?** → *Handbuch öffnen*. |
| **Rundgänge** | **?** oben rechts | Zeigen auf die echten Knöpfe und warten bei wichtigen Schritten, bis Sie sie selbst ausgeführt haben. *Diese Seite erklären* zeigt, was die aktuelle Seite kann. Im *Lernpfad* legen Sie selbst eine kleine Studie an, von der ersten Frage bis zur eigenen Analyse. |
| **Kurze Anleitungen** | **?** → *Kurze Anleitungen* | Ein bis zwei Seiten zum Lesen, Herunterladen und Drucken, z. B. *Die erste Studie* oder *Messen mit Unicorn und Uhr*. Auf derselben Seite stehen der ganze Lernpfad und die Tastenkürzel. |

**Der Weg in acht Schritten:**

1. **App starten.** Wählen Sie im Startmenü **EEG Framework** (oder das Symbol auf dem Desktop) und melden Sie sich
   an. Fehlt der Eintrag, ist das Programm noch nicht installiert: [`INSTALLATION.de.md`](INSTALLATION.de.md).
2. **Erst üben.** Beim ersten Anmelden bietet die App den **Lernpfad** an. Er dauert etwa 40 Minuten, und Sie können
   ihn in Etappen machen.
3. **Ablauf festlegen.** Überlegen Sie zuerst auf Papier, was bei einem Termin nacheinander passiert (Begrüßung,
   Einwilligung, Fragebogen, Messung, Abschluss). Legen Sie dann die **Studie** an. Im Reiter *Aufbau* ist jede Spalte
   eine **Gruppe** mit ihren Terminen. Ein **Termin** besteht aus **Seiten**, eine Seite aus **Bausteinen** (ein Text,
   ein Fragebogen …). Einzelheiten: [Kapitel 3](#3-eine-studie-aufbauen-studienleitung), Fragebögen: [Kapitel
   4](#4-formulare-und-zusatzangaben). Schneller geht es mit einem fertigen Termin oder Fragebogen: **Aus Vorlage …**
   ([Kapitel 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente)).
4. **Probanden aufnehmen.** In der Studie legt **Probanden hinzufügen** (Reiter *Probanden*) auf einmal so viele an,
   wie Sie brauchen, und verteilt sie auf die Gruppen. Sie bekommen Kennungen wie `P-001`, ein Name ist nicht nötig.
   Ohne Gruppe lässt sich keine Sitzung starten.
5. **Geräte festlegen** (nur wenn Sie messen). Klicken Sie im Aufbau der Studie beim Termin auf *Gerät* und wählen Sie
   das Unicorn oder die Smartwatch. Beide sind schon angelegt. Ob ein Gerät verbunden ist und Daten liefert, zeigt
   *Geräte & Aufnahme*.
6. **Proben.** Spielen Sie alles einmal mit sich selbst oder jemandem aus dem Team durch, am Messplatz und mit den
   echten Geräten. Laden Sie erst danach Probanden ein.
7. **Sitzungen durchführen.** Wählen Sie unter *Durchführen → Sitzungen* Studie und Proband, starten Sie und gehen Sie
   Seite für Seite durch. Die App speichert bei jedem Seitenwechsel ([Kapitel
   5](#5-eine-sitzung-durchfuhren-versuchsleitung)).
8. **Auswerten, exportieren, sichern.** *Auswerten → Studienauswertung* zeigt Fortschritt und Antworten ([Kapitel
   7](#7-auswertung)), *Auswerten → Export* erstellt Dateien für Excel, SPSS, JASP oder R ([Kapitel
   6](#6-nach-der-sitzung-verlauf-berichte-export-import)). Sichern Sie am Ende jedes Messtags ([Kapitel
   9](#9-sicherung-und-wiederherstellung)).

**Wenn etwas nicht klappt:**

* Drücken Sie **F1**. Das Kapitel zur Seite erklärt meist, was fehlt.
* Lesen Sie eine Meldung der App ganz. Sie sagt, was nicht ging und warum. Die häufigsten stehen in
  [Kapitel 12](#12-haufige-fragen).
* Wird das Fenster mitten in einer Sitzung geschlossen, geht sie später an derselben Stelle weiter. Gespeichert ist alles
  bis zum letzten Klick auf *Weiter*.
* Bleibt es unklar, notieren Sie die Seite, Ihren letzten Klick und den Text der Meldung (ein Foto des Bildschirms
  genügt). Geben Sie das an die Person weiter, die das Programm betreut.

## Wie mache ich …?

Eine Seite finden Sie am schnellsten mit **Strg+K** und ein paar Buchstaben.

| Ich möchte … | Wo in der App | Mehr dazu |
|---|---|---|
| die App starten oder beenden | Startmenü → **EEG Framework**. Zum Beenden das Fenster schließen | [Kapitel 1](#1-erste-schritte) |
| gefahrlos üben | *Sitzungen*, *Studien* oder *Studienauswertung* öffnen → **?** → *Diese Seite erklären* (Übungsstudie) | [Kapitel 1](#1-erste-schritte) |
| alles einmal selbst von null anlegen | **?** → *Rundgänge* → Lernpfad, danach dort *Lernpfad aufräumen* | [Kapitel 1](#1-erste-schritte) |
| fertige Fragebögen, Texte oder Marker übernehmen | *Vorbereiten → Fragebögen*, *Termine → Bausteine* oder *Marker* → **Aus Vorlage …** | [Kapitel 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente) |
| Meldungen, Textgröße oder Abstände einstellen | Konto oben rechts → *Darstellung & Bedienung* | [Kapitel 1](#1-erste-schritte) |
| die App im Vollbild nutzen | Knopf mit den vier Ecken oben rechts oder **F11** | [Kapitel 1](#1-erste-schritte) |
| alle Tastenkürzel sehen | Taste **?** (nicht beim Tippen) oder **?** → *Kurze Anleitungen* → *Tastenkürzel* | [Kapitel 1](#1-erste-schritte) |
| sehen, was als Nächstes zu tun ist | Startseite → **Wegweiser** | [Einstieg](#einstieg-der-weg-zur-ersten-studie) |
| eine neue Studie anlegen | *Vorbereiten → Studien* → **Neue Studie** | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| einen fertigen Termin (ganzes Experiment) übernehmen | *Vorbereiten → Termine* → **Aus Vorlage …** | [Kapitel 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente) |
| eine vorhandene Studie als Vorlage nehmen | *Vorbereiten → Studien* → Menü **⋯** → *Kopie anlegen* | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| einen Text oder eine Einwilligung zeigen | *Vorbereiten → Termine* → Termin öffnen → **Neuer Baustein** (Text bzw. Dokument mit Lesebestätigung) | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| einen Fragebogen bauen | *Vorbereiten → Fragebögen* → **Neues Formular**, danach im Termin als Baustein „Fragebogen“ | [Kapitel 4](#4-formulare-und-zusatzangaben) |
| einen Fragebogen an ein anderes Labor geben oder von dort übernehmen | *Vorbereiten → Fragebögen* → Menü **⋯** → *Als Datei speichern*, im anderen Labor *Formular aus Datei …* | [Kapitel 4](#4-formulare-und-zusatzangaben) |
| festlegen, dass „Nichts davon“ oder „Keine Angabe“ nur allein angekreuzt werden kann | Frage vom Typ Mehrfachauswahl → *Antworten, die allein stehen* | [Kapitel 4](#4-formulare-und-zusatzangaben) |
| den Ablauf eines Termins festlegen | *Vorbereiten → Termine* → auf den Namen klicken | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| Gruppen bilden (z. B. Kontrolle und Intervention) | Studie öffnen → Reiter *Aufbau* → **Neue Gruppe** | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| Probanden anlegen und in die Studie aufnehmen (auch viele auf einmal) | Studie öffnen → Reiter *Probanden* → **Probanden hinzufügen** | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| Probanden sich selbst anmelden lassen (QR-Code) | Studie öffnen → Reiter *Probanden* → **Selbstanmeldung** | [Kapitel 10](#10-laborbetrieb-im-netzwerk) |
| verstehen, wofür Laborlisten und Kategorien da sind | *Verwaltung → Laborlisten* (für Kategorien den Reiter *Kategorien*) → **?** → *Diese Seite erklären* | [Kapitel 3c](#3c-laborlisten-und-kategorien) |
| Bilder, Töne oder Videos zeigen | *Vorbereiten → Stimuli* → **Mehrere hinzufügen**, dabei gleich in eine Playlist legen | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| Marker ins EEG schreiben | *Vorbereiten → Marker*, gesendet werden sie in der *Präsentation* | [Kapitel 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| prüfen, ob EEG oder Smartwatch Daten liefern | *Durchführen → Geräte & Aufnahme* | [Kapitel 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| LabRecorder starten | Knopf *LabRecorder starten* in der Präsentation oder unter *Geräte & Aufnahme* | [Kapitel 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| eine Sitzung starten oder fortsetzen | *Durchführen → Sitzungen* | [Kapitel 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| den Probanden allein ausfüllen lassen | beim Start der Sitzung: *Wer füllt aus?* → *An diesem Computer, gesperrt* | [Kapitel 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| einen Fragebogen zu Hause ausfüllen lassen | *Durchführen → Fragebogen für zu Hause*: Datei erstellen, per E-Mail schicken, Antwort einlesen | [Kapitel 5a](#5a-fragebogen-fur-zu-hause) |
| sehen, welche Sitzungen noch fehlen | Startseite → Wegweiser, oder *Studienauswertung → Fortschritt* | [Kapitel 7](#7-auswertung) |
| eine Sitzung nachlesen oder drucken | *Durchführen → Sitzungen* → Bericht | [Kapitel 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| eine falsche Antwort berichtigen | *Durchführen → Sitzungen* → Menü **⋯** → *Antworten ansehen oder ändern* | [Kapitel 12](#12-haufige-fragen) |
| eine Sitzung dem richtigen Probanden zuordnen | *Durchführen → Sitzungen* → Menü **⋯** → *Anderem Probanden zuordnen* | [Kapitel 12](#12-haufige-fragen) |
| Papierfragebögen nachtragen | *Auswerten → Daten importieren* | [Kapitel 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| Daten für Excel, SPSS, JASP oder R | *Auswerten → Export* oder die CSV-Knöpfe der Studienauswertung | [Kapitel 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| Gruppen oder Termine vergleichen | *Auswerten → Studienauswertung* | [Kapitel 7](#7-auswertung) |
| die Daten sichern oder zurückspielen | *Verwaltung → Sicherungen* | [Kapitel 9](#9-sicherung-und-wiederherstellung) |
| ein Konto für jemanden aus dem Team anlegen | *Verwaltung → Konten & Rollen* → **Neues Konto** (nur mit dem passenden Recht) | [Kapitel 8](#8-administration) |
| Regeln für Passwörter und Benutzernamen festlegen | *Verwaltung → Einstellungen → Sicherheit* | [Kapitel 8](#8-administration) |
| die Darstellung für das ganze Labor festlegen | *Verwaltung → Einstellungen → Darstellung für alle* | [Kapitel 8](#8-administration) |
| ungenutzte Teile ausblenden (z. B. Puls von der Uhr, Fragebogen für zu Hause, EEG) | *Verwaltung → Einstellungen → Bereiche ein- und ausblenden* | [Kapitel 8](#8-administration) |
| prüfen, ob die Installation in Ordnung ist | *Verwaltung → Testzentrum → Systemprüfung* | [Kapitel 8a](#8a-testzentrum) |
| mit dem Tablet im Labor arbeiten | Startmenü → *EEG Framework im Labornetz (für Tablets)* | [Kapitel 10](#10-laborbetrieb-im-netzwerk) |

## 1. Erste Schritte

**Starten und beenden.** Wählen Sie im Startmenü **EEG Framework** (oder das Symbol auf dem Desktop). Das Programm
öffnet sich in einem eigenen Fenster und zeigt zuerst, was gerade gestartet wird. **Wenn Sie das Fenster schließen,
endet das Programm.** Haben Sie es mehrmals geöffnet, endet es mit dem letzten Fenster. Klappt der Start nicht, nennt
das Fenster den fehlgeschlagenen Schritt, die letzten Meldungen und die Datei mit den Einzelheiten (Ordner `logs`).
Das Fenster merkt sich die Anmeldung getrennt von Ihrem Browser.

**Programm und Daten.** Datenbank, Medien, Aufnahmen, Sicherungen und Protokolle liegen im **Datenordner**
(`%LOCALAPPDATA%\EEG Framework\Daten`; im Startmenü: *Datenordner öffnen*), getrennt vom Programm.

* **Welche Version läuft?** Das steht unten im Hilfemenü (**?** oben rechts) und, mit den Ordnern von Programm und
  Daten, unter *Verwaltung → Testzentrum → Diese Installation*.
* **Update:** Schließen Sie das Programm und führen Sie die neue Setup-Datei aus. Ihre Daten bleiben, wie sie sind.
  Beim ersten Start legt die neue Version eine Sicherung an, bevor sie die Datenbank ändert. Ein **älteres** Programm
  startet mit den Daten einer neueren Version nicht. Es nennt die Version, die Sie brauchen, und verändert nichts.
* **Hilfepaket:** Wenn etwas nicht klappt, sammelt *Hilfepaket erstellen* im Startmenü die Protokolle und technischen
  Angaben in **einer** Datei auf dem Desktop. Schicken Sie sie an die Person, die das Programm betreut. Nicht dabei
  sind Datenbank, Antworten, Medien, Aufnahmen, Passwörter und Einstellungen. E-Mail-Adressen sind entfernt,
  Kontonamen und Kennungen von Probanden können aber vorkommen. Sehen Sie deshalb vorher kurz hinein. `LIESMICH.txt`
  im Paket erklärt den Inhalt (bei einer Installation auf Englisch `README.txt`). In der laufenden App gibt es das
  Paket unter *Verwaltung → Testzentrum → Hilfe und Übung* → **Hilfepaket herunterladen** (Recht *Einstellungen:
  Ansehen*).
* **Beispielstudie:** Unter *Verwaltung → Testzentrum → Hilfe und Übung* können Sie die Beispielstudie
  „Emotionsstudie 2026“ anlegen, neu anlegen oder entfernen (Recht *Einstellungen: Bearbeiten*). Nutzen Sie dafür
  am besten einen Übungsrechner, denn die erfundenen Probanden stehen zwischen Ihren eigenen Daten.

**Ohne Edge und Chrome.** Das eigene Fenster braucht Microsoft Edge (gehört zu Windows 10 und 11) oder Google Chrome.
Fehlen beide, öffnen sich ein schwarzes Fenster und die App im normalen Browser. Lassen Sie das schwarze Fenster
offen. Wenn Sie es schließen, endet das Programm.

**Anmelden.** Beim allerersten Start legen Sie das erste Konto an, das alles darf. Weitere Konten entstehen unter
*Verwaltung → Konten & Rollen*. Jedes bekommt ein Startpasswort, das bei der ersten Anmeldung geändert werden muss.
Voreingestellt ist: Nach fünf falschen Passwörtern ist ein Konto fünf Minuten gesperrt. Es zählen auch falsche Eingaben
im angemeldeten Konto, etwa beim Ändern des Passworts. Nach 30 Minuten ohne Eingabe meldet die App Sie ab, außer während
Präsentation, Aufnahme und Probandenmodus. Ist in einer Sitzung ein Fragebogen offen und jede Pflichtfrage beantwortet,
speichert die App ihn vorher. Ein unvollständiger Fragebogen geht dabei verloren. Diese Zeiten und die Regeln für Passwörter stellen Sie unter *Verwaltung →
Einstellungen* ein ([Kapitel 8](#8-administration)). Das **Auge** rechts im Passwortfeld zeigt, was Sie getippt haben.

**Oberfläche.** Links steht das Menü in der Reihenfolge der Arbeit. Es zeigt nur, was Ihre Rolle nutzen darf:

* **Durchführen:** *Sitzungen*, *Probanden*, *Präsentation*, *Geräte & Aufnahme* und *Fragebogen für zu Hause*.
* **Vorbereiten:** *Studien*, *Termine* (mit Seiten und Bausteinen), *Fragebögen* (mit Fragen und
  Zusatzformularen), *Stimuli* (mit Playlisten) und *Marker*.
* **Auswerten:** *Studienauswertung*, *Analysebaukasten*, *Daten importieren* und *Export*.
* **Verwaltung** klappt mit einem Klick auf: *Laborlisten* (Standorte, Geräte, Kategorien …), *Konten & Rollen*,
  *Einstellungen*, *Sicherungen*, *Protokoll & E-Mails*, *Server & Rechner* und *Testzentrum*.

Gehören zu einem Menüpunkt mehrere Seiten, stehen sie als Reiter oben auf der Seite. Oben rechts finden Sie die
**Lupe** (Schnellsuche), **?** (Hilfe), **vier Ecken** (Vollbild, beenden mit einem zweiten Klick, **F11** oder
Esc), die Sprache und Ihr Konto (Passwort, PIN für den Probandenmodus, *Darstellung & Bedienung*, Hell oder Dunkel,
Abmelden).

**Darstellung & Bedienung.** Über Ihr Konto oben rechts stellen Sie ein, wo und wie lange Meldungen erscheinen,
wie groß Text und Abstände sind, ob es Animationen gibt und ob Listen eine **ID-Spalte** zeigen (die interne Nummer
eines Eintrags, nützlich für Rückfragen). Fehlermeldungen bleiben immer länger stehen, und keine verschwindet,
solange die Maus darauf zeigt. Das alles gehört zu Ihrem Konto und gilt auf jedem Rechner, an dem Sie sich anmelden. Was
Sie nicht selbst wählen, folgt dem Standard des Labors (*Verwaltung → Einstellungen → Darstellung für alle*).
*Zurücksetzen* kehrt zu ihm zurück. Hell, dunkel oder wie Windows wählen Sie im Menü unter Ihrem Namen. Diese Wahl gilt
nur auf dem Rechner, an dem Sie sie treffen.

**Listen.** Alle Listen funktionieren gleich:

* Ein Klick auf den **Namen** öffnet den Eintrag.
* **Ein Suchfeld** durchsucht alle Spalten. Daneben stehen Auswahlfelder, z. B. für die Kategorie, und die Zahl der
  Einträge.
* Ein Klick auf eine **Spalte** sortiert, ein zweiter dreht die Reihenfolge um. Leere Spalten blendet die App aus.
* Rechts in der Zeile stehen die häufigsten Knöpfe, alles Weitere liegt im Menü **⋯**.
* Der Knopf oben rechts nennt, was er anlegt (**Neue Studie**, **Neuer Proband** …).
* Suche und Sortierung bleiben erhalten, bis Sie die App schließen.

Lange Listen zeigen zuerst 50 Einträge und unten einen Knopf für weitere. Die Spalte **Ersteller** erscheint erst,
wenn Einträge von mehr als einem Konto stammen. Ist das Fenster schmaler als 900 Pixel, bleibt das Menü
geschlossen. Der Knopf mit den drei Strichen oben links öffnet es über der Seite.

**Löschen.** Vor dem Löschen sagt die App, was sie mitlöscht. Wird ein Eintrag noch gebraucht, nennt sie die
Stellen und führt mit einem Klick dorthin. Fragen, Formulare, Bausteine zum Hochladen, Playlisten und Markergruppen
braucht auch jede Sitzung, die noch läuft. Schließen Sie die Sitzung ab, löschen Sie sie oder beginnen Sie sie ohne
den Eintrag neu, dann lässt er sich löschen. Ein Baustein zum Hochladen wartet auch nach dem Abschließen noch auf
seine Datei.

**Tastenkürzel.** Strg+K öffnet die Schnellsuche, F1 die Hilfe zu dieser Seite, F11 das Vollbild. Esc schließt Dialoge
und Rundgänge, mit den Pfeiltasten bewegen Sie sich in Reitern und Listen. Die Taste **?** (nicht beim Tippen in ein
Feld) öffnet die ganze Liste. Darunter öffnet *Begriffe erklärt* das Glossar neben der Seite.

**Meine Studien.** Arbeiten Sie an mehreren Studien, zeigt die Startseite (Klick auf *EEG Framework* oben links) sie
als Liste: wie viele Sitzungen abgeschlossen sind, was als Nächstes kommt und ob jemand auf Annahme wartet. Oben steht
die Studie, an der zuletzt etwas passiert ist. Aufgeführt sind Studien, die Sie angelegt haben oder in denen Sie eine
Studienrolle haben. Haben Sie keine eigene, stehen dort alle, die Sie sehen dürfen. Ein Klick zeigt darunter den
Wegweiser der Studie.

**Wegweiser.** Die Startseite zeigt für eine Studie den Weg in fünf Schritten: *Ablauf festlegen*, *Probanden
zuordnen*, *Geräte festlegen*, *Sitzungen durchführen*, *Auswerten und exportieren*. Der nächste Schritt steht groß
oben, die anderen klappen mit einem Klick auf. Jeder Schritt trägt seinen Stand (*Erledigt*, *Als Nächstes*, *Offen*,
*Möglich* oder *Optional*) mit den Zahlen dazu (z. B. „Abgeschlossen: 9 von 12“) und Knöpfen zu den passenden Seiten.
*Wegweiser einklappen* macht ihn klein, die App merkt sich das. Zu sehen ist er für alle, die Studien öffnen dürfen.
Er zählt nur, was in der App steht: Ob Ihr Ablauf inhaltlich stimmt, prüfen Sie beim Proben.

**Hilfe zu dieser Seite.** **F1** öffnet das passende Kapitel dieses Handbuchs in einer **Leiste am rechten Rand**.
Die Seite bleibt, wie sie ist, auch ein offener Dialog mit Ihren Eingaben. Oben in der Leiste wechseln Sie das
Kapitel. **F1** noch einmal oder das **Kreuz** schließt sie. Während eines Rundgangs bleibt F1 ohne Wirkung.

**Sprache.** App, Handbuch und Rundgänge gibt es auf Deutsch und Englisch. Sie wechseln oben rechts mit *Deutsch* oder
*English*, und Ihr Konto merkt sich die Wahl. Vor der Anmeldung und bei neuen Konten gilt die Sprache, die bei der
Installation gewählt wurde.

**Schnellsuche.** **Strg+K** (oder die Lupe oben rechts) öffnet ein Suchfeld. Tippen Sie ein paar Buchstaben,
wählen Sie mit ↑ ↓ und öffnen Sie den Treffer mit Enter. Die Suche findet Seiten, Studien, Geräte und Probanden
über ihre **Kennung**. Nach Namen von Probanden sucht sie mit Absicht nicht.

**Speichern.** Es gibt drei Fälle, und jeder ist zu erkennen:

* **Sofort gespeichert** wird alles, was Sie Schritt für Schritt aufbauen: Termine, Seiten, Formulare und der
  Aufbau einer Studie. Oben steht *Alles gespeichert*.
* **Einstellungen, Rollen und Ihr Konto:** Nach der ersten Änderung erscheint unten eine Leiste *Nicht gespeichert*
  mit **Speichern** und **Verwerfen**.
* **Dialoge** speichern mit ihrem Knopf. Haben Sie schon etwas eingetragen und wollen den Dialog schließen (mit
  Esc, dem **Kreuz** oder einem Klick daneben), fragt die App nach.

Wenn Sie eine Seite mit ungespeicherten Änderungen oder Antworten verlassen, fragt die App ebenfalls nach. Schließen Sie
das Fenster, fragt sie auch, solange noch etwas auf dem Weg zum Server ist. Sind Sie beim Speichern nicht mehr angemeldet,
bleibt die Seite mit Ihren Eingaben stehen: Melden Sie sich in einem weiteren Fenster an und speichern Sie noch einmal.

**Fehlermeldungen.** Schlägt etwas fehl, nennt die Meldung den Grund: *Der Server ist nicht erreichbar* (starten
Sie das Programm noch einmal, am Tablet prüfen Sie, ob es im selben Netz ist. Steht auf der Seite noch etwas
Ungespeichertes, lassen Sie sie offen und speichern Sie danach noch einmal), *nicht rechtzeitig geantwortet*,
*nicht gefunden*, *zu groß* oder *Der Server meldet einen Fehler* (Einzelheiten in der Datei
`backend.log` im Ordner `logs` des Datenordners). Bleibt eine Seite wegen eines Programmfehlers stehen, erscheint
ein Hinweis, und der Fehler steht danach im Protokoll des Servers (Zeilen mit „Browser error“).

**Rundgänge.** Beim ersten Anmelden bietet die App den **Lernpfad** an (und allen, die verwalten dürfen, den Weg *Für
die Administration*). Ein Klick auf die Karte startet den ersten Rundgang, *Später* schließt die Begrüßung. Danach
steht alles im Hilfemenü unter dem **?** oben rechts:

* *Hilfe zu dieser Seite*: das Kapitel des Handbuchs,
* *Diese Seite erklären*: ein kurzer Rundgang über die aktuelle Seite,
* *Als Nächstes*: der nächste Rundgang des Lernpfads mit dem Stand („3 von 15 erledigt“),
* *Rundgänge*, *Kurze Anleitungen* und *Handbuch öffnen*: alles im Überblick.

Ein Rundgang hebt Schritt für Schritt ein Element hervor und erklärt es. Schritte mit einem pulsierenden Punkt warten
auf Ihre Aktion (z. B. „Studie wählen“) und gehen danach von selbst weiter. Steht dort *Das ist schon erledigt*,
klicken Sie auf *Weiter*. *Schritt überspringen* führt ohne die Aktion zum nächsten Schritt, das **Kreuz** oder die
Esc-Taste beendet den Rundgang.

Den ganzen Lernpfad zeigt **?** → *Rundgänge*: Erledigte Rundgänge tragen einen Haken, der nächste ist markiert.
*Fortschritt zurücksetzen* entfernt die Haken.

**Der Lernpfad.** 15 Rundgänge zum Mitmachen führen durch alles, was man im Labor selbst tun muss, vom ersten
Fragebogen bis zur eigenen Analyse. Zusammen dauern sie etwa 40 Minuten, und Sie können sie in Etappen machen. Ein
EEG-Gerät brauchen Sie dafür nicht.

Sie legen dabei **echte Einträge** an. Die Rundgänge schlagen Namen vor, die mit „Lernpfad“ beginnen (Probanden:
„LP-001“). **?** → *Rundgänge* → *Lernpfad aufräumen* entfernt genau diese Einträge Ihres Kontos wieder. Vorher sagt
die App, was sie entfernt. Einträge mit anderen Namen bleiben. Die App bietet nur Rundgänge an, deren Einträge Ihr
Konto auch anlegen darf. Für Administratoren gibt es fünf eigene: *Rolle anlegen*, *Konto anlegen*, *Sicherheit
einstellen*, *Sicherung erstellen* und *Administration*.

**Übungsstudie.** **?** → *Rundgänge* → *Übungsstudie anlegen* (oder von selbst der erste Rundgang zum Mitmachen) legt
eine kleine Studie nur für Ihr Konto an: „Übung: Studie (Ihr Name)“ mit einer Gruppe, einem Termin, zwei
Übungsprobanden (`UEB-…`) und einer schon fertigen Sitzung. Andere Konten sehen sie nicht, nur Administratoren.
*Übungsstudie löschen* entfernt sie mit allem, was Sie darin gemacht haben.

## 1a. Kurze Anleitungen

**?** → *Kurze Anleitungen* öffnet die Seite *Anleitungen* mit drei Reitern: *Kurzanleitungen* von je ein bis zwei
Seiten, *Rundgänge* (der Lernpfad mit der Übungsstudie) und *Tastenkürzel*.

* **Ansehen** zeigt die Anleitung in der App. *Zur Seite in der App* führt dorthin, wo Sie sie brauchen.
* **Herunterladen** speichert sie als eine Datei, die sich mit einem Doppelklick in jedem Browser öffnet. So geben Sie
  sie per E-Mail oder auf dem USB-Stick weiter.
* **Drucken / als PDF speichern** druckt nur die Anleitung, ohne Menü. Für eine PDF-Datei wählen Sie im Druckfenster
  den Drucker *Als PDF speichern*.

Die Anleitung **Erste Installation** liegt außerdem als Datei neben der Setup-Datei:
`EEG-Framework-Installation-Anleitung.html` (englisch: `…-Guide.html`).

**Aus diesem Labor.** Unter den mitgelieferten Anleitungen stehen die Ihres Labors, zum Beispiel: Wo liegen die
Hauben, wen fragt man, was gilt im Messraum? Lesen und herunterladen können sie alle, die mit der App arbeiten.
Schreiben Sie keine Namen oder Daten von Probanden hinein.

* **Wer schreiben darf:** Unter *Verwaltung → Konten & Rollen → Rollen* gibt es den Bereich **Anleitungen des
  Labors**. Mit *Bearbeiten* schreiben Sie Anleitungen und sehen Entwürfe, mit *Löschen* entfernen Sie sie. Die
  Rolle *Studienleitung* hat *Bearbeiten* von Anfang an, Administratoren dürfen alles.
* **Schreiben:** **Eigene Anleitung schreiben** zeigt links den Text und rechts sofort die Ansicht. Eine neue
  Anleitung beginnt mit einer Gliederung, die Sie überschreiben. Welche Zeichen Überschriften und Listen machen, steht
  unter dem Feld.
* **Veröffentlichen:** Ohne den Haken *Für alle sichtbar* bleibt eine Anleitung ein Entwurf.

<a id="2-rollen-im-uberblick"></a>

## 2. Rollen im Überblick

| Rolle | Typische Aufgaben | Wichtigste Bereiche |
|---|---|---|
| **Administrator** | Konten, Rollen, Einstellungen, Sicherungen, Protokoll | alles |
| **Studienleitung** | Studien aufbauen, Formulare, Stimuli, Probanden | Studien, Formulare, Stimuli, Probanden, Auswertung |
| **Versuchsleitung** | Sitzungen durchführen, Probanden anlegen, Präsentation, Aufnahmen | Sitzungen, Präsentation |
| **Nur Auswertung** | Berichte lesen, exportieren, auswerten | Berichte, Studienauswertung, Export, Analysebaukasten |
| **Probandenkonto** | Fragebögen ausfüllen, eigene Daten ansehen | *Meine Daten* |

Die ersten vier Rollen bringt die App mit. Alle außer *Administrator* können Sie ändern, eigene legen Sie dazu an. Ein
Probandenkonto hat keine Rolle, es gehört zu einem Probanden. Rechte gibt es je Bereich in vier Stufen (kein Zugriff,
ansehen, bearbeiten, löschen). Eine **Studienrolle** gibt Rechte nur für eine Studie oder eine Gruppe, z. B.
„Versuchsleitung nur in Studie A“.

**Studien sind getrennt.** Ein Konto, das nur Studienrollen hat, sieht nur seine Studien: ihren Aufbau, ihre
Probanden, Sitzungen, Antworten und Aufnahmen. Gilt die Studienrolle nur für eine Gruppe, sind es die Probanden und
Sitzungen dieser Gruppe. Gehört ein Proband zu mehreren Studien, stehen dort nur die Sitzungen der eigenen.

* Eine Rolle des Kontos (*Verwaltung → Konten & Rollen*) gilt für alle Studien. Wer dort zum Beispiel *Sitzungen*,
  *Berichte* oder *Export* ansehen darf, sieht die Sitzungen aller Studien. Eine Studienrolle kommt nur dazu, sie nimmt nichts weg.
* Neue Probanden legt ein solches Konto in seiner Studie an, die App schlägt eine freie Kennung vor. Einen Probanden aus
  einer anderen Studie nimmt jemand auf, der alle Probanden sehen darf.
* Soll jemand nur die eigene Studie auswerten oder exportieren, geben Sie dem Konto zur Studienrolle eine Rolle mit
  *Berichte* und *Export* und dazu *Sitzungen* und *Probanden* auf *Ansehen*, beide mit **nur eigene**. Die Namen der
  anderen Studien sieht es dann, ihre Sitzungen und Probanden nicht.
* Vorlagen sind für alle da: Termine, Seiten, Bausteine, Fragebögen, Stimuli, Playlisten, Marker, Geräte und die
  Mediathek.

**Feiner einstellen.** Der Rolleneditor zeigt eine Zeile je Bereich. *Erklärungen anzeigen* sagt zu jedem, was
dazugehört.

* Die Verwaltung besteht aus einzelnen Bereichen: *Konten*, *Rollen*, *Einstellungen*, *Bereiche ein- und ausblenden*,
  *Sicherungen*, *Server & Rechner*, *Protokoll und Postausgang*, *Testzentrum*. So kann jemand Sicherungen machen,
  ohne Konten zu verwalten.
* *Add-ons mit Zugriff auf Aufnahmen* hat dieselbe Stufe wie der *Analysebaukasten*, bis Sie eine eigene setzen.
  Mit *Ansehen* darf jemand Aufnahmen mit einem Add-on auswerten, mit *Bearbeiten* solche Add-ons hinzufügen.
* Unter *Studien* öffnet **Teile der Studie einzeln einstellen** eine Zeile je Teil einer Studie: Angaben, Termine
  der Studie, Gruppen, Ablauf je Gruppe, Probanden der Studie, Geräte der Studie und, hinter *Mehr*, Logo & Poster,
  Mediengalerie, Mitarbeitende, Studienrollen. Ohne eigene Stufe gilt für einen Teil die Stufe des Bereichs
  *Studien*. *Ansehen* zeigt ihn, *Bearbeiten* ändert ihn, *Löschen* entfernt Einträge darin. Bei Studienrollen
  stellen Sie die Teile genauso ein.
* Bei *Sitzungen* und *Probanden* gilt die Stufe mit **nur eigene** nur für Einträge, die jemand selbst angelegt
  hat. Das gilt überall, auch für Aufnahmen, Import, Export, Auswertung und Dateien.

Niemand kann mehr Rechte vergeben, als er selbst hat. Ebenso wenig können Sie ein Konto ändern, das mehr Rechte hat
als Ihr eigenes, auch nicht sein Passwort. Wer im Bereich *Rollen* die Stufe *Bearbeiten* hat, darf Rollen anlegen,
ändern und kopieren (**Als neue Rolle kopieren**), auch ohne Administrator zu sein.

**Rollen auf Zeit.** Unter *Verwaltung → Konten & Rollen* können Sie jeder Rolle eines Kontos ein Datum **Gültig bis**
geben (leer bedeutet unbefristet), außer der Rolle *Administrator*. Danach gibt die Rolle keine Rechte mehr. Dasselbe
geht für die Mitarbeitenden einer Studie. Das Auge in der Zeile eines Kontos zeigt alle Rechte dieser Person zusammen.

**Anmeldung je Rolle.** Unter der Tabelle der Rechte stellen Sie bei jeder Rolle ein, auch beim Administrator:

* **Anmelden erlaubt:** *von überall*, *nur aus dem Labornetz* oder *nur am Rechner selbst*. Welche Netze zum Labor
  gehören, steht unter *Verwaltung → Einstellungen → Zugang im Labornetz*. Hat ein Konto mehrere Rollen, gilt die
  strengste. Am Rechner selbst klappt die Anmeldung immer, damit sich niemand aussperrt.
* **Zweiten Faktor verlangen:** Wer die Rolle hat, richtet beim nächsten Anmelden eine Authenticator-App ein
  ([Kapitel 8](#8-administration)).

## 3. Eine Studie aufbauen (Studienleitung)

**Begriffe.**

![Eine Studie, Reiter „Aufbau“: Jede Spalte ist eine Gruppe mit ihren Terminen von oben nach unten](images/de/study.png)

* **Studie:** Ihr Vorhaben mit Zeitraum, Ort, Gruppen, Terminen, Probanden und Team.
* **Gruppe:** ein Teil der Probanden, der dieselben Termine durchläuft, z. B. „Kontrolle“ oder „Intervention“. Jede
  Gruppe hat ihre eigene Reihenfolge, auch ein Crossover ist also möglich.
* **Termin:** die Folge von Seiten, die ein Proband an einem Stück durchläuft, z. B. „Vorgespräch“, „Messung A“.
* **Seite:** fasst Bausteine zusammen und legt fest, wer sie sieht: alle, nur der Proband oder nur das Studienteam.
* **Baustein:** ein Element einer Seite, z. B. Text, Fragebogen, Präsentation, Bilder, Ton oder Video, Dokument mit
  Lesebestätigung, Geräte-Setup, Upload einer Aufnahme oder ein eigenes Add-on.

**Eine Studie in fünf Reitern.** *Vorbereiten → Studien* → **Neue Studie** fragt nach Name und Zeitraum und öffnet
danach den Aufbau. In welcher Reihenfolge Sie am besten vorgehen, steht im
[Einstieg](#einstieg-der-weg-zur-ersten-studie).

* **Übersicht:** der Wegweiser dieser Studie mit dem, was erledigt ist und was als Nächstes kommt.
* **Aufbau:** Jede Spalte ist eine Gruppe, darin stehen von oben nach unten ihre Termine.
    * Im Suchfeld unten in der Spalte fügen Sie einen Termin hinzu. Einen neuen legen Sie an, indem Sie seinen Namen
      eintippen.
    * Ein Klick auf den Termin öffnet seinen Aufbau, die Pfeile ändern die Reihenfolge.
    * Hat ein Termin noch keine Seiten, steht das dabei, und **Seiten anlegen** führt direkt zu seinem Aufbau.
    * Bei *Gerät* wählen Sie, womit an diesem Termin gemessen wird. Ein Klick auf das Gerät zeigt Kanäle und
      Einstellungen. Ein später geplantes Gerät ist nur in neuen Sitzungen Pflicht.
    * **Neue Gruppe** legt eine weitere Spalte an. Wenn Sie das nicht tun, gibt es nur die Gruppe *Alle Probanden*.
* **Probanden:** wer mitmacht, in welcher Gruppe und mit welchem Stand.
    * **Probanden hinzufügen** wählt vorhandene aus oder legt neue an, auch viele auf einmal: Aus der ersten
      Kennung (`S-041`) und der Anzahl (höchstens 200) werden `S-041`, `S-042` und so weiter. Die App schlägt vor,
      wie es nach der letzten Kennung dieser Studie weitergeht. Eine Liste aus Excel nehmen Sie dort über *Liste
      einlesen* auf.
    * Wählen Sie dabei eine Gruppe für alle, oder lassen Sie die App zufällig und gleichmäßig verteilen.
      **Randomisieren** verteilt Probanden, die schon in der Studie sind. Alle ohne Gruppe sind dort schon angehakt.
    * In der Liste ändert das Feld *Gruppe* die Zuordnung sofort. Mehrere Probanden haken Sie an und verschieben sie
      dann zusammen in eine Gruppe.
* **Team:** Mitarbeitende mit Studienrollen, die nur in dieser Studie gelten.
* **Angaben & Medien:** Name, Zeitraum, Ort, Beschreibung, Logo, Poster und Mediengalerie.

![Probanden hinzufügen: zwanzig neue auf einmal, zufällig auf zwei Gruppen verteilt](images/de/add-subjects.png)

**Termin aufbauen.** Klicken Sie im Aufbau der Studie oder unter *Vorbereiten → Termine* auf einen Termin. Er
öffnet sich auf einer eigenen Seite. Links stehen die Seiten in ihrer Reihenfolge mit ihren Bausteinen, rechts die
gewählte Seite so, wie sie in der Sitzung erscheint.

![Ein Termin mit seinen Seiten und der Ansicht der Probanden](images/de/appointment-design.png)

* Tippen Sie unten einen Namen ein und klicken Sie auf **Neue Seite**. Das Suchfeld darunter fügt eine vorhandene
  Seite ein.
* **Neuer Baustein** fragt, was gezeigt werden soll: Text, Fragebogen, Präsentation, Bilder, Dokument … Bilder und
  Dokumente laden Sie im selben Dialog hoch. Den Namen schlägt die App vor.
* Der Baustein **Bilder, Ton oder Video** enthält eine Datei oder mehrere Bilder. Bei mehreren Bildern wählen Sie, ob
  sie als Raster oder als Diashow erscheinen. Ein Film oder Ton kann bis zum Ende Pflicht sein. Dann lässt er sich auch
  nicht vorspulen.
* Ein Klick auf einen Baustein ändert ihn. Ein neuer Fragebogen ist zuerst leer: **Fragen hinzufügen** daneben
  öffnet ihn, *Zurück* führt wieder zum Termin. Später führt das Menü **⋯** zu seinen Fragen.
* Die Pfeile ändern die Reihenfolge. Über das Menü **⋯** nehmen Sie Seiten oder Bausteine heraus. In den Listen
  *Seiten* und *Bausteine* bleiben sie erhalten.

Jede Änderung ist sofort gespeichert. Gehört eine Seite auch zu anderen Terminen, steht das dabei. Änderungen an
ihren Bausteinen gelten dann auch dort. Gibt es zu dem Termin schon Sitzungen, steht oben, wie viele es sind. Sie
behalten ihren Stand, Ihre Änderungen gelten erst für neue Sitzungen. Auch das Formular zeigt diesen Hinweis.

**Vorher und nachher dasselbe fragen.** Setzen Sie denselben Fragebogen einfach auf zwei Seiten des Termins. Jede
Seite speichert ihre eigenen Antworten. Bericht und Export nennen dazu den Namen der Seite, z. B. *Stimmung ·
Vorher* und *Stimmung · Nachher*. Geben Sie den Seiten deshalb verschiedene Namen. Dasselbe gilt für Uploads,
Dokumente mit Lesebestätigung, Präsentationen und Add-ons.

**Vorschau.** Das Menü **⋯** in den Listen *Termine*, *Seiten* und *Bausteine* (und an jedem Termin im Aufbau) zeigt
den Inhalt so, wie ihn der Proband in der Sitzung sieht. Sie können alles ausprobieren, gespeichert wird nichts.
Geräte-Setup, Upload und Präsentation erscheinen als Platzhalter, ein Add-on lässt sich mit **Ausprobieren** starten.

**Wichtig:** Beim Start einer Sitzung werden die Seiten des Termins **eingefroren**. Spätere Änderungen an Seiten,
Bausteinen oder Formularen wirken auf gestartete Sitzungen nicht mehr. So zeigen Berichte immer, was der Proband
wirklich gesehen hat.

**Kopieren statt neu bauen.** In den Listen der Bausteine, Seiten und Termine legt *Kopie anlegen* (Menü **⋯**) eine
eigenständige Kopie an („Name (Kopie)“). Die Kopie einer Seite oder eines Termins verweist auf dieselben Bausteine
bzw. Seiten.

In der Liste der Studien kopiert *Kopie anlegen* den **Aufbau** einer Studie: Beschreibung, Ort und Zeitraum, Termine,
Gruppen mit ihrem Ablauf, Geräte mit ihren Einstellungen, Studienrollen, Galerie und die Formulare der Studie.
**Nicht** kopiert werden Probanden, Sitzungen, Aufnahmen und Mitarbeitende. Dafür brauchen Sie das Recht *Studien:
Bearbeiten*. Die Kopie steht im Protokoll.

**Stimuli und Playlisten.** Unter *Vorbereiten → Stimuli* liegen Bilder, Töne, Videos und Aufgaben mit ihrer Dauer.
Jeder Stimulus kann einen eigenen Startmarker haben.

* **Mehrere hinzufügen** nimmt viele Dateien auf einmal. Name und Art kommen aus der Datei, die Dauer gilt für alle
  Bilder. Auf Wunsch landet alles gleich in einer Playlist.
* Eine **Playlist** ordnet Stimuli, auch verschiedene Arten. Beim Anlegen eines einzelnen Bildes oder Tons macht
  **Beispielbild verwenden** bzw. **Beispielton verwenden** eine einfache Datei zum Ausprobieren.

**Marker.** Unter *Vorbereiten → Marker* fasst eine **Markergruppe** alles zusammen, was eine Präsentation sendet.
**Neuer Marker** im Dialog der Gruppe legt einen einzelnen Zeitpunkt oder einen Abschnitt mit Start und Ende an.
Den nächsten freien Wert schlägt die App vor. Soll eine Taste den Marker von Hand setzen, tragen Sie sie in seiner
Zeile ein.

**Präsentation in einem Termin.** Der Baustein *Präsentation* verbindet einen Termin mit Playlist und Markergruppe. In
der Sitzung öffnet die Versuchsleitung damit die Präsentation, und Sitzung, Playlist und Marker sind schon gewählt.
Danach steht in der Sitzung, ob alles gezeigt wurde.

**Ablauf einstellen** im Dialog dieses Bausteins legt fest, wie die Präsentation abläuft: Reihenfolge je Sitzung
mischen, Übergangsmarker, Warten nach jedem Stimulus, Quadrat für die Fotodiode und Pause. So läuft es bei jedem
Probanden gleich. Wenn Sie nichts festlegen, stellt die Versuchsleitung den Ablauf vor jedem Start selbst ein. Beim
Mischen bekommt jede Sitzung eine eigene Reihenfolge. Sie bleibt gleich, auch wenn Sie die Präsentation neu öffnen,
und steht im Bericht.

**Add-ons.** Ein Add-on ist eine eigene Aufgabe (z. B. eine Reaktionszeitmessung) in einer HTML-Datei. Die App gibt
Ihnen eine Vorlage, mit der eine KI das Add-on schreiben kann. Prüfen Sie es vor dem Einsatz im Testfenster.
Einzelheiten: [`addons.de.md`](addons.de.md).

<a id="3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente"></a>

## 3b. Fertige Inhalte: Fragebögen, Texte, Marker, Aufgaben und Experimente

Die App bringt fertige Teile mit. Der Knopf **Aus Vorlage …** bietet sie dort an, wo Sie sie brauchen:

| Wo | Was es gibt |
|---|---|
| *Vorbereiten → Fragebögen* | sieben Fragebögen: Soziodemografie, Tagesform, Befinden, Schlaf, EEG-Vorbedingungen, EEG-Protokoll … |
| *Vorbereiten → Termine → Bausteine* | Begrüßung, Instruktion, Verabschiedung, Einverständnis (Muster), acht Aufgaben |
| *Vorbereiten → Marker* | Standardmarker, Marker mit Störungen |
| *Vorbereiten → Termine* oder Studie → Reiter *Aufbau* | zwei Experimente (je ein ganzer Termin) |

Setzen Sie die Haken und klicken Sie auf **Hinzufügen** (bei den Experimenten **Übernehmen**). Danach sind es
gewöhnliche Einträge, die Sie ändern, umbenennen oder löschen können. Ihre Namen beginnen mit „Vorlage: …“ und kommen
in der Sprache Ihres Kontos. Nichts entsteht doppelt: Was es schon gibt, ist mit *schon da* markiert, und Ihre
Änderungen daran bleiben erhalten.

Die Fragen sind allgemein gehalten und für dieses Projekt geschrieben. Veröffentlichte Fragebögen mit Lizenz tragen
Sie selbst ein. Ersetzen Sie den Mustertext der Einverständniserklärung durch den Text, den Ihre Ethikkommission
genehmigt hat.

**Rechte.** Für Texte, Einverständnis und Aufgaben brauchen Sie das Recht *Studien: Bearbeiten*, für Formulare
*Formulare: Bearbeiten*, für Marker *Marker: Bearbeiten* und für die Experimente die ersten beiden.

**Fertige Marker.** *Standardmarker* enthält Start und Ende von Stimulus, Übergang und Pause (Werte 1 bis 6), für die
Präsentation schon eingestellt, dazu Taste M für eine Markierung von Hand (Wert 9). *Marker mit Störungen* ergänzt
Tasten für Störungen: B Bewegung, G Geräusch, V Visuelles, S Sonstiges, E Ende der Störung (Werte 91 bis 94 und 99).
Sie wirken in der Präsentation der Stimuli, nicht während eine Add-on-Aufgabe läuft. Der Analysebaukasten kann diese
Zeiten auslassen ([Kapitel 7a](#7a-analysebaukasten)).

**Fertige Aufgaben.** **Hinzufügen** legt einen Baustein vom Typ Add-on an, den Sie wie jeden Baustein in eine Seite
einbauen. Jede Aufgabe sendet ihre Marker selbst, speichert ihre Ergebnisse als Antworten und jeden Durchgang einzeln
als Liste („Einzelwerte“). Der Analysebaukasten macht daraus mit *Umformen → Liste aufklappen* einzelne Zeilen.

| Aufgabe | Was sie tut | Marker |
|---|---|---|
| Ruhe-EEG (Augen auf / Augen zu) | Fixationskreuz, Augen im Wechsel offen und geschlossen, ein Ton bei jedem Wechsel | 21, 22, 29 |
| Atemführung | ein Kreis wächst und schrumpft im Atemtakt, z. B. 6 Atemzüge pro Minute | 71, 72, 73, 79 |
| Oddball (Töne) | häufige und seltene Töne, bei seltenen die Leertaste drücken oder still mitzählen | 31, 32, 33 |
| Go/No-Go | beim grünen Kreis drücken, beim orangefarbenen Quadrat nicht. Ergebnis: Treffer, Fehlreaktionen, Reaktionszeit | 41, 42, 43 |
| Stroop (Farbe und Wort) | Farbwörter in passender oder unpassender Schriftfarbe. Ergebnis: Unterschied der Reaktionszeiten | 51 bis 54 |
| n-back (Buchstaben) | drücken, wenn der Buchstabe derselbe ist wie n Schritte zuvor (n = 1 bis 3) | 61, 62, 63 |
| Reize bewerten und ordnen | Bilder und Töne nacheinander, nach jedem eine Bewertung und bis zu drei weitere Fragen, am Ende eine Rangliste zum Ziehen | 80 bis 84, 89 |
| Paarvergleich | immer zwei Reize gegeneinander: Welcher gefällt besser? Ergebnis: eine Rangliste und wie widerspruchsfrei jemand urteilt | 85, 86 |

* Dauer, Anzahl und Texte ändern Sie im Baustein. Mit **Testlauf** probieren Sie die Aufgabe aus, ohne etwas zu
  speichern. Die Probanden sehen sie in der Sprache der App. Ihre Einstellungen und Ergebnisse behalten die Sprache,
  die die App beim Hinzufügen hatte.
* „Reize bewerten und ordnen“ und „Paarvergleich“ brauchen Bilder oder Töne. Laden Sie sie im Baustein unter
  *Bilder und Töne für das Add-on* hoch. Die Reihenfolge der Reize ist zufällig, wie zugeordnet oder **reihum**:
  Jede Sitzung beginnt einen Reiz später. Das gleicht die Position der Reize aus. Ein vollständig ausbalancierter
  Plan ist es aber nicht.
* Die Marker entstehen im Browser in dem Moment, in dem ein Reiz erscheint oder ein Ton startet. Für ganze
  Abschnitte reicht das. Für ereigniskorrelierte Potenziale, die auf die Millisekunde stimmen müssen, brauchen Sie
  einen Laboraufbau, der die Verzögerung von Bildschirm und Ton misst.

**Fertige Experimente.** **Alpha bei geschlossenen Augen** und **Reize vergleichen** bringen je einen ganzen Termin
mit: Begrüßung, kurze Frage nach dem Befinden, Geräte-Setup, Aufgabe und eine Seite für die Aufnahme, die nur die
Versuchsleitung sieht. Bei „Reize vergleichen“ kommt die Frage nach dem Befinden danach noch einmal. Aufgabe und
Formular legt die App mit an, wenn sie noch fehlen. Gruppen, Geräte und Probanden legen Sie in der Studie fest. Zum
Auswerten gibt es im Analysebaukasten die gleichnamige Vorlage. Schritt für Schritt zeigt es die Anleitung **Zwei
fertige Experimente**.

## 3c. Laborlisten und Kategorien

**Laborlisten** (*Verwaltung → Laborlisten*) gelten für alle Studien. Sie legen einen Eintrag einmal an und wählen ihn
danach nur noch aus.

| Seite | Wofür | Wo es benutzt wird |
|---|---|---|
| Standorte | Räume oder Labore, in denen Sie messen | Angaben einer Studie, Sitzungen, Berichte |
| Gerätemodelle | Geräte mit ihren EEG-Kanälen in der Reihenfolge des Geräts und Standardeinstellungen. *Unicorn Hybrid Black* und *Smartwatch* sind schon da | Aufbau einer Studie, Baustein *Geräte-Setup* |
| Hersteller | Hersteller der Gerätemodelle | Gerätemodelle |
| EEG-Kanäle | Elektrodenpositionen, z. B. Fz, Cz, Pz (10-20-System) | Gerätemodelle |
| Frequenzbänder | die Bänder Ihres Labors, bis zu 12, auch überlappend | Berichte, Studienauswertung und Analysebaukasten, siehe unten |
| Biosignalarten | z. B. Herzfrequenz mit ihrer Einheit. Die Einheit wird mit jeder Aufnahme gespeichert | Biosignalaufnahmen, z. B. von der Smartwatch |
| Kategorien | Etiketten zum Ordnen, siehe unten | jeder Eintrag mit dem Feld *Kategorie* |

**Frequenzbänder.** Der Schalter *Bandleistung mit den Frequenzbändern des Labors rechnen* über der Liste
entscheidet, womit die App rechnet. Ist er aus, gelten Delta 1 bis 4, Theta 4 bis 8, Alpha 8 bis 13, Beta 13 bis 30
und Gamma 30 bis 45 Hz. Ist er an, gilt Ihre Liste. *Relativ* heißt dann: Anteil an der Leistung zwischen der
niedrigsten und der höchsten Bandgrenze.

**Probanden** haben eine eigene Seite (*Durchführen → Probanden*) und ein eigenes Recht, weil ihre Angaben
personenbezogen sind. Ein Klick auf die Kennung öffnet alles zu einem Probanden: *Angaben* (Name und Geburtsdatum
freiwillig), *Zusatzinfos* und *Konto*. Eine Kennung genügt. `p-001` und `P-001` gelten als dieselbe Kennung.

Standorte, Hersteller, Frequenzbänder, Kanäle und Probanden können eigene Zusatzformulare bekommen, z. B.
„Raumtemperatur“ für einen Standort ([Kapitel 4](#4-formulare-und-zusatzangaben)).

**Kategorien** (*Verwaltung → Laborlisten → Kategorien*) sind Etiketten zum Ordnen, z. B. Studien nach „Pilot“ und
„Hauptstudie“. Oben auf der Seite wählen Sie unter *Kategorien für*, was geordnet wird. Jede Art von Eintrag hat ihre
eigene Liste. Die Spalte *Verwendet* zählt die Einträge mit dieser Kategorie.

* Sie wählen eine Kategorie im Eintrag selbst (Feld *Kategorie*). Jede Liste lässt sich danach filtern und
  sortieren.
* **Formulare:** Hier ordnen Kategorien nicht nur. Mit ihnen legen Sie unter *Zusatzformulare* fest, welche
  Einträge welche Formulare bekommen und welche davon Pflicht sind.
* **Sonstige Aufnahme:** Wer in einer Sitzung eine sonstige Aufnahme hochlädt (Baustein *Upload einer Aufnahme*),
  muss eine dieser Kategorien wählen. Legen Sie passende an, z. B. „Video“.
* Der Haken *Kategorien sind Pflicht* über der Liste verlangt für jeden neuen Eintrag eine Kategorie.
* Vor dem Löschen zeigt die App, welche Einträge die Kategorie tragen.

## 4. Formulare und Zusatzangaben

Sie können ein Formular auf zwei Arten verwenden: als **Fragebogen in der Sitzung** (Baustein „Fragebogen“) oder für
**Zusatzangaben (Metadaten)** zu einem Eintrag, etwa die Händigkeit eines Probanden.

**Ein Formular bauen.** Klicken Sie unter *Vorbereiten → Fragebögen* auf **Neues Formular** und geben Sie einen
Namen ein. Das Formular öffnet sich auf einer eigenen Seite. Links stehen die Fragen, rechts sofort die Ansicht der
Probanden.

![Ein Formular mit seinen Fragen und der Ansicht der Probanden](images/de/questionnaire-editor.png)

* **Neue Frage** fragt zuerst nach dem Typ und dann nur nach dem, was dieser Typ braucht. Das Suchfeld daneben
  nimmt eine vorhandene Frage auf. So bleiben Antworten über Formulare hinweg vergleichbar.
* **Pflicht** steht an jeder Frage. Pflichtfragen müssen beantwortet sein, bevor es weitergeht.
* Die Pfeile ändern die Reihenfolge. Über das Menü **⋯** bearbeiten Sie eine Frage, kopieren sie als neue oder
  nehmen sie heraus.
* **Nur zeigen, wenn …** im selben Menü macht eine Frage von einer früheren Antwort abhängig. *Welche Medikamente?*
  erscheint dann nur, wenn *Medikamente heute* mit *Ja* beantwortet ist. Die frühere Frage muss vom Typ Auswahl,
  Ja/Nein, Skala oder Zahl sein. Die Bedingung gilt nur in diesem Formular. Eine verborgene Frage ist keine Pflicht
  und speichert nichts. Im Export bleibt ihre Zelle leer. Die Bedingung wirkt überall, wo jemand das Formular
  ausfüllt. Nur beim Import aus einer Tabelle übernimmt die App die Antworten so, wie sie dort stehen.
* Gehört eine Frage zu mehreren Formularen, steht das dabei. Eine Änderung gilt dann überall.

Die App speichert sofort. In einem Termin erscheint das Formular über den Baustein *Fragebogen*. Der Reiter
*Fragen* zeigt alle Fragen aller Formulare.

**Die Typen der Fragen:**

| Typ | Eingabe in der Sitzung | Gespeichert als | Grenzen |
|---|---|---|---|
| Text | Textfeld | Text | max. Länge |
| Ganze Zahl / Kommazahl | Zahlenfeld | Zahl | min / max |
| Ja/Nein | zwei Knöpfe *Ja* und *Nein*, ohne Klick bleibt die Frage unbeantwortet | true / false, sonst leer | - |
| Skala (Likert) | Punkte, z. B. 1 bis 5, mit Beschriftung der Enden, ab 12 Punkten (z. B. 0 bis 100) ein Schieberegler | Zahl | Bereich (max. 101 Punkte) |
| Einfachauswahl | eine Option | die Option | - |
| **Mehrfachauswahl** | beliebig viele Optionen | Liste der Optionen | mindestens / höchstens angekreuzt |
| Rangfolge | Optionen nach oben/unten schieben oder *Die Reihenfolge stimmt so* | Liste in Rangfolge, sonst leer | - |
| **Datum** | Datumsfeld | `JJJJ-MM-TT` | - |
| **Datum und Uhrzeit** | Datum und Uhrzeit | `JJJJ-MM-TTTHH:MM` | - |
| JSON | Textfeld. Diesen Typ legt nur ein Add-on an, unter *Neue Frage* steht er nicht | JSON (z. B. Ergebnisse eines Add-ons) | - |

**Schieberegler.** Beantwortet ist er erst, wenn ihn jemand bewegt oder angeklickt hat. So entsteht keine Antwort aus
Versehen in der Mitte. Stehen mehrere Skalen mit denselben Punkten und Beschriftungen hintereinander, zeigt die
Sitzung sie als Tabelle. Schieberegler bleiben einzeln.

**Antworten, die allein stehen.** Manche Antworten einer Mehrfachauswahl schließen alle anderen aus, etwa „Nichts
davon“ oder „Keine Angabe“. Welche das sind, kreuzen Sie im Dialog der Frage an. Wer eine davon wählt, wählt damit
alle anderen ab, und umgekehrt. Auch beim Import nimmt die App keine Antwort an, die beides mischt.

**Ein Formular als Datei.** *Als Datei speichern* (Menü **⋯** in der Zeile eines Formulars) speichert es mit allen
Fragen, Einstellungen und Kategorien als `<Name>.eeg-form.json`, ohne Antworten und ohne Personen. In einer anderen
Installation öffnen Sie die Datei mit *Formular aus Datei …*. Die App zeigt zuerst, was mit jeder Frage passiert:
**neu**, **schon da, wird mitbenutzt** (gleicher Name, gleiche Einstellungen) oder **neu, anderer Name** (gleicher
Name, andere Einstellungen, dann „Name (2)“). Erst *Importieren* legt etwas an. Zum Speichern genügt das Recht,
Formulare anzusehen. Zum Übernehmen müssen Sie sie bearbeiten dürfen.

**Ein Formular kopieren.** *Kopieren* im selben Menü legt „Name (2)“ mit denselben Fragen, Pflichtfeldern und
derselben Kategorie an, z. B. für eine Variante eines Fragebogens. Beide Formulare benutzen dieselben Fragen, sie
werden nicht verdoppelt.

**Zusatzformulare an Tabellen (Metadaten).** Formulare lassen sich auch an Einträge anderer Tabellen hängen, z. B.
an Stimuli („Valenz“, „Erregung“), Standorte, Studien, Playlisten, Markergruppen, Hersteller, Kanäle, Sitzungen und
**Probanden** (z. B. Händigkeit, Sehhilfe). Welche Tabelle welche Formular-**Kategorie** bekommt, legen Sie unter
*Vorbereiten → Fragebögen → Zusatzformulare* fest. Dort kann eine Kategorie auch **Pflicht** sein: Einträge ohne
ein solches Formular zeigen in ihrer Tabelle ein Warndreieck, und *Nur unvollständige* zeigt genau diese Einträge.
Bei Sitzungen steht in der Liste der Hinweis „Formular fehlt“, und unter *Daten* gibt es den Filter
*Pflichtformular fehlt*.

In jeder Tabelle mit Zusatzformularen:

* Im Menü **⋯** der Zeile können Sie Formulare ansehen, hinzufügen und bearbeiten.
* **Filter:** Einträge nach Antworten suchen (Text enthält, Zahl größer oder kleiner, Datum vor oder nach, Option
  angekreuzt). Mehrere Regeln verbinden Sie mit UND oder ODER.
* **CSV:** alle Zusatzformulare der Tabelle als Datei, mit einer Zeile je Eintrag und einer Spalte je Frage (bei
  Mehrfachauswahl und Rangfolge eine Spalte je Option). Sie können die Datei ändern und über *Daten importieren →
  Formulare einer Tabelle* wieder einlesen.

Formulare von Probanden sehen nur Konten mit dem Recht *Probanden*. Hat ein Proband ein eigenes Konto, sieht er
seine unter *Meine Daten*.

<a id="5-eine-sitzung-durchfuhren-versuchsleitung"></a>

## 5. Eine Sitzung durchführen (Versuchsleitung)

**Zwei Wege für die Aufnahme.**

* *Einfach:* Der Unicorn Recorder nimmt das EEG auf, die Präsentation schickt jeden Marker direkt dorthin, und Sie
  laden die Datei danach in der Sitzung hoch. Den Puls einer Uhr oder ein anderes Signal speichert die App in der
  Sitzung. Sie brauchen dafür weder LSL noch LabRecorder.
* *Alles in einer Datei:* Mit LSL und LabRecorder landen EEG, Marker und weitere Geräte in einer XDF-Datei mit
  gemeinsamer Zeitbasis (*Geräte & Aufnahme*). Das ist nötig, wenn zwei Geräte auf Millisekunden zusammenpassen
  müssen.

Beide Wege lassen sich verbinden, und es geht auch ohne EEG. Was aufgenommen wird, wählen Sie in der Präsentation
rechts im Fenster **Aufnahme**:

* **EEG mit dem Unicorn Recorder:** Das Fenster zeigt, wohin die Marker gehen (Standard: dieser Rechner, Port 1000).
  *Testmarker senden* schickt einen Marker zur Probe. Er muss im Unicorn Recorder zu sehen sein. Läuft der Unicorn
  Recorder auf einem anderen Rechner oder mit einem anderen Port, hilft *Ziel ändern*. Die Datei laden Sie danach in
  der Sitzung hoch ([Kapitel 7](#7-auswertung), *Biosignale*).
* **Puls von der Uhr in die Sitzung:** Die Aufnahme startet und stoppt mit der Präsentation. Dafür muss eine
  Sitzung gewählt sein. Ist für den Termin eine Uhr geplant (ein Gerät ohne EEG), setzt die App den Haken selbst,
  sobald sie sendet. Ändern Sie ihn, merkt sich der Browser Ihre Wahl. Sendet eine angehakte Uhr noch nicht, oder
  sendet eine Uhr und nichts nimmt sie auf, steht das in der Vorprüfung.
* **Alle Geräte in eine Datei (LSL):** LabRecorder startet und stoppt mit der Präsentation.

Im Protokoll der Sitzung stehen die Marker immer, auch wenn nichts angehakt ist.

Brauchen Sie LSL nie, blenden Sie *EEG & Biosignale* unter *Verwaltung → Einstellungen → Bereiche ein- und
ausblenden* aus. Die Präsentation bietet dann keine LSL-Aufnahme mehr an.

**Der Ablauf.**

![Die Seite Sitzungen: oben eine neue Sitzung starten, darunter alle Sitzungen mit ihrem Stand](images/de/start-session.png)

1. **Starten:** Wählen Sie unter *Durchführen → Sitzungen* oben Studie und Proband. Einen neuen Probanden legen Sie
   mit **Neu** daneben an, die nächste freie Kennung steht schon da. Gibt es die Person schon, tippen Sie dort ihre
   Kennung ein. Die App nennt zur Kontrolle den Namen, und *Speichern* nimmt sie in die Studie auf. Ist es eine
   andere Person, ändern Sie die Kennung. Der nächste offene Termin ist eingetragen, Sie können ihn ändern. *Wer
   füllt aus?* legt fest, wo: *An diesem Computer*, *An diesem Computer, gesperrt* (Probandenmodus), *Mit dem Handy*
   (im Labornetz) oder *Im eigenen Konto*. *Gesperrt* und *Mit dem Handy* bleiben für die nächsten Probanden gewählt,
   bis Sie die App schließen. Standort und *Seiten zeigen für* (alle, nur Proband, nur Versuchsleitung) stehen
   eingeklappt unter *Weitere Angaben*. Bei *gesperrt* ist dort *Nur Proband* gewählt, Seiten für die Versuchsleitung
   bleiben also weg. Noch schneller geht es über die Liste darunter: Unter *Als Nächstes* steht, wer mit welchem
   Termin dran ist, mit einem Knopf *Starten*.
2. **Durchführen:** Die Sitzung zeigt eine Seite nach der anderen und oben einen Balken für den Fortschritt. Was nur
   die Versuchsleitung braucht, steht oben rechts unter *Versuchsleitung*: Proband und Gruppe, *Notiz zur Sitzung*,
   *Stimuluspräsentation*, *Geräte & Aufnahme* und *Unterbrechen*. Die App speichert die Antworten bei jedem
   Seitenwechsel. Eine unterbrochene Sitzung steht unter *Sitzungen* ganz oben bei *Angefangen*. **Fortsetzen** öffnet
   sie an derselben Stelle. Auf der letzten Seite steht ein Knopf für die nächste Sitzung. Er nennt die Kennung des
   nächsten Probanden, der denselben Termin noch vor sich hat, und startet ihn mit einem Klick.
   Ungültige Eingaben und fehlende Pflichtfragen zeigt die App sofort. Zahlen mit Nachkommastellen gehen mit Komma und
   mit Punkt (`7,5` oder `7.5`), Tausender ohne Trennzeichen (`1000`). Hat der Proband bei diesem Termin schon eine
   Sitzung, wählen Sie *Fortsetzen* oder *Antworten löschen & neu beginnen*. Der Neustart löscht die Antworten.
   Aufnahmen, Geräte-Setups, Lesebestätigungen und die Protokolle früherer Präsentationen bleiben erhalten.
   Haben Sie aus Versehen gestartet, nehmen Sie in der Liste *Leere Sitzung verwerfen* (Papierkorb). Das geht, solange
   nichts gespeichert ist, und braucht nur das Recht *Sitzungen: Bearbeiten*. Füllt gerade jemand die erste Seite aus,
   gehen diese Eingaben verloren. Lief eine Sitzung unter der falschen Kennung, wählen Sie im Menü **⋯** der Zeile
   *Anderem Probanden zuordnen* ([Kapitel 12](#12-haufige-fragen)).
3. **Präsentation:** Hat der Termin einen Baustein *Präsentation*, öffnet **Präsentation öffnen** sie mit Sitzung,
   Playlist und Markern, und *Zurück zur Sitzung* führt an dieselbe Stelle. Wurde sie noch nicht ganz gezeigt, fragt
   *Weiter* nach. Fehlt am Ende der Sitzung noch etwas, nennt die letzte Seite, welche Seiten offen sind. Hat der
   Termin keinen solchen Baustein, öffnen Sie *Durchführen → Präsentation*, wählen oben Sitzung, Playlist und
   Markergruppe und klicken auf **Start**.
4. **Alle Geräte in eine Datei (LSL)** (freiwillig): Die App startet und stoppt LabRecorder und ordnet die XDF-Datei
   der Sitzung zu.
5. **Geräte-Setup:** Halten Sie in der Sitzung Kanalqualität und geänderte Einstellungen fest.
6. **Notizen:** Vorkommnisse und Abweichungen schreiben Sie gleich in der laufenden Sitzung auf (*Versuchsleitung →
   Notiz zur Sitzung*), später unter *Sitzungen* (*Notizen bearbeiten*) oder im Bericht. Sitzt der Proband vor
   demselben Bildschirm, kann er mitlesen. Hat jemand anderes die Notiz inzwischen geändert, zeigt die App beim
   Speichern beide Fassungen untereinander.

**Rechner und Bildschirm bleiben an.** Solange eine Präsentation, eine Aufnahme, ein Film, ein Ton oder ein Add-on
läuft, hält die App Rechner und Bildschirm wach, auch wenn niemand Maus oder Tastatur berührt. Das gilt auch für ein
Bild, solange *Mindestens anzeigen* läuft, und für eine Galerie, die von selbst weitergeht. Dazu muss ein Fenster der
App zu sehen sein. Ist sie minimiert oder ganz von einem anderen Programm verdeckt, gilt die Einstellung von Windows.
Nur eine LSL-Aufnahme hält den Rechner auch dann wach. Fragebögen, der Probandenmodus und eine Aufnahme nur im
Unicorn Recorder halten nichts wach, auch dort gilt die Einstellung von Windows.
Klappt jemand den Deckel zu, drückt jemand den Netzschalter oder ist der Akku leer, geht der Rechner trotzdem aus.
Lassen Sie einen Laptop beim Messen offen und am Netzteil. Tablets und Handys im Labornetz richten sich nach ihrer
eigenen Einstellung. Stellen Sie die Zeit bis zum Abschalten dort vorher lang genug ein.

**Die Präsentation.** In der Mitte steht die Bühne. Dort laufen die Stimuli. Darunter liegt die Playlist als
Filmstreifen: Unter jedem Bild stehen Dauer und Markerwert, ein roter Strich zeigt, wo der Durchlauf gerade ist.
Ganz unten sind **Start** und **Stopp**, die Zeit und ein Satz, was gerade läuft und was danach kommt.

![Präsentation: Bühne, Filmstreifen und Fenster](images/de/presentation.png)

* **Drei Angaben oben.** Dort wählen Sie Sitzung, Playlist und Markergruppe. Die Felder suchen beim Tippen auch nach
  Studie, Proband und Kategorie. Ohne Sitzung ist es ein Testlauf. Tippen Sie nach der Wahl einer Sitzung etwas Neues
  ein, gilt die alte nicht mehr. *Start* bleibt dann gesperrt, bis Sie eine Sitzung oder *Keine Sitzung (Testlauf)*
  wählen. Nach dem ersten Durchlauf merkt sich die App, welche Markergruppe und welche Marker zu einer Playlist
  gehören, und trägt sie beim nächsten Mal ein. Ist für den Termin eine andere Playlist geplant, warnt die Vorprüfung.
  Sind mehrere Präsentationen geplant, wählt **Noch eine Präsentation** nach dem Ende die nächste aus, die noch fehlt.
* **Vorprüfung.** Auf der Bühne steht, was noch fehlt. Ein Klick auf eine Zeile führt direkt dorthin. Ein grauer
  leerer Kreis heißt, dass Sie noch etwas wählen müssen. Rot ist ein echtes Problem (z. B. Engine nicht verbunden).
  Was in Ordnung ist, steht eingeklappt darunter.
    * Lässt sich ein Bild, Ton oder Film nicht laden, steht sein Name dort, und der Start bleibt gesperrt. Ein
      Klick auf die Zeile versucht es noch einmal.
    * Würde der Proband auch die Bedienung sehen, steht dort eine gelbe Zeile. Ein Klick darauf schaltet Vollbild
      ein. *Start* finden Sie dann auf der Bühne.
* **Fenster rechts.** *Aufnahme*, *Signale*, *Marker*, *Optionen*, *Ablauf* und *Protokoll* öffnen und schließen
  Sie einzeln. **Alles öffnen** zeigt alles auf einmal, **Alles schließen** räumt wieder auf. Der Browser merkt
  sich, was offen war.
* **Optionen.** Hier stehen die gemischte Reihenfolge, Übergangsmarker, das Warten nach jedem Stimulus (schwarzes
  Bild), das Quadrat für die Fotodiode und die Pause. Hat die Studie den Ablauf festgelegt, sind sie gesperrt. **Für
  diese Sitzung ändern** gibt sie frei, **Wie geplant** stellt den festgelegten Ablauf wieder her. Eine Abweichung
  zeigt die Vorprüfung, und der Bericht nennt sie. Der letzte Stimulus bekommt keinen Marker *Übergang Start*, weil
  keiner mehr folgt.
* **Probandenfenster.** Der Knopf auf der Bühne öffnet ein zweites Fenster nur für den Probanden. Ziehen Sie es auf
  den zweiten Bildschirm und klicken Sie einmal hinein, dann füllt es den Bildschirm. Der Proband sieht nur die
  Stimuli, ohne Knöpfe und ohne Mauszeiger. Sie behalten die Steuerung und eine kleine Ansicht. Vor dem Start liest
  der Proband dort „Gleich geht es los.“
    * Schließt jemand das Fenster mitten im Durchlauf, laufen die Stimuli in Ihrem Fenster weiter. Ein Film macht
      an derselben Stelle weiter. Das Protokoll vermerkt es.
    * Ist das Fenster verdeckt, warnt die App. Der Durchlauf geht weiter, aber der Proband sieht nichts.
    * Auf *Nächster Stimulus* klickt die Versuchsleitung. Soll der Proband selbst weiterklicken, nehmen Sie
      *Vollbild* ohne Probandenfenster.
    * Mit Probandenfenster kommen Marker einige Millisekunden später an, und die Verzögerung schwankt etwas mehr.
      Kommt es auf jede Millisekunde an, nehmen Sie *Vollbild* oder messen Sie mit der Fotodiode nach.
* **Töne.** Bei einem Ton zeigt die Bühne nur ein Notensymbol. Den Namen der Datei sehen nur Sie, in der Leiste
  unten.
* **Protokoll.** Jeder Marker steht dort mit Bestätigung. Läuft ein Film oder Ton nicht an, steht das dort und in der
  Leiste unten. Weiter geht es mit *Nächster Stimulus*.
* **Wenn der Server kurz ausfällt.** Die Präsentation läuft weiter, und die App speichert das Protokoll, sobald er
  wieder da ist. Lassen Sie die Seite so lange offen. Verlassen Sie sie mitten im Durchlauf, fragt die App nach.

**Geräte & Aufnahme.** Hier verbinden Sie Uhr und EEG, sehen ihre Signale live und nehmen ohne Stimuli auf. Die Bühne
zeigt das gewählte Signal groß, darunter liegt jedes Signal als Kachel, ganz unten ist der Knopf *Aufnahme starten*.

![Geräte & Aufnahme: der Puls der letzten Minuten](images/de/live-heart-rate.png)

* **Puls.** Links steht der aktuelle Wert groß, darunter der mittlere, niedrigste und höchste Wert. Rechts sehen Sie den
  Verlauf der letzten zwei Minuten. Kommt zehn Sekunden nichts an, steht dort *kein Signal*, und die Linie bekommt
  eine Lücke. Senden zwei Uhren gleichzeitig, warnt die App hier und bei der Präsentation. Schalten Sie dann eine aus,
  denn in der Aufnahme lassen sich ihre Werte nicht mehr trennen.
* **Aufnahme.** Haken Sie rechts an, was aufgenommen wird: *Puls in die Sitzung*, *Alle Geräte in eine Datei (LSL)*
  oder beides. Für den Puls muss oben eine Sitzung gewählt sein. Unter *Gerät, Quelle und Notizen* ergänzen Sie
  Einzelheiten. Antwortet die Engine nicht und kommt kein Signal an, bleibt *Aufnahme starten* gesperrt. Kommt kein
  Puls an, während ein anderes Gerät sendet, sagt die App, dass dieses Gerät so nicht aufgenommen wird. Haken Sie dann
  *Alle Geräte in eine Datei (LSL)* an.
* **Geräte.** Hier starten Sie die Verbindung: Uhr oder Brustgurt über Bluetooth, eine Uhr-App über das WLAN,
  Unicorn über LSL oder ein Testsignal ohne Gerät. *Sichtbare Streams* nennt, was LabRecorder aufnehmen würde.
  **Live ansehen** daneben zeigt den Stream sofort, egal von welchem Hersteller das Gerät ist.
* **Qualität.** Sobald ein EEG sendet, steht hier für jede Elektrode, ob das Signal gut ist.
* **Dateien.** Hier liegen die Aufnahmen der Sitzung. Darunter stehen die Dateien aus dem Aufnahmeordner (XDF, CSV,
  BDF und EDF). Mit *Dateien wählen* oder durch Hineinziehen kommen Dateien aus einem anderen Ordner dazu.
    * **Viele Sitzungen auf einmal:** Jede Datei hat ein Feld *Sitzung*. Nennt der Dateiname Kennung und Termin, zum
      Beispiel `VP08_Musik.csv`, ist die Sitzung schon eingetragen. Das klappt auch mit der Kennung allein, wenn der
      Proband am Tag der Aufnahme genau eine Sitzung hatte. Ist etwas nicht eindeutig, bleibt das Feld leer.
      **Alle zugeordneten importieren** übernimmt alle Dateien, bei denen eine Sitzung steht. Danach steht je Datei
      da, was passiert ist.
    * **Eine Datei:** Wählen Sie die Sitzung bei der Datei oder oben auf der Seite und klicken Sie auf *Importieren*.
    * Nennt der Dateiname die Kennung eines anderen Probanden, warnt die App, hier und beim Hochladen in der Sitzung.
      Übernehmen können Sie die Datei trotzdem.
    * Ist im Termin noch genau ein Platz zum Hochladen einer Aufnahme frei, legt die App die Datei dort ab und die
      Seite gilt als erledigt. Dateien aus dem Aufnahmeordner liegen danach im Unterordner `imported`.
* **Technik.** Hier stehen Netzwerk, Ordner, Name des Markerstreams und Versionen.

LabRecorder und Netzwerk:

* **LabRecorder:** Läuft er nicht, startet ihn der Knopf **LabRecorder starten**, mit eingeschalteter
  Fernsteuerung. Das Setup bringt LabRecorder mit. Die App findet ihn dort und an den üblichen Orten. Einen anderen
  Ort tragen Sie unter *Technik* ein.
* **Mit der Präsentation** startet und stoppt LabRecorder, sobald dort *Alle Geräte in eine Datei (LSL)* angehakt
  ist. Soll die Aufnahme schon vorher laufen, starten Sie sie unter *Geräte & Aufnahme*. Die Präsentation übernimmt
  sie dann und beendet sie am Schluss.
* **Vor jedem Start** prüft die App LabRecorder und die Streams neu. War vorher ein EEG zu sehen und jetzt nicht
  mehr, startet sie erst beim zweiten Klick. Läuft noch die Aufnahme einer anderen Sitzung, stoppen Sie diese
  zuerst.
* **Während der Aufnahme** warnt die App, wenn LabRecorder nicht mehr antwortet, die Datei nicht mehr wächst oder
  LabRecorder den Markerstream nicht aufzeichnet, z. B. kurz nach einem Neustart der Engine. Marker, die deshalb in
  der Datei fehlen, stehen im Protokoll der Präsentation als „nicht in der LSL-Aufnahme“. Das gilt für Aufnahmen,
  die Sie in der App gestartet haben.
  Schließen Sie das Fenster, bevor die Datei in der Sitzung ist, fragt sie nach. Die Datei kommt immer in die Sitzung,
  für die sie aufgenommen wurde, auch wenn das Programm zwischendurch neu gestartet wurde.
* **Mehrere Rechner:** Im Modus *Lokal* nimmt LabRecorder nur die Streams dieses Rechners auf. Im Modus *Labor*
  kommen auch Streams anderer Rechner in die Datei. Die Prüfung nennt sie vor dem Start.
* **Speicherplatz:** Die Prüfung zeigt den freien Speicherplatz des Aufnahmeordners. Unter 1 GB warnt die App und
  nennt, wie viele Stunden EEG ungefähr noch passen. Unter 100 MB startet die Aufnahme nicht, weil eine volle
  Festplatte sie mitten in der Sitzung abbrechen würde.
* **Andere Signale:** Schickt eine Uhr, ein Handy oder ein kleines Programm ein anderes Signal (z. B.
  Hautleitwert), bekommt es eine eigene Kachel. Name und Einheit kommen aus *Verwaltung → Laborlisten →
  Biosignalarten* (gleiches Kürzel). Sendet das Gerät über das WLAN, starten Sie das Programm mit **EEG Framework
  im Labornetz (für Tablets)**. Beim normalen Start ist es im Netz nicht erreichbar.

**Fragebogen für zu Hause.** Soll der Proband einen Fragebogen schon vor dem Termin ausfüllen, geht das ohne Konto per
E-Mail: [Kapitel 5a](#5a-fragebogen-fur-zu-hause).

**Probandenmodus.** Das Fenster zeigt nur diese Sitzung. Verlassen lässt es sich mit **Beenden** oben rechts und PIN
oder Passwort. Nach fünf falschen Versuchen ist das Konto fünf Minuten gesperrt (voreingestellt). Ist in der Sitzung noch
etwas offen, zum Beispiel eine Präsentation, sind Sie danach gleich auf dieser Seite. Sonst öffnet sich die Liste der
Sitzungen. Soll der Proband im Probandenmodus weitermachen, wählen Sie *Versuchsleitung → Unterbrechen* und dann
*Fortsetzen*.

<a id="5a-fragebogen-fur-zu-hause"></a>

## 5a. Fragebogen für zu Hause

Probanden können den Fragebogen eines Termins **zu Hause** ausfüllen, ohne Konto, ohne Installation und ohne Internet.
Sie verschicken nur eine Datei per E-Mail. Alles dazu steht auf der Seite *Durchführen → Fragebogen für zu Hause*.

![Fragebogen für zu Hause: Datei erstellen, verschicken, Antwort einlesen](images/de/questionnaire-at-home.png)

**So läuft es ab:**

1. **Datei erstellen.** Wählen Sie Studie und Termin. Die Liste zeigt alle Probanden der Studie mit ihrem Stand
   (*noch keine Datei*, *Datei erstellt, Antwort fehlt*, *Antwort eingelesen*, *im Labor angefangen*). Warten Sie bei
   einem Termin auf Antworten, ist er schon gewählt. Haken Sie die Probanden an und klicken Sie auf **Datei
   erstellen**. Bei einem Probanden entsteht `Fragebogen_<Kennung>_Termin<Nr>.html`, bei mehreren eine ZIP-Datei mit
   einer Datei je Proband. Zwei Felder sind freiwillig: **Antwort an (E-Mail-Adresse)** erscheint am Ende des
   Fragebogens, **Hinweis für die Probanden** auf der ersten Seite, z. B. „Bitte bis Freitag ausfüllen“. Gibt es die
   Sitzung noch nicht, legt die App sie dabei an.
2. **Per E-Mail schicken.** Öffnen Sie die Datei zuerst selbst mit einem Doppelklick. So sieht sie auch der
   Proband. Senden Sie sie dann mit Ihrem eigenen Mailprogramm als Anhang. **E-Mail-Vorlage anzeigen** gibt Ihnen
   Betreff und Text mit Anleitung und Frist, zum Kopieren oder direkt im Mailprogramm. Die Datei hängen Sie selbst
   an. Bei vielen Probanden hilft der Haken *E-Mail-Entwürfe dazulegen*, siehe unten.
3. **Der Proband füllt aus.** Er öffnet den Anhang im Browser seines Computers, beantwortet die Fragen Seite für
   Seite (Deutsch oder Englisch, Pflichtfragen und Grenzwerte werden wie im Labor geprüft, eine Pause ist möglich)
   und wählt am Ende **Antwortdatei speichern**. Die Datei `Antwort_<Kennung>_Termin<Nr>.json` schickt er als
   Anhang zurück.
4. **Antwort einlesen.** Wählen Sie auf derselben Seite unter *Antwort einlesen* die Antwortdateien oder ziehen Sie sie
   in das Feld, auch viele auf einmal. Es gehen auch eine ZIP-Datei mit Antwortdateien und gespeicherte E-Mails
   (`.eml`): Die App holt die Antwortdatei oder den Antwortcode selbst heraus. Klicken Sie dann auf **Prüfen**. Die App
   zeigt je Datei, zu welchem Probanden und Termin sie gehört und was sie speichern würde. Dateien mit Problemen
   stehen oben. Erst **Antworten speichern** schreibt die Antworten in die Sitzung. Bericht, Export und Auswertung
   behandeln sie dann wie Antworten aus dem Labor. Hat ein Proband zwei Antwortdateien geschickt, nimmt die App die
   neuere und meldet die ältere.

**E-Mails an viele Probanden.** Mit dem Haken **E-Mail-Entwürfe dazulegen** liegt im ZIP ein Ordner `E-Mails` mit einem
Entwurf je Proband, zum Beispiel `E-Mail_VP07_Termin3.eml`. Betreff, Text und der richtige Fragebogen im Anhang sind
schon darin. Den Text ändern Sie vor dem Erstellen auf der Seite. Entpacken Sie das ZIP, öffnen Sie einen Entwurf,
tragen Sie den Empfänger ein und senden Sie ihn. Die App fragt nie nach den Adressen Ihrer Probanden und speichert
keine. Das klappt mit dem klassischen Outlook und mit Thunderbird (dort *Als neue Nachricht bearbeiten*). Das neue
Outlook und Mailseiten im Browser öffnen solche Entwürfe nicht zuverlässig. Dann hängen Sie die Dateien selbst an.

**An fehlende Antworten erinnern.** Unter der Liste öffnet **Erinnerung schreiben** einen Text für alle, deren Antwort
noch fehlt, und nennt ihre Kennungen. Wer alle Fragen schon im Labor beantwortet hat, zählt nicht dazu (*im Labor
ausgefüllt*). Eine neue Datei brauchen Sie dafür nicht, die alte gilt weiter. Das *seit* in der Liste zählt
ab der ersten Datei, auch wenn Sie später eine neue erstellen.

**Links statt Dateien.** Läuft die App im Labornetz oder unter einer öffentlichen Adresse, steht neben *Datei erstellen*
der Knopf **Links statt Dateien**. Jeder gewählte Proband bekommt einen eigenen Link mit Code und füllt den Fragebogen auf
dem Handy oder am Computer aus. Die Antworten stehen sofort in der Sitzung. Sie bekommen eine Tabelle mit Kennung, Link,
Code und Gültigkeit, zum Beispiel für einen Serienbrief, und können **Alle Zettel drucken**. Links, die noch gelten,
behalten ihren Code. Wer schon fertig ist, bekommt keinen. Behandeln Sie die Tabelle und die Zettel wie ein Passwort.
Im Labornetz gehen die Links nur dort, nicht zu Hause.

**Was in die Datei kommt.** Die Texte und Fragebögen der Seiten, die Probanden sehen dürfen, mit allen Fragetypen.
**Nicht** in der Datei sind Seiten nur für das Team, Bilder, Töne, Videos, Dokumente mit Lesebestätigung, Add-ons,
Geräte-Setup und Aufnahmen. Diese Teile brauchen den Laborrechner und bleiben für den Termin im Labor. Die Seite nennt
vor dem Erstellen, was in der Datei ist und was für das Labor bleibt. Ein Termin kann also zu Hause beginnen
(Fragebogen) und im Labor weitergehen (Messung).

**Datenschutz.** In der Datei und in der Antwort steht nur die **Kennung** des Probanden, nie der Name und nie die
Gruppe. Die Datei lädt nichts aus dem Internet und sendet nichts dorthin. Die Antworten verlassen den Computer des
Probanden erst mit seiner E-Mail. E-Mails sind meist nicht verschlüsselt, deshalb steht die Kennung statt des
Namens darin.

**Wenn etwas nicht klappt:**

| Was passiert | Was hilft |
|---|---|
| Das Mailprogramm lehnt den HTML-Anhang ab. | Packen Sie die Datei in eine ZIP-Datei (Rechtsklick → *Senden an → ZIP-komprimierter Ordner*) oder teilen Sie sie über die Cloud Ihrer Hochschule. |
| Der Proband kann keinen Anhang zurückschicken. | Er öffnet am Ende des Fragebogens *Der Anhang funktioniert nicht?* und kopiert den **Antwortcode** (Text zwischen `EEG-ANTWORT:` und `:ENDE`) in seine E-Mail. Sie wählen auf der Seite *Antwortcode aus einer E-Mail einfügen* und fügen den Text der E-Mail ein. |
| Der Proband schickt den Fragebogen selbst zurück statt der Antwortdatei. | Die App erkennt das und weist Sie darauf hin. Der Proband öffnet die Datei noch einmal und wählt am Ende *Antwortdatei speichern*. Seine Eingaben sind noch da. |
| Der Anhang lässt sich am Handy nicht ausfüllen. | Die Datei ist für den Browser an einem Computer gemacht (Firefox, Chrome, Edge, Safari). |
| Eine gespeicherte E-Mail endet auf `.msg`. | Dieses Format von Outlook liest die App nicht. Öffnen Sie die E-Mail, speichern Sie den Anhang und wählen Sie ihn aus. |
| In der Sitzung steht schon eine andere Antwort. | Die vorhandene Antwort bleibt, und die Prüfung weist darauf hin. Überschrieben wird sie nur mit dem Haken *Antworten … durch die aus der Datei ersetzen*. Eine leere Antwort in der Datei löscht nie eine vorhandene. |
| „Die Sitzung wurde zurückgesetzt …“ | Beim Zurücksetzen einer Sitzung verfallen vorher erstellte Dateien. Erstellen und schicken Sie eine neue. |
| Eine Datei ging an den falschen Probanden. | Die Antwort landet immer in der Sitzung, für die Sie die Datei erstellt haben. Welche das ist, zeigen die Kennung im Kopf des Fragebogens und die Prüfung. Setzen Sie im Zweifel die Sitzung zurück und erstellen Sie neue Dateien. Haben Sie die Antwort schon eingelesen, ordnen Sie die Sitzung dem richtigen Probanden zu ([Kapitel 12](#12-haufige-fragen)). |
| „Der Termin gehört inzwischen einem anderen Probanden …“ | Sie haben die Sitzung nach dem Erstellen der Datei einem anderen Probanden zugeordnet. Die Datei gilt nur für den Probanden, für den Sie sie erstellt haben. Erstellen Sie bei Bedarf eine neue. |

Ein Briefumschlag unter *Sitzungen* und im Bericht zeigt, ob eine Datei erstellt wurde und ob die Antwort schon
eingelesen ist. Sie brauchen das Recht *Sitzungen: Bearbeiten*, auch als Studienrolle.

## 6. Nach der Sitzung: Verlauf, Berichte, Export, Import

* **Sitzungen** (*Durchführen → Sitzungen*): alle Sitzungen in den drei Abschnitten *Angefangen*, *Als Nächstes* (noch
  nicht gestartet) und *Abgeschlossen*. Das Suchfeld findet Probanden, Termine, Standorte und Notizen. Ist oben eine
  Studie gewählt, zeigt die Liste nur diese. Unter *Filter* stehen Zeitraum, Termin, Standort, Daten (ohne Aufnahme,
  Markerabweichung, offene Lesebestätigung, Kanalprobleme, Notizen, Pflichtformular fehlt) und Zusatzangaben. *Export*
  oben rechts exportiert genau die Sitzungen der Liste. *Aufheben* auf der Exportseite nimmt wieder alle.
* **Berichte:** *Bericht* in der Zeile zeigt eine Sitzung, ein Klick auf den Probanden alle seine Sitzungen, ein
  Klick auf den Termin alle Sitzungen dieses Termins. Alles lässt sich drucken.
* **Export** (*Auswerten → Export*): Links wählen Sie die Sitzungen. *Nur abgeschlossene Sitzungen* lässt angefangene
  weg, unter *Fragebögen* haken Sie an, welche in die Datei sollen. Rechts wählen Sie eines von fünf Formaten:
    * **Tabelle je Sitzung (breit):** eine Zeile je Sitzung, eine Spalte je Frage. Damit vergleichen Sie Gruppen.
      Diese Tabelle können Sie auch korrigieren und wieder einlesen. Steht dasselbe Formular im Termin und in den
      Zusatzangaben der Sitzung, bekommen die Zusatzangaben eigene Spalten mit „(2)“.
    * **Tabelle je Proband:** eine Zeile je Proband, die Antworten aller Termine nebeneinander. Die Spalten heißen
      „Termin - Formular - Frage“. SPSS und JASP brauchen sie so, wenn Sie dieselben Personen unter mehreren
      Bedingungen vergleichen. Ist ein Proband in zwei Gruppen, hat er für jede eine Zeile.
    * **Tabelle je Antwort (lang):** eine Zeile je Antwort, zum Weiterverarbeiten in R oder Python.
    * **ZIP mit allem:** alle drei Tabellen, dazu Geräte-Setups, Aufnahmen, Biosignale, Marker und ein
      Auswerteskript für XDF.
    * **BIDS (EEG-Standard):** Ordner nach dem Standard der Hirnforschung, zum Auswerten mit MNE oder EEGLAB oder zum
      Veröffentlichen. Er enthält Aufnahmen und Marker, keine Antworten. Die Originaldateien liegen unter der Kennung
      bei. In ihren Kopfdaten können Namen stehen. Mit *Originaldateien weglassen* bleiben sie draußen.

![Der Export: links die Sitzungen und Fragebögen, rechts das Format und die Dateiart](images/de/export.png)

* **Was die Spalten bedeuten:** **Erklärung der Spalten herunterladen** gibt Ihnen eine Liste mit jeder Spalte, ihrer
  Frage und den möglichen Werten, bei Skalen mit der Richtung (z. B. „1 = gar nicht, 5 = sehr“). In einer Excel-Datei
  liegt sie als zweites Blatt bei, im ZIP als `codebook`.
* **Dateiart:** Eingestellt ist die Excel-Datei. Öffnen Sie eine CSV-Datei in Excel, macht Excel aus einer Kennung oder
  Antwort wie „1-2“ ein Datum und aus „007“ eine 7. In der Excel-Datei bleibt beides, wie es ist. CSV ist richtig, wenn
  R, Python oder SPSS die Datei liest. Mit Semikolon haben Dezimalzahlen ein Komma (`7,5`), mit Komma einen Punkt
  (`7.5`). Beginnt eine Antwort wie eine Formel (z. B. mit `=`), steht in der CSV-Datei ein `'` davor, damit Excel sie
  nicht ausführt. Beim Einlesen nimmt die App es wieder weg. In eine Zelle von Excel passen 32.767 Zeichen. Ist eine
  Antwort länger, z. B. die Einzelwerte einer Aufgabe mit mehreren hundert Durchgängen, geht der Export nur als CSV.
* **Andere CSV-Dateien der App in Excel:** Tabellen der Auswertung, Zusatzformulare und Vorlagen für den Import gibt es
  nur als CSV. Kommen darin Werte wie „1-2“ vor, öffnen Sie die Datei nicht mit einem Doppelklick, sondern in Excel mit
  *Daten → Aus Text/CSV*. Schalten Sie im Vorschaufenster die Erkennung der Datentypen aus.
* **Beim nächsten Mal:** Der Dateiname nennt die Studie, den Inhalt und die Zeit. Über **Herunterladen** steht, wie Sie
  diese Studie in diesem Browser zuletzt exportiert haben. *Wieder so einstellen* übernimmt die Auswahl.
* **Namen:** Die Tabellen enthalten weder Namen noch Geburtsdatum, nur das Alter bei der Sitzung. Notizen und Aufnahmen
  können Namen enthalten. Übungsstudien fehlen im Export über alle Studien.

  Datei öffnen in:

  | Programm | Dateiart | So geht es |
  | --- | --- | --- |
  | Excel | Excel-Datei | Doppelklick |
  | SPSS | Excel-Datei | *Datei → Daten importieren → Excel*, erstes Blatt, Variablennamen aus der ersten Zeile. Lange Spaltennamen kürzt SPSS, der ganze Name steht dann als Beschriftung dabei. |
  | JASP | Excel-Datei | *Öffnen → Computer*. Danach bei jeder Variablen prüfen, ob JASP sie als Skala oder als Gruppe liest. |
  | R | Excel-Datei oder CSV | `readxl::read_excel("Datei.xlsx")`. CSV mit Semikolon: `read.csv2("Datei.csv", check.names = FALSE, fileEncoding = "UTF-8-BOM")`, mit Komma `read.csv` statt `read.csv2`. |

* **Import** (*Auswerten → Daten importieren*): Probandenlisten, Fragebogenantworten (z. B. von Papierbögen),
  Zusatzangaben je Sitzung (z. B. Ergebnisse aus MNE, EEGLAB oder R) und Formulare einer Tabelle, als CSV oder
  Excel. *Prüfen* zeigt zuerst für jede Zeile, was passieren würde. Erst *Importieren* speichert. Unter
  *Vorhandene Werte* wählen Sie, ob die App nur leere Felder füllt oder vorhandene Werte überschreibt. Leere Zellen
  löschen nie etwas.
    * **Probandenliste aus Excel:** Am schnellsten geht es aus der Studie heraus: Reiter *Probanden*, *Probanden
      hinzufügen*, dann *Liste einlesen*. Die Studie ist dort schon gewählt.
    * **Spalten zuordnen:** Heißen Spalten anders als erwartet, fragt die App nach dem Prüfen, was darin steht. Fragen
      mit demselben Wortlaut schlägt sie selbst vor. Fehlt der Termin, wählen Sie einen für alle Zeilen. *Noch einmal
      prüfen* zeigt das neue Ergebnis. Der Browser merkt sich die Zuordnung für die nächste Datei mit denselben
      Spalten. Auch Spalten, die der Import nicht übernimmt, stehen dort mit Namen, zum Beispiel eine Bemerkung in
      der Probandenliste.
    * **Alt und neu:** Ein Klick auf die Zahl in der Spalte *Werte* zeigt jede Änderung mit dem bisherigen und dem neuen
      Wert. Werden vorhandene Werte ersetzt, steht es gelb über der Liste.
    * **Fehlerzeilen:** Zeilen mit Fehlern überspringt der Import. *Fehlerzeilen herunterladen* gibt sie als eigene
      Datei mit dem Grund in der letzten Spalte. Verbessern Sie sie dort und lesen Sie nur diese Datei noch einmal ein.
    * **Zurücknehmen:** Nach dem Import steht dort *Import zurücknehmen*. Angelegte Probanden und Sitzungen
      verschwinden wieder, ersetzte Werte kommen zurück. Was inzwischen jemand geändert hat, bleibt. Das geht nur,
      solange die Seite offen ist, und höchstens einen Tag lang.
    * **Papierbögen:** Wählen Sie *Fragebogenantworten* und die Studie, haken Sie *Fehlende Sitzungen anlegen* an und
      laden Sie die Vorlage herunter. Sie enthält jeden zugeordneten Probanden mit jedem Termin und jeder Frage. Zeilen
      ohne Antworten überspringt der Import.

![Eine Umfrage einlesen: Die App fragt, was in den unbekannten Spalten steht, und schlägt gleichlautende Fragen vor](images/de/import-mapping.png)

Umfragen aus anderen Programmen lesen Sie als *Fragebogenantworten* ein. Fragen Sie in der Umfrage nach der Kennung,
sonst weiß die App nicht, zu wem eine Zeile gehört.

| Umfrage aus | So laden Sie die Antworten dort herunter | Darauf achten |
| --- | --- | --- |
| LimeSurvey | *Antworten exportieren*, Format CSV oder Excel, als Überschrift „Vollständiger Fragetext“, Antworten als „Vollständige Antworten“ | Mit Antwortcodes wie `A4` kann die App nichts anfangen |
| SoSci Survey | „Erhobene Daten“, dort „Daten herunterladen“, Format CSV | Die Spalten heißen dort nach Variablen, z. B. `AB01`. Ordnen Sie sie beim ersten Mal zu. Eine zweite Zeile mit Beschriftungen meldet die Prüfung als Fehlerzeile und überspringt sie |
| Google Formulare | Reiter *Antworten*, Menü mit den drei Punkten, *Antworten herunterladen (.csv)* | Die CSV-Datei liegt in einem ZIP, entpacken Sie es zuerst. Mehrere Antworten in einer Zelle erkennt die App |

Die Namen der Menüs stammen aus den Anleitungen dieser Programme (Stand Dezember 2026) und können sich ändern.

![Der Bericht einer Sitzung mit den Antworten des Probanden](images/de/report.png)

## 7. Auswertung

Wählen Sie unter *Auswerten → Studienauswertung* eine Studie. Die Seite hat drei Reiter:

![Die Studienauswertung, Reiter „Fortschritt“: Stand jedes Probanden je Termin](images/de/analysis.png)

* **Fortschritt:** Für jeden Probanden und Termin sehen Sie, ob die Sitzung fehlt, angelegt (noch leer), angefangen
  oder abgeschlossen ist. Auch geplante Termine sind dabei.
* **Fragebögen:** Für jede Frage, Gruppe und jeden Termin stehen dort bei Zahlen und Skalen n, Mittelwert, SD, Median
  und Spannweite, bei einer Auswahl die Verteilung (bei Mehrfachauswahl als Anteil der Antwortenden), bei Rangfolgen
  der mittlere Rang und bei einem Datum das früheste und späteste. Mit *Aufteilen nach* trennen Sie die Antworten nach
  der Antwort auf eine andere Frage, aus dem Zusatzformular des Probanden (z. B. „Händigkeit“) oder aus einem Formular
  der Sitzung (z. B. „Bedingung A/B“). Gruppen fasst die App dabei zusammen, Termine bleiben getrennt. Sitzungen ohne
  Antwort stehen unter *keine Antwort*. Zur Wahl stehen Fragen mit wenigen möglichen Antworten. Wurde die Frage in
  einer Sitzung zweimal gestellt, zählt hier die letzte Antwort.
* **Biosignale:** Mittelwert eines Signals (z. B. Herzfrequenz) oder EEG-Bandleistung (Delta bis Gamma) je
  Abschnitt, Gruppe und Termin. Ein Abschnitt reicht von einem Marker bis zum nächsten und heißt wie sein Marker,
  z. B. „Start: Bild 1“. Wenn Sie bei *Zusammenfassen nach* eine Frage aus den Zusatzformularen der Stimuli
  wählen (z. B. „Valenz“), fasst die App alle Stimuli mit derselben Antwort zu einer **Bedingung** zusammen.
    * **Was für eine Bedingung zählt:** Ein Stimulus zählt von seinem Startmarker bis zu seinem Endmarker. Mit
      Übergangsmarkern zählt nur der Teil dazwischen. Ist die Übergangszeit so lang wie der Stimulus oder wurde
      vorzeitig weitergeklickt, bleibt dazwischen nichts übrig. Dann zählt der ganze Stimulus, und die App schreibt es
      dazu. Eine Pause zählt nicht mit, wenn Pausenmarker eingeschaltet sind. Ein Tastendruck unterbricht den Stimulus
      nicht. Fehlt der Endmarker, weil die Präsentation abgebrochen wurde, zählt der Stimulus nicht. Auch das steht
      dann beim Ergebnis. Nach dem letzten Stimulus folgt kein Übergang, er zählt deshalb bis zu seinem Ende.
    * **Abbruch und Wiederholung:** Haben Sie eine Präsentation abgebrochen und sie in derselben Sitzung auch
      vollständig gezeigt, zählt nur der vollständige Durchlauf. Gibt es nur den abgebrochenen, zählen die Stimuli, die
      darin bis zum Ende liefen. Zwei vollständige Durchläufe zählen beide. Beim Ergebnis steht, bei wem das so war.
      Kennt die App zu einer Datei keine Präsentation, sagt sie nur, dass zwei Dateien dieselben Stimuli enthalten.
      Beide zählen dann.
    * **Marker ohne Namen:** So kommen sie an, wenn die Präsentation nicht in dieser Sitzung lief. Dann sucht die App
      den Markerwert zuerst in der Playlist des Termins, sonst bei allen Stimuli mit einer Antwort auf die gewählte
      Frage. Ende, Übergang und Pause erkennt sie an der Markergruppe des Bausteins. Steht deren Endmarker nicht in
      der Datei, gilt ein Marker bis zum nächsten.
    * **Fehlende Werte:** Hat ein Proband eine Aufnahme, aber für eine Bedingung keinen Wert, steht seine Kennung beim
      Ergebnis.
    * **Wie die App rechnet:** Jeder Stimulus gibt einen Wert. Daraus wird das Mittel der Sitzung und aus den
      Sitzungen das Ergebnis.
    * **Welche Dateien die App liest:** XDF von LabRecorder, CSV und BDF des Unicorn Recorders und EDF anderer
      Geräte. Laden Sie die Datei in der Sitzung hoch und lassen Sie als Art *EEG-Daten* stehen. Der Bericht zeigt
      dann ihre Kanäle und Marker und unter *Inhalt ansehen* die Kurven.
    * Beim EEG beginnt die Seite mit der Bandleistung Alpha, bei anderen Signalen mit dem Mittelwert. Kanäle ohne
      EEG (Trigger, Batterie, Zähler, Bewegung) zählen nicht mit.
    * Lücken in der Aufnahme rechnet die App nicht mit, ebenso einen Puls von 0 (Uhr ohne Kontakt). Ist eine Datei
      beschädigt, steht das beim Ergebnis.
    * Ein Brustgurt sendet bei schnellem Puls mehr Werte. Damit schnelle Phasen nicht zu viel zählen, gilt jeder Wert
      so lange, bis der nächste kommt, höchstens 3 Sekunden.
    * Marker aus der Datei bekommen den Namen des Stimulus, wenn die Präsentation in derselben Sitzung lief.
    * Eine CSV-Datei braucht EEG-Spalten (z. B. *EEG 1* oder *Fz*) und eine Angabe zur Zeit: eine Zeitspalte mit
      Zahlen (Sekunden oder Millisekunden, keine Uhrzeit) oder den Zähler des Unicorn Recorders. Die hochgeladene
      Datei bleibt, wie sie ist.

Zahlen stehen in der Sprache der App: auf Deutsch mit Komma, auf Englisch mit Punkt. Auf die Dateien hat das keinen
Einfluss. Jede Tabelle gibt es als CSV für R, SPSS, JASP oder Python. Bei den Biosignalen stehen Datenstrom, Kanal und
Kennwert über der Tabelle und in der CSV-Datei (Spalten `stream`, `channel` und `measure`). Diese Seite beschreibt die Daten nur. Tests rechnen Sie
im [Analysebaukasten](#7a-analysebaukasten) oder mit diesen Programmen.

## 7a. Analysebaukasten

Unter *Auswerten → Analysebaukasten* bauen Sie Auswertungen selbst, Baustein für Baustein von oben nach unten. Unter
jedem Baustein zeigt eine kleine Tabelle, was der Schritt aus den Daten gemacht hat.

![Eine Analyse im Baukasten: Bausteine von oben nach unten, unter jedem das Ergebnis](images/de/analysis-builder.png)

1. Klicken Sie auf **Neue Analyse** und wählen Sie eine Vorlage. Ohne eigenen Namen heißt die Analyse wie die
   Vorlage. Die Vorlagen stehen in drei Gruppen: *Für Ihre Daten* (leer, Fragebogen, Herzfrequenz, Alpha-Leistung,
   LabChart-Datei, *Aufnahmen mit einem Add-on*, *Alpha bei geschlossenen Augen*, *Reize vergleichen*), *Üben mit
   erfundenen Daten* und **Beispiele: jede Funktion einmal** (fünf fertige Analysen einer erfundenen Beispielstudie,
   die zusammen jeden Baustein, jede Rechnung, jedes Diagramm und jeden Test zeigen).
2. Wählen Sie im ersten Baustein **Daten** die Art und die Studie, auf Wunsch auch Gruppe und Termin.
3. Fügen Sie mit **+ Baustein hinzufügen** weitere Bausteine an. Mit ↑ und ↓ ändern Sie die Reihenfolge, das Kreuz
   entfernt einen Baustein.
4. **Ergebnis als CSV** speichert die Tabelle des letzten Bausteins, z. B. für JASP, R oder Excel.
5. **Als Bericht speichern** speichert die ganze Analyse in einer Datei: jeden Baustein mit seinen Einstellungen, den
   ersten Zeilen seiner Tabelle, Diagrammen und Testergebnissen, am Ende die Ergebnistabelle. Sie öffnen die Datei
   mit einem Doppelklick im Browser und können sie drucken, auch als PDF.

**Die Bausteine:**

* **Daten** holt die Zeilen, mit denen Sie rechnen. Zur Wahl stehen:
    * *Fragebogenantworten:* eine Zeile pro Sitzung, eine Spalte pro Frage.
    * *Herzfrequenz* der Smartwatch und *EEG-Bandleistung* des Unicorn: eine Zeile pro Sitzung und Abschnitt
      zwischen zwei Markern. Liegen in einem Stimulus Übergangsmarker, Pausen oder Tastendrücke, besteht er aus
      mehreren Abschnitten. Die Bandleistung ist ein grober Überblick ohne Filter und ohne Bereinigung von
      Artefakten.
    * *Beispielstudie* und *Übungsdaten:* erfundene Zahlen zum Ausprobieren.
    * *Aufnahme mit einem Add-on auswerten:* rechnet mit den Messwerten jeder Aufnahme (siehe *Add-ons für
      Aufnahmen* unten).
* **Zeilen filtern** behält nur Zeilen, die eine Bedingung erfüllen (ist gleich, größer als, enthält, ist leer …).
  *Ohne Ausreißer* lässt Werte außerhalb von 1,5 Kastenlängen weg, wie im Boxplot.
* **Spalten auswählen** behält nur die Spalten, die Sie brauchen. Sie können sie dabei umbenennen.
* **Neue Spalte berechnen** rechnet Mittelwert, Summe, Differenz, Verhältnis oder z-Wert aus oder polt eine Skala
  um. Fehlt in einer Zeile ein Wert, bleibt die neue Spalte dort leer. Beim Mittelwert können Sie festlegen, wie
  viele Antworten mindestens da sein müssen. Weitere Rechnungen:
    * *Rang:* 1 ist der größte oder der kleinste Wert, gleiche Werte teilen sich den mittleren Rang.
    * *Bezug zur Ruhe:* Differenz oder Prozent zu einem Vergleichswert derselben Person, z. B. Alpha minus Alpha in
      Ruhe.
    * *Klassen bilden*, z. B. Altersgruppen.
    * *Umkodieren:* ersetzt Werte, z. B. „ja“ durch 1.
    * *Ausreißer markieren.*
    * Rang, z-Wert und Ausreißer berechnet die App auf Wunsch je Gruppe, z. B. je Person.
* **Umformen** ordnet die Tabelle neu. *Breit* macht aus den Werten einer Spalte eigene Spalten, also eine Zeile
  pro Person und eine Spalte je Bedingung. Diese Form braucht der gepaarte Test. Gibt es für eine Person und Bedingung
  mehrere Zeilen, mittelt *Breit* sie und weist darauf hin. *Lang* stellt mehrere Spalten untereinander. *Liste
  aufklappen* macht aus den Einzelwerten eines Add-ons eine Zeile je Durchgang oder Reiz.
* **Zusammenfassen** rechnet pro Gruppe (bis zu drei Spalten) n, Mittelwert, SD, Standardfehler, Median, Minimum und
  Maximum aus oder zählt nur. Dazu gibt es den *Zusammenhang zweier Spalten je Gruppe* (n, r, Spearmans ρ und Kendalls
  τ). Er zeigt z. B. für jede Person, wie gut Bewertung und Messwert zusammenpassen.
* **Verbinden** holt die Spalten einer zweiten Tabelle dazu, z. B. zu jeder Zeile mit Herzfrequenz die Antworten
  des Fragebogens. Die App verbindet über die Sitzung, sonst über den Probanden. Andere Spalten wählen Sie selbst.
  Die zweite Tabelle darf dabei nur eine Zeile je Sitzung (oder Proband) haben. Zeilen ohne Partner bleiben mit leeren
  Spalten stehen oder fallen weg.
    * Die zweite Tabelle kann auch das *Ergebnis einer anderen Analyse* sein. So fassen Sie eine Messung erst pro
      Person zusammen und holen sie dann zum Fragebogen. Die andere Analyse rechnet mit ihren eigenen Daten und
      darf selbst keine weitere Analyse dazuholen.
* **Sortieren** ordnet die Zeilen nach einer Spalte.
* **Diagramm** zeichnet die Tabelle, **Test** prüft einen Unterschied. Beides steht unten.

**Mehr zu den Daten:**

* Die *EEG-Bandleistung* holt auf Wunsch **alle Bänder** auf einmal, mit einer Spalte je Band.
* **Störungen auslassen:** Marker, deren Text ein bestimmtes Wort enthält (z. B. „Störung“), beginnen keinen
  eigenen Abschnitt. Die Zeit von einem solchen Marker bis zum nächsten mit „Ende“ zählt nicht mit, ebenso ein
  Puffer davor und danach (1 s, höchstens 30 s). Fehlt das Ende, fällt nur der Puffer weg. Unter dem Baustein
  steht, wie viele Sekunden ausgelassen wurden.
* Bei Herzfrequenz und EEG können Sie eine **Eigenschaft der Reize** als Spalte „Bedingung“ dazuholen. Das ist eine
  Frage aus dem Zusatzformular der Stimuli, z. B. das Genre. Die Spalte ist nur bei den Abschnitten ausgefüllt, die
  für den Stimulus zählen. Welche das sind, steht in [Kapitel 7](#7-auswertung) unter *Biosignale*. Teilt eine Pause
  oder ein Tastendruck den Stimulus, hat er mehrere solche Zeilen. *Zusammenfassen* zählt jede Zeile gleich, die
  Auswertung in Kapitel 7 rechnet je Stimulus. Die beiden Mittelwerte können sich dann unterscheiden.
* Die **Beispielstudie** hat 30 erfundene Personen in drei Gruppen mit einem Fragebogen und einer Messung in Ruhe,
  Aufgabe und Erholung. Die **Übungsdaten** sind 20 erfundene Personen in zwei Gruppen mit einem Fragebogen und einer
  Messung, dazu ein Ruhe-EEG mit offenen und geschlossenen Augen und eine Studie mit bewerteten Liedern.

**Die Diagramme:**

| Diagramm | Was es zeigt |
|---|---|
| Balken oder Linie | einen Wert je Kategorie, mehrere Zeilen derselben Kategorie werden gemittelt |
| Mittelwerte mit Fehlerbalken | Mittelwerte mit ± einem Standardfehler oder dem 95-%-Konfidenzintervall, darunter die Zahlen |
| Histogramm | die Verteilung einer Spalte |
| Boxplot | Verteilungen: Kasten = mittlere Hälfte, Strich = Median, Kreise = Ausreißer. Er braucht die einzelnen Zeilen, gehört also vor das Zusammenfassen |
| Punktwolke | den Zusammenhang zweier Zahlenspalten mit einer Ausgleichsgeraden, darunter n, r, r², p, Steigung, Achsenabschnitt, Spearmans ρ und Kendalls τ (bis 2000 Zeilen), mit „Farben nach“ auch je Gruppe |

**Als Bild speichern** unter jedem Diagramm legt es als PNG-Datei ab, immer mit dunkler Schrift auf Weiß.

**Die Tests:**

| Test | Wofür | Ergebnis |
|---|---|---|
| t-Test, zwei Gruppen | zwei Gruppen verschiedener Personen (nach Welch), bei mehr Gruppen wählen Sie zwei | t, df, p, 95-%-Konfidenzintervall, d |
| t-Test, dieselben Personen zweimal | zwei Zahlenspalten, z. B. vorher und nachher (gepaart) | t, df, p, 95-%-Konfidenzintervall, d |
| Einstichproben-t-Test | eine Gruppe gegen einen festen Wert, z. B. gegen 0 | t, df, p, 95-%-Konfidenzintervall, d |
| Mann-Whitney-U-Test | zwei Gruppen verschiedener Personen ohne Normalverteilung, z. B. Ränge oder kurze Skalen | U, p, r (rangbiserial) |
| Wilcoxon-Test | dieselben Personen zweimal ohne Normalverteilung | W, p, r (rangbiserial) |
| Einfaktorielle ANOVA | mehr als zwei Gruppen verschiedener Personen | F, df, p, η². Sie sagt, *dass* sich Gruppen unterscheiden, nicht welche |
| Chi-Quadrat-Test | zwei Merkmale mit Kategorien, z. B. Gruppe und ja oder nein | χ², df, p, Cramérs V, die Kreuztabelle |
| Cronbachs Alpha | Passen die Fragen einer Skala zusammen? | α, je Frage die Trennschärfe und α ohne diese Frage |

* Das Ergebnis steht als ganzer Satz da. Darunter stehen eine kurze Erklärung und die Zahlen als Tabelle.
  p hat drei Stellen nach dem Komma, dicht an 0,05 mehr.
* Alle Tests rechnen zweiseitig und brauchen **eine Zeile pro Person**. Der Baukasten warnt, wenn ein Proband
  mehrfach vorkommt, auch bei der Punktwolke, bei weniger als zehn Werten und bei mehreren Tests in einer Analyse.
  Jeder Zusammenhang unter einer Punktwolke zählt als ein Test.
* **Dieselben Personen in mehreren Gruppen:** Welch-Test, Mann-Whitney-U-Test und ANOVA setzen verschiedene Personen
  voraus. Ist die Spalte mit den Gruppen z. B. die Bedingung oder der Termin, stehen dieselben Probanden in jeder
  Gruppe, und p stimmt nicht. Der Baukasten weist darauf hin. Nehmen Sie dann erst *Umformen → Breit* und danach den
  Test *Dieselben Personen zweimal*. Für mehr als zwei Messungen vergleichen Sie je zwei Bedingungen oder rechnen mit
  der breiten Tabelle als CSV-Datei in JASP, R oder SPSS.
* **Ohne Paar:** Beim gepaarten t-Test und beim Wilcoxon-Test nennt der Baukasten die Probanden, die nur in einer der
  beiden Spalten einen Wert haben. Sie zählen nicht mit.
* d ist Cohens d mit der gemeinsamen Standardabweichung, beim gepaarten Test d_z (mittlere Differenz geteilt durch
  die Streuung der Differenzen). Manche Programme rechnen d beim Welch-Test etwas anders. Bei gleich großen Gruppen
  kommt dasselbe heraus.
* Die Rangtests rechnen wie R: ohne gleiche Werte und bei weniger als 50 Werten exakt, sonst mit der Näherung über
  die Normalverteilung. Der Chi-Quadrat-Test nimmt bei einer 2×2-Tabelle die Korrektur nach Yates und warnt bei
  kleinen erwarteten Häufigkeiten. Alle Zahlen sind gegen SciPy geprüft.

**Speichern und teilen.** Jede Änderung wird von selbst gespeichert. Mit dem Recht *Analysebaukasten: Ansehen* sehen
Sie die Analysen des ganzen Teams, mit *Bearbeiten* bauen Sie eigene. Ändern oder löschen kann eine Analyse nur, wer
sie angelegt hat oder die Stufe *Löschen* hat. Alle anderen machen eine Kopie.

**Was der Baukasten nicht rechnet.** Vergleiche nach einer ANOVA, mehrere Faktoren, Messwiederholung mit mehr als
zwei Zeitpunkten, Regression mit mehreren Größen und gemischte Modelle rechnen Sie mit der CSV-Datei in JASP, R
oder SPSS.

**Üben.** Den Weg Schritt für Schritt zeigen der Rundgang *Eigene Analyse bauen* und die gleichnamige Kurzanleitung.
Unter *Neue Analyse* stehen drei Übungsvorlagen mit erfundenen Daten: *Fragebogen und Messung verbinden*, *Alpha bei
geschlossenen Augen* und *Reize vergleichen* (warum man nicht alle Punkte aller Personen in einen Topf wirft).

**Add-ons.** Unten auf der Seite stehen zusätzliche Bausteine. Jeder ist eine HTML-Datei, läuft abgeschottet im
Browser und ohne Internet. Er kann auch Daten für ein Diagramm liefern, das die App zeichnet. Zwei Beispiele fügen Sie
mit einem Klick hinzu:

* **LabChart-Text einlesen** liest Textexporte von LabChart Lightning und rechnet pro Abschnitt und Kanal Mittelwert,
  RMS, Maximum und Minimum. Wählen Sie dafür im Baustein **Daten** die Art *Datei mit einem Add-on einlesen* und dann
  die Dateien. Die Tabelle wird mit der Analyse gespeichert, die Datei nicht.
* **Prozent vom Maximum** rechnet eine Spalte in Prozent ihres Maximums um (% MVC).

Steht hinter einem Beispiel *neue Fassung*, bringt ein Klick es auf den neuen Stand. Die Beispiele kommen in der Sprache
der App. Einmal hinzugefügt, behalten sie diese, auch wenn jemand die Sprache umstellt.

**Add-on mit KI erstellen.** Der Assistent führt in vier Schritten zum eigenen Baustein, ohne dass Sie programmieren:
beschreiben, eine KI fragen, die Antwort einfügen, ausprobieren. Forschungsdaten und Namen gehören nicht in die KI.
Schritt für Schritt steht es in der Anleitung **Add-ons mit KI erstellen**, das Format in [`addons.de.md`](addons.de.md).

**Add-ons für Aufnahmen** rechnen mit den Messwerten selbst, also mit jedem Kanal eines EEGs oder jedem Pulsschlag.
Wählen Sie im Baustein **Daten** die Art *Aufnahme mit einem Add-on auswerten*, dann Add-on und Studie, und klicken
Sie auf **Auswerten**. Die App gibt dem Add-on eine Aufnahme nach der anderen und zeigt den Fortschritt.
*Abbrechen* geht jederzeit. Lässt sich eine Aufnahme nicht lesen, geht es mit der nächsten weiter. Tabelle und
Bilder werden mit der Analyse gespeichert. Wenn Sie danach die Auswahl ändern, weist der Baustein darauf hin, dass Sie
neu auswerten müssen.

![Der Baustein „Daten“ wertet Aufnahmen mit einem Add-on aus](images/de/recording-addon.png)

* Mitgeliefert sind vier: *Reaktion auf Marker* (gemittelte Kurve, z. B. die P300), *Puls pro Abschnitt* (mit
  RMSSD, wenn das Gerät Schlagabstände sendet, ein Stimulus zählt wie in [Kapitel 7](#7-auswertung) ohne Übergänge und
  Pausen), *Signalqualität* und *Reaktion auf Marker (MNE)*.
* Die **Beispielaufnahme (erfunden)** steht bei *Studie* zur Wahl. Darin stecken eine P300 bei 300 ms an Pz,
  Alpha-Wellen an Oz und Netzbrummen an C4.
* **Mit KI erstellen:** Wählen Sie im Assistenten *Aufnahmen auswerten*. Weil die Lösung der Beispielaufnahme bekannt
  ist, prüft die App, ob das Add-on richtig rechnet.
* **Was das Add-on sieht:** Messwerte, Zeiten, Kanalnamen und Marker. Proband, Gruppe, Termin und Datei schreibt
  die App erst danach in die Tabelle. Die Aufnahmen selbst bleiben unverändert.
* Gibt ein Add-on mehrere Tabellen zurück, wählen Sie unter dem Knopf, mit welcher es weitergeht. **Bilder** stehen
  über der Tabelle, mit einer Auswahl je Aufnahme, und kommen in den Bericht (die ersten 40).
* Unter dem Knopf steht, wann, mit welcher Fassung des Add-ons und mit welchen Bibliotheken gerechnet wurde.
* Hat die Sitzung keine Datei mit Puls, nimmt die App den Puls, den sie selbst aufgezeichnet hat (*Geräte &
  Aufnahme*).

**Python für Add-ons** (freiwillig). Add-ons dürfen auch in Python geschrieben sein und NumPy, SciPy, pandas,
Matplotlib, scikit-learn, statsmodels, PyWavelets, MNE und NeuroKit2 benutzen. Dafür braucht jeder Computer einmal ein
Zusatzpaket (69 MB). Sie holen es bei den Add-ons unter *Python für Add-ons*, mit **Aus dem Internet holen** oder
**Aus einer Datei (USB-Stick)**. Diese Datei erstellen Sie auf einem Computer mit fertigem Paket über **Paket für
andere Computer speichern**. Hinzufügen und entfernen dürfen es alle, die die *Einstellungen* bearbeiten dürfen.

Schritt für Schritt steht es in der Anleitung **Add-ons für Aufnahmen**.

## 8. Administration

* **Konten** (*Verwaltung → Konten & Rollen*): anlegen, Startpasswort vergeben, Zugangsblatt mit QR-Code drucken,
  deaktivieren. Geben Sie mindestens zwei Personen ein Konto mit der Rolle *Administrator*, falls eine ausfällt.
* **Rollen** (*Verwaltung → Konten & Rollen → Rollen*): Rechte je Bereich ([Kapitel 2](#2-rollen-im-uberblick)). *Als
  diese Rolle ansehen* zeigt die App mit den Rechten einer Rolle. Studienrollen legen Sie in der Studie an, im Reiter
  *Team*.
* **Einstellungen:** automatische Abmeldung, Sperre nach Fehlversuchen, Zugang und Darstellung für alle. Sonst bleibt
  eine Anmeldung bis zu zwölf Stunden gültig, auch wenn das Fenster zu ist. *Beim Schließen des Fensters abmelden*
  ändert das für Rechner, an denen mehrere Personen arbeiten. Was nur eine Seite betrifft, steht auf dieser Seite: die
  automatische Sicherung unter *Sicherungen*, die Aufbewahrung unter *Protokoll & E-Mails*, *Kategorien sind Pflicht*
  bei den Kategorien.
* **Sicherheit** (*Verwaltung → Einstellungen*): Mindestlänge der Passwörter (6 bis 64 Zeichen, voreingestellt 8,
  empfohlen 10 oder mehr), auf Wunsch mit Ziffer, Groß- und Kleinbuchstaben und Sonderzeichen, dazu die
  Mindestlänge der Benutzernamen (1 bis 30 Zeichen, voreingestellt 3). Die Regeln gelten nur für neue Passwörter
  und Benutzernamen, auch bei Probanden. Bestehende bleiben gültig, niemand wird ausgesperrt. Startpasswörter
  erzeugt die App passend zu den Regeln.
* **Zweiter Faktor** (*Mein Konto*): Zusätzlich zum Passwort fragt die Anmeldung nach einem Code aus einer
  Authenticator-App auf dem Handy, zum Beispiel Aegis, Google Authenticator oder Microsoft Authenticator. Das kostet
  nichts und braucht kein Internet. Jedes Konto kann ihn einschalten, und eine Rolle kann ihn verlangen. Beim
  Einrichten gibt es acht Wiederherstellungscodes für den Fall, dass das Handy fehlt. Sind auch die weg, setzt ein
  Administrator den zweiten Faktor unter *Verwaltung → Konten & Rollen* zurück. Wird ein Code abgelehnt, stimmt meist
  die Uhrzeit auf dem Handy oder am Laborrechner nicht.
* **Anmeldung mit dem Hochschulkonto** (Shibboleth): Dafür muss die IT einen Webserver vor das EEG Framework schalten.
  Anleitung: [`university-login.de.md`](university-login.de.md).
* **Bereiche ein- und ausblenden** (*Verwaltung → Einstellungen → Bereiche ein- und ausblenden*): Blenden Sie aus, was
  Ihr Labor nicht nutzt: Stimuli & Präsentation, Marker, EEG & Biosignale (mit Geräten, Herstellern, Kanälen,
  Frequenzbändern und Biosignalarten), Puls von der Uhr, Fragebogen für zu Hause, Analysebaukasten oder Daten
  importieren. Ausgeblendete Bereiche fehlen für alle Konten im Menü, in der Suche und in den Rundgängen. Daten und
  Rechte bleiben, wie sie sind, und ein Link auf eine ausgeblendete Seite funktioniert weiter. Einschalten bringt
  alles zurück.
* **Darstellung für alle** (*Verwaltung → Einstellungen*): der Standard des Labors für Meldungen, Textgröße, Abstände,
  Animationen und die ID-Spalte. Er gilt für die Anmeldeseite und für alles, was ein Konto unter *Darstellung &
  Bedienung* nicht selbst gewählt hat.
* **Protokoll** (*Verwaltung → Protokoll & E-Mails*): Anmeldungen, Rechte, Löschungen, Exporte, Importe,
  Einstellungen, neu zugeordnete Sitzungen und Änderungen an Forschungsdaten, auch als CSV. *Forschungsdaten
  geändert* heißt: Jemand hat eine Antwort nach dem Ende der Sitzung oder die Antwort einer anderen Person geändert,
  oder jemand hat Zusatzangaben, eine Notiz, die Gruppe oder Angaben eines Probanden geändert oder eine Aufnahme
  ersetzt. Der Eintrag nennt die Frage oder das Feld, nicht den Wert. Dort stellen Sie auch ein, wie lange die App
  Einträge aufbewahrt.
* **Papierkorb** (*Verwaltung → Protokoll & E-Mails*): Gelöschte und ersetzte Aufnahmen und gelöschte Dateien der
  Mediathek liegen im Ordner `media\_trash` des Datenordners, nach dem Tag des Löschens sortiert. Von dort holen Sie eine
  Datei von Hand zurück und laden sie neu hoch. Beim Start leert die App, was länger als 90 Tage dort liegt. Die Frist
  ändern Sie unter *Aufbewahrung*, 0 heißt nie. War das Programm 30 Tage oder länger nicht in Betrieb, beginnt die Frist
  für alles im Papierkorb neu.
* **E-Mails** (*Verwaltung → Protokoll & E-Mails*): Benachrichtigungen über ein neues Konto, einen freigegebenen
  Fragebogen oder ein zurückgesetztes Passwort. Voreingestellt entsteht je E-Mail eine Datei im Ordner `outbox` des
  Datenordners. Einen Mailserver tragen Sie in die Datei `.env` im Datenordner ein. Die Vorlage ist
  `backend\.env.example` im Programmordner.

![Rollen: Rechte je Bereich](images/de/roles.png)

## 8a. Testzentrum

Das *Testzentrum* steht unter *Verwaltung*. Ganz oben ist die **Systemprüfung**. Sie ändert nichts und prüft
Programm und Version, Datenbank (auf Fehler), Stand der Datenbank, Dateien (fehlt eine Aufnahme, ein Stimulus oder
eine Mediendatei, hat eine Aufnahme eine andere Größe als beim Hochladen?), Datenordner (beschreibbar?), freien Platz
(unter 1 GB ein Hinweis, unter 100 MB ein Fehler), Sicherungen (wie alt ist die neueste?), Engine, Lab Streaming Layer
und LabRecorder. Grün ist in Ordnung, gelb ein Hinweis, rot ein Fehler. Jede Zeile sagt, was zu tun ist. Ist *EEG &
Biosignale* ausgeblendet, prüft sie LSL und LabRecorder nicht.

Die **Testläufe** darunter gibt es nur im Projektordner der Entwickler, denn sie brauchen Node.js, den Testbrowser
und die Testdateien. Ein installiertes Programm bringt nur die Systemprüfung mit. Im Projektordner zeigt die Seite
die letzten Testläufe mit ihrem Ergebnis. **Testseite öffnen** öffnet die Testseite in einem neuen Fenster mit
*Schnelltest* (1 bis 2 Minuten), *Alles* (10 bis 15 Minuten) und *Selbsttest*.

* Starten lassen sich die Tests nur **an dem Rechner, auf dem das EEG Framework läuft**, nicht über das Netz.
* Für die *Startprobe* und den Bau des Setup-Programms muss die App geschlossen sein. Öffnen Sie zuerst die
  Testseite und schließen Sie dann die App. Das Fenster der Tests bleibt offen.
* Einzelheiten: [`DEVELOPER.md`](DEVELOPER.md), Abschnitt 5.

## 9. Sicherung und Wiederherstellung

**In der App.** *Verwaltung → Sicherungen* zeigt alle Sicherungen. Dort erstellen Sie eine neue (mit oder ohne
Medien), laden eine herunter oder löschen von Hand erstellte.

**Zurückspielen.** Klicken Sie bei der Sicherung auf *Zurückspielen …*, tippen Sie ihren Namen ein und klicken Sie auf
*Beim nächsten Start zurückspielen*. Schließen Sie dann die App und starten Sie sie wieder. Bis dahin können Sie die
Vormerkung aufheben. Was erst nach der Sicherung eingetragen wurde, ist danach nicht mehr in der App. Der bisherige
Stand bleibt aber im Datenordner erhalten. Eine Sicherung *nur Datenbank* enthält keine Dateien: Aufnahmen und Medien,
die seither gelöscht oder ersetzt wurden, kommen damit nicht zurück. Alle melden sich neu an, und die Seite meldet, ob
es geklappt hat. Sie brauchen dafür die Stufe *Löschen* im Bereich *Sicherungen*. Wurde das Zurückspielen
unterbrochen, zum Beispiel durch einen Stromausfall, räumt der nächste Start auf, und die Seite bittet Sie, die
Sicherung noch einmal zurückzuspielen. Eine Sicherung aus einer neueren Version nimmt die App nicht an. Aktualisieren
Sie dann zuerst das Programm.

**Erinnerung.** Sobald es eine Studie gibt, erinnert die App an die Sicherung. Die Übungsstudie zählt nicht. Fehlt die
Sicherung noch oder ist die letzte älter als sieben Tage, sehen alle, die Sicherungen machen dürfen, auf der Startseite
die Karte *Zeit für eine Sicherung*. Sichert die App seltener als alle drei Tage automatisch, gilt der doppelte Abstand
(bei „alle 14 Tage“ also 28 Tage). *Später* blendet die Karte bis zur nächsten Anmeldung aus. Meist erscheint sie, weil
die App lange nicht neu gestartet wurde oder weil die automatische Sicherung ausgeschaltet ist.

* **Automatisch:** Beim Start sichert das Programm Datenbank, Medien und Aufnahmen in den Ordner `backups` des
  Datenordners, wenn die letzte automatische Sicherung älter ist als eingestellt. Voreingestellt ist eine Sicherung am
  Tag. Die neuesten 14 bleiben, ältere automatische löscht die App. Beides stellen Sie auf der Seite *Sicherungen*
  ein.
* **Von Hand:** *Verwaltung → Sicherungen* → **Sicherung erstellen**. Diese Sicherungen löscht die App nie von
  selbst.
* **Zurückspielen ohne App:** Schließen Sie alle Fenster der App. Im Programmordner (`%LOCALAPPDATA%\Programs\EEG
  Framework`) zeigt `scripts\restore.bat` die Sicherungen und ihren Ordner. `scripts\restore.bat <Name aus der Liste>` in einer
  Eingabeaufforderung spielt eine zurück.
* **Im Projektordner** (Entwickler): `scripts\backup.bat` und `scripts\restore.bat backups\<Datei>.zip`, siehe
  [`DEVELOPER.md`](DEVELOPER.md), Abschnitt 7.
* **Vor einem Update** sichert das Programm die Datenbank von selbst (`eeg_backup_before_update_from_<Version>_…zip`, ohne
  Medien, denn die ändert ein Update nicht). Diese Sicherungen löscht die App nie.
* **Zweiter Ort:** Kopieren Sie Sicherungen regelmäßig auf ein anderes, verschlüsseltes Laufwerk.
* **Speicherplatz:** Die Seite *Sicherungen* zeigt die Größe aller Sicherungen und den freien Platz des Laufwerks
  und warnt, wenn er knapp wird. Reicht der Platz für eine Sicherung und 500 MB Reserve nicht, lässt die App die
  automatische Sicherung aus und startet trotzdem. Beim Start steht dann hinter *Sicherung* „nicht geklappt“.
  Verschieben Sie alte Sicherungen auf ein anderes Laufwerk, verringern Sie *Aufbewahrte Sicherungen* oder schalten
  Sie *Medien und Aufnahmen mitsichern* aus.

## 9a. Nach Änderungen: die Tests

Dieses Kapitel ist nur für Personen, die im Projektordner am Programm selbst arbeiten. Klicken Sie nach jeder Änderung
unter *Verwaltung → Testzentrum* auf **Testseite öffnen**, kreuzen Sie **Schnelltest** an, vor einer Weitergabe
**Alles**, und klicken Sie auf *Ausgewählte Tests starten*. Bei Rot nennt die Meldung Datei, Zeile und was zu tun ist.
Die Tests verändern keine echten Daten. Mehr dazu: [`TESTS.md`](TESTS.md) und [`DEVELOPER.md`](DEVELOPER.md).

## 9b. Mehrere Laborrechner mit einem Server

Normalerweise speichert jeder Rechner seine Daten selbst. Sollen mehrere Laborrechner mit denselben Studien,
Probanden und Sitzungen arbeiten, liegen die Daten auf einem **Server** im selben Netz: auf einem eigenen Laptop im
Labor oder auf einem Server der Hochschule. Auf dem Server läuft die kostenlose Datenbank PostgreSQL, dazu gehört
ein gemeinsamer Ordner für Bilder, Videos und Aufnahmen. Geräte, Marker und LSL bleiben an jedem Laborrechner. Wie
Sie den Server vorbereiten, zeigt die Anleitung *Mehrere Laborrechner mit einem Server* (**?** → *Kurze
Anleitungen*).

*Verwaltung → Server & Rechner* zeigt, womit dieser Rechner arbeitet und welche Rechner gerade verbunden sind. Ändern
können Sie das nur am Rechner selbst, nicht vom Tablet, und nur mit der Stufe *Löschen* im Bereich *Server & Rechner*.

* **Verbinden:** Tragen Sie Adresse, Datenbank, Benutzer, Passwort und den gemeinsamen Ordner ein und klicken Sie
  auf **Verbindung prüfen**. Die App sagt, ob der Server leer ist oder schon Daten enthält.
* **Daten dieses Rechners umziehen** (nur auf einen leeren Server): Alles zieht um, auch Konten, Bilder und
  Aufnahmen. **Nur verbinden:** Der Rechner arbeitet mit den Daten des Servers. Seine eigenen bleiben unverändert
  auf dem Rechner liegen.
* **Ab wann es gilt:** Bestätigen Sie mit *Beim nächsten Start ausführen* und starten Sie das Programm neu. Bis dahin
  lässt sich die Vormerkung aufheben. Vor einem Umzug schreibt das Programm eine Sicherung, danach zählt es jede
  Tabelle nach. Klappt etwas nicht, bleibt alles beim Alten, und die Seite nennt den Grund.
* **Zurück auf diesen Rechner:** Der Rechner speichert wieder selbst, auf Wunsch mit einer Kopie der Daten vom
  Server.
* **Sicherungen** enthalten die gemeinsame Datenbank. Jeder Laborrechner schreibt seine eigenen in seinen
  Datenordner. Eine Sicherung lässt sich auf dem Server und auf einem einzelnen Rechner zurückspielen. Auf dem
  Server betrifft das alle: Das Programm muss auf den anderen Rechnern beendet sein.
* **Updates:** Alle Rechner brauchen dieselbe Version. Ein Rechner mit einer älteren Version startet nicht, damit
  er die Daten nicht beschädigt. Ein Update verändert die gemeinsame Datenbank erst, wenn das Programm auf den
  anderen Rechnern beendet ist. Vorher entsteht eine Sicherung.
* **Fällt der Server kurz aus:** Die App meldet das bei jeder Eingabe. Eine laufende Präsentation geht weiter. Ihre
  Marker und den Puls speichert die App nach, sobald der Server wieder da ist. Ist die Präsentation vorher zu Ende,
  zeigt die Seite, dass Einträge fehlen. Speichern Sie das Protokoll dann mit „CSV“ von Hand.
* **Ist der Server verloren:** Führen Sie im Ordner `backend` des Programms
  (`%LOCALAPPDATA%\Programs\EEG Framework`) `venv\Scripts\python.exe manage.py server_check --local` aus. Der
  Rechner startet dann wieder mit seiner eigenen Datenbank. Spielen Sie dort unter *Sicherungen* die letzte
  Sicherung zurück, bereiten Sie den neuen Server vor und ziehen Sie erneut um.
* **Verschlüsselung:** Die Anmeldung am Server ist immer geschützt. Die übertragenen Daten sind es nur, wenn der
  Server ein Zertifikat hat (*Nur verschlüsselt verbinden*). In einem eigenen Labornetz reicht das Netz selbst als
  Schutz. Im Netz der Hochschule sollten Sie verschlüsseln.

## 10. Laborbetrieb im Netzwerk

Für Tablets im Labornetz gibt es im Startmenü den Eintrag **EEG Framework im Labornetz (für Tablets)**. Das
Programm öffnet sich wie beim normalen Start, und oben steht **Labornetz** (auf einem schmalen Bildschirm im
Hilfemenü **?**). Ein Klick darauf zeigt die Adresse für die Tablets und einen QR-Code, den die Kamera des Tablets
lesen kann. Beim ersten Mal fragt die Windows-Firewall, ob sie den Zugriff erlauben soll. Erlauben Sie ihn für
*Private Netzwerke*. Wenn Sie das Fenster schließen, endet das Programm auch für die Tablets. Mit dem normalen
Eintrag *EEG Framework* läuft das Programm **nur für diesen Rechner** und ist im Netz nicht erreichbar. Läuft es
schon so, schließen Sie zuerst das Fenster und starten dann den Eintrag für das Labornetz.

Die Präsentation mit Markern bleibt am Laborrechner. Auf Tablets ist *Geräte & Aufnahme* **nur Anzeige**: Sie sehen
dort den Stand des Laborrechners mit Streams, Quellen und Signalen. Einstellungen ändern, Quellen starten und
aufnehmen können Sie nur am Laborrechner. Auch der Kopplungscode für die Uhr erscheint nur dort. Die Verbindung im
Labornetz ist nicht verschlüsselt, benutzen Sie also nur ein Netz, dem Sie vertrauen. Im Projektordner:
`start.bat lan`, siehe [`DEVELOPER.md`](DEVELOPER.md).

**Probanden am eigenen Handy.** Unter *Sitzungen* gibt es im Labornetz bei *Wer füllt aus?* die Wahl **Mit dem
Handy**. *Einladung erstellen* zeigt einen QR-Code und einen Code zum Eintippen, auch als Zettel zum Drucken. Die
Einladung öffnet nur den Fragebogen dieser Sitzung, ohne Konto und ohne Namen. Sie gilt 14 Tage (einstellbar) und
endet, sobald alle Seiten ausgefüllt sind. *Zurückziehen* macht sie sofort ungültig. Füllt der Proband gerade eine Seite
aus, bleiben seine Antworten dort stehen, und das Handy sagt, wie es mit einer neuen Einladung weitergeht. In der Liste
der Sitzungen öffnet *Proband füllt aus* die Einladung noch einmal. Für viele Probanden auf einmal: [Kapitel
5a](#5a-fragebogen-fur-zu-hause), *Links statt Dateien*.

**Selbstanmeldung per QR-Code.** Für viele Personen auf einmal, zum Beispiel ein ganzes Seminar, müssen Sie
niemanden vorher anlegen:

1. Öffnen Sie die Studie und klicken Sie im Reiter *Probanden* auf **Selbstanmeldung** und **Link erstellen**.
   Wählen Sie die Gruppe (oder *Das Team entscheidet beim Annehmen*), die Angaben, die Sie brauchen, und fügen Sie
   den **Text der Einwilligung** aus Ihrem Ethikantrag ein. Der Text steht danach fest. Für einen neuen Text
   erstellen Sie einen neuen Link.
2. Zeigen Sie den QR-Code am Bildschirm oder drucken Sie ihn als Zettel.
3. Die Person liest den Text, willigt ein und sendet ab. Auf dem Handy steht dann eine große Nummer.
4. In der Liste *Es warten* erscheint die Person von selbst mit derselben Nummer. **Annehmen** legt sie als Proband
   an, mit der nächsten freien Kennung und in ihrer Gruppe. **Alle annehmen** erledigt die ganze Liste,
   **Ablehnen** löscht die Anmeldung mit allen Angaben.
5. Das Handy geht von selbst weiter: Es zeigt die Kennung und öffnet den Fragebogen des ersten Termins. Hat der
   erste Termin keine Seite für Probanden, steht dort, dass das Team übernimmt.

*Link beenden* schließt die Anmeldung. Wer schon wartet, lässt sich weiter annehmen. Unter *Angenommen* steht, wer
wann in welchen Text eingewilligt hat. An einem gemeinsamen Tablet beginnt *Andere Person an diesem Gerät anmelden*
von vorn. Den Link erstellen dürfen alle, die Probanden der Studie bearbeiten dürfen. Annehmen dürfen alle, die
Sitzungen starten dürfen. Klären Sie vorher mit Ihrer Ethikkommission, ob eine Einwilligung am Handy genügt,
besonders bei Minderjährigen.

**Eigener Zugang für Probanden.** Sollen Handys in ein Gäste-WLAN und nicht ins Labornetz, schalten Sie unter
*Verwaltung → Einstellungen → Zugang im Labornetz* den eigenen Zugang ein und starten neu. Das EEG Framework
öffnet dann zusätzlich Port 8002. Dort funktionieren nur Einladungen, die Selbstanmeldung und Probandenkonten. Das
Team kann sich dort nicht anmelden, auch nicht mit dem richtigen Passwort. Im Router geben Sie dem Gäste-WLAN nur
diesen Rechner mit Port 8002 frei. Tragen Sie außerdem die **Netze des Labors** ein, sonst zählt auch das
Gäste-WLAN als Labor.

## 11. Meine Daten (Probanden)

Probanden mit eigenem Konto sehen unter *Meine Daten* ihre Termine, die Fragebögen, die sie selbst ausfüllen dürfen
(*Ausfüllen*), ihre gespeicherten Antworten, ihre Angaben im Profil und die Zusatzangaben des Studienteams. Für
Änderungen oder Löschung wenden sie sich an das Studienteam.

Ein Konto ist dafür nicht nötig: Mit einer Einladung ([Kapitel 10](#10-laborbetrieb-im-netzwerk)) füllt ein Proband
genau einen Fragebogen aus.

<a id="12-haufige-fragen"></a>

## 12. Häufige Fragen

| Frage | Antwort |
|---|---|
| Ein Menüpunkt fehlt. | Ihre Rolle hat für diesen Bereich kein Recht, oder der Bereich ist für alle ausgeblendet. Fragen Sie einen Administrator. |
| Ich habe eine Vorlage geändert, aber die Sitzung zeigt die alte Fassung. | Das ist gewollt. Gestartete Sitzungen sind eingefroren, neue nutzen die neue Fassung. |
| Ein Rundgang hängt. | Er wartet auf Ihre Aktion (pulsierender Punkt). *Schritt überspringen* geht weiter. Fehlt der gezeigte Knopf auf der Seite, sieht Ihre Rolle ihn nicht. |
| Kann ich in der Übungsstudie etwas kaputt machen? | Nein. Sie ist von allen anderen Studien getrennt. |
| Beim Start erscheint „Ein Teil läuft schon oder ein Port ist belegt“. | Es ist noch ein altes Fenster des Programms offen. Schließen Sie alle Fenster und starten Sie neu. Hilft das nicht, starten Sie den Rechner neu. |
| „Der Server ist nicht erreichbar.“ | Das Programmfenster am Laborrechner wurde geschlossen, oder das Gerät ist nicht im selben Netz. Starten Sie das Programm oder prüfen Sie das Netz und versuchen Sie es noch einmal. In einer Sitzung stehen die Antworten dann noch auf der Seite. Sobald der Server wieder da ist, tippen Sie noch einmal auf *Weiter*. |
| „In der App ist ein unerwarteter Fehler aufgetreten.“ | Laden Sie die Seite neu (F5). Tritt der Fehler wieder auf, nennt die Zeile „Browser error“ in der Datei `backend.log` (Ordner `logs`) Seite und Fehler. |
| Ich möchte lieber in meinem Browser arbeiten (z. B. Firefox). | Klicken Sie im Programmordner (`%LOCALAPPDATA%\Programs\EEG Framework`) doppelt auf `tools\launch.bat`. Ein schwarzes Fenster startet alles und öffnet die App in Ihrem Browser. |
| Im Fenster des EEG Frameworks muss ich mich neu anmelden. | Das ist nur einmal nötig. Das Fenster hat sein eigenes Browserprofil und kennt die Anmeldung aus Ihrem Browser nicht. |
| Mein Handy mit der Authenticator-App ist weg. | Melden Sie sich mit einem Wiederherstellungscode an und wählen Sie unter *Mein Konto* **Neues Handy einrichten**. Ohne Codes setzt ein Administrator den zweiten Faktor unter *Verwaltung → Konten & Rollen* zurück. |
| Ich habe mein Passwort vergessen. | Ein Administrator vergibt unter *Verwaltung → Konten & Rollen* ein neues. Kommt kein Administrator mehr in das Programm, hilft ein Befehl am Laborrechner: [`INSTALLATION.de.md`](INSTALLATION.de.md#wenn-etwas-nicht-klappt). |
| „Mit Ihrer Rolle können Sie sich nur im Labor anmelden.“ | Die Rolle ist auf das Labornetz oder den Rechner selbst beschränkt, oder das Netz fehlt unter *Verwaltung → Einstellungen → Zugang im Labornetz*. |
| Beim Start steht „Diese Daten wurden zuletzt mit Version … benutzt“. | Auf dem Rechner wurde eine **ältere** Version über eine neuere installiert. Installieren Sie die genannte oder eine neuere Version. An den Daten wurde nichts verändert. |
| Wo liegen meine Daten? | Im Datenordner: Startmenü → *Datenordner öffnen* ([Kapitel 1](#1-erste-schritte)). |
| Ich habe das EEG Framework deinstalliert. Sind die Daten weg? | Nur wenn Sie beim Entfernen „Auch alle lokalen Daten löschen“ angekreuzt und die zweite Rückfrage bestätigt haben. Sonst liegt der Datenordner noch da, und eine neue Installation findet alles wieder. |
| Der Proband hat sich vertippt. | Wählen Sie unter *Sitzungen* im Menü **⋯** der Zeile *Antworten ansehen oder ändern*. Viele Antworten auf einmal ändern Sie mit einem Import, bei dem Sie unter *Vorhandene Werte* das Überschreiben wählen. Sie brauchen das Recht *Sitzungen: Bearbeiten*. |
| Eine Sitzung lief unter der falschen Kennung. | Wählen Sie unter *Sitzungen* im Menü **⋯** der Zeile *Anderem Probanden zuordnen* und suchen Sie die Person, die wirklich da war. Hat sie diesen Termin noch nicht, wechselt die Sitzung zu ihr. Hat sie ihn schon, tauschen die beiden ihre Sitzungen, das passt für zwei verwechselte Probanden. Alles aus der Sitzung geht mit: Antworten, Zusatzangaben der Sitzung, Aufnahmen, Puls, Marker, Geräte, Notizen und Stand. Name, Angaben zur Person, Gruppe und andere Termine bleiben. Eine andere Gruppe geht nur, wenn es dort denselben Termin gibt, sonst sagt der Dialog, was fehlt. War es ein Irrtum, ordnen Sie auf demselben Weg zurück. Sie brauchen das Recht *Sitzungen: Bearbeiten*, und das Protokoll nennt, wer was wann zugeordnet hat. |
| Was ändert sich beim Zuordnen nicht von selbst? | Der Name der Aufnahmedatei nennt weiter die alte Kennung. Bericht, Export und BIDS nennen die richtige. Schon gespeicherte Exporte und Ergebnisse des Analysebaukastens erstellen Sie neu. Liegt eine Aufnahme noch im Ordner von LabRecorder, wählen Sie ihre Sitzung beim Import selbst. Einladungen und Dateien für zu Hause von vorher gelten nicht mehr, erstellen Sie bei Bedarf neue. Ist die Sitzung gerade irgendwo offen, fragt die App dort vor der nächsten Antwort, ob die richtige Person ausfüllt. |
| Die App hat die falsche Sprache. | Wechseln Sie sie oben rechts mit *Deutsch* oder *English*, auch auf der Anmeldeseite. Ihr Konto merkt sie sich. Die Anzeige beim Start und neue Konten beginnen in der Sprache, die bei der Installation gewählt wurde. Um sie zu ändern, führen Sie die Setup-Datei noch einmal aus. |

## Glossar

In der App öffnet **?** → *Kurze Anleitungen* → *Tastenkürzel* → *Begriffe erklärt* dieses Kapitel neben der Seite.

| Begriff | Bedeutung |
|---|---|
| Add-on | eigener Baustein in einer HTML-Datei, z. B. eine Reaktionszeitaufgabe |
| Analysebaukasten | Seite, auf der Sie Auswertungen aus Bausteinen zusammenstellen, mit einer Vorschau unter jedem Schritt |
| Antwortdatei | die Datei, die ein Fragebogen für zu Hause am Ende erzeugt (`Antwort_….json`). Der Proband schickt sie per E-Mail zurück |
| Baustein | ein Element einer Seite: ein Text, ein Fragebogen, ein Dokument mit Lesebestätigung, das Geräte-Setup … |
| Bericht | Zusammenfassung einer Sitzung zum Ansehen und Ausdrucken, als PDF mit Strg+P → „Als PDF speichern“ |
| BIDS | verbreitete Ordnerstruktur für Daten aus der Hirnforschung, der Export erzeugt sie auf Wunsch |
| Biosignalart | was neben dem EEG gemessen wird, z. B. Herzfrequenz in Schlägen pro Minute |
| CSV | einfache Tabellendatei, die Excel, SPSS, JASP, R und Python lesen |
| Downloadordner | der Ordner, in den der Browser heruntergeladene Dateien legt, meist „Downloads“ |
| EEG-Kanal | eine Elektrodenposition am Kopf, z. B. Cz. Ein Gerät misst mehrere Kanäle gleichzeitig |
| Engine | kleines Hilfsprogramm am Laborrechner. Es startet mit der App, sendet Marker und stellt LSL bereit |
| Export | Antworten vieler Sitzungen als eine Datei speichern (Excel, CSV oder ZIP), z. B. für Excel, SPSS oder R |
| Formular | Liste von Fragen in fester Reihenfolge. Als Baustein „Fragebogen“ erscheint es in einer Sitzung |
| Frage | eine einzelne Frage mit ihrem Typ: Text, Zahl, Skala, Auswahl, Datum … |
| Fragebogen für zu Hause | Datei mit dem Fragebogen eines Termins, die Sie per E-Mail schicken. Der Proband füllt sie im Browser aus, ohne Konto und ohne Internet |
| Frequenzband | Frequenzbereich der Hirnwellen, z. B. Alpha mit 8 bis 13 Hz |
| Gerätemodell | ein Gerätetyp, z. B. das Unicorn, mit seinen Kanälen und Standardeinstellungen |
| Gruppe | Teil der Probanden mit denselben Terminen in fester Reihenfolge, z. B. „Kontrolle“ und „Intervention“ |
| Kategorie | Etikett zum Ordnen von Einträgen, z. B. „Pilot“. Jede Art von Eintrag hat ihre eigene Liste |
| Kennung | das Kürzel eines Probanden, z. B. `P-001`. In Exporten steht nur die Kennung, nie der Name |
| LabRecorder | kostenloses Programm, das EEG, Marker und Smartwatch zusammen in einer XDF-Datei aufzeichnet |
| Laborlisten | was für alle Studien gilt: Standorte, Geräte, Kanäle, Frequenzbänder, Biosignalarten und Kategorien |
| Lernpfad | die Rundgänge zum Mitmachen (**?** → *Rundgänge*). Ihre Einträge („Lernpfad …“) entfernt dort *Lernpfad aufräumen* |
| LSL / XDF | Lab Streaming Layer, eine gemeinsame Zeitbasis für EEG, Marker und Smartwatch. XDF ist das Dateiformat der Aufnahme |
| Marker | Markierung in der EEG-Aufnahme: ein Name und ein Wert, der festhält, wann genau ein Stimulus begann. Im Labor heißt er oft „Trigger“, auch beim Unicorn (Spalte TRIG) |
| Pflichtformular | Zusatzformular, das jeder Eintrag einer Art haben soll, z. B. jeder Proband. Festgelegt wird das für eine Kategorie von Formularen |
| Playlist | Reihenfolge von Stimuli für die Präsentation |
| Präsentation | zeigt die Stimuli einer Playlist und sendet dabei die Marker an die Aufnahme |
| Proband | die Person, die an der Studie teilnimmt |
| Probandenmodus | gesperrtes Fenster, in dem der Proband nur seine Sitzung sieht. Verlassen lässt es sich nur mit PIN oder Passwort |
| Rolle | legt fest, was ein Konto darf, z. B. „Versuchsleitung“ |
| Rundgang | geführte Erklärung in der App (**?**), die auf die echten Knöpfe zeigt |
| Schnellsuche | Lupe oben oder Strg+K: findet Seiten, Studien, Probanden und Geräte |
| Seite | das, was der Proband auf einmal vor sich sieht, zusammengesetzt aus Bausteinen |
| Sicherung | Kopie aller Daten als ZIP-Datei, um nach einem Fehler alles wiederherzustellen |
| Sitzung | der Durchlauf eines Termins mit einem Probanden, vom Start über alle Seiten bis zum Abschluss |
| Standort | Raum oder Labor, in dem gemessen wird |
| Stimulus | ein Bild, Ton, Video oder eine Aufgabe, die dem Probanden gezeigt wird. In den fertigen Aufgaben und im Analysebaukasten heißt er auch „Reiz“ |
| Studie | Ihr Forschungsvorhaben in der App: Gruppen, Termine, Probanden, Geräte |
| Studienrolle | Rechte nur für eine Studie, z. B. „Versuchsleitung nur in Studie A“ |
| Termin | die Folge von Seiten, die ein Proband an einem Stück durchläuft, z. B. „Vorgespräch“ oder „Messung A“ |
| Trigger | anderer Name für Marker (siehe dort) |
| Übungsstudie | Ihre persönliche Studie zum Üben. Beim Löschen verschwindet sie vollständig |
| Vorlage | fertiger Inhalt zum Übernehmen: Fragebogen, Text, Satz Marker, Aufgabe oder ganzes Experiment (**Aus Vorlage …** auf der jeweiligen Seite, Experimente unter *Termine*) |
| Wegweiser | Karte auf der Startseite: die Schritte einer Studie mit ihrem Stand und dem nächsten Schritt |
| Zusatzangaben | die ausgefüllten Zusatzformulare eines Eintrags, z. B. die Händigkeit eines Probanden |
| Zusatzformular | Formular mit weiteren Angaben zu einem Eintrag, z. B. „Händigkeit“ am Probanden. Welche Einträge eines bekommen, steht unter *Fragebögen → Zusatzformulare* |
