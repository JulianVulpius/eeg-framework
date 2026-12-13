import { describe, expect, it } from 'vitest'
import {
  MAX_CHANNELS, channelDatasets, channelParam, defaultStream, formatSeconds, formatValue, numericStreams,
  segmentDuration, toggleChannel
} from '@/utils/xdfViewer'
import { createSlideshow, isInlineDocument } from '@/utils/runnerMedia'
import { RANGES, validateSettings } from '@/utils/systemSettings'

const t = (key, params) => `${key}:${JSON.stringify(params)}`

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
    expect(formatSeconds('x')).toBe('–')
    expect(formatValue(72)).toBe('72.00')
    expect(formatValue(0.001234)).toBe('0.0012')
    expect(formatValue(12345.6)).toBe('12346')
    expect(formatValue(null)).toBe('–')
    expect(formatValue(0)).toBe('0')
    expect(segmentDuration({ start_s: 5, end_s: 15 })).toBe(10)
    expect(segmentDuration({ start_s: 5, end_s: 2 })).toBe(0)
  })
})

describe('runner documents and galleries', () => {
  it('shows PDFs inside the page, other documents as download', () => {
    expect(isInlineDocument({ name: 'Info.PDF' })).toBe(true)
    expect(isInlineDocument({ url: '/media/assets/document/x/info.pdf?v=2' })).toBe(true)
    expect(isInlineDocument({ name: 'consent.docx' })).toBe(false)
    expect(isInlineDocument(null)).toBe(false)
  })

  it('counts the images of a slideshow that were shown', () => {
    const show = createSlideshow(3)
    expect([show.index, show.seen, show.allSeen, show.atStart]).toEqual([0, 1, false, true])
    show.prev()
    expect(show.index).toBe(0)
    show.next()
    show.next()
    expect([show.index, show.seen, show.allSeen, show.atEnd]).toEqual([2, 3, true, true])
    show.next()
    expect(show.index).toBe(2)
    const loop = createSlideshow(3, { wrap: true })
    loop.prev()
    expect(loop.index).toBe(2)
    expect(createSlideshow(0).allSeen).toBe(true)
  })
})

describe('system settings', () => {
  const valid = { idle_logout_minutes: 30, max_failed_logins: 5, lock_minutes: 5, audit_retention_days: 0, mail_retention_days: 365 }

  it('accepts the defaults and checks the ranges like the backend', () => {
    expect(validateSettings(valid, t)).toEqual({})
    expect(RANGES.idle_logout_minutes).toEqual([5, 480])
    const errors = validateSettings({ ...valid, idle_logout_minutes: 2, max_failed_logins: 2.5, audit_retention_days: 10, mail_retention_days: '' }, t)
    expect(Object.keys(errors).sort()).toEqual(['audit_retention_days', 'idle_logout_minutes', 'mail_retention_days', 'max_failed_logins'])
    expect(errors.idle_logout_minutes).toBe('settings.error_range:{"min":5,"max":480}')
    expect(errors.audit_retention_days).toBe('settings.error_retention:{"min":30,"max":3650}')
  })
})
