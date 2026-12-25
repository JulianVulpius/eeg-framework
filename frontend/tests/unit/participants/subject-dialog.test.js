import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import SubjectDialog from '@/components/domain/participants/SubjectDialog.vue'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { fakeBrowser, fakeServer, mountPage, pass, restore } from '../mountPage.js'

let page

beforeEach(async () => {
  vi.useFakeTimers()
  fakeBrowser()
  document.getElementById = () => null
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
