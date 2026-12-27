import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import SessionStartCard from '@/components/domain/sessions/SessionStartCard.vue'
import { useAuth } from '@/composables/useAuth'
import api from '@/services/api'
import { fakeBrowser, fakeServer, fire, mountPage, pass, restore, t } from '../mountPage.js'

let page, server
beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { id: 1, username: 'lena', is_admin: true }
  server = fakeServer(api, () => ({ id: 40 }))
})
afterEach(async () => {
  await page?.leave()
  page = null
  restore()
})

const PEOPLE = [{ id: 1, name: 'P-001' }, { id: 7, name: 'P-007' }]
const typeInto = async (input, text) => {
  await fire(input, 'focus')
  await fire(input, 'click')
  input.value = text
  await fire(input, 'input', { data: text })
  await pass()
}
const box = () => page.node(node => node.props.role === 'combobox')

describe('a search field', () => {
  const open = async (props = {}) => {
    const chosen = []
    page = await mountPage(BaseSearchSelect, { options: PEOPLE, modelValue: 1, 'onUpdate:modelValue': id => chosen.push(id), ...props })
    return chosen
  }

  it('says that nothing fits instead of opening an empty list', async () => {
    await open({ required: true })
    await typeInto(box(), 'P-00')
    expect(page.nodes(node => node.props.role === 'option')).toHaveLength(2)
    expect(page.text).not.toContain('Nichts gefunden')
    await typeInto(box(), 'P-099')
    expect(page.nodes(node => node.props.role === 'option')).toEqual([])
    expect(page.text).toContain(t('search.no_results', { q: 'P-099' }))
    await page.leave()
    await open({ options: [], modelValue: null, required: true })
    await fire(box(), 'focus')
    await pass()
    expect(page.text).toContain(t('common.no_entries'))
  })

  it('keeps the choice while somebody types, unless typing has to clear it', async () => {
    const kept = await open()
    await typeInto(box(), 'P-007')
    expect(kept).toEqual([])
    await page.leave()
    const cleared = await open({ typingClears: true })
    await typeInto(box(), 'P-007')
    expect(cleared).toEqual([undefined])
  })
})

describe('the card that starts a session', () => {
  const props = {
    study: 3, events: [{ id: 3, name: 'Studie' }], subjects: [{ id: 1, identifier: 'P-001' }, { id: 7, identifier: 'P-007' }],
    pageGroups: [{ id: 5, name: 'Termin' }], locations: [], groups: [{ id: 9, name: 'Gruppe A', event: 3, page_groups: [5] }],
    assignments: [1, 7].map(subject => ({ event: 3, subject, group: 9 })), sessions: []
  }
  const open = async () => { page = await mountPage(SessionStartCard, props, { path: '/sessions/list' }) }
  const start = () => page.button(t('views.launcher.start_session'))
  const people = () => page.node(node => node.props.id === 'start-subject')
  const mode = (name) => page.node(`start-mode-${name}`)

  it('never starts the person chosen before while another one is typed', async () => {
    await open()
    await typeInto(people(), 'P-001')
    await fire(people(), 'keydown', { key: 'Enter' })
    await pass()
    expect(start().props.disabled).toBe(false)
    await typeInto(people(), 'P-007')
    expect(start().props.disabled).toBe(true)
    await fire(people(), 'keydown', { key: 'Enter' })
    await pass()
    await page.click(start())
    expect(server.of('post sessions/').map(call => call.data.subject)).toEqual([7])
  })

  it('keeps the way chosen for the next person', async () => {
    await open()
    expect(page.parts('SessionStartCard')[0].setupState.mode).toBe('here')
    page.parts('SessionStartCard')[0].setupState.mode = 'locked'
    await pass()
    expect(mode('locked')).not.toBe(null)
    await page.leave()
    await open()
    expect(page.parts('SessionStartCard')[0].setupState).toMatchObject({ mode: 'locked', scope: 'SUBJECT' })
  })
})
