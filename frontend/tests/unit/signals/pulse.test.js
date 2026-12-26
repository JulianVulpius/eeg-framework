import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { isPulseStream } from '@/composables/signals/useLiveSignals'
import { createLiveBuffer } from '@/utils/signals/lsl'
import {
  addPoint, niceStep, pulsePaths, pulseSpan, pulseStats, recentPoints, sparkline, valueAxis
} from '@/utils/signals/pulse'

const memory = () => {
  const data = new Map()
  return { getItem: (key) => (data.has(key) ? data.get(key) : null), setItem: (key, value) => data.set(key, String(value)), removeItem: (key) => data.delete(key) }
}
beforeEach(() => vi.stubGlobal('localStorage', memory()))
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks() })

describe('the pulse as a picture', () => {
  const now = 1_000_000
  const at = (secondsAgo, v) => ({ t: now - secondsAgo * 1000, v })

  it('keeps two minutes and shows a shorter time at the beginning', () => {
    const points = []
    for (let s = 200; s >= 0; s--) addPoint(points, at(s, 70))
    expect(points[0].t).toBeGreaterThanOrEqual(now - 130_000)
    expect(recentPoints(points, now)).toHaveLength(121)
    expect(pulseSpan([], now)).toBe(30)
    expect(pulseSpan([at(20, 70)], now)).toBe(30)
    expect(pulseSpan([at(45, 70)], now)).toBe(60)
    expect(pulseSpan([at(500, 70)], now)).toBe(120)
  })

  it('has an axis with round numbers that always covers the values', () => {
    expect(pulseStats([at(2, 60), at(1, 80)])).toEqual({ mean: 70, low: 60, high: 80 })
    expect(pulseStats([])).toBeNull()
    expect(niceStep(7)).toBe(10)
    expect(niceStep(0.03)).toBeCloseTo(0.05)
    const axis = valueAxis([at(2, 64), at(1, 84)], 40)
    expect(axis.ticks.every(tick => tick % 10 === 0)).toBe(true)
    for (const values of [[64, 84], [55, 190], [0.1, 0.12], [3, 3]]) {
      const { low, high } = valueAxis(values.map((v, i) => at(i, v)))
      expect(low).toBeLessThanOrEqual(Math.min(...values))
      expect(high).toBeGreaterThanOrEqual(Math.max(...values))
    }
  })

  it('draws every value at its place: newest at the right edge, higher values further up', () => {
    const points = [{ t: 55_000, v: 60 }, { t: 60_000, v: 80 }]
    expect(valueAxis(points)).toEqual({ low: 50, high: 90, ticks: [50, 60, 70, 80, 90] })
    const { line, area } = pulsePaths(points, { now: 60_000, low: 40, high: 80, spanS: 10, width: 600, height: 400 })
    expect(line).toBe('M300.0 200.0L600.0 0.0')
    expect(area).toBe('M300.0 200.0L600.0 0.0L600.0 400L300.0 400Z')
  })

  it('leaves a gap where nothing arrived, instead of drawing a straight line', () => {
    const { line, area } = pulsePaths([at(40, 70), at(39, 71), at(10, 72), at(9, 73)], { now, low: 50, high: 100, spanS: 60 })
    expect(line.match(/M/g)).toHaveLength(2)
    expect(area.match(/Z/g)).toHaveLength(2)
    expect(pulsePaths([], { now, low: 0, high: 1 })).toEqual({ line: '', area: '' })
  })

  it('draws the small picture of a fast signal from its live buffer', () => {
    const buffer = createLiveBuffer()
    expect(sparkline(buffer)).toBe('')
    buffer.push({ t: [0, 1, 2], min: [[0], [1], [0]], max: [[2], [3], [2]] })
    expect(sparkline(buffer)).toMatch(/^M0\.0 \d+\.\dL320\.0 .*L640\.0 /)
  })

  it('takes a chest strap over Bluetooth as pulse, but the watch only once', () => {
    expect(isPulseStream({ key: 'ble_heartrate', modality: 'HR' })).toBe(true)
    expect(isPulseStream({ key: 'smartwatch', modality: 'HR' })).toBe(false)
    expect(isPulseStream({ key: 'unicorn', modality: 'EEG' })).toBe(false)
    expect(isPulseStream(undefined)).toBe(false)
  })
})
