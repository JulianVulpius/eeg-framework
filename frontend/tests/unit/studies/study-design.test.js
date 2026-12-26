import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import StudyDesign from '@/components/domain/studies/StudyDesign.vue'
import { useAuth } from '@/composables/useAuth'
import api from '@/services/api'
import { fakeBrowser, fakeServer, mountPage, pass, restore, t } from '../mountPage.js'

let page, server, group, study
beforeEach(async () => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { username: 'admin', is_admin: true }
  group = { id: 5, name: 'A', page_groups: [1, 2, 3] }
  study = { id: 7, page_groups: [1, 2, 3], devices: [] }
  server = fakeServer(api, ({ url, method, data }) => {
    const record = { 'event-management/groups/5/': group, 'events/7/': study }[url]
    if (record && method === 'patch') Object.assign(record, data)
    return record ? { ...record } : []
  })
  page = await mountPage(StudyDesign, {
    event: { ...study }, groups: [{ ...group }], devices: [],
    appointments: [1, 2, 3, 4].map(id => ({ id, name: `Termin ${id}`, pages: [1] })),
    onGroups: async (done) => { page.props.groups = [{ ...group }]; await done?.() },
    onEvent: async (done) => { page.props.event = { ...study }; await done?.() }
  })
  await pass(10)
})
afterEach(async () => {
  await page.leave()
  restore()
})

describe('two people change the design of a study at once', () => {
  it('an appointment added by somebody else stays when another one moves', async () => {
    group.page_groups = [1, 2, 3, 4]
    await page.click(page.node(node => node.props['aria-label'] === `${t('flow.down')}: Termin 1`))
    await pass(10)
    expect(group.page_groups).toEqual([2, 1, 3, 4])
    expect(server.of('patch').map(call => call.data)).toEqual([{ page_groups: [2, 1, 3, 4] }])
  })
})
