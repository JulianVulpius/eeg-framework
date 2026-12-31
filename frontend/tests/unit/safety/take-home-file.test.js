import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { BACKEND, read } from '../support.js'

const FILE = path.join(BACKEND, 'eeg_api', 'resources', 'questionnaire.html')
const html = () => read(FILE)
const scripts = () => [...html().matchAll(/<script(?: id="(\w+)")?(?: type="[^"]+")?>([\s\S]*?)<\/script>/g)]
  .map(found => ({ id: found[1] || '', code: found[2] }))
const logic = () => {
  const found = scripts().find(script => script.id === 'logic')
  if (!found) throw new Error('takeHomeFile: the script "logic" is missing in questionnaire.html')
  return new Function(`${found.code}\nreturn EEGLogic`)()
}
const texts = () => {
  const page = scripts().find(script => script.id === '' && script.code.includes('var TEXTS = '))
  const start = page.code.indexOf('var TEXTS = ') + 'var TEXTS = '.length
  const end = page.code.indexOf('\n  function byId')
  return new Function(`return ${page.code.slice(start, end)}`)()
}
const question = (type, extra = {}) => ({
  id: 1, name: 'Frage', description: '', type, required: true, min: null, max: null, max_length: null, choices: [],
  min_label: '', max_label: '', ...extra
})
const key = (result) => (result ? result.key : null)

describe('the questionnaire for at home works on its own', () => {
  it('takeHomeFile: one place for the data, nothing loaded from the internet, no HTML from the data', () => {
    const text = html()
    expect(text.split('/*EEG-DATA*/').length - 1, 'takeHomeFile: the place for the data (/*EEG-DATA*/) has to appear exactly once').toBe(1)
    expect(text, 'takeHomeFile: the file has to forbid loading from the internet (Content-Security-Policy)').toContain("default-src 'none'")
    expect(text, 'takeHomeFile: nothing may be loaded from the internet').not.toMatch(/(src|href)\s*=\s*["']https?:/)
    for (const forbidden of ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(']) {
      expect(text, `takeHomeFile: "${forbidden}" would put text of the study into the page as a program`).not.toContain(forbidden)
    }
  })

  it('takeHomeFile: written for old browsers too (no arrow functions, let/const, template strings)', () => {
    for (const script of scripts().filter(entry => entry.id !== 'data')) {
      const code = script.code.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:'"])\/\/.*$/gm, '$1')
      expect(code, 'takeHomeFile: arrow function (=>) - old browsers of the subjects do not know it').not.toMatch(/=>/)
      expect(code, 'takeHomeFile: let/const - old browsers of the subjects do not know it').not.toMatch(/(^|[\s;{(])(let|const)\s/m)
      expect(code, 'takeHomeFile: template string (`) - old browsers of the subjects do not know it').not.toContain('`')
    }
  })

  it('takeHomeFile: the page reaches every rule it uses', () => {
    const page = scripts().find(script => script.id === '' && script.code.includes('var L = EEGLogic')).code
    const named = (code) => [...code.matchAll(/function (\w+) \(/g)].map(found => found[1])
    const own = named(page)
    const rules = named(scripts().find(script => script.id === 'logic').code).filter(name => !own.includes(name))
    expect(rules.filter(name => new RegExp(`(?<![.\\w])${name}\\s*\\(`).test(page))).toEqual([])
    expect([...page.matchAll(/\bL\.(\w+)/g)].map(found => found[1]).filter(name => !(name in logic()))).toEqual([])
  })

  it('takeHomeFile: the page waits a moment before it touches the storage of the browser', () => {
    const page = scripts().find(script => script.id === '' && script.code.includes('var L = EEGLogic')).code
    const waits = []
    const browser = { setTimeout: (start, wait) => waits.push(wait) }
    try {
      new Function('window', 'document', page)(browser, { getElementById: () => null })
    } catch { waits.push('started at once') }
    expect(waits, 'takeHomeFile: right after opening the browser sometimes hands out an empty storage for files').toHaveLength(1)
    expect(waits[0]).toBeGreaterThanOrEqual(100)
  })

  it('takeHomeFile: a draft belongs to one file only, and without the storage the browser asks before it closes', () => {
    const page = scripts().find(script => script.id === '' && script.code.includes('var L = EEGLogic')).code
    const part = page.slice(page.indexOf('  var storageKey = '), page.indexOf('\n  function T ()'))
    const open = (draft, localStorage) => {
      const file = new Function('window', 'navigator', 'data', 'L', 'TEXTS',
        `${part}\nreturn { restored: function () { return hadDraft }, answer: function () { touched = true; keep() } }`)
      const listeners = {}
      const window = { localStorage, addEventListener: (name, run) => { listeners[name] = run } }
      const asks = () => { const event = {}; listeners.beforeunload({ preventDefault: () => { event.asked = true } }); return !!event.asked }
      return { ...file(window, { language: 'de' }, { draft }, { restore: () => ({}) }, {}), asks }
    }
    const stored = new Map()
    const storage = {
      getItem: key => stored.get(key) ?? null, setItem: (key, value) => stored.set(key, value), removeItem: key => stored.delete(key)
    }
    const first = open('a', storage)
    first.answer()
    expect([first.asks(), open('a', storage).restored(), open('b', storage).restored()]).toEqual([false, true, false])
    const without = open('a', undefined)
    expect(without.asks()).toBe(false)
    without.answer()
    expect(without.asks()).toBe(true)
  })

  it('takeHomeFile: a draft is shown even when the storage of the browser is full', () => {
    const page = scripts().find(script => script.id === '' && script.code.includes('var L = EEGLogic')).code
    const part = page.slice(page.indexOf('var storageKey ='), page.indexOf('var lang ='))
    const localStorage = { getItem: () => '{"touched":true}', setItem: () => { throw new Error('full') } }
    expect(new Function('window', 'data', `${part}; return [draft, storageWorks]`)({ localStorage }, {})).toEqual([{ touched: true }, false])
  })

  it('takeHomeFile: German and English have the same texts', () => {
    const all = texts()
    const keys = (object, prefix = '') => Object.entries(object).flatMap(([name, value]) =>
      (value && typeof value === 'object' && !Array.isArray(value)) ? keys(value, `${prefix}${name}.`) : [`${prefix}${name}`])
    expect(keys(all.en).sort(), 'takeHomeFile: texts are missing in one language').toEqual(keys(all.de).sort())
    expect(all.en.how.length).toBe(all.de.how.length)
    for (const language of ['de', 'en']) {
      for (const name of keys(all[language])) {
        const value = name.split('.').reduce((object, part) => object[part], all[language])
        expect(Array.isArray(value) ? value.join('') : value, `takeHomeFile: text "${language}.${name}" is empty`).not.toBe('')
      }
    }
  })
})

describe('the rules of the questionnaire', () => {
  it('takeHomeFile: a required question cannot be skipped (required question without an answer)', () => {
    const L = logic()
    for (const [type, empty, extra] of [['STRING', '', {}], ['STRING', '   ', {}], ['INTEGER', '', {}], ['FLOAT', '', {}],
      ['SCALE', '', {}], ['CHOICE', '', { choices: ['a', 'b'] }], ['MULTI_CHOICE', [], { choices: ['a', 'b'] }],
      ['DATE', '', {}], ['DATETIME', '', {}], ['JSON', '', {}]]) {
      expect(key(L.validate(question(type, extra), empty)), `takeHomeFile: a required question (${type}) without an answer is let through`).toBe('required')
      expect(L.validate(question(type, { ...extra, required: false }), empty), `takeHomeFile: a voluntary question (${type}) may stay empty`).toBeNull()
    }
    expect(L.validate(question('BOOLEAN'), false)).toBeNull()
    expect(L.validate(question('RANKING', { choices: ['a', 'b'] }), ['a', 'b'])).toBeNull()
    const page = { components: [{ type: 'text', nodes: [] }, { type: 'form', id: 7, questions: [question('STRING'), question('STRING', { id: 2, required: false })] }] }
    expect(L.pageErrors(page, L.restore({ pages: [page] }, null)).map(error => `${error.form}:${error.question}:${error.error.key}`))
      .toEqual(['7:1:required'])
  })

  it('takeHomeFile: numbers are read like people type them and never like the server would refuse them', () => {
    const L = logic()
    const whole = question('INTEGER', { min: 18, max: 99 })
    expect(['18', '99', ' 42 ', '+20'].map(value => key(L.validate(whole, value)))).toEqual([null, null, null, null])
    expect(key(L.validate(whole, '17'))).toBe('min')
    expect(key(L.validate(whole, '100'))).toBe('max')
    for (const text of ['20,5', '1.000', '1,000', '20.0']) expect(key(L.validate(whole, text)), text).toBe('integer')
    for (const bad of ['zwölf', '12a', '1.2.3', '0x10', '1e3', '1.000,5', '--3', 'NaN', 'Infinity']) {
      expect(key(L.validate(whole, bad)), `takeHomeFile: "${bad}" counts as a number`).toBe('number')
    }
    const decimal = question('FLOAT', { min: 1, max: 2.5 })
    expect(['1,82', '1.82', '2,5', '1', '.5'].map(value => key(L.validate(decimal, value)))).toEqual([null, null, null, null, 'min'])
    expect(L.apiValue(decimal, ' 1,82 ')).toBe('1.82')
    expect(L.apiValue(whole, '42')).toBe('42')
    expect(L.toNumber('1,82')).toBe(1.82)
  })

  it('takeHomeFile: scales, choices, text length, dates and JSON are checked', () => {
    const L = logic()
    const scale = question('SCALE', { min: 0, max: 10 })
    expect([0, 10, 5].map(value => L.validate(scale, value))).toEqual([null, null, null])
    expect([11, -1, 2.5].map(value => key(L.validate(scale, value)))).toEqual(['between', 'between', 'between'])
    expect(L.scalePoints(question('SCALE'))).toEqual([1, 2, 3, 4, 5])
    expect(key(L.validate(question('CHOICE', { choices: ['a', 'b'] }), 'c'))).toBe('required')
    const multi = question('MULTI_CHOICE', { choices: ['a', 'b', 'c'], min: 2, max: 2 })
    expect([['a'], ['a', 'b'], ['a', 'b', 'c']].map(value => key(L.validate(multi, value)))).toEqual(['multi_min', null, 'multi_max'])
    expect(key(L.validate(question('STRING', { max_length: 5 }), 'sechs!'))).toBe('length')
    expect(L.validate(question('STRING', { max_length: 5 }), ' fünf  ')).toBeNull()
    const date = question('DATE')
    expect(['2026-11-17', '17.11.2026', '1.2.2026', '2024-02-29'].map(value => L.validate(date, value))).toEqual([null, null, null, null])
    expect(['2026-02-30', '31.04.2026', '2026-13-01', '17/11/2026', 'morgen', '2025-02-29'].map(value => key(L.validate(date, value))))
      .toEqual(['date', 'date', 'date', 'date', 'date', 'date'])
    const time = question('DATETIME')
    expect(['2026-11-17T09:30', '17.11.2026 9:05', '2026-11-17 23:59:59'].map(value => L.validate(time, value))).toEqual([null, null, null])
    expect(['2026-11-17', '2026-11-17T24:00', '2026-02-30T10:00', '2026-11-17T10:60'].map(value => key(L.validate(time, value))))
      .toEqual(['datetime', 'datetime', 'datetime', 'datetime'])
    expect(key(L.validate(question('JSON'), '{kaputt'))).toBe('json')
    expect(L.validate(question('JSON'), '{"a": 1}')).toBeNull()
  })

  it('takeHomeFile: scale questions in a row with the same scale become one block', () => {
    const L = logic()
    const scale = (id, extra = {}) => question('SCALE', { id, min: 1, max: 5, ...extra })
    const list = [question('STRING', { id: 1 }), scale(2), scale(3), scale(4, { max: 7 }), question('STRING', { id: 5 }), scale(6), scale(7, { max_label: 'gut' })]
    expect(L.blocks(list, true).map(block => (block.kind === 'matrix' ? block.questions.map(q => q.id) : block.question.id)))
      .toEqual([1, [2, 3], 4, 5, 6, 7])
    expect(L.blocks(list, false).every(block => block.kind === 'single')).toBe(true)
  })

  it('takeHomeFile: the answer file holds every question in the form the server reads', () => {
    const L = logic()
    const form = { type: 'form', id: 7, questions: [
      question('INTEGER', { id: 1 }), question('BOOLEAN', { id: 2 }), question('SCALE', { id: 3 }),
      question('MULTI_CHOICE', { id: 4, choices: ['a', 'b', 'c'] }), question('RANKING', { id: 5, choices: ['x', 'y'] }),
      question('STRING', { id: 6, required: false }), question('DATE', { id: 8 })] }
    const data = { session: 12, key: 'k', identifier: 'P 1/x', study: 'S', appointment: 2, pages: [{ components: [{ type: 'text', nodes: [] }, form] }] }
    const values = L.restore(data, null)
    expect(values).toEqual({ 7: { 1: '', 2: '', 3: '', 4: [], 5: '', 6: '', 8: '' } })
    Object.assign(values[7], { 1: ' 31 ', 2: true, 3: 4, 4: L.toggle(L.toggle([], 'c', ['a', 'b', 'c']), 'a', ['a', 'b', 'c']), 5: L.move(['x', 'y'], 1, -1), 8: '17.11.2026' })
    const answer = L.answer(data, values, '2026-11-17T10:00:00.000Z', 'de')
    expect(answer).toEqual({
      format: 'eeg-framework-antwort', version: 1, session: 12, key: 'k', identifier: 'P 1/x', study: 'S', appointment: 2,
      filled_at: '2026-11-17T10:00:00.000Z', language: 'de',
      answers: { 7: { 1: '31', 2: 'true', 3: 4, 4: ['a', 'c'], 5: ['y', 'x'], 6: '', 8: '17.11.2026' } }
    })
    expect(L.fileName('Antwort', data, 'json')).toBe('Antwort_P_1_x_Termin2.json')
    const code = L.code({ ...answer, study: 'Schlaf – Grüße 😀' })
    const lines = code.split('\n')
    expect([lines[0], lines[lines.length - 1]]).toEqual(['EEG-ANTWORT:', ':ENDE'])
    expect(lines.slice(1, -1).every(line => /^[A-Za-z0-9_-]{1,64}$/.test(line)), 'takeHomeFile: the answer code holds characters that e-mails change').toBe(true)
    const decoded = JSON.parse(Buffer.from(lines.slice(1, -1).join('').replace(/-/g, '+').replace(/_/g, '/'), 'base64').toString('utf8'))
    expect(decoded).toEqual({ ...answer, study: 'Schlaf – Grüße 😀' })
  })

  it('takeHomeFile: a draft only brings back what fits the question', () => {
    const L = logic()
    const form = { type: 'form', id: 7, questions: [
      question('STRING', { id: 1 }), question('BOOLEAN', { id: 2 }), question('SCALE', { id: 3 }),
      question('MULTI_CHOICE', { id: 4, choices: ['a', 'b'] }), question('RANKING', { id: 5, choices: ['x', 'y'] })] }
    const data = { pages: [{ components: [form] }] }
    expect(L.restore(data, { 7: { 1: 'Text', 2: true, 3: 4, 4: ['b', 'zzz', 'a'], 5: ['y', 'x'] }, 99: { 1: 'fremd' } }))
      .toEqual({ 7: { 1: 'Text', 2: true, 3: 4, 4: ['a', 'b'], 5: ['y', 'x'] } })
    expect(L.restore(data, { 7: { 1: { a: 1 }, 2: 'ja', 3: '4', 4: 'a', 5: ['x'] } }))
      .toEqual({ 7: { 1: '', 2: '', 3: '', 4: [], 5: '' } })
    expect(L.restore(data, 'kaputt')).toEqual({ 7: { 1: '', 2: '', 3: '', 4: [], 5: '' } })
  })
})

describe('options that stand alone', () => {
  const choices = ['Kaffee', 'Tee', 'Nichts davon']
  const alone = ['Nichts davon']

  it('takeHomeFile: ticking "Nichts davon" clears the others, ticking another clears it', () => {
    const L = logic()
    expect(L.toggle(['Kaffee', 'Tee'], 'Nichts davon', choices, alone)).toEqual(['Nichts davon'])
    expect(L.toggle(['Nichts davon'], 'Tee', choices, alone)).toEqual(['Tee'])
    expect(L.toggle(['Tee'], 'Kaffee', choices, alone)).toEqual(['Kaffee', 'Tee'])
    expect(L.toggle(['Tee'], 'Kaffee', choices)).toEqual(['Kaffee', 'Tee'])
  })
})
