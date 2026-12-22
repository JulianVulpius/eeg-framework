# Handbuch EEG Framework

Dieses Handbuch beschreibt die Arbeit mit der App aus Sicht der Rollen im Labor. Installation:
[`INSTALLATION.md`](INSTALLATION.md). Datenschutz: [`datenschutz.md`](datenschutz.md). Eigene Bausteine:
[`addons.md`](addons.md). Für Entwickler: [`DEVELOPER.md`](DEVELOPER.md). English: [`MANUAL.md`](MANUAL.md).

In der App öffnet **?** → *Handbuch öffnen* dieses Handbuch mit Inhaltsverzeichnis und Suche. **F1** öffnet auf
jeder Seite das passende Kapitel in einer Leiste neben der Seite.

---

## Einstieg: der Weg zur ersten Studie

Für alle, die zum ersten Mal mit der App arbeiten. Unbekannte Wörter erklärt das [Glossar](#glossar) am Ende.

![Die Startseite mit dem Wegweiser: Er zeigt die Schritte einer Studie und den nächsten Schritt](bilder/de/startseite.png)

**Vier Hilfen**

| Hilfe | Wo | Wofür |
|---|---|---|
| **Wegweiser** | Startseite (Klick auf *EEG Framework* oben links) | Zeigt für Ihre Studie, was erledigt ist und was als Nächstes kommt. Ein Klick führt auf die passende Seite. |
| **Hilfe zu dieser Seite** | Taste **F1** oder **?** oben rechts | Öffnet das Kapitel dieses Handbuchs zur aktuellen Seite in einer Leiste neben der Seite. Die Seite und Ihre Eingaben bleiben, wie sie sind. |
| **Rundgänge** | **?** oben rechts | Zeigen auf die echten Knöpfe und warten bei wichtigen Schritten, bis Sie sie selbst ausgeführt haben. *Diese Seite erklären* zeigt, was die aktuelle Seite kann. Im *Lernpfad* legen Sie selbst eine kleine Studie an, von der ersten Frage bis zur eigenen Analyse. Seine Einträge beginnen mit „Lernpfad“ und lassen sich mit einem Klick wieder entfernen. |
| **Kurze Anleitungen** | **?** → *Kurze Anleitungen* | Ein bis zwei Seiten zum Lesen, Herunterladen und Drucken, z. B. *Die erste Studie* oder *Messen mit Unicorn und Uhr*. Auf derselben Seite stehen der ganze Lernpfad und die Tastenkürzel. |

**Der Weg in acht Schritten**

1. **App starten.** Im Startmenü **EEG Framework** wählen (oder das Symbol auf dem Desktop). Es öffnet sich ein
   eigenes Fenster: zuerst die Startseite, dann die App. Dort anmelden. Das Fenster zu schließen beendet das
   Programm. Fehlt der Eintrag, ist das Programm noch nicht installiert: [`INSTALLATION.md`](INSTALLATION.md).
2. **Erst üben.** Beim ersten Anmelden bietet die App den **Lernpfad** an: etwa 40 Minuten, in Etappen. Was eine
   einzelne Seite kann, zeigt **?** → *Diese Seite erklären*. Fertige Fragebögen, Texte und Marker holt **Aus
   Vorlage …** oben auf den Seiten *Formulare*, *Bausteine* und *Marker-Gruppen*
   ([Kapitel 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente)).
3. **Ablauf festlegen.** Überlegen Sie zuerst auf Papier, was bei einem Termin nacheinander passiert
   (Begrüßung, Einwilligung, Fragebogen, Messung, Abschluss). In der App wird daraus ein **Termin** mit **Seiten**,
   darauf **Bausteine** (ein Text, ein Fragebogen …). Dann die **Studie** anlegen. Im Reiter *Aufbau* ist jede
   Spalte eine **Gruppe**, und darin stehen ihre Termine. Einen neuen Termin tippen Sie dort einfach ein, ein Klick
   auf seinen Namen öffnet ihn. Einzelheiten:
   [Kapitel 3](#3-eine-studie-aufbauen-studienleitung), Fragebögen: [Kapitel 4](#4-formulare-und-zusatzangaben).
   Schneller: **Aus Vorlage …** im Aufbau legt einen ganzen fertigen Termin an
   ([Kapitel 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente)).
4. **Probanden aufnehmen.** In der Studie, Reiter *Probanden*: **Probanden hinzufügen** legt auf einmal so viele an,
   wie Sie brauchen, mit Kennungen wie `P-001` statt der Namen, und verteilt sie auf die Gruppen. Ohne Gruppe lässt
   sich keine Sitzung starten.
5. **Geräte festlegen** (nur wenn gemessen wird). Im Aufbau der Studie beim Termin auf *Gerät* klicken und
   Unicorn-EEG oder Smartwatch wählen. Beide sind in einer neuen Installation schon angelegt, der *Unicorn Hybrid
   Black* mit seinen acht Kanälen in der richtigen Reihenfolge. Ändern oder löschen: *Verwaltung → Labor-Listen →
   Gerätemodelle*. Ob ein Gerät verbunden ist und Daten liefert, zeigt *Geräte & Aufnahme*.
6. **Proben.** Einmal alles mit sich selbst oder einer Kollegin durchspielen, am Messplatz und mit den echten
   Geräten. Erst dann die ersten Probanden einladen.
7. **Sitzungen durchführen.** *Durchführen → Sitzungen*: Studie und Proband wählen, starten und
   Seite für Seite durchgehen. Die App speichert bei jedem Seitenwechsel. Einzelheiten:
   [Kapitel 5](#5-eine-sitzung-durchfuhren-versuchsleitung).
8. **Auswerten, exportieren, sichern.** *Auswerten → Studienauswertung* zeigt Fortschritt und Antworten,
   *Auswerten → Export* liefert Dateien für Excel, SPSS, JASP oder R
   ([Kapitel 6](#6-nach-der-sitzung-verlauf-berichte-export-import), [Kapitel 7](#7-auswertung)). Am Ende jedes
   Messtags sichern: [Kapitel 9](#9-sicherung-und-wiederherstellung).

Die Schritte 3 bis 5, 7 und 8 zeigt der Wegweiser mit Ihrem aktuellen Stand: *Erledigt*, *Als Nächstes*, *Offen*.
Er lässt sich einklappen; die App merkt sich das.

**Wenn etwas nicht klappt**

* Zuerst **F1**: Das Kapitel zur Seite erklärt meist, was fehlt.
* Eine Meldung der App sagt, was nicht ging und warum. Bitte ganz lesen. Die häufigsten stehen in
  [Kapitel 12](#12-haufige-fragen).
* Antworten gehen nicht verloren, wenn das Fenster geschlossen wird: Eine unterbrochene Sitzung wird an derselben
  Stelle fortgesetzt.
* Bleibt es unklar: Notieren Sie die Seite, was Sie angeklickt haben und was die Meldung sagt (ein Foto des
  Bildschirms genügt), und geben Sie das an Ihre Betreuung weiter.

## Wie mache ich …?

Die häufigsten Aufgaben und wo sie in der App stehen. Noch schneller: **Strg+K** und ein paar Buchstaben tippen.

| Ich möchte … | Wo in der App | Mehr dazu |
|---|---|---|
| die App starten oder beenden | Startmenü → **EEG Framework**; Fenster schließen beendet | [Kapitel 1](#1-erste-schritte) |
| gefahrlos üben | **?** → *Diese Seite erklären* oder *Als Nächstes* (Übungsstudie) | [Kapitel 1](#1-erste-schritte) |
| alles einmal selbst von null anlegen | **?** → *Rundgänge* → Lernpfad; danach dort *Lernpfad aufräumen* | [Kapitel 1](#1-erste-schritte) |
| fertige Fragebögen, Texte oder Marker übernehmen | **Aus Vorlage …** auf *Formulare*, *Bausteine*, *Marker-Gruppen* | [Kapitel 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente) |
| Meldungen, Textgröße oder Dichte einstellen | Konto oben rechts → *Darstellung & Bedienung* | [Kapitel 1](#1-erste-schritte) |
| die App im Vollbild nutzen | Knopf mit den vier Ecken oben rechts oder **F11** | [Kapitel 1](#1-erste-schritte) |
| alle Tastenkürzel sehen | Taste **?** (nicht beim Tippen) oder **?** → *Tastenkürzel* | [Kapitel 1](#1-erste-schritte) |
| sehen, was als Nächstes zu tun ist | Startseite → **Wegweiser** | [Einstieg](#einstieg-der-weg-zur-ersten-studie) |
| eine neue Studie anlegen | *Vorbereiten → Studien* → **Neue Studie** | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| einen fertigen Termin (ganzes Experiment) übernehmen | *Vorbereiten → Termine* → **Aus Vorlage …** | [Kapitel 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente) |
| eine vorhandene Studie als Vorlage nehmen | *Vorbereiten → Studien* → Menü **⋯** → *Kopie anlegen* | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| einen Text oder eine Einwilligung zeigen | *Vorbereiten → Termine* → Termin öffnen → **Neuer Baustein** (Text bzw. Dokument mit Lesebestätigung) | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| einen Fragebogen bauen | *Vorbereiten → Fragebögen* → **Neues Formular**; danach im Termin als Baustein „Fragebogen“ | [Kapitel 4](#4-formulare-und-zusatzangaben) |
| einen Fragebogen an ein anderes Labor geben oder von dort übernehmen | *Vorbereiten → Fragebögen* → Menü **⋯** → *Als Datei speichern*; drüben *Formular aus Datei …* | [Kapitel 4](#4-formulare-und-zusatzangaben) |
| „Nichts davon“ oder „Keine Angabe“ allein ankreuzbar machen | Frage vom Typ Mehrfachauswahl → *Antworten, die allein stehen* | [Kapitel 4](#4-formulare-und-zusatzangaben) |
| den Ablauf eines Termins festlegen | *Vorbereiten → Termine* → auf den Namen klicken | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| Gruppen bilden (z. B. Kontrolle und Intervention) | Studie öffnen → Reiter *Aufbau* → **Neue Gruppe** | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| Probanden anlegen und in die Studie aufnehmen (auch viele auf einmal) | Studie öffnen → Reiter *Probanden* → **Probanden hinzufügen** | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| Probanden sich selbst anmelden lassen (QR-Code) | Studie öffnen → Reiter *Probanden* → **Selbstanmeldung** | [Kapitel 10](#10-laborbetrieb-im-netzwerk) |
| verstehen, wofür Labor-Listen und Kategorien da sind | Hilfe-Menü (**?**) → Rundgänge *Labor-Listen* und *Kategorien*; über jeder Liste steht ein Satz dazu | [Kapitel 3c](#3c-labor-listen-und-kategorien) |
| Bilder, Töne oder Videos zeigen | *Vorbereiten → Stimuli* → **Mehrere hinzufügen**, dabei gleich in eine Playlist legen | [Kapitel 3](#3-eine-studie-aufbauen-studienleitung) |
| Marker ins EEG schreiben | *Vorbereiten → Marker*; gesendet werden sie in der *Präsentation* | [Kapitel 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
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
| ein Konto für eine Kollegin | *Verwaltung → Konten & Rollen* → **Neues Konto** (nur Administration) | [Kapitel 8](#8-administration) |
| Regeln für Passwörter und Benutzernamen festlegen | *Verwaltung → Einstellungen → Sicherheit* | [Kapitel 8](#8-administration) |
| die Darstellung für das ganze Labor festlegen | *Verwaltung → Einstellungen → Darstellung für alle* | [Kapitel 8](#8-administration) |
| ungenutzte Teile ausblenden (z. B. Puls der Uhr, Fragebogen für zu Hause, EEG) | *Verwaltung → Einstellungen → Bereiche ein- und ausblenden* | [Kapitel 8](#8-administration) |
| prüfen, ob die Installation in Ordnung ist | *Verwaltung → Testzentrum → Systemprüfung* | [Kapitel 8a](#8a-testzentrum) |
| mit dem Tablet im Labor arbeiten | Startmenü → *EEG Framework im Labornetz (für Tablets)* | [Kapitel 10](#10-laborbetrieb-im-netzwerk) |

## 1. Erste Schritte

**Starten und beenden.** Im Startmenü **EEG Framework** wählen (oder das Symbol auf dem Desktop). Das Programm
öffnet sich in einem eigenen Fenster, ohne Adresszeile und Tabs. Eine Startseite zeigt, was gerade gestartet wird;
sobald alles läuft, erscheint die App. **Das Fenster zu schließen beendet das Programm.** Ein zweiter Start,
während es läuft, öffnet nur ein weiteres Fenster. Klappt der Start nicht, nennt die Startseite den Schritt, die
letzten Meldungen und die Datei mit den Einzelheiten (Ordner `logs`). Das Fenster merkt sich die Anmeldung getrennt
von Ihrem Browser.

**Programm und Daten.** Datenbank, Medien, Aufnahmen, Sicherungen und Protokolle liegen im **Datenordner**
(`%LOCALAPPDATA%\EEG Framework\Daten`; im Startmenü: *Datenordner öffnen*), getrennt vom Programm. Eine neue
Version wird über die alte installiert und lässt die Daten, wie sie sind. Wer am Programm selbst arbeitet, nutzt
statt der Installation den Projektordner mit `setup.bat` und `start.bat`: [`DEVELOPER.md`](DEVELOPER.md).

* **Welche Version läuft?** Unten im Hilfe-Menü (**?** oben rechts) und unter *Verwaltung → Testzentrum →
  Diese Installation*. Dort steht auch, wo Programm und Daten liegen.
* **Update:** Startet zum ersten Mal eine neuere Version, legt sie **vor** jeder Änderung an der Datenbank eine
  Sicherung an (`eeg_backup_vor_update_…zip` im Ordner `backups`; sie wird nie automatisch gelöscht). Ein
  **älteres** Programm startet auf den Daten einer neueren Version nicht: Es nennt die Version, die gebraucht wird,
  und verändert nichts.
* **Im Startmenü** liegen außerdem *EEG Framework im Labornetz (für Tablets)*, *Datenordner öffnen* und
  *Hilfe-Paket erstellen*.
* **Hilfe-Paket:** Wenn etwas nicht klappt, sammelt *Hilfe-Paket erstellen* die Protokolle und technischen
  Angaben in **einer** Datei auf dem Desktop, zum Verschicken an Ihre Betreuung. Nicht dabei sind Datenbank,
  Antworten, Medien, Aufnahmen, Kennwörter und Einstellungen; E-Mail-Adressen werden aus den Protokollen entfernt.
  Protokolle können aber Kontonamen und Kennungen von Probanden nennen. Die Datei `LIESMICH.txt` im Paket sagt, was
  drin ist (bei einer Installation auf Englisch: `README.txt`). In der laufenden App: *Verwaltung → Testzentrum →
  Hilfe und Übung* → **Hilfe-Paket herunterladen** (Recht *Einstellungen: Ansehen*).
* **Beispielstudie:** *Verwaltung → Testzentrum → Hilfe und Übung* legt die Beispielstudie „Emotionsstudie
  2026“ an, legt sie neu an oder entfernt sie (Recht *Einstellungen: Bearbeiten*). Am besten nur auf einem
  Übungsrechner: Die Probanden sind erfunden, stehen aber zwischen den eigenen Daten.

**Ohne Edge und Chrome.** Das eigene Fenster ist der „App-Modus“ von Microsoft Edge (gehört zu Windows 10 und 11)
oder Google Chrome. Fehlen beide, öffnen sich ein schwarzes Fenster und die App im Standardbrowser. Das schwarze
Fenster offen lassen: Es zu schließen beendet das Programm. Tablets im Labornetz nutzen ihren Browser (Kapitel 10).

**Anmelden.** Beim allerersten Start legen Sie das erste Administrationskonto an. Weitere Konten vergibt die
Administration (*Verwaltung → Konten & Rollen*) mit einem Startpasswort, das bei der ersten Anmeldung geändert werden
muss. Nach einigen falschen Passwörtern wird das Konto für kurze Zeit gesperrt; nach längerer Inaktivität meldet
die App ab (beides unter *Verwaltung → Einstellungen*). Wie lang ein Passwort sein muss und ob es Ziffern, Groß-
und Kleinbuchstaben oder Sonderzeichen braucht, legt die Administration fest (*Verwaltung → Einstellungen →
Sicherheit*). Beim Eintippen eines neuen Passworts hakt eine Liste unter dem Feld die erfüllten Regeln ab. Das
**Auge** rechts im Passwortfeld zeigt, was Sie getippt haben; ein zweiter Klick verbirgt es wieder.

**Oberfläche.** Links steht das Menü in der Reihenfolge der Arbeit; es zeigt nur, was Ihre Rolle nutzen darf:

* **Durchführen:** *Sitzungen*, *Probanden*, *Präsentation*, *Geräte & Aufnahme* und *Fragebogen für zu Hause*.
* **Vorbereiten:** *Studien*, *Termine* (mit Seiten und Bausteinen), *Fragebögen* (mit Fragen und Zusatzformularen),
  *Stimuli* (mit Playlisten) und *Marker*.
* **Auswerten:** *Studienauswertung*, *Analyse-Baukasten*, *Daten importieren* und *Export*.
* **Verwaltung** klappt mit einem Klick auf: *Labor-Listen* (Standorte, Geräte, Kategorien …), *Konten & Rollen*,
  *Einstellungen*, *Sicherungen*, *Protokoll & E-Mails*, *Server & Rechner* und *Testzentrum*.

Gehören zu einem Menüpunkt mehrere Seiten, stehen sie als Reiter oben auf der Seite. Oben rechts: die **Lupe**
(Schnellsuche), **?** (Hilfe), **vier Ecken** (Vollbild; ein zweiter Klick, **F11** oder Esc beendet es), Sprache
und Ihr Konto (Passwort, PIN für den Probandenmodus, *Darstellung & Bedienung*, Hell/Dunkel, Abmelden).

**Darstellung & Bedienung.** Über Ihr Konto oben rechts → *Darstellung & Bedienung* (oder ganz oben auf *Mein
Konto*) stellen Sie ein:

* **wo Meldungen erscheinen** (sechs Stellen: oben oder unten, links, in der Mitte oder rechts),
* **wie lange** sie bleiben (kurz, normal, lang; Fehler bleiben immer länger),
* die **Textgröße** (normal, groß, sehr groß),
* die **Dichte** (kompakt zeigt mehr Zeilen auf kleinen Bildschirmen),
* ob es **Animationen** gibt,
* ob Listen eine **ID-Spalte** zeigen (die interne Nummer eines Eintrags, nützlich für Rückfragen).

Hell, dunkel oder wie Windows wählen Sie im Menü unter Ihrem Namen. *Probemeldung zeigen* zeigt sofort, wie es
aussieht; *Zurücksetzen* stellt alles zurück. Die Einstellungen gehören zu Ihrem Konto und gelten auf jedem
Rechner, an dem Sie sich anmelden. Meldungen haben rechts ein **Kreuz**; mit der Maus darauf bleiben sie stehen.
Hat die Administration einen **Standard für das Labor** festgelegt (*Verwaltung → Einstellungen → Darstellung für
alle*), folgt alles, was Sie nicht selbst wählen, diesem Standard, auch die Anmeldeseite. *Zurücksetzen* kehrt
dann zum Standard des Labors zurück.

**Listen.** Alle Listen funktionieren gleich:

* Ein Klick auf den **Namen** öffnet den Eintrag.
* **Ein Suchfeld** durchsucht alle Spalten. Daneben stehen Auswahlfelder, z. B. für die Kategorie, und die Zahl der
  Einträge.
* Ein Klick auf eine **Spalte** sortiert, ein zweiter dreht die Reihenfolge um. Spalten, in denen bei keinem Eintrag
  etwas steht, fehlen.
* Rechts in der Zeile stehen die häufigsten Knöpfe, alles Weitere liegt im Menü **⋯**.
* Der Knopf oben rechts nennt, was er anlegt (**Neue Studie**, **Neuer Proband** …).
* Die App merkt sich Suche und Sortierung, bis Sie sie schließen.

Lange Listen zeigen zuerst 50 Einträge und unten einen Knopf für weitere. Die Spalte **Ersteller** erscheint erst,
wenn Einträge von mehr als einem Konto stammen. In einem Fenster schmaler als 900 Pixel ist das Menü geschlossen;
der Knopf mit den drei Strichen oben links öffnet es über der Seite.

**Löschen.** Vor dem Löschen sagt die App, was mit gelöscht wird. Wird ein Eintrag noch gebraucht, nennt sie die
Stellen mit Links dorthin.

**Tastenkürzel.** Die Taste **?** (nicht beim Tippen in ein Feld) oder **?** → *Kurze Anleitungen* → Reiter
*Tastenkürzel* zeigt alle Tastenkürzel: Strg+K Schnellsuche, F1 Hilfe zu dieser Seite, F11 Vollbild, Esc schließt
Dialoge und Rundgänge, Pfeiltasten in Reitern und Listen. Darunter öffnet *Begriffe erklärt* das Glossar neben der
Seite.

**Meine Studien.** Arbeiten Sie an mehreren Studien, zeigt die Startseite (Klick auf *EEG Framework* oben links) sie
als Liste: wie viele Sitzungen abgeschlossen sind, was als Nächstes kommt und ob jemand auf Annahme wartet. Oben steht
die Studie, an der zuletzt etwas passiert ist. Aufgeführt sind Studien, die Sie angelegt haben oder in denen Sie eine
Studienrolle haben; haben Sie keine eigene, alle, die Sie sehen dürfen. Ein Klick zeigt darunter den Wegweiser der Studie.

**Wegweiser.** Die Startseite zeigt für eine Studie den Weg in fünf
Schritten: *Ablauf festlegen*, *Probanden zuordnen*, *Geräte festlegen*, *Sitzungen durchführen*, *Auswerten und
exportieren*. Der nächste Schritt steht groß oben, die anderen sind je eine Zeile und klappen mit einem Klick auf. Jeder Schritt trägt seinen Stand (*Erledigt*, *Als Nächstes*, *Offen*, *Optional*) mit den Zahlen
dazu (z. B. „Abgeschlossen: 9 von 12“), Knöpfen zu den passenden Seiten und *Im Handbuch nachlesen*. *Wegweiser einklappen* macht ihn klein, *Wegweiser ausklappen*
holt ihn zurück. Wahl und Zustand merkt sich die App. Zu sehen ist er für alle, die Studien öffnen dürfen. Er
zählt nur, was in der App steht: Ob Ihr Ablauf inhaltlich stimmt, prüfen Sie beim Proben.

**Hilfe zu dieser Seite.** **F1** oder **?** → *Hilfe zu dieser Seite* öffnet das Kapitel dieses Handbuchs zur
aktuellen Seite in einer **Leiste am rechten Rand**. Die Seite bleibt, wie sie ist, auch ein offener Dialog mit
Ihren Eingaben. Oben in der Leiste wechseln Sie das Kapitel; *Ganzes Handbuch öffnen* zeigt das Handbuch mit
Inhaltsverzeichnis und Suche in einem neuen Fenster. **F1** noch einmal oder das **Kreuz** schließt die Hilfe.
Während eines Rundgangs bleibt F1 ohne Wirkung.

**Sprache.** App, Handbuch und Rundgänge gibt es auf Deutsch und Englisch. Vor der Anmeldung gilt die Sprache, die
bei der Installation gewählt wurde. Jedes Konto merkt sich seine eigene Sprache; umstellen mit dem Sprachknopf
oben rechts (*Deutsch* / *English*). Das erste Konto übernimmt die Sprache, in der die Seite beim Anlegen gezeigt
wurde.

**Schnellsuche.** **Strg+K** (oder die Lupe oben rechts) öffnet ein Suchfeld: ein paar Buchstaben tippen, mit
↑ ↓ wählen, Enter öffnet. Gefunden werden alle Seiten, die Ihre Rolle öffnen darf, dazu Studien (öffnet die
Studie) und Probanden über ihre **Kennung** (öffnet die Probandenliste, gefiltert auf diese Kennung). Nach Namen
von Probanden sucht die Schnellsuche bewusst nicht.

**Speichern.** Es gibt drei Fälle, und jeder ist zu erkennen:

* **Sofort gespeichert** wird alles, was Sie Schritt für Schritt aufbauen: Termine, Seiten, Formulare und der Aufbau
  einer Studie. Oben steht *Alles gespeichert*.
* **Einstellungen, Rollen und Ihr Konto:** Nach der ersten Änderung erscheint unten eine Leiste *Nicht gespeichert* mit
  **Speichern** und **Verwerfen**.
* **Dialoge** speichern mit ihrem Knopf. Haben Sie schon etwas eingetragen und drücken Esc, klicken auf das **Kreuz**
  oder neben den Dialog, fragt die App nach.

Verlassen Sie eine Seite mit ungespeicherten Änderungen oder Antworten, fragt die App ebenfalls nach.

**Fehlermeldungen.** Schlägt etwas fehl, nennt die Meldung den Grund: *Der Server ist nicht erreichbar* (das
Fenster schließen und neu starten; am Tablet: Ist das Gerät im selben Netz?), *nicht rechtzeitig geantwortet*,
*nicht gefunden*, *zu groß* oder *Der Server meldet einen Fehler* (Einzelheiten in der Datei `backend.log` im
Ordner `logs` des Datenordners). Bleibt eine Seite wegen eines Programmfehlers stehen, erscheint ein Hinweis, und
der Fehler wird im Protokoll des Servers vermerkt (Zeilen mit „Browser error“).

**Rundgänge.** Beim ersten Anmelden bietet die App den **Lernpfad** an (und, wer verwalten darf, den Weg *Für die
Administration*). Ein Klick auf die Karte startet den ersten Rundgang. *Später* (auch Esc oder ein Klick neben den
Dialog) schließt die Begrüßung. Danach zeigt ein Hinweis auf das **?** oben rechts, und das Fragezeichen pulsiert,
bis Sie das Hilfe-Menü einmal geöffnet haben. Das Hilfe-Menü zeigt drei Dinge:

* *Hilfe zu dieser Seite*: das Kapitel des Handbuchs,
* *Diese Seite erklären*: ein kurzer Rundgang über die aktuelle Seite,
* *Als Nächstes*: der nächste Rundgang des Lernpfads mit dem Stand („3 von 15 erledigt“).

Darunter stehen die Wege zu den *Rundgängen*, den *Kurzen Anleitungen* und zum Handbuch.

Ein Rundgang besteht aus Schritten. Jeder Schritt hebt ein Element hervor und erklärt es. Schritte mit einem
pulsierenden Punkt warten auf Ihre Aktion (z. B. „Studie wählen“) und gehen danach von selbst weiter. War die
Aktion schon erledigt, als der Schritt kam (z. B. weil die Seite den einzigen Termin selbst gewählt hat), sagt der
Schritt *Das ist schon erledigt*; dann geht es mit *Weiter* weiter. *Schritt überspringen* geht ohne die Aktion
weiter, das **Kreuz** oder die Esc-Taste beendet den Rundgang. Der letzte Schritt bietet mit *Weiter mit …* den
nächsten Rundgang an.

Den ganzen Lernpfad zeigt **?** → *Rundgänge* (die Seite *Anleitungen*, Reiter *Rundgänge*): Erledigte Rundgänge
tragen einen Haken, der nächste ist markiert; *Fortschritt zurücksetzen* entfernt die Haken. Einen kurzen Rundgang
zum Erklären gibt es für jeden Bereich: Startseite, Sitzung durchführen, Sitzungen finden & Berichte, Probanden,
Auswertung, Analyse-Baukasten, Import & Export, Fragebogen für zu Hause, Studie aufbauen, Labor-Listen, Formulare &
Zusatzangaben, Kategorien, Stimuli & Playlisten, Marker, Präsentation & Marker, Geräte & Aufnahme,
Mein Konto & Darstellung und Administration.

**Der Lernpfad.** Diese 15 Rundgänge zum Mitmachen führen durch alles, was man im Labor selbst tun muss:
*Grundlagen*, *Fragebogen anlegen*, *Termin aufbauen* (ein Termin mit Seite und Fragebogen, von
oben nach unten), *Studie anlegen* (mit Gruppe und Ablauf), *Probanden aufnehmen*, *Erste eigene Sitzung*, *Bericht
öffnen*, *Auswertung*, *Daten exportieren*, *Stimulus anlegen*, *Playlist anlegen*, *Marker übernehmen*,
*Präsentation abspielen* (ohne EEG-Gerät), *Fragebogen für zu Hause erstellen* und *Eigene Analyse bauen*.
Zusammen etwa 40 Minuten, in Etappen. Jeder Schritt wartet, bis Sie den Dialog geöffnet oder gespeichert haben.

Sie legen dabei **echte Einträge** an. Die Rundgänge schlagen Namen vor, die mit „Lernpfad“ beginnen (Probanden:
„LP-001“). **?** → *Rundgänge* → *Lernpfad aufräumen* entfernt genau diese Einträge Ihres Kontos wieder (vorher
sagt die App, was sie entfernt); Einträge mit anderen Namen bleiben. Für die Administration gibt es dieselbe Art
Rundgang: *Rolle anlegen*, *Konto anlegen*, *Sicherheit einstellen*, *Sicherung erstellen*. Angeboten werden die
Rundgänge nur Konten, die die Einträge auch anlegen dürfen.

**Übungsstudie.** **?** → *Rundgänge* → *Übungsstudie anlegen* (oder automatisch der erste Rundgang zum Mitmachen)
legt eine kleine Studie nur für Ihr Konto an: „Übung – Studie (Ihr Name)“ mit einer Gruppe, einem Termin
(Begrüßung und kurzer Fragebogen mit Skala, Zahl, der Mehrfachauswahl „Koffein heute“ und Text), zwei
Übungsprobanden (`UEB-…`) und einer schon fertigen Sitzung. Andere Konten sehen sie nicht. *Übungsstudie löschen*
entfernt sie mit allem, was Sie darin gemacht haben.

## 1a. Kurze Anleitungen

**?** → *Kurze Anleitungen* öffnet die Seite *Anleitungen* mit drei Reitern: *Kurzanleitungen*, *Rundgänge* (der
Lernpfad mit der Übungsstudie) und *Tastenkürzel*. Die Kurzanleitungen sind je ein bis zwei Seiten lang: **Erste
Installation**, **Die erste Studie**, **Messen mit Unicorn und Uhr** (EEG mit dem Unicorn Recorder, Puls von der
Uhr, ohne LSL), **Eigene Analyse bauen**, **Add-ons mit KI erstellen**, **Add-ons für Aufnahmen** und **Zwei fertige
Experimente**.

* **Ansehen** zeigt die Anleitung in der App; *Zur Seite in der App* führt dorthin, wo sie gebraucht wird.
* **Herunterladen** speichert sie als eine Datei, die sich mit einem Doppelklick in jedem Browser öffnet, zum
  Weitergeben per E-Mail oder auf dem USB-Stick.
* **Drucken / als PDF speichern** druckt nur die Anleitung, ohne Menü. Für eine PDF-Datei im Druckfenster als Drucker
  *Als PDF speichern* wählen.

Die Anleitung **Erste Installation** liegt außerdem als Datei neben der Setup-Datei:
`EEG-Framework-Installation-Anleitung.html` (englisch: `…-Guide.html`).

**Aus diesem Labor.** Unter den mitgelieferten Anleitungen stehen die, die Ihr Labor selbst schreibt: wo die Hauben
liegen, wen man fragt, was im Messraum gilt. Lesen und herunterladen können sie alle, die mit der App arbeiten.

* **Wer schreiben darf:** Unter *Verwaltung → Konten & Rollen → Rollen* gibt es den Bereich **Anleitungen des Labors**. *Bearbeiten*
  schreibt und sieht Entwürfe, *Löschen* löscht. Die Vorlage *Studienleitung* bringt *Bearbeiten* mit,
  Administratoren dürfen alles.
* **Schreiben:** **Eigene Anleitung schreiben** zeigt links den Text und rechts sofort die Ansicht. Der Text ist
  einfacher Text mit wenigen Zeichen: zwei Rauten vor einer Überschrift, ein Bindestrich vor einem Listenpunkt,
  eine Zahl mit Punkt vor einem Schritt. Eine kleine Hilfe steht unter dem Feld, und eine neue Anleitung beginnt
  mit einer Gliederung zum Überschreiben.
* **Veröffentlichen:** Ohne den Haken *Für alle sichtbar* bleibt eine Anleitung ein Entwurf.
* Bitte keine Namen oder Daten von Probanden hineinschreiben.

## 2. Rollen im Überblick

| Rolle | typische Aufgaben | wichtigste Bereiche |
|---|---|---|
| **Administration** | Konten, Rollen, Einstellungen, Sicherung, Protokoll | alles |
| **Studienleitung** | Studien aufbauen, Formulare, Stimuli, Probanden | Studien, Formulare, Stimuli, Probanden, Auswertung |
| **Versuchsleitung** | Sitzungen durchführen, Probanden anlegen, Präsentation, Aufnahmen | Sitzungen, Präsentation |
| **Nur Auswertung** | Berichte lesen, exportieren, auswerten | Sitzungen (nur ansehen), Berichte, Export, Auswertung |
| **Probanden-Konto** | eigene Fragebögen ausfüllen, eigene Daten ansehen | *Meine Daten* |

Rechte gibt es je Bereich in vier Stufen (keine, ansehen, bearbeiten, löschen). Zusätzlich kann eine
**Studienrolle** Rechte nur für eine Studie (oder eine Gruppe) geben – z. B. „Versuchsleitung nur in Studie A“.

**Feiner einstellen.** Im Rollen-Editor stehen die Bereiche in zwei Tabellen: *Arbeit im Labor* und *Verwaltung*, eine
Zeile je Bereich. *Erklärungen anzeigen* sagt zu jedem Bereich, was dazugehört.

* Die Verwaltung ist in einzelne Bereiche geteilt: *Konten*, *Rollen*, *Einstellungen*, *Bereiche ein- und
  ausblenden*, *Sicherungen*, *Protokoll und Postausgang*, *Testzentrum*. So kann z. B. eine Person Sicherungen
  machen, ohne Konten zu verwalten.
* Eigene Bereiche haben auch *Analyse-Baukasten*, *Add-ons*, *Geräte & Aufnahme* und *Daten importieren*.
* *Add-ons mit Zugriff auf Aufnahmen* folgt dem *Analyse-Baukasten*, bis Sie ihm eine eigene Stufe geben. *Ansehen*
  wertet Aufnahmen mit einem Add-on aus, *Bearbeiten* fügt solche Add-ons hinzu.
* Unter *Studien* öffnet **Teile der Studie einzeln einstellen** eine Zeile je Teil einer Studie: Angaben, Termine der
  Studie, Gruppen, Ablauf je Gruppe, Probanden der Studie, Geräte der Studie und, hinter *Mehr*, Logo & Poster,
  Mediengalerie, Mitarbeitende, Studienrollen. Ohne eigene Stufe folgt ein Teil dem Bereich *Studien*. *Ansehen*
  zeigt ihn, *Bearbeiten* ändert ihn, *Löschen* entfernt Einträge darin. Das gilt genauso für die Studienrollen einer
  Studie.
* Bei *Sitzungen* und *Probanden* beschränkt **nur eigene** die Stufe auf Einträge, die die Person selbst angelegt
  hat.

Niemand vergibt mehr, als er selbst hat: Stufen über den eigenen Rechten sind im Editor gesperrt, und der Server
lehnt sie ab. Wer im Bereich *Rollen* Bearbeiten hat, darf Rollen anlegen, ändern und mit **Kopie anlegen**
kopieren – auch ohne Administrator zu sein. Unter *Verwaltung → Konten & Rollen* bekommt jede Rolle eines Kontos ein
Datum **Gültig bis** (leer = ohne Ende); danach gibt die Rolle keine Rechte mehr. Dasselbe gibt es für das Personal
einer Studie. Das Auge in der Zeile eines Kontos zeigt alle Rechte dieser Person zusammen: Rollen mit ihrem Ende,
die Stufe je Bereich und die Studienrollen.

**Anmeldung je Rolle.** Unter der Tabelle der Rechte steht bei jeder Rolle, auch beim Administrator:

* **Anmelden erlaubt:** *von überall*, *nur aus dem Labornetz* oder *nur am Rechner selbst*. Welche Netze zum Labor
  gehören, steht unter *Verwaltung → Einstellungen → Zugang im Labornetz*. Am Rechner selbst geht die Anmeldung immer,
  damit sich niemand aussperrt.
* **Zweiten Faktor verlangen:** Wer die Rolle hat, richtet beim nächsten Anmelden eine Authenticator-App ein
  ([Kapitel 8](#8-administration)).

## 3. Eine Studie aufbauen (Studienleitung)

**Begriffe.**

![Eine Studie, Reiter „Aufbau“: Jede Spalte ist eine Gruppe mit ihren Terminen von oben nach unten](bilder/de/studie.png)

* **Studie**: Ihr Vorhaben mit Zeitraum, Ort, Gruppen, Terminen, Probanden und Team.
* **Gruppe**: ein Studienarm, z. B. „Kontrolle“ und „Intervention“. Jede Gruppe durchläuft ihre Termine in einer
  eigenen Reihenfolge (Crossover möglich).
* **Termin**: die Folge von Seiten, die ein Proband an einem Stück durchläuft, z. B. „Vorgespräch“, „Messung A“.
* **Seite**: fasst Bausteine zusammen und legt fest, wer sie sieht: alle, nur der Proband oder nur das Studienteam.
* **Baustein**: ein Element einer Seite – Text, Fragebogen, Präsentation, Bild, Ton oder Video, Galerie, Dokument mit
  Lesebestätigung, Geräte-Setup, Upload einer Aufnahme, eigenes Add-on.

**Eine Studie in fünf Reitern.** *Vorbereiten → Studien* → **Neue Studie** fragt nach Name und Zeitraum und öffnet
danach den Aufbau. Eine vorhandene Studie öffnet ein Klick auf ihren Namen.

* **Übersicht** zeigt den Wegweiser dieser Studie: was erledigt ist und was als Nächstes kommt.
* **Aufbau**: Jede Spalte ist eine Gruppe, darin von oben nach unten ihre Termine.
    * Das Suchfeld unten in der Spalte fügt einen Termin hinzu. Gibt es ihn noch nicht, legt ein neuer Name ihn an.
    * Ein Klick auf den Termin öffnet seinen Aufbau, die Pfeile ändern die Reihenfolge.
    * *Gerät* wählt, womit an diesem Termin gemessen wird. Ein Klick auf das Gerät zeigt Kanäle und Einstellungen.
    * **Neue Gruppe** legt eine weitere Spalte an. Ohne eigene Gruppe gehören alle Probanden zu einer.
* **Probanden**: wer mitmacht, in welcher Gruppe und mit welchem Stand.
    * **Probanden hinzufügen** wählt vorhandene aus oder legt neue an, auch viele auf einmal: Aus der ersten Kennung
      (`S-041`) und der Anzahl (höchstens 200) werden `S-041`, `S-042` und so weiter.
    * Die Gruppe wählen Sie dabei fest, oder die App verteilt alle zufällig und gleichmäßig. **Randomisieren** verteilt
      Probanden, die schon in der Studie sind; vorgeschlagen sind alle ohne Gruppe.
    * In der Liste ändert das Feld *Gruppe* die Zuordnung sofort. Für mehrere Probanden zugleich setzen Sie die Haken.
* **Team**: Mitarbeitende mit Studienrollen, die nur in dieser Studie gelten.
* **Angaben & Medien**: Name, Zeitraum, Ort, Beschreibung, Logo, Poster und Mediengalerie.

![Probanden hinzufügen: zwanzig neue auf einmal, zufällig auf zwei Gruppen verteilt](bilder/de/probanden-hinzufuegen.png)

**Termin aufbauen.** Ein Klick auf einen Termin – im Aufbau der Studie oder unter *Vorbereiten → Termine* – öffnet ihn
auf einer eigenen Seite. Links stehen die Seiten in ihrer Reihenfolge mit ihren Bausteinen, rechts die gewählte Seite
so, wie sie in der Sitzung erscheint.

![Ein Termin mit seinen Seiten und der Ansicht der Probanden](bilder/de/termin-aufbauen.png)

* **Neue Seite** unten legt eine Seite an, das Suchfeld daneben fügt eine vorhandene ein.
* **Neuer Baustein** fragt, was gezeigt werden soll: Text, Fragebogen, Präsentation, Bild, Dokument … Bilder und
  Dokumente laden Sie im selben Dialog hoch. Den Namen schlägt die App vor.
* Ein Klick auf einen Baustein ändert ihn. Ein neuer Fragebogen ist zuerst leer: **Fragen hinzufügen** daneben öffnet
  ihn, *Zurück* führt wieder zum Termin. Später führt das Menü **⋯** zu seinen Fragen.
* Die Pfeile ändern die Reihenfolge. Das Menü **⋯** nimmt Seiten oder Bausteine heraus; in den Listen *Seiten* und
  *Bausteine* bleiben sie erhalten.

Jede Änderung ist sofort gespeichert. Gehört eine Seite auch zu anderen Terminen, steht das an der Seite:
Änderungen an ihren Bausteinen gelten dann auch dort.

**Vorschau.** Das Menü **⋯** in den Listen *Termine*, *Seiten* und *Bausteine* (und an jedem Termin im Aufbau) zeigt
den Inhalt so, wie ihn der Proband in der Sitzung sieht, bei Terminen Seite für Seite. Sie können
alles ausprobieren; gespeichert wird nichts. Geräte-Setup und Upload erscheinen als Platzhalter, ein Add-on lässt
sich mit **Ausprobieren** starten.

**Empfohlene Reihenfolge.**

1. Studie anlegen. Im Aufbau die Termine eintippen, bei Bedarf Gruppen anlegen.
2. Jeden Termin öffnen und Seiten und Bausteine anlegen. Fragebögen: [Kapitel 4](#4-formulare-und-zusatzangaben).
3. Geräte beim Termin dazuwählen, wenn gemessen wird.
4. Probanden hinzufügen und auf die Gruppen verteilen.
5. Mit der eigenen Übungsstudie oder einem Testprobanden einmal komplett durchspielen.

**Wichtig:** Beim Start einer Sitzung werden die Seiten des Termins **eingefroren**. Spätere Änderungen an Seiten,
Bausteinen oder Formularen ändern bereits gestartete Sitzungen nicht. Berichte zeigen deshalb immer, was der
Proband wirklich gesehen hat.

**Kopieren statt neu bauen.** In den Listen der Bausteine, Seiten und Termine legt *Kopie anlegen* (Menü **⋯**) eine
eigenständige Kopie an („Name (Kopie)“). Das Original bleibt, wie es ist. Bei einer Seite oder einem Termin
verweist die Kopie auf dieselben Bausteine bzw. Seiten.

In der Liste der Studien kopiert *Kopie anlegen* den **Aufbau** einer Studie unter einem neuen Namen:
Beschreibung, Ort und Zeitraum, Termine, Gruppen mit ihrem Ablauf, Geräte mit ihren Einstellungen, Studienrollen,
Galerie und die Formulare der Studie. **Nicht** kopiert werden Probanden, Sitzungen, Aufnahmen und wer in der
Studie mitarbeitet: Die neue Studie beginnt leer, z. B. für eine Folgestudie oder einen Pilotlauf. Dafür braucht
es das Recht *Studien: Bearbeiten*; die Kopie steht im Protokoll.

**Vorschau eines Textbausteins.** Beim Bearbeiten eines Textbausteins zeigt *Vorschau: so sieht der Text in der
Sitzung aus* unter dem Editor, wie der Text später für den Probanden aussieht.

**Stimuli und Playlisten.** Unter *Vorbereiten → Stimuli* liegen Bilder, Töne, Videos und Aufgaben mit Dauer
und optional einem eigenen Startcode.

* **Mehrere hinzufügen** nimmt viele Dateien auf einmal: Name und Art kommen aus der Datei, die Dauer gilt für alle
  Bilder, und auf Wunsch landet alles gleich in einer Playlist.
* Eine **Playlist** ordnet Stimuli, auch gemischt. Beim Anlegen eines einzelnen Bildes oder Tons macht
  **Beispielbild verwenden** bzw. **Beispielton verwenden** eine einfache Datei zum Ausprobieren.

**Marker.** Unter *Vorbereiten → Marker* fasst eine **Marker-Gruppe** alles zusammen, was eine Präsentation sendet.
**Neuer Marker** im Dialog der Gruppe legt einen einzelnen Zeitpunkt oder einen Abschnitt mit Start und Ende an. Den
nächsten freien Wert schlägt die App vor. Tasten für Marker von Hand tragen Sie an der Zeile ein.

**Präsentation in einem Termin.** Der Baustein *Präsentation* verbindet einen Termin mit Playlist und Marker-Gruppe. In
der Sitzung öffnet die Versuchsleitung damit die Präsentation, und Sitzung, Playlist und Marker sind schon gewählt.
Zurück in der Sitzung steht dort, ob alles gezeigt wurde.

**Add-ons.** Eigene Aufgaben (z. B. Reaktionszeit) als eine HTML-Datei. Die App liefert eine Vorlage, mit der eine
KI das Add-on schreiben kann; vor dem Einsatz im Testfenster prüfen. Details: [`addons.md`](addons.md).

## 3b. Fertige Inhalte: Fragebögen, Texte, Marker, Aufgaben und Experimente

Die App bringt fertige Teile für den Anfang mit. Sie stehen dort, wo Sie sie brauchen:

| wo | Knopf | was es gibt |
|---|---|---|
| *Vorbereiten → Fragebögen* | **Aus Vorlage …** | die sieben fertigen Fragebögen |
| *Vorbereiten → Termine → Bausteine* | **Aus Vorlage …** | Begrüßung, Instruktion, Verabschiedung, Einverständnis (Muster), die acht fertigen Aufgaben |
| *Vorbereiten → Marker* | **Aus Vorlage …** | Standard-Marker, Marker mit Störungen |
| *Vorbereiten → Termine* oder Studie → Reiter *Aufbau* | **Aus Vorlage …** | die zwei fertigen Experimente (je ein ganzer Termin) |

Haken setzen, dann **Hinzufügen** (bei den Experimenten: **Übernehmen**). Danach sind es gewöhnliche Einträge, die
Sie ändern, umbenennen oder löschen. Nichts wird doppelt angelegt: Was schon da ist, trägt *schon da*; ein zweites
Hinzufügen ändert nichts an dem, was Sie aus einer Vorlage gemacht haben. Den Knopf sieht, wer auf der Seite etwas anlegen darf.

| Vorlage | was entsteht |
|---|---|
| Soziodemografie | Formular: Alter, Geschlecht, Händigkeit, Bildungsabschluss, Muttersprache, Sehhilfe |
| Tagesform vor der Messung | Formular: Schlaf, Müdigkeit (Skala), Koffein heute (Mehrfachauswahl), letzte Mahlzeit, Medikamente |
| Befinden nach der Messung | Formular: Anstrengung und Konzentration (Skalen), Unwohlsein, Kommentar |
| EEG-Protokoll für die Versuchsleitung | Formular: Kappengröße, Signalqualität vor dem Start, Raumtemperatur, Störungen |
| EEG-Vorbedingungen | Formular: neurologische Erkrankung, regelmäßige Medikamente, Schreibhand, Sehhilfe, Haare ohne Haarprodukte, Metall am Kopf, Alkohol, Nikotin |
| Schlaf letzte Nacht | Formular: Schlafdauer (letzte Nacht und üblich), Einschlafdauer, wie oft aufgewacht, Schlafqualität und Erholung (Skalen) |
| Befinden jetzt (kurz) | Formular: entspannt, wohl, müde – drei Skalen von 1 bis 10, in der Sitzung als eine kleine Tabelle; für vor und nach einer Messung |
| Einverständniserklärung (Muster) | Text-Baustein mit Platzhaltern und ein Fragebogen-Baustein mit der Pflichtfrage „Ich bin mit der Teilnahme einverstanden“ |
| Begrüßung, Instruktion, Verabschiedung | drei Text-Bausteine |
| Standard-Marker | Marker-Gruppe: Stimulus, Übergang und Pause (Start/Ende, Werte 1–6) mit fertigen Rollen für die Präsentation, Taste M für eine Markierung von Hand (9) |
| Marker mit Störungen | Marker-Gruppe: die Standard-Marker und dazu Tasten für Störungen – B Bewegung, G Geräusch, V Visuelles, S Sonstiges, E Ende der Störung (Werte 91–94 und 99). Der Analyse-Baukasten kann diese Zeiten auslassen (Abschnitt 7a) |

Die Namen beginnen mit „Vorlage – …“ und kommen in der Sprache Ihres Kontos. Den Mustertext der Einverständnis
ersetzen Sie durch den Text Ihrer Ethikkommission. Die Fragen sind allgemein gehalten und für dieses Projekt
geschrieben. Veröffentlichte Fragebögen mit Lizenz tragen Sie selbst ein. Es braucht das Recht *Studien:
Bearbeiten* (Texte, Einverständnis), für Formulare *Fragen & Formulare: Bearbeiten*, für die Marker *Marker:
Bearbeiten*. Eine
ganze Beispielstudie mit Bildern, Probanden und Sitzungen legt *Verwaltung → Testzentrum → Hilfe und Übung* an
(nur auf einem Übungsrechner).
Die Tasten für Störungen wirken in der Präsentation der Stimuli, nicht während eine Add-on-Aufgabe läuft.

**Fertige Aufgaben.** Unter *Bausteine → Aus Vorlage …* stehen acht Aufgaben, die die App mitbringt. **Hinzufügen** legt
einen Baustein vom Typ Add-on an („Vorlage – …“), den Sie wie jeden Baustein in eine Seite einbauen. Jede Aufgabe
sendet ihre Marker selbst und speichert ihre Ergebnisse als Antworten, dazu jeden Durchgang einzeln als Liste
(„Einzelwerte“), die der Analyse-Baukasten mit *Umformen → Liste aufklappen* zu Zeilen macht.

| Aufgabe | was sie tut | Marker |
|---|---|---|
| Ruhe-EEG (Augen auf / Augen zu) | Fixationskreuz, Abschnitte mit offenen und geschlossenen Augen im Wechsel, ein Ton am Wechsel | 21, 22, 29 |
| Atemführung | ein Kreis wächst und schrumpft im Atemtakt, z. B. 6 Atemzüge pro Minute | 71, 72, 73, 79 |
| Oddball (Töne) | häufige und seltene Töne; beim seltenen die Leertaste drücken oder still mitzählen | 31, 32, 33 |
| Go/No-Go | beim grünen Kreis drücken, beim orangen Quadrat nicht – Treffer, Fehlreaktionen, Reaktionszeit | 41, 42, 43 |
| Stroop (Farbe und Wort) | Farbwörter in passender oder unpassender Schriftfarbe; Ergebnis ist der Unterschied der Reaktionszeiten | 51–54 |
| n-back (Buchstaben) | drücken, wenn der Buchstabe derselbe ist wie n Schritte zuvor (n = 1 bis 3) | 61, 62, 63 |
| Reize bewerten und ordnen | zugeordnete Bilder und Töne nacheinander, nach jedem eine Bewertung (und bis zu drei weitere Fragen), am Ende eine Rangliste zum Ziehen | 80–84, 89 |
| Paarvergleich | jeder Reiz gegen jeden: Welcher gefällt besser? Ergibt eine Rangliste und zeigt, wie widerspruchsfrei jemand urteilt | 85, 86 |

* Dauer, Anzahl und Texte ändern Sie im Baustein. **Testlauf** probiert die Aufgabe
  aus, ohne etwas zu speichern. Was die Person sieht, folgt der Sprache der App; die Einstellungen im Baustein sind
  deutsch beschriftet.
* „Reize bewerten und ordnen“ und „Paarvergleich“ brauchen Bilder oder Töne aus der Mediathek (*Bilder und Töne für
  das Add-on*). Die Reihenfolge der Reize ist zufällig, wie zugeordnet oder **reihum**: Jede Sitzung beginnt einen
  Reiz später. Das gleicht die Position der Reize aus, ist aber kein vollständig ausbalancierter Plan.
* Die Marker entstehen im Browser in dem Moment, in dem ein Reiz erscheint oder ein Ton startet. Für den Überblick
  über Abschnitte reicht das; für ereigniskorrelierte Potenziale auf die Millisekunde genau braucht es einen
  Laboraufbau, der die Verzögerung von Bildschirm und Tonausgabe misst.
* Es braucht das Recht *Studien: Bearbeiten*.

**Fertige Experimente.** Unter *Vorbereiten → Termine* bietet **Aus Vorlage …** zwei ganze
Experimente: **Alpha bei geschlossenen Augen** und **Reize vergleichen**. **Übernehmen** legt einen Termin
„Vorlage – Experiment: …“ an (wenn es ihn noch nicht gibt); in eine Studie nehmen Sie ihn wie jeden Termin auf
(Studie → Reiter *Aufbau*). Der Termin hat Begrüßung,
kurze Frage nach dem Befinden, Geräte-Setup, die Aufgabe und die Seite für die Aufnahme (nur für die
Versuchsleitung); bei „Reize vergleichen“ zusätzlich das Befinden danach. Die Aufgabe und das Formular entstehen
dabei mit, wenn sie noch fehlen. Gruppen, Geräte und Probanden legen Sie in der Studie fest. Zur Auswertung
hat der Analyse-Baukasten die gleichnamige Vorlage, zum Üben mit erfundenen Daten die Übungs-Vorlagen unter *Neue Analyse*. Es
braucht die Rechte *Studien: Bearbeiten* und *Fragen & Formulare: Bearbeiten*. Schritt für Schritt: die kurze
Anleitung **Zwei fertige Experimente**.

## 3c. Labor-Listen und Kategorien

**Labor-Listen** (*Verwaltung → Labor-Listen*) gelten für alle Studien. Ein Eintrag wird einmal angelegt und danach nur
noch ausgewählt. Über jeder Liste steht ein Satz, wofür sie da ist.

| Seite | Wofür | Wo es benutzt wird |
|---|---|---|
| Standorte | Räume oder Labore, in denen gemessen wird | Angaben einer Studie, Sitzungen, Berichte |
| Gerätemodelle | Geräte mit ihren EEG-Kanälen in der Reihenfolge des Geräts und Standard-Einstellungen | Aufbau einer Studie, Baustein *Geräte-Setup* |
| Hersteller | Hersteller der Gerätemodelle | Gerätemodelle |
| EEG-Kanäle | Elektrodenpositionen, z. B. Fz, Cz, Pz (10-20-System) | Gerätemodelle |
| Frequenzbänder | die Bänder Ihres Labors | Der Schalter *Bandleistung mit den Frequenzbändern des Labors rechnen* über der Liste entscheidet: aus = Delta 1–4, Theta 4–8, Alpha 8–13, Beta 13–30 und Gamma 30–45 Hz; an = Bericht, Studienauswertung und Analyse-Baukasten rechnen mit dieser Liste (bis zu 12 Bänder; sie dürfen sich überlappen). *Relativ* heißt dann: Anteil an der Leistung zwischen der niedrigsten und der höchsten Bandgrenze |
| Biosignal-Arten | z. B. Herzfrequenz mit Einheit; die Einheit wird mit jeder Aufnahme gespeichert. Die mitgelieferten Arten zeigt die App in der Sprache des Kontos, solange ihr Name unverändert ist | Biosignal-Aufnahmen, z. B. von der Smartwatch |
| Kategorien | Etiketten zum Ordnen, siehe unten | jeder Eintrag mit dem Feld *Kategorie* |

**Probanden** haben eine eigene Seite (*Durchführen → Probanden*) und ein eigenes Recht, weil sie personenbezogen sind.
Ein Klick auf die Kennung öffnet alles zu einem Probanden: *Angaben* (Name und Geburtsdatum freiwillig), *Zusatzinfos*
und *Konto*. Eine Kennung genügt.

Orte, Hersteller, Frequenzbänder, Kanäle und Probanden können eigene Zusatzformulare bekommen,
z. B. „Raumtemperatur“ für einen Ort (Abschnitt 4).

**Kategorien** (*Verwaltung → Labor-Listen → Kategorien*) sind Etiketten zum Ordnen, z. B. Studien nach „Pilot“ und
„Hauptstudie“. Oben auf der Seite wählen Sie unter *Kategorien für*, was geordnet wird. Jede Art von Eintrag hat ihre
eigene Liste. Über jeder Liste steht, was sie ordnet und wo die
Kategorie gewählt wird, mit einem Link dorthin; die Spalte *Verwendet* zählt die Einträge mit dieser Kategorie.

* Gewählt wird eine Kategorie im Eintrag selbst (Feld *Kategorie*); jede Liste lässt sich danach filtern und sortieren.
* **Formular-Kategorien** sind mehr als Ordnung: Mit ihnen legen die *Zusatzformulare* fest, welche Einträge welche
  Formulare bekommen und welche davon Pflicht sind.
* **Sonstige Aufnahme:** Wer in einer Sitzung eine sonstige Aufnahme hochlädt (Baustein *Upload einer Aufnahme*),
  muss eine dieser Kategorien wählen. Legen Sie passende an, z. B. „Video“.
* Der Haken *Kategorien sind Pflicht* über der Liste verlangt für jeden neuen Eintrag eine Kategorie.
* Vor dem Löschen zeigt die App, welche Einträge die Kategorie tragen.

Die Rundgänge *Labor-Listen* und *Kategorien* im Hilfe-Menü (**?**) zeigen beides an den echten Seiten, ebenso
*Probanden*, *Stimuli & Playlisten* und *Marker*.

## 4. Formulare und Zusatzangaben

Ein Formular hat zwei Verwendungen: als **Fragebogen in der Sitzung** (Baustein „Fragebogen“) oder als
**Zusatzangaben (Metadaten)** zu einem Eintrag, etwa die Händigkeit eines Probanden (siehe *Zusatzformulare an
Tabellen* weiter unten).

**Ein Formular bauen.** *Vorbereiten → Fragebögen* → **Neues Formular**, Namen eingeben, fertig: Das Formular öffnet sich
auf einer eigenen Seite. Links stehen die Fragen, rechts sofort die Ansicht der Probanden.

![Ein Formular mit seinen Fragen und der Ansicht der Probanden](bilder/de/fragebogen-bauen.png)

* **Neue Frage** fragt zuerst nach dem Typ und dann nur nach dem, was dieser Typ braucht. Das Suchfeld daneben nimmt
  eine vorhandene Frage auf; so bleiben Antworten über Formulare hinweg vergleichbar.
* **Pflicht** steht an jeder Frage. Pflichtfragen müssen beantwortet sein, bevor es weitergeht.
* Die Pfeile ändern die Reihenfolge. Das Menü **⋯** bearbeitet eine Frage, kopiert sie als neue oder nimmt sie heraus.
* Gehört eine Frage zu mehreren Formularen, steht das daran: Eine Änderung gilt dann überall.

Gespeichert wird sofort. In einem Termin erscheint das Formular über den Baustein *Fragebogen*. Der Reiter *Fragen* zeigt
alle Fragen aller Formulare.

**Die Typen der Fragen:**

| Typ | Eingabe in der Sitzung | gespeichert als | Grenzen |
|---|---|---|---|
| Text | Textfeld | Text | max. Länge |
| Ganzzahl / Zahl | Zahlenfeld | Zahl | min / max |
| Ja/Nein | zwei Knöpfe *Ja* und *Nein*; ohne Klick bleibt die Frage unbeantwortet | true / false, sonst leer | – |
| Skala (Likert) | Punkte, z. B. 1–5, mit Beschriftung der Enden; ab 12 Punkten (z. B. 0–100) ein Schieberegler | Zahl | Bereich (max. 101 Punkte) |
| Einfachauswahl | eine Option | die Option | – |
| **Mehrfachauswahl** | beliebig viele Optionen | Liste der Optionen | mindestens / höchstens angekreuzt |
| Rangfolge | Optionen nach oben/unten schieben oder *Die Reihenfolge stimmt so* | Liste in Rangfolge, sonst leer | – |
| **Datum** | Datumsfeld | `JJJJ-MM-TT` | – |
| **Datum und Uhrzeit** | Datum + Uhrzeit | `JJJJ-MM-TTTHH:MM` | – |
| JSON | Textfeld | JSON (z. B. Ergebnisse eines Add-ons) | – |

**Schieberegler.** Eine Skala mit 12 oder mehr Punkten, z. B. 0–100, erscheint als Schieberegler, in der
Sitzung und im Fragebogen für zu Hause. Der Regler gilt erst als beantwortet, wenn ihn jemand bewegt oder
angeklickt hat; so entsteht keine Antwort „aus Versehen“ in der Mitte. Mehrere Skalen mit denselben Punkten und
Beschriftungen hintereinander zeigt die Sitzung als eine Tabelle (Matrix); Schieberegler bleiben einzeln.

**Antworten, die allein stehen.** Bei einer Mehrfachauswahl kreuzen Sie im Dialog der Frage an, welche
Antworten keine anderen neben sich dulden, typisch „Nichts davon“ oder „Keine Angabe“. Wer in der Sitzung oder im
Fragebogen für zu Hause eine davon ankreuzt, wählt damit alle anderen ab; wer danach eine andere ankreuzt, wählt sie
wieder ab. Der Server nimmt keine Antwort an, die beides mischt (auch nicht beim Import). Solche Antworten stehen
durch eine dünne Linie abgesetzt. Ein Beispiel ist die Koffein-Frage der Übungsstudie und der Vorlage „Tagesform“.

**Skalen als Tabelle.** Mehrere Skalen mit gleichem Bereich hintereinander zeigt die Sitzung als eine Tabelle (Matrix).

**Ein Formular als Datei.** *Als Datei speichern* (Menü **⋯** in der Zeile eines Formulars) speichert es mit
allen Fragen und ihren Einstellungen als `<Name>.eeg-form.json`, ohne Antworten und ohne Personen. In einer anderen
Installation öffnet *Formular aus Datei …* die Datei und zeigt erst, was passiert: **neu**, **schon da – wird
mitbenutzt** (gleicher Name, gleiche Einstellungen) oder **neu, anderer Name** (gleicher Name, andere Einstellungen;
dann „Name (2)“). Erst *Importieren* legt etwas an; Vorhandenes wird nie verändert. Speichern darf, wer Formulare
lesen darf, übernehmen, wer sie bearbeiten darf. Die Kategorie jeder Frage reist mit; neue Fragen landen in
der Kategorie gleichen Namens, ohne Angabe in „Aus Datei“. Ebenso reist die Kategorie des Formulars mit.

**Ein Formular kopieren.** *Kopieren* im selben Menü legt „Name (2)“ mit denselben
Fragen, derselben Reihenfolge, denselben Pflichtfeldern und derselben Kategorie an, z. B. für eine Variante eines
Fragebogens. Die Fragen werden geteilt, nicht verdoppelt.

**Zusatzformulare an Tabellen (Metadaten).** Formulare lassen sich auch an Einträge anderer Tabellen hängen, z. B. an
Stimuli („Valenz“, „Erregung“), Orte, Studien, Playlists, Marker-Gruppen, Hersteller, Kanäle, Sitzungen und
**Probanden** (z. B. Händigkeit, Sehhilfe). Welche Tabelle welche Formular-**Kategorie** bekommt, legen Sie unter
*Vorbereiten → Fragebögen → Zusatzformulare* fest. Dort kann eine Kategorie auch **Pflicht** sein: Einträge ohne ein
solches Formular zeigen in ihrer Tabelle ein Warndreieck, und *Nur unvollständige* filtert genau diese Einträge. Bei
Sitzungen erscheint in der Liste der Hinweis „Pflichtformular“ und der Datenfilter *Pflichtformular fehlt*.

In jeder Tabelle mit Zusatzformularen:

* Im Menü **⋯** der Zeile: Formulare ansehen, hinzufügen und bearbeiten. Ein Warndreieck heißt: Ein Pflichtformular fehlt.
* **Filter**: Einträge nach Antworten suchen (Text enthält, Zahl größer/kleiner, Datum vor/nach, Option
  angekreuzt), mehrere Regeln mit UND/ODER.
* **CSV**: alle Zusatzformulare der Tabelle als Datei – eine Zeile je Eintrag, eine Spalte je Frage
  (Mehrfachauswahl und Rangfolge: eine Spalte je Option). Dieselbe Datei kann geändert und über *Daten importieren →
  Formulare einer Tabelle* wieder eingelesen werden.

Formulare von Probanden sind nur mit dem Recht *Probanden* lesbar; die Person selbst sieht sie unter *Meine Daten*.

## 5. Eine Sitzung durchführen (Versuchsleitung)

**Zwei Wege aufzunehmen.**

![Die Seite Sitzungen: oben eine neue Sitzung starten, darunter alle Sitzungen mit ihrem Stand](bilder/de/sitzung-starten.png)

* *Einfach:* Der Unicorn Recorder nimmt das EEG auf, die Präsentation schickt jeden Marker direkt dorthin, und die
  Datei wird danach in der Sitzung hochgeladen. Den Puls einer Uhr oder ein anderes Signal speichert die App in der
  Sitzung. Dafür braucht es weder LSL noch LabRecorder.
* *Alles in einer Datei:* Mit LSL und LabRecorder landen EEG, Marker und weitere Geräte in einer XDF-Datei mit
  gemeinsamer Zeitbasis (*Geräte & Aufnahme*). Das ist nötig, wenn zwei Geräte auf Millisekunden zusammenpassen
  müssen.

Beides geht auch zugleich und ebenso ohne EEG, zum Beispiel nur Puls und Marker. Ausgewählt wird es in der
Präsentation im Fenster **Aufnahme** rechts:

* **EEG mit dem Unicorn Recorder:** Das Fenster zeigt, wohin die Marker gehen (Standard: dieser Rechner, Port 1000).
  *Testmarker senden* schickt einen Marker zur Probe; er muss im Unicorn Recorder zu sehen sein. Läuft der Unicorn
  Recorder auf einem anderen Rechner oder mit einem anderen Port, hilft *Ziel ändern*.
* **Puls der Uhr in die Sitzung:** Die Aufzeichnung startet und stoppt mit der Präsentation. Dafür muss eine Sitzung
  gewählt sein. Sendet die Uhr noch nicht, weist die Vorprüfung darauf hin.
* **Alle Geräte in eine Datei (LSL):** LabRecorder startet und stoppt mit der Präsentation.

Ist nichts angehakt, stehen die Marker nur im Protokoll der Sitzung. Dort stehen sie immer.

Wer LSL nie braucht, blendet *EEG & Biosignale* unter *Verwaltung → Einstellungen → Bereiche ein- und ausblenden* aus; die
Präsentation bietet dann keine LSL-Aufnahme mehr an.

**Der Ablauf.**

1. **Starten** (*Durchführen → Sitzungen*, oben): Studie (gibt es nur eine, ist sie schon gewählt) und
   Proband wählen; einen neuen Probanden legt **Neu** daneben an. Der nächste offene Termin ist schon eingetragen,
   Sie können ihn ändern. *Wer füllt aus?* legt fest, wo: *An diesem Computer*, *An diesem Computer, gesperrt*
   (Probandenmodus), *Mit dem Handy* (im Labornetz) oder *Im eigenen Konto*. Ort und *Seiten zeigen für* (alle, nur
   Proband, nur Versuchsleitung) stehen eingeklappt unter *Weitere Angaben*. Noch schneller geht es über die Liste
   darunter: Unter *Als Nächstes* steht, wer mit welchem Termin dran ist, mit einem Knopf *Starten*.
2. **Die Sitzung** führt Seite für Seite durch und zeigt nichts anderes: kein Menü, oben ein Balken für den
   Fortschritt. Was nur die Versuchsleitung braucht, steht oben rechts unter *Versuchsleitung*: Proband und Gruppe,
   *Stimulus-Präsentation*, *Geräte & Aufnahme* und *Unterbrechen*. Antworten werden bei jedem Seitenwechsel
   gespeichert; eine unterbrochene Sitzung steht unter *Sitzungen* ganz oben bei *Angefangen*, **Fortsetzen** öffnet
   sie an derselben Stelle. Ungültige Eingaben und fehlende Pflichtfragen zeigt die App sofort. Wer die Seite mit noch nicht gespeicherten Antworten schließt oder
   neu lädt, wird vorher gefragt. Lässt sich eine Sitzung nicht laden (gelöscht, Server nicht erreichbar), sagt
   die App das und bietet *Erneut versuchen* an.
3. **Präsentation**: Hat der Termin einen Baustein *Präsentation*, öffnet **Präsentation öffnen** sie mit Sitzung,
   Playlist und Markern, und *Zurück zur Sitzung* führt an dieselbe Stelle. Sonst: *Durchführen → Präsentation*,
   oben Sitzung, Playlist und Marker-Gruppe wählen, dann **Start**. Einzelheiten: *Die Präsentation* weiter unten.
4. **LSL-Aufnahme** (optional): LabRecorder schreibt EEG, Marker und Smartwatch in eine XDF-Datei. Die App startet
   und stoppt die Aufnahme und ordnet die Datei der Sitzung zu. Einzelheiten: *Geräte & Aufnahme* weiter unten.
5. **Geräte-Setup** in der Sitzung: Kanalqualität und geänderte Einstellungen dokumentieren.
6. **Notizen** zur Sitzung (Vorkommnisse, Abweichungen) unter *Sitzungen* (Stift) oder im Bericht.

**Die Präsentation.** In der Mitte steht die Bühne. Dort laufen die Stimuli. Darunter liegt die Playlist als
Filmstreifen: Unter jedem Bild stehen Dauer und Marker-Code, ein roter Strich zeigt, wo der Durchlauf gerade ist.
Ganz unten sind **Start** und **Stopp**, die Zeit und ein Satz, was gerade läuft und was danach kommt.

![Präsentation: Bühne, Filmstreifen und Fenster](bilder/de/praesentation.png)

* **Drei Angaben oben.** Sitzung, Playlist und Marker-Gruppe. Die Felder suchen beim Tippen auch nach Studie,
  Proband und Kategorie. Ohne Sitzung ist es ein Testlauf. Nach dem ersten Durchlauf merkt sich die App, welche
  Marker-Gruppe und welche Marker zu einer Playlist gehören, und trägt sie beim nächsten Mal ein. Plant der Termin eine
  andere Playlist, warnt die Vorprüfung.
* **Vorprüfung.** Auf der Bühne steht, was noch fehlt. Ein Klick auf eine Zeile führt direkt dorthin. Grau mit
  leerem Kreis = noch zu wählen, rot = ein echtes Problem (z. B. Engine nicht verbunden). Was in Ordnung ist, steht
  eingeklappt darunter.
* **Fenster rechts.** *Aufnahme*, *Signale*, *Marker*, *Optionen*, *Ablauf* und *Protokoll* öffnen und schließen Sie
  einzeln. **Alles öffnen** zeigt alles auf einmal, **Alles zu** räumt wieder auf. Der Browser merkt sich, was offen
  war.
* **Optionen.** Hier stehen Übergangs-Marker, das schwarze Bild zwischen den Stimuli, das Quadrat für die Fotodiode
  und die Pause.
* **Probandenfenster.** Der Knopf auf der Bühne öffnet ein zweites Fenster nur für den Probanden. Ziehen Sie es auf
  den zweiten Bildschirm und klicken Sie einmal hinein, dann füllt es den Bildschirm. Der Proband sieht nur die
  Stimuli, ohne Knöpfe und ohne Mauszeiger. Sie behalten die Steuerung und eine kleine Ansicht. Vor dem Start steht
  dort „Gleich geht es los.“
    * Schließt jemand das Fenster mitten im Durchlauf, laufen die Stimuli in Ihrem Fenster weiter. Ein Film macht an
      derselben Stelle weiter. Das Protokoll vermerkt es.
    * Ist das Fenster verdeckt, warnt die App. Der Durchlauf geht weiter, aber der Proband sieht nichts.
    * *Nächster Stimulus* drückt die Versuchsleitung. Soll der Proband selbst weiterklicken, nehmen Sie *Vollbild* ohne
      Probandenfenster.
    * Mit Probandenfenster kommt ein Marker einige Millisekunden später und etwas unruhiger als ohne. Kommt es auf
      jede Millisekunde an, nehmen Sie *Vollbild* oder messen Sie mit der Fotodiode nach.
* **Töne.** Bei einem Ton zeigt die Bühne nur ein Notensymbol. Den Namen der Datei sehen nur Sie, in der Leiste unten.
* **Protokoll.** Jeder Marker steht dort mit Bestätigung. Lässt sich ein Bild nicht anzeigen, steht auch das dort.

**Geräte & Aufnahme.** Hier verbinden Sie Uhr und EEG, sehen ihre Signale live und nehmen ohne Stimuli auf. Die Seite
ist so aufgebaut wie die Präsentation: Die Bühne zeigt das gewählte Signal groß, darunter liegt jedes Signal als
Kachel, ganz unten ist ein einziger Knopf: *Aufnahme starten*.

![Geräte & Aufnahme: der Puls der letzten Minuten](bilder/de/puls-live.png)

* **Puls.** Links steht der aktuelle Wert groß, darunter Mittel, tiefster und höchster Wert. Rechts läuft der Verlauf
  bis zu zwei Minuten. Kommt zehn Sekunden nichts an, steht dort *kein Signal*, und die Linie bekommt eine Lücke.
* **Aufnahme.** Haken Sie rechts an, was aufgenommen wird: *Puls in die Sitzung*, *Alle Geräte in eine Datei (LSL)*
  oder beides. Für den Puls muss oben eine Sitzung gewählt sein. Unter *Gerät, Quelle und Notizen* ergänzen Sie
  Einzelheiten.
* **Geräte.** Hier starten Sie die Verbindung: Uhr oder Brustgurt über Bluetooth, eine Uhr-App über das WLAN, Unicorn
  über LSL oder ein Testsignal ohne Gerät. *Sichtbare Streams* nennt, was LabRecorder aufnehmen würde.
* **Qualität.** Sobald ein EEG sendet, steht hier für jede Elektrode, ob das Signal gut ist.
* **Dateien.** Hier liegen die Aufnahmen der Sitzung. XDF-Dateien aus dem Aufnahme-Ordner übernehmen Sie mit
  *Importieren* in die gewählte Sitzung.
* **Technik.** Netzwerk, Ordner, Name des Marker-Streams und Versionen.

Einzelheiten zu LabRecorder und zum Netzwerk:

* **LabRecorder:** Läuft er nicht, startet ihn der Knopf **LabRecorder starten**, mit eingeschalteter
  Fernsteuerung. Die App sucht LabRecorder im Programm (das Setup bringt ihn mit) und an den üblichen Orten. Einen
  anderen Ort tragen Sie unter *Technik* ein.
* **Mit der Präsentation** startet und stoppt LabRecorder, sobald dort *Alle Geräte in eine Datei (LSL)* angehakt
  ist. Soll die Aufnahme schon vorher laufen, starten Sie sie unter *Geräte & Aufnahme*. Die Präsentation übernimmt
  sie dann und beendet sie am Schluss.
* **Mehrere Rechner:** Im Modus *Lokal* nimmt LabRecorder nur die Streams dieses Rechners auf. Im Modus *Labor*
  kommen auch Streams anderer Rechner in die Datei; die Prüfung nennt sie vor dem Start.
* **Speicherplatz:** Die Prüfung zeigt den freien Speicherplatz des Aufnahme-Ordners. Unter 1 GB kommt eine
  Warnung mit den ungefähren Stunden EEG, die noch passen. Unter 100 MB startet die Aufnahme nicht, weil eine volle
  Festplatte sie mitten in der Sitzung abbrechen würde.
* **Andere Signale:** Schickt eine Uhr, ein Handy oder ein kleines Programm ein anderes Signal (z. B. Hautleitwert),
  bekommt es eine eigene Kachel. Name und Einheit kommen aus *Verwaltung → Labor-Listen →
  Biosignal-Arten* (gleiches Kürzel).
  Sendet das Gerät über das WLAN, muss das Programm über **EEG Framework im Labornetz (für Tablets)** gestartet
  sein; beim normalen Start ist es im Netz nicht erreichbar.

**Fragebogen zu Hause.** Soll der Proband einen Fragebogen schon vor dem Termin ausfüllen, geht das ohne Konto
per E-Mail: [Kapitel 5a](#5a-fragebogen-fur-zu-hause).

**Probandenmodus.** Das Fenster zeigt nur diese Sitzung; Verlassen nur mit PIN oder Passwort.

## 5a. Fragebogen für zu Hause

Probanden können den Fragebogen eines Termins **zu Hause** ausfüllen – ohne Konto, ohne Installation, ohne
Internet. Das EEG Framework bleibt dabei auf Ihrem Rechner; verschickt wird nur eine Datei per E-Mail. Alles dazu
steht auf einer Seite: *Durchführen → Fragebogen für zu Hause*.

![Fragebogen für zu Hause: Datei erstellen, verschicken, Antwort einlesen](bilder/de/fragebogen-zu-hause.png)

**So läuft es ab**

1. **Datei erstellen.** Studie und Termin wählen. Die Liste zeigt alle Probanden der Studie mit ihrem Stand
   (*noch keine Datei*, *Datei erstellt, Antwort fehlt*, *Antwort eingelesen*, *im Labor begonnen*). Probanden
   anhaken und **Datei erstellen** – bei einem Probanden entsteht `Fragebogen_<Kennung>_Termin<Nr>.html`, bei
   mehreren eine ZIP-Datei mit einer Datei je Proband. Freiwillig: **Antwort an (E-Mail-Adresse)** (steht
   dann am Ende des Fragebogens) und **Hinweis für die Probanden** für die erste Seite, z. B. „Bitte bis Freitag ausfüllen“.
   Die Sitzung wird dabei angelegt, falls es sie noch nicht gibt.
2. **Per E-Mail schicken.** Die Datei mit Ihrem eigenen Mailprogramm als Anhang an den Probanden senden. Vorher
   einmal selbst öffnen (Doppelklick) – so sieht sie der Proband. **E-Mail-Vorlage anzeigen** gibt Ihnen Betreff und
   Text mit Anleitung und Frist zum Kopieren oder direkt im Mailprogramm; die Datei hängen Sie selbst an.
3. **Der Proband füllt aus.** Er öffnet den Anhang im Browser seines Computers, beantwortet die Fragen Seite für
   Seite (Deutsch oder Englisch, Pflichtfragen und Grenzwerte werden wie im Labor geprüft, eine Pause ist
   möglich) und wählt am Ende **Antwortdatei speichern**. Die Datei `Antwort_<Kennung>_Termin<Nr>.json` schickt
   er als Anhang zurück.
4. **Antwort einlesen.** Auf derselben Seite unter *Antwort einlesen* die Antwortdateien auswählen (mehrere auf
   einmal sind möglich) und **Prüfen**: Die App zeigt je Datei, zu welchem Probanden und Termin sie gehört und was
   gespeichert würde. Erst **Antwort(en) speichern** schreibt die Antworten in die Sitzung. Dort stehen sie dann genau so,
   als wären sie im Labor eingegeben worden (Bericht, Export, Auswertung).

**Was in die Datei kommt.** Die Texte und Fragebögen der Seiten, die Probanden sehen dürfen (Umfang *Alle* oder
*Nur Proband*), mit allen Fragetypen. **Nicht** in der Datei: Seiten nur für das Team, Bilder/Ton/Video,
Dokumente mit Lesebestätigung, Galerien, eigene Bausteine (Add-ons), Geräte-Setup und Aufnahmen – das alles braucht
den Laborrechner und bleibt für den Termin im Labor. Die Seite nennt vor dem Erstellen, was in der Datei ist und
was fürs Labor bleibt. Ein Termin kann also zu Hause beginnen (Fragebogen) und im Labor weitergehen (Messung).

**Datenschutz.** In der Datei und in der Antwort steht nur die **Kennung** des Probanden, nie der Name und nie die
Gruppe. Die Datei lädt nichts aus dem Internet und sendet nichts dorthin; die Antworten verlassen den Computer des
Probanden erst mit seiner E-Mail. E-Mails selbst sind nicht verschlüsselt – deshalb die Kennung statt des Namens.

**Wenn etwas nicht klappt**

| Was passiert | Was hilft |
|---|---|
| Das Mailprogramm lehnt den HTML-Anhang ab. | Die Datei in eine ZIP-Datei packen (Rechtsklick → *Senden an → ZIP-komprimierter Ordner*) oder über die Hochschul-Cloud teilen. |
| Der Proband kann keinen Anhang zurückschicken. | Am Ende des Fragebogens *Der Anhang funktioniert nicht?* öffnen: Der **Antwort-Code** (Text zwischen `EEG-ANTWORT:` und `:ENDE`) kommt in die E-Mail. Auf der Seite *Antwort-Code aus einer E-Mail einfügen* wählen und den Text der E-Mail einfügen. |
| Der Proband schickt den Fragebogen selbst zurück statt der Antwortdatei. | Die App erkennt das und sagt es. Der Proband öffnet die Datei noch einmal – seine Eingaben sind noch da – und wählt am Ende *Antwortdatei speichern*. |
| Der Anhang lässt sich am Handy nicht ausfüllen. | Die Datei ist für den Browser an einem Computer gemacht (Firefox, Chrome, Edge, Safari). |
| In der Sitzung steht schon eine andere Antwort. | Sie bleibt, wie sie ist; die Prüfung zeigt es. Nur mit dem Haken *Antworten … durch die aus der Datei ersetzen* wird sie überschrieben. |
| „Die Sitzung wurde zurückgesetzt …“ | Beim Zurücksetzen einer Sitzung verfallen vorher erstellte Dateien. Neue Datei erstellen und schicken. |
| Eine Datei ging an den falschen Probanden. | Die Antwort landet immer in der Sitzung, für die die Datei erstellt wurde – erkennbar an der Kennung im Kopf des Fragebogens und in der Prüfung. Im Zweifel die Sitzung zurücksetzen und neue Dateien erstellen. |

Unter *Sitzungen* und im Bericht ist an einer Sitzung zu sehen, ob eine Datei erstellt wurde und ob
die Antwort schon eingelesen ist (Briefumschlag). Nötig ist das Recht *Sitzungen: Bearbeiten* – auch als Studienrolle.

## 6. Nach der Sitzung: Verlauf, Berichte, Export, Import

* **Sitzungen** (*Durchführen → Sitzungen*): alle Sitzungen in drei Abschnitten – *Angefangen*, *Als Nächstes* (noch
  nicht gestartet) und *Abgeschlossen*. Die Knöpfe darüber zeigen nur einen Abschnitt, das Suchfeld findet Probanden,
  Termine, Orte und Notizen. Die oben gewählte Studie grenzt auch die Liste ein. Unter *Filter* stehen Zeitraum, Termin,
  Standort, Daten (ohne Aufnahme, Marker-Abweichung, offene Lesebestätigung, Kanalprobleme, Notizen, Pflichtformular
  fehlt) und Zusatzangaben. Der Stand zeigt ausgefüllte Seiten, Aufnahmen, LSL-Abgleich und Probleme. *Export* oben
  rechts nimmt die Sitzungen der Liste mit.
* **Berichte**: *Bericht* in der Zeile zeigt eine Sitzung, ein Klick auf den Probanden alle seine Sitzungen, ein Klick
  auf den Termin alle Sitzungen dieses Termins – alles druckbar. Ein Lesezeichen auf eine Berichtsseite ohne gewählte
  Sitzung zeigt einen Hinweis mit dem Weg zurück zu den Sitzungen.
* **Export** (*Auswerten → Export*): ZIP mit Antworten (breit: eine Zeile je Sitzung; lang: eine Zeile je
  Antwort), Geräte-Setups, Dateien, Auswerteskript für XDF und auf Wunsch einem BIDS-Datensatz. Keine Namen,
  kein Geburtsdatum (nur Alter zur Sitzung).
* **Import** (*Auswerten → Daten importieren*): Probandenlisten, Fragebogen-Antworten (z. B. Papierbögen),
  Zusatzangaben je Sitzung (z. B. Ergebnisse aus MNE/EEGLAB/R) und Formulare einer Tabelle – als CSV oder
  Excel. Immer zuerst *Prüfen*: die App zeigt je Zeile, was passieren würde; erst *Importieren* speichert. Modus
  *Ergänzen* füllt nur leere Felder, *Überschreiben* ersetzt vorhandene Werte. Leere Zellen löschen nie etwas.

![Der Bericht einer Sitzung mit den Antworten des Probanden](bilder/de/bericht.png)

## 7. Auswertung

*Auswerten → Studienauswertung*, Studie wählen:

![Die Studienauswertung, Reiter „Fortschritt“: Stand jedes Probanden je Termin](bilder/de/auswertung.png)

* **Fortschritt**: je Proband und Termin fehlend / leer / begonnen / vollständig – auch geplante Termine.
* **Fragen**: je Frage, Gruppe und Termin: n, Mittelwert, SD, Median, Spannweite (Zahlen, Skalen), Verteilung
  (Auswahl; Mehrfachauswahl als Anteil der Antwortenden), mittlerer Rang (Rangfolgen), frühestes/spätestes Datum.
  Mit *Aufteilen nach* trennen Sie die Antworten nach der Antwort auf eine andere Frage – aus dem Zusatzformular
  des Probanden (z. B. „Händigkeit“) oder aus einem Formular der Sitzung (z. B. „Bedingung A/B“). Gruppen werden
  dabei zusammengefasst, Termine bleiben getrennt; Sitzungen ohne Antwort stehen unter *keine Antwort*. Angeboten
  werden Fragen mit wenigen möglichen Antworten (Ja/Nein, Auswahl, Skala, Text, Ganzzahl); die CSV-Datei hat die
  Bedingung als letzte Spalte.
* **Biosignale**: Mittelwert eines Streams (z. B. Herzrate) oder EEG-Bandleistung (Delta bis Gamma) je Stimulus,
  Gruppe und Termin – oder je **Bedingung**: Wählen Sie bei *Zusammenfassen nach* eine Frage der
  Stimulus-Zusatzformulare (z. B. „Valenz“), werden alle Stimuli mit derselben Antwort zusammengefasst.

Jede Tabelle gibt es als CSV für R, SPSS, JASP oder Python. Die Auswertung beschreibt; Tests rechnen Sie mit
diesen Programmen.

## 7a. Analyse-Baukasten

*Auswerten → Analyse-Baukasten*. Hier bauen Sie Auswertungen selbst, Baustein für Baustein und wie ein
Rezept von oben nach unten. Unter jedem Baustein steht eine kleine Tabelle: Sie zeigt, was der Schritt aus den Daten
gemacht hat.

![Eine Analyse im Baukasten: Bausteine von oben nach unten, unter jedem das Ergebnis](bilder/de/analyse-baukasten.png)

1. **Neue Analyse** → eine Vorlage wählen und einen Namen geben. Die Vorlagen stehen in drei Gruppen:
   *Für Ihre Daten* (leer, Fragebogen, Herzfrequenz, Alpha-Leistung, LabChart-Datei, *Alpha bei geschlossenen Augen*,
   *Reize vergleichen*), *Üben mit den Rundgängen* und **Beispiele: jede Funktion einmal** – fünf fertige Analysen mit
   einer erfundenen Beispielstudie (siehe unten), die zusammen jeden Baustein, jede Rechnung, jedes Diagramm und jeden
   Test zeigen.
2. Im ersten Baustein **Daten** die Art und die Studie wählen, auf Wunsch auch Gruppe und Termin.
3. Mit **+ Baustein hinzufügen** weitere Bausteine anfügen. Die Auswahl öffnet sich als Fenster in der
   Mitte, der neue Baustein erscheint am Ende und rückt ins Bild. Mit ↑ und ↓ ändern Sie die Reihenfolge, das Kreuz
   entfernt einen.
4. **Ergebnis als CSV** speichert die Tabelle des letzten Bausteins, z. B. für JASP, R oder Excel.
5. **Als Bericht speichern** legt die ganze Analyse in eine Datei: jeder Baustein mit seinen Einstellungen,
   den ersten Zeilen seiner Tabelle, dem Diagramm als Bild und dem Ergebnis eines Tests, am Ende die Ergebnis-Tabelle.
   Die Datei öffnet sich mit einem Doppelklick im Browser und lässt sich drucken (auch als PDF).

Die Bausteine:

* **Daten**: Fragebogen-Antworten (eine Zeile pro Sitzung, eine Spalte pro Frage), Herzfrequenz der Smartwatch
  oder EEG-Bandleistung der Unicorn (eine Zeile pro Sitzung und Abschnitt zwischen zwei Markern, meist ein
  Stimulus). Die Bandleistung ist ein grober Überblick ohne Filter und ohne Bereinigung von Artefakten.
  **Beispielstudie**: 30 erfundene Personen in drei Gruppen (Training, Entspannung, Kontrolle) mit Alter,
  Geschlecht, Kaffee, Schlaf und fünf Fragen zum Wohlbefinden (die dritte umgekehrt gestellt, eine Antwort fehlt),
  dazu eine Messung in Ruhe, Aufgabe und Erholung (Herzfrequenz, Alpha-Anteil, in der Aufgabe Reaktionszeit mit zwei
  viel zu langsamen Personen und Fehler). Die fünf Beispiele: *Fragebogen auswerten*, *Messwiederholung*,
  *Zusammenhänge*, *Reaktionszeiten*, *Häufigkeiten*. Nur *Liste aufklappen* fehlt, denn es braucht die Liste eines Add-ons.
  **Übungsdaten** sind erfundene Zahlen zum Ausprobieren – 20 Personen in zwei Gruppen, ein Fragebogen
  und eine Messung, dazu ein Ruhe-EEG mit offenen und geschlossenen Augen und eine Studie mit bewerteten
  Liedern. Nichts davon stammt aus Ihren Studien. Die EEG-Bandleistung kann **alle Bänder** auf einmal
  holen (je Band eine Spalte) und **Störungen auslassen**: Marker, deren Text ein Wort enthält (z. B. „Störung“),
  beginnen keinen eigenen Abschnitt; die Zeit von einem solchen Marker bis zum nächsten mit „Ende“ zählt nicht mit,
  dazu ein Puffer davor und danach (1 s, höchstens 30 s). Fehlt das Ende, fällt nur der Puffer um den Marker weg.
  Unter dem Baustein steht, wie viele Sekunden ausgelassen wurden. Bei Herzfrequenz und EEG lässt sich außerdem
  eine **Eigenschaft der Reize** als Spalte „Bedingung“ dazuholen – eine Frage aus dem Zusatzformular der Stimuli,
  z. B. das Genre.
  **Aufnahme mit einem Add-on auswerten** rechnet mit den Messwerten jeder Aufnahme (siehe *Add-ons für Aufnahmen*
  unten).
* **Zeilen filtern**: nur Zeilen behalten, die eine Bedingung erfüllen (ist gleich, größer als, enthält, ist leer …),
  auch *ohne Ausreißer* (Werte außerhalb von 1,5 Kastenlängen, wie im Boxplot).
* **Spalten auswählen**: nur die Spalten behalten, die Sie brauchen – und sie auf Wunsch umbenennen.
* **Neue Spalte berechnen**: Mittelwert oder Summe mehrerer Spalten (z. B. ein Skalenwert), Differenz, Verhältnis,
  Umpolen einer Skala oder z-Wert. Fehlt in einer Zeile ein Wert, bleibt die neue Spalte dort leer. Beim Mittelwert
  können Sie eintragen, wie viele Antworten mindestens da sein müssen – dann wird er aus den vorhandenen
  gerechnet. Weitere Rechnungen: **Rang** (1 = größter oder kleinster Wert, gleiche Werte teilen sich den
  mittleren Rang), **Bezug zur Ruhe** (Differenz oder Prozent zu einem Vergleichswert derselben Person, z. B. Alpha
  minus Alpha in Ruhe), **Klassen bilden** (z. B. Altersgruppen), **Umkodieren** (Werte ersetzen, z. B. ja wird 1)
  und **Ausreißer markieren**. Rang, z-Wert und Ausreißer rechnen auf Wunsch *je Gruppe*, z. B. je Person.
* **Umformen**: *Breit* macht aus den Werten einer Spalte eigene Spalten (eine Zeile pro Person, eine
  Spalte je Bedingung – so braucht es der gepaarte Test), *Lang* stellt mehrere Spalten untereinander. Gibt es für
  eine Person und Bedingung mehrere Zeilen, mittelt *Breit* sie und sagt es. *Liste aufklappen* macht aus
  den Einzelwerten eines Add-ons eine Zeile je Durchgang oder Reiz.
* **Zusammenfassen**: pro Gruppe (bis zu drei Spalten) n, Mittelwert, SD, Standardfehler, Median, Minimum und
  Maximum, oder nur zählen. Dazu der **Zusammenhang zweier Spalten je Gruppe** (n, r, Spearmans ρ und
  Kendalls τ), z. B. für jede Person, wie gut Bewertung und Messwert zusammenpassen.
* **Verbinden**: holt die Spalten einer zweiten Tabelle dazu – z. B. zu jeder Herzfrequenz-Zeile die
  Antworten des Fragebogens. Die App verbindet von selbst über die Sitzung (sonst über den Probanden); andere
  Spalten wählen Sie selbst. Die zweite Tabelle darf pro Schlüssel nur eine Zeile haben; Zeilen ohne Partner
  bleiben mit leeren Spalten stehen oder fallen weg. Die zweite Tabelle kann auch das **Ergebnis einer anderen
  Analyse** sein: So fassen Sie eine Messung erst pro Person zusammen (eine eigene Analyse) und holen sie dann zum
  Fragebogen. Die andere Analyse wird dabei mit ihren eigenen Daten gerechnet; sie darf selbst keine weitere
  Analyse dazuholen.
* **Sortieren** und **Diagramm**. Die Diagramme:
  **Balken oder Linie** (mehrere Zeilen derselben Kategorie werden gemittelt);
  **Mittelwerte mit Fehlerbalken** (± ein Standardfehler oder der 95-%-Bereich des Mittelwerts, darunter die
  Zahlen); **Histogramm** für die Verteilung einer Spalte; **Boxplot** für Verteilungen (Kasten = mittlere Hälfte,
  Strich = Median, Kreise = Ausreißer, darunter die Zahlen der Kästen). Der Boxplot braucht die einzelnen Zeilen,
  also vor dem Zusammenfassen. Die **Punktwolke** zeigt den Zusammenhang zweier Zahlenspalten: jeder Punkt eine
  Zeile, dazu die gestrichelte Ausgleichsgerade und darunter n, r, r², p, Steigung, Achsenabschnitt, Spearmans ρ
  und Kendalls τ (für Ränge und kurze Skalen; τ bis 2000 Zeilen), bei „Farben nach“ für jede Gruppe und für alle
  zusammen. **Als Bild speichern** unter jedem Diagramm speichert es als PNG-Datei, immer hell (dunkle Schrift auf
  Weiß), auch im dunklen Farbschema; dasselbe gilt für die Bilder im Bericht.
* **Test**: prüft einen Unterschied mit einem t-Test. *Zwei Gruppen verschiedener Personen* (Welch-t-Test):
  eine Zahlenspalte und die Spalte mit den Gruppen; bei mehr als zwei Gruppen wählen Sie zwei. *Dieselben Personen
  zweimal* (gepaarter t-Test): zwei Zahlenspalten, z. B. vorher und nachher. Das Ergebnis steht als Satz da
  (Mittelwerte, Differenz mit 95-%-Bereich, t, df, p und die Effektstärke d), darunter in einem Satz, was es
  bedeutet, und die Zahlen als Tabelle. Der Test rechnet zweiseitig und braucht **eine Zeile pro Person** – der
  Baukasten warnt, wenn ein Proband mehrfach vorkommt, bei weniger als zehn Werten und bei mehreren Tests in einer
  Analyse. t, df, p und der 95-%-Bereich sind die Zahlen, die auch R (`t.test`) nennt. d ist Cohens d mit der
  gemeinsamen Standardabweichung, beim gepaarten Test d_z (mittlere Differenz geteilt durch die Streuung der
  Differenzen); manche Programme standardisieren beim Welch-Test anders – bei gleich großen Gruppen kommt dasselbe
  heraus. **Weitere Tests**:

  | Test | wofür | Ergebnis |
  |---|---|---|
  | Einstichproben-t-Test | eine Gruppe gegen einen festen Wert, z. B. gegen 0 | t, df, p, 95-%-Bereich, d |
  | Mann-Whitney-U-Test | zwei Gruppen ohne Normalverteilung, z. B. Ränge oder kurze Skalen | U, p, r (rangbiserial) |
  | Wilcoxon-Test | dieselben Personen zweimal ohne Normalverteilung | W, p, r (rangbiserial) |
  | Einfaktorielle ANOVA | mehr als zwei Gruppen verschiedener Personen | F, df, p, η² – sagt, *dass* sich Gruppen unterscheiden, nicht welche |
  | Chi-Quadrat-Test | zwei Merkmale mit Kategorien, z. B. Gruppe und ja/nein | χ², df, p, Cramérs V, die Kreuztabelle |
  | Cronbachs Alpha | Passen die Fragen einer Skala zusammen? | α, je Frage die Trennschärfe und α ohne diese Frage |

  Die Rangtests rechnen wie R: ohne gleiche Werte und bei weniger als 50 Werten exakt, sonst mit der Näherung über
  die Normalverteilung (mit Korrektur für gleiche Werte und Stetigkeit). Der Chi-Quadrat-Test nimmt bei einer
  2×2-Tabelle die Korrektur nach Yates und warnt bei kleinen erwarteten Häufigkeiten. Alle Zahlen wurden gegen SciPy
  geprüft.

Jede Änderung wird von selbst gespeichert. Alle mit dem Recht *Berichte: ansehen* sehen die Analysen des Teams und
bauen eigene; ändern oder löschen kann eine Analyse nur, wer sie angelegt hat – die anderen machen eine Kopie. Der
Baukasten beschreibt, zeichnet und rechnet die Tests oben; alles Weitere (Vergleiche nach einer ANOVA, mehrere
Faktoren, Messwiederholung mit mehr als zwei Zeitpunkten, Regression mit mehreren Größen, gemischte Modelle) rechnen
Sie mit der CSV-Datei in JASP, R oder SPSS. Zum Ausprobieren: *Eigene Analyse bauen* im Lernpfad und die
Übungs-Vorlagen unter *Neue Analyse* (*Üben mit erfundenen Daten*) – *Fragebogen und Messung verbinden* (zwei Tabellen verbinden, den
Zusammenhang zeichnen, den Unterschied der Gruppen prüfen), *Alpha bei geschlossenen Augen* (pro Person
zusammenfassen, umformen, gepaarter Test) und *Reize vergleichen* (Bezug zur Ruhe, und warum man nicht alle
Punkte aller Personen in einen Topf wirft).

**Add-ons**: Unten auf der Seite stehen eigene Bausteine aus einer HTML-Datei, z. B. von einer KI
geschrieben (*KI-Vorlage kopieren*, Anleitung in `docs/addons.md`). Mitgeliefert sind Beispiele, die man mit
einem Klick hinzufügt: **LabChart-Text einlesen** liest Text-Exporte von LabChart Lightning (EMG-Praktikum) und
rechnet pro Abschnitt und Kanal Mittelwert, RMS, Maximum und Minimum – dafür im Baustein **Daten** die Art *Datei mit
einem Add-on einlesen* wählen und die Dateien einlesen; die Tabelle wird mit der Analyse gespeichert, die Datei
nicht. **Prozent vom Maximum** rechnet eine Spalte in Prozent ihres Maximums um (% MVC). Add-ons laufen abgeschottet
im Browser, ohne Internet. Ein Add-on darf neben der Tabelle die Daten für **ein Diagramm** mitgeben
(Linie oder Balken); die App zeichnet es über der Tabelle. „LabChart-Text einlesen“ zeigt so die Messkurve der ersten
Datei (Einstellung *Kurve zeigen*). Ein Beispiel, das es in einer neueren Fassung gibt, bringt der Knopf *… – neue
Fassung* (mit dem Kreispfeil) auf den Stand.

**Add-on mit KI erstellen**: Sie können beschreiben, was Sie brauchen, aber nicht programmieren? Der
Assistent *Add-on mit KI erstellen* (bei den Add-ons) führt in vier Schritten zum eigenen Baustein:

1. **Beschreiben** – in normalen Worten, was das Add-on tun soll (Beispiele zum Anklicken helfen).
2. **KI fragen** – *Auftrag für die KI kopieren*, in eine KI einfügen (z. B. ChatGPT, Gemini, Copilot, Claude oder
   die KI Ihrer Hochschule) und absenden. In die KI gehören keine Forschungsdaten und keine Namen.
3. **Antwort einfügen** – die ganze Antwort der KI einfügen. Die App prüft sie sofort; bei einem Problem gibt
   *Problem für die KI kopieren* den Text, den Sie der KI zurückgeben.
4. **Ausprobieren und speichern** – die App probiert das Add-on an einer Beispiel-Tabelle (oder Ihrer Datei) aus.

Zum Nachlesen: die kurze Anleitung **Add-ons mit KI erstellen**; *Beispiel-Antwort einfügen (zum Üben)* im Assistenten probiert den Weg ohne KI aus.

**Add-ons für Aufnahmen** rechnen mit den Messwerten selbst: mit jedem Kanal eines EEGs oder jedem Pulsschlag. Im
Baustein **Daten** die Art *Aufnahme mit einem Add-on auswerten* wählen, dann Add-on und Studie, und auf
**Auswerten** klicken. Die App gibt dem Add-on eine Aufnahme nach der anderen und zeigt den Fortschritt; *Abbrechen*
geht jederzeit. Eine Aufnahme, die sich nicht lesen lässt, hält die übrigen nicht auf. Tabelle und Bilder werden mit
der Analyse gespeichert. Ändert sich danach die Auswahl, sagt der Baustein, dass neu ausgewertet werden muss.

![Der Baustein „Daten“ wertet Aufnahmen mit einem Add-on aus](bilder/de/aufnahme-addon.png)

* Mitgeliefert sind vier: *Reaktion auf Marker* (gemittelte Kurve, z. B. die P300), *Puls pro Abschnitt* (mit
  RMSSD, wenn das Gerät Schlagabstände sendet), *Signalqualität* und *Reaktion auf Marker (MNE)*.
* Die **Beispielaufnahme (erfunden)** steht bei *Studie* zur Wahl. Darin stecken eine P300 bei 300 ms an Pz,
  Alpha-Wellen an Oz und Netzbrummen an C4.
* **Mit KI erstellen:** im Assistenten *Aufnahmen auswerten* wählen. Fünf Themen füllen die Beschreibung aus. In
  Schritt 4 rechnet das Add-on mit der Beispielaufnahme, und die App vergleicht das Ergebnis mit der bekannten Lösung.
* **Was das Add-on sieht:** Messwerte, Zeiten, Kanalnamen und Marker. Proband, Gruppe, Termin und Datei schreibt die App
  erst danach in die Tabelle. Aufnahmen werden nur gelesen.
* Gibt ein Add-on mehrere Tabellen zurück, wählen Sie unter dem Knopf, mit welcher es weitergeht. **Bilder** stehen
  über der Tabelle, mit einer Auswahl je Aufnahme, und kommen in den Bericht (die ersten 40).
* Unter dem Knopf steht, wann, mit welcher Fassung des Add-ons und mit welchen Bibliotheken gerechnet wurde.
* Puls aus der App (*Geräte & Aufnahme*) wird genommen, wenn die Sitzung keine XDF-Datei mit Puls hat.

**Python für Add-ons** (freiwillig): Add-ons dürfen auch in Python geschrieben sein und NumPy, SciPy, pandas, Matplotlib,
scikit-learn, statsmodels, PyWavelets, MNE und NeuroKit2 benutzen. Dafür braucht jeder Computer einmal ein Zusatzpaket
(69 MB). Es steht auf der Seite *Analyse-Baukasten* bei den Add-ons unter *Python für Add-ons*: **Aus dem Internet
holen** oder **Aus einer Datei (USB-Stick)**. **Paket für andere Computer speichern** macht aus dem fertigen Paket diese
Datei. Hinzufügen und entfernen darf, wer die *Einstellungen* bearbeiten darf. Python läuft im Browser, abgeschottet wie
jedes Add-on und ohne Internet.

Zum Nachlesen: die kurze Anleitung **Add-ons für Aufnahmen**.

## 8. Administration

* **Konten** (*Verwaltung → Konten & Rollen*): anlegen, Startpasswort, Zugangsblatt mit QR-Code drucken, sperren.
* **Rollen** (*Verwaltung → Konten & Rollen → Rollen*): Rechte je Bereich; *Als Rolle ansehen* zeigt die App mit den Rechten
  einer Rolle. Studienrollen legen Sie in der jeweiligen Studie an.
* **Einstellungen**: automatische Abmeldung, Sperre nach Fehlversuchen, Zugang und Darstellung für alle. Was nur eine
  Seite betrifft, steht auf dieser Seite: die automatische Sicherung unter *Sicherungen*, die Aufbewahrung unter
  *Protokoll & E-Mails*, *Kategorien sind Pflicht* bei den Kategorien.
* **Sicherheit** (*Verwaltung → Einstellungen*): Mindestlänge der Passwörter (6–64, Standard 8, empfohlen 10 oder
  mehr), auf Wunsch Ziffer, Groß- und Kleinbuchstaben und Sonderzeichen, Mindestlänge der Benutzernamen (1–30,
  Standard 3; gilt auch für Konten von Probanden). Die Regeln gelten für jedes neue Passwort und jeden neuen
  Benutzernamen; bestehende Passwörter bleiben gültig, bis sie geändert werden – niemand wird ausgesperrt.
  Startpasswörter erzeugt die App passend zu den Regeln. Unter den Feldern steht ein Beispiel.
* **Zweiter Faktor** (*Mein Konto*): Zusätzlich zum Passwort fragt die Anmeldung nach einem Code aus einer
  Authenticator-App auf dem Handy, zum Beispiel Aegis, Google Authenticator oder Microsoft Authenticator. Das kostet
  nichts und braucht kein Internet. Jedes Konto kann ihn einschalten; eine Rolle kann ihn verlangen
  ([Kapitel 2](#2-rollen-im-uberblick)). Beim Einrichten gibt es acht Wiederherstellungscodes für den Fall, dass das
  Handy fehlt. Sind auch die weg, setzt die Administration den zweiten Faktor unter *Verwaltung → Konten & Rollen* zurück.
  Passt ein Code nicht, zeigen Handy und Laborrechner meist verschiedene Uhrzeiten.
* Anmeldung mit dem Hochschul-Konto (Shibboleth): geht mit einem Webserver davor, den die IT einrichtet. Anleitung:
  [`hochschul-login.de.md`](hochschul-login.de.md).
* **Bereiche ein- und ausblenden** (*Verwaltung → Einstellungen → Bereiche ein- und ausblenden*):
  Was Ihr Labor nicht nutzt, blenden Sie aus – Stimuli &
  Präsentation, Marker, EEG & Biosignale (mit Geräten, Herstellern, Kanälen, Frequenzbändern und Biosignal-Arten),
  Puls der Uhr, Fragebogen für zu Hause, Analyse-Baukasten, Daten importieren. Wer nur Fragebogen-Studien
  macht, sieht dann kein EEG mehr. Ausgeblendete Bereiche fehlen im Menü, in
  der Suche und in den Rundgängen – für alle Konten. Die Daten bleiben, die Rechte der Rollen
  ändern sich nicht, und ein Link auf eine ausgeblendete Seite funktioniert weiter (oben steht dann ein Hinweis).
  Einschalten bringt alles zurück.
* **Darstellung für alle** (*Verwaltung → Einstellungen*): der Standard des Labors für Platz und Dauer der
  Meldungen, Textgröße, Dichte und Animationen. Er gilt für jedes Konto, das unter *Darstellung & Bedienung* nichts
  anderes gewählt hat, und für die Anmeldeseite; die persönliche Wahl geht vor.
* **Protokoll** (*Verwaltung → Protokoll & E-Mails*): Anmeldungen, Rechte, Löschungen, Exporte, Importe, Einstellungen – als CSV exportierbar.
  Dort steht auch, wie lange Einträge aufbewahrt werden.
* **E-Mails**: Benachrichtigungen (neues Konto, freigegebener Fragebogen, Passwort zurückgesetzt) – je nach
  Einstellung als Datei im Ordner `outbox` oder über einen Mailserver.

![Rollen: Rechte je Bereich](bilder/de/rollen.png)

## 8a. Testzentrum

*Verwaltung → Testzentrum* (nur für Administratoren). Ganz oben steht die **Systemprüfung**. Sie ändert nichts
und prüft: Programm und Version, Datenbank (auf Fehler), Stand der Datenbank, Datenordner (beschreibbar?), freier
Platz (unter 1 GB ein Hinweis, unter 100 MB ein Fehler), Sicherungen (wie alt ist die neueste?), Engine, Lab
Streaming Layer und LabRecorder. Grün ist in Ordnung, gelb ein Hinweis, rot ein Fehler. Jede Zeile sagt, was zu tun
ist. Ist „EEG & Biosignale“ ausgeblendet, werden LSL und LabRecorder übersprungen.

Die **Testläufe** darunter gibt es nur im Projektordner der Entwickler: Sie brauchen Node.js, den Testbrowser und
die Testdateien. Eine installierte Fassung bringt nur die Systemprüfung mit; die Seite sagt das dann. Im
Projektordner zeigt die Seite die letzten Testläufe mit ihrem Ergebnis, und **Testseite öffnen** öffnet die
Testseite in einem neuen Fenster: *Schnelltest* (1–2 Minuten), *Alles* (etwa 15 Minuten), *Selbsttest*.

* Starten lassen sich die Tests nur **an dem Rechner, auf dem das EEG Framework läuft**, nicht über das Netz.
* *Startprobe* und der Bau des Setup-Programms brauchen eine geschlossene App: zuerst die Testseite öffnen, dann
  die App schließen. Das Fenster der Tests bleibt offen.
* Einzelheiten: [`DEVELOPER.md`](DEVELOPER.md), Abschnitt 5.

## 9. Sicherung und Wiederherstellung

**In der App** (nur Administration): *Verwaltung → Sicherungen* zeigt alle Sicherungen, erstellt eine neue (mit
oder ohne Medien), lädt eine herunter und löscht von Hand erstellte. **Zurückspielen** lässt sich dort bestellen;
zur Bestätigung den Namen der Sicherung eintippen. Ausgeführt wird es beim nächsten Start der App, bevor
irgendetwas die Datenbank benutzt. Danach meldet die Seite, ob es geklappt hat. Bis zum Neustart lässt sich die
Bestellung zurücknehmen. Alles steht im Protokoll.

**Erinnerung.** Ist die letzte Sicherung älter als sieben Tage oder gibt es noch keine, zeigt die Startseite der
Administration eine Karte *Zeit für eine Sicherung* mit dem Weg zu *Sicherungen*. Die Frist beträgt mindestens
sieben Tage, sonst das Doppelte des Abstands der automatischen Sicherung (bei „alle 14 Tage“ also 28). *Später*
blendet die Karte bis zur nächsten Anmeldung aus. Häufigster Grund: Der Laborrechner lief lange ohne Neustart (die
automatische Sicherung entsteht beim Start), oder die automatische Sicherung ist ausgeschaltet.

* **Automatisch:** Vor dem Start sichert das Programm Datenbank, Medien und XDF-Dateien in den Ordner `backups`
  des Datenordners, wenn die letzte automatische Sicherung älter ist als eingestellt (Standard: täglich; die
  neuesten 14 bleiben, ältere automatische werden gelöscht). Einstellung und Stand stehen oben auf der Seite
  *Sicherungen*.
* **Von Hand:** *Verwaltung → Sicherungen* → **Sicherung erstellen**. Diese Sicherungen löscht die App nie von
  selbst.
* **Zurückspielen ohne App:** alle Fenster der App schließen. Im Programmordner
  (`%LOCALAPPDATA%\Programs\EEG Framework`) zeigt `restore.bat` die Sicherungen und ihren Ordner;
  `restore.bat <Name aus der Liste>` in einer Eingabeaufforderung spielt eine zurück. Der bisherige Stand bleibt
  im Datenordner erhalten.
* **Im Projektordner** (Entwickler): `backup.bat` und `restore.bat backups\<Datei>.zip`, siehe
  [`DEVELOPER.md`](DEVELOPER.md), Abschnitt 7.
* **Vor einem Update** sichert der Start die Datenbank von selbst (`eeg_backup_vor_update_von_<Version>_…zip`,
  ohne Medien, denn die ändert ein Update nicht). Diese Sicherungen zählen als „von Hand“ und werden nie
  aufgeräumt.
* Sicherungen regelmäßig auf ein anderes, verschlüsseltes Laufwerk kopieren.
* **Speicherplatz:** Die Seite *Sicherungen* zeigt die Größe aller Sicherungen und den freien Platz des
  Laufwerks und warnt, wenn er knapp wird. Reicht der Platz für eine Sicherung nicht (plus 500 MB Reserve), wird
  die automatische Sicherung übersprungen; die App startet trotzdem. Abhilfe: alte Sicherungen auf ein anderes
  Laufwerk verschieben, *Anzahl behalten* verringern oder *Medien und XDF-Dateien mitsichern* ausschalten.

## 9a. Nach Änderungen: die Tests

Dieses Kapitel betrifft nur, wer am Programm selbst arbeitet (Projektordner). Nach jeder Änderung an Texten,
Batch-Dateien oder Code: *Verwaltung → Testzentrum* → **Testseite öffnen**, **Schnelltest** ankreuzen (vor einer
Weitergabe **Alles**), dann *Ausgewählte Tests starten*. Jeder Schritt wird grün oder rot. Rot nicht ignorieren:
Die Meldung nennt Datei, Zeile und was zu tun ist. Die Tests verändern keine echten Daten. Welche Tests es gibt und
was bei Rot zu tun ist: [`TESTS.md`](TESTS.md) und [`DEVELOPER.md`](DEVELOPER.md).

## 9b. Mehrere Laborrechner mit einem Server

Normalerweise speichert jeder Rechner seine Daten selbst. Sollen mehrere Laborrechner mit denselben Studien,
Probanden und Sitzungen arbeiten, liegen die Daten auf einem **Server** im selben Netz: auf einem eigenen Laptop im
Labor oder auf einem Server der Hochschule. Auf dem Server läuft die kostenlose Datenbank PostgreSQL, dazu gehört ein
gemeinsamer Ordner für Bilder, Videos und Aufnahmen. Geräte, Marker und LSL bleiben an jedem Laborrechner. Den Server
bereitet die kurze Anleitung *Mehrere Laborrechner mit einem Server* vor (**?** → *Kurze Anleitungen*).

*Verwaltung → Server & Rechner* zeigt, womit dieser Rechner arbeitet und welche Rechner gerade verbunden sind.
Ändern lässt es sich nur am Rechner selbst, nicht vom Tablet, und nur mit dem Recht *Server & Rechner*.

* **Verbinden:** Adresse, Datenbank, Benutzer, Passwort und den gemeinsamen Ordner eintragen, dann **Verbindung
  prüfen**. Die App sagt, ob der Server leer ist oder schon Daten enthält.
* **Daten dieses Rechners umziehen** (nur auf einen leeren Server): Alles zieht um, auch Konten, Bilder und
  Aufnahmen. **Nur verbinden:** Der Rechner arbeitet mit den Daten des Servers; seine eigenen bleiben unverändert auf
  dem Rechner liegen.
* **Wann es gilt:** beim nächsten Start. Bis dahin lässt sich die Bestellung zurücknehmen. Vor einem Umzug schreibt
  das Programm eine Sicherung, danach zählt es jede Tabelle nach. Klappt etwas nicht, bleibt alles beim Alten, und die
  Seite nennt den Grund.
* **Zurück auf diesen Rechner:** Der Rechner speichert wieder selbst, auf Wunsch mit einer Kopie der Daten vom
  Server.
* **Sicherungen** enthalten die gemeinsame Datenbank. Jeder Laborrechner schreibt seine eigenen in seinen
  Datenordner. Eine Sicherung lässt sich auf dem Server und auf einem einzelnen Rechner zurückspielen. Auf dem Server
  betrifft das alle: Das Programm muss auf den anderen Rechnern beendet sein.
* **Updates:** Alle Rechner brauchen dieselbe Version. Ein Rechner mit einer älteren Version startet nicht, damit er
  die Daten nicht beschädigt. Ein Update verändert die gemeinsame Datenbank erst, wenn das Programm auf den anderen
  Rechnern beendet ist; vorher wird gesichert.
* **Fällt der Server kurz aus:** Die App meldet das bei jeder Eingabe. Eine laufende Präsentation geht weiter.
  Ihre Marker und der Puls werden nachgereicht, sobald der Server wieder da ist. Ist sie vorher zu Ende, speichern Sie
  das Protokoll mit „CSV“ von Hand; die Seite zeigt, dass Einträge fehlen.
* **Ist der Server verloren:** im Ordner `backend` des Programms (`%LOCALAPPDATA%\Programs\EEG Framework`)
  `venv\Scripts\python.exe manage.py server_check --local` ausführen. Der Rechner startet dann wieder mit seiner
  eigenen Datenbank. Dort unter *Sicherungen* die letzte Sicherung zurückspielen, den neuen Server vorbereiten und
  erneut umziehen.
* **Verschlüsselung:** Die Anmeldung am Server ist immer geschützt. Die übertragenen Daten sind es nur, wenn der
  Server ein Zertifikat hat (*Nur verschlüsselt verbinden*). In einem eigenen Labornetz reicht das Netz selbst als
  Schutz, im Netz der Hochschule bitte verschlüsseln.

## 10. Laborbetrieb im Netzwerk

Für Tablets im Labornetz gibt es im Startmenü den Eintrag **EEG Framework im Labornetz (für Tablets)**. Er öffnet
das eigene Fenster wie der normale Start; oben steht **Labornetz** (auf einem schmalen Bildschirm im Hilfe-Menü
**?**). Ein Klick zeigt die Adresse für die Tablets und einen QR-Code, den die Kamera des Tablets lesen kann. Beim
ersten Mal fragt die Windows-Firewall, ob der Zugriff erlaubt ist: für *Private Netzwerke* zulassen. Das Fenster zu
schließen beendet alles, auch für die Tablets. Der normale Eintrag *EEG Framework* startet dagegen **nur für diesen
Rechner**: Nichts ist im Netz erreichbar. Läuft das Programm schon so, sagt der Labornetz-Eintrag das und öffnet
kein zweites Fenster; erst das Fenster schließen.

Die Präsentation mit Markern bleibt am Laborrechner. Auf Tablets zeigt *Geräte & Aufnahme* den Stand der Engine des
Laborrechners (LSL, Streams, Quellen, Live-Ansicht) als **Nur Anzeige**: Einstellungen, Quellen starten und stoppen
und Aufnahmen gehen nur am Laborrechner, und der Kopplungscode der Smartwatch-Brücke erscheint nur dort. Nur in
einem vertrauenswürdigen Netz verwenden (keine Verschlüsselung). Im Projektordner: `start.bat lan`, siehe
[`DEVELOPER.md`](DEVELOPER.md).

**Probanden am eigenen Handy.** Unter *Sitzungen* gibt es im Labornetz bei *Wer füllt aus?* die Wahl **Mit dem Handy**.
*Einladung erstellen* zeigt einen QR-Code und einen Code zum Eintippen; beides lässt sich als Zettel drucken. Die
Einladung öffnet nur den Fragebogen dieser Sitzung, ohne Konto und ohne Namen. Sie gilt 14 Tage und endet, sobald alle
Seiten ausgefüllt sind. *Zurückziehen* macht sie sofort ungültig. In der Liste der Sitzungen öffnet *Proband füllt aus* die
Einladung noch einmal.

**Selbstanmeldung per QR-Code.** Für viele Personen auf einmal, zum Beispiel ein ganzes Seminar, müssen Sie niemanden
vorher anlegen:

1. Studie öffnen → Reiter *Probanden* → **Selbstanmeldung** → **Link erstellen**. Wählen Sie die Gruppe (oder *Das Team
   entscheidet beim Annehmen*), die Angaben, die Sie brauchen, und fügen Sie den **Text der Einwilligung** aus Ihrem
   Ethikantrag ein. Der Text steht danach fest; für einen neuen Text gibt es einen neuen Link.
2. Zeigen Sie den QR-Code am Bildschirm oder drucken Sie ihn als Zettel.
3. Die Person liest den Text, willigt ein und sendet ab. Auf dem Handy steht dann eine große Nummer.
4. In der Liste *Es warten* erscheint die Person von selbst mit derselben Nummer. **Annehmen** legt sie als Proband an, mit
   der nächsten freien Kennung und in ihrer Gruppe. **Alle annehmen** erledigt die ganze Liste, **Ablehnen** löscht die
   Anmeldung mit allen Angaben.
5. Das Handy geht von selbst weiter: Es zeigt die Kennung und öffnet den Fragebogen des ersten Termins. Hat der erste
   Termin keine Seite für Probanden, sagt es, dass das Team übernimmt.

*Link beenden* schließt die Anmeldung; wer schon wartet, lässt sich weiter annehmen. Unter *Angenommen* steht, wer wann in
welchen Text eingewilligt hat. An einem gemeinsamen Tablet beginnt *Andere Person an diesem Gerät anmelden* von vorn. Den
Link erstellen dürfen alle, die Probanden der Studie bearbeiten dürfen; annehmen dürfen alle, die Sitzungen starten
dürfen. Klären Sie vorher mit Ihrer Ethikkommission, ob eine Einwilligung am Handy genügt, besonders bei Minderjährigen.

**Eigener Eingang für Teilnehmer.** Sollen Handys in ein Gäste-WLAN und nicht ins Labornetz, schalten Sie unter
*Verwaltung → Einstellungen → Zugang im Labornetz* den eigenen Eingang ein und starten neu. Das EEG Framework öffnet dann
zusätzlich Port 8002. Dort gehen nur Einladungen, die Selbstanmeldung und Probanden-Konten; das Team kann sich dort nicht anmelden, auch nicht
mit dem richtigen Passwort. Im Router geben Sie dem Gäste-WLAN nur diesen Rechner mit Port 8002 frei. Tragen Sie außerdem
die **Netze des Labors** ein, sonst zählt auch das Gäste-WLAN als Labor.

## 11. Meine Daten (Probanden)

Probanden mit eigenem Konto sehen unter *Meine Daten* ihre Termine, die Fragebögen, die sie selbst ausfüllen
dürfen (*Ausfüllen*), ihre gespeicherten Antworten, ihre Angaben im Profil und die Zusatzangaben des
Studienteams. Für Änderungen oder Löschung wenden sie sich an das Studienteam.

Ein Konto ist dafür nicht nötig: Mit einer Einladung ([Kapitel 10](#10-laborbetrieb-im-netzwerk)) füllt ein Proband genau
einen Fragebogen aus.

## 12. Häufige Fragen

| Frage | Antwort |
|---|---|
| Ein Menüpunkt fehlt. | Ihre Rolle hat für diesen Bereich kein Recht – die Administration kann es geben. |
| Ich habe eine Vorlage geändert, aber die Sitzung zeigt die alte Fassung. | Gewollt: gestartete Sitzungen sind eingefroren. Neue Sitzungen nutzen die neue Fassung. |
| Ein Rundgang hängt. | Er wartet auf Ihre Aktion (pulsierender Punkt). *Schritt überspringen* geht weiter, **?** startet ihn neu. |
| Ein Element im Rundgang ist nicht zu sehen. | Die Seite hat sich geändert oder Ihre Rolle sieht den Knopf nicht – der Schritt wird mittig erklärt. |
| Kann ich in der Übungsstudie etwas kaputt machen? | Nein. Sie betrifft nur sich selbst und wird mit *Übungsstudie löschen* entfernt. |
| Wie bekomme ich die Daten nach R/SPSS? | *Auswerten → Export* (ZIP) oder die CSV-Dateien der Studienauswertung. |
| Nach einer Änderung am Programm startet die App nicht mehr oder eine Seite ist leer. | Nur im Projektordner: `test.bat schnell`. Die Meldung nennt Datei und Zeile. Siehe [`TESTS.md`](TESTS.md). |
| Wo finde ich eine Seite schnell? | **Strg+K** – ein paar Buchstaben tippen, Enter. |
| Beim Start erscheint „Ein Teil läuft schon oder ein Port ist belegt“. | Es ist noch ein altes Fenster des Programms offen. Alle Fenster schließen und neu starten. Hilft das nicht: Rechner neu starten. |
| Ich brauche dieselbe Studie noch einmal (Folgestudie, Pilot). | *Vorbereiten → Studien* → Menü **⋯** → *Kopie anlegen*: kopiert den Aufbau ohne Probanden und Sitzungen. |
| „Der Server ist nicht erreichbar.“ | Das Programmfenster am Laborrechner wurde geschlossen, oder das Gerät ist nicht im selben Netz. Programm starten bzw. Netz prüfen, dann die Aktion wiederholen. |
| „In der App ist ein unerwarteter Fehler aufgetreten.“ | Seite neu laden (F5). Tritt es wieder auf: die Zeile „Browser error“ in der Datei `backend.log` (Ordner `logs`) nennt Seite und Fehler. |
| Ich möchte lieber in meinem Browser arbeiten (z. B. Firefox). | Im Programmordner (`%LOCALAPPDATA%\Programs\EEG Framework`) `tools\starten.bat` doppelklicken: Ein schwarzes Fenster startet alles und öffnet die App im Standardbrowser. |
| Im Fenster des EEG Frameworks muss ich mich neu anmelden. | Einmalig: Das Fenster hat sein eigenes Browser-Profil und kennt die Anmeldung aus Ihrem Browser nicht. |
| Ich habe das Fenster geschlossen – läuft noch etwas? | Nein. Mit dem Fenster enden alle Teile des EEG Frameworks. Ein zweites offenes Fenster hält das EEG Framework am Laufen. |
| Kann ein Proband von zu Hause teilnehmen? | Für Fragebögen ja: *Fragebogen für zu Hause* erstellt eine Datei für die E-Mail, die Antwort wird eingelesen ([Kapitel 5a](#5a-fragebogen-fur-zu-hause)). Messungen bleiben im Labor. |
| Mein Handy mit der Authenticator-App ist weg. | Mit einem Wiederherstellungscode anmelden und unter *Mein Konto* **Neues Handy einrichten** wählen. Ohne Codes setzt ein Administrator den zweiten Faktor unter *Verwaltung → Konten & Rollen* zurück. |
| „Mit Ihrer Rolle können Sie sich nur im Labor anmelden.“ | Die Rolle ist auf das Labornetz oder den Rechner selbst beschränkt, oder das Netz fehlt unter *Verwaltung → Einstellungen → Zugang im Labornetz*. |
| Welche Version habe ich? | **?** oben rechts – ganz unten im Hilfe-Menü. Mit Ordnern: *Verwaltung → Testzentrum → Diese Installation*. |
| Etwas klappt nicht. Was schicke ich der Betreuung? | Das Hilfe-Paket: Startmenü → *Hilfe-Paket erstellen*. Es legt eine Datei auf den Desktop, ohne Datenbank, Antworten und Kennwörter. Vorher einmal hineinsehen (`LIESMICH.txt`). |
| Beim Start steht „Diese Daten wurden zuletzt mit Version … benutzt“. | Auf dem Rechner wurde eine **ältere** Version über eine neuere installiert. Die genannte (oder eine neuere) Version installieren – an den Daten wurde nichts verändert. |
| Wo liegen meine Daten (installierte Fassung)? | Im Datenordner: Startmenü → *Datenordner öffnen* (`%LOCALAPPDATA%\EEG Framework\Daten`). Das Programm selbst enthält keine Daten. |
| Wie installiere ich eine neue Version? | EEG Framework schließen, die neue Setup-Datei ausführen. Das Programm wird ersetzt, die Daten bleiben; beim nächsten Start wird die Datenbank auf den neuen Stand gebracht ([`INSTALLATION.md`](INSTALLATION.md)). |
| Ich habe das EEG Framework deinstalliert – sind die Daten weg? | Nur wenn Sie beim Entfernen „Auch alle lokalen Daten löschen“ angekreuzt und die zweite Rückfrage bestätigt haben. Sonst liegt der Datenordner noch da, und eine neue Installation findet alles wieder. |
| Der Proband hat sich vertippt. | Unter *Sitzungen* in der Zeile im Menü **⋯** *Antworten ansehen und ändern* wählen und die Antwort ändern – oder per Import im Modus *Überschreiben* (Recht *Sitzungen: Bearbeiten*). |
| Die App hat die falsche Sprache. | Mit dem Sprachknopf oben rechts wechseln (*Deutsch* / *English*, auch auf der Anmeldeseite); das Konto merkt sie sich. Startseite und neue Konten beginnen in der Sprache, die bei der Installation gewählt wurde – zum Ändern die Setup-Datei noch einmal ausführen. |

## Glossar

Die Wörter der App in einfachen Worten, nach dem Alphabet. Im Hilfe-Menü (**?**) öffnet *Begriffe erklärt* dieses
Kapitel neben der Seite.

| Begriff | Bedeutung |
|---|---|
| Add-on | eigener Baustein als HTML-Datei, z. B. eine Reaktionszeit-Aufgabe |
| Analyse-Baukasten | Seite, auf der man Auswertungen aus Bausteinen zusammenstellt – wie ein Rezept, mit einer Vorschau unter jedem Schritt |
| Antwortdatei | die Datei, die ein Fragebogen für zu Hause am Ende erzeugt (`Antwort_….json`); der Proband schickt sie per E-Mail zurück |
| Baustein | ein Element einer Seite: ein Text, ein Fragebogen, ein Dokument mit Lesebestätigung, das Geräte-Setup … |
| Bericht | Zusammenfassung einer Sitzung zum Ansehen und Ausdrucken; als PDF: Strg+P → „Als PDF speichern“ |
| BIDS | verbreitete Ordnerstruktur für Daten aus der Hirnforschung; der Export kann sie auf Wunsch erzeugen |
| Biosignal-Art | was neben dem EEG gemessen wird, z. B. Herzfrequenz in Schlägen pro Minute |
| CSV | einfache Tabellendatei, die Excel, SPSS, JASP, R und Python lesen |
| Download-Ordner | der Ordner, in den der Browser heruntergeladene Dateien legt – meist „Downloads“ |
| EEG-Kanal | eine Elektrodenposition am Kopf, z. B. Cz; ein Gerät misst mehrere Kanäle gleichzeitig |
| Engine | kleines Hilfsprogramm am Laborrechner, sendet Marker und stellt LSL bereit; startet mit der App |
| Export | Antworten vieler Sitzungen als eine Datei speichern (CSV oder ZIP), z. B. für Excel, SPSS oder R |
| Formular | Liste von Fragen in fester Reihenfolge; als Baustein „Fragebogen“ erscheint es in einer Sitzung |
| Frage | eine einzelne Frage mit ihrem Typ: Text, Zahl, Skala, Auswahl, Datum … |
| Fragebogen für zu Hause | Datei mit dem Fragebogen eines Termins für die E-Mail; der Proband füllt sie im Browser aus, ohne Konto und ohne Internet |
| Frequenzband | Bereich von Hirnwellen, z. B. Alpha 8–13 Hz |
| Gerätemodell | ein Gerätetyp, z. B. das Unicorn, mit seinen Kanälen und Standard-Einstellungen |
| Gruppe | Studienarm, z. B. „Kontrolle“ und „Intervention“; durchläuft ihre Termine in fester Reihenfolge |
| Kategorie | Etikett zum Ordnen von Einträgen, z. B. „Pilot“; jede Art von Eintrag hat ihre eigene Liste |
| Kennung | das Kürzel eines Probanden, z. B. `P-001`; in Exporten steht nur die Kennung, nie der Name |
| LabRecorder | kostenloses Programm, das EEG, Marker und Smartwatch zusammen in einer XDF-Datei aufzeichnet |
| Labor-Listen | was für alle Studien gilt: Standorte, Geräte, Kanäle, Frequenzbänder, Biosignal-Arten und Kategorien |
| Lernpfad | die Rundgänge zum Mitmachen (**?** → *Rundgänge*); ihre Einträge (Namen „Lernpfad …“) entfernt dort *Lernpfad aufräumen* |
| LSL / XDF | Lab Streaming Layer: gemeinsame Zeitbasis für EEG, Marker und Smartwatch; XDF ist das Dateiformat der Aufnahme |
| Marker | Markierung in der EEG-Aufnahme: ein Name und ein Wert, der festhält, wann genau ein Stimulus begann. Im Labor oft „Trigger“ genannt – so heißt er auch bei der Unicorn (Spalte TRIG) |
| Pflichtformular | Kategorie von Zusatzformularen, die jeder Eintrag einer Tabelle haben soll |
| Playlist | Reihenfolge von Stimuli für die Präsentation |
| Präsentation | zeigt die Stimuli einer Playlist und sendet dabei die Marker an die Aufnahme |
| Proband | die Person, die an der Studie teilnimmt |
| Probandenmodus | gesperrtes Fenster, in dem der Proband nur seine Sitzung sieht; Verlassen nur mit PIN oder Passwort |
| Rolle | legt fest, was ein Konto darf, z. B. „Versuchsleitung“ |
| Rundgang | geführte Erklärung in der App (**?**), die auf die echten Knöpfe zeigt |
| Schnellsuche | Lupe oben oder Strg+K: findet Seiten, Studien, Probanden und Geräte |
| Seite | fasst Bausteine zusammen; was der Proband auf einmal vor sich sieht |
| Sicherung | Kopie aller Daten als ZIP-Datei, um nach einem Fehler alles wiederherzustellen |
| Sitzung | ein Termin eines Probanden: einmal gestartet, Seite für Seite ausgefüllt, abgeschlossen |
| Standort | Raum oder Labor, in dem gemessen wird |
| Stimulus | ein Bild, Ton, Video oder eine Aufgabe, die dem Probanden gezeigt wird |
| Studie | Ihr Forschungsvorhaben in der App: Gruppen, Termine, Probanden, Geräte |
| Studienrolle | Rechte nur für eine Studie, z. B. „Versuchsleitung nur in Studie A“ |
| Termin | die Folge von Seiten, die ein Proband an einem Stück durchläuft, z. B. „Vorgespräch“, „Messung A“; jede Gruppe durchläuft ihre Termine in fester Reihenfolge |
| Trigger | anderer Name für Marker (siehe dort) |
| Übungsstudie | persönliche Studie der Rundgänge, wird beim Löschen vollständig entfernt |
| Vorlage | fertiger Fragebogen, Text, Satz Marker, fertige Aufgabe oder ganzes Experiment zum Übernehmen (**Aus Vorlage …** auf der jeweiligen Seite, Experimente unter *Termine*) |
| Wegweiser | Karte auf der Startseite: die Schritte einer Studie mit ihrem Stand und dem nächsten Schritt |
| Zusatzangaben | die ausgefüllten Zusatzformulare eines Eintrags, z. B. die Händigkeit eines Probanden |
| Zusatzformular | Formular mit weiteren Angaben zu einem Eintrag, z. B. „Händigkeit“ am Probanden; welche Einträge eines bekommen, steht unter *Fragebögen → Zusatzformulare* |
