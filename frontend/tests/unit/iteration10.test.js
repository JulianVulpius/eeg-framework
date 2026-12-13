import { describe, expect, it } from 'vitest'
import {
  MIN_WINDOW_S, axisDecimals, channelDatasets, clampWindow, gapSpan, isFullWindow, panWindow, segmentWindow,
  shownWindow, windowParams, zoomWindow
} from '@/utils/xdfViewer'
import { batteryLevel, deviceLabel, qualityCounts, qualityDetail } from '@/utils/lsl'

describe('XDF viewer time window', () => {
  const full = { start: 0, end: 100 }

  it('zooms around the middle and never leaves the recording', () => {
    expect(zoomWindow(full, full, 0.5)).toEqual({ start: 25, end: 75 })
    expect(zoomWindow({ start: 25, end: 75 }, full, 2)).toEqual({ start: 0, end: 100 })
    expect(zoomWindow({ start: 0, end: 10 }, full, 4)).toEqual({ start: 0, end: 40 })
    const tiny = zoomWindow({ start: 50, end: 50.1 }, full, 0.5)
    expect(tiny.end - tiny.start).toBeCloseTo(MIN_WINDOW_S)
  })

  it('shifts by half a window and stops at the ends', () => {
    expect(panWindow({ start: 20, end: 40 }, full, 0.5)).toEqual({ start: 30, end: 50 })
    expect(panWindow({ start: 90, end: 100 }, full, 0.5)).toEqual({ start: 90, end: 100 })
    expect(panWindow({ start: 5, end: 25 }, full, -0.5)).toEqual({ start: 0, end: 20 })
  })

  it('clamps typed values and swaps a reversed window', () => {
    expect(clampWindow({ start: -10, end: 30 }, full)).toEqual({ start: 0, end: 30 })
    expect(clampWindow({ start: 60, end: 40 }, full)).toEqual({ start: 40, end: 60 })
    expect(clampWindow({ start: '', end: 20 }, full)).toEqual({ start: 0, end: 20 })
    expect(clampWindow({ start: 99.99, end: 200 }, full).start).toBeCloseTo(99.9)
  })

  it('shows one segment with a margin', () => {
    expect(segmentWindow({ start_s: 10, end_s: 20 }, full)).toEqual({ start: 9, end: 21 })
    expect(segmentWindow({ start_s: 0, end_s: 10 }, full)).toEqual({ start: 0, end: 11 })
  })

  it('sends start/end only when zoomed', () => {
    expect(windowParams(full, full)).toEqual({})
    expect(windowParams(null, full)).toEqual({})
    expect(windowParams({ start: 1.234567, end: 5 }, full)).toEqual({ start: 1.2346, end: 5 })
    expect(isFullWindow({ start: 0.0004, end: 99.9995 }, full)).toBe(true)
  })

  it('reads the window of an answer and picks axis decimals', () => {
    const overview = { start_s: 0, end_s: 100, window: { start_s: 5, end_s: 6 }, bucket_s: 0.004 }
    expect(shownWindow(overview)).toEqual({ start: 5, end: 6 })
    expect(shownWindow({ start_s: 0, end_s: 30 })).toEqual({ start: 0, end: 30 })
    expect(axisDecimals({ start: 5, end: 6 })).toBe(2)
    expect(axisDecimals({ start: 0, end: 10 })).toBe(1)
    expect(axisDecimals({ start: 0, end: 600 })).toBe(0)
  })

  it('bridges short gaps of irregular streams only', () => {
    expect(gapSpan({ bucket_s: 2 })).toBe(7)
    expect(gapSpan({})).toBe(false)
    const overview = { t: [1, 3], bucket_s: 2, series: [{ label: 'HR', min: [70, 71], max: [72, 73], mean: [71, 72] }] }
    const [, , mean] = channelDatasets(overview, 0)
    expect(mean.spanGaps).toBe(7)
  })
})

describe('live signal quality and Bluetooth devices', () => {
  it('counts the channels per status', () => {
    const quality = { channels: [{ status: 'good' }, { status: 'bad' }, { status: 'good' }, { status: 'check' }, { status: 'unknown' }] }
    expect(qualityCounts(quality)).toEqual({ good: 2, check: 1, bad: 1 })
    expect(qualityCounts(null)).toEqual({ good: 0, check: 0, bad: 0 })
  })

  it('classifies the battery level of the Unicorn', () => {
    expect(batteryLevel(80)).toBe('ok')
    expect(batteryLevel(20)).toBe('low')
    expect(batteryLevel(9.5)).toBe('critical')
    expect(batteryLevel(null)).toBe(null)
  })

  it('describes a channel and a device', () => {
    expect(qualityDetail({ rms: 7.456, line: 0.031 })).toBe('RMS 7.5 µV · 50 Hz 3 %')
    expect(qualityDetail({ rms: null })).toBe('')
    expect(deviceLabel({ name: 'Forerunner', uid: 'C4:00', rssi: -61 })).toBe('Forerunner · C4:00 · -61 dBm')
    expect(deviceLabel({ name: '', uid: 'AA:01', rssi: null })).toBe('? · AA:01')
  })
})
