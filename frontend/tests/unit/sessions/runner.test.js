import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import KioskExitModal from '@/components/accounts/KioskExitModal.vue'
import RunnerFinished from '@/components/domain/runner/RunnerFinished.vue'
import { useAuth } from '@/composables/useAuth'
import api from '@/services/api'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { hasUnsaved, saveCompleteAnswers, useLeaveQuestion } from '@/composables/useUnsaved'
import { createSlideshow, isInlineDocument } from '@/utils/sessions/runnerMedia'
import SessionRunnerView from '@/views/sessions/SessionRunnerView.vue'
import { fakeBrowser, fakeServer, fire, mountPage, offline, pass, refused, restore, t, textOf } from '../mountPage.js'

const { block } = vi.hoisted(() => ({
  block: (name, slow) => ({
    default: {
      __name: name,
      inheritAttrs: false,
      emits: ['next'],
      setup (_props, { expose }) {
        if (slow) expose({ submit: () => new Promise(resolve => setTimeout(resolve, 300)) })
        return () => null
      }
    }
  })
}))
vi.mock('@/components/domain/runner/StandardAddonBlock.vue', () => block('StandardAddonBlock', true))
vi.mock('@/components/domain/runner/StandardTextBlock.vue', () => block('StandardTextBlock'))
vi.mock('@/components/domain/runner/StandardGalleryBlock.vue', () => block('StandardGalleryBlock'))
vi.mock('@/components/domain/runner/StandardMediaBlock.vue', () => block('StandardMediaBlock'))
vi.mock('@/components/domain/runner/StandardDocumentBlock.vue', () => block('StandardDocumentBlock'))

let page, server
beforeEach(async () => {
  vi.useFakeTimers()
  fakeBrowser()
  const one = (id, type) => ({ id, name: `Seite ${id}`, complete: false, components: [{ id, type, name: 'x', parameters: {}, repeat: 0 }] })
  server = fakeServer(api, ({ url }) => (url.includes('/blueprint/')
    ? { turn: 3, pages: [one(1, 'ADDON'), one(2, 'TEXT_BLOCK'), one(3, 'TEXT_BLOCK')], resume_page_index: 0 }
    : {}))
  page = await mountPage(SessionRunnerView, {}, { path: '/sessions/runner?sessionId=1' })
  await pass(10)
})
afterEach(async () => {
  await page.leave()
  restore()
})
const now = () => page.parts('SessionRunnerView')[0].setupState.currentPageIndex + 1
const more = () => page.nodes(node => node.props['data-tour'] === 'runner-next')[0]

describe('going on in the session', () => {
  it('a task that asks twice for the next page skips none', async () => {
    const task = page.parts('StandardAddonBlock')[0]
    task.emit('next')
    task.emit('next')
    await pass(100)
    task.emit('next')
    expect([now(), more().props.disabled]).toEqual([1, true])
    await pass(1000)
    expect([now(), more().props.disabled]).toEqual([2, false])
  })

  it('an add-on gets the turn of the session within its appointment', () => {
    expect(page.parts('StandardAddonBlock')[0].attrs.turn).toBe(3)
  })

  it('counts what is entered on the page as unsaved, but not what belongs to a dialog on it', async () => {
    const content = page.nodes(node => node.props['data-tour'] === 'runner-page')[0]
    await fire(content, 'change', { target: { closest: (part) => part.includes('dialog') } })
    expect(hasUnsaved()).toBe(false)
    await fire(content, 'change')
    expect(hasUnsaved()).toBe(true)
  })

  it('the last page ends the session once', async () => {
    page.parts('StandardAddonBlock')[0].emit('next')
    await pass(400)
    await page.click(more())
    expect(now()).toBe(3)
    await page.click(t('views.runner.finish'))
    await pass(100)
    expect(server.of('/finish/')).toHaveLength(1)
  })
})

it.each([
  ['stores only the questionnaire somebody filled in completely', false, [1]],
  ['leaves alone a page that was finished before: somebody may only be reading it', true, []]
])('the automatic sign-out %s', async (_, complete, kept) => {
  await page.leave()
  const form = (id) => ({ group_id: id, group_name: `F${id}`, group_description: '', definitions: [{ id, name: 'Notiz', expected_data_type: 'STRING' }] })
  const components = [1, 2, 3].map(id => ({ id, type: 'METADATA_FORM', name: 'x', parameters: {}, repeat: 0, form: form(id) }))
  server.answer = ({ url }) => (url.includes('/blueprint/') ? { pages: [{ id: 1, name: 'Seite', complete, components }], resume_page_index: 0 } : {})
  page = await mountPage(SessionRunnerView, {}, { path: '/sessions/runner?sessionId=1' })
  await pass(10)
  const write = async (id, value) => {
    const field = page.node(node => node.props.id === `q-${id}-${id}`)
    await fire(field, 'input', { target: { value } })
    await fire(page.nodes(node => node.props['data-tour'] === 'runner-page')[0], 'input')
  }
  await write(1, 'gut')
  await write(2, ' ')
  await saveCompleteAnswers()
  const stored = server.of('save_metadata/').filter(call => call.method === 'post').map(call => call.data.component_id)
  expect([stored, page.text.includes(t('errors.required_field'))]).toEqual([kept, false])
})

describe('the end of the session', () => {
  const finish = async (answer) => {
    page.parts('StandardAddonBlock')[0].emit('next')
    await pass(400)
    await page.click(more())
    const usual = server.answer
    server.answer = (call) => { if (call.url.endsWith('/finish/')) throw answer(); return usual(call) }
    await page.click(t('views.runner.finish'))
    await pass(100)
    server.answer = usual
  }
  const done = () => page.parts('RunnerFinished').length > 0

  it.each([
    ['is out of reach', offline], ['has a problem', () => refused(503)], ['wants a new sign-in', () => refused(401)]
  ])('stays on the last page while the server %s', async (_, problem) => {
    await finish(problem)
    expect([now(), done()]).toEqual([3, false])
    await page.click(t('views.runner.finish'))
    await pass(100)
    expect(done()).toBe(true)
  })

  it('says which button to tap again once the server is back', async () => {
    await finish(offline)
    expect(useGlobalModal().warningMessage.value).toContain(t('views.runner.answers_kept', { button: t('views.runner.finish') }))
  })

  it('goes on when the server refuses, because trying again would not help', async () => {
    await finish(() => refused(403, { error_code: 'PERMISSION_DENIED' }))
    expect(done()).toBe(true)
  })
})

describe('the end of subject mode', () => {
  const leaveSubjectMode = async (pages) => {
    vi.spyOn(console, 'warn').mockImplementation(() => {})
    server.answer = ({ url }) => (url.includes('/blueprint/') ? pages() : { kiosk_session: null })
    const dialog = await mountPage(KioskExitModal, { isOpen: true, sessionId: 1 })
    dialog.parts('KioskExitModal')[0].setupState.secret = '1234'
    await fire(dialog.nodes(node => node.type === 'form')[0], 'submit')
    await pass(10)
    const place = dialog.router.currentRoute.value.fullPath
    await dialog.leave()
    return place
  }
  const open = '/sessions/runner?sessionId=1&scope=ALL&page=2'

  it.each([
    ['the first open page of the same session, for the team', () => ({ pages: [{ complete: true }, { complete: false }] }), open],
    ['the list when nothing is open', () => ({ pages: [{ complete: true }] }), '/sessions/list'],
    ['the list when nobody knows', () => { throw offline() }, '/sessions/list']
  ])('leads to %s', async (_, pages, place) => {
    expect(await leaveSubjectMode(pages)).toBe(place)
  })
})

describe('the menu of the team', () => {
  it('writes a note on the session without leaving the page', async () => {
    useAuth().user.value = { levels: { sessions: 'edit' }, study_grants: [] }
    const usual = server.answer
    server.answer = (call) => (call.url === 'sessions/1/' ? { id: 1, notes: 'Kappe 56' } : usual(call))
    await page.click(page.node('runner-menu'))
    await page.click(page.node('runner-note'))
    await pass(10)
    const dialog = page.parts('SessionNotesDialog')[0].setupState
    expect(dialog.text).toBe('Kappe 56')
    dialog.text = 'Kappe 56, müde'
    await dialog.save()
    expect(server.of('patch sessions/1/').map(call => call.data)).toEqual([{ notes: 'Kappe 56, müde' }])
    expect([now(), page.node('runner-menu') !== null]).toEqual([1, true])
  })

  it('offers the note only to those who may edit sessions', async () => {
    useAuth().user.value = { levels: { sessions: 'view' }, study_grants: [] }
    await page.click(page.node('runner-menu'))
    expect(page.node('runner-note')).toBe(null)
  })
})

describe('the next session', () => {
  const lists = {
    'sessions/1/': { event: 5, subject_identifier: 'P7', phase_order: 1, location: 3 },
    'sessions/': [{ id: 1, event: 5, subject: 1, page_group: 10 }],
    'sessions/status/': { 1: { state: 'complete' } },
    'event-management/groups/': [{ id: 2, page_groups: [10, 11] }],
    'event-management/subject-assignments/': [{ event: 5, subject: 1, group: 2 }, { event: 5, subject: 8, group: 2 }],
    'subjects/': [{ id: 1, identifier: 'P7' }, { id: 8, identifier: 'P8', first_name: 'Anna' }]
  }
  const finished = async (levels) => {
    useAuth().user.value = { levels, study_grants: [] }
    server.answer = ({ method, url }) => (method === 'post' ? { id: 77 } : lists[url])
    await page.leave()
    page = await mountPage(RunnerFinished, { sessionId: 1, scope: 'ALL', openPages: [] })
    await pass(10)
    return page.node('runner-next-session')
  }

  it('starts from the last page, at the same place, and shows only the identifier', async () => {
    const button = await finished({ sessions: 'edit' })
    expect(textOf(button)).toBe('Nächste Sitzung: P8')
    server.status = 201
    await page.click(button)
    await pass(10)
    expect(server.of('post sessions/').map(call => call.data)).toEqual([{ event: 5, subject: 8, event_group: 2, page_group: 10, location: 3 }])
    expect(page.router.currentRoute.value.fullPath).toBe('/sessions/runner?sessionId=77&scope=ALL')
  })

  it('leads to the list when somebody else has started it already', async () => {
    await page.click(await finished({ sessions: 'edit' }))
    await pass(10)
    expect(page.router.currentRoute.value.fullPath).toBe('/sessions/list?study=5&q=P8')
  })

  it('is not offered without the right to start sessions', async () => {
    expect(await finished({ sessions: 'view' })).toBe(null)
  })

  it('stays away from the subject', async () => {
    await finished({ sessions: 'edit' })
    for (const mode of ['kiosk', 'selfMode']) {
      await page.leave()
      page = await mountPage(RunnerFinished, { sessionId: 1, openPages: [], [mode]: true })
      await pass(10)
      expect(page.node('runner-next-session'), mode).toBe(null)
    }
  })
})

describe('the answers of a questionnaire', () => {
  const form = { group_id: 5, group_name: 'Befinden', group_description: '', definitions: [{ id: 7, name: 'Alter', expected_data_type: 'INTEGER' }] }
  const onePage = (id) => ({ id, name: `Seite ${id}`, complete: false, components: [{ id, type: 'METADATA_FORM', name: 'x', parameters: {}, form, repeat: 0 }] })
  const answers = (index = 0) => page.parts('StandardMetadataForm')[index].setupState.formValues

  it('are stored before the menu or a presentation leads away from the page', async () => {
    await page.leave()
    server = fakeServer(api, ({ url }) => (url.includes('/blueprint/') ? { pages: [onePage(1), onePage(2)], resume_page_index: 0 } : {}))
    page = await mountPage(SessionRunnerView, {}, { path: '/sessions/runner?sessionId=1' })
    await pass(10)
    const stored = () => server.of('/save_metadata/').map(call => call.data.values[0].value)
    const answer = async (index, value) => {
      answers(index)[7] = value
      await fire(page.node(node => node.props['data-tour'] === 'runner-page'), 'input')
    }
    await answer(0, 42)
    await page.click(page.node('runner-menu'))
    await page.click(page.nodes('runner-page')[1])
    expect([now(), stored()]).toEqual([1, []])
    await useLeaveQuestion().save()
    await pass()
    expect([now(), stored()]).toEqual([2, [42]])
    await answer(1, 43)
    page.parts('RunnerBlock')[1].emit('open')
    await pass(10)
    expect([stored(), page.router.currentRoute.value.path]).toEqual([[42, 43], '/sessions/control'])
  })

  it('stay while the server is out of reach, the page says so, and the next tap stores them', async () => {
    await page.leave()
    let isOffline = true
    server = fakeServer(api, ({ url }) => {
      if (url.includes('/blueprint/')) return { pages: [onePage(1), onePage(2)], resume_page_index: 0 }
      if (url.endsWith('/save_metadata/') && isOffline) throw offline()
      return {}
    })
    page = await mountPage(SessionRunnerView, {}, { path: '/sessions/runner?sessionId=1' })
    await pass(10)
    answers()[7] = 42
    await page.click(more())
    expect([now(), answers()[7]]).toEqual([1, 42])
    expect(useGlobalModal().warningMessage.value)
      .toBe(`${t('errors.server_unreachable')} ${t('views.runner.answers_kept', { button: t('actions.continue') })}`)
    isOffline = false
    await page.click(more())
    expect([now(), server.of('/save_metadata/').at(-1).data.values]).toEqual([2, [{ definition_id: 7, value: 42 }]])
  })

  it('wait for a yes when the session went to another subject in the meantime', async () => {
    useAuth().user.value = { levels: { sessions: 'edit' }, study_grants: [], kiosk_session: 1 }
    await page.leave()
    const owner = { subject_id: 5, subject_identifier: 'P05' }
    const shown = (call) => call.headers.get('X-Session-Subject')
    server = fakeServer(api, (call) => {
      if (call.url.includes('/blueprint/')) return { ...owner, pages: [onePage(1), onePage(2)], resume_page_index: 0 }
      if (call.method === 'post' && shown(call) !== `1:${owner.subject_id}`) throw refused(409, { error_code: 'SESSION_REASSIGNED', subject: owner.subject_id, identifier: owner.subject_identifier })
      return {}
    })
    page = await mountPage(SessionRunnerView, {}, { path: '/sessions/runner?sessionId=1' })
    await pass(10)
    answers()[7] = 42
    await fire(page.node(node => node.props['data-tour'] === 'runner-page'), 'input')
    Object.assign(owner, { subject_id: 11, subject_identifier: 'P11' })
    const { isConfirmOpen, confirmOptions, confirm, cancelConfirm } = useGlobalModal()
    await page.click(more())
    expect([now(), isConfirmOpen.value, confirmOptions.value.message]).toEqual(
      [1, true, `${t('views.runner.reassigned_call')} ${t('views.runner.reassigned', { name: 'P11' })}`])
    cancelConfirm()
    await saveCompleteAnswers()
    expect([now(), isConfirmOpen.value]).toEqual([1, true])
    await confirm()
    await page.click(more())
    expect([now(), server.of('/save_metadata/').map(shown), answers()[7]]).toEqual([2, ['1:5', '1:5', '1:11'], 42])
    await page.leave()
    expect(api.defaults.headers.common).not.toHaveProperty('X-Session-Subject')
  })

  it('says nothing about the connection when an answer is missing', async () => {
    useGlobalModal().warningMessage.value = ''
    await page.leave()
    server = fakeServer(api, ({ url }) => (url.includes('/blueprint/') ? { pages: [onePage(1)], resume_page_index: 0 } : {}))
    page = await mountPage(SessionRunnerView, {}, { path: '/sessions/runner?sessionId=1' })
    await pass(10)
    await page.click(more())
    expect([now(), useGlobalModal().warningMessage.value]).toEqual([1, ''])
  })
})

describe('runner documents and galleries', () => {
  it('shows PDFs inside the page, other documents as download', () => {
    expect(isInlineDocument({ name: 'Info.PDF' })).toBe(true)
    expect(isInlineDocument({ url: '/media/assets/document/x/info.pdf?v=2' })).toBe(true)
    expect(isInlineDocument({ name: 'consent.docx' })).toBe(false)
    expect(isInlineDocument(null)).toBe(false)
  })

  it('counts the images of a slideshow that were shown', () => {
    const show = createSlideshow(3)
    expect([show.index, show.seen, show.allSeen, show.atStart]).toEqual([0, 1, false, true])
    show.prev()
    expect(show.index).toBe(0)
    show.next()
    show.next()
    expect([show.index, show.seen, show.allSeen, show.atEnd]).toEqual([2, 3, true, true])
    show.next()
    expect(show.index).toBe(2)
    const loop = createSlideshow(3, { wrap: true })
    loop.prev()
    expect(loop.index).toBe(2)
    expect(createSlideshow(0).allSeen).toBe(true)
  })
})
