import { describe, expect, it } from 'vitest'
import { AREAS, LEVELS } from '@/utils/accounts/permissions'
import { TOURS } from '@/utils/help/tours'
import { flatten, lineOf, parseLocale, read, rel, report, sourceFiles } from '../support.js'

const LANGS = ['de', 'en']
const locales = Object.fromEntries(LANGS.map(lang => [lang, parseLocale(lang)]))
const texts = Object.fromEntries(LANGS.map(lang => [lang, locales[lang].data ? flatten(locales[lang].data) : {}]))
const PLACEHOLDER = /\{\s*([A-Za-z_][\w]*)\s*\}/g
const SPECIAL_HELP = 'Curly brackets { } and the @ have a special meaning in texts (placeholders, links). ' +
  "Write them as normal characters like this: {'{'}  {'}'}  {'@'}  - for example info{'@'}lab.example"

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
    if (depth < 0 || depth > 1) errors.push('bracket { } does not match')
  }
  if (depth !== 0) errors.push('bracket { } is not closed')
  if (/\{\s*\}/.test(message.replace(/\{'[^']*'\}/g, ''))) errors.push('leerer Platzhalter {}')
  if (/@(?![.:])/.test(message.replace(/\{'@'\}/g, ''))) errors.push("@ without {'@'}")
  return [...new Set(errors)]
}

describe('texts of the app (de.json / en.json)', () => {
  it('both files are valid JSON', () => {
    const problems = []
    for (const lang of LANGS) {
      const { error, text, file } = locales[lang]
      if (!error) continue
      const position = Number((/position (\d+)/.exec(error.message) || [])[1])
      const where = Number.isFinite(position) ? ` (line ${lineOf(text, position)})` : ''
      problems.push(`${rel(file)}${where}: ${error.message}`)
    }
    expect(problems, report(problems, 'A text file is no valid JSON - the app does not start like this:',
      'Usually a comma is missing at the end of a line, a quotation mark is not closed or after the last entry ' +
      'there is a comma too many. Check the named line and the line before it.')).toEqual([])
  })

  it('both languages contain the same texts', () => {
    const onlyDe = Object.keys(texts.de).filter(key => !(key in texts.en))
    const onlyEn = Object.keys(texts.en).filter(key => !(key in texts.de))
    const problems = [...onlyDe.map(key => `missing in en.json: ${key}`), ...onlyEn.map(key => `missing in de.json: ${key}`)]
    expect(problems, report(problems, 'German and English do not have the same texts:',
      'Every text needs both languages, otherwise English/German shows the raw key.')).toEqual([])
  })

  it('no text is empty and every entry is a text', () => {
    const problems = []
    for (const lang of LANGS) {
      for (const [key, value] of Object.entries(texts[lang])) {
        if (typeof value !== 'string') problems.push(`${lang}: ${key} is no text (${JSON.stringify(value)})`)
        else if (!value.trim()) problems.push(`${lang}: ${key} is empty`)
      }
    }
    expect(problems, report(problems, 'Empty or invalid texts:')).toEqual([])
  })

  it('placeholders are the same in both languages', () => {
    const problems = []
    for (const [key, de] of Object.entries(texts.de)) {
      const en = texts.en[key]
      if (typeof de !== 'string' || typeof en !== 'string') continue
      const names = (text) => [...new Set([...text.matchAll(PLACEHOLDER)].map(m => m[1]))].sort().join(', ')
      if (names(de) !== names(en)) problems.push(`${key}: de {${names(de)}} - en {${names(en)}}`)
    }
    expect(problems, report(problems, 'Placeholders like {count} differ between German and English:',
      'The name in { } has to stay the same in both languages (the program fills it in), only the text around it ' +
      'is translated.')).toEqual([])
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
    expect(problems, report(problems, 'These texts cannot be shown by the app:', SPECIAL_HELP)).toEqual([])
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
            if (!known) problems.push(`${rel(file)}:${lineOf(source, match.index)} ${key} (missing in ${lang}.json)`)
          }
        }
      }
    }
    expect(problems, report(problems, 'The program asks for texts that do not exist (the page shows the raw key):',
      'Add the text in de.json and en.json - or correct the key in the program (typing error?).')).toEqual([])
  })

  it('every tour, area and level has its texts', () => {
    const needed = []
    for (const tour of TOURS) {
      needed.push(`tour.${tour.id}.title`, `tour.${tour.id}.desc`)
      for (const step of tour.steps) needed.push(`tour.${tour.id}.steps.${step.key}.title`, `tour.${tour.id}.steps.${step.key}.body`)
    }
    for (const area of AREAS) needed.push(`auth.areas.${area}`)
    for (const level of LEVELS) needed.push(`auth.levels.${level}`)
    const problems = []
    for (const key of needed) {
      for (const lang of LANGS) if (typeof texts[lang][key] !== 'string') problems.push(`${key} (missing in ${lang}.json)`)
    }
    expect(problems, report(problems, 'Texts for tours (help ?) or areas of rights are missing:')).toEqual([])
  })
})
