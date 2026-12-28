import process from 'node:process'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { fileStamp, formatDay, formatDayTime, localClock, localDay } from '@/utils/dates'
import { noSuchDay, parseDateText } from '@/utils/ui/dateInput'
import { buildLogTxt } from '@/utils/sessions/presentation'
import { read, rel, sourceFiles } from '../support'

describe('today shortly after midnight in Berlin', () => {
  const zone = process.env.TZ

  beforeEach(() => {
    process.env.TZ = 'Europe/Berlin'
    vi.useFakeTimers()
  })
  afterEach(() => {
    vi.useRealTimers()
    if (zone === undefined) delete process.env.TZ
    else process.env.TZ = zone
  })

  it.each([
    ['winter', '2026-03-04T23:30:00Z', '2026-03-05', '00:30', '2026-03-05-00-30-00'],
    ['summer', '2026-07-31T22:10:05Z', '2026-08-01', '00:10', '2026-08-01-00-10-05'],
    ['new year', '2026-12-31T23:05:00Z', '2027-01-01', '00:05', '2027-01-01-00-05-00']
  ])('is the day on the calendar (%s)', (_name, now, day, clock, stamp) => {
    vi.setSystemTime(new Date(now))
    expect([localDay(), localClock(), fileStamp()]).toEqual([day, clock, stamp])
    expect(buildLogTxt([], { playlistName: 'x', statusText: () => '' })).toContain(`Date: ${day}\n`)
  })

  it('a day without a time never moves', () => {
    const day = '2026-03-05'
    expect([localDay(day), formatDay(day), formatDayTime(day, 'en')]).toEqual([day, '05.03.2026', day])
    expect([localDay(''), localDay('unsinn'), localClock('2026-03-05')]).toEqual(['', '', ''])
  })
})

describe('a day that is written well but does not exist', () => {
  it('is told apart from text that is no date', () => {
    const wrong = [['31.02.2026', 'date'], ['30/2/26', 'date'], ['2026-02-30', 'date'], ['31.4.2026 14:00', 'datetime'],
      ['2026-13-01T08:00', 'datetime']]
    for (const [text, kind] of wrong) {
      expect(parseDateText(text, kind), text).toBeNull()
      expect(noSuchDay(text), text).toBe(true)
    }
    for (const text of ['', 'gestern', '12', '5.3.', 'am 31.02.2026', null]) expect(noSuchDay(text), String(text)).toBe(false)
    expect(parseDateText('29.02.2028')).toBe('2028-02-29')
  })
})

describe('date and time on every page', () => {
  it('come from the helpers of the app, never in the form of the browser', () => {
    const own = sourceFiles().filter(file => /toLocale(Date|Time)String|dateStyle|timeStyle/.test(read(file))).map(rel)
    expect(own).toEqual([])
  })
})
