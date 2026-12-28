import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { useStageWindow } from '@/composables/presentation/useStageWindow'
import { useAuth } from '@/composables/useAuth'
import { holdAwake, isHeldAwake, needsScreen, releaseAwake } from '@/composables/useIdleLogout'
import MainLayout from '@/layouts/MainLayout.vue'
import api from '@/services/api'
import SessionRunnerView from '@/views/sessions/SessionRunnerView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, restore } from '../mountPage.js'

const screenOf = (page) => {
  const heard = new EventTarget()
  const locks = new Set()
  Object.assign(page, {
    addEventListener: heard.addEventListener.bind(heard),
    removeEventListener: heard.removeEventListener.bind(heard),
    visibilityState: 'visible'
  })
  const request = async () => {
    if (page.visibilityState !== 'visible') throw new Error('NotAllowedError')
    const lock = { release: async () => { locks.delete(lock) } }
    locks.add(lock)
    return lock
  }
  const show = async (state) => {
    page.visibilityState = state
    if (state === 'hidden') locks.clear()
    heard.dispatchEvent(new Event('visibilitychange'))
    await pass()
  }
  return { locks, show, navigator: { wakeLock: { request } } }
}

let page
beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  fakeServer(api, () => ({ pages: [] }))
})
afterEach(async () => {
  useAuth().user.value = null
  await page.leave()
  restore()
})

it('the screen stays on in both windows as long as a measurement runs, also after a window was covered', async () => {
  const main = screenOf(document)
  vi.stubGlobal('navigator', main.navigator)
  const paper = { documentElement: {}, body: { append: () => {} }, head: { querySelector: () => null, replaceChildren: () => {} } }
  const other = screenOf(paper)
  vi.stubGlobal('open', () => ({ document: paper, navigator: other.navigator, performance, addEventListener: () => {}, close: () => {} }))
  const on = () => [main.locks.size, other.locks.size]

  page = await mountPage(MainLayout)
  const stage = useStageWindow({ home: { value: null }, host: { value: null }, title: () => '' })
  stage.open()
  await pass()
  expect(on()).toEqual([0, 0])
  holdAwake('presentation')
  await pass()
  expect(on()).toEqual([1, 1])
  await main.show('hidden')
  expect(on()).toEqual([0, 1])
  await main.show('visible')
  expect(on()).toEqual([1, 1])
  stage.close()
  await pass()
  expect(on()).toEqual([1, 0])
  releaseAwake('presentation')
  await pass()
  await main.show('visible')
  expect(on()).toEqual([0, 0])
})

it('a participant window left behind by a reload of the main window lets the screen go', async () => {
  vi.stubGlobal('navigator', screenOf(document).navigator)
  const paper = { documentElement: {}, body: { append: () => {} }, head: { querySelector: () => null, replaceChildren: () => {} } }
  const other = screenOf(paper)
  vi.stubGlobal('open', () => ({ document: paper, navigator: other.navigator, performance, addEventListener: () => {}, close: () => {} }))
  const onLeaving = []
  vi.stubGlobal('addEventListener', (name, run) => { if (name === 'pagehide') onLeaving.push(run) })
  page = await mountPage(MainLayout)
  useStageWindow({ home: { value: null }, host: { value: null }, title: () => '' }).open()
  holdAwake('presentation')
  await pass()
  expect(other.locks.size).toBe(1)
  onLeaving.forEach(run => run())
  await pass()
  expect(other.locks.size).toBe(0)
  releaseAwake('presentation')
})

it.each([['does not know it', {}], ['refuses it', { wakeLock: { request: async () => { throw new Error('battery') } } }]])(
  'a browser that %s measures without an error', async (_name, navigator) => {
    vi.stubGlobal('navigator', navigator)
    page = await mountPage(MainLayout)
    holdAwake('presentation')
    await pass()
    expect(needsScreen()).toBe(true)
    releaseAwake('presentation')
    await pass()
  })

it('the subject mode alone keeps the sign-in, not the screen', async () => {
  useAuth().user.value = { id: 1, kiosk_session: 1 }
  page = await mountPage(SessionRunnerView, {}, { path: '/sessions/runner?sessionId=1' })
  expect([isHeldAwake(), needsScreen()]).toEqual([true, false])
})
