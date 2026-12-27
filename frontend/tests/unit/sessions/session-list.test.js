import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import SessionStartCard from '@/components/domain/sessions/SessionStartCard.vue'
import api from '@/services/api'
import {
  activeFilterCount, DEFAULT_SESSION_FILTERS, exportQuery, sessionMatches, stateBadge
} from '@/utils/sessions/sessionFilters'
import { matchesText, nextAppointment, plannedRows, sections } from '@/utils/sessions/sessionPlan'
import { fakeBrowser, fakeServer, mountPage, pass, restore } from '../mountPage.js'

describe('Session list filters', () => {
  const session = {
    id: 1, event: 7, subject: 11, page_group: 5, location: 2, notes: 'Elektrode Fz neu gesetzt',
    start_datetime: '2026-03-05T10:00:00'
  }
  const status = {
    state: 'started', pages_total: 4, pages_complete: 2, recordings: 1, xdf: 1, trigger_check: 'partial',
    documents_open: 0, channels_not_good: 2, has_notes: true
  }

  it('filters by date range, phase, location and notes', () => {
    expect(sessionMatches(session, status, {})).toBe(true)
    expect(sessionMatches(session, status, { dateFrom: '2026-03-05', dateTo: '2026-03-05' })).toBe(true)
    expect(sessionMatches(session, status, { dateFrom: '2026-03-06' })).toBe(false)
    expect(sessionMatches(session, status, { dateTo: '2026-03-04' })).toBe(false)
    expect(sessionMatches(session, status, { pageGroup: '5' })).toBe(true)
    expect(sessionMatches(session, status, { pageGroup: 6 })).toBe(false)
    expect(sessionMatches(session, status, { location: '2' })).toBe(true)
    expect(sessionMatches(session, status, { location: 'none' })).toBe(false)
    expect(sessionMatches({ ...session, location: null }, status, { location: 'none' })).toBe(true)
    expect(sessionMatches(session, status, { notes: '  fz ' })).toBe(true)
    expect(sessionMatches(session, status, { notes: 'Cz' })).toBe(false)
  })

  it('filters by state and data, and hides sessions whose state is still loading', () => {
    expect(sessionMatches(session, status, { state: 'started' })).toBe(true)
    expect(sessionMatches(session, status, { state: 'complete' })).toBe(false)
    expect(sessionMatches(session, undefined, { state: 'started' })).toBe(false)
    expect(sessionMatches(session, undefined, { notes: 'fz' })).toBe(true)
    const cases = {
      with_recordings: true, without_recordings: false, xdf: true, trigger_issue: true,
      documents_open: false, channel_issue: true, with_notes: true
    }
    for (const [data, expected] of Object.entries(cases)) {
      expect(sessionMatches(session, status, { data })).toBe(expected)
    }
    expect(sessionMatches(session, { ...status, trigger_check: 'ok' }, { data: 'trigger_issue' })).toBe(false)
    expect(sessionMatches(session, { ...status, recordings: 0 }, { data: 'without_recordings' })).toBe(true)
  })

  it('counts active filters and passes what the export understands', () => {
    expect(activeFilterCount(DEFAULT_SESSION_FILTERS)).toBe(0)
    expect(activeFilterCount({ dateFrom: '2026-01-01', notes: '  ', state: 'complete' })).toBe(2)
    expect(exportQuery({ dateFrom: '2026-01-01', pageGroup: 5, state: 'complete' }, [session, { ...session, id: 2 }]))
      .toEqual({ date_from: '2026-01-01', page_group: '5', event: '7', subject: '11' })
    expect(exportQuery({}, [session, { ...session, id: 2, event: 8, subject: 12 }])).toEqual({})
  })

  it('shows a state badge with the pages', () => {
    expect(stateBadge(status)).toEqual({ key: 'started', cls: 'badge-warning', pages: '2/4' })
    expect(stateBadge({ state: 'complete', pages_total: 0, pages_complete: 0 }))
      .toEqual({ key: 'complete', cls: 'badge-success', pages: '' })
    expect(stateBadge(null)).toBe(null)
  })
})

const group = { id: 1, page_groups: [10, 11, 12] }
const session = (id, subject, pageGroup, more = {}) => ({ id, event: 5, subject, page_group: pageGroup, start_datetime: `2026-12-0${id}T10:00:00Z`, ...more })

describe('which appointment comes next', () => {
  it('takes the first appointment of the group without a session', () => {
    expect(nextAppointment(group, [], 1, 5)).toEqual({ pageGroupId: 10, order: 1 })
    expect(nextAppointment(group, [session(1, 1, 10), session(2, 2, 11)], 1, 5)).toEqual({ pageGroupId: 11, order: 2 })
    expect(nextAppointment(group, [session(1, 1, 10), session(2, 1, 11), session(3, 1, 12)], 1, 5)).toBe(null)
    expect(nextAppointment(undefined, [], 1, 5)).toBe(null)
  })

  it('lists people who may start: with a group, without an open session, not in studies that have ended', () => {
    const base = {
      groups: [group], events: [{ id: 5, event_end: null }, { id: 6, event_end: '2026-01-01T00:00:00Z' }], today: '2026-12-22',
      assignments: [{ event: 5, subject: 1, group: 1 }, { event: 5, subject: 2, group: 1 }, { event: 5, subject: 3, group: null }, { event: 6, subject: 4, group: 1 }],
      sessions: [session(1, 1, 10), session(2, 2, 10)], statuses: { 1: { state: 'complete' }, 2: { state: 'started' } }
    }
    expect(plannedRows(base).map(row => [row.subjectId, row.pageGroupId, row.phaseOrder])).toEqual([[1, 11, 2]])
    expect(plannedRows({ ...base, study: 6 }).map(row => row.subjectId)).toEqual([4])
  })
})

describe('the list of sessions', () => {
  const row = (raw, more = {}) => ({ id: raw.id, raw, subjectName: `P-00${raw.subject} (Anna Becker)`, pageGroupName: 'Termin A', ...more })

  it('splits into open, next and complete, newest first', () => {
    const rows = [row(session(1, 1, 10)), row(session(2, 2, 10)), row(session(3, 3, 10)), row(session(4, 4, 10))]
    const statuses = { 1: { state: 'complete' }, 2: { state: 'started' }, 3: { state: 'empty' }, 4: { state: 'complete' } }
    const planned = [{ subjectName: 'P-10' }, { subjectName: 'P-9' }]
    const result = sections({ sessions: rows, planned, statuses, filters: { ...DEFAULT_SESSION_FILTERS }, text: '' })
    expect(result.open.map(r => r.id)).toEqual([3, 2])
    expect(result.complete.map(r => r.id)).toEqual([4, 1])
    expect(result.planned.map(r => r.subjectName)).toEqual(['P-9', 'P-10'])
  })

  it('finds every word of the search in any column', () => {
    const entry = row(session(1, 1, 10), { notes: 'Elektrode Cz nachgegelt' })
    expect(matchesText(entry, 'anna cz')).toBe(true)
    expect(matchesText(entry, 'anna oz')).toBe(false)
    expect(matchesText(entry, '  ')).toBe(true)
  })
})

describe('starting the locked window', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    fakeBrowser()
  })
  afterEach(restore)

  it('tells the server which pages the team opens for the subject', async () => {
    const server = fakeServer(api)
    const lists = Object.fromEntries(['events', 'subjects', 'pageGroups', 'locations', 'groups', 'assignments', 'sessions'].map(name => [name, []]))
    const card = await mountPage(SessionStartCard, lists)
    const choices = card.parts('SessionStartCard')[0].setupState
    choices.mode = 'locked'
    await pass()
    await card.use.open(8)
    choices.scope = 'ALL'
    await card.use.open(8)
    expect(server.of('auth/kiosk/start/').map(call => call.data)).toEqual([{ session: 8, scope: 'SUBJECT' }, { session: 8, scope: 'ALL' }])
    await card.leave()
  })
})
