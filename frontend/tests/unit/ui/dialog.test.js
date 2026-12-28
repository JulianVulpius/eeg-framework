import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import KioskExitModal from '@/components/accounts/KioskExitModal.vue'
import TriggerAnalysisModal from '@/components/domain/triggers/TriggerAnalysisModal.vue'
import XdfViewerModal from '@/components/domain/signals/XdfViewerModal.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import api from '@/services/api'
import { useDropdown } from '@/composables/useDropdown'
import { hasUnsaved } from '@/composables/useUnsaved'
import { fakeBrowser, fakeServer, fire, mountPage, pass, restore } from '../mountPage.js'

let page, closed, browser
const open = async (props = {}) => {
  closed = 0
  page = await mountPage({ render: () => h(BaseModal, { isOpen: true, title: 'Formular', onClose: () => { closed++ }, ...props }, () => h('form')) })
  await pass()
}
const dialog = () => page.nodes(node => node.props.role === 'dialog')[0]
const overlay = () => page.nodes(node => String(node.props.class).includes('modal-overlay'))[0]
const type = () => fire(dialog(), 'input', { target: { closest: () => dialog() } })
const escape = async () => { await fire(dialog(), 'keydown', { key: 'Escape' }); await pass() }
const asks = () => page.parts('BaseModal')[0].setupState.askDiscard

beforeEach(() => {
  vi.useFakeTimers()
  browser = fakeBrowser()
})
afterEach(async () => {
  await page?.leave()
  page = null
  restore()
})

describe('a dialog', () => {
  it('closes at once while nothing was typed, a search field outside the form does not count', async () => {
    await open()
    await fire(dialog(), 'input', { target: { closest: () => null } })
    await escape()
    expect([closed, asks()]).toEqual([1, false])
  })

  it('asks before typed input is thrown away, and a second ESC goes back to the form', async () => {
    await open()
    await type()
    await escape()
    expect([closed, asks(), hasUnsaved()]).toEqual([0, true, true])
    await escape()
    expect([closed, asks()]).toEqual([0, false])
  })

  it('ESC still works when the pressed button is gone, and asks there as well', async () => {
    const press = (target) => document.listeners.keydown({ key: 'Escape', target, stopPropagation: () => {} })
    document.body = {}
    await open()
    press({})
    expect(closed).toBe(0)
    press(document.body)
    expect(closed).toBe(1)
    await page.leave()
    await open()
    await type()
    press(document.body)
    expect([closed, asks()]).toEqual([0, true])
    await page.leave()
    page = null
    expect(document.listeners.keydown).toBeUndefined()
  })

  it('what is typed into a dialog above it does not count for the one below, and a search there counts for none', async () => {
    const both = (inner) => ({ render: () => h(BaseModal, { isOpen: true, title: 'below' }, () => h('form', [
      h(BaseModal, { isOpen: true, title: 'above' }, () => h(inner, [h('input')]))])) })
    for (const [inner, counts] of [['form', true], ['div', false]]) {
      page = await mountPage(both(inner))
      page.node(node => node.type === 'input').dispatchEvent({ type: 'input' })
      expect(page.parts('BaseModal').map(part => part.setupState.dirty)).toEqual([false, counts])
      await page.leave()
    }
    page = null
  })

  it('a click beside it asks as well, a double click does nothing', async () => {
    await open()
    await type()
    await fire(overlay(), 'click', { detail: 2 })
    expect(asks()).toBe(false)
    await fire(overlay(), 'click', { detail: 1 })
    expect([closed, asks()]).toEqual([0, true])
  })

  it('warns before the tab is closed as long as something is not saved', async () => {
    await open()
    expect(browser.asksOnClose()).toBe(false)
    await type()
    expect(browser.asksOnClose()).toBe(true)
    await fire(dialog(), 'submit')
    expect([browser.asksOnClose(), hasUnsaved()]).toEqual([true, false])
  })

  it('without a question where nothing can be lost: viewers and the PIN', async () => {
    fakeServer(api)
    for (const [viewer, props] of [[XdfViewerModal, { recording: { id: 1 } }], [TriggerAnalysisModal, { recordingId: 1 }], [KioskExitModal, {}]]) {
      page = await mountPage(viewer, { isOpen: true, ...props })
      await pass()
      expect(page.parts('BaseModal')[0].props.confirmDiscard, viewer.__name).toBe(false)
      await page.leave()
    }
    await open({ confirmDiscard: false })
    await type()
    await escape()
    expect([closed, asks()]).toEqual([1, false])
  })
})

describe('a dropdown menu', () => {
  it('closes with Escape while the focus is still on its button, other keys leave it open', async () => {
    let menu
    page = await mountPage({ setup () { menu = useDropdown(); menu.open.value = true; return () => h('div', { ref: menu.root }) } })
    await fire(document, 'keydown', { key: 'ArrowDown' })
    expect(menu.open.value).toBe(true)
    await fire(document, 'keydown', { key: 'Escape' })
    expect(menu.open.value).toBe(false)
  })
})
