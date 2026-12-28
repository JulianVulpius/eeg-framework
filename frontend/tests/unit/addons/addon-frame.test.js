import { describe, expect, it } from 'vitest'
import { ADDON_EXAMPLES } from '@/addons/examples/index.js'
import {
  buildSrcdoc, FIRST_BEAT_MS, FRAME_CSP, frameDelayMs, isStalled, readFrameMessage, scriptJson, sealedPage, STALL_MS
} from '@/utils/addons/addonFrame'
import { checkAddon, COMPLETED_KEY, DURATION_KEY, localTimestamp, outputPayload } from '@/utils/addons/addons'
import { triggerStatus } from '@/utils/sessions/presentation'

describe('Add-on frame', () => {
  it('puts the security policy and the bridge before the file without shifting line numbers', () => {
    const code = ADDON_EXAMPLES[0].code
    const doc = buildSrcdoc(code, { settings: { question: 'Wie <b>gut</b>?</script><script>alert(1)</script>' } })
    expect(doc.split('\n').length).toBe(code.split('\n').length)
    expect(doc.endsWith(`</script>${code}`)).toBe(true)
    expect(FRAME_CSP).toContain("connect-src 'none'")
    expect(doc).not.toContain('</script><script>alert(1)')
    expect(buildSrcdoc('<p>ohne Kopf</p>').endsWith('<p>ohne Kopf</p>')).toBe(true)
    expect(scriptJson({ a: '</script>' })).toBe('{"a":"\\u003c/script\\u003e"}')
  })

  it('lets nothing in the file come before the policy or swallow it', () => {
    const files = ['<!-- <head> --><p>x</p>', '<script>start()</script><!doctype html><html><head></head></html>', '<p title="<head>">x</p>']
    for (const code of files) {
      for (const doc of [buildSrcdoc(code), sealedPage(code, 'bridge()')]) {
        expect(doc.startsWith(`<meta http-equiv="Content-Security-Policy" content="${FRAME_CSP}">`), code).toBe(true)
      }
    }
  })

  it('takes away the peer connections, which no policy can forbid', () => {
    const [, script] = /<script>(.*?)<\/script>/.exec(sealedPage('', ''))
    const window = { RTCPeerConnection: class {}, webkitRTCPeerConnection: class {}, performance: {} }
    new Function('window', script)(window)
    expect(Object.keys(window)).toEqual(['performance'])
    expect(checkAddon(ADDON_EXAMPLES[0].code.replace('</body>', '<script>new RTCPeerConnection()</script></body>')).notes.map(note => note.code))
      .toEqual(['network_used'])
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
    expect(['failed', 'sent', 'off'].map(udp => triggerStatus({ ok: false, sent: true, acked: true, udp }))).toEqual(['udp_failed', 'lsl_failed', 'lsl_failed'])
    expect(triggerStatus({ ok: false, sent: true, acked: false })).toBe('unconfirmed')
    expect(localTimestamp(new Date(2026, 10, 15, 9, 5, 7))).toBe('2026-11-15 09:05:07')
  })
})

describe('Add-on watchdog and trigger timing', () => {
  it('sends a heartbeat and the time of every trigger', () => {
    const doc = buildSrcdoc('<!DOCTYPE html><html><head></head><body></body></html>')
    expect(doc).toContain("send('alive', {}); setInterval(function () { send('alive', {}); }, 1000);")
    expect(doc).toContain('t: now()')
    expect(readFrameMessage({ source: 'eeg-addon', action: 'alive' })).toEqual({ action: 'alive' })
    expect(readFrameMessage({ source: 'eeg-addon', action: 'trigger', payload: { id: 1, code: '5', t: 1234.5 } }))
      .toEqual({ action: 'trigger', id: 1, code: '5', label: '', sentAt: 1234.5 })
    expect(readFrameMessage({ source: 'eeg-addon', action: 'trigger', payload: { id: 1, code: '5', t: 'x' } }))
      .toEqual({ action: 'trigger', id: 1, code: '5', label: '' })
  })

  it('calls an add-on frozen after some seconds without heartbeat, only while the page is visible', () => {
    expect(isStalled({ now: 10000, lastBeat: 10000 - STALL_MS - 1, beats: 3 })).toBe(true)
    expect(isStalled({ now: 10000, lastBeat: 10000 - STALL_MS + 100, beats: 3 })).toBe(false)
    expect(isStalled({ now: 10000, lastBeat: 10000 - STALL_MS - 1, beats: 0 })).toBe(false)
    expect(isStalled({ now: 20000, lastBeat: 20000 - FIRST_BEAT_MS - 1, beats: 0 })).toBe(true)
    expect(isStalled({ now: 10000, lastBeat: 0, beats: 3, visible: false })).toBe(false)
  })

  it('measures the delay of a trigger only when the clocks fit together', () => {
    expect(frameDelayMs(1000, 1000.456)).toBe(0.46)
    expect(frameDelayMs(1000, 999.5)).toBe(0)
    expect(frameDelayMs(1000, 990)).toBe(null)
    expect(frameDelayMs(null, 1000)).toBe(null)
    expect(frameDelayMs(1000, 1000 + 60000)).toBe(null)
  })

  it('warns about endless loops and busy waiting', () => {
    const base = (body) => `<!DOCTYPE html><html><head><script type="application/json" id="eeg-addon">{"name":"T"}</script></head>` +
      `<body><script>${body} eeg.complete({});</script></body></html>`
    const codes = (body) => checkAddon(base(body)).notes.map(n => n.code)
    expect(codes('var n = 1;')).toEqual([])
    expect(codes('while (true) { n++ }')).toEqual(['endless_loop'])
    expect(codes('for (;;) {}')).toEqual(['endless_loop'])
    expect(codes('var end = performance.now() + 500; while (performance.now() < end) {}')).toEqual(['busy_wait'])
    expect(codes('while (i < 10) { i++ }')).toEqual([])
  })
})
