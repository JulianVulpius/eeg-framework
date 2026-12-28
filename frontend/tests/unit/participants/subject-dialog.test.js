import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import SubjectDialog from '@/components/domain/participants/SubjectDialog.vue'
import LauncherSubjectModal from '@/components/domain/runner/LauncherSubjectModal.vue'
import AddSubjectsDialog from '@/components/domain/studies/AddSubjectsDialog.vue'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { hasUnsaved } from '@/composables/useUnsaved'
import { fakeBrowser, fakeServer, fire, mountPage, pass, restore, t } from '../mountPage.js'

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

it('who sees only some subjects gets a free identifier from the server, not one that is taken elsewhere', async () => {
  const grant = (levels) => ({ study_grants: [{ event: 1, group: null, levels }], levels: {}, own_studies: ['studies', 'sessions', 'subjects'] })
  const added = { eventId: 1, eventGroups: [], subjects: [], assignments: [] }
  for (const [dialog, props, id, account] of [
    [SubjectDialog, { isOpen: true, identifiers: [] }, 'subject-identifier', { levels: { subjects: 'edit' }, own: ['subjects'] }],
    [LauncherSubjectModal, { isOpen: false, eventId: 1 }, 'subject-identifier', grant({ sessions: 'edit' })],
    [AddSubjectsDialog, added, 'series-first', grant({ sessions: 'edit' })],
    [AddSubjectsDialog, added, 'series-first', grant({ 'studies.subjects': 'edit' })]
  ]) {
    await page.leave()
    const server = fakeServer(api, ({ url }) => (url === 'subjects/next-identifier/' ? { identifier: 'P-061' } : []))
    useAuth().user.value = { username: 'hiwi', ...account }
    page = await mountPage(dialog, props)
    page.props.isOpen = true
    await pass()
    expect(page.node(node => node.props.id === id).value).toBe('P-061')
    expect(server.of('subjects/next-identifier/')[0].params).toEqual({ like: 'P-001' })
  }
})

it('an identifier typed in the meantime stays', async () => {
  field().props['onUpdate:modelValue']('VP-5')
  await pass()
  page.props.identifiers = ['P-001', 'P-008']
  await pass()
  expect(field().value).toBe('VP-5')
})

it('an existing person: only the changed fields are sent, also a cleared one', async () => {
  await page.leave()
  const server = fakeServer(api)
  const subject = { id: 4, identifier: 'P-004', firstname: 'Ada', lastname: 'L.', birthday: '1990-01-02', gender: null }
  page = await mountPage(SubjectDialog, { isOpen: true, identifiers: ['P-004'], subject })
  page.node(node => node.props.id === 'subject-lastname').props['onUpdate:modelValue']('Lovelace')
  page.node(node => node.props.id === 'subject-firstname').props['onUpdate:modelValue']('')
  await pass()
  await fire(page.node(node => node.type === 'form'), 'submit')
  await pass()
  const sent = server.of('subjects/4/').filter(call => call.method !== 'get').map(call => [call.method, call.data])
  expect(sent).toEqual([['patch', { firstname: '', lastname: 'Lovelace' }]])
})

it('neither the details nor a note begun get lost by saving the other one', async () => {
  await page.leave()
  const server = fakeServer(api, ({ method, url }) => (method === 'get' && !url.includes('4/') ? [] : {}))
  const closed = vi.fn()
  page = await mountPage(SubjectDialog, { isOpen: true, identifiers: [], subject: { id: 4, identifier: 'P-004', firstname: 'Ada' }, onClose: closed })
  const write = async (name, text) => {
    const input = page.nodes(node => name === node.props.id || name === node.props['aria-label'])[0]
    input.props['onUpdate:modelValue'](text)
    const dialog = page.node(node => node.props.role === 'dialog')
    await fire(dialog, 'input', { target: { closest: () => dialog } })
  }
  const saved = async (form) => { await fire(page.nodes(node => node.type === 'form')[form], 'submit'); await pass() }
  const tab = async (name) => page.click(t(`subject_dialog.${name}`))

  await write('subject-firstname', 'Eva')
  await tab('notes')
  await write(t('master_data.title'), 'Gel')
  await saved(1)
  expect(hasUnsaved()).toBe(true)
  await write(t('master_data.title'), 'Haut')
  await tab('details')
  await saved(0)
  expect(server.calls.filter(call => call.method !== 'get').map(call => call.data.firstname || call.data.title)).toEqual(['Gel', 'Eva'])
  expect([closed.mock.calls.length, hasUnsaved()]).toEqual([0, true])
  await saved(1)
  expect(hasUnsaved()).toBe(false)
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
