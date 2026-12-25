import { describe, expect, it } from 'vitest'
import { ADDON_SKELETON } from '@/addons/aiTemplate'
import { ADDON_EXAMPLES } from '@/addons/examples/index.js'
import { addonText, checkAddon, cleanCode, cleanSettings, settingValue } from '@/utils/addons/addons'
import { checkAnalysisAddon } from '@/utils/addons/analysisAddons'
import { NEW_QUESTION_TYPES, QUESTION_TYPES, questionTypeName } from '@/utils/forms/questionTypes'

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

const manifestOnly = (json) => `<script type="application/json" id="eeg-addon">${json}</script>`

describe('Add-on check', () => {
  it('accepts every example and the skeleton of the AI template without hints', () => {
    for (const example of ADDON_EXAMPLES) {
      const result = checkAddon(example.code)
      expect(result.ok, example.file).toBe(true)
      expect(result.notes, example.file).toEqual([])
    }
    expect(checkAddon(ADDON_SKELETON).ok).toBe(true)
  })

  it('takes the html out of a chatty AI answer', () => {
    const answer = 'Klar! Hier ist deine Datei:\n```html\n' + ADDON_EXAMPLES[0].code + '\n```\nViel Spaß beim Testen.'
    const { code, cleaned } = cleanCode(answer)
    expect(cleaned).toBe(true)
    expect(code.startsWith('<!DOCTYPE html>')).toBe(true)
    expect(code.endsWith('</html>')).toBe(true)
    expect(checkAddon(answer).notes.map(n => n.code)).toEqual(['cleaned'])
  })

  it('names the problem of unusable code', () => {
    const cases = {
      '': 'code_empty',
      '<html><body>nur Text</body></html>': 'manifest_missing',
      [manifestOnly('{"name": "x",}')]: 'manifest_json',
      [manifestOnly('["x"]')]: 'manifest_not_object',
      [manifestOnly('{"outputs": []}')]: 'name_missing',
      [manifestOnly('{"name": "x", "outputs": [{"key": "rt mean"}]}')]: 'output_key_invalid',
      [manifestOnly('{"name": "x", "outputs": [{"key": "a"}, {"key": "A"}]}')]: 'output_key_twice',
      [manifestOnly('{"name": "x", "outputs": [{"key": "a", "type": "date"}]}')]: 'output_type_invalid',
      [manifestOnly('{"name": "x", "settings": [{"key": "c", "type": "choice"}]}')]: 'setting_options_missing',
      [manifestOnly('{"name": "x", "triggers": [{"code": "a b"}]}')]: 'trigger_code_invalid'
    }
    for (const [code, expected] of Object.entries(cases)) {
      expect(checkAddon(code).error?.code, expected).toBe(expected)
    }
    const huge = ADDON_EXAMPLES[0].code.replace('<body>', '<body>' + 'x'.repeat(300000))
    expect(checkAddon(huge).error.code).toBe('code_too_large')
  })

  it('warns about what the sealed-off frame blocks', () => {
    const code = ADDON_EXAMPLES[0].code
      .replace("eeg.trigger('1', 'Kreis erscheint');", "localStorage.x = 1; alert('x'); fetch('/api/'); eeg.trigger('7'); var eeg;")
      .replace('</head>', '<link rel="stylesheet" href="https://fonts.example.org/a.css"></head>')
    const notes = Object.fromEntries(checkAddon(code).notes.map(n => [n.code, n.params]))
    expect(Object.keys(notes).sort()).toEqual(['dialog_used', 'eeg_redefined', 'external_url', 'network_used', 'storage_used', 'trigger_undeclared'])
    expect(notes.trigger_undeclared.codes).toBe('7')
    expect(checkAddon(code.replace(/eeg\.complete/g, 'eeg.save')).notes.map(n => n.code)).toContain('no_complete_call')
  })

  it('keeps settings in their range and falls back to the default', () => {
    const integer = { type: 'integer', min: 1, max: 100 }
    expect(settingValue(integer, '500', 10)).toEqual([100, true])
    expect(settingValue(integer, '2.5', 10)).toEqual([10, true])
    expect(settingValue({ type: 'boolean' }, 'nein', true)).toEqual([false, false])
    expect(settingValue({ type: 'choice', options: ['a', 'b'] }, 'c', 'b')).toEqual(['b', true])
    const settings = checkAddon(ADDON_EXAMPLES[0].code).manifest.settings
    expect(cleanSettings(settings, { trials: 0, timeout_ms: 'x' })).toEqual({
      trials: 1, min_wait_ms: 1000, max_wait_ms: 3000, timeout_ms: 1500
    })
  })

  it('translates errors and notes when the app knows the code', () => {
    const t = (key, params) => `${key}:${JSON.stringify(params)}`
    expect(addonText('error', { code: 'manifest_missing', params: {} }, t, () => true)).toBe('addons.error.manifest_missing:{}')
    expect(addonText('note', { code: 'new_one', params: {} }, t, () => false)).toBe('new_one')
  })
})
