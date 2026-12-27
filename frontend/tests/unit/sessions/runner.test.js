import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/services/api'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { createSlideshow, isInlineDocument } from '@/utils/sessions/runnerMedia'
import SessionRunnerView from '@/views/sessions/SessionRunnerView.vue'
import { fakeBrowser, fakeServer, mountPage, offline, pass, refused, restore, t } from '../mountPage.js'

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

describe('a questionnaire while the server is out of reach', () => {
  const form = { group_id: 5, group_name: 'Befinden', group_description: '', definitions: [{ id: 7, name: 'Alter', expected_data_type: 'INTEGER' }] }
  const onePage = (id) => ({ id, name: `Seite ${id}`, complete: false, components: [{ id, type: 'METADATA_FORM', name: 'x', parameters: {}, form, repeat: 0 }] })
  const answers = () => page.parts('StandardMetadataForm')[0].setupState.formValues

  it('keeps the answers, says so, and saves them with the next tap', async () => {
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
