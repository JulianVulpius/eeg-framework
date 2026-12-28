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

  describe('a new subject whose identifier exists', () => {
    const noah = { id: 9, identifier: 'P-009', firstname: 'Noah', lastname: 'Fischer' }
    const note = (kind) => t(`views.launcher.${kind}`, { person: 'P-009 (Noah Fischer)' })
    const save = async () => {
      await fire(page.nodes(node => node.type === 'form')[0], 'submit')
      await pass()
    }
    let saved, posts
    const open = async (props, seen = [], joined = []) => {
      saved = vi.fn()
      const server = fakeServer(api, ({ method, url }) => {
        if (method === 'get') return url === 'subjects/' ? seen : joined
        if (url === 'subjects/') throw refused(400, { identifier: ['subject with this identifier already exists.'] })
        return {}
      })
      posts = () => server.of('post').map(call => [call.url, call.data.subject])
      page = await mountPage(LauncherSubjectModal, { isOpen: true, eventId: 1, onSaved: saved, ...props })
      await type(field('subject-identifier'), ' p-009')
    }

    it('is named and taken into the study', async () => {
      await open({ people: [noah] })
      expect(page.text).toContain(note('subject_known'))
      expect(field('subject-gender')).toBeNull()
      await save()
      expect(posts()).toEqual([['event-management/subject-assignments/', 9]])
      expect(saved).toHaveBeenCalledWith(noah)
    })

    it('is only chosen when already in the study', async () => {
      await open({ people: [noah], members: [9] })
      expect(page.text).toContain(note('subject_is_member'))
      await save()
      expect([posts(), saved.mock.calls]).toEqual([[], [[noah]]])
    })

    it('is asked about first when somebody else created it meanwhile', async () => {
      await open({}, [noah])
      await save()
      expect([page.text.includes(note('subject_known')), saved.mock.calls.length]).toEqual([true, 0])
      await save()
      expect(saved).toHaveBeenCalledWith(noah)
    })

    it('stays in the one group somebody else has put them into meanwhile', async () => {
      await open({ people: [noah] }, [], [{ subject: 9, group: 4 }])
      await save()
      expect([posts(), saved.mock.calls]).toEqual([[], [[noah]]])
      await page.leave()
      await open({}, [noah], [{ subject: 9, group: 4 }])
      await save()
      expect(page.text).toContain(note('subject_is_member'))
      await save()
      expect([posts().filter(([url]) => url !== 'subjects/'), saved.mock.calls]).toEqual([[], [[noah]]])
    })

    it('does not lead to a person this account may not see', async () => {
      await open({})
      await save()
      expect(page.text).toContain(t('views.launcher.subject_exists'))
      expect(saved).not.toHaveBeenCalled()
    })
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
