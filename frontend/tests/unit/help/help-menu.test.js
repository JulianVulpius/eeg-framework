import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import TourList from '@/components/help/TourList.vue'
import TourMenu from '@/components/help/TourMenu.vue'
import QuickSearch from '@/components/ui/QuickSearch.vue'
import { useHelpDrawer } from '@/composables/help/useHelpDrawer'
import { useTour } from '@/composables/help/useTour'
import { useAuth } from '@/composables/useAuth'
import { useGlobalModal } from '@/composables/useGlobalModal'
import api from '@/services/api'
import { isShortcutKey } from '@/utils/help/shortcuts'
import { openDialogs } from '@/utils/ui/openDialogs'
import { fakeBrowser, fakeServer, mountPage, pass, restore, t } from '../mountPage.js'

let page, browser
const press = async (key, more = {}) => {
  const event = { key, preventDefault: vi.fn(), ...more }
  browser.listeners.keydown(event)
  await pass()
  return event.preventDefault.mock.calls.length > 0
}
const later = (ms, value) => new Promise(resolve => setTimeout(() => resolve(value), ms))
const drawer = useHelpDrawer()

beforeEach(() => {
  vi.useFakeTimers()
  browser = fakeBrowser()
  useAuth().user.value = { id: 1, username: 'admin', is_admin: true, language: 'de', preferences: {}, roles: [], study_grants: [], tutorial: {} }
})
afterEach(async () => {
  await page?.leave()
  page = null
  drawer.closeHelp()
  openDialogs.length = 0
  restore()
})

describe('F1', () => {
  it('opens and closes the help beside the page and never leaves it', async () => {
    fakeServer(api)
    page = await mountPage(TourMenu, {}, { path: '/sessions/export' })
    expect([await press('F1'), drawer.open.value]).toEqual([true, true])
    expect(drawer.anchor.value).toBeTruthy()
    await press('F1')
    expect([drawer.open.value, page.router.currentRoute.value.path]).toEqual([false, '/sessions/export'])
  })

  it('together with another key belongs to the browser', async () => {
    fakeServer(api)
    page = await mountPage(TourMenu, {}, { path: '/sessions/export' })
    for (const other of ['ctrlKey', 'altKey', 'metaKey']) expect(await press('F1', { [other]: true })).toBe(false)
    expect(drawer.open.value).toBe(false)
  })
})

describe('the practice study on the page of the tours', () => {
  beforeEach(() => { useTour().state.practiceLoaded = false })
  const answer = ({ url }) => (url === 'tutorial/' ? later(300, { tutorial: {}, practice: { event: { id: 1, name: 'Übung' }, subjects: [], groups: [] } }) : {})

  it('has its buttons only once the server answered', async () => {
    fakeServer(api, answer)
    page = await mountPage(TourList)
    const buttons = () => [page.button(t('tour.practice_create')), page.button(t('tour.practice_delete'))].map(Boolean)
    expect(buttons()).toEqual([false, false])
    await pass(400)
    expect(buttons()).toEqual([false, true])
  })

  it('is only deleted after a question', async () => {
    const server = fakeServer(api, answer)
    page = await mountPage(TourList)
    await pass(400)
    await page.click(t('tour.practice_delete'))
    const modal = useGlobalModal()
    expect([modal.isConfirmOpen.value, server.of('delete').length]).toEqual([true, 0])
    modal.confirm()
    await pass(400)
    expect(server.of('delete')).toHaveLength(1)
  })
})

describe('the quick search', () => {
  const isOpen = () => page.parts('QuickSearch')[0].setupState.isOpen
  const start = async () => { fakeServer(api); page = await mountPage(QuickSearch, { menu: [] }) }

  it('opens and closes with Ctrl+K', async () => {
    await start()
    expect([await press('k', { ctrlKey: true }), isOpen()]).toEqual([true, true])
    await press('k', { ctrlKey: true })
    expect(isOpen()).toBe(false)
  })

  it('leaves the keys to the text editor and to an open dialog', async () => {
    await start()
    await press('k', { ctrlKey: true, target: { closest: (part) => part === '.ql-editor' } })
    expect(isOpen()).toBe(false)
    openDialogs.push('other')
    await press('k', { ctrlKey: true })
    expect(isOpen()).toBe(false)
  })

  it('asks only for the records the account may see', async () => {
    useAuth().user.value = { ...useAuth().user.value, is_admin: false, levels: { subjects: 'view' } }
    const server = fakeServer(api)
    page = await mountPage(QuickSearch, { menu: [] })
    await press('k', { ctrlKey: true })
    await pass(10)
    expect(server.calls.map(call => call.url)).toEqual(['subjects/'])
  })
})

describe('keyboard shortcuts', () => {
  it('the key ? opens the shortcuts - not while typing', () => {
    expect(isShortcutKey({ key: '?', target: { tagName: 'BODY' } })).toBe(true)
    expect(isShortcutKey({ key: '?', target: { tagName: 'INPUT' } })).toBe(false)
    expect(isShortcutKey({ key: '?', target: { tagName: 'DIV', isContentEditable: true } })).toBe(false)
    expect(isShortcutKey({ key: '?', ctrlKey: true, target: { tagName: 'BODY' } })).toBe(false)
    expect(isShortcutKey({ key: 'k', target: { tagName: 'BODY' } })).toBe(false)
  })
})
