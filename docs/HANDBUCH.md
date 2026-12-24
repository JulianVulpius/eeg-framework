# Handbuch EEG Framework

Dieses Handbuch erklärt jede Seite der App, geordnet nach den Aufgaben im Labor. Installation:
[`INSTALLATION.md`](INSTALLATION.md). Datenschutz: [`datenschutz.md`](datenschutz.md). Eigene Bausteine:
[`addons.md`](addons.md). Für Entwickler: [`DEVELOPER.md`](DEVELOPER.md). English: [`MANUAL.md`](MANUAL.md).

In der App öffnet **?** → *Handbuch öffnen* dieses Handbuch mit Inhaltsverzeichnis und Suche. **F1** öffnet auf
jeder Seite das passende Kapitel in einer Leiste neben der Seite.

---

## Einstieg: der Weg zur ersten Studie

Dieses Kapitel ist für alle, die zum ersten Mal mit der App arbeiten. Unbekannte Wörter erklärt das
[Glossar](#glossar) am Ende.

![Die Startseite mit dem Wegweiser: Er zeigt die Schritte einer Studie und den nächsten Schritt](bilder/de/startseite.png)

**Vier Hilfen:**

| Hilfe | Wo | Wofür |
|---|---|---|
| **Wegweiser** | Startseite (Klick auf *EEG Framework* oben links) | Zeigt für Ihre Studie, was erledigt ist und was als Nächstes kommt. Ein Klick führt auf die passende Seite. |
| **Hilfe zu dieser Seite** | Taste **F1** oder **?** oben rechts | Öffnet das Kapitel dieses Handbuchs zur aktuellen Seite in einer Leiste neben der Seite. Die Seite und Ihre Eingaben bleiben, wie sie sind. |
| **Rundgänge** | **?** oben rechts | Zeigen auf die echten Knöpfe und warten bei wichtigen Schritten, bis Sie sie selbst ausgeführt haben. *Diese Seite erklären* zeigt, was die aktuelle Seite kann. Im *Lernpfad* legen Sie selbst eine kleine Studie an, von der ersten Frage bis zur eigenen Analyse. Seine Einträge beginnen mit „Lernpfad“ und lassen sich mit einem Klick wieder entfernen. |
| **Kurze Anleitungen** | **?** → *Kurze Anleitungen* | Ein bis zwei Seiten zum Lesen, Herunterladen und Drucken, z. B. *Die erste Studie* oder *Messen mit Unicorn und Uhr*. Auf derselben Seite stehen der ganze Lernpfad und die Tastenkürzel. |

**Der Weg in acht Schritten:**

1. **App starten.** Wählen Sie im Startmenü **EEG Framework** (oder das Symbol auf dem Desktop). Es öffnet sich ein
   eigenes Fenster, zuerst mit der Startseite, dann mit der App. Melden Sie sich dort an. Wenn Sie das Fenster
   schließen, endet das Programm. Fehlt der Eintrag, ist das Programm noch nicht installiert:
   [`INSTALLATION.md`](INSTALLATION.md).
2. **Erst üben.** Beim ersten Anmelden bietet die App den **Lernpfad** an. Er dauert etwa 40 Minuten, und Sie
   können ihn in Etappen machen. Was eine einzelne Seite kann, zeigt **?** → *Diese Seite erklären*. Fertige
   Fragebögen, Texte und Marker holt **Aus Vorlage …** oben auf den Seiten *Formulare*, *Bausteine* und
   *Markergruppen* ([Kapitel 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente)).
3. **Ablauf festlegen.** Überlegen Sie zuerst auf Papier, was bei einem Termin nacheinander passiert (Begrüßung,
   Einwilligung, Fragebogen, Messung, Abschluss). In der App wird daraus ein **Termin** mit **Seiten**, darauf
   **Bausteine** (ein Text, ein Fragebogen …). Legen Sie dann die **Studie** an. Im Reiter *Aufbau* ist jede Spalte
   eine **Gruppe** mit ihren Terminen. Einen neuen Termin tippen Sie dort einfach ein. Ein Klick auf seinen Namen
   öffnet ihn. Einzelheiten: [Kapitel 3](#3-eine-studie-aufbauen-studienleitung), Fragebögen:
   [Kapitel 4](#4-formulare-und-zusatzangaben). Schneller geht es mit **Aus Vorlage …** im Aufbau. Damit legen Sie
   einen ganzen fertigen Termin an
   ([Kapitel 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente)).
4. **Probanden aufnehmen.** In der Studie legt **Probanden hinzufügen** (Reiter *Probanden*) auf einmal so viele
   an, wie Sie brauchen, und verteilt sie auf die Gruppen. Statt Namen bekommen sie Kennungen wie `P-001`. Ohne
   Gruppe lässt sich keine Sitzung starten.
5. **Geräte festlegen** (nur wenn Sie messen). Klicken Sie im Aufbau der Studie beim Termin auf *Gerät* und wählen
   Sie Unicorn-EEG oder Smartwatch. Beide sind schon angelegt, der *Unicorn Hybrid Black* mit seinen acht Kanälen
   in der richtigen Reihenfolge. Ändern können Sie sie unter *Verwaltung → Laborlisten → Gerätemodelle*. Ob ein
   Gerät verbunden ist und Daten liefert, zeigt *Geräte & Aufnahme*.
6. **Proben.** Spielen Sie alles einmal mit sich selbst oder jemandem aus dem Team durch, am Messplatz und mit den
   echten Geräten. Laden Sie erst dann die ersten Probanden ein.
7. **Sitzungen durchführen.** Wählen Sie unter *Durchführen → Sitzungen* Studie und Proband, starten Sie und gehen
   Sie Seite für Seite durch. Die App speichert bei jedem Seitenwechsel. Einzelheiten:
   [Kapitel 5](#5-eine-sitzung-durchfuhren-versuchsleitung).
8. **Auswerten, exportieren, sichern.** *Auswerten → Studienauswertung* zeigt Fortschritt und Antworten, *Auswerten
   → Export* erstellt Dateien für Excel, SPSS, JASP oder R
   ([Kapitel 6](#6-nach-der-sitzung-verlauf-berichte-export-import), [Kapitel 7](#7-auswertung)). Sichern Sie am
   Ende jedes Messtags: [Kapitel 9](#9-sicherung-und-wiederherstellung).

Die Schritte 3 bis 5, 7 und 8 zeigt der Wegweiser mit Ihrem aktuellen Stand: *Erledigt*, *Als Nächstes*, *Offen*.
Er lässt sich einklappen, und die App merkt sich das.

**Wenn etwas nicht klappt:**

* Drücken Sie zuerst **F1**. Das Kapitel zur Seite erklärt meist, was fehlt.
* Lesen Sie eine Meldung der App ganz. Sie sagt, was nicht ging und warum. Die häufigsten stehen in
  [Kapitel 12](#12-haufige-fragen).
* Antworten gehen nicht verloren, wenn das Fenster geschlossen wird: Eine unterbrochene Sitzung geht an derselben
  Stelle weiter.
* Bleibt es unklar, notieren Sie die Seite, Ihren letzten Klick und den Text der Meldung (ein Foto des Bildschirms
  genügt). Geben Sie das an die Person weiter, die das Programm betreut.

## Wie mache ich …?

Die häufigsten Aufgaben und wo sie in der App stehen. Noch schneller finden Sie eine Seite mit **Strg+K** und ein
paar Buchstaben.

| Ich möchte … | Wo in der App | Mehr dazu |
|---|---|---|
| die App starten oder beenden | Startmenü → **EEG Framework**. Zum Beenden das Fenster schließen | [Kapitel 1](#1-erste-schritte) |
| gefahrlos üben | **?** → *Diese Seite erklären* oder *Als Nächstes* (Übungsstudie) | [Kapitel 1](#1-erste-schritte) |
| alles einmal selbst von null anlegen | **?** → *Rundgänge* → Lernpfad, danach dort *Lernpfad aufräumen* | [Kapitel 1](#1-erste-schritte) |
| fertige Fragebögen, Texte oder Marker übernehmen | **Aus Vorlage …** auf *Formulare*, *Bausteine*, *Markergruppen* | [Kapitel 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente) |
| Meldungen, Textgröße oder Dichte einstellen | Konto oben rechts → *Darstellung & Bedienung* | [Kapitel 1](#1-erste-schritte) |
| die App im Vollbild nutzen | Knopf mit den vier Ecken oben rechts oder **F11** | [Kapitel 1](#1-erste-schritte) |
| alle Tastenkürzel sehen | Taste **?** (nicht beim Tippen) oder **?** → *Tastenkürzel* | [Kapitel 1](#1-erste-schritte) |
| sehen, was als Nächstes zu tun ist | Startseite → **Wegweiser** | [Einstieg](#einstieg-der-weg-zur-ersten-studie) |
| eine neue Studie anlegen | *Vorbereiten → Studien* → **Neue Studie** | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| einen fertigen Termin (ganzes Experiment) übernehmen | *Vorbereiten → Termine* → **Aus Vorlage …** | [Kapitel 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente) |
| eine vorhandene Studie als Vorlage nehmen | *Vorbereiten → Studien* → Menü **⋯** → *Kopie anlegen* | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| einen Text oder eine Einwilligung zeigen | *Vorbereiten → Termine* → Termin öffnen → **Neuer Baustein** (Text bzw. Dokument mit Lesebestätigung) | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| einen Fragebogen bauen | *Vorbereiten → Fragebögen* → **Neues Formular**, danach im Termin als Baustein „Fragebogen“ | [Kapitel 4](#4-formulare-und-zusatzangaben) |
| einen Fragebogen an ein anderes Labor geben oder von dort übernehmen | *Vorbereiten → Fragebögen* → Menü **⋯** → *Als Datei speichern*, im anderen Labor *Formular aus Datei …* | [Kapitel 4](#4-formulare-und-zusatzangaben) |
| „Nichts davon“ oder „Keine Angabe“ allein ankreuzbar machen | Frage vom Typ Mehrfachauswahl → *Antworten, die allein stehen* | [Kapitel 4](#4-formulare-und-zusatzangaben) |
| den Ablauf eines Termins festlegen | *Vorbereiten → Termine* → auf den Namen klicken | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| Gruppen bilden (z. B. Kontrolle und Intervention) | Studie öffnen → Reiter *Aufbau* → **Neue Gruppe** | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| Probanden anlegen und in die Studie aufnehmen (auch viele auf einmal) | Studie öffnen → Reiter *Probanden* → **Probanden hinzufügen** | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| Probanden sich selbst anmelden lassen (QR-Code) | Studie öffnen → Reiter *Probanden* → **Selbstanmeldung** | [Kapitel 10](#10-laborbetrieb-im-netzwerk) |
| verstehen, wofür Laborlisten und Kategorien da sind | Hilfemenü (**?**) → Rundgänge *Laborlisten* und *Kategorien*. Über jeder Liste steht auch ein Satz dazu | [Kapitel 3c](#3c-laborlisten-und-kategorien) |
| Bilder, Töne oder Videos zeigen | *Vorbereiten → Stimuli* → **Mehrere hinzufügen**, dabei gleich in eine Playlist legen | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| Marker ins EEG schreiben | *Vorbereiten → Marker*, gesendet werden sie in der *Präsentation* | [Kapitel 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| prüfen, ob EEG oder Smartwatch Daten liefern | *Durchführen → Geräte & Aufnahme* | [Kapitel 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| LabRecorder starten | Knopf *LabRecorder starten* in der Präsentation oder unter *Geräte & Aufnahme* | [Kapitel 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| eine Sitzung starten oder fortsetzen | *Durchführen → Sitzungen* | [Kapitel 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| den Probanden allein ausfüllen lassen | beim Start der Sitzung: *Im Probandenmodus starten* | [Kapitel 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| einen Fragebogen zu Hause ausfüllen lassen | *Durchführen → Fragebogen für zu Hause*: Datei erstellen, per E-Mail schicken, Antwort einlesen | [Kapitel 5a](#5a-fragebogen-fur-zu-hause) |
| sehen, welche Sitzungen noch fehlen | Startseite → Wegweiser, oder *Studienauswertung → Fortschritt* | [Kapitel 7](#7-auswertung) |
| eine Sitzung nachlesen oder drucken | *Durchführen → Sitzungen* → Bericht | [Kapitel 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| eine falsche Antwort berichtigen | *Durchführen → Sitzungen* → *Antworten ansehen und ändern* | [Kapitel 12](#12-haufige-fragen) |
| Papierfragebögen nachtragen | *Auswerten → Daten importieren* | [Kapitel 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| Daten für Excel, SPSS, JASP oder R | *Auswerten → Export* oder die CSV-Knöpfe der Studienauswertung | [Kapitel 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| Gruppen oder Termine vergleichen | *Auswerten → Studienauswertung* | [Kapitel 7](#7-auswertung) |
| die Daten sichern oder zurückspielen | *Verwaltung → Sicherungen* | [Kapitel 9](#9-sicherung-und-wiederherstellung) |
| ein Konto für jemanden aus dem Team anlegen | *Verwaltung → Konten & Rollen* → **Neues Konto** (mit dem Recht dazu) | [Kapitel 8](#8-administration) |
| Regeln für Passwörter und Benutzernamen festlegen | *Verwaltung → Einstellungen → Sicherheit* | [Kapitel 8](#8-administration) |
| die Darstellung für das ganze Labor festlegen | *Verwaltung → Einstellungen → Darstellung für alle* | [Kapitel 8](#8-administration) |
| ungenutzte Teile ausblenden (z. B. Puls der Uhr, Fragebogen für zu Hause, EEG) | *Verwaltung → Einstellungen → Bereiche ein- und ausblenden* | [Kapitel 8](#8-administration) |
| prüfen, ob die Installation in Ordnung ist | *Verwaltung → Testzentrum → Systemprüfung* | [Kapitel 8a](#8a-testzentrum) |
| mit dem Tablet im Labor arbeiten | Startmenü → *EEG Framework im Labornetz (für Tablets)* | [Kapitel 10](#10-laborbetrieb-im-netzwerk) |

## 1. Erste Schritte

**Starten und beenden.** Wählen Sie im Startmenü **EEG Framework** (oder das Symbol auf dem Desktop). Das Programm
öffnet sich in einem eigenen Fenster ohne Adresszeile und Tabs. Eine Startseite zeigt, was gerade gestartet wird.
Sobald alles läuft, erscheint die App. **Wenn Sie das Fenster schließen, endet das Programm.** Starten Sie es ein
zweites Mal, während es läuft, öffnet sich nur ein weiteres Fenster. Klappt der Start nicht, nennt die Startseite
den Schritt, die letzten Meldungen und die Datei mit den Einzelheiten (Ordner `logs`). Das Fenster merkt sich die
Anmeldung getrennt von Ihrem Browser.

**Programm und Daten.** Datenbank, Medien, Aufnahmen, Sicherungen und Protokolle liegen im **Datenordner**
(`%LOCALAPPDATA%\EEG Framework\Daten`; im Startmenü: *Datenordner öffnen*), getrennt vom Programm. Eine neue
Version installieren Sie über die alte, Ihre Daten bleiben dabei, wie sie sind. Wer am Programm selbst arbeitet,
nutzt den Projektordner mit `setup.bat` und `start.bat`: [`DEVELOPER.md`](DEVELOPER.md).

* **Welche Version läuft?** Unten im Hilfemenü (**?** oben rechts) und unter *Verwaltung → Testzentrum → Diese
  Installation*. Dort steht auch, wo Programm und Daten liegen.
* **Update:** Startet eine neuere Version zum ersten Mal, legt sie eine Sicherung an, bevor sie die Datenbank
  ändert (`eeg_backup_vor_update_…zip` im Ordner `backups`). Diese Sicherung wird nie automatisch gelöscht. Ein
  **älteres** Programm startet mit den Daten einer neueren Version nicht. Es nennt die Version, die Sie brauchen,
  und verändert nichts.
* **Im Startmenü** liegen außerdem *EEG Framework im Labornetz (für Tablets)*, *Datenordner öffnen* und *Hilfepaket
  erstellen*.
* **Hilfepaket:** Wenn etwas nicht klappt, sammelt *Hilfepaket erstellen* die Protokolle und technischen Angaben in
  **einer** Datei auf dem Desktop. Diese schicken Sie an die Person, die das Programm betreut. Nicht dabei sind
  Datenbank, Antworten, Medien, Aufnahmen, Kennwörter und Einstellungen. E-Mail-Adressen werden aus den Protokollen
  entfernt, Kontonamen und Kennungen von Probanden können aber vorkommen. Was drin ist, sagt die Datei
  `LIESMICH.txt` im Paket (bei einer Installation auf Englisch `README.txt`). In der laufenden App gibt es das
  Paket unter *Verwaltung → Testzentrum → Hilfe und Übung* → **Hilfepaket herunterladen** (Recht *Einstellungen:
  Ansehen*).
* **Beispielstudie:** Unter *Verwaltung → Testzentrum → Hilfe und Übung* können Sie die Beispielstudie
  „Emotionsstudie 2026“ anlegen, neu anlegen oder entfernen (Recht *Einstellungen: Bearbeiten*). Nutzen Sie dafür
  am besten einen Übungsrechner, denn die erfundenen Probanden stehen zwischen Ihren eigenen Daten.

**Ohne Edge und Chrome.** Das eigene Fenster ist der „App-Modus“ von Microsoft Edge (gehört zu Windows 10 und 11)
oder Google Chrome. Fehlen beide, öffnen sich ein schwarzes Fenster und die App im normalen Browser. Lassen Sie das
schwarze Fenster offen. Wenn Sie es schließen, endet das Programm. Tablets im Labornetz nutzen ihren Browser
(Kapitel 10).

**Anmelden.** Beim allerersten Start legen Sie das erste Konto an, das alles darf. Weitere Konten entstehen unter
*Verwaltung → Konten & Rollen*. Jedes bekommt ein Startpasswort, das bei der ersten Anmeldung geändert werden muss.
Nach einigen falschen Passwörtern ist ein Konto kurz gesperrt, und nach längerer Inaktivität meldet die App ab.
Beides und die Regeln für Passwörter (Länge, Ziffern, Groß- und Kleinbuchstaben, Sonderzeichen) stellt ein
Administrator unter *Verwaltung → Einstellungen* ein. Beim Eintippen eines neuen Passworts hakt eine Liste unter
dem Feld die erfüllten Regeln ab. Das **Auge** rechts im Passwortfeld zeigt, was Sie getippt haben. Ein zweiter
Klick verbirgt es wieder.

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

**Darstellung & Bedienung.** Über Ihr Konto oben rechts → *Darstellung & Bedienung* (oder ganz oben auf *Mein
Konto*) stellen Sie ein:

* **wo Meldungen erscheinen** (sechs Stellen: oben oder unten, links, in der Mitte oder rechts),
* **wie lange** sie bleiben (kurz, normal oder lang, Fehler bleiben immer länger),
* die **Textgröße** (normal, groß, sehr groß),
* die **Dichte** (kompakt zeigt mehr Zeilen auf kleinen Bildschirmen),
* ob es **Animationen** gibt,
* ob Listen eine **ID-Spalte** zeigen (die interne Nummer eines Eintrags, nützlich für Rückfragen).

Hell, dunkel oder wie Windows wählen Sie im Menü unter Ihrem Namen. *Probemeldung zeigen* zeigt sofort, wie es
aussieht. *Zurücksetzen* stellt alles zurück. Die Einstellungen gehören zu Ihrem Konto und gelten auf jedem
Rechner, an dem Sie sich anmelden. Meldungen schließen Sie mit dem **Kreuz**. Solange die Maus darauf zeigt,
bleiben sie stehen. Hat Ihr Labor einen Standard festgelegt (*Verwaltung → Einstellungen → Darstellung für alle*),
gilt er für alles, was Sie nicht selbst wählen, auch für die Anmeldeseite. *Zurücksetzen* kehrt dann zu diesem
Standard zurück.

**Listen.** Alle Listen funktionieren gleich:

* Ein Klick auf den **Namen** öffnet den Eintrag.
* **Ein Suchfeld** durchsucht alle Spalten. Daneben stehen Auswahlfelder, z. B. für die Kategorie, und die Zahl der
  Einträge.
* Ein Klick auf eine **Spalte** sortiert, ein zweiter dreht die Reihenfolge um. Spalten, in denen bei keinem
  Eintrag etwas steht, fehlen.
* Rechts in der Zeile stehen die häufigsten Knöpfe, alles Weitere liegt im Menü **⋯**.
* Der Knopf oben rechts nennt, was er anlegt (**Neue Studie**, **Neuer Proband** …).
* Die App merkt sich Suche und Sortierung, bis Sie sie schließen.

Lange Listen zeigen zuerst 50 Einträge und unten einen Knopf für weitere. Die Spalte **Ersteller** erscheint erst,
wenn Einträge von mehr als einem Konto stammen. Ist das Fenster schmaler als 900 Pixel, bleibt das Menü
geschlossen. Der Knopf mit den drei Strichen oben links öffnet es über der Seite.

**Löschen.** Vor dem Löschen sagt die App, was sie mitlöscht. Wird ein Eintrag noch gebraucht, nennt sie die
Stellen und führt mit einem Klick dorthin.

**Tastenkürzel.** Die Taste **?** (nicht beim Tippen in ein Feld) oder **?** → *Kurze Anleitungen* → Reiter
*Tastenkürzel* zeigt alle Tastenkürzel: Strg+K Schnellsuche, F1 Hilfe zu dieser Seite, F11 Vollbild, Esc schließt
Dialoge und Rundgänge, Pfeiltasten in Reitern und Listen. Darunter öffnet *Begriffe erklärt* das Glossar neben der
Seite.

**Meine Studien.** Arbeiten Sie an mehreren Studien, zeigt die Startseite (Klick auf *EEG Framework* oben links)
sie als Liste: wie viele Sitzungen abgeschlossen sind, was als Nächstes kommt und ob jemand auf Annahme wartet.
Oben steht die Studie, an der zuletzt etwas passiert ist. Aufgeführt sind Studien, die Sie angelegt haben oder in
denen Sie eine Studienrolle haben. Haben Sie keine eigene, stehen dort alle, die Sie sehen dürfen. Ein Klick zeigt
darunter den Wegweiser der Studie.

**Wegweiser.** Die Startseite zeigt für eine Studie den Weg in fünf Schritten: *Ablauf festlegen*, *Probanden
zuordnen*, *Geräte festlegen*, *Sitzungen durchführen*, *Auswerten und exportieren*. Der nächste Schritt steht groß
oben, die anderen sind je eine Zeile und klappen mit einem Klick auf. Jeder Schritt trägt seinen Stand (*Erledigt*,
*Als Nächstes*, *Offen*, *Optional*) mit den Zahlen dazu (z. B. „Abgeschlossen: 9 von 12“), Knöpfen zu den
passenden Seiten und *Im Handbuch nachlesen*. *Wegweiser einklappen* macht ihn klein, *Wegweiser ausklappen* holt
ihn zurück. Die App merkt sich beides. Zu sehen ist er für alle, die Studien öffnen dürfen. Er zählt nur, was in
der App steht: Ob Ihr Ablauf inhaltlich stimmt, prüfen Sie beim Proben.

**Hilfe zu dieser Seite.** **F1** oder **?** → *Hilfe zu dieser Seite* öffnet das Kapitel dieses Handbuchs zur
aktuellen Seite in einer **Leiste am rechten Rand**. Die Seite bleibt, wie sie ist, auch ein offener Dialog mit
Ihren Eingaben. Oben in der Leiste wechseln Sie das Kapitel. *Ganzes Handbuch öffnen* zeigt das Handbuch mit
Inhaltsverzeichnis und Suche in einem neuen Fenster. **F1** noch einmal oder das **Kreuz** schließt die Hilfe.
Während eines Rundgangs bleibt F1 ohne Wirkung.

**Sprache.** App, Handbuch und Rundgänge gibt es auf Deutsch und Englisch. Vor der Anmeldung gilt die Sprache, die
bei der Installation gewählt wurde. Jedes Konto merkt sich seine eigene Sprache. Sie ändern sie oben rechts mit
*Deutsch* oder *English*. Das erste Konto übernimmt die Sprache, in der die Seite beim Anlegen gezeigt wurde.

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

Verlassen Sie eine Seite mit ungespeicherten Änderungen oder Antworten, fragt die App ebenfalls nach.

**Fehlermeldungen.** Schlägt etwas fehl, nennt die Meldung den Grund: *Der Server ist nicht erreichbar* (schließen
Sie das Fenster und starten Sie neu, am Tablet prüfen Sie, ob es im selben Netz ist), *nicht rechtzeitig
geantwortet*, *nicht gefunden*, *zu groß* oder *Der Server meldet einen Fehler* (Einzelheiten in der Datei
`backend.log` im Ordner `logs` des Datenordners). Bleibt eine Seite wegen eines Programmfehlers stehen, erscheint
ein Hinweis, und der Fehler steht danach im Protokoll des Servers (Zeilen mit „Browser error“).

**Rundgänge.** Beim ersten Anmelden bietet die App den **Lernpfad** an (und allen, die verwalten dürfen, den Weg
*Für die Administration*). Ein Klick auf die Karte startet den ersten Rundgang. *Später* (auch Esc oder ein Klick
neben den Dialog) schließt die Begrüßung. Danach zeigt ein Hinweis auf das **?** oben rechts, und das Fragezeichen
pulsiert, bis Sie das Hilfemenü einmal geöffnet haben. Das Hilfemenü zeigt drei Dinge:

* *Hilfe zu dieser Seite*: das Kapitel des Handbuchs,
* *Diese Seite erklären*: ein kurzer Rundgang über die aktuelle Seite,
* *Als Nächstes*: der nächste Rundgang des Lernpfads mit dem Stand („3 von 15 erledigt“).

Darunter stehen die Wege zu den *Rundgängen*, den *Kurzen Anleitungen* und zum Handbuch.

Ein Rundgang besteht aus Schritten. Jeder Schritt hebt ein Element hervor und erklärt es. Schritte mit einem
pulsierenden Punkt warten auf Ihre Aktion (z. B. „Studie wählen“) und gehen danach von selbst weiter. War die
Aktion schon erledigt, als der Schritt kam (z. B. weil die Seite den einzigen Termin selbst gewählt hat), sagt der
Schritt *Das ist schon erledigt*. Dann geht es mit *Weiter* weiter. *Schritt überspringen* geht ohne die Aktion
weiter, das **Kreuz** oder die Esc-Taste beendet den Rundgang. Der letzte Schritt bietet mit *Weiter mit …* den
nächsten Rundgang an.

Den ganzen Lernpfad zeigt **?** → *Rundgänge* (die Seite *Anleitungen*, Reiter *Rundgänge*): Erledigte Rundgänge
tragen einen Haken, der nächste ist markiert. *Fortschritt zurücksetzen* entfernt die Haken. Einen kurzen Rundgang
zum Erklären gibt es für jeden Bereich: Startseite, Sitzung durchführen, Sitzungen finden & Berichte, Probanden,
Auswertung, Analysebaukasten, Import & Export, Fragebogen für zu Hause, Studie aufbauen, Laborlisten, Formulare &
Zusatzangaben, Kategorien, Stimuli & Playlisten, Marker, Präsentation & Marker, Geräte & Aufnahme, Mein Konto &
Darstellung und Administration.

**Der Lernpfad.** Diese 15 Rundgänge zum Mitmachen führen durch alles, was man im Labor selbst tun muss:
*Grundlagen*, *Fragebogen anlegen*, *Termin aufbauen* (ein Termin mit Seite und Fragebogen, von oben nach unten),
*Studie anlegen* (mit Gruppe und Ablauf), *Probanden aufnehmen*, *Erste eigene Sitzung*, *Bericht öffnen*,
*Auswertung*, *Daten exportieren*, *Stimulus anlegen*, *Playlist anlegen*, *Marker übernehmen*, *Präsentation
abspielen* (ohne EEG-Gerät), *Fragebogen für zu Hause erstellen* und *Eigene Analyse bauen*. Zusammen etwa 40
Minuten, in Etappen. Jeder Schritt wartet, bis Sie den Dialog geöffnet oder gespeichert haben.

Sie legen dabei **echte Einträge** an. Die Rundgänge schlagen Namen vor, die mit „Lernpfad“ beginnen (Probanden:
„LP-001“). **?** → *Rundgänge* → *Lernpfad aufräumen* entfernt genau diese Einträge Ihres Kontos wieder. Vorher
sagt die App, was sie entfernt. Einträge mit anderen Namen bleiben. Für Administratoren gibt es eigene Rundgänge
zum Mitmachen: *Rolle anlegen*, *Konto anlegen*, *Sicherheit einstellen*, *Sicherung erstellen*. Die App bietet nur
Rundgänge an, deren Einträge Ihr Konto auch anlegen darf.

**Übungsstudie.** **?** → *Rundgänge* → *Übungsstudie anlegen* (oder automatisch der erste Rundgang zum Mitmachen)
legt eine kleine Studie nur für Ihr Konto an: „Übung: Studie (Ihr Name)“ mit einer Gruppe, einem Termin (Begrüßung
und kurzer Fragebogen mit Skala, Zahl, der Mehrfachauswahl „Koffein heute“ und Text), zwei Übungsprobanden
(`UEB-…`) und einer schon fertigen Sitzung. Andere Konten sehen sie nicht. *Übungsstudie löschen* entfernt sie mit
allem, was Sie darin gemacht haben.

## 1a. Kurze Anleitungen

**?** → *Kurze Anleitungen* öffnet die Seite *Anleitungen* mit drei Reitern: *Kurzanleitungen*, *Rundgänge* (der
Lernpfad mit der Übungsstudie) und *Tastenkürzel*. Die Kurzanleitungen sind je ein bis zwei Seiten lang: **Erste
Installation**, **Die erste Studie**, **Messen mit Unicorn und Uhr** (EEG mit dem Unicorn Recorder, Puls von der
Uhr, ohne LSL), **Eigene Analyse bauen**, **Add-ons mit KI erstellen**, **Add-ons für Aufnahmen**, **Zwei fertige
Experimente** und **Mehrere Laborrechner mit einem Server**.

* **Ansehen** zeigt die Anleitung in der App. *Zur Seite in der App* führt dorthin, wo Sie sie brauchen.
* **Herunterladen** speichert sie als eine Datei, die sich mit einem Doppelklick in jedem Browser öffnet, zum
  Weitergeben per E-Mail oder auf dem USB-Stick.
* **Drucken / als PDF speichern** druckt nur die Anleitung, ohne Menü. Für eine PDF-Datei wählen Sie im
  Druckfenster als Drucker *Als PDF speichern*.

Die Anleitung **Erste Installation** liegt außerdem als Datei neben der Setup-Datei:
`EEG-Framework-Installation-Anleitung.html` (englisch: `…-Guide.html`).

**Aus diesem Labor.** Unter den mitgelieferten Anleitungen stehen die Ihres Labors, zum Beispiel: Wo liegen die
Hauben, wen fragt man, was gilt im Messraum? Lesen und herunterladen können sie alle, die mit der App arbeiten.

* **Wer schreiben darf:** Unter *Verwaltung → Konten & Rollen → Rollen* gibt es den Bereich **Anleitungen des
  Labors**. Mit *Bearbeiten* schreiben Sie Anleitungen und sehen Entwürfe, mit *Löschen* entfernen Sie sie. Die
  Rolle *Studienleitung* hat *Bearbeiten* von Anfang an, Administratoren dürfen alles.
* **Schreiben:** **Eigene Anleitung schreiben** zeigt links den Text und rechts sofort die Ansicht. Es genügt
  einfacher Text mit wenigen Zeichen: zwei Rauten vor einer Überschrift, ein Bindestrich vor einem Listenpunkt,
  eine Zahl mit Punkt vor einem Schritt. Eine kleine Hilfe steht unter dem Feld. Eine neue Anleitung beginnt mit
  einer Gliederung, die Sie überschreiben.
* **Veröffentlichen:** Ohne den Haken *Für alle sichtbar* bleibt eine Anleitung ein Entwurf.
* Schreiben Sie keine Namen oder Daten von Probanden hinein.

## 2. Rollen im Überblick

| Rolle | Typische Aufgaben | Wichtigste Bereiche |
|---|---|---|
| **Administration** | Konten, Rollen, Einstellungen, Sicherungen, Protokoll | alles |
| **Studienleitung** | Studien aufbauen, Formulare, Stimuli, Probanden | Studien, Formulare, Stimuli, Probanden, Auswertung |
| **Versuchsleitung** | Sitzungen durchführen, Probanden anlegen, Präsentation, Aufnahmen | Sitzungen, Präsentation |
| **Nur Auswertung** | Berichte lesen, exportieren, auswerten | Sitzungen (nur ansehen), Export, Auswertung |
| **Probandenkonto** | Fragebögen ausfüllen, eigene Daten ansehen | *Meine Daten* |

Diese Rollen sind ein Anfang. Sie können sie ändern und eigene anlegen. Rechte gibt es je Bereich in vier Stufen
(keine, ansehen, bearbeiten, löschen). Eine **Studienrolle** gibt Rechte nur für eine Studie oder eine Gruppe, z.
B. „Versuchsleitung nur in Studie A“.

**Feiner einstellen.** Im Rolleneditor stehen die Bereiche in zwei Tabellen: *Arbeit im Labor* und *Verwaltung*,
eine Zeile je Bereich. *Erklärungen anzeigen* sagt zu jedem Bereich, was dazugehört.

* Die Verwaltung besteht aus einzelnen Bereichen: *Konten*, *Rollen*, *Einstellungen*, *Bereiche ein- und
  ausblenden*, *Sicherungen*, *Protokoll und Postausgang*, *Testzentrum*. So kann jemand Sicherungen machen, ohne
  Konten zu verwalten.
* Eigene Bereiche haben auch *Analysebaukasten*, *Add-ons*, *Geräte & Aufnahme* und *Daten importieren*.
* *Add-ons mit Zugriff auf Aufnahmen* hat dieselbe Stufe wie der *Analysebaukasten*, bis Sie eine eigene setzen.
  Mit *Ansehen* wertet jemand Aufnahmen mit einem Add-on aus, mit *Bearbeiten* fügt er solche Add-ons hinzu.
* Unter *Studien* öffnet **Teile der Studie einzeln einstellen** eine Zeile je Teil einer Studie: Angaben, Termine
  der Studie, Gruppen, Ablauf je Gruppe, Probanden der Studie, Geräte der Studie und, hinter *Mehr*, Logo & Poster,
  Mediengalerie, Mitarbeitende, Studienrollen. Ohne eigene Stufe gilt für einen Teil die Stufe des Bereichs
  *Studien*. *Ansehen* zeigt ihn, *Bearbeiten* ändert ihn, *Löschen* entfernt Einträge darin. Für die Studienrollen
  einer Studie ist es genauso.
* Bei *Sitzungen* und *Probanden* gilt die Stufe mit **nur eigene** nur für Einträge, die jemand selbst angelegt
  hat. Das gilt überall, auch für Aufnahmen, Import, Export, Auswertung und Dateien.

Niemand kann mehr Rechte vergeben, als er selbst hat. Höhere Stufen sind im Editor gesperrt, und auch der Server
lehnt sie ab. Auch ein Konto, das mehr Rechte hat als man selbst, lässt sich nicht ändern, z. B. sein Passwort. Wer
im Bereich *Rollen* die Stufe *Bearbeiten* hat, darf Rollen anlegen, ändern und mit **Kopie anlegen** kopieren,
auch ohne Administrator zu sein. Unter *Verwaltung → Konten & Rollen* können Sie jeder Rolle eines Kontos ein Datum
**Gültig bis** geben (leer heißt ohne Ende). Danach gibt die Rolle keine Rechte mehr. Dasselbe geht für die
Mitarbeitenden einer Studie. Das Auge in der Zeile eines Kontos zeigt alle Rechte dieser Person zusammen: Rollen
mit ihrem Ende, die Stufe je Bereich und die Studienrollen.

**Anmeldung je Rolle.** Unter der Tabelle der Rechte stellen Sie bei jeder Rolle ein, auch beim Administrator:

* **Anmelden erlaubt:** *von überall*, *nur aus dem Labornetz* oder *nur am Rechner selbst*. Welche Netze zum Labor
  gehören, steht unter *Verwaltung → Einstellungen → Zugang im Labornetz*. Am Rechner selbst klappt die Anmeldung
  immer, damit sich niemand aussperrt.
* **Zweiten Faktor verlangen:** Wer die Rolle hat, richtet beim nächsten Anmelden eine Authenticator-App ein
  ([Kapitel 8](#8-administration)).

## 3. Eine Studie aufbauen (Studienleitung)

**Begriffe.**

![Eine Studie, Reiter „Aufbau“: Jede Spalte ist eine Gruppe mit ihren Terminen von oben nach unten](bilder/de/studie.png)

* **Studie:** Ihr Vorhaben mit Zeitraum, Ort, Gruppen, Terminen, Probanden und Team.
* **Gruppe:** ein Teil der Probanden, der dieselben Termine durchläuft, z. B. „Kontrolle“ oder „Intervention“. Jede
  Gruppe hat ihre eigene Reihenfolge, auch ein Crossover ist möglich.
* **Termin:** die Folge von Seiten, die ein Proband an einem Stück durchläuft, z. B. „Vorgespräch“, „Messung A“.
* **Seite:** fasst Bausteine zusammen und legt fest, wer sie sieht: alle, nur der Proband oder nur das Studienteam.
* **Baustein:** ein Element einer Seite, z. B. Text, Fragebogen, Präsentation, Bilder, Ton oder Video, Dokument mit
  Lesebestätigung, Geräte-Setup, Upload einer Aufnahme oder ein eigenes Add-on.

**Eine Studie in fünf Reitern.** *Vorbereiten → Studien* → **Neue Studie** fragt nach Name und Zeitraum und öffnet
danach den Aufbau. Eine vorhandene Studie öffnet ein Klick auf ihren Namen.

* **Übersicht:** der Wegweiser dieser Studie mit dem, was erledigt ist und was als Nächstes kommt.
* **Aufbau:** Jede Spalte ist eine Gruppe, darin stehen von oben nach unten ihre Termine.
    * Das Suchfeld unten in der Spalte fügt einen Termin hinzu. Gibt es ihn noch nicht, legt ein neuer Name ihn an.
    * Ein Klick auf den Termin öffnet seinen Aufbau, die Pfeile ändern die Reihenfolge.
    * Ein Termin ohne Seiten sagt es, und **Seiten anlegen** führt direkt dorthin.
    * *Gerät* wählt, womit an diesem Termin gemessen wird. Ein Klick auf das Gerät zeigt Kanäle und Einstellungen.
    * **Neue Gruppe** legt eine weitere Spalte an. Legen Sie keine Gruppen an, gehören alle Probanden zu einer.
* **Probanden:** wer mitmacht, in welcher Gruppe und mit welchem Stand.
    * **Probanden hinzufügen** wählt vorhandene aus oder legt neue an, auch viele auf einmal: Aus der ersten
      Kennung (`S-041`) und der Anzahl (höchstens 200) werden `S-041`, `S-042` und so weiter.
    * Die Gruppe wählen Sie dabei fest, oder die App verteilt alle zufällig und gleichmäßig. **Randomisieren**
      verteilt Probanden, die schon in der Studie sind. Vorgeschlagen sind alle ohne Gruppe.
    * In der Liste ändert das Feld *Gruppe* die Zuordnung sofort. Für mehrere Probanden zugleich setzen Sie die
      Haken.
* **Team:** Mitarbeitende mit Studienrollen, die nur in dieser Studie gelten.
* **Angaben & Medien:** Name, Zeitraum, Ort, Beschreibung, Logo, Poster und Mediengalerie.

![Probanden hinzufügen: zwanzig neue auf einmal, zufällig auf zwei Gruppen verteilt](bilder/de/probanden-hinzufuegen.png)

**Termin aufbauen.** Klicken Sie im Aufbau der Studie oder unter *Vorbereiten → Termine* auf einen Termin. Er
öffnet sich auf einer eigenen Seite. Links stehen die Seiten in ihrer Reihenfolge mit ihren Bausteinen, rechts die
gewählte Seite so, wie sie in der Sitzung erscheint.

![Ein Termin mit seinen Seiten und der Ansicht der Probanden](bilder/de/termin-aufbauen.png)

* **Neue Seite** unten legt eine Seite an, das Suchfeld daneben fügt eine vorhandene ein.
* **Neuer Baustein** fragt, was gezeigt werden soll: Text, Fragebogen, Präsentation, Bilder, Dokument … Bilder und
  Dokumente laden Sie im selben Dialog hoch. Den Namen schlägt die App vor.
* **Bilder, Ton oder Video** nimmt eine Datei oder mehrere Bilder. Bei mehreren Bildern wählen Sie, ob sie als
  Raster oder als Diashow erscheinen.
* Ein Klick auf einen Baustein ändert ihn. Ein neuer Fragebogen ist zuerst leer: **Fragen hinzufügen** daneben
  öffnet ihn, *Zurück* führt wieder zum Termin. Später führt das Menü **⋯** zu seinen Fragen.
* Die Pfeile ändern die Reihenfolge. Über das Menü **⋯** nehmen Sie Seiten oder Bausteine heraus. In den Listen
  *Seiten* und *Bausteine* bleiben sie erhalten.

Jede Änderung ist sofort gespeichert. Gehört eine Seite auch zu anderen Terminen, steht das dabei. Änderungen an
ihren Bausteinen gelten dann auch dort.

**Vorher und nachher dasselbe fragen.** Setzen Sie denselben Fragebogen einfach auf zwei Seiten des Termins. Jede
Seite speichert ihre eigenen Antworten. Bericht und Export nennen dazu den Namen der Seite, z. B. *Stimmung ·
Vorher* und *Stimmung · Nachher*. Geben Sie den Seiten deshalb verschiedene Namen. Dasselbe gilt für Uploads,
Dokumente mit Lesebestätigung, Präsentationen und Add-ons.

**Vorschau.** Das Menü **⋯** in den Listen *Termine*, *Seiten* und *Bausteine* (und an jedem Termin im Aufbau)
zeigt den Inhalt so, wie ihn der Proband in der Sitzung sieht, bei Terminen Seite für Seite. Sie können alles
ausprobieren, gespeichert wird nichts. Geräte-Setup und Upload erscheinen als Platzhalter, ein Add-on lässt sich
mit **Ausprobieren** starten.

**Empfohlene Reihenfolge.**

1. Legen Sie die Studie an. Tippen Sie im Aufbau die Termine ein und legen Sie bei Bedarf Gruppen an.
2. Öffnen Sie jeden Termin und legen Sie Seiten und Bausteine an. Fragebögen:
   [Kapitel 4](#4-formulare-und-zusatzangaben).
3. Wählen Sie beim Termin die Geräte, wenn Sie messen.
4. Fügen Sie Probanden hinzu und verteilen Sie sie auf die Gruppen.
5. Spielen Sie alles einmal mit einem Testprobanden durch.

**Wichtig:** Beim Start einer Sitzung werden die Seiten des Termins **eingefroren**. Spätere Änderungen an Seiten,
Bausteinen oder Formularen wirken auf gestartete Sitzungen nicht mehr. So zeigen Berichte immer, was der Proband
wirklich gesehen hat.

**Kopieren statt neu bauen.** In den Listen der Bausteine, Seiten und Termine legt *Kopie anlegen* (Menü **⋯**)
eine eigenständige Kopie an („Name (Kopie)“). Das Original bleibt, wie es ist. Bei einer Seite oder einem Termin
verweist die Kopie auf dieselben Bausteine bzw. Seiten.

In der Liste der Studien kopiert *Kopie anlegen* den **Aufbau** einer Studie unter einem neuen Namen: Beschreibung,
Ort und Zeitraum, Termine, Gruppen mit ihrem Ablauf, Geräte mit ihren Einstellungen, Studienrollen, Galerie und die
Formulare der Studie. **Nicht** kopiert werden Probanden, Sitzungen, Aufnahmen und Mitarbeitende. Die neue Studie
beginnt also leer, z. B. für eine Folgestudie oder einen Pilotlauf. Dafür brauchen Sie das Recht *Studien:
Bearbeiten*. Die Kopie steht im Protokoll.

**Vorschau eines Textbausteins.** Beim Bearbeiten eines Textbausteins zeigt *Vorschau: So sieht der Text in der
Sitzung aus* unter dem Editor, wie der Text später für den Probanden aussieht.

**Stimuli und Playlisten.** Unter *Vorbereiten → Stimuli* liegen Bilder, Töne, Videos und Aufgaben mit ihrer Dauer.
Jeder Stimulus kann einen eigenen Startcode haben.

* **Mehrere hinzufügen** nimmt viele Dateien auf einmal. Name und Art kommen aus der Datei, die Dauer gilt für alle
  Bilder. Auf Wunsch landet alles gleich in einer Playlist.
* Eine **Playlist** ordnet Stimuli, auch gemischt. Beim Anlegen eines einzelnen Bildes oder Tons macht
  **Beispielbild verwenden** bzw. **Beispielton verwenden** eine einfache Datei zum Ausprobieren.

**Marker.** Unter *Vorbereiten → Marker* fasst eine **Markergruppe** alles zusammen, was eine Präsentation sendet.
**Neuer Marker** im Dialog der Gruppe legt einen einzelnen Zeitpunkt oder einen Abschnitt mit Start und Ende an.
Den nächsten freien Wert schlägt die App vor. Tasten für Marker von Hand tragen Sie an der Zeile ein.

**Präsentation in einem Termin.** Der Baustein *Präsentation* verbindet einen Termin mit Playlist und Markergruppe.
In der Sitzung öffnet die Versuchsleitung damit die Präsentation, und Sitzung, Playlist und Marker sind schon
gewählt. Zurück in der Sitzung steht dort, ob alles gezeigt wurde.

**Ablauf einstellen** im selben Dialog legt fest, wie gezeigt wird: Reihenfolge je Sitzung mischen,
Übergangsmarker, Warten nach jedem Stimulus, Quadrat für die Fotodiode und Pause. So läuft es bei jedem Probanden
gleich. Legen Sie nichts fest, stellt die Versuchsleitung den Ablauf vor jedem Start selbst ein. Beim Mischen
bekommt jede Sitzung eine eigene Reihenfolge. Sie bleibt gleich, auch wenn Sie die Präsentation neu öffnen, und
steht im Bericht.

**Add-ons.** Ein Add-on ist eine eigene Aufgabe (z. B. eine Reaktionszeitmessung) in einer HTML-Datei. Die App gibt
Ihnen eine Vorlage, mit der eine KI das Add-on schreiben kann. Prüfen Sie es vor dem Einsatz im Testfenster.
Einzelheiten: [`addons.md`](addons.md).

## 3b. Fertige Inhalte: Fragebögen, Texte, Marker, Aufgaben und Experimente

Die App bringt fertige Teile für den Anfang mit. Sie finden sie dort, wo Sie sie brauchen:

| Wo | Knopf | Was es gibt |
|---|---|---|
| *Vorbereiten → Fragebögen* | **Aus Vorlage …** | die sieben fertigen Fragebögen |
| *Vorbereiten → Termine → Bausteine* | **Aus Vorlage …** | Begrüßung, Instruktion, Verabschiedung, Einverständnis (Muster), die acht fertigen Aufgaben |
| *Vorbereiten → Marker* | **Aus Vorlage …** | Standardmarker, Marker mit Störungen |
| *Vorbereiten → Termine* oder Studie → Reiter *Aufbau* | **Aus Vorlage …** | die zwei fertigen Experimente (je ein ganzer Termin) |

Setzen Sie die Haken und klicken Sie auf **Hinzufügen** (bei den Experimenten **Übernehmen**). Danach sind es
gewöhnliche Einträge, die Sie ändern, umbenennen oder löschen können. Nichts entsteht doppelt: Was schon da ist,
trägt *schon da*. Fügen Sie eine Vorlage ein zweites Mal hinzu, bleiben Ihre Änderungen erhalten. Den Knopf sehen
alle, die auf der Seite etwas anlegen dürfen.

| Vorlage | Was entsteht |
|---|---|
| Soziodemografie | Formular: Alter, Geschlecht, Händigkeit, Bildungsabschluss, Muttersprache, Sehhilfe |
| Tagesform vor der Messung | Formular: Schlaf, Müdigkeit (Skala), Koffein heute (Mehrfachauswahl), letzte Mahlzeit, Medikamente |
| Befinden nach der Messung | Formular: Anstrengung und Konzentration (Skalen), Unwohlsein, Kommentar |
| EEG-Protokoll für die Versuchsleitung | Formular: Kappengröße, Signalqualität vor dem Start, Raumtemperatur, Störungen |
| EEG-Vorbedingungen | Formular: neurologische Erkrankung, regelmäßige Medikamente, Schreibhand, Sehhilfe, Haare ohne Haarprodukte, Metall am Kopf, Alkohol, Nikotin |
| Schlaf letzte Nacht | Formular: Schlafdauer (letzte Nacht und üblich), Einschlafdauer, wie oft aufgewacht, Schlafqualität und Erholung (Skalen) |
| Befinden jetzt (kurz) | Formular für vor und nach einer Messung: entspannt, wohl, müde, je auf einer Skala von 1 bis 10, in der Sitzung als kleine Tabelle |
| Einverständniserklärung (Muster) | ein Text mit Platzhaltern und ein Fragebogen mit der Pflichtfrage „Ich bin mit der Teilnahme einverstanden“ |
| Begrüßung, Instruktion, Verabschiedung | drei Texte |
| Standardmarker | Markergruppe: Stimulus, Übergang und Pause (Start und Ende, Werte 1 bis 6), für die Präsentation schon passend eingestellt, dazu Taste M für eine Markierung von Hand (Wert 9) |
| Marker mit Störungen | Markergruppe: die Standardmarker und Tasten für Störungen (B Bewegung, G Geräusch, V Visuelles, S Sonstiges, E Ende der Störung, Werte 91 bis 94 und 99). Der Analysebaukasten kann diese Zeiten auslassen (Kapitel 7a) |

Die Namen beginnen mit „Vorlage: …“ und kommen in der Sprache Ihres Kontos. Ersetzen Sie den Mustertext der
Einverständniserklärung durch den Text, den Ihre Ethikkommission genehmigt hat. Die Fragen sind allgemein gehalten
und für dieses Projekt geschrieben. Veröffentlichte Fragebögen mit Lizenz tragen Sie selbst ein. Für Texte und
Einverständnis brauchen Sie das Recht *Studien: Bearbeiten*, für Formulare *Fragen & Formulare: Bearbeiten* und für
Marker *Marker: Bearbeiten*. Eine ganze Beispielstudie mit Bildern, Probanden und Sitzungen legt *Verwaltung →
Testzentrum → Hilfe und Übung* an (nur auf einem Übungsrechner). Die Tasten für Störungen wirken in der
Präsentation der Stimuli, nicht während eine Add-on-Aufgabe läuft.

**Fertige Aufgaben.** Unter *Bausteine → Aus Vorlage …* stehen acht fertige Aufgaben. **Hinzufügen** legt einen
Baustein vom Typ Add-on an („Vorlage: …“), den Sie wie jeden Baustein in eine Seite einbauen. Jede Aufgabe sendet
ihre Marker selbst und speichert ihre Ergebnisse als Antworten. Dazu kommt jeder Durchgang einzeln als Liste
(„Einzelwerte“). Der Analysebaukasten macht daraus mit *Umformen → Liste aufklappen* einzelne Zeilen.

| Aufgabe | Was sie tut | Marker |
|---|---|---|
| Ruhe-EEG (Augen auf / Augen zu) | Fixationskreuz, Augen im Wechsel offen und geschlossen, ein Ton bei jedem Wechsel | 21, 22, 29 |
| Atemführung | ein Kreis wächst und schrumpft im Atemtakt, z. B. 6 Atemzüge pro Minute | 71, 72, 73, 79 |
| Oddball (Töne) | häufige und seltene Töne, bei seltenen die Leertaste drücken oder still mitzählen | 31, 32, 33 |
| Go/No-Go | beim grünen Kreis drücken, beim orangen Quadrat nicht. Ergebnis: Treffer, Fehlreaktionen, Reaktionszeit | 41, 42, 43 |
| Stroop (Farbe und Wort) | Farbwörter in passender oder unpassender Schriftfarbe. Ergebnis: Unterschied der Reaktionszeiten | 51 bis 54 |
| n-back (Buchstaben) | drücken, wenn der Buchstabe derselbe ist wie n Schritte zuvor (n = 1 bis 3) | 61, 62, 63 |
| Reize bewerten und ordnen | Bilder und Töne nacheinander, nach jedem eine Bewertung und bis zu drei weitere Fragen, am Ende eine Rangliste zum Ziehen | 80 bis 84, 89 |
| Paarvergleich | immer zwei Reize gegeneinander: Welcher gefällt besser? Ergebnis: eine Rangliste und wie widerspruchsfrei jemand urteilt | 85, 86 |

* Dauer, Anzahl und Texte ändern Sie im Baustein. Mit **Testlauf** probieren Sie die Aufgabe aus, ohne etwas zu
  speichern. Die Probanden sehen sie in der Sprache der App. Die Einstellungen im Baustein sind deutsch
  beschriftet.
* „Reize bewerten und ordnen“ und „Paarvergleich“ brauchen Bilder oder Töne aus der Mediathek (*Bilder und Töne für
  das Add-on*). Die Reihenfolge der Reize ist zufällig, wie zugeordnet oder **reihum**: Jede Sitzung beginnt einen
  Reiz später. Das gleicht die Position der Reize aus. Ein vollständig ausbalancierter Plan ist es aber nicht.
* Die Marker entstehen im Browser in dem Moment, in dem ein Reiz erscheint oder ein Ton startet. Für ganze
  Abschnitte reicht das. Für ereigniskorrelierte Potenziale, die auf die Millisekunde stimmen müssen, brauchen Sie
  einen Laboraufbau, der die Verzögerung von Bildschirm und Ton misst.
* Sie brauchen dafür das Recht *Studien: Bearbeiten*.

**Fertige Experimente.** Unter *Vorbereiten → Termine* bietet **Aus Vorlage …** zwei ganze Experimente: **Alpha bei
geschlossenen Augen** und **Reize vergleichen**. **Übernehmen** legt einen Termin „Vorlage: Experiment …“ an, wenn
es ihn noch nicht gibt. In eine Studie nehmen Sie ihn wie jeden Termin auf (Studie → Reiter *Aufbau*). Der Termin
besteht aus Begrüßung, kurzer Frage nach dem Befinden, Geräte-Setup, Aufgabe und einer Seite für die Aufnahme, die
nur die Versuchsleitung sieht. Bei „Reize vergleichen“ kommt das Befinden danach dazu. Die Aufgabe und das Formular
legt die App mit an, wenn sie noch fehlen. Gruppen, Geräte und Probanden legen Sie in der Studie fest. Zum
Auswerten gibt es im Analysebaukasten die gleichnamige Vorlage, und unter *Neue Analyse* stehen Übungsvorlagen mit
erfundenen Daten. Sie brauchen die Rechte *Studien: Bearbeiten* und *Fragen & Formulare: Bearbeiten*. Schritt für
Schritt zeigt es die Anleitung **Zwei fertige Experimente**.

## 3c. Laborlisten und Kategorien

**Laborlisten** (*Verwaltung → Laborlisten*) gelten für alle Studien. Sie legen einen Eintrag einmal an und wählen
ihn danach nur noch aus. Über jeder Liste steht ein Satz, wofür sie da ist.

| Seite | Wofür | Wo es benutzt wird |
|---|---|---|
| Standorte | Räume oder Labore, in denen Sie messen | Angaben einer Studie, Sitzungen, Berichte |
| Gerätemodelle | Geräte mit ihren EEG-Kanälen in der Reihenfolge des Geräts und Standardeinstellungen | Aufbau einer Studie, Baustein *Geräte-Setup* |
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
freiwillig), *Zusatzinfos* und *Konto*. Eine Kennung genügt.

Orte, Hersteller, Frequenzbänder, Kanäle und Probanden können eigene Zusatzformulare bekommen, z. B.
„Raumtemperatur“ für einen Ort ([Kapitel 4](#4-formulare-und-zusatzangaben)).

**Kategorien** (*Verwaltung → Laborlisten → Kategorien*) sind Etiketten zum Ordnen, z. B. Studien nach „Pilot“ und
„Hauptstudie“. Oben auf der Seite wählen Sie unter *Kategorien für*, was geordnet wird. Jede Art von Eintrag hat
ihre eigene Liste. Über jeder Liste steht, was sie ordnet und wo Sie die Kategorie wählen, mit einem Link dorthin.
Die Spalte *Verwendet* zählt die Einträge mit dieser Kategorie.

* Sie wählen eine Kategorie im Eintrag selbst (Feld *Kategorie*). Jede Liste lässt sich danach filtern und
  sortieren.
* **Formulare:** Hier ordnen Kategorien nicht nur. Mit ihnen legen Sie unter *Zusatzformulare* fest, welche
  Einträge welche Formulare bekommen und welche davon Pflicht sind.
* **Sonstige Aufnahme:** Wer in einer Sitzung eine sonstige Aufnahme hochlädt (Baustein *Upload einer Aufnahme*),
  muss eine dieser Kategorien wählen. Legen Sie passende an, z. B. „Video“.
* Der Haken *Kategorien sind Pflicht* über der Liste verlangt für jeden neuen Eintrag eine Kategorie.
* Vor dem Löschen zeigt die App, welche Einträge die Kategorie tragen.

Die Rundgänge *Laborlisten* und *Kategorien* im Hilfemenü (**?**) zeigen beides an den echten Seiten, ebenso
*Probanden*, *Stimuli & Playlisten* und *Marker*.

## 4. Formulare und Zusatzangaben

Sie können ein Formular auf zwei Arten verwenden: als **Fragebogen in der Sitzung** (Baustein „Fragebogen“) oder
für **Zusatzangaben (Metadaten)** zu einem Eintrag, etwa die Händigkeit eines Probanden (siehe *Zusatzformulare an
Tabellen* weiter unten).

**Ein Formular bauen.** Klicken Sie unter *Vorbereiten → Fragebögen* auf **Neues Formular** und geben Sie einen
Namen ein. Das Formular öffnet sich auf einer eigenen Seite. Links stehen die Fragen, rechts sofort die Ansicht der
Probanden.

![Ein Formular mit seinen Fragen und der Ansicht der Probanden](bilder/de/fragebogen-bauen.png)

* **Neue Frage** fragt zuerst nach dem Typ und dann nur nach dem, was dieser Typ braucht. Das Suchfeld daneben
  nimmt eine vorhandene Frage auf. So bleiben Antworten über Formulare hinweg vergleichbar.
* **Pflicht** steht an jeder Frage. Pflichtfragen müssen beantwortet sein, bevor es weitergeht.
* Die Pfeile ändern die Reihenfolge. Über das Menü **⋯** bearbeiten Sie eine Frage, kopieren sie als neue oder
  nehmen sie heraus.
* **Nur zeigen, wenn …** im selben Menü macht eine Frage von einer früheren Antwort abhängig. *Welche Medikamente?*
  erscheint dann nur, wenn *Medikamente heute* mit *Ja* beantwortet ist. Das geht nach Fragen mit Auswahl, Ja/Nein,
  Skala oder Zahl und gilt nur in diesem Formular. Eine verborgene Frage ist keine Pflicht und speichert nichts. Im
  Export bleibt ihre Zelle leer. Die Bedingung wirkt überall, wo Sie das Formular ausfüllen: in der Sitzung, im
  Fragebogen für zu Hause, beim Einrichten eines Geräts und bei Zusatzangaben. Nur beim Import aus einer Tabelle
  übernimmt die App die Antworten so, wie sie dort stehen.
* Gehört eine Frage zu mehreren Formularen, steht das dabei. Eine Änderung gilt dann überall.

Die App speichert sofort. In einem Termin erscheint das Formular über den Baustein *Fragebogen*. Der Reiter
*Fragen* zeigt alle Fragen aller Formulare.

**Die Typen der Fragen:**

| Typ | Eingabe in der Sitzung | Gespeichert als | Grenzen |
|---|---|---|---|
| Text | Textfeld | Text | max. Länge |
| Ganzzahl / Zahl | Zahlenfeld | Zahl | min / max |
| Ja/Nein | zwei Knöpfe *Ja* und *Nein*, ohne Klick bleibt die Frage unbeantwortet | true / false, sonst leer | - |
| Skala (Likert) | Punkte, z. B. 1 bis 5, mit Beschriftung der Enden, ab 12 Punkten (z. B. 0 bis 100) ein Schieberegler | Zahl | Bereich (max. 101 Punkte) |
| Einfachauswahl | eine Option | die Option | - |
| **Mehrfachauswahl** | beliebig viele Optionen | Liste der Optionen | mindestens / höchstens angekreuzt |
| Rangfolge | Optionen nach oben/unten schieben oder *Die Reihenfolge stimmt so* | Liste in Rangfolge, sonst leer | - |
| **Datum** | Datumsfeld | `JJJJ-MM-TT` | - |
| **Datum und Uhrzeit** | Datum und Uhrzeit | `JJJJ-MM-TTTHH:MM` | - |
| JSON | Textfeld | JSON (z. B. Ergebnisse eines Add-ons) | - |

**Schieberegler.** Eine Skala mit 12 oder mehr Punkten, z. B. 0 bis 100, erscheint als Schieberegler, in der
Sitzung und im Fragebogen für zu Hause. Beantwortet ist er erst, wenn ihn jemand bewegt oder angeklickt hat. So
entsteht keine Antwort aus Versehen in der Mitte. Stehen mehrere Skalen mit denselben Punkten und Beschriftungen
hintereinander, zeigt die Sitzung sie als Tabelle. Schieberegler bleiben einzeln.

**Antworten, die allein stehen.** Manche Antworten einer Mehrfachauswahl schließen alle anderen aus, etwa „Nichts
davon“ oder „Keine Angabe“. Welche das sind, kreuzen Sie im Dialog der Frage an. Wer eine davon wählt, wählt damit
alle anderen ab, und umgekehrt. Eine dünne Linie trennt sie von den übrigen. Auch beim Import nimmt die App keine
Antwort an, die beides mischt. Ein Beispiel ist die Koffeinfrage in der Übungsstudie und in der Vorlage
„Tagesform“.

**Ein Formular als Datei.** *Als Datei speichern* (Menü **⋯** in der Zeile eines Formulars) speichert es mit allen
Fragen, Einstellungen und Kategorien als `<Name>.eeg-form.json`, ohne Antworten und ohne Personen. In einer anderen
Installation öffnen Sie die Datei mit *Formular aus Datei …*. Die App zeigt zuerst, was mit jeder Frage passiert:
**neu**, **schon da, wird mitbenutzt** (gleicher Name, gleiche Einstellungen) oder **neu, anderer Name** (gleicher
Name, andere Einstellungen, dann „Name (2)“). Erst *Importieren* legt etwas an. Was schon da ist, bleibt
unverändert. Zum Speichern genügt das Recht, Formulare zu lesen, zum Übernehmen müssen Sie sie bearbeiten dürfen.

**Ein Formular kopieren.** *Kopieren* im selben Menü legt „Name (2)“ mit denselben Fragen, Pflichtfeldern und
derselben Kategorie an, z. B. für eine Variante eines Fragebogens. Beide Formulare benutzen dieselben Fragen, sie
werden nicht verdoppelt.

**Zusatzformulare an Tabellen (Metadaten).** Formulare lassen sich auch an Einträge anderer Tabellen hängen, z. B.
an Stimuli („Valenz“, „Erregung“), Orte, Studien, Playlists, Markergruppen, Hersteller, Kanäle, Sitzungen und
**Probanden** (z. B. Händigkeit, Sehhilfe). Welche Tabelle welche Formular-**Kategorie** bekommt, legen Sie unter
*Vorbereiten → Fragebögen → Zusatzformulare* fest. Dort kann eine Kategorie auch **Pflicht** sein: Einträge ohne
ein solches Formular zeigen in ihrer Tabelle ein Warndreieck, und *Nur unvollständige* zeigt genau diese Einträge.
Bei Sitzungen steht in der Liste der Hinweis „Pflichtformular“, und unter *Daten* gibt es den Filter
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

## 5. Eine Sitzung durchführen (Versuchsleitung)

**Zwei Wege aufzunehmen.**

![Die Seite Sitzungen: oben eine neue Sitzung starten, darunter alle Sitzungen mit ihrem Stand](bilder/de/sitzung-starten.png)

* *Einfach:* Der Unicorn Recorder nimmt das EEG auf, die Präsentation schickt jeden Marker direkt dorthin, und Sie
  laden die Datei danach in der Sitzung hoch. Den Puls einer Uhr oder ein anderes Signal speichert die App in der
  Sitzung. Sie brauchen dafür weder LSL noch LabRecorder.
* *Alles in einer Datei:* Mit LSL und LabRecorder landen EEG, Marker und weitere Geräte in einer XDF-Datei mit
  gemeinsamer Zeitbasis (*Geräte & Aufnahme*). Das ist nötig, wenn zwei Geräte auf Millisekunden zusammenpassen
  müssen.

Beides geht auch zugleich, und ebenso ohne EEG, zum Beispiel nur mit Puls und Markern. Sie wählen es in der
Präsentation rechts im Fenster **Aufnahme**:

* **EEG mit dem Unicorn Recorder:** Das Fenster zeigt, wohin die Marker gehen (Standard: dieser Rechner, Port
  1000). *Testmarker senden* schickt einen Marker zur Probe. Er muss im Unicorn Recorder zu sehen sein. Läuft der
  Unicorn Recorder auf einem anderen Rechner oder mit einem anderen Port, hilft *Ziel ändern*. Laden Sie die Datei
  danach in der Sitzung hoch, liest die App sie selbst (siehe Kapitel 7, *Biosignale*).
* **Puls der Uhr in die Sitzung:** Die Aufzeichnung startet und stoppt mit der Präsentation. Dafür muss eine
  Sitzung gewählt sein. Sendet die Uhr noch nicht, weist die Vorprüfung darauf hin.
* **Alle Geräte in eine Datei (LSL):** LabRecorder startet und stoppt mit der Präsentation.

Im Protokoll der Sitzung stehen die Marker immer, auch wenn nichts angehakt ist.

Brauchen Sie LSL nie, blenden Sie *EEG & Biosignale* unter *Verwaltung → Einstellungen → Bereiche ein- und
ausblenden* aus. Die Präsentation bietet dann keine LSL-Aufnahme mehr an.

**Der Ablauf.**

1. **Starten:** Wählen Sie unter *Durchführen → Sitzungen* oben Studie und Proband. Gibt es nur eine Studie, ist
   sie schon gewählt. Einen neuen Probanden legen Sie mit **Neu** daneben an, die nächste freie Kennung steht schon
   da. Der nächste offene Termin ist eingetragen, Sie können ihn ändern. *Wer füllt aus?* legt fest, wo: *An diesem
   Computer*, *An diesem Computer, gesperrt* (Probandenmodus), *Mit dem Handy* (im Labornetz) oder *Im eigenen
   Konto*. Ort und *Seiten zeigen für* (alle, nur Proband, nur Versuchsleitung) stehen eingeklappt unter *Weitere
   Angaben*. Noch schneller geht es über die Liste darunter: Unter *Als Nächstes* steht, wer mit welchem Termin
   dran ist, mit einem Knopf *Starten*.
2. **Durchführen:** Die Sitzung zeigt eine Seite nach der anderen und sonst nur oben einen Balken für den
   Fortschritt. Was nur die Versuchsleitung braucht, steht oben rechts unter *Versuchsleitung*: Proband und Gruppe,
   *Stimuluspräsentation*, *Geräte & Aufnahme* und *Unterbrechen*. Die App speichert die Antworten bei jedem
   Seitenwechsel. Eine unterbrochene Sitzung steht unter *Sitzungen* ganz oben bei *Angefangen*. **Fortsetzen**
   öffnet sie an derselben Stelle. Ungültige Eingaben und fehlende Pflichtfragen zeigt die App sofort. Schließen
   Sie die Seite mit ungespeicherten Antworten oder laden Sie sie neu, fragt die App vorher nach. Hat der Proband
   bei diesem Termin schon eine Sitzung, wählen Sie *Fortsetzen* oder *Löschen & neu starten*. Das löscht die
   Antworten. Aufnahmen, Geräteaufbau, Lesebestätigungen und die Protokolle früherer Präsentationen bleiben.
3. **Präsentation:** Hat der Termin einen Baustein *Präsentation*, öffnet **Präsentation öffnen** sie mit Sitzung,
   Playlist und Markern, und *Zurück zur Sitzung* führt an dieselbe Stelle. Wurde sie noch nicht ganz gezeigt,
   fragt *Weiter* nach. Fehlt am Ende der Sitzung noch etwas, nennt die letzte Seite, welche Seiten offen sind.
   Sonst öffnen Sie *Durchführen → Präsentation*, wählen oben Sitzung, Playlist und Markergruppe und klicken auf
   **Start**. Mehr dazu steht unten bei *Die Präsentation*.
4. **Alle Geräte in eine Datei (LSL)** (freiwillig): LabRecorder schreibt EEG, Marker und Smartwatch in eine
   XDF-Datei. Die App startet und stoppt die Aufnahme und ordnet die Datei der Sitzung zu. Mehr dazu steht unten
   bei *Geräte & Aufnahme*.
5. **Geräte-Setup:** Halten Sie in der Sitzung Kanalqualität und geänderte Einstellungen fest.
6. **Notizen:** Vorkommnisse und Abweichungen schreiben Sie unter *Sitzungen* (Stift) oder im Bericht auf.

**Die Präsentation.** In der Mitte steht die Bühne. Dort laufen die Stimuli. Darunter liegt die Playlist als
Filmstreifen: Unter jedem Bild stehen Dauer und Markercode, ein roter Strich zeigt, wo der Durchlauf gerade ist.
Ganz unten sind **Start** und **Stopp**, die Zeit und ein Satz, was gerade läuft und was danach kommt.

![Präsentation: Bühne, Filmstreifen und Fenster](bilder/de/praesentation.png)

* **Drei Angaben oben.** Sitzung, Playlist und Markergruppe. Die Felder suchen beim Tippen auch nach Studie,
  Proband und Kategorie. Ohne Sitzung ist es ein Testlauf. Nach dem ersten Durchlauf merkt sich die App, welche
  Markergruppe und welche Marker zu einer Playlist gehören, und trägt sie beim nächsten Mal ein. Plant der Termin
  eine andere Playlist, warnt die Vorprüfung. Sind mehrere Präsentationen geplant, wählt **Noch eine Präsentation**
  nach dem Ende die nächste aus, die noch fehlt.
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
* **Optionen.** Hier stehen die gemischte Reihenfolge, Übergangsmarker, das schwarze Bild zwischen den Stimuli, das
  Quadrat für die Fotodiode und die Pause. Hat die Studie den Ablauf festgelegt, sind sie gesperrt. **Für diese
  Sitzung ändern** gibt sie frei, **Wie geplant** stellt den festgelegten Ablauf wieder her. Eine Abweichung zeigt
  die Vorprüfung, und der Bericht nennt sie.
* **Probandenfenster.** Der Knopf auf der Bühne öffnet ein zweites Fenster nur für den Probanden. Ziehen Sie es auf
  den zweiten Bildschirm und klicken Sie einmal hinein, dann füllt es den Bildschirm. Der Proband sieht nur die
  Stimuli, ohne Knöpfe und ohne Mauszeiger. Sie behalten die Steuerung und eine kleine Ansicht. Vor dem Start steht
  dort „Gleich geht es los.“
    * Schließt jemand das Fenster mitten im Durchlauf, laufen die Stimuli in Ihrem Fenster weiter. Ein Film macht
      an derselben Stelle weiter. Das Protokoll vermerkt es.
    * Ist das Fenster verdeckt, warnt die App. Der Durchlauf geht weiter, aber der Proband sieht nichts.
    * Auf *Nächster Stimulus* klickt die Versuchsleitung. Soll der Proband selbst weiterklicken, nehmen Sie
      *Vollbild* ohne Probandenfenster.
    * Mit Probandenfenster kommt ein Marker einige Millisekunden später und etwas unruhiger als ohne. Kommt es auf
      jede Millisekunde an, nehmen Sie *Vollbild* oder messen Sie mit der Fotodiode nach.
* **Töne.** Bei einem Ton zeigt die Bühne nur ein Notensymbol. Den Namen der Datei sehen nur Sie, in der Leiste
  unten.
* **Protokoll.** Jeder Marker steht dort mit Bestätigung. Läuft ein Film oder Ton nicht an, steht das dort und in
  der Leiste unten, und mit *Nächster Stimulus* geht es weiter.
* **Wenn der Server kurz weg ist.** Die Präsentation läuft weiter, und die App speichert das Protokoll, sobald er
  wieder da ist. Lassen Sie die Seite so lange offen. Verlassen Sie sie mitten im Durchlauf, fragt die App nach.

**Geräte & Aufnahme.** Hier verbinden Sie Uhr und EEG, sehen ihre Signale live und nehmen ohne Stimuli auf. Die
Seite ist so aufgebaut wie die Präsentation: Die Bühne zeigt das gewählte Signal groß, darunter liegt jedes Signal
als Kachel, ganz unten ist ein einziger Knopf: *Aufnahme starten*.

![Geräte & Aufnahme: der Puls der letzten Minuten](bilder/de/puls-live.png)

* **Puls.** Links steht der aktuelle Wert groß, darunter Mittel, tiefster und höchster Wert. Rechts läuft der
  Verlauf bis zu zwei Minuten. Kommt zehn Sekunden nichts an, steht dort *kein Signal*, und die Linie bekommt eine
  Lücke.
* **Aufnahme.** Haken Sie rechts an, was aufgenommen wird: *Puls in die Sitzung*, *Alle Geräte in eine Datei (LSL)*
  oder beides. Für den Puls muss oben eine Sitzung gewählt sein. Unter *Gerät, Quelle und Notizen* ergänzen Sie
  Einzelheiten. Kommt kein Puls an, während ein anderes Gerät sendet, sagt die App, dass dieses Gerät so nicht
  aufgenommen wird. Haken Sie dann *Alle Geräte in eine Datei (LSL)* an.
* **Geräte.** Hier starten Sie die Verbindung: Uhr oder Brustgurt über Bluetooth, eine Uhr-App über das WLAN,
  Unicorn über LSL oder ein Testsignal ohne Gerät. *Sichtbare Streams* nennt, was LabRecorder aufnehmen würde.
  **Live ansehen** daneben zeigt den Stream sofort, egal von welchem Hersteller das Gerät ist.
* **Qualität.** Sobald ein EEG sendet, steht hier für jede Elektrode, ob das Signal gut ist.
* **Dateien.** Hier liegen die Aufnahmen der Sitzung. XDF-Dateien aus dem Aufnahmeordner übernehmen Sie mit
  *Importieren* in die gewählte Sitzung.
* **Technik.** Netzwerk, Ordner, Name des Markerstreams und Versionen.

Einzelheiten zu LabRecorder und zum Netzwerk:

* **LabRecorder:** Läuft er nicht, startet ihn der Knopf **LabRecorder starten**, mit eingeschalteter
  Fernsteuerung. Das Setup bringt LabRecorder mit. Die App findet ihn dort und an den üblichen Orten. Einen anderen
  Ort tragen Sie unter *Technik* ein.
* **Mit der Präsentation** startet und stoppt LabRecorder, sobald dort *Alle Geräte in eine Datei (LSL)* angehakt
  ist. Soll die Aufnahme schon vorher laufen, starten Sie sie unter *Geräte & Aufnahme*. Die Präsentation übernimmt
  sie dann und beendet sie am Schluss.
* **Vor jedem Start** prüft die App LabRecorder und die Streams neu. War vorher ein EEG zu sehen und jetzt nicht
  mehr, startet sie erst beim zweiten Klick. Läuft noch die Aufnahme einer anderen Sitzung, stoppen Sie diese
  zuerst.
* **Während der Aufnahme** warnt die App, wenn LabRecorder nicht mehr antwortet oder die Datei nicht mehr wächst.
  Die Datei kommt immer in die Sitzung, für die sie aufgenommen wurde.
* **Mehrere Rechner:** Im Modus *Lokal* nimmt LabRecorder nur die Streams dieses Rechners auf. Im Modus *Labor*
  kommen auch Streams anderer Rechner in die Datei. Die Prüfung nennt sie vor dem Start.
* **Speicherplatz:** Die Prüfung zeigt den freien Speicherplatz des Aufnahmeordners. Unter 1 GB kommt eine Warnung
  mit den ungefähren Stunden EEG, die noch passen. Unter 100 MB startet die Aufnahme nicht, weil eine volle
  Festplatte sie mitten in der Sitzung abbrechen würde.
* **Andere Signale:** Schickt eine Uhr, ein Handy oder ein kleines Programm ein anderes Signal (z. B.
  Hautleitwert), bekommt es eine eigene Kachel. Name und Einheit kommen aus *Verwaltung → Laborlisten →
  Biosignalarten* (gleiches Kürzel). Sendet das Gerät über das WLAN, starten Sie das Programm mit **EEG Framework
  im Labornetz (für Tablets)**. Beim normalen Start ist es im Netz nicht erreichbar.

**Fragebogen zu Hause.** Soll der Proband einen Fragebogen schon vor dem Termin ausfüllen, geht das ohne Konto per
E-Mail: [Kapitel 5a](#5a-fragebogen-fur-zu-hause).

**Probandenmodus.** Das Fenster zeigt nur diese Sitzung. Verlassen lässt es sich nur mit PIN oder Passwort. Nach
fünf falschen Versuchen ist das Konto fünf Minuten gesperrt.

## 5a. Fragebogen für zu Hause

Probanden können den Fragebogen eines Termins **zu Hause** ausfüllen, ohne Konto, ohne Installation und ohne
Internet. Das EEG Framework bleibt dabei auf Ihrem Rechner. Sie verschicken nur eine Datei per E-Mail. Alles dazu
steht auf der Seite *Durchführen → Fragebogen für zu Hause*.

![Fragebogen für zu Hause: Datei erstellen, verschicken, Antwort einlesen](bilder/de/fragebogen-zu-hause.png)

**So läuft es ab:**

1. **Datei erstellen.** Wählen Sie Studie und Termin. Die Liste zeigt alle Probanden der Studie mit ihrem Stand
   (*noch keine Datei*, *Datei erstellt, Antwort fehlt*, *Antwort eingelesen*, *im Labor begonnen*). Haken Sie die
   Probanden an und klicken Sie auf **Datei erstellen**. Bei einem Probanden entsteht
   `Fragebogen_<Kennung>_Termin<Nr>.html`, bei mehreren eine ZIP-Datei mit einer Datei je Proband. Freiwillig sind
   **Antwort an (E-Mail-Adresse)**, sie steht dann am Ende des Fragebogens, und **Hinweis für die Probanden** für
   die erste Seite, z. B. „Bitte bis Freitag ausfüllen“. Gibt es die Sitzung noch nicht, legt die App sie dabei an.
2. **Per E-Mail schicken.** Öffnen Sie die Datei zuerst selbst mit einem Doppelklick. So sieht sie auch der
   Proband. Senden Sie sie dann mit Ihrem eigenen Mailprogramm als Anhang. **E-Mail-Vorlage anzeigen** gibt Ihnen
   Betreff und Text mit Anleitung und Frist, zum Kopieren oder direkt im Mailprogramm. Die Datei hängen Sie selbst
   an.
3. **Der Proband füllt aus.** Er öffnet den Anhang im Browser seines Computers, beantwortet die Fragen Seite für
   Seite (Deutsch oder Englisch, Pflichtfragen und Grenzwerte werden wie im Labor geprüft, eine Pause ist möglich)
   und wählt am Ende **Antwortdatei speichern**. Die Datei `Antwort_<Kennung>_Termin<Nr>.json` schickt er als
   Anhang zurück.
4. **Antwort einlesen.** Wählen Sie auf derselben Seite unter *Antwort einlesen* eine oder mehrere Antwortdateien
   und klicken Sie auf **Prüfen**. Die App zeigt je Datei, zu welchem Probanden und Termin sie gehört und was sie
   speichern würde. Erst **Antworten speichern** schreibt die Antworten in die Sitzung. Bericht, Export und
   Auswertung behandeln sie dann wie im Labor eingegebene.

**Was in die Datei kommt.** Die Texte und Fragebögen der Seiten, die Probanden sehen dürfen (Umfang *Alle* oder
*Nur Proband*), mit allen Fragetypen. **Nicht** in der Datei sind Seiten nur für das Team, Bilder, Töne, Videos,
Dokumente mit Lesebestätigung, Add-ons, Geräte-Setup und Aufnahmen. Sie brauchen den Laborrechner und bleiben für
den Termin im Labor. Die Seite nennt vor dem Erstellen, was in der Datei ist und was für das Labor bleibt. Ein
Termin kann also zu Hause beginnen (Fragebogen) und im Labor weitergehen (Messung).

**Datenschutz.** In der Datei und in der Antwort steht nur die **Kennung** des Probanden, nie der Name und nie die
Gruppe. Die Datei lädt nichts aus dem Internet und sendet nichts dorthin. Die Antworten verlassen den Computer des
Probanden erst mit seiner E-Mail. E-Mails sind meist nicht verschlüsselt, deshalb steht die Kennung statt des
Namens darin.

**Wenn etwas nicht klappt:**

| Was passiert | Was hilft |
|---|---|
| Das Mailprogramm lehnt den HTML-Anhang ab. | Packen Sie die Datei in eine ZIP-Datei (Rechtsklick → *Senden an → ZIP-komprimierter Ordner*) oder teilen Sie sie über die Cloud Ihrer Hochschule. |
| Der Proband kann keinen Anhang zurückschicken. | Er öffnet am Ende des Fragebogens *Der Anhang funktioniert nicht?* und kopiert den **Antwortcode** (Text zwischen `EEG-ANTWORT:` und `:ENDE`) in seine E-Mail. Sie wählen auf der Seite *Antwortcode aus einer E-Mail einfügen* und fügen den Text der E-Mail ein. |
| Der Proband schickt den Fragebogen selbst zurück statt der Antwortdatei. | Die App erkennt das und sagt es. Der Proband öffnet die Datei noch einmal und wählt am Ende *Antwortdatei speichern*. Seine Eingaben sind noch da. |
| Der Anhang lässt sich am Handy nicht ausfüllen. | Die Datei ist für den Browser an einem Computer gemacht (Firefox, Chrome, Edge, Safari). |
| In der Sitzung steht schon eine andere Antwort. | Sie bleibt, wie sie ist, und die Prüfung zeigt es. Überschrieben wird sie nur mit dem Haken *Antworten … durch die aus der Datei ersetzen*. |
| „Die Sitzung wurde zurückgesetzt …“ | Beim Zurücksetzen einer Sitzung verfallen vorher erstellte Dateien. Erstellen und schicken Sie eine neue. |
| Eine Datei ging an den falschen Probanden. | Die Antwort landet immer in der Sitzung, für die Sie die Datei erstellt haben. Sie erkennen sie an der Kennung im Kopf des Fragebogens und in der Prüfung. Setzen Sie im Zweifel die Sitzung zurück und erstellen Sie neue Dateien. |

Ein Briefumschlag unter *Sitzungen* und im Bericht zeigt, ob eine Datei erstellt wurde und ob die Antwort schon
eingelesen ist. Sie brauchen das Recht *Sitzungen: Bearbeiten*, auch als Studienrolle.

## 6. Nach der Sitzung: Verlauf, Berichte, Export, Import

* **Sitzungen** (*Durchführen → Sitzungen*): alle Sitzungen in den drei Abschnitten *Angefangen*, *Als Nächstes*
  (noch nicht gestartet) und *Abgeschlossen*. Die Knöpfe darüber zeigen nur einen Abschnitt, das Suchfeld findet
  Probanden, Termine, Orte und Notizen. Ist oben eine Studie gewählt, zeigt die Liste nur diese. Unter *Filter*
  stehen Zeitraum, Termin, Standort, Daten (ohne Aufnahme, Markerabweichung, offene Lesebestätigung, Kanalprobleme,
  Notizen, Pflichtformular fehlt) und Zusatzangaben. Der Stand zeigt ausgefüllte Seiten, Aufnahmen, LSL-Abgleich
  und Probleme. *Export* oben rechts nimmt die Sitzungen der Liste mit.
* **Berichte:** *Bericht* in der Zeile zeigt eine Sitzung, ein Klick auf den Probanden alle seine Sitzungen, ein
  Klick auf den Termin alle Sitzungen dieses Termins. Alles lässt sich drucken.
* **Export** (*Auswerten → Export*): eine ZIP-Datei mit den Antworten (breit mit einer Zeile je Sitzung und lang
  mit einer Zeile je Antwort), Geräte-Setups, Dateien, einem Auswerteskript für XDF und auf Wunsch einem
  BIDS-Datensatz. Namen und Geburtsdatum sind nicht dabei, nur das Alter bei der Sitzung. Übungsstudien fehlen im
  Export über alle Studien.
    * **Semikolon oder Komma:** Mit Semikolon stehen Dezimalzahlen mit Komma (`7,5`), so liest sie das deutsche
      Excel. Mit Komma als Trennzeichen stehen sie mit Punkt (`7.5`) für R und Python. In R liest `read.csv2` die
      Dateien mit Semikolon.
    * Beginnt eine Antwort wie eine Formel (z. B. mit `=`), steht ein `'` davor, damit Excel sie nicht ausführt.
      Beim Einlesen nimmt die App es wieder weg.
* **Import** (*Auswerten → Daten importieren*): Probandenlisten, Fragebogenantworten (z. B. von Papierbögen),
  Zusatzangaben je Sitzung (z. B. Ergebnisse aus MNE, EEGLAB oder R) und Formulare einer Tabelle, als CSV oder
  Excel. *Prüfen* zeigt zuerst für jede Zeile, was passieren würde. Erst *Importieren* speichert. Modus *Ergänzen*
  füllt nur leere Felder, *Überschreiben* ersetzt vorhandene Werte. Leere Zellen löschen nie etwas.

![Der Bericht einer Sitzung mit den Antworten des Probanden](bilder/de/bericht.png)

## 7. Auswertung

Wählen Sie unter *Auswerten → Studienauswertung* eine Studie. Die Seite hat drei Reiter:

![Die Studienauswertung, Reiter „Fortschritt“: Stand jedes Probanden je Termin](bilder/de/auswertung.png)

* **Fortschritt:** Für jeden Probanden und Termin sehen Sie, ob die Sitzung fehlt, leer, begonnen oder vollständig
  ist. Auch geplante Termine sind dabei.
* **Fragen:** Für jede Frage, Gruppe und jeden Termin stehen dort bei Zahlen und Skalen n, Mittelwert, SD, Median
  und Spannweite, bei einer Auswahl die Verteilung (bei Mehrfachauswahl als Anteil der Antwortenden), bei
  Rangfolgen der mittlere Rang und bei einem Datum das früheste und späteste. Mit *Aufteilen nach* trennen Sie die
  Antworten nach der Antwort auf eine andere Frage, aus dem Zusatzformular des Probanden (z. B. „Händigkeit“) oder
  aus einem Formular der Sitzung (z. B. „Bedingung A/B“). Gruppen fasst die App dabei zusammen, Termine bleiben
  getrennt. Sitzungen ohne Antwort stehen unter *keine Antwort*. Zur Wahl stehen Fragen mit wenigen möglichen
  Antworten. Wurde die Frage in einer Sitzung zweimal gestellt, zählt hier die letzte Antwort.
* **Biosignale:** Mittelwert eines Signals (z. B. Herzfrequenz) oder EEG-Bandleistung (Delta bis Gamma) je
  Stimulus, Gruppe und Termin. Wählen Sie bei *Zusammenfassen nach* eine Frage aus den Zusatzformularen der Stimuli
  (z. B. „Valenz“), fasst die App alle Stimuli mit derselben Antwort zu einer **Bedingung** zusammen.
    * **Welche Dateien die App liest:** XDF von LabRecorder, CSV und BDF des Unicorn Recorders und EDF anderer
      Geräte. Laden Sie die Datei in der Sitzung hoch und lassen Sie als Art *EEG-Daten* stehen. Der Bericht zeigt
      dann ihre Kanäle und Marker und unter *Inhalt ansehen* die Kurven.
    * Beim EEG beginnt die Seite mit der Bandleistung Alpha, bei anderen Signalen mit dem Mittelwert. Kanäle ohne
      EEG (Trigger, Batterie, Zähler, Bewegung) zählen nicht mit.
    * Lücken in der Aufnahme rechnet die App nicht mit. Ist eine Datei beschädigt, steht das am Ergebnis.
    * Marker aus der Datei bekommen den Namen des Stimulus, wenn die Präsentation in derselben Sitzung lief.
    * Eine CSV-Datei braucht EEG-Spalten (z. B. *EEG 1* oder *Fz*) und eine Angabe zur Zeit: eine Zeitspalte oder
      den Zähler des Unicorn Recorders. Die hochgeladene Datei bleibt, wie sie ist.

Jede Tabelle gibt es als CSV für R, SPSS, JASP oder Python. Diese Seite beschreibt die Daten nur. Tests rechnen Sie
im [Analysebaukasten](#7a-analysebaukasten) oder mit diesen Programmen.

## 7a. Analysebaukasten

Unter *Auswerten → Analysebaukasten* bauen Sie Auswertungen selbst, Baustein für Baustein von oben nach unten wie
ein Rezept. Unter jedem Baustein zeigt eine kleine Tabelle, was der Schritt aus den Daten gemacht hat.

![Eine Analyse im Baukasten: Bausteine von oben nach unten, unter jedem das Ergebnis](bilder/de/analyse-baukasten.png)

1. Klicken Sie auf **Neue Analyse** und wählen Sie eine Vorlage. Ohne eigenen Namen heißt die Analyse wie die
   Vorlage. Die Vorlagen stehen in drei Gruppen: *Für Ihre Daten* (leer, Fragebogen, Herzfrequenz, Alpha-Leistung,
   LabChart-Datei, *Alpha bei geschlossenen Augen*, *Reize vergleichen*), *Üben mit den Rundgängen* und
   **Beispiele: jede Funktion einmal** (fünf fertige Analysen einer erfundenen Beispielstudie, die zusammen jeden
   Baustein, jede Rechnung, jedes Diagramm und jeden Test zeigen).
2. Wählen Sie im ersten Baustein **Daten** die Art und die Studie, auf Wunsch auch Gruppe und Termin.
3. Fügen Sie mit **+ Baustein hinzufügen** weitere Bausteine an. Mit ↑ und ↓ ändern Sie die Reihenfolge, das Kreuz
   entfernt einen Baustein.
4. **Ergebnis als CSV** speichert die Tabelle des letzten Bausteins, z. B. für JASP, R oder Excel.
5. **Als Bericht speichern** legt die ganze Analyse in eine Datei: jeden Baustein mit seinen Einstellungen, den
   ersten Zeilen seiner Tabelle, Diagrammen und Testergebnissen, am Ende die Ergebnistabelle. Sie öffnen die Datei
   mit einem Doppelklick im Browser und können sie drucken, auch als PDF.

**Die Bausteine:**

* **Daten** holt die Zeilen, mit denen Sie rechnen. Zur Wahl stehen:
    * *Fragebogenantworten:* eine Zeile pro Sitzung, eine Spalte pro Frage.
    * *Herzfrequenz* der Smartwatch und *EEG-Bandleistung* der Unicorn: eine Zeile pro Sitzung und Abschnitt
      zwischen zwei Markern, meist ein Stimulus. Die Bandleistung ist ein grober Überblick ohne Filter und ohne
      Bereinigung von Artefakten.
    * *Beispielstudie* und *Übungsdaten:* erfundene Zahlen zum Ausprobieren (siehe unten).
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
    * Rang, z-Wert und Ausreißer rechnen auf Wunsch je Gruppe, z. B. je Person.
* **Umformen** ordnet die Tabelle neu. *Breit* macht aus den Werten einer Spalte eigene Spalten, also eine Zeile
  pro Person und eine Spalte je Bedingung. So braucht es der gepaarte Test. Gibt es für eine Person und Bedingung
  mehrere Zeilen, mittelt *Breit* sie und sagt es. *Lang* stellt mehrere Spalten untereinander. *Liste aufklappen*
  macht aus den Einzelwerten eines Add-ons eine Zeile je Durchgang oder Reiz.
* **Zusammenfassen** rechnet pro Gruppe (bis zu drei Spalten) n, Mittelwert, SD, Standardfehler, Median, Minimum
  und Maximum aus oder zählt nur. Dazu gibt es den *Zusammenhang zweier Spalten je Gruppe* (n, r, Spearmans ρ und
  Kendalls τ). Er zeigt z. B. für jede Person, wie gut Bewertung und Messwert zusammenpassen.
* **Verbinden** holt die Spalten einer zweiten Tabelle dazu, z. B. zu jeder Zeile mit Herzfrequenz die Antworten
  des Fragebogens. Die App verbindet über die Sitzung, sonst über den Probanden. Andere Spalten wählen Sie selbst.
  Die zweite Tabelle darf pro Schlüssel nur eine Zeile haben. Zeilen ohne Partner bleiben mit leeren Spalten stehen
  oder fallen weg.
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
  Frage aus dem Zusatzformular der Stimuli, z. B. das Genre.
* Die **Beispielstudie** hat 30 erfundene Personen in drei Gruppen (Training, Entspannung, Kontrolle) mit Alter,
  Geschlecht, Kaffee, Schlaf und fünf Fragen zum Wohlbefinden. Die dritte Frage ist umgekehrt gestellt, eine
  Antwort fehlt. Dazu kommt eine Messung in Ruhe, Aufgabe und Erholung. Die fünf Beispiele heißen *Fragebogen
  auswerten*, *Messwiederholung*, *Zusammenhänge*, *Reaktionszeiten* und *Häufigkeiten*. Nur *Liste aufklappen*
  kommt nicht vor, denn es braucht die Liste eines Add-ons.
* Die **Übungsdaten** sind 20 erfundene Personen in zwei Gruppen mit einem Fragebogen und einer Messung, dazu ein
  Ruhe-EEG mit offenen und geschlossenen Augen und eine Studie mit bewerteten Liedern.

**Die Diagramme:**

| Diagramm | Was es zeigt |
|---|---|
| Balken oder Linie | einen Wert je Kategorie, mehrere Zeilen derselben Kategorie werden gemittelt |
| Mittelwerte mit Fehlerbalken | Mittelwerte mit ± einem Standardfehler oder dem 95-%-Bereich, darunter die Zahlen |
| Histogramm | die Verteilung einer Spalte |
| Boxplot | Verteilungen: Kasten = mittlere Hälfte, Strich = Median, Kreise = Ausreißer. Er braucht die einzelnen Zeilen, gehört also vor das Zusammenfassen |
| Punktwolke | den Zusammenhang zweier Zahlenspalten mit einer Ausgleichsgeraden, darunter n, r, r², p, Steigung, Achsenabschnitt, Spearmans ρ und Kendalls τ (bis 2000 Zeilen), mit „Farben nach“ auch je Gruppe |

**Als Bild speichern** unter jedem Diagramm legt es als PNG-Datei ab, immer mit dunkler Schrift auf Weiß.

**Die Tests:**

| Test | Wofür | Ergebnis |
|---|---|---|
| t-Test, zwei Gruppen | zwei Gruppen verschiedener Personen (nach Welch), bei mehr Gruppen wählen Sie zwei | t, df, p, 95-%-Bereich, d |
| t-Test, dieselben Personen zweimal | zwei Zahlenspalten, z. B. vorher und nachher (gepaart) | t, df, p, 95-%-Bereich, d |
| Einstichproben-t-Test | eine Gruppe gegen einen festen Wert, z. B. gegen 0 | t, df, p, 95-%-Bereich, d |
| Mann-Whitney-U-Test | zwei Gruppen ohne Normalverteilung, z. B. Ränge oder kurze Skalen | U, p, r (rangbiserial) |
| Wilcoxon-Test | dieselben Personen zweimal ohne Normalverteilung | W, p, r (rangbiserial) |
| Einfaktorielle ANOVA | mehr als zwei Gruppen verschiedener Personen | F, df, p, η². Sie sagt, *dass* sich Gruppen unterscheiden, nicht welche |
| Chi-Quadrat-Test | zwei Merkmale mit Kategorien, z. B. Gruppe und ja oder nein | χ², df, p, Cramérs V, die Kreuztabelle |
| Cronbachs Alpha | Passen die Fragen einer Skala zusammen? | α, je Frage die Trennschärfe und α ohne diese Frage |

* Das Ergebnis steht als Satz da, darunter ein Satz, was es bedeutet, und die Zahlen als Tabelle.
* Alle Tests rechnen zweiseitig und brauchen **eine Zeile pro Person**. Der Baukasten warnt, wenn ein Proband
  mehrfach vorkommt, bei weniger als zehn Werten und bei mehreren Tests in einer Analyse.
* d ist Cohens d mit der gemeinsamen Standardabweichung, beim gepaarten Test d_z (mittlere Differenz geteilt durch
  die Streuung der Differenzen). Manche Programme rechnen d beim Welch-Test etwas anders. Bei gleich großen Gruppen
  kommt dasselbe heraus.
* Die Rangtests rechnen wie R: ohne gleiche Werte und bei weniger als 50 Werten exakt, sonst mit der Näherung über
  die Normalverteilung. Der Chi-Quadrat-Test nimmt bei einer 2×2-Tabelle die Korrektur nach Yates und warnt bei
  kleinen erwarteten Häufigkeiten. Alle Zahlen sind gegen SciPy geprüft.

**Speichern und teilen.** Jede Änderung wird von selbst gespeichert. Alle mit dem Recht *Berichte: ansehen* sehen
die Analysen des Teams und bauen eigene. Ändern oder löschen kann eine Analyse nur, wer sie angelegt hat, die
anderen machen eine Kopie.

**Was der Baukasten nicht rechnet.** Vergleiche nach einer ANOVA, mehrere Faktoren, Messwiederholung mit mehr als
zwei Zeitpunkten, Regression mit mehreren Größen und gemischte Modelle rechnen Sie mit der CSV-Datei in JASP, R
oder SPSS.

**Üben.** *Eigene Analyse bauen* im Lernpfad zeigt den Weg Schritt für Schritt. Die Übungsvorlagen unter *Neue
Analyse* sind *Fragebogen und Messung verbinden* (zwei Tabellen verbinden, den Zusammenhang zeichnen, den
Unterschied der Gruppen prüfen), *Alpha bei geschlossenen Augen* (pro Person zusammenfassen, umformen, gepaarter
Test) und *Reize vergleichen* (Bezug zur Ruhe, und warum man nicht alle Punkte aller Personen in einen Topf wirft).

**Add-ons.** Unten auf der Seite stehen eigene Bausteine. Jeder ist eine HTML-Datei, die zum Beispiel eine KI
geschrieben hat (*KI-Vorlage kopieren*, Anleitung in [`addons.md`](addons.md)). Add-ons laufen abgeschottet im
Browser, ohne Internet. Neben der Tabelle dürfen sie die Daten für ein Diagramm mitgeben, das die App darüber
zeichnet. Zwei Beispiele fügen Sie mit einem Klick hinzu:

* **LabChart-Text einlesen** liest Textexporte von LabChart Lightning und rechnet pro Abschnitt und Kanal
  Mittelwert, RMS, Maximum und Minimum. Wählen Sie dafür im Baustein **Daten** die Art *Datei mit einem Add-on
  einlesen* und dann die Dateien. Die Tabelle wird mit der Analyse gespeichert, die Datei nicht. *Kurve zeigen*
  zeichnet die Messkurve der ersten Datei.
* **Prozent vom Maximum** rechnet eine Spalte in Prozent ihres Maximums um (% MVC).

Steht hinter einem Beispiel *neue Fassung*, bringt ein Klick es auf den neuen Stand.

**Add-on mit KI erstellen.** Sie müssen nicht programmieren können. Es genügt, wenn Sie beschreiben, was Sie
brauchen. Der Assistent *Add-on mit KI erstellen* führt in vier Schritten zum eigenen Baustein:

1. **Beschreiben:** Schreiben Sie in normalen Worten, was das Add-on tun soll. Beispiele zum Anklicken helfen
   dabei.
2. **KI fragen:** Klicken Sie auf *Auftrag für die KI kopieren*, fügen Sie ihn in eine KI ein (z. B. ChatGPT,
   Gemini, Copilot, Claude oder die KI Ihrer Hochschule) und senden Sie ihn ab. Forschungsdaten und Namen gehören
   nicht in die KI.
3. **Antwort einfügen:** Fügen Sie die ganze Antwort der KI ein. Die App prüft sie sofort. Findet sie ein Problem,
   kopieren Sie mit *Problem für die KI kopieren* einen Text, den Sie der KI zurückgeben.
4. **Ausprobieren und speichern:** Die App probiert das Add-on an einer Beispieltabelle oder an Ihrer Datei aus.

Mit *Beispielantwort einfügen (zum Üben)* probieren Sie den Weg ohne KI aus. Nachlesen können Sie alles in der
Anleitung **Add-ons mit KI erstellen**.

**Add-ons für Aufnahmen** rechnen mit den Messwerten selbst, also mit jedem Kanal eines EEGs oder jedem Pulsschlag.
Wählen Sie im Baustein **Daten** die Art *Aufnahme mit einem Add-on auswerten*, dann Add-on und Studie, und klicken
Sie auf **Auswerten**. Die App gibt dem Add-on eine Aufnahme nach der anderen und zeigt den Fortschritt.
*Abbrechen* geht jederzeit. Lässt sich eine Aufnahme nicht lesen, geht es mit der nächsten weiter. Tabelle und
Bilder werden mit der Analyse gespeichert. Ändern Sie danach die Auswahl, sagt der Baustein, dass Sie neu auswerten
müssen.

![Der Baustein „Daten“ wertet Aufnahmen mit einem Add-on aus](bilder/de/aufnahme-addon.png)

* Mitgeliefert sind vier: *Reaktion auf Marker* (gemittelte Kurve, z. B. die P300), *Puls pro Abschnitt* (mit
  RMSSD, wenn das Gerät Schlagabstände sendet), *Signalqualität* und *Reaktion auf Marker (MNE)*.
* Die **Beispielaufnahme (erfunden)** steht bei *Studie* zur Wahl. Darin stecken eine P300 bei 300 ms an Pz,
  Alpha-Wellen an Oz und Netzbrummen an C4.
* **Mit KI erstellen:** Wählen Sie im Assistenten *Aufnahmen auswerten*. Fünf Themen zum Anklicken füllen die
  Beschreibung aus. In Schritt 4 rechnet das Add-on mit der Beispielaufnahme, und die App vergleicht das Ergebnis
  mit der bekannten Lösung.
* **Was das Add-on sieht:** Messwerte, Zeiten, Kanalnamen und Marker. Proband, Gruppe, Termin und Datei schreibt
  die App erst danach in die Tabelle. Die Aufnahmen selbst bleiben unverändert.
* Gibt ein Add-on mehrere Tabellen zurück, wählen Sie unter dem Knopf, mit welcher es weitergeht. **Bilder** stehen
  über der Tabelle, mit einer Auswahl je Aufnahme, und kommen in den Bericht (die ersten 40).
* Unter dem Knopf steht, wann, mit welcher Fassung des Add-ons und mit welchen Bibliotheken gerechnet wurde.
* Hat die Sitzung keine Datei mit Puls, nimmt die App den Puls, den sie selbst aufgezeichnet hat (*Geräte &
  Aufnahme*).

**Python für Add-ons** (freiwillig). Add-ons dürfen auch in Python geschrieben sein und NumPy, SciPy, pandas,
Matplotlib, scikit-learn, statsmodels, PyWavelets, MNE und NeuroKit2 benutzen. Dafür braucht jeder Computer einmal
ein Zusatzpaket (69 MB). Sie holen es bei den Add-ons unter *Python für Add-ons*, mit **Aus dem Internet holen**
oder **Aus einer Datei (USB-Stick)**. Diese Datei erstellen Sie auf einem Computer mit fertigem Paket über **Paket
für andere Computer speichern**. Hinzufügen und entfernen dürfen alle, die die *Einstellungen* bearbeiten dürfen.
Auch Python läuft abgeschottet im Browser und ohne Internet.

Nachlesen können Sie alles in der Anleitung **Add-ons für Aufnahmen**.

## 8. Administration

* **Konten** (*Verwaltung → Konten & Rollen*): anlegen, Startpasswort vergeben, Zugangsblatt mit QR-Code drucken,
  sperren.
* **Rollen** (*Verwaltung → Konten & Rollen → Rollen*): Rechte je Bereich. *Als diese Rolle ansehen* zeigt die App
  mit den Rechten einer Rolle. Studienrollen legen Sie in der jeweiligen Studie an.
* **Einstellungen:** automatische Abmeldung, Sperre nach Fehlversuchen, Zugang und Darstellung für alle. Was nur
  eine Seite betrifft, steht auf dieser Seite: die automatische Sicherung unter *Sicherungen*, die Aufbewahrung
  unter *Protokoll & E-Mails*, *Kategorien sind Pflicht* bei den Kategorien.
* **Sicherheit** (*Verwaltung → Einstellungen*): Mindestlänge der Passwörter (6 bis 64 Zeichen, voreingestellt 8,
  empfohlen 10 oder mehr), auf Wunsch mit Ziffer, Groß- und Kleinbuchstaben und Sonderzeichen, dazu die
  Mindestlänge der Benutzernamen (1 bis 30 Zeichen, voreingestellt 3). Die Regeln gelten nur für neue Passwörter
  und Benutzernamen, auch bei Probanden. Bestehende bleiben gültig, niemand wird ausgesperrt. Startpasswörter
  erzeugt die App passend zu den Regeln.
* **Zweiter Faktor** (*Mein Konto*): Zusätzlich zum Passwort fragt die Anmeldung nach einem Code aus einer
  Authenticator-App auf dem Handy, zum Beispiel Aegis, Google Authenticator oder Microsoft Authenticator. Das
  kostet nichts und braucht kein Internet. Jedes Konto kann ihn einschalten, und eine Rolle kann ihn verlangen
  ([Kapitel 2](#2-rollen-im-uberblick)). Beim Einrichten gibt es acht Wiederherstellungscodes für den Fall, dass
  das Handy fehlt. Sind auch die weg, setzt ein Administrator den zweiten Faktor unter *Verwaltung → Konten &
  Rollen* zurück. Passt ein Code nicht, gehen die Uhren von Handy und Laborrechner meist verschieden.
* **Anmeldung mit dem Hochschulkonto** (Shibboleth): Dafür braucht es einen Webserver davor, den die IT einrichtet.
  Anleitung: [`hochschul-login.de.md`](hochschul-login.de.md).
* **Bereiche ein- und ausblenden** (*Verwaltung → Einstellungen → Bereiche ein- und ausblenden*): Blenden Sie aus,
  was Ihr Labor nicht nutzt: Stimuli & Präsentation, Marker, EEG & Biosignale (mit Geräten, Herstellern, Kanälen,
  Frequenzbändern und Biosignalarten), Puls der Uhr, Fragebogen für zu Hause, Analysebaukasten oder Daten
  importieren. Ein Labor, das nur mit Fragebögen arbeitet, sieht dann kein EEG mehr. Ausgeblendete Bereiche fehlen
  für alle Konten im Menü, in der Suche und in den Rundgängen. Daten und Rechte bleiben, wie sie sind, und ein Link
  auf eine ausgeblendete Seite funktioniert weiter. Einschalten bringt alles zurück.
* **Darstellung für alle** (*Verwaltung → Einstellungen*): der Standard des Labors für Platz und Dauer der
  Meldungen, Textgröße, Dichte und Animationen. Er gilt für die Anmeldeseite und für jedes Konto, das unter
  *Darstellung & Bedienung* nichts anderes gewählt hat.
* **Protokoll** (*Verwaltung → Protokoll & E-Mails*): Anmeldungen, Rechte, Löschungen, Exporte, Importe und
  Einstellungen, auch als CSV. Dort stellen Sie auch ein, wie lange die App Einträge aufbewahrt.
* **E-Mails:** Benachrichtigungen (neues Konto, freigegebener Fragebogen, Passwort zurückgesetzt), je nach
  Einstellung als Datei im Ordner `outbox` oder über einen Mailserver.

![Rollen: Rechte je Bereich](bilder/de/rollen.png)

## 8a. Testzentrum

Das *Testzentrum* steht unter *Verwaltung*. Ganz oben ist die **Systemprüfung**. Sie ändert nichts und prüft
Programm und Version, Datenbank (auf Fehler), Stand der Datenbank, Datenordner (beschreibbar?), freier Platz (unter
1 GB ein Hinweis, unter 100 MB ein Fehler), Sicherungen (wie alt ist die neueste?), Engine, Lab Streaming Layer und
LabRecorder. Grün ist in Ordnung, gelb ein Hinweis, rot ein Fehler. Jede Zeile sagt, was zu tun ist. Ist *EEG &
Biosignale* ausgeblendet, prüft sie LSL und LabRecorder nicht.

Die **Testläufe** darunter gibt es nur im Projektordner der Entwickler, denn sie brauchen Node.js, den Testbrowser
und die Testdateien. Ein installiertes Programm bringt nur die Systemprüfung mit. Im Projektordner zeigt die Seite
die letzten Testläufe mit ihrem Ergebnis. **Testseite öffnen** öffnet die Testseite in einem neuen Fenster mit
*Schnelltest* (1 bis 2 Minuten), *Alles* (etwa 15 Minuten) und *Selbsttest*.

* Starten lassen sich die Tests nur **an dem Rechner, auf dem das EEG Framework läuft**, nicht über das Netz.
* Für die *Startprobe* und den Bau des Setup-Programms muss die App geschlossen sein. Öffnen Sie zuerst die
  Testseite und schließen Sie dann die App. Das Fenster der Tests bleibt offen.
* Einzelheiten: [`DEVELOPER.md`](DEVELOPER.md), Abschnitt 5.

## 9. Sicherung und Wiederherstellung

**In der App.** *Verwaltung → Sicherungen* zeigt alle Sicherungen. Dort erstellen Sie eine neue (mit oder ohne
Medien), laden eine herunter oder löschen von Hand erstellte. Auch das **Zurückspielen** bestellen Sie dort und
tippen zur Bestätigung den Namen der Sicherung ein. Es läuft beim nächsten Start der App, bevor irgendetwas die
Datenbank benutzt. Danach meldet die Seite, ob es geklappt hat. Bis zum Neustart können Sie die Bestellung
zurücknehmen. Alles steht im Protokoll.

**Erinnerung.** Gibt es noch keine Sicherung oder ist die letzte älter als sieben Tage, sehen alle, die Sicherungen
machen dürfen, auf der Startseite die Karte *Zeit für eine Sicherung*. Liegt zwischen zwei automatischen
Sicherungen mehr Zeit, ist die Frist doppelt so lang wie dieser Abstand (bei „alle 14 Tage“ also 28 Tage). *Später*
blendet die Karte bis zur nächsten Anmeldung aus. Meistens lief der Laborrechner lange ohne Neustart, denn die
automatische Sicherung entsteht beim Start, oder sie ist ausgeschaltet.

* **Automatisch:** Vor dem Start sichert das Programm Datenbank, Medien und XDF-Dateien in den Ordner `backups` des
  Datenordners, wenn die letzte automatische Sicherung älter ist als eingestellt. Voreingestellt ist eine Sicherung
  am Tag. Die neuesten 14 bleiben, ältere automatische löscht die App. Einstellung und Stand stehen oben auf der
  Seite *Sicherungen*.
* **Von Hand:** *Verwaltung → Sicherungen* → **Sicherung erstellen**. Diese Sicherungen löscht die App nie von
  selbst.
* **Zurückspielen ohne App:** Schließen Sie alle Fenster der App. Im Programmordner
  (`%LOCALAPPDATA%\Programs\EEG Framework`) zeigt `restore.bat` die Sicherungen und ihren Ordner.
  `restore.bat <Name aus der Liste>` in einer Eingabeaufforderung spielt eine zurück. Der bisherige Stand bleibt im
  Datenordner erhalten.
* **Im Projektordner** (Entwickler): `backup.bat` und `restore.bat backups\<Datei>.zip`, siehe
  [`DEVELOPER.md`](DEVELOPER.md), Abschnitt 7.
* **Vor einem Update** sichert der Start die Datenbank von selbst (`eeg_backup_vor_update_von_<Version>_…zip`, ohne
  Medien, denn die ändert ein Update nicht). Diese Sicherungen zählen als „von Hand“ und werden nie aufgeräumt.
* **Zweiter Ort:** Kopieren Sie Sicherungen regelmäßig auf ein anderes, verschlüsseltes Laufwerk.
* **Speicherplatz:** Die Seite *Sicherungen* zeigt die Größe aller Sicherungen und den freien Platz des Laufwerks
  und warnt, wenn er knapp wird. Reicht der Platz für eine Sicherung und 500 MB Reserve nicht, lässt die App die
  automatische Sicherung aus und startet trotzdem. Verschieben Sie dann alte Sicherungen auf ein anderes Laufwerk,
  verringern Sie *Anzahl behalten* oder schalten Sie *Medien und XDF-Dateien mitsichern* aus.

## 9a. Nach Änderungen: die Tests

Dieses Kapitel ist nur für Personen, die im Projektordner am Programm selbst arbeiten. Klicken Sie nach jeder
Änderung an Texten, Batchdateien oder Code unter *Verwaltung → Testzentrum* auf **Testseite öffnen**. Kreuzen Sie
**Schnelltest** an, vor einer Weitergabe **Alles**, und klicken Sie auf *Ausgewählte Tests starten*. Jeder Schritt
wird grün oder rot. Bei Rot nennt die Meldung Datei, Zeile und was zu tun ist. Echte Daten verändern die Tests
nicht. Mehr dazu: [`TESTS.md`](TESTS.md) und [`DEVELOPER.md`](DEVELOPER.md).

## 9b. Mehrere Laborrechner mit einem Server

Normalerweise speichert jeder Rechner seine Daten selbst. Sollen mehrere Laborrechner mit denselben Studien,
Probanden und Sitzungen arbeiten, liegen die Daten auf einem **Server** im selben Netz: auf einem eigenen Laptop im
Labor oder auf einem Server der Hochschule. Auf dem Server läuft die kostenlose Datenbank PostgreSQL, dazu gehört
ein gemeinsamer Ordner für Bilder, Videos und Aufnahmen. Geräte, Marker und LSL bleiben an jedem Laborrechner. Wie
Sie den Server vorbereiten, zeigt die Anleitung *Mehrere Laborrechner mit einem Server* (**?** → *Kurze
Anleitungen*).

*Verwaltung → Server & Rechner* zeigt, womit dieser Rechner arbeitet und welche Rechner gerade verbunden sind.
Ändern können Sie das nur am Rechner selbst, nicht vom Tablet, und nur mit dem Recht *Server & Rechner*.

* **Verbinden:** Tragen Sie Adresse, Datenbank, Benutzer, Passwort und den gemeinsamen Ordner ein und klicken Sie
  auf **Verbindung prüfen**. Die App sagt, ob der Server leer ist oder schon Daten enthält.
* **Daten dieses Rechners umziehen** (nur auf einen leeren Server): Alles zieht um, auch Konten, Bilder und
  Aufnahmen. **Nur verbinden:** Der Rechner arbeitet mit den Daten des Servers. Seine eigenen bleiben unverändert
  auf dem Rechner liegen.
* **Wann es gilt:** beim nächsten Start. Bis dahin lässt sich die Bestellung zurücknehmen. Vor einem Umzug schreibt
  das Programm eine Sicherung, danach zählt es jede Tabelle nach. Klappt etwas nicht, bleibt alles beim Alten, und
  die Seite nennt den Grund.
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
Handy**. *Einladung erstellen* zeigt einen QR-Code und einen Code zum Eintippen. Beides lässt sich als Zettel
drucken. Die Einladung öffnet nur den Fragebogen dieser Sitzung, ohne Konto und ohne Namen. Sie gilt 14 Tage und
endet, sobald alle Seiten ausgefüllt sind. *Zurückziehen* macht sie sofort ungültig. In der Liste der Sitzungen
öffnet *Proband füllt aus* die Einladung noch einmal.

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
   erste Termin keine Seite für Probanden, sagt es, dass das Team übernimmt.

*Link beenden* schließt die Anmeldung. Wer schon wartet, lässt sich weiter annehmen. Unter *Angenommen* steht, wer
wann in welchen Text eingewilligt hat. An einem gemeinsamen Tablet beginnt *Andere Person an diesem Gerät anmelden*
von vorn. Den Link erstellen dürfen alle, die Probanden der Studie bearbeiten dürfen. Annehmen dürfen alle, die
Sitzungen starten dürfen. Klären Sie vorher mit Ihrer Ethikkommission, ob eine Einwilligung am Handy genügt,
besonders bei Minderjährigen.

**Eigener Eingang für Teilnehmer.** Sollen Handys in ein Gäste-WLAN und nicht ins Labornetz, schalten Sie unter
*Verwaltung → Einstellungen → Zugang im Labornetz* den eigenen Eingang ein und starten neu. Das EEG Framework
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

## 12. Häufige Fragen

| Frage | Antwort |
|---|---|
| Ein Menüpunkt fehlt. | Ihre Rolle hat für diesen Bereich kein Recht, oder der Bereich ist für alle ausgeblendet. Fragen Sie einen Administrator. |
| Ich habe eine Vorlage geändert, aber die Sitzung zeigt die alte Fassung. | Das ist gewollt. Gestartete Sitzungen sind eingefroren, neue nutzen die neue Fassung. |
| Ein Rundgang hängt. | Er wartet auf Ihre Aktion (pulsierender Punkt). *Schritt überspringen* geht weiter, **?** startet ihn neu. |
| Ein Element im Rundgang ist nicht zu sehen. | Die Seite hat sich geändert, oder Ihre Rolle sieht den Knopf nicht. Der Schritt erscheint dann in der Mitte. |
| Kann ich in der Übungsstudie etwas kaputt machen? | Nein. Sie betrifft nur sich selbst und wird mit *Übungsstudie löschen* entfernt. |
| Wie bekomme ich die Daten nach R oder SPSS? | *Auswerten → Export* (ZIP) oder die CSV-Dateien der Studienauswertung. |
| Nach einer Änderung am Programm startet die App nicht mehr oder eine Seite ist leer. | Das betrifft nur den Projektordner. Starten Sie `test.bat schnell`. Die Meldung nennt Datei und Zeile. Mehr dazu: [`TESTS.md`](TESTS.md). |
| Wo finde ich eine Seite schnell? | Drücken Sie **Strg+K**, tippen Sie ein paar Buchstaben und drücken Sie Enter. |
| Beim Start erscheint „Ein Teil läuft schon oder ein Port ist belegt“. | Es ist noch ein altes Fenster des Programms offen. Schließen Sie alle Fenster und starten Sie neu. Hilft das nicht, starten Sie den Rechner neu. |
| Ich brauche dieselbe Studie noch einmal (Folgestudie, Pilot). | *Vorbereiten → Studien* → Menü **⋯** → *Kopie anlegen* kopiert den Aufbau ohne Probanden und Sitzungen. |
| „Der Server ist nicht erreichbar.“ | Das Programmfenster am Laborrechner wurde geschlossen, oder das Gerät ist nicht im selben Netz. Starten Sie das Programm oder prüfen Sie das Netz und versuchen Sie es noch einmal. |
| „In der App ist ein unerwarteter Fehler aufgetreten.“ | Laden Sie die Seite neu (F5). Tritt der Fehler wieder auf, nennt die Zeile „Browser error“ in der Datei `backend.log` (Ordner `logs`) Seite und Fehler. |
| Ich möchte lieber in meinem Browser arbeiten (z. B. Firefox). | Klicken Sie im Programmordner (`%LOCALAPPDATA%\Programs\EEG Framework`) doppelt auf `tools\starten.bat`. Ein schwarzes Fenster startet alles und öffnet die App in Ihrem Browser. |
| Im Fenster des EEG Frameworks muss ich mich neu anmelden. | Das ist nur einmal nötig. Das Fenster hat sein eigenes Browserprofil und kennt die Anmeldung aus Ihrem Browser nicht. |
| Ich habe das Fenster geschlossen. Läuft noch etwas? | Nein. Mit dem letzten Fenster enden alle Teile des EEG Frameworks. |
| Kann ein Proband von zu Hause teilnehmen? | Für Fragebögen ja: *Fragebogen für zu Hause* erstellt eine Datei für die E-Mail, und Sie lesen die Antwort ein ([Kapitel 5a](#5a-fragebogen-fur-zu-hause)). Messungen bleiben im Labor. |
| Mein Handy mit der Authenticator-App ist weg. | Melden Sie sich mit einem Wiederherstellungscode an und wählen Sie unter *Mein Konto* **Neues Handy einrichten**. Ohne Codes setzt ein Administrator den zweiten Faktor unter *Verwaltung → Konten & Rollen* zurück. |
| „Mit Ihrer Rolle können Sie sich nur im Labor anmelden.“ | Die Rolle ist auf das Labornetz oder den Rechner selbst beschränkt, oder das Netz fehlt unter *Verwaltung → Einstellungen → Zugang im Labornetz*. |
| Welche Version habe ich? | Sie steht ganz unten im Hilfemenü (**?** oben rechts) und mit den Ordnern unter *Verwaltung → Testzentrum → Diese Installation*. |
| Etwas klappt nicht. Was schicke ich der Person, die das Programm betreut? | Das Hilfepaket: Startmenü → *Hilfepaket erstellen*. Es legt eine Datei auf den Desktop, ohne Datenbank, Antworten und Kennwörter. Was drin ist, steht in `LIESMICH.txt`. |
| Beim Start steht „Diese Daten wurden zuletzt mit Version … benutzt“. | Auf dem Rechner wurde eine **ältere** Version über eine neuere installiert. Installieren Sie die genannte oder eine neuere Version. An den Daten wurde nichts verändert. |
| Wo liegen meine Daten? | Im Datenordner: Startmenü → *Datenordner öffnen* (`%LOCALAPPDATA%\EEG Framework\Daten`). Das Programm selbst enthält keine Daten. |
| Wie installiere ich eine neue Version? | Schließen Sie das EEG Framework und führen Sie die neue Setup-Datei aus. Das Programm wird ersetzt, die Daten bleiben. Beim nächsten Start bringt es die Datenbank auf den neuen Stand ([`INSTALLATION.md`](INSTALLATION.md)). |
| Ich habe das EEG Framework deinstalliert. Sind die Daten weg? | Nur wenn Sie beim Entfernen „Auch alle lokalen Daten löschen“ angekreuzt und die zweite Rückfrage bestätigt haben. Sonst liegt der Datenordner noch da, und eine neue Installation findet alles wieder. |
| Der Proband hat sich vertippt. | Wählen Sie unter *Sitzungen* im Menü **⋯** der Zeile *Antworten ansehen und ändern*. Viele Antworten auf einmal ändern Sie per Import im Modus *Überschreiben*. Sie brauchen das Recht *Sitzungen: Bearbeiten*. |
| Die App hat die falsche Sprache. | Wechseln Sie sie oben rechts mit *Deutsch* oder *English*, auch auf der Anmeldeseite. Ihr Konto merkt sie sich. Startseite und neue Konten beginnen in der Sprache, die bei der Installation gewählt wurde. Um sie zu ändern, führen Sie die Setup-Datei noch einmal aus. |

## Glossar

Die Wörter der App in einfachen Worten, nach dem Alphabet. Im Hilfemenü (**?**) öffnet *Begriffe erklärt* dieses
Kapitel neben der Seite.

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
| Export | Antworten vieler Sitzungen als eine Datei speichern (CSV oder ZIP), z. B. für Excel, SPSS oder R |
| Formular | Liste von Fragen in fester Reihenfolge. Als Baustein „Fragebogen“ erscheint es in einer Sitzung |
| Frage | eine einzelne Frage mit ihrem Typ: Text, Zahl, Skala, Auswahl, Datum … |
| Fragebogen für zu Hause | Datei mit dem Fragebogen eines Termins, die Sie per E-Mail schicken. Der Proband füllt sie im Browser aus, ohne Konto und ohne Internet |
| Frequenzband | Bereich von Hirnwellen, z. B. Alpha mit 8 bis 13 Hz |
| Gerätemodell | ein Gerätetyp, z. B. das Unicorn, mit seinen Kanälen und Standardeinstellungen |
| Gruppe | Teil der Probanden mit denselben Terminen in fester Reihenfolge, z. B. „Kontrolle“ und „Intervention“ |
| Kategorie | Etikett zum Ordnen von Einträgen, z. B. „Pilot“. Jede Art von Eintrag hat ihre eigene Liste |
| Kennung | das Kürzel eines Probanden, z. B. `P-001`. In Exporten steht nur die Kennung, nie der Name |
| LabRecorder | kostenloses Programm, das EEG, Marker und Smartwatch zusammen in einer XDF-Datei aufzeichnet |
| Laborlisten | was für alle Studien gilt: Standorte, Geräte, Kanäle, Frequenzbänder, Biosignalarten und Kategorien |
| Lernpfad | die Rundgänge zum Mitmachen (**?** → *Rundgänge*). Ihre Einträge („Lernpfad …“) entfernt dort *Lernpfad aufräumen* |
| LSL / XDF | Lab Streaming Layer, eine gemeinsame Zeitbasis für EEG, Marker und Smartwatch. XDF ist das Dateiformat der Aufnahme |
| Marker | Markierung in der EEG-Aufnahme: ein Name und ein Wert, der festhält, wann genau ein Stimulus begann. Im Labor heißt er oft „Trigger“, auch bei der Unicorn (Spalte TRIG) |
| Pflichtformular | Kategorie von Zusatzformularen, die jeder Eintrag einer Tabelle haben soll |
| Playlist | Reihenfolge von Stimuli für die Präsentation |
| Präsentation | zeigt die Stimuli einer Playlist und sendet dabei die Marker an die Aufnahme |
| Proband | die Person, die an der Studie teilnimmt |
| Probandenmodus | gesperrtes Fenster, in dem der Proband nur seine Sitzung sieht. Verlassen lässt es sich nur mit PIN oder Passwort |
| Rolle | legt fest, was ein Konto darf, z. B. „Versuchsleitung“ |
| Rundgang | geführte Erklärung in der App (**?**), die auf die echten Knöpfe zeigt |
| Schnellsuche | Lupe oben oder Strg+K: findet Seiten, Studien, Probanden und Geräte |
| Seite | das, was der Proband auf einmal vor sich sieht, zusammengesetzt aus Bausteinen |
| Sicherung | Kopie aller Daten als ZIP-Datei, um nach einem Fehler alles wiederherzustellen |
| Sitzung | ein Termin eines Probanden: einmal gestartet, Seite für Seite ausgefüllt, abgeschlossen |
| Standort | Raum oder Labor, in dem gemessen wird |
| Stimulus | ein Bild, Ton, Video oder eine Aufgabe, die dem Probanden gezeigt wird |
| Studie | Ihr Forschungsvorhaben in der App: Gruppen, Termine, Probanden, Geräte |
| Studienrolle | Rechte nur für eine Studie, z. B. „Versuchsleitung nur in Studie A“ |
| Termin | die Folge von Seiten, die ein Proband an einem Stück durchläuft, z. B. „Vorgespräch“ oder „Messung A“ |
| Trigger | anderer Name für Marker (siehe dort) |
| Übungsstudie | Ihre persönliche Studie zum Üben. Beim Löschen verschwindet sie vollständig |
| Vorlage | fertiger Fragebogen, Text, Satz Marker, fertige Aufgabe oder ganzes Experiment zum Übernehmen (**Aus Vorlage …** auf der jeweiligen Seite, Experimente unter *Termine*) |
| Wegweiser | Karte auf der Startseite: die Schritte einer Studie mit ihrem Stand und dem nächsten Schritt |
| Zusatzangaben | die ausgefüllten Zusatzformulare eines Eintrags, z. B. die Händigkeit eines Probanden |
| Zusatzformular | Formular mit weiteren Angaben zu einem Eintrag, z. B. „Händigkeit“ am Probanden. Welche Einträge eines bekommen, steht unter *Fragebögen → Zusatzformulare* |
