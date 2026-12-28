import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useAuth } from '@/composables/useAuth'
import api from '@/services/api'
import LslSettingsPanel from '@/components/domain/signals/LslSettingsPanel.vue'
import AccountView from '@/views/accounts/AccountView.vue'
import BackupView from '@/views/admin/BackupView.vue'
import MailView from '@/views/admin/MailView.vue'
import RoleManagementView from '@/views/admin/RoleManagementView.vue'
import TestCentreView from '@/views/admin/TestCentreView.vue'
import AnalysisBuilderListView from '@/views/analysis/AnalysisBuilderListView.vue'
import GuidesView from '@/views/GuidesView.vue'
import DataImportView from '@/views/sessions/DataImportView.vue'
import EventDetailView from '@/views/studies/EventDetailView.vue'
import EventManagementView from '@/views/studies/EventManagementView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, restore, t } from '../mountPage.js'

vi.mock('@/i18n', async (original) => ({ ...(await original()), loadLocaleMessages: async () => {} }))

let page
const person = { id: 5, username: 'nina', first_name: 'Nina', last_name: 'K', email: '', language: 'de', is_admin: false, levels: {}, own: [],
  roles: [], study_grants: [], preferences: {} }
const signIn = (levels, more = {}) => { useAuth().user.value = { ...person, levels, ...more } }
const show = async (view, options, answer = () => []) => {
  if (page) await page.leave()
  const server = fakeServer(api, answer)
  page = await mountPage(view, options?.props || {}, options)
  await pass(50)
  return server
}

beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
})
afterEach(async () => {
  await page?.leave()
  page = null
  restore()
})

const backups = { pending: null, last: null, folder: 'D:/', free: 9e9, backups: [{ name: 'von_hand.zip', kind: 'manual', size: 5, created: '2026-01-02T10:00:00Z' }] }
const testCentre = { available: true, local: true, runs: [] }

describe('what a page offers follows the rights', () => {
  const linkNamed = (label) => () => page.nodes(node => node.type === 'a').some(node => node.props.download === label)
  const PAGES = [
    ['a backup can be downloaded', BackupView, '/admin/backups', { backups: 'view' }, { backups: 'edit' }, linkNamed('von_hand.zip'), () => backups],
    ['a backup can be deleted', BackupView, '/admin/backups', { backups: 'edit' }, { backups: 'delete' }, () => page.button(t('actions.delete')), () => backups],
    ['the test page can be opened', TestCentreView, '/admin/tests', { test_centre: 'view' }, { test_centre: 'edit' }, () => page.node('tests-open'),
      ({ url }) => (url === 'admin/test-centre/' ? testCentre : { result: 'ok', items: [] })],
    ['an analysis can be started', AnalysisBuilderListView, '/sessions/analysis/builder', { analyses: 'view' }, { analyses: 'edit' }, () => page.node('builder-new')],
    ['an add-on can be uploaded', AnalysisBuilderListView, '/sessions/analysis/builder', { analyses: 'view' }, { analyses: 'edit' }, () => page.node('addon-upload')],
    ['a guide of the lab can be written', GuidesView, '/guides', { guides: 'view' }, { guides: 'edit' }, () => page.node('lab-guide-new')]
  ]

  it.each(PAGES)('%s', async (_name, view, path, less, more, offered, answer) => {
    signIn(less)
    await show(view, { path }, answer)
    expect(Boolean(offered())).toBe(false)
    signIn(more)
    await show(view, { path }, answer)
    expect(Boolean(offered())).toBe(true)
  })

  it('the outbox belongs to the log, the test mail to the settings', async () => {
    const answer = ({ url }) => (url === 'mail-log/' ? { results: [], count: 0 } : { configured: true, mode: 'smtp', recent: [] })
    signIn({ settings: 'view' })
    expect((await show(MailView, { path: '/admin/mail' }, answer)).of('mail-log/')).toHaveLength(0)
    signIn({ audit: 'view' })
    const server = await show(MailView, { path: '/admin/mail' }, answer)
    expect([server.of('mail-log/').length, server.of('mail/status/').length]).toEqual([1, 0])
  })

  it('importing needs its own right beside the one for the data', async () => {
    const kinds = () => page.parts('DataImportView')[0].setupState.allowed('subjects')
    signIn({ subjects: 'edit', personal_data: 'edit' })
    await show(DataImportView, { path: '/sessions/import' })
    expect(kinds()).toBe(false)
    signIn({ subjects: 'edit', personal_data: 'edit', import: 'edit' })
    await show(DataImportView, { path: '/sessions/import' })
    expect(kinds()).toBe(true)
  })

  it('the settings of the recording need the right and a device that may control the engine', async () => {
    const locked = () => page.nodes(node => node.props.type === 'submit')[0].props.disabled
    const status = (control) => ({ props: { status: { control, settings: { mode: 'udp' }, mode: 'udp', active_mode: 'udp', markers: {}, recording: {}, labrecorder: {}, versions: {}, lan_addresses: [] } } })
    signIn({ biosignals: 'view' })
    await show(LslSettingsPanel, status(true))
    expect(locked()).toBe(true)
    signIn({ biosignals: 'edit' })
    await show(LslSettingsPanel, status(false))
    expect(locked()).toBe(true)
    await show(LslSettingsPanel, status(true))
    expect(locked()).toBe(false)
  })
})

describe('the tabs of a study', () => {
  const EVENT = { id: 3, name: 'Schlaf', groups: [], is_practice: false }
  const open = () => show(EventDetailView, { path: '/events/3', route: '/events/:id' }, ({ url }) => (url === 'events/3/' ? EVENT : []))
  const shown = () => page.parts('BaseTabs')[0]?.props.tabs.map(tab => tab.key) ?? []

  it('one appears as soon as one of its areas may be seen', async () => {
    signIn({ 'studies.flow': 'view' })
    await open()
    const flowOnly = shown()
    signIn({ 'studies.flow': 'view', 'studies.staff': 'view' })
    await open()
    expect(shown().length).toBe(flowOnly.length + 1)
  })

  it('a right for another study opens nothing here', async () => {
    signIn({}, { study_grants: [{ event: 4, groups: null, levels: { studies: 'edit' } }] })
    await open()
    const elsewhere = shown().length
    signIn({}, { study_grants: [{ event: 3, groups: null, levels: { studies: 'edit' } }] })
    await open()
    expect(shown().length).toBeGreaterThan(elsewhere)
  })
})

describe('copies', () => {
  const studies = [{ id: 1, name: 'Schlaf', is_practice: false }, { id: 2, name: 'Übung', is_practice: true }]
  const actions = () => page.parts('EventManagementView')[0].setupState.actionsOf

  it('a study is copied by whoever may edit studies, the practice study never', async () => {
    signIn({ studies: 'view' })
    await show(EventManagementView, { path: '/events' }, () => studies)
    expect(studies.map(study => Boolean(actions()(study).showCopy))).toEqual([false, false])
    signIn({ studies: 'edit' })
    await show(EventManagementView, { path: '/events' }, () => studies)
    expect(studies.map(study => Boolean(actions()(study).showCopy))).toEqual([true, false])
  })

  it('the copy of a role stays within the own rights', async () => {
    const lead = { id: 4, name: 'Leitung', description: '', is_admin: false, permissions: { studies: 'delete', export: 'edit' }, login_place: 'anywhere', user_count: 1 }
    signIn({ roles: 'edit', studies: 'view' })
    await show(RoleManagementView, { path: '/admin/roles' }, ({ url }) => (url === 'roles/' ? [lead] : { implied_read: {} }))
    await page.click(page.nodes(node => String(node.props.class).includes('role-item'))[0])
    await page.click(t('admin.copy_role'))
    const { draft } = page.parts('RoleManagementView')[0].setupState
    expect([draft.id, draft.permissions.studies, draft.permissions.export]).toEqual([null, 'view', 'none'])
  })
})

describe('the own account', () => {
  it('says when a role ends and where only the own entries or the own studies count', async () => {
    signIn({ studies: 'edit', sessions: 'view' }, { own: ['studies'], own_studies: ['sessions', 'subjects'], roles: [{ id: 1, name: 'Hiwi' }], role_valid_until: { 1: '2027-03-01' } })
    await show(AccountView, { path: '/account' })
    await page.click(page.node('account-rights-toggle'))
    expect(page.node('account-role-until')).toBeTruthy()
    expect(page.text).toContain(t('admin.only_own'))
    expect(page.text.split(t('admin.only_own_studies'))).toHaveLength(2)
  })
})
