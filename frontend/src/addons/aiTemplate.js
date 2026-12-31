import { REACTION_TIME_EXAMPLE } from './examples/index.js'
import { addonIn } from './inLanguage'

export const AI_WISH_PLACEHOLDER = '<<< HIER IN NORMALEN WORTEN BESCHREIBEN: Was sieht die Person? Was soll sie tun? ' +
  'Was soll gespeichert werden? Welche EEG-Marker sollen wann gesendet werden? >>>'

export const ADDON_SKELETON = `<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NAME DES BAUSTEINS</title>
<script type="application/json" id="eeg-addon">
{
  "name": "NAME DES BAUSTEINS",
  "description": "Ein Satz: was der Baustein tut.",
  "outputs": [
    {"key": "beispiel_wert", "label": "Beispielwert", "type": "number"}
  ],
  "settings": [
    {"key": "anzahl", "label": "Anzahl Durchgänge", "type": "integer", "default": 10, "min": 1, "max": 100}
  ],
  "triggers": [
    {"code": "1", "label": "Reiz erscheint"}
  ],
  "height": 480
}
</script>
<style>
  html, body { margin: 0; height: 100%; }
  body { font-family: system-ui, Arial, sans-serif; background: #f5f6f8; color: #1d2330;
         display: flex; align-items: center; justify-content: center; }
  .screen { text-align: center; max-width: 640px; padding: 24px; }
  p { font-size: 20px; line-height: 1.5; }
  button { font-size: 20px; padding: 12px 32px; border: 0; border-radius: 10px; background: #2563eb; color: #fff; }
  .hidden { display: none !important; }
</style>
</head>
<body>
  <div id="intro" class="screen">
    <p>Kurze Anleitung für die Person.</p>
    <button id="start" type="button">Start</button>
  </div>
  <div id="task" class="screen hidden">
    <!-- HIER: was während der Aufgabe zu sehen ist -->
  </div>
  <div id="done" class="screen hidden">
    <p>Fertig. Weiter geht es mit dem Knopf unten rechts.</p>
  </div>
<script>
'use strict';
var anzahl = Number(eeg.settings.anzahl) || 10;

document.getElementById('start').addEventListener('click', function () {
  document.getElementById('intro').classList.add('hidden');
  document.getElementById('task').classList.remove('hidden');
  // HIER: die Aufgabe. Im Moment eines Ereignisses z. B.: eeg.trigger('1', 'Reiz erscheint');
});

function fertig() {
  document.getElementById('task').classList.add('hidden');
  document.getElementById('done').classList.remove('hidden');
  eeg.complete({ beispiel_wert: 1.5 });
}
</script>
</body>
</html>`

const RULES = `## 2. Regeln: bitte ALLE einhalten
1. Antworte NUR mit dem Code der Datei, von <!DOCTYPE html> bis </html>. Kein Text davor oder danach, keine Erklärung.
2. Alles steht in dieser EINEN Datei: CSS im <style>-Block, JavaScript im <script>-Block. Keine externen Dateien und keine Bibliotheken: kein jQuery, kein React, keine CDN-Links, keine Google Fonts, keine Bilder aus dem Internet.
3. Verboten, weil im geschützten Rahmen gesperrt: fetch, XMLHttpRequest, WebSocket, localStorage, sessionStorage, Cookies, alert, confirm, prompt und Links auf andere Seiten.
4. Im <head> steht genau ein Block <script type="application/json" id="eeg-addon"> mit gültigem JSON: doppelte Anführungszeichen, keine Kommentare, kein Komma nach dem letzten Eintrag.
   - "name": Name des Bausteins. "description": ein Satz.
   - "outputs": alles, was gespeichert werden soll. "key" nur Buchstaben, Ziffern und _ (z. B. "rt_mean_ms"), "label" ist die Spaltenüberschrift für das Studienteam, "type" ist "number" (Kommazahl), "integer" (ganze Zahl), "text", "boolean" (true/false) oder "json" (Liste oder Objekt, z. B. alle Einzelwerte).
   - "settings": Werte, die das Studienteam später in der App einstellt (z. B. Anzahl Durchgänge). "type" ist "integer", "number", "text", "boolean" oder "choice" (dann mit "options": ["...", "..."]). Immer mit "default".
   - "triggers": EEG-Marker mit kurzem "code" (z. B. "1" oder "11", ohne Leerzeichen) und "label". Leere Liste [], wenn keine Marker gebraucht werden.
   - "height": Höhe in Pixeln (200 bis 1600).
5. Die App stellt das Objekt eeg bereit. Lege es NICHT selbst an (kein "const eeg", kein "var eeg", kein Ersatz zum Testen):
   - eeg.settings.KEY: der eingestellte Wert eines Eintrags aus "settings"
   - eeg.save({ KEY: wert }): Zwischenstand speichern (nur keys aus "outputs")
   - eeg.complete({ KEY: wert }): am Ende GENAU EINMAL aufrufen: speichert die Endergebnisse und meldet „fertig“
   - eeg.trigger("CODE", "Text"): EEG-Marker senden, genau im Moment des Ereignisses (nur Codes aus "triggers")
   - eeg.media: Bilder und Töne, die das Studienteam in der App zuordnet: Liste von { name, type ("image" oder "audio"), url }; url direkt in <img src> oder new Audio(url) verwenden
   - eeg.session: die laufende Nummer der Sitzung (im Testlauf 0); damit kann eine Reihenfolge reihum wechseln (Nummer modulo Anzahl)
   - eeg.log("Text"): Hinweis, der im Testlauf der App angezeigt wird
6. Zeiten mit performance.now() messen (Millisekunden). Zum Warten setTimeout oder requestAnimationFrame verwenden. NIE in einer Schleife warten und keine Endlosschleifen (kein while(true)), sonst friert die Seite ein. Tastatur über document.addEventListener("keydown", ...), für Tablets zusätzlich "pointerdown".
7. Gestaltung: heller Hintergrund, große Schrift (mindestens 20px), Inhalt mittig, alles sichtbar ab 800 × 480 Pixeln. Texte auf Deutsch, in der Anrede der Beschreibung (du oder Sie).
8. Ablauf: zuerst eine kurze Anleitung mit einem Knopf „Start“, dann die Aufgabe, am Ende ein Satz wie „Fertig. Weiter geht es mit dem Knopf unten rechts.“ und eeg.complete(...).
9. Einfacher, gut lesbarer Code mit kurzen deutschen Kommentaren. Im Zweifel eng an das Beispiel unten halten.`

export const AI_WISH_PLACEHOLDER_EN = '<<< DESCRIBE HERE IN PLAIN WORDS: What does the person see? What should they do? ' +
  'What should be saved? Which EEG markers should be sent, and when? >>>'

export const ADDON_SKELETON_EN = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NAME OF THE COMPONENT</title>
<script type="application/json" id="eeg-addon">
{
  "name": "NAME OF THE COMPONENT",
  "description": "One sentence: what the component does.",
  "outputs": [
    {"key": "example_value", "label": "Example value", "type": "number"}
  ],
  "settings": [
    {"key": "count", "label": "Number of trials", "type": "integer", "default": 10, "min": 1, "max": 100}
  ],
  "triggers": [
    {"code": "1", "label": "Stimulus appears"}
  ],
  "height": 480
}
</script>
<style>
  html, body { margin: 0; height: 100%; }
  body { font-family: system-ui, Arial, sans-serif; background: #f5f6f8; color: #1d2330;
         display: flex; align-items: center; justify-content: center; }
  .screen { text-align: center; max-width: 640px; padding: 24px; }
  p { font-size: 20px; line-height: 1.5; }
  button { font-size: 20px; padding: 12px 32px; border: 0; border-radius: 10px; background: #2563eb; color: #fff; }
  .hidden { display: none !important; }
</style>
</head>
<body>
  <div id="intro" class="screen">
    <p>Short instructions for the person.</p>
    <button id="start" type="button">Start</button>
  </div>
  <div id="task" class="screen hidden">
    <!-- HERE: what is shown during the task -->
  </div>
  <div id="done" class="screen hidden">
    <p>Done. Go on with the button at the bottom right.</p>
  </div>
<script>
'use strict';
var count = Number(eeg.settings.count) || 10;

document.getElementById('start').addEventListener('click', function () {
  document.getElementById('intro').classList.add('hidden');
  document.getElementById('task').classList.remove('hidden');
  // HERE: the task. At the moment of an event e.g.: eeg.trigger('1', 'Stimulus appears');
});

function finish() {
  document.getElementById('task').classList.add('hidden');
  document.getElementById('done').classList.remove('hidden');
  eeg.complete({ example_value: 1.5 });
}
</script>
</body>
</html>`

const RULES_EN = `## 2. Rules: please follow ALL of them
1. Answer ONLY with the code of the file, from <!DOCTYPE html> to </html>. No text before or after it, no explanation.
2. Everything is in this ONE file: CSS in the <style> block, JavaScript in the <script> block. No external files and no libraries: no jQuery, no React, no CDN links, no Google Fonts, no images from the internet.
3. Forbidden, because the protected frame blocks them: fetch, XMLHttpRequest, WebSocket, localStorage, sessionStorage, cookies, alert, confirm, prompt and links to other pages.
4. The <head> contains exactly one block <script type="application/json" id="eeg-addon"> with valid JSON: double quotes, no comments, no comma after the last entry.
   - "name": name of the component. "description": one sentence.
   - "outputs": everything that should be saved. "key" only letters, digits and _ (e.g. "rt_mean_ms"), "label" is the column heading for the study team, "type" is "number" (decimal number), "integer" (whole number), "text", "boolean" (true/false) or "json" (list or object, e.g. all single values).
   - "settings": values the study team sets later in the app (e.g. number of trials). "type" is "integer", "number", "text", "boolean" or "choice" (then with "options": ["...", "..."]). Always with "default".
   - "triggers": EEG markers with a short "code" (e.g. "1" or "11", no spaces) and a "label". Empty list [] if no markers are needed.
   - "height": height in pixels (200 to 1600).
5. The app provides the object eeg. Do NOT create it yourself (no "const eeg", no "var eeg", no stand-in for testing):
   - eeg.settings.KEY: the value set for an entry of "settings"
   - eeg.save({ KEY: value }): save an intermediate result (only keys from "outputs")
   - eeg.complete({ KEY: value }): call EXACTLY ONCE at the end: saves the final results and reports "done"
   - eeg.trigger("CODE", "Text"): send an EEG marker exactly at the moment of the event (only codes from "triggers")
   - eeg.media: images and sounds the study team assigns in the app: list of { name, type ("image" or "audio"), url }; use url directly in <img src> or new Audio(url)
   - eeg.session: the running number of the session (0 in a test run); lets an order take turns (number modulo count)
   - eeg.log("Text"): note shown in the test run of the app
6. Measure times with performance.now() (milliseconds). For waiting use setTimeout or requestAnimationFrame. NEVER wait in a loop and no endless loops (no while(true)), otherwise the page freezes. Keyboard via document.addEventListener("keydown", ...), for tablets also "pointerdown".
7. Design: light background, large font (at least 20px), content centred, everything visible from 800 × 480 pixels. Texts in the language of the description above.
8. Flow: first short instructions with a "Start" button, then the task, at the end a sentence like "Done. Go on with the button at the bottom right." and eeg.complete(...).
9. Simple, readable code with short comments. When in doubt, stay close to the example below.`

export function buildAiTemplate (wish = '', language = 'de') {
  if (String(language).toLowerCase().startsWith('en')) {
    return [
      'You are a careful programmer. Write ONE complete HTML file for a component ("add-on") of the study app ' +
        '"EEG Framework". The file runs in a sealed-off frame without internet and talks to the app only through ' +
        'the object eeg.',
      '',
      '## 1. What the component should do',
      String(wish || '').trim() || AI_WISH_PLACEHOLDER_EN,
      '',
      RULES_EN,
      '',
      '## 3. Template: build it exactly like this and only change the marked places',
      ADDON_SKELETON_EN,
      '',
      '## 4. Complete example (reaction time test), for orientation only',
      addonIn(REACTION_TIME_EXAMPLE, language).trim(),
      '',
      'Now answer only with the complete HTML file for the component of section 1.'
    ].join('\n')
  }
  return [
    'Du bist ein sorgfältiger Programmierer. Schreibe EINE vollständige HTML-Datei für einen Baustein („Add-on“) ' +
      'der Studien-App „EEG Framework“. Die Datei läuft in einem abgeschotteten Rahmen ohne Internet und spricht ' +
      'mit der App nur über das Objekt eeg.',
    '',
    '## 1. Das soll der Baustein tun',
    String(wish || '').trim() || AI_WISH_PLACEHOLDER,
    '',
    RULES,
    '',
    '## 3. Vorlage: genau so aufbauen und nur die markierten Stellen ändern',
    ADDON_SKELETON,
    '',
    '## 4. Vollständiges Beispiel (Reaktionstest), nur zur Orientierung',
    REACTION_TIME_EXAMPLE.trim(),
    '',
    'Antworte jetzt nur mit der vollständigen HTML-Datei für den Baustein aus Abschnitt 1.'
  ].join('\n')
}

export function buildCorrectionPrompt (problems, language = 'de') {
  const lines = (problems || []).filter(Boolean).map(problem => `- ${problem}`)
  if (String(language).toLowerCase().startsWith('en')) {
    return [
      'The app "EEG Framework" reports about your file:',
      ...lines,
      '',
      'Please correct the file. Keep following all rules from before and again answer ONLY with the complete ' +
        'HTML file from <!DOCTYPE html> to </html>.'
    ].join('\n')
  }
  return [
    'Die App „EEG Framework“ meldet zu deiner Datei:',
    ...lines,
    '',
    'Bitte korrigiere die Datei. Halte dich weiter an alle Regeln von vorhin und antworte wieder NUR mit der ' +
      'vollständigen HTML-Datei von <!DOCTYPE html> bis </html>.'
  ].join('\n')
}
