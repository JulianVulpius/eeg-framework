import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import SessionList from '@/components/domain/sessions/SessionList.vue'
import SessionStartCard from '@/components/domain/sessions/SessionStartCard.vue'
import SessionSubjectDialog from '@/components/domain/sessions/SessionSubjectDialog.vue'
import { useAuth } from '@/composables/useAuth'
import { useGlobalModal } from '@/composables/useGlobalModal'
import api from '@/services/api'
import {
  activeFilterCount, DEFAULT_SESSION_FILTERS, exportQuery, sessionMatches, stateBadge
} from '@/utils/sessions/sessionFilters'
import { matchesText, nextAppointment, nextInLine, plannedRows, sections } from '@/utils/sessions/sessionPlan'
import SessionsView from '@/views/sessions/SessionsView.vue'
import { fakeBrowser, fakeServer, mountPage, offline, pass, refused, restore, t, textOf } from '../mountPage.js'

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
    expect(nextAppointment(group, [session(1, 1, 10, { event: 6 })], 1, 5)).toEqual({ pageGroupId: 10, order: 1 })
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

describe('who is next after a session', () => {
  const waiting = (...rows) => rows.map(([identifier, phaseOrder]) => ({ identifier, phaseOrder }))
  const after = (identifier, order, rows) => nextInLine(rows, { subject_identifier: identifier, phase_order: order })?.identifier

  it('is the following identifier with the same appointment, counted as people count', () => {
    const rows = waiting(['P10', 1], ['P9', 1], ['P8', 2], ['P2', 1])
    expect(after('P7', 1, rows)).toBe('P9')
    expect(after('P9', 1, rows)).toBe('P10')
    expect(after('P7', 2, rows)).toBe('P8')
  })

  it('starts again with those left behind and names nobody when all are through', () => {
    const rows = waiting(['P2', 1], ['P3', 1])
    expect(after('P7', 1, rows)).toBe('P2')
    expect(after('P7', 2, rows)).toBeUndefined()
    expect(after('P7', 1, [])).toBeUndefined()
  })
})

describe('a session started by mistake', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    fakeBrowser()
  })
  afterEach(restore)
  const empty = { state: 'empty', has_notes: false, device_setups: 0 }
  const shown = async (levels, status = empty, more = {}, props = {}) => {
    useAuth().user.value = { levels, study_grants: [] }
    const taken = []
    const list = await mountPage(SessionList, {
      groups: { open: [{ id: 4, eventId: 5, subjectName: 'P7', raw: {}, ...more }], planned: [], complete: [] }, statuses: { 4: status },
      onDiscardSession: () => taken.push('discard'), onDeleteSession: () => taken.push('delete'), ...props
    })
    const action = list.parts('TableActionButtons')[0].setupState.actions.find(entry => entry.key === 'delete')
    action?.run()
    await list.leave()
    return [action?.label ?? '', ...taken]
  }

  it('the pencil changes answers, the sign of a note opens the note', async () => {
    useAuth().user.value = { levels: { sessions: 'edit' }, study_grants: [] }
    const list = await mountPage(SessionList, { groups: { open: [], planned: [], complete: [{ id: 4, eventId: 5, subjectName: 'P7', raw: {} }] }, statuses: { 4: empty } })
    const { actions } = list.parts('TableActionButtons')[0].setupState
    expect(actions.filter(({ key }) => ['edit', 'reopen'].includes(key)).map(({ key, icon }) => [key, icon])).toEqual([['edit', 'text'], ['reopen', 'pencil']])
    await list.leave()
  })

  it('can be discarded with the right to edit, as long as it is empty', async () => {
    expect(await shown({ sessions: 'edit' })).toEqual(['Leere Sitzung verwerfen', 'discard'])
    expect(await shown({ sessions: 'delete' })).toEqual(['Leere Sitzung verwerfen', 'discard'])
    expect(await shown({ sessions: 'view' })).toEqual([''])
  })

  it('needs the right to delete as soon as something belongs to it', async () => {
    const cases = [
      [{ ...empty, state: 'started' }], [{ ...empty, has_notes: true }], [{ ...empty, device_setups: 1 }], [{ ...empty, earlier_runs: true }],
      [empty, { subjectEntry: true }],
      [empty, { takeHome: { created_at: '2026-12-01' } }], [empty, {}, { metadataPresence: { 4: true } }]
    ]
    for (const [status, more, props] of cases) {
      expect(await shown({ sessions: 'edit' }, status, more, props), JSON.stringify([status, more, props])).toEqual([''])
      expect(await shown({ sessions: 'delete' }, status, more, props)).toEqual(['Löschen', 'delete'])
    }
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

describe('a session under the wrong identifier', () => {
  const people = [{ id: 5, identifier: 'P05' }, { id: 11, identifier: 'P11', firstname: 'Anna' }, { id: 12, identifier: 'P12' }, { id: 13, identifier: 'P13' }]
  const assignments = [5, 11, 12].map(subject => ({ event: 5, subject, group: 1 }))
  const wrong = { id: 4, eventId: 5, subjectId: 5, label: 'P05 · T1', pageGroupName: 'T1', raw: { subject_identifier: 'P05' } }
  let page, server
  beforeEach(() => {
    vi.useFakeTimers()
    fakeBrowser()
    useAuth().user.value = { levels: { sessions: 'edit' }, study_grants: [] }
  })
  afterEach(async () => {
    await page.leave()
    restore()
  })

  it('goes to the right subject, changes places with their session, or the dialog says why not', async () => {
    const answers = {
      11: { problem: null, group: null, order: 1, swap: { id: 9, start_datetime: '2026-12-03T10:00:00Z' }, links_end: true },
      12: { problem: 'no_appointment', group: 'Kontrolle' }
    }
    let trouble = offline()
    server = fakeServer(api, ({ method, params }) => {
      if (method === 'post' && trouble) throw trouble
      return answers[params?.to] ?? {}
    })
    const told = []
    page = await mountPage(SessionSubjectDialog, { session: wrong, subjects: people, assignments, onSaved: () => told.push('saved'), onClose: () => told.push('close') })
    const dialog = page.parts('SessionSubjectDialog')[0].setupState
    const send = () => page.nodes(node => node.type === 'button' && node.props.type === 'submit')[0]
    expect([dialog.options, send().props.disabled]).toEqual([[{ id: 11, name: 'P11 (Anna)' }, { id: 12, name: 'P12' }], true])
    dialog.chosen = 12
    await pass(10)
    expect([page.text.includes('P12 gehört zur Gruppe „Kontrolle“, und dort gibt es „T1“ nicht.'), send().props.disabled]).toEqual([true, true])
    dialog.chosen = 11
    await pass(10)
    expect(page.text).toMatch(/P11 hat „T1“ schon, gestartet am 03\.12\.2026.* Diese gehört danach P11, die andere P05.*gelten danach nicht mehr/)
    expect(textOf(send())).toBe('Sitzungen tauschen')
    await dialog.assign()
    expect([told, dialog.busy], 'without the server the dialog stays').toEqual([[], false])
    trouble = refused(409, { error_code: 'REASSIGNMENT_OUTDATED', detail: 'Inzwischen geändert.' })
    await dialog.assign()
    expect([told.splice(0), useGlobalModal().warningMessage.value]).toEqual([['close', 'saved'], 'Inzwischen geändert.'])
    trouble = null
    await dialog.assign()
    expect([server.of('post sessions/4/reassign/').at(-1).data, told]).toEqual([{ to: 11, from: 5, swap: 9 }, ['close', 'saved']])
  })

  it('is not continued from a list that still names the former subject', async () => {
    const lists = {
      'sessions/': [{ id: 4, event: 5, subject: 5, page_group: 10, start_datetime: '2026-12-03T10:00:00Z' }], 'sessions/status/': { 4: { state: 'started' } },
      'events/': [{ id: 5, name: 'S' }], 'subjects/': people, 'page-groups/': [{ id: 10, name: 'T1' }]
    }
    let now = 11
    server = fakeServer(api, ({ url }) => (url === 'sessions/4/' ? { subject: now, subject_identifier: 'P11' } : lists[url] ?? []))
    page = await mountPage(SessionsView, {}, { path: '/sessions/list' })
    await pass(10)
    await page.click(page.node('session-continue'))
    await pass(10)
    expect(useGlobalModal().warningMessage.value).toBe(t('views.sessions.reassign.list_outdated', { from: 'P05', to: 'P11' }))
    expect([page.router.currentRoute.value.path, server.of('get sessions/status/').length]).toEqual(['/sessions/list', 2])
    now = 5
    await page.click(page.node('session-continue'))
    await pass(10)
    expect(page.router.currentRoute.value.fullPath).toBe('/sessions/runner?sessionId=4&scope=ALL')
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
