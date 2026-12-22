import fs from 'node:fs'
import { createSSRApp, h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { createI18n } from 'vue-i18n'
import { describe, expect, it } from 'vitest'
import de from '@/locales/de.json'
import DateInput from '@/components/ui/DateInput.vue'
import MetadataValueInput from '@/components/ui/MetadataValueInput.vue'
import { dateText, parseDateText } from '@/utils/dateInput'
import { DEFAULT_SESSION_FILTERS } from '@/utils/sessionFilters'
import { matchesText, nextAppointment, plannedRows, sections } from '@/utils/sessionPlan'

const read = (file) => fs.readFileSync(`src/${file}`, 'utf8')
const render = (component, props) => {
  const app = createSSRApp({ render: () => h(component, props) })
  app.use(createI18n({ legacy: false, locale: 'de', messages: { de } }))
  return renderToString(app)
}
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

  it('the old addresses lead to the new page and keep what follows the question mark', () => {
    const router = read('router/index.js')
    for (const old of ['launcher', 'history']) {
      expect(router).toMatch(new RegExp(`path: 'sessions/${old}',\\s+redirect: \\(to\\) => \\(\\{ path: '/sessions/list', query: to\\.query \\}\\)`))
    }
  })
})

describe('dates typed by hand', () => {
  it('reads what people write', () => {
    const day = (text) => parseDateText(text, 'date', 'de', 2026)
    for (const text of ['1.2.2026', '01.02.2026', '01022026', '1/2/26', '1. 2. 2026', '2026-02-01']) expect(day(text), text).toBe('2026-02-01')
    expect(day('24.12.85')).toBe('1985-12-24')
    expect(day('')).toBe('')
    for (const text of ['31.02.2026', '29.02.2025', '1.2.', 'morgen', '13.13.2026']) expect(day(text), text).toBe(null)
    expect(day('29.02.2028')).toBe('2028-02-29')
    expect(parseDateText('2026-02-01', 'date', 'en')).toBe('2026-02-01')
    expect(parseDateText('2/1/2026', 'date', 'en'), 'day or month first? better ask').toBe(null)
  })

  it('reads times and both together', () => {
    for (const [text, clock] of [['9:30', '09:30'], ['930', '09:30'], ['9.30', '09:30'], ['14', '14:00'], ['0:05', '00:05']]) expect(parseDateText(text, 'time'), text).toBe(clock)
    for (const text of ['24:00', '9:75', 'früh']) expect(parseDateText(text, 'time'), text).toBe(null)
    for (const text of ['1.2.2026 9:30', '01.02.2026, 09:30', '2026-02-01T09:30', '010220260930']) expect(parseDateText(text, 'datetime', 'de', 2026), text).toBe('2026-02-01T09:30')
    expect(parseDateText('1.2.2026', 'datetime', 'de', 2026)).toBe(null)
  })

  it('writes them in the language of the app and back again', () => {
    expect(dateText('2026-02-01', 'date', 'de')).toBe('01.02.2026')
    expect(dateText('2026-02-01', 'date', 'en')).toBe('2026-02-01')
    expect(dateText('2026-02-01T09:30', 'datetime', 'de')).toBe('01.02.2026 09:30')
    for (const lang of ['de', 'en']) for (const [kind, value] of [['date', '2024-02-29'], ['time', '23:59'], ['datetime', '1999-12-31T00:00']]) {
      expect(parseDateText(dateText(value, kind, lang), kind, lang, 2026)).toBe(value)
    }
  })

  it('the field shows the day in the order of the app and offers the calendar', async () => {
    const html = await render(DateInput, { modelValue: '2026-02-01', id: 'tag', min: '2026-01-10' })
    expect(html).toMatch(/<input[^>]*type="text"[^>]*value="01\.02\.2026"[^>]*placeholder="TT\.MM\.JJJJ"/)
    expect(html).toMatch(/<input[^>]*type="date"[^>]*tabindex="-1"[^>]*aria-hidden="true"[^>]*value="2026-02-01"[^>]*min="2026-01-10"/)
    expect(await render(DateInput, { modelValue: '09:30', kind: 'time' })).not.toContain('type="date"')
  })

  it('no page uses the field of the browser any more, because it follows Windows and not the app', () => {
    const files = fs.readdirSync('src', { recursive: true }).filter(name => String(name).endsWith('.vue') && !String(name).endsWith('DateInput.vue'))
    expect(files.length).toBeGreaterThan(100)
    const native = files.filter(name => /type="(date|time|datetime-local)"/.test(read(name)))
    expect(native).toEqual([])
  })
})

describe('answers nobody gave are not stored as answers', () => {
  const field = (definition, props = {}) => render(MetadataValueInput, { def: definition, modelValue: '', inputId: 'f', ...props })
  const checked = (html) => [...html.matchAll(/<input[^>]*type="radio"[^>]*>/g)].map(match => / checked/.test(match[0]))

  it('yes and no are two choices, and at first neither is chosen', async () => {
    const bool = { id: 1, expected_data_type: 'BOOLEAN' }
    expect(checked(await field(bool))).toEqual([false, false])
    expect(checked(await field(bool, { modelValue: true }))).toEqual([true, false])
    expect(checked(await field(bool, { modelValue: false }))).toEqual([false, true])
  })

  it('a ranking asks for a confirmation until it is answered', async () => {
    const ranking = { id: 2, expected_data_type: 'RANKING', choices: ['A', 'B', 'C'] }
    expect(await field(ranking)).toContain('data-testid="ranking-keep"')
    expect(await field(ranking, { modelValue: ['B', 'A', 'C'] })).not.toContain('data-testid="ranking-keep"')
  })
})

describe('the running session shows the session only', () => {
  it('no menu around it, and group and identifier only for the team', () => {
    const router = read('router/index.js')
    expect(router.match(/meta: \{ calm: true \}/g)).toHaveLength(2)
    expect(read('layouts/MainLayout.vue')).toMatch(/<aside v-if="!calm"/)
    expect(read('components/domain/runner/RunnerMenu.vue')).toContain('v-if="team && info"')
    expect(read('views/session/SessionRunnerView.vue')).toContain(':team="!selfMode"')
  })
})
