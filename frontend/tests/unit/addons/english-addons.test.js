import { describe, expect, it } from 'vitest'
import { buildAnalysisTemplate } from '@/addons/analysisTemplate'
import { ANALYSIS_ADDON_EXAMPLES, exampleVersion, PRACTICE_ANSWER } from '@/addons/analysis/index.js'
import WORDS from '@/addons/english.json'
import { ADDON_EXAMPLES } from '@/addons/examples/index.js'
import { addonIn } from '@/addons/inLanguage'
import { buildRecordingTemplate } from '@/addons/recordingTemplate'
import { ADDON_TASKS } from '@/addons/tasks'
import { checkAddon, parseManifest } from '@/utils/addons/addons'
import { checkAnalysisAddon } from '@/utils/addons/analysisAddons'
import { locale } from '../support.js'

const ANALYSES = [...ANALYSIS_ADDON_EXAMPLES, { key: 'practice', code: PRACTICE_ANSWER }]
const ADDONS = [...ANALYSES, ...ADDON_EXAMPLES, ...ADDON_TASKS]
const isAnalysis = (code) => code.includes('id="eeg-analysis"')
const headOf = (code) => parseManifest(code, isAnalysis(code) ? 'eeg-analysis' : 'eeg-addon')
const programOf = (code) => [...code.matchAll(/<script(?![^>]*application\/json)[^>]*>([\s\S]*?)<\/script>/g)].map(match => match[1]).join('\n')

const NO_TEXT_FOR_PEOPLE = new Set(['\\t', 'Interval', 'ChannelTitle', 'Range', 'UnitName', 'number', 'text', 'marker', 'channel', 'pct_max', 'latency_ms',
  'amplitude_uv', 'n', 'End: ', ' (Playlist End)', 'Trans End', 'Trans Start Next', 'Pause Start', 'entering', 'visible', 'leaving', 'constrained', 'grey', 'µV',
  ' (n = ', ' ms', 'use strict', 'intro', 'stage', 'done', 'hidden', 'waiting', 'showing', 'between', 'click', 'keydown', 'Space', 'pointerdown'])
const NAMES_BEFORE = ['key', 'type', 'kind', 'getElementById', 'channel']
const forPeople = (text) => typeof text === 'string' && /\p{L}/u.test(text) && !NO_TEXT_FOR_PEOPLE.has(text)

const textsOfHead = ({ name, description, outputs = [], settings = [], triggers = [] }) =>
  [name, description, ...[...outputs, ...settings, ...triggers].flatMap(entry => [entry.label, entry.help, entry.default, ...(entry.options || [])])]
const textsOfPage = (code) => [...code.replace(/<(script|style)[\s\S]*?<\/\1>/g, '').matchAll(/>([^<>]+)</g)].map(match => match[1])
const textsOfProgram = (code) => [...programOf(code).matchAll(/(\w*)[:(]?\s*(["'])((?:(?!\2).)*)\2(:?)/g)]
  .filter(([, before, , , colonAfter]) => !colonAfter && !NAMES_BEFORE.includes(before)).map(match => match[3])
const textsOf = (code) => [...textsOfHead(headOf(code)), ...(code.includes('eeg.language') ? [] : [...textsOfPage(code), ...textsOfProgram(code)])].filter(forPeople)

const withoutTexts = (value, name = '') => {
  if (Array.isArray(value)) return value.map(entry => withoutTexts(entry, name))
  if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([key, entry]) => [key, withoutTexts(entry, key)]))
  return ['name', 'description', 'label', 'help', 'options', 'default'].includes(name) && forPeople(value) ? 'text' : value
}

describe('the ready-made add-ons in English', () => {
  it('every text for people has its English version in english.json', () => {
    for (const { key, code } of ADDONS) {
      expect(textsOf(code).filter(text => !(text in WORDS)), key).toEqual([])
      expect(textsOf(addonIn(code, 'en')).filter(text => !Object.values(WORDS).includes(text)), key).toEqual([])
    }
    const added = "<script>throw new Error('Kaputt'); rating = 'schlecht'; column = { key: 'neu', label: 'Neuer Wert' }</script>"
    expect(textsOfProgram(added)).toEqual(['Kaputt', 'schlecht', 'Neuer Wert'])
  })

  it('english.json holds no text that has gone', () => {
    const templates = [buildAnalysisTemplate(), buildRecordingTemplate(), buildRecordingTemplate('', { python: true })]
    const german = [...ADDONS.map(({ code }) => code), ...templates].join('\n')
    expect(Object.keys(WORDS).filter(text => !german.includes(text))).toEqual([])
  })

  it('the English version passes the same check and differs only in its texts: keys, marker codes, numbers and versions stay', () => {
    for (const { key, code } of ADDONS) {
      const english = addonIn(code, 'en')
      const result = (isAnalysis(code) ? checkAnalysisAddon : checkAddon)(english)
      expect([result.ok, result.notes], key).toEqual([true, []])
      expect(withoutTexts(headOf(english)), key).toEqual(withoutTexts(headOf(code)))
      expect(textsOfHead(result.manifest).filter(forPeople), key).toEqual(textsOfHead(headOf(english)).filter(forPeople))
      expect(english, key).toMatch(/<html lang="en">[\s\S]*<title>/)
      expect(addonIn(code, 'de'), key).toBe(code)
    }
  })

  it('the names of the tasks are the names the app shows for them', () => {
    for (const language of ['de', 'en']) {
      const { tasks } = locale(language).templates
      for (const { key, code } of ADDON_TASKS) expect(headOf(addonIn(code, language)).name).toBe(tasks[key].title)
    }
  })
})

describe('a task taken over in one language and shown in the other', () => {
  const task = (key) => ADDON_TASKS.find(entry => entry.key === key).code
  const valueIn = (key, expression, settings, language = 'en', more = {}) => {
    const node = new Proxy({ children: [] }, { get: (target, name) => target[name] ?? (() => node), set: () => true })
    const run = new Function('eeg', 'document', `${programOf(task(key))}\nreturn ${expression}`)
    return run({ settings, media: [], session: 0, language, ...more }, { getElementById: () => node })
  }
  const optionsOf = (key, setting, language) => headOf(addonIn(task(key), language)).settings.find(entry => entry.key === setting).options

  it('speaks both languages: every text of the program stands in both blocks, and the program itself stays as it is', () => {
    const known = new Set([...Object.entries(WORDS).flat(), 'nogo nogo nogo nogo', 'Bitte ordnen Sie: oben, was Ihnen am besten gefallen hat.'])
    const looksLikeWords = (text) => /^\p{Lu}\p{Ll}|[äöüß]|\p{L}{2} \p{L}{2}/u.test(text)
    for (const { key, code } of ADDON_TASKS) {
      const program = programOf(code)
      const [both, ...blocks] = /var TEXT = english \? (\{[\s\S]*?\n\}) : (\{[\s\S]*?\n\});/.exec(program)
      const [english, german] = blocks.map(block => Object.keys(new Function('back', `return ${block}`)(2)))
      expect(english, key).toEqual(german)
      const elsewhere = [...program.replace(both, '').matchAll(/(["'])((?:(?!\1).)*)\1/g)].map(match => match[2])
      expect(elsewhere.filter(text => looksLikeWords(text) && forPeople(text) && !known.has(text)), key).toEqual([])
      expect(programOf(addonIn(code, 'en')), key).toBe(program)
    }
  })

  it('understands the choices of both languages', () => {
    const media = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l'].map(name => ({ name, type: 'image' }))
    const order = (choice) => valueIn('stimulus_block', "stimuli.map(function (file) { return file.name }).join('')", { order: choice }, 'en', { media, session: 2 })
    for (const language of ['de', 'en']) {
      const [random, assigned, turns] = optionsOf('stimulus_block', 'order', language)
      expect([order(assigned), order(turns)], language).toEqual(['abcdefghijkl', 'cdefghijklab'])
      expect(new Set([1, 2, 3, 4].map(() => order(random))).size, language).toBeGreaterThan(1)
      expect(optionsOf('rest_eeg', 'first', language).map(first => valueIn('rest_eeg', 'sections[0]', { first })), language).toEqual(['open', 'closed'])
    }
  })

  it('shows its default questions in the language of the app, questions of the lab as they are', () => {
    const defaults = (key, language) => Object.fromEntries(headOf(addonIn(task(key), language)).settings.map(entry => [entry.key, entry.default]))
    for (const takenOver of ['de', 'en']) {
      for (const shown of ['de', 'en']) {
        const wanted = defaults('stimulus_block', shown)
        for (const name of ['question', 'left_label', 'right_label', 'ranking_question']) {
          expect(valueIn('stimulus_block', `text('${name}')`, defaults('stimulus_block', takenOver), shown), `${takenOver}, ${shown}`).toBe(wanted[name])
        }
      }
    }
    expect(valueIn('stimulus_block', "text('question')", { question: 'Wie laut war das?' })).toBe('Wie laut war das?')
  })
})

describe('an evaluation the lab has already', () => {
  const [labchart] = ANALYSIS_ADDON_EXAMPLES

  it('is found under its German and its English name, and an update keeps its language', () => {
    for (const example of ANALYSIS_ADDON_EXAMPLES) {
      const names = ['de', 'en'].map(language => exampleVersion(example, language).name)
      expect(new Set(names).size, example.key).toBe(2)
      for (const language of ['de', 'en']) {
        for (const [index, name] of names.entries()) {
          const found = exampleVersion(example, language, [{ id: 1, name: 'Eigenes' }, { id: 7, name }])
          expect([found.addon.id, found.name, found.code], name).toEqual([7, name, checkAnalysisAddon(addonIn(example.code, ['de', 'en'][index])).code])
        }
        expect(exampleVersion(example, language, [{ id: 1, name: 'Eigenes' }]).addon).toBe(undefined)
      }
    }
  })

  it('with both versions there, the one in the language of the app comes first', () => {
    const both = [{ id: 1, name: 'LabChart-Text einlesen' }, { id: 2, name: 'Read LabChart text' }]
    expect(['de', 'en'].map(language => exampleVersion(labchart, language, both).addon.id)).toEqual([1, 2])
  })
})
