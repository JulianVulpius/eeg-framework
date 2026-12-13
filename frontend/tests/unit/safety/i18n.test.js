import { describe, expect, it } from 'vitest'
import { flatten, loadPlainModule, lineOf, parseLocale, read, rel, report, sourceFiles } from './support.js'

const LANGS = ['de', 'en']
const locales = Object.fromEntries(LANGS.map(lang => [lang, parseLocale(lang)]))
const texts = Object.fromEntries(LANGS.map(lang => [lang, locales[lang].data ? flatten(locales[lang].data) : {}]))
const PLACEHOLDER = /\{\s*([A-Za-z_][\w]*)\s*\}/g
const SPECIAL_HELP = 'Geschweifte Klammern { } und das @ haben in Texten eine Sonderbedeutung (Platzhalter, Verweise). ' +
  "Als normales Zeichen so schreiben: {'{'}  {'}'}  {'@'}  - z. B. info{'@'}labor.de"

let compiler = null
try {
  compiler = await import('@intlify/message-compiler')
} catch {
  compiler = null
}

function messageProblems (message) {
  if (compiler?.baseCompile) {
    const errors = []
    try {
      compiler.baseCompile(message, { onError: (error) => errors.push(error.message) })
    } catch (error) {
      errors.push(error.message)
    }
    return errors
  }
  const errors = []
  let depth = 0
  for (const part of message.replace(/\{'[^']*'\}/g, '').split('')) {
    if (part === '{') depth++
    if (part === '}') depth--
    if (depth < 0 || depth > 1) errors.push('Klammer { } nicht passend')
  }
  if (depth !== 0) errors.push('Klammer { } nicht geschlossen')
  if (/\{\s*\}/.test(message.replace(/\{'[^']*'\}/g, ''))) errors.push('leerer Platzhalter {}')
  if (/@(?![.:])/.test(message.replace(/\{'@'\}/g, ''))) errors.push("@ ohne {'@'}")
  return [...new Set(errors)]
}

describe('texts of the app (de.json / en.json)', () => {
  it('both files are valid JSON', () => {
    const problems = []
    for (const lang of LANGS) {
      const { error, text, file } = locales[lang]
      if (!error) continue
      const position = Number((/position (\d+)/.exec(error.message) || [])[1])
      const where = Number.isFinite(position) ? ` (Zeile ${lineOf(text, position)})` : ''
      problems.push(`${rel(file)}${where}: ${error.message}`)
    }
    expect(problems, report(problems, 'Eine Textdatei ist kein gültiges JSON - die App startet so nicht:',
      'Meist fehlt ein Komma am Zeilenende, ein Anführungszeichen ist nicht geschlossen oder nach dem letzten Eintrag ' +
      'steht ein Komma zu viel. Die genannte Zeile und die Zeile davor prüfen.')).toEqual([])
  })

  it('both languages contain the same texts', () => {
    const onlyDe = Object.keys(texts.de).filter(key => !(key in texts.en))
    const onlyEn = Object.keys(texts.en).filter(key => !(key in texts.de))
    const problems = [...onlyDe.map(key => `fehlt in en.json: ${key}`), ...onlyEn.map(key => `fehlt in de.json: ${key}`)]
    expect(problems, report(problems, 'Deutsch und Englisch haben nicht dieselben Texte:',
      'Jeder Text braucht beide Sprachen, sonst erscheint auf Englisch/Deutsch der rohe Schlüssel.')).toEqual([])
  })

  it('no text is empty and every entry is a text', () => {
    const problems = []
    for (const lang of LANGS) {
      for (const [key, value] of Object.entries(texts[lang])) {
        if (typeof value !== 'string') problems.push(`${lang}: ${key} ist kein Text (${JSON.stringify(value)})`)
        else if (!value.trim()) problems.push(`${lang}: ${key} ist leer`)
      }
    }
    expect(problems, report(problems, 'Leere oder ungültige Texte:')).toEqual([])
  })

  it('placeholders are the same in both languages', () => {
    const problems = []
    for (const [key, de] of Object.entries(texts.de)) {
      const en = texts.en[key]
      if (typeof de !== 'string' || typeof en !== 'string') continue
      const names = (text) => [...new Set([...text.matchAll(PLACEHOLDER)].map(m => m[1]))].sort().join(', ')
      if (names(de) !== names(en)) problems.push(`${key}: de {${names(de)}} - en {${names(en)}}`)
    }
    expect(problems, report(problems, 'Platzhalter wie {count} unterscheiden sich zwischen Deutsch und Englisch:',
      'Der Name in { } muss in beiden Sprachen gleich bleiben (er wird vom Programm eingesetzt), nur der Text drumherum ' +
      'wird übersetzt.')).toEqual([])
  })

  it('every text can be shown by vue-i18n', () => {
    const problems = []
    for (const lang of LANGS) {
      for (const [key, value] of Object.entries(texts[lang])) {
        if (typeof value !== 'string') continue
        const errors = messageProblems(value)
        if (errors.length) problems.push(`${lang}: ${key} = ${JSON.stringify(value).slice(0, 90)} -> ${errors.join('; ')}`)
      }
    }
    expect(problems, report(problems, 'Diese Texte kann die App nicht anzeigen:', SPECIAL_HELP)).toEqual([])
  })

  it('every text the program asks for exists', () => {
    const calls = [
      /(?<![\w.$])\$?t[ecm]?\(\s*['"]([\w.-]+)['"]/g,
      /\bglobal\.t[ecm]?\(\s*['"]([\w.-]+)['"]/g,
      /\b(?:labelKey|titleKey|descKey)\s*:\s*['"]([\w.-]+)['"]/g
    ]
    const problems = []
    for (const file of sourceFiles()) {
      const source = read(file)
      for (const pattern of calls) {
        for (const match of source.matchAll(pattern)) {
          const key = match[1]
          if (!key.includes('.')) continue
          for (const lang of LANGS) {
            const known = key in texts[lang] || Object.keys(texts[lang]).some(k => k.startsWith(`${key}.`))
            if (!known) problems.push(`${rel(file)}:${lineOf(source, match.index)} ${key} (fehlt in ${lang}.json)`)
          }
        }
      }
    }
    expect(problems, report(problems, 'Das Programm verlangt Texte, die es nicht gibt (die Seite zeigt den rohen Schlüssel):',
      'Den Text in de.json und en.json ergänzen - oder den Schlüssel im Programm korrigieren (Tippfehler?).')).toEqual([])
  })

  it('every tour, area and level has its texts', () => {
    const { TOURS } = loadPlainModule('frontend/src/utils/tours.js')
    const { AREAS, LEVELS } = loadPlainModule('frontend/src/utils/permissions.js')
    const needed = []
    for (const tour of TOURS) {
      needed.push(`tour.${tour.id}.title`, `tour.${tour.id}.desc`)
      for (const step of tour.steps) needed.push(`tour.${tour.id}.steps.${step.key}.title`, `tour.${tour.id}.steps.${step.key}.body`)
    }
    for (const area of AREAS) needed.push(`auth.areas.${area}`)
    for (const level of LEVELS) needed.push(`auth.levels.${level}`)
    const problems = []
    for (const key of needed) {
      for (const lang of LANGS) if (typeof texts[lang][key] !== 'string') problems.push(`${key} (fehlt in ${lang}.json)`)
    }
    expect(problems, report(problems, 'Texte für Touren (Hilfe ?) oder Rechte-Bereiche fehlen:')).toEqual([])
  })
})
