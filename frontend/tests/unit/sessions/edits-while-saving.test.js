import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { askBeforeLeaving, hasUnsaved, useDraft, useLeaveQuestion, useUnsaved, wouldLoseData } from '@/composables/useUnsaved'
import SessionNotesDialog from '@/components/domain/sessions/SessionNotesDialog.vue'
import StudyDetails from '@/components/domain/studies/StudyDetails.vue'
import AreasView from '@/views/admin/AreasView.vue'
import RoleManagementView from '@/views/admin/RoleManagementView.vue'
import AnalysisBuilderView from '@/views/analysis/AnalysisBuilderView.vue'
import AccountView from '@/views/accounts/AccountView.vue'
import SessionRunnerView from '@/views/sessions/SessionRunnerView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, refused, restore } from '../mountPage.js'

vi.mock('@/i18n', async (original) => ({ ...(await original()), loadLocaleMessages: async () => {} }))
vi.mock('@/components/domain/runner/StandardMetadataForm.vue', () => ({
  default: {
    __name: 'StandardMetadataForm',
    inheritAttrs: false,
    setup (_props, { expose }) {
      expose({ submit: () => api.post('sessions/1/save_metadata/', {}) })
      return () => null
    }
  }
}))

let server, page
const later = (ms, value) => new Promise(resolve => setTimeout(() => resolve(value), ms))
const admin = { id: 1, username: 'admin', first_name: 'Ada', last_name: 'L', email: '', language: 'de', is_admin: true, permissions: {}, roles: [], preferences: {} }
const field = (id) => page.nodes(node => node.props.id === id)[0]
const type = async (id, value) => { field(id).props['onUpdate:modelValue'](value); await pass() }
const draftOf = (name, key) => page.parts(name)[0].setupState[key]

beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { ...admin }
})
afterEach(async () => {
  if (page) await page.leave()
  page = null
  restore()
})

describe('what somebody types while the page is saving', () => {
  it('stays in the role and is offered for saving again', async () => {
    const role = { id: 4, name: 'Team', description: '', is_admin: false, permissions: {}, login_place: 'anywhere', require_two_factor: false, user_count: 0 }
    server = fakeServer(api, ({ method, url, data }) => {
      if (method === 'put') return later(500, { ...role, ...data })
      return url === 'roles/' ? [role] : { implied_read: {} }
    })
    page = await mountPage(RoleManagementView, {}, { path: '/admin/roles' })
    await pass(10)
    await page.click(page.nodes(node => String(node.props.class).includes('role-item'))[0])
    await type('role-name', 'Team A')
    const saved = draftOf('RoleManagementView', 'save')()
    await pass(100)
    await type('role-desc', 'nachgetragen')
    await pass(2000)
    await saved
    const { draft, dirty } = page.parts('RoleManagementView')[0].setupState
    expect([draft.name, draft.description, dirty]).toEqual(['Team A', 'nachgetragen', true])
    expect(server.of('put')).toHaveLength(1)
  })

  it('stays in the details of a study', async () => {
    const event = { id: 3, name: 'Alt', category: null, location: null, description: '' }
    server = fakeServer(api, ({ method, data }) => (method === 'patch' ? later(500, { ...event, ...data }) : []))
    page = await mountPage(StudyDetails, { event })
    await pass(10)
    const state = page.parts('StudyDetails')[0].setupState
    state.form.name = 'Neu'
    const saved = state.save()
    await pass(100)
    state.form.description = 'nachgetragen'
    await pass(1000)
    await saved
    expect([state.form.name, state.form.description, state.dirty]).toEqual(['Neu', 'nachgetragen', true])
  })

  it('stays in the areas that are shown', async () => {
    server = fakeServer(api, ({ method, url, data }) => {
      if (method === 'put') return later(500, data)
      return url === 'auth/state/' ? { user: admin } : { hidden_modules: [] }
    })
    page = await mountPage(AreasView)
    await pass(10)
    const state = page.parts('AreasView')[0].setupState
    state.toggle('heartrate', false)
    const saved = state.save()
    await pass(100)
    state.toggle('take_home', false)
    await pass(1000)
    await saved
    expect([[...state.hidden].sort(), state.dirty]).toEqual([['heartrate', 'take_home'], true])
  })

  it('stays in the profile when the language is switched beside it', async () => {
    server = fakeServer(api, ({ data }) => ({ ...admin, ...data }))
    page = await mountPage(AccountView, {}, { path: '/account' })
    await pass(10)
    const state = page.parts('AccountView')[0].setupState
    state.profile.first_name = 'Augusta'
    await useAuth().updateMe({ language: 'en' })
    await pass(10)
    expect([state.profile.first_name, state.profile.language]).toEqual(['Augusta', 'en'])
    await state.saveProfile()
    await pass(10)
    expect(server.calls.at(-1).data).toMatchObject({ first_name: 'Augusta', language: 'en' })
  })

  it('is saved before the next page of a questionnaire opens', async () => {
    const one = (id) => ({ id, name: `Seite ${id}`, complete: false, components: [{ id, type: 'METADATA_FORM', name: 'x', parameters: {}, repeat: 0 }] })
    server = fakeServer(api, ({ url }) => {
      if (url.includes('/blueprint/')) return { pages: [one(1), one(2)], resume_page_index: 0 }
      return url.includes('save_metadata') ? later(500, {}) : {}
    })
    page = await mountPage(SessionRunnerView, {}, { path: '/sessions/runner?sessionId=1' })
    await pass(10)
    const state = page.parts('SessionRunnerView')[0].setupState
    state.markDirty()
    const going = state.handleContinue()
    await pass(100)
    state.markDirty()
    await pass(3000)
    await going
    expect([server.of('save_metadata').length, state.currentPageIndex, state.pageDirty]).toEqual([2, 1, false])
  })
})

it('saving on the way out does not lead away while something is still open', async () => {
  page = await mountPage({ setup () { useUnsaved(() => true, { save: async () => {} }); return () => null } })
  const leaves = askBeforeLeaving()
  await useLeaveQuestion().save()
  expect(await leaves).toBe(false)
})

describe('an analysis saves by itself', () => {
  const open = async (answer) => {
    server = fakeServer(api, ({ method, url }) => {
      if (method === 'patch') return answer()
      return url === 'analysis/recipes/7/' ? { id: 7, name: 'Alt', mine: true, steps: [], pictures: {} } : []
    })
    page = await mountPage(AnalysisBuilderView, {}, { path: '/sessions/analysis/builder/7', route: '/sessions/analysis/builder/:id' })
    await pass(50)
    return page.parts('AnalysisBuilderView')[0].setupState
  }
  const names = () => server.of('patch').map(call => call.data.name)

  it('one after the other, so that the newest version is the last one', async () => {
    const state = await open(() => later(3000, {}))
    state.name = 'Neu'
    await pass()
    expect(wouldLoseData()).toBe(true)
    await pass(800)
    state.name = 'Neuer'
    await pass(800)
    expect([names(), state.saveState]).toEqual([['Neu'], 'unsaved'])
    await pass(6000)
    expect([names(), state.saveState, wouldLoseData()]).toEqual([['Neu', 'Neuer'], 'saved', false])
  })

  it('and asks before leaving when that failed', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    const state = await open(() => { throw refused(500) })
    state.name = 'Neu'
    await pass(800)
    expect([state.saveState, hasUnsaved()]).toEqual(['failed', true])
  })
})

describe('a note that two people change', () => {
  it('keeps both versions until somebody has looked at them', async () => {
    let stored = 'Kappe 56'
    server = fakeServer(api, ({ method, data }) => {
      if (method === 'patch') stored = data.notes
      return { id: 7, notes: stored }
    })
    page = await mountPage(SessionNotesDialog, { session: null })
    page.props.session = { id: 7, label: 'S001', notes: 'Kappe 56' }
    await pass(50)
    await type('session-notes', 'Kappe 56, Proband müde')
    stored = 'Kappe 56, Feueralarm'
    const { save } = page.parts('SessionNotesDialog')[0].setupState
    await save()
    expect([stored, draftOf('SessionNotesDialog', 'text')])
      .toEqual(['Kappe 56, Feueralarm', 'Kappe 56, Feueralarm\nKappe 56, Proband müde'])
    expect(page.text).toContain('Beide Fassungen stehen jetzt untereinander')
    await save()
    expect(stored).toBe('Kappe 56, Feueralarm\nKappe 56, Proband müde')
  })
})

describe('a draft', () => {
  it('takes the answer of the server where nobody typed', async () => {
    const value = ref({ name: 'a ', note: '' })
    let draft
    page = await mountPage({ setup () { draft = useDraft(() => value.value, { apply: next => { value.value = next } }); return () => null } })
    draft.keep()
    const before = draft.sent()
    draft.receive({ name: 'a', note: '' }, before)
    expect([value.value, draft.dirty.value]).toEqual([{ name: 'a', note: '' }, false])
  })
})
