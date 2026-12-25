import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useAuth } from '@/composables/useAuth'
import api from '@/services/api'
import CombinedReportView from '@/views/sessions/CombinedReportView.vue'
import SessionRunnerView from '@/views/sessions/SessionRunnerView.vue'
import SingleSessionReportView from '@/views/sessions/SingleSessionReportView.vue'
import RunnerMenu from '@/components/domain/runner/RunnerMenu.vue'
import { fakeBrowser, fakeServer, mountPage, pass, refused, restore, t } from '../mountPage.js'

let page, server
const show = async (view, path, answer, props = {}) => {
  server = fakeServer(api, answer)
  page = await mountPage(view, props, { path })
  await pass(20)
}

beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { id: 1, is_admin: true, language: 'de', preferences: {}, roles: [], study_grants: [] }
})
afterEach(async () => {
  await page?.leave()
  page = null
  restore()
})

describe('a page opened with a broken address says so', () => {
  it.each([
    [SingleSessionReportView, '/sessions/reports/single'], [SingleSessionReportView, '/sessions/reports/single?sessionId=undefined'],
    [CombinedReportView, '/sessions/reports/subject?subjectId=abc', { of: 'subject' }]
  ])('report %#', async (view, path, props) => {
    await show(view, path, undefined, props)
    expect(server.calls).toEqual([])
    expect(page.parts('ReportUnavailable')).toHaveLength(1)
  })

  it('a session without its number asks nothing and names the reason', async () => {
    await show(SessionRunnerView, '/sessions/runner')
    expect(server.of('blueprint')).toEqual([])
    expect(page.text).toContain(t('views.runner.no_session'))
  })

  it('a session that cannot be loaded offers another try', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    await show(SessionRunnerView, '/sessions/runner?sessionId=9', () => { throw refused(404) })
    expect(page.node('runner-load-failed')).toBeTruthy()
    const asked = server.of('blueprint').length
    await page.click(t('views.runner.retry'))
    expect(server.of('blueprint').length).toBe(asked + 1)
  })
})

describe('the menu of a running session', () => {
  const open = async (props) => {
    page = await mountPage(RunnerMenu, { sessionId: 4, info: 'Gruppe B · VP-07', ...props })
    await page.click(page.node('runner-menu'))
  }

  it('shows group and identifier to the team only', async () => {
    await open({ team: true })
    expect(page.text).toContain('Gruppe B · VP-07')
    await page.leave()
    await open({ team: false })
    expect(page.text).not.toContain('Gruppe B')
    expect(page.nodes(node => String(node.props.href).includes('/sessions/control'))).toEqual([])
  })
})
