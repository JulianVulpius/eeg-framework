import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h, reactive, ref } from 'vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import LauncherSubjectModal from '@/components/domain/runner/LauncherSubjectModal.vue'
import QuestionDialog from '@/components/domain/forms/QuestionDialog.vue'
import EventRolesTab from '@/components/domain/studies/EventRolesTab.vue'
import { useAuth } from '@/composables/useAuth'
import { forgetErrorsOnEdit } from '@/composables/useCrud'
import api from '@/services/api'
import EventManagementView from '@/views/studies/EventManagementView.vue'
import { fakeBrowser, fakeServer, fire, mountPage, pass, refused, restore, t } from '../mountPage.js'

vi.mock('@/components/ui/DateInput.vue', () => ({ default: { render: () => null } }))

let page
beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { id: 1, username: 'admin', is_admin: true }
})
afterEach(async () => {
  await page?.leave()
  page = null
  restore()
})
const dialog = () => page.nodes(node => node.props.role === 'dialog')[0]
const field = (id) => page.node(node => node.props.id === id)
const type = async (node, text) => {
  node.value = text
  await fire(node, 'input')
  await pass()
}

describe('a form that was not saved', () => {
  it('an error goes as soon as its field changes, the others stay', async () => {
    fakeServer(api, ({ method }) => {
      if (method === 'post') throw refused(400, { choices: ['Mindestens zwei Antwortmöglichkeiten sind nötig.'], description: ['Zu lang.'] })
      return []
    })
    page = await mountPage(QuestionDialog, { kind: 'CHOICE' })
    await fire(page.node('question-dialog'), 'submit')
    await pass()
    expect(page.text).toContain(t('errors.required_field'))
    await type(field('question-name'), 'Wie geht es Ihnen?')
    expect(page.text).not.toContain(t('errors.required_field'))
    await fire(page.node('question-dialog'), 'submit')
    await pass(20)
    expect(page.text).toContain('Mindestens zwei')
    const choices = page.nodes(node => node.type === 'textarea' && String(node.props.class).includes('input-invalid'))[0]
    await type(choices, 'Gut')
    expect(page.text).not.toContain('Mindestens zwei')
    expect(page.text).toContain('Zu lang.')
  })

  it('also where a page keeps its errors itself, under another name than the field', () => {
    const form = ref({ name: '', start_time: '' })
    const errors = reactive({ name: 'fehlt', start: 'ohne Datum' })
    forgetErrorsOnEdit(errors, form, { start_time: 'start' })
    form.value.start_time = '9:00'
    expect(errors).toEqual({ name: 'fehlt' })
    form.value = { ...form.value, name: 'A' }
    expect(errors).toEqual({})
  })

  it('the end of a new study: another day takes the message of the server away', async () => {
    const TOO_EARLY = 'Die Studie endet vor ihrem Beginn.'
    fakeServer(api, ({ method }) => {
      if (method === 'post') throw refused(400, { event_end: [TOO_EARLY] })
      return []
    })
    page = await mountPage(EventManagementView, {}, { path: '/events' })
    const study = page.parts('EventManagementView')[0].setupState
    study.openNew()
    Object.assign(study.form, { name: 'Schlaf', start_date: '2026-05-02', end_date: '2026-05-01' })
    await study.save()
    await pass()
    expect(page.text).toContain(TOO_EARLY)
    study.form.end_date = '2026-05-03'
    await pass()
    expect(page.text).not.toContain(TOO_EARLY)
  })

  it('a new subject whose identifier exists: the message leads to the subject and does not ask for another name', async () => {
    fakeServer(api, () => { throw refused(400, { identifier: ['subject with this identifier already exists.'] }) })
    page = await mountPage(LauncherSubjectModal, { isOpen: true, eventId: 1 })
    await type(field('subject-identifier'), 'P-009')
    await fire(page.nodes(node => node.type === 'form')[0], 'submit')
    await pass()
    expect(page.text).toContain(t('views.launcher.subject_exists'))
  })

  it('a study role without a name: the message goes while the name is typed', async () => {
    fakeServer(api, () => [])
    page = await mountPage(EventRolesTab, { eventId: 1, canEdit: true })
    const role = page.parts('EventRolesTab')[0].setupState
    role.openModal()
    await role.saveRole()
    await pass()
    expect(page.text).toContain(t('errors.required_field'))
    role.form.name = 'Hilfskraft'
    await pass()
    expect(page.text).not.toContain(t('errors.required_field'))
  })

  it('the dialog goes to the first field with an error, also inside a group of fields', async () => {
    page = await mountPage({ render: () => h(BaseModal, { isOpen: true, title: 'Formular' }, () => h('form')) })
    const [inner, input] = [{ focus: vi.fn() }, { focus: vi.fn(), matches: () => true }]
    for (const marked of [input, { matches: () => false, querySelector: () => inner }]) {
      dialog().querySelector = (selector) => (selector === '.input-invalid' ? marked : null)
      await fire(dialog(), 'submit')
      await pass()
    }
    expect([input.focus.mock.calls.length, inner.focus.mock.calls.length]).toEqual([1, 1])
  })
})
