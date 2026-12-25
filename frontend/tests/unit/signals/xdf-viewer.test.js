import { describe, expect, it } from 'vitest'
import {
  axisDecimals, channelDatasets, channelParam, clampWindow, defaultStream, formatSeconds, formatValue, gapSpan,
  isFullWindow, MAX_CHANNELS, MIN_WINDOW_S, numericStreams, panWindow, segmentDuration, segmentWindow, shownWindow,
  toggleChannel, windowParams, zoomWindow
} from '@/utils/signals/xdfViewer'

describe('XDF viewer helpers', () => {
  const streams = [
    { id: 2, name: 'EEGFramework-Markers', type: 'Markers', marker_count: 3 },
    { id: 3, name: 'Smartwatch-HR', type: 'HeartRate', channel_count: 1, sample_count: 30 },
    { id: 1, name: 'UN-2021', type: 'EEG', channel_count: 8, sample_count: 7500 },
    { name: 'without id (old metadata)', type: 'EEG' }
  ]

  it('offers numeric streams and starts with the EEG', () => {
    expect(numericStreams(streams).map(s => s.id)).toEqual([3, 1])
    expect(defaultStream(streams).id).toBe(1)
    expect(defaultStream([streams[1]]).id).toBe(3)
    expect(defaultStream([streams[0]])).toBeNull()
    expect(numericStreams(null)).toEqual([])
  })

  it('picks at most eight channels and keeps at least one', () => {
    expect(channelParam([2, 0, 2, '5', -1, 'x'])).toBe('2,0,5')
    expect(channelParam([...Array(12).keys()]).split(',').length).toBe(MAX_CHANNELS)
    expect(toggleChannel([0, 1], 3)).toEqual([0, 1, 3])
    expect(toggleChannel([0, 1, 3], 1)).toEqual([0, 3])
    expect(toggleChannel([4], 4)).toEqual([4])
    expect(toggleChannel([0, 1, 2, 3, 4, 5, 6, 7], 9)).toHaveLength(8)
  })

  it('builds a min/max band and a mean line', () => {
    const overview = { t: [0.5, 1.5], series: [{ label: 'Fz', min: [-1, null], max: [1, null], mean: [0, null] }] }
    const [low, high, mean] = channelDatasets(overview, 0, { line: '#123456' })
    expect(low.data).toEqual([{ x: 0.5, y: -1 }, { x: 1.5, y: null }])
    expect(high.fill).toBe('-1')
    expect(mean.label).toBe('Fz')
    expect(mean.borderColor).toBe('#123456')
    expect(channelDatasets(overview, 5)).toEqual([])
  })

  it('formats times, values and segment lengths', () => {
    expect(formatSeconds(65.34)).toBe('1:05.3')
    expect(formatSeconds(5, 0)).toBe('0:05')
    expect(formatSeconds(-1)).toBe('-0:01.0')
    expect(formatSeconds('x')).toBe('-')
    expect(formatValue(72)).toBe('72.00')
    expect(formatValue(0.001234)).toBe('0.0012')
    expect(formatValue(12345.6)).toBe('12346')
    expect(formatValue(null)).toBe('-')
    expect(formatValue(0)).toBe('0')
    expect(segmentDuration({ start_s: 5, end_s: 15 })).toBe(10)
    expect(segmentDuration({ start_s: 5, end_s: 2 })).toBe(0)
  })
})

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
