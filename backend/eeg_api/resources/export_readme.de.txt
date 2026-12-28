EEG Framework - Export der Sitzungen
Erstellt: {created}

Sitzungen: {sessions}   Probanden: {subjects}   Antworten: {answers}
Geräte-Setups: {device_setups}   Dateien: {files}   Biosignalmesswerte: {biosignal_samples}

Zuerst ansehen: codebook.{ending} erklärt jede Spalte mit Frage, möglichen Werten und der Bedeutung leerer Felder.

sessions_wide.{ending}   eine Zeile je Sitzung, eine Spalte je Frage. Für den Vergleich von Gruppen.
subjects_wide.{ending}   eine Zeile je Proband, die Antworten aller Termine nebeneinander. Für den Vergleich
                     derselben Personen in SPSS und JASP.
answers_long.{ending}    eine Zeile je Antwort. Zum Weiterverarbeiten in R oder Python.
devices.{ending}         Geräte-Setups mit Kanalqualität und Einstellungen.
files.{ending}           alle Aufnahmen. path_in_zip nennt den Platz im Ordner files.
biosignals.csv       jeder Messwert der App (z. B. Herzfrequenz), eine Zeile je Wert.
markers.csv          Protokoll der Präsentationen mit allen Markern. lsl_time ist die Zeit desselben Markers in
                     der XDF-Datei. timestamp und client_time laufen nach der Uhr des Laborrechners und lassen
                     sich direkt vergleichen, je nach Gerät auf etwa 10 bis 100 ms genau.
files/               die Aufnahmen, nach Proband und Termin.
analysis/            nur bei LSL-Aufnahmen (XDF): Skript für Mittelwerte zwischen den Markern, siehe
                     analysis/README.txt.

CSV-Dateien: Trennzeichen „{delimiter}“, Dezimalzeichen „{decimal}“, UTF-8.
Beginnt ein Text in einer Tabelle wie eine Formel (=, +, -, @), steht in CSV-Dateien ein Apostroph davor.
Namen und Geburtsdatum stehen nicht in den Tabellen. Aufnahmen und Notizen können Namen enthalten, prüfen Sie sie
vor einer Weitergabe.
