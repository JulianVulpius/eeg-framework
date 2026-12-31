import { PERCENT_OF_MAX_EXAMPLE, RECORDING_EXAMPLE, RECORDING_EXAMPLE_PYTHON } from './analysis/index.js'
import { addonIn } from './inLanguage'
import { sampleWords } from '@/utils/addons/sampleRecording'

const NUMBER = (key, de, en) => ({ key, de, en, type: 'number' })
const TEXT = (key, de, en) => ({ key, de, en, type: 'text' })

export const RECORDING_TEMPLATES = [
  {
    id: 'heart', signal: 'pulse', icon: 'heart',
    columns: [TEXT('section', 'Abschnitt', 'Section'), NUMBER('mean_bpm', 'Puls (Mittelwert)', 'Heart rate (mean)'),
      NUMBER('sd_bpm', 'Puls (Streuung)', 'Heart rate (spread)'),
      NUMBER('rmssd_ms', 'RMSSD (ms)', 'RMSSD (ms)'), NUMBER('beats', 'Messwerte', 'Values')],
    check: { column: 'mean_bpm', word: 'task', expected: 90, tolerance: 2, unit: 'bpm' }
  },
  {
    id: 'bands', signal: 'eeg', icon: 'waves',
    columns: [TEXT('channel', 'Kanal', 'Channel'), NUMBER('theta_uv2', 'Theta 4 bis 8 Hz (µV²)', 'Theta 4 to 8 Hz (µV²)'),
      NUMBER('alpha_uv2', 'Alpha 8 bis 13 Hz (µV²)', 'Alpha 8 to 13 Hz (µV²)'),
      NUMBER('beta_uv2', 'Beta 13 bis 30 Hz (µV²)', 'Beta 13 to 30 Hz (µV²)')],
    check: { column: 'alpha_uv2', match: 'Oz', expected: 18, tolerance: 4, unit: 'µV²' }
  },
  {
    id: 'response', signal: 'eeg', icon: 'chartLine',
    columns: [TEXT('marker', 'Marker', 'Marker'), TEXT('channel', 'Kanal', 'Channel'),
      NUMBER('latency_ms', 'Höchster Ausschlag nach (ms)', 'Highest peak after (ms)'),
      NUMBER('amplitude_uv', 'Ausschlag (µV)', 'Amplitude (µV)'), NUMBER('n', 'Gemittelte Marker', 'Averaged markers')],
    check: { column: 'latency_ms', word: 'target', match: 'Pz', expected: 300, tolerance: 30, unit: 'ms' }
  },
  {
    id: 'quality', signal: 'eeg', icon: 'eye',
    columns: [TEXT('channel', 'Kanal', 'Channel'), TEXT('rating', 'Bewertung', 'Rating'), NUMBER('hum_uv', 'Netzbrummen (µV)', 'Mains hum (µV)'),
      NUMBER('sd_uv', 'Schwankung (µV)', 'Spread (µV)')],
    check: { column: 'hum_uv', match: 'C4', expected: 45, tolerance: 5, unit: 'µV' }
  },
  { id: 'free', signal: 'any', icon: 'pencil', columns: [], check: null }
]

export const recordingTemplate = (id) =>
  RECORDING_TEMPLATES.find((template) => template.id === id) || RECORDING_TEMPLATES[RECORDING_TEMPLATES.length - 1]

const isEnglish = (language) => String(language || '').toLowerCase().startsWith('en')
const plain = (value) => String(value ?? '').trim().toLowerCase()

export function checkAgainstSample (template, table, language) {
  const check = template?.check
  if (!check || !table?.columns.some(column => column.key === check.column)) return null
  let rows = table.rows
  for (const wanted of [check.word ? sampleWords(language)[check.word] : '', check.match].filter(Boolean)) {
    const hits = rows.filter(row => Object.values(row).some(value => plain(value) === plain(wanted)))
    if (hits.length) rows = hits
  }
  const found = rows.map(row => row[check.column]).find(value => typeof value === 'number')
  if (found === undefined) return null
  return { found, expected: check.expected, unit: check.unit, ok: Math.abs(found - check.expected) <= check.tolerance }
}

const JS_SKELETON = `<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<title>NAME DES ADD-ONS</title>
<script type="application/json" id="eeg-analysis">
{
  "name": "NAME DES ADD-ONS",
  "description": "Ein Satz: was das Add-on auswertet.",
  "kind": "recording",
  "signal": "eeg",
  "settings": [
    {"key": "ziel", "label": "Marker", "type": "marker", "default": "Ziel"}
  ]
}
</script>
</head>
<body>
<p>Dieses Add-on rechnet im Hintergrund und zeigt nichts an.</p>
<script>
eeg.analysis(function (input) {
  var r = input.recording
  // HIER: rechnen
  return { columns: [{ key: 'wert', label: 'Wert', type: 'number' }], rows: [{ wert: 1 }] }
})
</script>
</body>
</html>`

const extraEntry = { recording: '\n  "signal": "eeg",', source: '\n  "accept": ".txt",' }
const firstArgument = { recording: 'recording', step: 'table', source: 'files' }

const pythonSkeleton = (kind) => `<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<title>NAME DES ADD-ONS</title>
<script type="application/json" id="eeg-analysis">
{
  "name": "NAME DES ADD-ONS",
  "description": "Ein Satz: was das Add-on rechnet.",
  "kind": "${kind}",${extraEntry[kind] || ''}
  "language": "python",
  "libraries": ["numpy"],
  "settings": []
}
</script>
</head>
<body>
<p>Dieses Add-on rechnet im Hintergrund und zeigt nichts an.</p>
<script type="text/python">
import numpy as np


def analyse(${firstArgument[kind]}, settings):
    # HIER: rechnen
    return {'columns': [{'key': 'wert', 'label': 'Wert', 'type': 'number'}], 'rows': [{'wert': 1}]}
</script>
</body>
</html>`

const RULES = {
  de: {
    start: 'Du bist ein sorgfältiger Programmierer mit Erfahrung in der Auswertung von EEG- und Pulsdaten. Schreibe EINE vollständige HTML-Datei für ein Add-on des ' +
      'Analysebaukastens der Studien-App „EEG Framework“. Die Datei läuft abgeschottet im Hintergrund, ohne Internet und ohne sichtbare Seite.',
    general: python => `1. Antworte NUR mit dem Code der Datei, von <!DOCTYPE html> bis </html>. Kein Text davor oder danach.
2. Alles steht in dieser EINEN Datei. ${python
  ? 'Erlaubt sind nur diese Bibliotheken: numpy, scipy, pandas, matplotlib, scikit-learn, statsmodels, pywavelets, mne, neurokit2. Nichts mit pip installieren.'
    : 'Keine Bibliotheken, keine CDN-Links.'}
3. Verboten, weil gesperrt: Internet${python ? ', Dateien auf der Festplatte, input()'
  : ' (fetch, XMLHttpRequest), document, canvas, localStorage, alert'}. ${python ? 'Diagramme nie mit plt.show() zeigen, sondern zurückgeben.' : ''}
4. Im <head> steht genau ein Block <script type="application/json" id="eeg-analysis"> mit gültigem JSON (doppelte Anführungszeichen, keine Kommentare):`,
    recording: `   - "kind": "recording". Das Add-on wird für JEDE Aufnahme einmal aufgerufen. "signal": "eeg", "pulse" oder "any".
   - "settings": Werte, die man in der App einstellt. "type" ist "integer", "number", "text", "boolean", "choice" (mit "options": [...]), "marker" (die Person wählt einen Marker der Aufnahme) oder "channel" (einen Kanal). "optional": true = darf leer bleiben. Immer mit "default".`,
    step: `   - "kind": "step". Das Add-on bekommt die Tabelle des Bausteins darüber und gibt eine neue zurück.
   - "settings": "type" ist "integer", "number", "text", "boolean", "choice" (mit "options": [...]) oder "column" (die Person wählt eine Spalte; "numbers": true = nur Zahlen, "optional": true = darf leer bleiben). Außer bei "column" immer mit "default".`,
    source: `   - "kind": "source". Das Add-on liest Dateien ein. "accept": ".txt" (oder ".csv" …).
   - "settings": "type" ist "integer", "number", "text", "boolean" oder "choice" (mit "options": [...]). Immer mit "default".`,
    language: '   - "language": "python" und "libraries": [die benutzten Bibliotheken].',
    js: `5. Rufe genau einmal eeg.analysis(function (input) { ... }) auf (eeg ist schon da, nicht selbst anlegen). input.settings.KEY ist der eingestellte Wert. input.recording ist EINE Aufnahme:
   - signal ("eeg" oder "pulse"), srate (Abtastrate in Hz; 0 = unregelmäßig, so ist es beim Puls), unit ("µV" beim EEG), duration (Sekunden)
   - channels: Namen der Kanäle, z. B. ["Fz", "C3", "Cz", "C4", "Pz", "PO7", "Oz", "PO8"]; beim Puls "heart_rate" (Schläge pro Minute) und, wenn das Gerät es sendet, "rr_interval" (Abstand zum vorigen Schlag in ms)
   - data: pro Kanal ein Float32Array; times: Float64Array mit der Zeit jedes Messwerts in Sekunden seit Beginn
   - markers: [{ time (Sekunden), value ("1"), label ("Ziel") }], nach der Zeit sortiert
   - Helfer: recording.channel("Pz") liefert Werte oder null; recording.markersOf("Ziel") liefert passende Marker; recording.indexAt(sekunden) liefert Position in data; recording.between("Pz", von, bis) liefert Werte dieses Zeitraums`,
    pythonRecording: `5. Definiere genau eine Funktion: def analyse(recording, settings). settings.KEY ist der eingestellte Wert. recording ist EINE Aufnahme:
   - recording.signal ("eeg" oder "pulse"), recording.srate (Abtastrate in Hz; 0 = unregelmäßig, so ist es beim Puls), recording.unit ("µV" beim EEG), recording.duration (Sekunden)
   - recording.channels: Namen der Kanäle, z. B. ["Fz", "C3", "Cz", "C4", "Pz", "PO7", "Oz", "PO8"]; beim Puls "heart_rate" (Schläge pro Minute) und, wenn das Gerät es sendet, "rr_interval" (Abstand zum vorigen Schlag in ms)
   - recording.data: numpy-Array (Kanäle × Messwerte), beim EEG in µV; recording.times: Zeit jedes Messwerts in Sekunden seit Beginn
   - recording.markers: Liste mit .time (Sekunden), .value ("1"), .label ("Ziel"), nach der Zeit sortiert
   - Helfer: recording.channel("Pz") liefert Werte oder None; recording.markers_of("Ziel") liefert passende Marker; recording.index_at(sekunden) liefert Position in data; recording.between("Pz", von, bis) liefert Werte dieses Zeitraums
   - Für MNE immer recording.to_mne() benutzen: Das gibt ein mne.io.Raw zurück, schon in Volt umgerechnet, mit Elektrodenpositionen und den Markern als Annotations. Für Epochen die Ereignisse aus recording.index_at(marker.time) bauen.`,
    pythonStep: `5. Definiere genau eine Funktion: def analyse(table, settings). table ist ein pandas-DataFrame mit der Tabelle darüber; die Spalten heißen nach ihrem key, die lesbaren Namen stehen in table.attrs["labels"]. settings.KEY ist der eingestellte Wert; bei "column" der key der gewählten Spalte.`,
    pythonSource: `5. Definiere genau eine Funktion: def analyse(files, settings). files ist eine Liste der gewählten Dateien mit .name und .text (Inhalt als Text). settings.KEY ist der eingestellte Wert.`,
    result: python => `6. Rückgabe: ${python ? "ein pandas-DataFrame oder ein dict {'columns': [{'key', 'label', 'type'}], 'rows': [ {...} ], 'warnings': ['…']}" : '{ columns: [{ key, label, type }], rows: [ {...} ], warnings: ["…"] }'}. "type" ist "number" oder "text"; key nur Buchstaben, Ziffern und _; Zahlen als echte Zahlen, fehlende Werte als ${python ? 'None' : 'null'}. Fasse zusammen: wenige Zeilen, keine Rohdaten.
   - Freiwillig ein Diagramm, das die App zeichnet: chart: { kind: "line" oder "bar", title, x: [...], xLabel, yLabel, series: [{ label, values: [so viele wie x] }] }, höchstens 2000 Punkte und 8 Reihen.
   - Freiwillig eigene Bilder: ${python ? "'pictures': [('Name des Bildes', figure)] mit matplotlib-Figuren"
     : 'pictures: [{ name: "…", svg: "<svg …>…</svg>" }]'}.
   - Freiwillig weitere Tabellen: ${python ? "'tables': {'Name': DataFrame}" : 'tables: [{ name, columns, rows }]'}.
   - Bei einem Problem: ${python ? 'raise ValueError("verständlicher Satz")' : 'throw new Error("verständlicher Satz")'}. Die App zeigt ihn an.
7. Die App ergänzt Proband, Gruppe, Termin und Datei selbst. Das Add-on kennt sie nicht und fragt nicht danach.
8. Rechne fachlich sauber und schreibe die Methode als kurzen Kommentar dazu (Filter, Fenster, Baseline, Einheiten). Rechne nicht mit Abschnitten, in denen Daten fehlen. Leere Werte überspringen, nicht als 0 zählen.
9. Einfacher, gut lesbarer Code. Im Zweifel eng an das Beispiel unten halten.`,
    resultOther: () => `6. Rückgabe: ein pandas-DataFrame oder ein dict {'columns': [{'key', 'label', 'type'}], 'rows': [ {...} ], 'warnings': ['…']}. "type" ist "number" oder "text"; key nur Buchstaben, Ziffern und _; fehlende Werte als None.
   - Freiwillig 'pictures': [('Name des Bildes', figure)] mit matplotlib-Figuren und 'tables': {'Name': DataFrame} für weitere Tabellen.
   - Bei einem Problem: raise ValueError("verständlicher Satz"). Die App zeigt ihn an.
7. Zahlen mit Komma ("2,5") vor dem Rechnen in Punkt umwandeln. Leere Werte überspringen, nicht als 0 zählen.
8. Einfacher, gut lesbarer Code mit kurzen Kommentaren.`,
    heads: ['## 1. Das soll das Add-on tun', '## 2. Regeln: bitte ALLE einhalten', '## 3. Vorlage: genau so aufbauen',
      '## 4. Vollständiges Beispiel („Reaktion auf Marker“)'],
    headOther: '## 4. Beispiel in JavaScript, nur für den Aufbau der Datei („Prozent vom Maximum“)',
    columns: 'Gib genau diese Spalten zurück (weitere dürfen folgen), damit die App das Ergebnis prüfen kann:',
    end: 'Antworte jetzt nur mit der vollständigen HTML-Datei für das Add-on aus Abschnitt 1.',
    wish: '<<< HIER IN NORMALEN WORTEN BESCHREIBEN: Was soll aus jeder Aufnahme ausgerechnet werden? Welche Marker sind wichtig? Welche Spalten soll die Ergebnistabelle haben? >>>'
  },
  en: {
    start: 'You are a careful programmer with experience in analysing EEG and heart rate data. Write ONE complete HTML file for an add-on of the analysis builder of the study ' +
      'app "EEG Framework". The file runs sealed off in the background, without internet and without a visible page.',
    general: python => `1. Answer ONLY with the code of the file, from <!DOCTYPE html> to </html>. No text before or after it.
2. Everything is in this ONE file. ${python
  ? 'Only these libraries are allowed: numpy, scipy, pandas, matplotlib, scikit-learn, statsmodels, pywavelets, mne, neurokit2. Install nothing with pip.'
    : 'No libraries, no CDN links.'}
3. Forbidden, because it is blocked: internet${python ? ', files on the disk, input()'
  : ' (fetch, XMLHttpRequest), document, canvas, localStorage, alert'}. ${python ? 'Never show charts with plt.show(), return them.' : ''}
4. The <head> contains exactly one block <script type="application/json" id="eeg-analysis"> with valid JSON (double quotes, no comments):`,
    recording: `   - "kind": "recording". The add-on is called once for EVERY recording. "signal": "eeg", "pulse" or "any".
   - "settings": values set in the app. "type" is "integer", "number", "text", "boolean", "choice" (with "options": [...]), "marker" (the person chooses a marker of the recording) or "channel" (a channel). "optional": true = may stay empty. Always with "default".`,
    step: `   - "kind": "step". The add-on gets the table of the block above and returns a new one.
   - "settings": "type" is "integer", "number", "text", "boolean", "choice" (with "options": [...]) or "column" (the person chooses a column; "numbers": true = only numbers, "optional": true = may stay empty). Except for "column" always with "default".`,
    source: `   - "kind": "source". The add-on reads files. "accept": ".txt" (or ".csv" ...).
   - "settings": "type" is "integer", "number", "text", "boolean" or "choice" (with "options": [...]). Always with "default".`,
    language: '   - "language": "python" and "libraries": [the libraries used].',
    js: `5. Call eeg.analysis(function (input) { ... }) exactly once (eeg is already there, do not create it). input.settings.KEY is the value set. input.recording is ONE recording:
   - signal ("eeg" or "pulse"), srate (sampling rate in Hz; 0 = irregular, as with heart rate), unit ("µV" for EEG), duration (seconds)
   - channels: names of the channels, e.g. ["Fz", "C3", "Cz", "C4", "Pz", "PO7", "Oz", "PO8"]; for heart rate "heart_rate" (beats per minute) and, if the device sends it, "rr_interval" (distance to the previous beat in ms)
   - data: one Float32Array per channel; times: Float64Array with the time of every value in seconds since the start
   - markers: [{ time (seconds), value ("1"), label ("Target") }], sorted by time
   - helpers: recording.channel("Pz") gives values or null; recording.markersOf("Target") gives matching markers; recording.indexAt(seconds) gives the position in data; recording.between("Pz", from, to) gives the values of this period`,
    pythonRecording: `5. Define exactly one function: def analyse(recording, settings). settings.KEY is the value set. recording is ONE recording:
   - recording.signal ("eeg" or "pulse"), recording.srate (sampling rate in Hz; 0 = irregular, as with heart rate), recording.unit ("µV" for EEG), recording.duration (seconds)
   - recording.channels: names of the channels, e.g. ["Fz", "C3", "Cz", "C4", "Pz", "PO7", "Oz", "PO8"]; for heart rate "heart_rate" (beats per minute) and, if the device sends it, "rr_interval" (distance to the previous beat in ms)
   - recording.data: numpy array (channels x values), for EEG in µV; recording.times: time of every value in seconds since the start
   - recording.markers: list with .time (seconds), .value ("1"), .label ("Target"), sorted by time
   - helpers: recording.channel("Pz") gives values or None; recording.markers_of("Target") gives matching markers; recording.index_at(seconds) gives the position in data; recording.between("Pz", start, end) gives the values of this period
   - For MNE always use recording.to_mne(): it returns an mne.io.Raw, already converted to volts, with electrode positions and the markers as annotations. For epochs build the events from recording.index_at(marker.time).`,
    pythonStep: `5. Define exactly one function: def analyse(table, settings). table is a pandas DataFrame with the table above; the columns are named by their key, the readable names are in table.attrs["labels"]. settings.KEY is the value set; for "column" the key of the chosen column.`,
    pythonSource: `5. Define exactly one function: def analyse(files, settings). files is a list of the chosen files with .name and .text (content as text). settings.KEY is the value set.`,
    result: python => `6. Return: ${python ? "a pandas DataFrame or a dict {'columns': [{'key', 'label', 'type'}], 'rows': [ {...} ], 'warnings': ['...']}" : '{ columns: [{ key, label, type }], rows: [ {...} ], warnings: ["..."] }'}. "type" is "number" or "text"; key only letters, digits and _; numbers as real numbers, missing values as ${python ? 'None' : 'null'}. Summarise: few rows, no raw data.
   - Optionally a chart that the app draws: chart: { kind: "line" or "bar", title, x: [...], xLabel, yLabel, series: [{ label, values: [as many as x] }] }, at most 2000 points and 8 series.
   - Optionally own pictures: ${python ? "'pictures': [('name of the picture', figure)] with matplotlib figures"
     : 'pictures: [{ name: "...", svg: "<svg ...>...</svg>" }]'}.
   - Optionally further tables: ${python ? "'tables': {'name': DataFrame}" : 'tables: [{ name, columns, rows }]'}.
   - On a problem: ${python ? 'raise ValueError("an understandable sentence")' : 'throw new Error("an understandable sentence")'}. The app shows it.
7. The app adds subject, group, appointment and file itself. The add-on does not know them and does not ask for them.
8. Calculate soundly and state the method in a short comment (filter, window, baseline, units). Do not use sections in which data is missing. Skip empty values, do not count them as 0.
9. Simple, readable code. When in doubt, stay close to the example below.`,
    resultOther: () => `6. Return: a pandas DataFrame or a dict {'columns': [{'key', 'label', 'type'}], 'rows': [ {...} ], 'warnings': ['...']}. "type" is "number" or "text"; key only letters, digits and _; missing values as None.
   - Optionally 'pictures': [('name of the picture', figure)] with matplotlib figures and 'tables': {'name': DataFrame} for further tables.
   - On a problem: raise ValueError("an understandable sentence"). The app shows it.
7. Turn numbers with a decimal comma ("2,5") into a point before calculating. Skip empty values, do not count them as 0.
8. Simple, readable code with short comments.`,
    heads: ['## 1. What the add-on should do', '## 2. Rules: please follow ALL of them', '## 3. Template: build it exactly like this',
      '## 4. Complete example ("Response to markers")'],
    headOther: '## 4. Example in JavaScript, only for the structure of the file ("Percent of the maximum")',
    columns: 'Return exactly these columns (more may follow), so that the app can check the result:',
    end: 'Now answer only with the complete HTML file for the add-on of section 1.',
    wish: '<<< DESCRIBE HERE IN PLAIN WORDS: What should be calculated from every recording? Which markers matter? Which columns should the result table have? >>>'
  }
}

const taskOf = (wish, chosen, words, isEnglishText) => {
  const task = [String(wish || '').trim() || words.wish]
  if (chosen?.columns.length) {
    task.push('', words.columns, ...chosen.columns.map(({ key, en, de, type }) => `- "${key}" (${isEnglishText ? en : de}, ${type})`))
  }
  if (chosen && chosen.signal !== 'any') task.push('', `"kind": "recording", "signal": "${chosen.signal}"`)
  return task
}
const callOf = (kind, words, python) => (
  python ? { recording: words.pythonRecording, step: words.pythonStep, source: words.pythonSource }[kind] : words.js)
const exampleFor = (isRecording, python) => {
  if (!isRecording) return PERCENT_OF_MAX_EXAMPLE
  return python ? RECORDING_EXAMPLE_PYTHON : RECORDING_EXAMPLE
}

export function buildRecordingTemplate (wish = '', { language = 'de', python = false, template = 'free', kind = 'recording' } = {}) {
  const isEnglishText = isEnglish(language)
  const words = isEnglishText ? RULES.en : RULES.de
  const isRecording = kind === 'recording'
  const chosen = isRecording ? recordingTemplate(template) : null
  const rules = [words.general(python), words[kind], ...(python ? [words.language] : []), callOf(kind, words, python)]
  return [
    words.start, '',
    words.heads[0], ...taskOf(wish, chosen, words, isEnglishText), '',
    words.heads[1], ...rules, isRecording ? words.result(python) : words.resultOther(), '',
    words.heads[2], addonIn(python ? pythonSkeleton(kind) : JS_SKELETON, language), '',
    isRecording ? words.heads[3] : words.headOther, addonIn(exampleFor(isRecording, python), language).trim(), '',
    words.end
  ].join('\n')
}
