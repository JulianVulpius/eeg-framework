import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import StudyDesign from '@/components/domain/studies/StudyDesign.vue'
import { useAuth } from '@/composables/useAuth'
import api from '@/services/api'
import EventDetailView from '@/views/studies/EventDetailView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, restore, t } from '../mountPage.js'

let page, server, group, other, study
beforeEach(async () => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { username: 'admin', is_admin: true }
  group = { id: 5, name: 'A', page_groups: [1, 2, 3] }
  other = { id: 6, name: 'B', page_groups: [2, 3] }
  study = { id: 7, page_groups: [1, 2, 3], devices: [] }
  server = fakeServer(api, ({ url, method, data }) => {
    if (url === 'event-management/groups/') return [{ ...group }, { ...other }]
    const record = { 'event-management/groups/5/': group, 'events/7/': study }[url]
    if (record && method === 'patch') Object.assign(record, data)
    return record ? { ...record } : []
  })
  page = await mountPage(StudyDesign, {
    event: { ...study }, groups: [{ ...group }, { ...other }], devices: [],
    appointments: [1, 2, 3, 4].map(id => ({ id, name: `Termin ${id}`, pages: [1] })),
    onGroups: async (done) => { page.props.groups = [{ ...group }, { ...other }]; await done?.() },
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
    await page.click(page.node(node => node.props['aria-label'] === `${t('actions.move_down')}: Termin 1`))
    await pass(10)
    expect(group.page_groups).toEqual([2, 1, 3, 4])
    expect(server.of('patch').map(call => call.data)).toEqual([{ page_groups: [2, 1, 3, 4] }])
  })

  it('an appointment somebody else just put into another group stays in the study', async () => {
    const takeOut = () => page.parts('RowMenu').flatMap(menu => menu.props.actions).find(action => action.key === 'remove-step').run()
    other.page_groups = [2, 3, 1]
    takeOut()
    await pass(20)
    expect([group.page_groups, study.page_groups]).toEqual([[2, 3], [1, 2, 3]])
    other.page_groups = []
    takeOut()
    await pass(20)
    expect([group.page_groups, study.page_groups]).toEqual([[3], [1, 3]])
  })
})

it('the first role of a study can be given to somebody at once', async () => {
  await page.leave()
  const roles = []
  fakeServer(api, ({ url, method, data }) => {
    if (method === 'post') return roles.push({ id: 1, permissions: {}, ...data })
    if (url === 'events/7/') return study
    return url.startsWith('event-management/roles/') ? [...roles] : []
  })
  page = await mountPage(EventDetailView, {}, { path: '/events/7?tab=team', route: '/events/:id' })
  await pass(10)
  const isLocked = () => page.button(t('study_roles.add_staff')).props.disabled
  expect(isLocked()).toBe(true)
  const dialog = page.parts('EventRolesTab')[0].setupState
  dialog.openModal()
  dialog.form.name = 'Hilfskraft'
  await dialog.saveRole()
  await pass(10)
  expect(isLocked()).toBe(false)
})
