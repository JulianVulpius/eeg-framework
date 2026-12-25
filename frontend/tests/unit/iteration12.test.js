import { describe, expect, it } from 'vitest'
import { FRAME_CSP, buildSrcdoc, readFrameMessage, scriptJson } from '@/utils/addonFrame'
import {
  COMPLETED_KEY, DURATION_KEY, addonText, checkAddon, cleanCode, cleanSettings, localTimestamp, outputPayload,
  settingValue, triggerStatus
} from '@/utils/addons'
import { ADDON_EXAMPLES } from '@/addons/examples/index.js'
import { formatAnswer } from '@/utils/metadataValues'
import { ADDON_SKELETON, AI_WISH_PLACEHOLDER, buildAiTemplate, buildCorrectionPrompt } from '@/addons/aiTemplate'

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

describe('Add-on frame', () => {
  it('puts the security policy and the bridge into the head without shifting line numbers', () => {
    const code = ADDON_EXAMPLES[0].code
    const doc = buildSrcdoc(code, { settings: { question: 'Wie <b>gut</b>?</script><script>alert(1)</script>' } })
    expect(doc.split('\n').length).toBe(code.split('\n').length)
    expect(doc.startsWith('<!DOCTYPE html>')).toBe(true)
    expect(doc).toContain(`content="${FRAME_CSP}"`)
    expect(doc).toContain("connect-src 'none'")
    expect(doc.indexOf('Content-Security-Policy')).toBeLessThan(doc.indexOf('id="eeg-addon"'))
    expect(doc).not.toContain('</script><script>alert(1)')
    expect(buildSrcdoc('<p>ohne Kopf</p>').endsWith('<p>ohne Kopf</p>')).toBe(true)
    expect(scriptJson({ a: '</script>' })).toBe('{"a":"\\u003c/script\\u003e"}')
  })

  it('accepts only the known messages of the frame', () => {
    expect(readFrameMessage({ source: 'other', action: 'save' })).toBe(null)
    expect(readFrameMessage({ source: 'eeg-addon', action: 'navigate', payload: {} })).toBe(null)
    expect(readFrameMessage({ source: 'eeg-addon', action: 'trigger', payload: { id: 3, code: 'a b' } })).toBe(null)
    expect(readFrameMessage({ source: 'eeg-addon', action: 'trigger', payload: { id: 3, code: 11, label: 'Bild' } }))
      .toEqual({ action: 'trigger', id: 3, code: '11', label: 'Bild' })
    expect(readFrameMessage({ source: 'eeg-addon', action: 'complete', payload: { values: { a: 1 }, duration_s: 12.3456 } }))
      .toEqual({ action: 'complete', values: { a: 1 }, duration_s: 12.35 })
    expect(readFrameMessage({ source: 'eeg-addon', action: 'save', payload: { values: 'x' } })).toEqual({ action: 'save', values: {} })
  })

  it('turns reported values into answers of the results form', () => {
    const outputs = [
      { key: 'rt', type: 'number' }, { key: 'n', type: 'integer' }, { key: 'ok', type: 'boolean' },
      { key: 'trials', type: 'json' }, { key: 'note', type: 'text' }
    ]
    const map = { rt: 11, n: 12, ok: 13, trials: 14, note: 15, [COMPLETED_KEY]: 16, [DURATION_KEY]: 17 }
    const result = outputPayload({
      rt: 312.5, n: '3', ok: 'ja', trials: [{ rt: 1 }], note: 42, unknown: 1, missing: null,
      [COMPLETED_KEY]: '2026-11-15 12:00:00', [DURATION_KEY]: 42.5
    }, outputs, map)
    expect(result.values).toEqual([
      { definition_id: 11, value: '312.5' }, { definition_id: 12, value: '3' }, { definition_id: 13, value: 'true' },
      { definition_id: 14, value: '[{"rt":1}]' }, { definition_id: 15, value: '42' },
      { definition_id: 16, value: '2026-11-15 12:00:00' }, { definition_id: 17, value: '42.5' }
    ])
    expect(result.rejected).toEqual(['unknown', 'missing'])
    expect(outputPayload({ rt: 'schnell' }, outputs, map)).toEqual({ values: [], rejected: ['rt'] })
  })

  it('maps trigger results like the presentation log', () => {
    expect(triggerStatus({ ok: true, sent: true, acked: true })).toBe('confirmed')
    expect(triggerStatus({ ok: false, sent: false })).toBe('not_sent')
    expect(triggerStatus({ ok: false, sent: true, acked: true })).toBe('udp_failed')
    expect(triggerStatus({ ok: false, sent: true, acked: false })).toBe('unconfirmed')
    expect(localTimestamp(new Date(2026, 10, 15, 9, 5, 7))).toBe('2026-11-15 09:05:07')
  })
})

describe('Long add-on data in reports', () => {
  it('summarises long JSON answers and keeps short ones', () => {
    const t = (key, params) => `${key}:${params.n}`
    const trials = JSON.stringify(Array.from({ length: 40 }, (_, i) => ({ trial: i + 1, rt_ms: 300 + i })))
    expect(formatAnswer('JSON', trials, t)).toBe('views.report.json_list:40')
    expect(formatAnswer('JSON', '{"a":1}', t)).toBe('{"a":1}')
    expect(formatAnswer('JSON', JSON.stringify({ text: 'x'.repeat(200), b: 2 }), t)).toBe('views.report.json_object:2')
  })
})

describe('AI template', () => {
  it('has the rules, the skeleton, an example and room for the wish', () => {
    const template = buildAiTemplate()
    expect(template).toContain(AI_WISH_PLACEHOLDER)
    expect(template).toContain('id="eeg-addon"')
    expect(template).toContain('eeg.complete')
    expect(template).toContain('Reaktionstest')
    expect(template).toContain('localStorage')
    const filled = buildAiTemplate('Ein Stroop-Test mit 20 Wörtern')
    expect(filled).toContain('Ein Stroop-Test mit 20 Wörtern')
    expect(filled).not.toContain(AI_WISH_PLACEHOLDER)
  })

  it('builds the follow-up message with the problems', () => {
    const text = buildCorrectionPrompt(['Der key „rt mean“ ist ungültig.', '', 'eeg.complete fehlt.'])
    expect(text).toContain('- Der key „rt mean“ ist ungültig.')
    expect(text).toContain('- eeg.complete fehlt.')
    expect(text.split('\n').filter(line => line.startsWith('- ')).length).toBe(2)
  })
})
