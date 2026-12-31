import { PERCENT_OF_MAX_EXAMPLE } from './analysis/index.js'
import { addonIn } from './inLanguage'

const ANALYSIS_WISH_PLACEHOLDER = '<<< HIER IN NORMALEN WORTEN BESCHREIBEN: Was soll das Add-on rechnen? ' +
  'Liest es Dateien ein (welche, wie sehen sie aus?) oder bekommt es die Tabelle des Bausteins darüber? ' +
  'Welche Spalten soll die Ergebnistabelle haben? >>>'
const ANALYSIS_WISH_PLACEHOLDER_EN = '<<< DESCRIBE HERE IN PLAIN WORDS: What should the add-on calculate? ' +
  'Does it read files (which ones, what do they look like?) or does it get the table of the block above? ' +
  'Which columns should the result table have? >>>'

const ANALYSIS_SKELETON = `<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<title>NAME DES ADD-ONS</title>
<script type="application/json" id="eeg-analysis">
{
  "name": "NAME DES ADD-ONS",
  "description": "Ein Satz: was das Add-on rechnet.",
  "kind": "step",
  "settings": [
    {"key": "spalte", "label": "Welche Spalte?", "type": "column", "numbers": true},
    {"key": "faktor", "label": "Faktor", "type": "number", "default": 1}
  ]
}
</script>
</head>
<body>
<p>Dieses Add-on rechnet im Hintergrund und zeigt nichts an.</p>
<script>
eeg.analysis(function (input) {
  // input.table = { columns: [{ key, label, type }], rows: [{ key: wert }] }  (bei "kind": "step")
  // input.files = [{ name, text }]                                            (bei "kind": "source")
  // input.settings = die eingestellten Werte, z. B. input.settings.spalte
  var table = input.table
  var rows = table.rows.map(function (row) {
    var copy = Object.assign({}, row)
    // HIER: rechnen, z. B. copy.ergebnis = row[input.settings.spalte] * input.settings.faktor
    return copy
  })
  return {
    columns: table.columns.concat([{ key: 'ergebnis', label: 'Ergebnis', type: 'number' }]),
    rows: rows
  }
})
</script>
</body>
</html>`

const RULES = `## 2. Regeln: bitte ALLE einhalten
1. Antworte NUR mit dem Code der Datei, von <!DOCTYPE html> bis </html>. Kein Text davor oder danach.
2. Alles steht in dieser EINEN Datei. Keine Bibliotheken, keine CDN-Links, nichts aus dem Internet.
3. Verboten, weil im geschützten Rahmen gesperrt: fetch, XMLHttpRequest, WebSocket, localStorage, sessionStorage, Cookies, alert, confirm, prompt. Keine Endlosschleifen.
4. Im <head> steht genau ein Block <script type="application/json" id="eeg-analysis"> mit gültigem JSON (doppelte Anführungszeichen, keine Kommentare, kein Komma nach dem letzten Eintrag):
   - "name": Name des Add-ons. "description": ein Satz.
   - "kind": "source", wenn das Add-on DATEIEN einliest (z. B. Messdateien eines anderen Programms), dann auch "accept": ".txt" (oder ".csv" …); sonst "step": es bekommt die Tabelle des Bausteins darüber und gibt eine neue Tabelle zurück.
   - "settings": Werte, die man in der App einstellt. "type" ist "integer", "number", "text", "boolean", "choice" (mit "options": [...]) oder "column" (die Person wählt eine Spalte der Tabelle; "numbers": true = nur Spalten mit Zahlen, "optional": true = darf leer bleiben). Außer bei "column" immer mit "default".
5. Die App stellt das Objekt eeg bereit (NICHT selbst anlegen). Rufe genau einmal eeg.analysis(function (input) { ... }) auf. Die Funktion bekommt input und gibt die Ergebnistabelle zurück (auch ein Promise ist erlaubt):
   - input.table = { columns: [{ key, label, type }], rows: [ { key: wert, ... } ] }: die Tabelle darüber (bei "step")
   - input.files = [ { name, text } ]: die gewählten Dateien als Text (bei "source"; es können mehrere sein)
   - input.settings.KEY: der eingestellte Wert; bei "column" der key der gewählten Spalte
   - Rückgabe: { columns: [{ key, label, type }], rows: [ ... ], warnings: ["…"] }. "type" ist "number" oder "text"; key nur Buchstaben, Ziffern und _; Zahlen als echte Zahlen (nicht als Text); höchstens 5000 Zeilen bei "source".
   - Nur wenn ein Diagramm gewünscht ist, zusätzlich in der Rückgabe: chart: { kind: "line" oder "bar", title: "…", x: [Beschriftungen der x-Achse], xLabel: "…", yLabel: "…", series: [{ label: "…", values: [Zahlen, so viele wie x] }] }, höchstens 2000 Punkte und 8 Reihen (lange Messreihen vorher verdichten). Die App zeichnet das Diagramm; das Add-on zeichnet NIE selbst (kein canvas, kein svg).
   - Bei einem Problem: throw new Error("verständlicher Satz"). Die App zeigt ihn an.
6. Zahlen mit Komma ("2,5") vor dem Rechnen in Punkt umwandeln. Leere Werte überspringen, nicht als 0 zählen.
7. Einfacher, gut lesbarer Code mit kurzen deutschen Kommentaren. Im Zweifel eng an das Beispiel unten halten.`

const RULES_EN = `## 2. Rules: please follow ALL of them
1. Answer ONLY with the code of the file, from <!DOCTYPE html> to </html>. No text before or after it.
2. Everything is in this ONE file. No libraries, no CDN links, nothing from the internet.
3. Forbidden, because the protected frame blocks them: fetch, XMLHttpRequest, WebSocket, localStorage, sessionStorage, cookies, alert, confirm, prompt. No endless loops.
4. The <head> contains exactly one block <script type="application/json" id="eeg-analysis"> with valid JSON (double quotes, no comments, no comma after the last entry):
   - "name": name of the add-on. "description": one sentence.
   - "kind": "source" if the add-on reads FILES (e.g. measurement files of another program), then also "accept": ".txt" (or ".csv" …); otherwise "step": it gets the table of the block above and returns a new table.
   - "settings": values set in the app. "type" is "integer", "number", "text", "boolean", "choice" (with "options": [...]) or "column" (the person chooses a column of the table; "numbers": true = only columns with numbers, "optional": true = may stay empty). Except for "column" always with "default".
5. The app provides the object eeg (do NOT create it). Call eeg.analysis(function (input) { ... }) exactly once. The function gets input and returns the result table (a Promise is allowed too):
   - input.table = { columns: [{ key, label, type }], rows: [ { key: value, ... } ] }: the table above (for "step")
   - input.files = [ { name, text } ]: the chosen files as text (for "source"; there can be several)
   - input.settings.KEY: the value set; for "column" the key of the chosen column
   - return: { columns: [{ key, label, type }], rows: [ ... ], warnings: ["…"] }. "type" is "number" or "text"; key only letters, digits and _; numbers as real numbers (not as text); at most 5000 rows for "source".
   - Only if a chart is wanted, additionally in the return value: chart: { kind: "line" or "bar", title: "…", x: [labels of the x axis], xLabel: "…", yLabel: "…", series: [{ label: "…", values: [numbers, as many as x] }] }, at most 2000 points and 8 series (thin out long recordings first). The app draws the chart; the add-on NEVER draws itself (no canvas, no svg).
   - On a problem: throw new Error("an understandable sentence"). The app shows it.
6. Turn numbers with a decimal comma ("2,5") into a point before calculating. Skip empty values, do not count them as 0.
7. Simple, readable code with short comments. When in doubt, stay close to the example below.`

export function buildAnalysisTemplate (wish = '', language = 'de') {
  const english = String(language).toLowerCase().startsWith('en')
  return [
    english
      ? 'You are a careful programmer. Write ONE complete HTML file for an add-on of the analysis builder of the study app ' +
        '"EEG Framework". The file runs in a sealed-off frame without internet and talks to the app only through the object eeg.'
      : 'Du bist ein sorgfältiger Programmierer. Schreibe EINE vollständige HTML-Datei für ein Add-on des Analysebaukastens ' +
        'der Studien-App „EEG Framework“. Die Datei läuft in einem abgeschotteten Rahmen ohne Internet und spricht mit der App ' +
        'nur über das Objekt eeg.',
    '',
    english ? '## 1. What the add-on should do' : '## 1. Das soll das Add-on tun',
    String(wish || '').trim() || (english ? ANALYSIS_WISH_PLACEHOLDER_EN : ANALYSIS_WISH_PLACEHOLDER),
    '',
    english ? RULES_EN : RULES,
    '',
    english ? '## 3. Template: build it exactly like this' : '## 3. Vorlage: genau so aufbauen',
    addonIn(ANALYSIS_SKELETON, language),
    '',
    english ? '## 4. Complete example ("Percent of the maximum")' : '## 4. Vollständiges Beispiel („Prozent vom Maximum“)',
    addonIn(PERCENT_OF_MAX_EXAMPLE, language).trim(),
    '',
    english ? 'Now answer only with the complete HTML file for the add-on of section 1.'
      : 'Antworte jetzt nur mit der vollständigen HTML-Datei für das Add-on aus Abschnitt 1.'
  ].join('\n')
}
