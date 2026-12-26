import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import SubjectDialog from '@/components/domain/participants/SubjectDialog.vue'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { fakeBrowser, fakeServer, fire, mountPage, pass, restore } from '../mountPage.js'

let page
const select = vi.fn()

beforeEach(async () => {
  vi.useFakeTimers()
  fakeBrowser()
  select.mockClear()
  document.getElementById = () => ({ select })
  fakeServer(api)
  useAuth().user.value = { username: 'admin', is_admin: true }
  page = await mountPage(SubjectDialog, { isOpen: true, identifiers: [] })
})
afterEach(async () => {
  await page.leave()
  restore()
})

const field = () => page.node(node => node.props.id === 'subject-identifier')

it('the suggestion follows a list that arrives after the dialog was opened', async () => {
  page.props.identifiers = ['P-001', 'P-008']
  await pass()
  expect(field().value).toBe('P-009')
})

it('an identifier typed in the meantime stays', async () => {
  field().props['onUpdate:modelValue']('VP-5')
  await pass()
  page.props.identifiers = ['P-001', 'P-008']
  await pass()
  expect(field().value).toBe('VP-5')
})

it('an existing person: only the changed fields are sent', async () => {
  await page.leave()
  const server = fakeServer(api)
  const subject = { id: 4, identifier: 'P-004', firstname: 'Ada', lastname: 'L.', birthday: '1990-01-02', gender: null }
  page = await mountPage(SubjectDialog, { isOpen: true, identifiers: ['P-004'], subject })
  page.node(node => node.props.id === 'subject-lastname').props['onUpdate:modelValue']('Lovelace')
  await pass()
  await fire(page.node(node => node.type === 'form'), 'submit')
  await pass()
  expect(server.of('subjects/4/').filter(call => call.method !== 'get').map(call => [call.method, call.data])).toEqual([['patch', { lastname: 'Lovelace' }]])
})

it('the cursor stays where somebody already types', async () => {
  await pass()
  select.mockClear()
  document.activeElement = { id: 'subject-firstname' }
  page.props.identifiers = ['P-001', 'P-008']
  await pass()
  expect([field().value, select.mock.calls.length]).toEqual(['P-009', 0])
  document.activeElement = { id: 'subject-identifier' }
  page.props.identifiers = ['P-001', 'P-008', 'P-009']
  await pass()
  expect([field().value, select.mock.calls.length]).toEqual(['P-010', 1])
})
