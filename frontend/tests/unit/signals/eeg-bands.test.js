import { describe, expect, it } from 'vitest'
import { sourceParams } from '@/utils/analysis'
import { formatNumber } from '@/utils/analysis/studyAnalysis'
import {
  bandIndex, bandList, bandName, bandParams, BANDS, BANDS as CLASSIC, bandValue, canComputeBands, formatBand,
  formatMeasure, formatPower, measureParams
} from '@/utils/signals/eegBands'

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

describe('own frequency bands', () => {
  const OWN = [{ key: 'theta', name: 'Theta', low: 4, high: 8 }, { key: 'low_alpha', name: 'Low Alpha', low: 8, high: 10.5 }, { key: 'ripple', name: 'Ripple', low: 150, high: 250 }]

  it('the list of the server counts; without one (or with nonsense) the classic bands stay', () => {
    expect(bandList({ bands: OWN })).toEqual(OWN)
    expect(bandList(null)).toBe(CLASSIC)
    expect(bandList({ bands: [] })).toBe(CLASSIC)
    expect(bandList({ bands: [{ key: 'x', low: 9, high: 3 }, null] })).toBe(CLASSIC)
    const t = (key) => ({ 'lsl.bands.name_alpha': 'Alpha' }[key] || key)
    expect([bandName(OWN[1], t), bandName(CLASSIC[2], t), bandName(null, t)]).toEqual(['Low Alpha', 'Alpha', ''])
  })

  it('values, measures and what can be computed follow the list', () => {
    const part = { relative: [[0.1, 0.9, null]], absolute: [[5, 45, null]] }
    expect(bandValue(part, 0, 'low_alpha', true, OWN)).toBe(0.9)
    expect(bandValue(part, 0, 'ripple', false, OWN)).toBe(null)
    expect(bandValue(part, 0, 'alpha', true, OWN)).toBe(null)
    expect(bandIndex('alpha')).toBe(2)
    expect(measureParams('band:low_alpha', false, OWN)).toEqual({ measure: 'band', band: 'low_alpha', relative: 0 })
    expect(measureParams('band:alpha', true, OWN)).toEqual({})
    expect(measureParams('band:alpha', true)).toEqual({ measure: 'band', band: 'alpha', relative: 1 })
    expect([canComputeBands({ srate: 64 }), canComputeBands({ srate: 64 }, OWN), canComputeBands({ srate: 12 }, OWN), canComputeBands({ srate: 250 }, [])])
      .toEqual([false, true, false, false])
  })

  it('the builder sends the key of an own band; anything strange becomes alpha', () => {
    const band = (value) => sourceParams({ kind: 'eeg', event: '1', band: value }).band
    expect([band('low_alpha'), band('alpha'), band('Low Alpha'), band(''), band('a;drop')]).toEqual(['low_alpha', 'alpha', 'alpha', 'alpha', 'alpha'])
  })
})
