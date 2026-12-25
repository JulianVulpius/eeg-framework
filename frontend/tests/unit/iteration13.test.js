import { describe, expect, it } from 'vitest'
import {
  BANDS, bandParams, bandValue, canComputeBands, formatBand, formatMeasure, formatPower, measureParams
} from '@/utils/eegBands'
import { formatNumber, groupCounts, progressShares } from '@/utils/studyAnalysis'
import { FIRST_BEAT_MS, STALL_MS, buildSrcdoc, frameDelayMs, isStalled, readFrameMessage } from '@/utils/addonFrame'
import { checkAddon } from '@/utils/addons'
import {
  ADDON_SKELETON_EN, AI_WISH_PLACEHOLDER, AI_WISH_PLACEHOLDER_EN, buildAiTemplate, buildCorrectionPrompt
} from '@/addons/aiTemplate'

const segment = {
  index: 1, windows: 9,
  absolute: [[1, 2, 50, 3, 0.5], null],
  relative: [[0.0177, 0.0354, 0.885, 0.0531, 0.0088], null]
}

describe('EEG band power', () => {
  it('knows which streams can have a band power', () => {
    expect(BANDS.map(b => b.key)).toEqual(['delta', 'theta', 'alpha', 'beta', 'gamma'])
    expect(canComputeBands({ nominal_srate: 250 })).toBe(true)
    expect(canComputeBands({ srate: 250 })).toBe(true)
    expect(canComputeBands({ nominal_srate: 0 })).toBe(false)
    expect(canComputeBands({ nominal_srate: 64 })).toBe(false)
    expect(canComputeBands(null)).toBe(false)
  })

  it('reads and formats the value of one band', () => {
    expect(bandValue(segment, 0, 'alpha', true)).toBe(0.885)
    expect(bandValue(segment, 0, 'alpha', false)).toBe(50)
    expect(bandValue(segment, 1, 'alpha', true)).toBe(null)
    expect(formatBand(0.885, true)).toBe('88.5 %')
    expect(formatBand(null, true)).toBe('-')
    expect([1234.4, 56.78, 3.214, 0.04567, 0].map(formatPower)).toEqual(['1234', '56.8', '3.21', '0.0457', '0'])
  })

  it('builds the queries of the viewer and the study evaluation', () => {
    expect(bandParams({ stream: 1, channels: [0, 2], markers: 3, window: 4 })).toEqual({ stream: 1, channels: '0,2', markers: 3, window: 4 })
    expect(bandParams({ stream: 1, channels: [], markers: null, window: 3 })).toEqual({ stream: 1, window: 2 })
    expect(measureParams('mean', true)).toEqual({})
    expect(measureParams('band:alpha', true)).toEqual({ measure: 'band', band: 'alpha', relative: 1 })
    expect(measureParams('band:theta', false)).toEqual({ measure: 'band', band: 'theta', relative: 0 })
    expect(measureParams('band:kappa', true)).toEqual({})
    expect(formatMeasure(0.5, { measure: 'band', relative: true }, formatNumber)).toBe('50.0 %')
    expect(formatMeasure(72, { measure: 'mean' }, formatNumber)).toBe('72.00')
  })
})

describe('Progress bar of the study evaluation', () => {
  it('adds up the phases and splits the bar into shares of 100 %', () => {
    const group = { phases: [{ counts: { complete: 2, missing: 1 } }, { counts: { started: 1, complete: 1, empty: 1 } }] }
    expect(groupCounts(group)).toEqual({ complete: 3, started: 1, empty: 1, missing: 1 })
    const parts = progressShares(groupCounts(group))
    expect(parts.map(p => p.state)).toEqual(['complete', 'started', 'empty', 'missing'])
    expect(parts[0].pct).toBe(50)
    expect(Math.round(parts.reduce((sum, p) => sum + p.pct, 0) * 10) / 10).toBe(100)
    expect(progressShares({})).toEqual([])
    expect(progressShares({ complete: 1, started: 2 }).map(p => p.pct)).toEqual([33.3, 66.7])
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

describe('AI template in English', () => {
  it('follows the language of the app', () => {
    const english = buildAiTemplate('', 'en')
    expect(english).toContain(AI_WISH_PLACEHOLDER_EN)
    expect(english).toContain('## 2. Rules')
    expect(english).toContain('NEVER wait in a loop')
    expect(english).not.toContain(AI_WISH_PLACEHOLDER)
    expect(buildAiTemplate('A Stroop task', 'en-GB')).toContain('A Stroop task')
    expect(buildAiTemplate()).toContain('## 2. Regeln')
    expect(buildAiTemplate()).toContain('NIE in einer Schleife warten')
    const skeleton = checkAddon(ADDON_SKELETON_EN)
    expect(skeleton.ok).toBe(true)
    expect(skeleton.notes).toEqual([])
    expect(buildCorrectionPrompt(['The key is invalid.'], 'en')).toContain('Please correct the file.')
    expect(buildCorrectionPrompt(['Der key ist ungültig.'])).toContain('Bitte korrigiere die Datei.')
  })
})
