import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'
import api, { setAuthHandlers } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { holdAwake, releaseAwake, useIdleLogout } from '@/composables/useIdleLogout'
import { holdUnsaved } from '@/composables/useUnsaved'
import { followOtherTabs, tellOtherTabs } from '@/composables/useOtherTabs'
import { fakeBrowser, fakeServer, mountPage, offline, pass, refused, restore } from '../mountPage.js'

const MINUTE = 60000
let browser
beforeEach(() => {
  vi.useFakeTimers({ now: new Date('2026-12-26T10:00:00') })
  browser = fakeBrowser()
})
afterEach(restore)

describe('automatic sign-out with several tabs', () => {
  const openTab = async (minutes = 30) => {
    const [onIdle, onSoon] = [vi.fn(), vi.fn()]
    const page = await mountPage({ setup: () => { useIdleLogout({ minutes, onIdle, onSoon }) }, render: () => null })
    return { onIdle, onSoon, page, use: browser.listeners.mousemove }
  }

  it('a tab nobody looks at does not sign out the tab that is used', async () => {
    const [used, resting] = [await openTab(), await openTab()]
    for (let minute = 0; minute < 45; minute++) {
      used.use()
      await pass(MINUTE)
    }
    expect([used.onIdle.mock.calls.length, resting.onIdle.mock.calls.length]).toEqual([0, 0])
    await pass(31 * MINUTE)
    expect(used.onIdle).toHaveBeenCalled()
    await used.page.leave()
    await resting.page.leave()
  })

  it('all tabs sign out when nobody is there, also the one that is not told because it holds input', async () => {
    const tabs = [await openTab(), await openTab()]
    await pass(29 * MINUTE)
    expect(tabs.map(tab => tab.onIdle.mock.calls.length)).toEqual([0, 0])
    await pass(2 * MINUTE)
    expect(tabs.map(tab => tab.onIdle.mock.calls.length)).toEqual([1, 1])
    for (const tab of tabs) await tab.page.leave()
  })

  it('every tab is told a minute before, so that none signs out while another still has to save', async () => {
    const tabs = [await openTab(), await openTab()]
    const told = () => tabs.map(tab => [tab.onSoon.mock.calls.length > 0, tab.onIdle.mock.calls.length > 0])
    await pass(28.5 * MINUTE)
    expect(told()).toEqual([[false, false], [false, false]])
    await pass(MINUTE)
    expect(told()).toEqual([[true, false], [true, false]])
    for (const tab of tabs) await tab.page.leave()
  })

  it('a clock that was set back does not switch the sign-out off', async () => {
    const tab = await openTab()
    browser.stored.set('eeg-last-use', String(Date.now() + 24 * 60 * MINUTE))
    await pass(31 * MINUTE)
    expect(tab.onIdle).toHaveBeenCalledOnce()
    await tab.page.leave()
  })
})

describe('signing out in another tab', () => {
  const auth = { user: ref(null), isLoggedIn: ref(true), kioskSession: ref(null), refresh: vi.fn() }
  const ways = { toLogin: vi.fn(), toStart: vi.fn() }
  const otherTabChanged = (key = 'eeg-session-changed') => browser.listeners.storage({ key })

  beforeEach(() => {
    vi.clearAllMocks()
    auth.user.value = { id: 1 }
    auth.isLoggedIn.value = true
    auth.kioskSession.value = null
    auth.refresh.mockImplementation(async () => { auth.isLoggedIn.value = false })
    followOtherTabs(auth, ways)
  })

  it('takes the names off this tab too', async () => {
    await otherTabChanged('eeg-study')
    expect(auth.refresh).not.toHaveBeenCalled()
    await otherTabChanged()
    expect(ways.toLogin).toHaveBeenCalledOnce()
  })

  it('leaves a tab alone that measures or holds unsaved input', async () => {
    holdAwake('presentation')
    await otherTabChanged()
    releaseAwake('presentation')
    const release = holdUnsaved({ isDirty: () => true })
    await otherTabChanged()
    release()
    expect(auth.refresh).not.toHaveBeenCalled()
  })

  it('locks this tab when the subject mode starts, and unlocks it at its end', async () => {
    auth.refresh.mockImplementationOnce(async () => { auth.kioskSession.value = 4 })
    await otherTabChanged()
    expect(ways.toStart).toHaveBeenCalledOnce()
    holdAwake('kiosk')
    auth.refresh.mockImplementationOnce(async () => { auth.kioskSession.value = null })
    await otherTabChanged()
    releaseAwake('kiosk')
    expect(auth.kioskSession.value).toBe(null)
    expect(ways.toLogin).not.toHaveBeenCalled()
  })

  it('leaves its page when somebody else signs in: the server already answers with the rights of that account', async () => {
    auth.refresh.mockImplementationOnce(async () => { auth.user.value = { id: 1 } })
    await otherTabChanged()
    expect(ways.toStart).not.toHaveBeenCalled()
    auth.refresh.mockImplementationOnce(async () => { auth.user.value = { id: 2 } })
    await otherTabChanged()
    expect(ways.toStart).toHaveBeenCalledOnce()
  })

  it('stays when the server cannot be asked', async () => {
    auth.refresh.mockRejectedValue(new Error('offline'))
    await otherTabChanged()
    expect([ways.toLogin.mock.calls.length, ways.toStart.mock.calls.length]).toEqual([0, 0])
  })

  it('a tab that signs out after another one already did says nothing', async () => {
    const onUnauthenticated = vi.fn()
    setAuthHandlers({ onUnauthenticated })
    fakeServer(api, () => { throw refused(401) })
    useAuth().user.value = { id: 1 }
    await useAuth().logout()
    expect([onUnauthenticated.mock.calls.length, useAuth().user.value]).toEqual([0, null])
    await api.get('sessions/').catch(() => {})
    expect(onUnauthenticated).toHaveBeenCalledOnce()
  })

  it('is told only what the server has done', async () => {
    const server = fakeServer(api, () => { throw offline() })
    await useAuth().logout()
    expect(browser.stored.has('eeg-session-changed')).toBe(false)
    server.answer = () => ({})
    await useAuth().logout()
    expect(browser.stored.has('eeg-session-changed')).toBe(true)
    browser.stored.clear()
    await useAuth().login('lena', 'geheim')
    expect(browser.stored.has('eeg-session-changed')).toBe(true)
    browser.stored.clear()
    await useAuth().startKiosk(4)
    expect(browser.stored.has('eeg-session-changed')).toBe(true)
    vi.stubGlobal('localStorage', undefined)
    expect(tellOtherTabs).not.toThrow()
  })
})
