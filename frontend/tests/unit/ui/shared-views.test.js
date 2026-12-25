import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useAuth } from '@/composables/useAuth'
import api from '@/services/api'
import { isFullscreen, toggleFullscreen } from '@/utils/ui/fullscreen'
import CombinedReportView from '@/views/sessions/CombinedReportView.vue'
import PageView from '@/views/studies/PageView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, restore, t } from '../mountPage.js'

const { shown, empty } = vi.hoisted(() => {
  const seen = []
  return {
    shown: seen,
    empty: (name) => ({ default: { __name: name, inheritAttrs: false, setup (_props, { attrs }) { seen.push([name, attrs]); return () => null } } })
  }
})
vi.mock('@/components/domain/sessions/SessionReportDisplay.vue', () => empty('report'))
vi.mock('@/components/domain/studies/PageBuilder.vue', () => empty('builder'))
vi.mock('@/components/domain/studies/BuilderHead.vue', () => empty('head'))

let server, page
beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  shown.length = 0
  server = fakeServer(api, ({ url }) => {
    if (url === 'auth/state/') return { user: { is_admin: true } }
    if (url === 'locations/') return [{ id: 4, name: 'Labor 2' }]
    if (url.startsWith('sessions/?')) return [{ id: 8, start_datetime: '2026-05-02T10:00:00Z', location: 4 }, { id: 9, start_datetime: '2026-05-01T10:00:00Z', location: null }]
    if (url.endsWith('/report/')) return { session_id: Number(url.split('/')[1]), page_group_name: 'Termin A' }
    return { id: 7, name: 'Fragebogen' }
  })
})
afterEach(async () => {
  if (page) await page.leave()
  page = null
  restore()
})
const asked = () => server.calls.map(call => call.url).filter(url => url !== 'auth/state/')

describe('one view for the reports of a person and of an appointment', () => {
  it.each([
    ['subject', '?eventId=3&subjectId=5', 'sessions/?event=3&subject=5', () => t('views.report.combined_title')],
    ['page_group', '?eventId=3&pageGroupId=6', 'sessions/?event=3&page_group=6', () => 'Termin A']
  ])('%s: asks for its own sessions and shows them by date with their place', async (of, query, first, title) => {
    page = await mountPage(CombinedReportView, { of }, { path: `/sessions/reports/x${query}` })
    await pass(20)
    expect(asked()).toEqual([first, 'locations/', 'sessions/9/report/', 'sessions/8/report/'])
    expect(shown.map(([, attrs]) => [attrs.report.session_id, attrs.report.location_name])).toEqual([[9, '-'], [8, 'Labor 2']])
    expect(page.text).toContain(title())
  })

  it('asks nothing without a choice', async () => {
    page = await mountPage(CombinedReportView, { of: 'page_group' }, { path: '/sessions/reports/x?eventId=3&subjectId=5' })
    await pass(20)
    expect([asked(), shown]).toEqual([[], []])
  })
})

describe('one view for building a page and an appointment', () => {
  it.each([
    ['page', 'pages', 'pageId', 'page'],
    ['page_group', 'page-groups', 'groupId', 'page-group']
  ])('%s: loads and builds its own table', async (kind, endpoint, idName, category) => {
    await useAuth().refresh()
    page = await mountPage(PageView, { kind }, { path: `/events/${endpoint}/7`, route: `/events/${endpoint}/:id` })
    await pass(20)
    expect(asked()).toEqual([`${endpoint}/7/`])
    const parts = Object.fromEntries(shown)
    expect(parts.head).toMatchObject({ endpoint, category, list: `/events/${endpoint}` })
    expect(parts.builder).toMatchObject({ [idName]: 7 })
    expect(Object.keys(parts.builder)).not.toContain(idName === 'pageId' ? 'groupId' : 'pageId')
  })
})

describe('full screen', () => {
  it('in and out, a refusal of the browser stays quiet', async () => {
    const calls = []
    const doc = {
      fullscreenElement: null,
      documentElement: { requestFullscreen: () => { calls.push('in'); return Promise.reject(new Error('no gesture')) } },
      exitFullscreen: () => { calls.push('out'); return Promise.resolve() }
    }
    expect(isFullscreen(doc)).toBe(false)
    await toggleFullscreen(doc)
    doc.fullscreenElement = {}
    await toggleFullscreen(doc)
    expect(calls).toEqual(['in', 'out'])
    await toggleFullscreen(null)
  })
})
