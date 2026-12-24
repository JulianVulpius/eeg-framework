import { describe, expect, it } from 'vitest'
import { checkAddon } from '@/utils/addons'
import { checkAnalysisAddon } from '@/utils/analysisAddons'
import { NEW_QUESTION_TYPES, QUESTION_TYPES, questionTypeName } from '@/utils/questionTypes'

const file = (id, manifest, script) => `<!DOCTYPE html><html><head><script type="application/json" id="${id}">${
  JSON.stringify(manifest)}</script></head><body><script>${script}</script></body></html>`
const task = (manifest) => checkAddon(file('eeg-addon', { name: 'Aufgabe', ...manifest }, 'eeg.complete({})'))
const analysis = (manifest) => checkAnalysisAddon(
  file('eeg-analysis', { name: 'Schritt', kind: 'step', ...manifest }, 'eeg.analysis(() => ({ rows: [] }))'))
const many = (n, make) => Array.from({ length: n }, (_, i) => make(i))
const text = (i) => ({ key: `s${i}`, type: 'text' })

describe('the description of an add-on', () => {
  it('with "options" that are no list gets a message and does not break the check', () => {
    for (const check of [task, analysis]) {
      for (const options of ['links, rechts', { a: 1 }, 5, true, null, undefined, [], [null, {}, ' ']]) {
        const result = check({ settings: [{ key: 'side', type: 'choice', options }] })
        expect(result.error, JSON.stringify(options)).toEqual({ code: 'setting_options_missing', params: { key: 'side' } })
      }
    }
  })

  it('keeps short lists with numbers and drops doubles', () => {
    const { manifest } = task({ settings: [{ key: 'side', type: 'select', options: ['links', 2, ' links ', { x: 1 }], default: '2' }] })
    expect(manifest.settings[0]).toMatchObject({ type: 'choice', options: ['links', '2'], default: '2' })
  })

  it('may be as long as the server allows and not one entry longer', () => {
    for (const check of [task, analysis]) {
      expect(check({ settings: many(20, text) }).manifest.settings).toHaveLength(20)
      expect(check({ settings: many(21, text) }).error).toEqual({ code: 'too_many_settings', params: { max: 20 } })
    }
    expect(analysis({ settings: many(21, i => ({ key: `c${i}`, type: 'column' })) }).error.code).toBe('too_many_settings')
    expect(task({ outputs: many(30, text) }).ok).toBe(true)
    expect(task({ outputs: many(31, text) }).error).toEqual({ code: 'too_many_outputs', params: { max: 30 } })
    expect(task({ triggers: many(30, String) }).ok).toBe(true)
    expect(task({ triggers: many(31, String) }).error).toEqual({ code: 'too_many_triggers', params: { max: 30 } })
  })
})

describe('the kinds of questions', () => {
  it('no new question holds raw JSON, but an old one keeps its name', () => {
    expect(QUESTION_TYPES.map(type => type.id).filter(id => !NEW_QUESTION_TYPES.some(type => type.id === id))).toEqual(['JSON'])
    expect(questionTypeName('JSON', key => key)).toBe('views.metadata.type_json')
  })
})
