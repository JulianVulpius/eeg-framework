import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/services/api'
import StandardMetadataForm from '@/components/domain/runner/StandardMetadataForm.vue'
import StandardPresentation from '@/components/domain/runner/StandardPresentation.vue'
import { fakeBrowser, fakeServer, fire, mountPage, offline, pass, restore, t } from '../mountPage.js'

let page
beforeEach(() => {
  vi.useFakeTimers()
  vi.spyOn(console, 'error').mockImplementation(() => {})
  fakeBrowser()
})
afterEach(async () => {
  if (page) await page.leave()
  page = null
  vi.restoreAllMocks()
  restore()
})

describe('a questionnaire whose stored answers do not load', () => {
  const form = {
    group_id: 4, group_name: 'Schlaf', group_description: '',
    definitions: [
      { id: 1, name: 'Stunden', expected_data_type: 'INTEGER', is_required: false },
      { id: 2, name: 'Notiz', expected_data_type: 'STRING', is_required: false }
    ]
  }

  it('stores nothing over them, offers to load again and then keeps them', async () => {
    let down = true
    const server = fakeServer(api, ({ url }) => {
      if (!url.endsWith('/saved_metadata/')) return {}
      if (down) throw offline()
      return { 1: '7', 2: 'gut' }
    })
    page = await mountPage(StandardMetadataForm, { parameters: {}, sessionId: 1, componentId: 9, repeat: 2, form })
    expect(page.text).toContain(t('views.runner.form_load_failed'))
    expect(page.nodes(node => node.type === 'input')).toEqual([])
    await expect(page.use.submit()).rejects.toThrow('not loaded')
    expect(server.of('save_metadata')).toEqual([])

    down = false
    await page.click(t('views.runner.retry'))
    expect(page.node('form-load-failed')).toBeNull()
    expect(server.of('saved_metadata').map(call => call.params.repeat)).toEqual([2, 2])
    await page.use.submit()
    expect(server.of('save_metadata')).toEqual([])
  })

  it('sends only what somebody changed', async () => {
    let answers = {}
    const server = fakeServer(api, ({ url }) => (url.endsWith('/saved_metadata/') ? answers : {}))
    const sent = () => server.of('save_metadata/').filter(call => call.method === 'post').map(call => call.data.values)
    const field = (id) => page.node(node => node.props.id === `q-9-${id}`)
    const open = async () => { page = await mountPage(StandardMetadataForm, { parameters: {}, sessionId: 1, componentId: 9, form }) }
    await open()
    await fire(field(2), 'input', { target: { value: 'gut' } })
    await page.use.submit()
    expect(sent()).toEqual([[{ definition_id: 2, value: 'gut' }]])
    await page.use.submit()
    expect(sent()).toHaveLength(1)
    await fire(field(1), 'input', { target: { value: '8' } })
    await page.use.submit()
    expect(sent()[1]).toEqual([{ definition_id: 1, value: 8 }])
    await page.leave()

    answers = { 1: '8', 2: 'gut' }
    await open()
    await fire(field(2), 'input', { target: { value: '' } })
    await page.use.submit()
    expect(sent()[2]).toEqual([{ definition_id: 2, value: '' }])
  })

  it('before the automatic sign-out it is stored when complete, without a word when not', async () => {
    const server = fakeServer(api, () => ({}))
    const sent = () => server.of('save_metadata/').filter(call => call.method === 'post').map(call => call.data.values)
    const strict = { ...form, definitions: form.definitions.map(question => ({ ...question, is_required: true })) }
    page = await mountPage(StandardMetadataForm, { parameters: {}, sessionId: 1, componentId: 9, form: strict })
    const type = (id, value) => fire(page.node(node => node.props.id === `q-9-${id}`), 'input', { target: { value } })
    await type(1, '8')
    await page.use.saveIfComplete()
    expect([sent(), page.text.includes(t('errors.required_field'))]).toEqual([[], false])
    await type(2, 'gut')
    await page.use.saveIfComplete()
    await page.use.saveIfComplete()
    expect(sent()).toEqual([[{ definition_id: 1, value: 8 }, { definition_id: 2, value: 'gut' }]])
  })

  it('before the automatic sign-out it does not take the place of answers another window has stored meanwhile', async () => {
    const answers = { 2: 'gut' }
    const server = fakeServer(api, ({ url }) => (url.endsWith('/saved_metadata/') ? { ...answers } : {}))
    const sent = () => server.of('save_metadata/').filter(call => call.method === 'post').map(call => call.data.values)
    page = await mountPage(StandardMetadataForm, { parameters: {}, sessionId: 1, componentId: 9, form })
    const type = (id, value) => fire(page.node(node => node.props.id === `q-9-${id}`), 'input', { target: { value } })
    await type(2, 'sehr gut ')
    await page.use.saveIfComplete()
    answers[2] = 'sehr gut'
    await type(1, '3')
    answers[1] = '8'
    await page.use.saveIfComplete()
    expect(sent()).toEqual([[{ definition_id: 2, value: 'sehr gut ' }]])
    delete answers[1]
    await type(2, 'schlecht')
    await page.use.saveIfComplete()
    expect(sent()[1]).toEqual([{ definition_id: 1, value: 3 }, { definition_id: 2, value: 'schlecht' }])
  })

  it('leaves alone what another window has stored since it was opened, and still counts as done', async () => {
    const answers = {}
    const server = fakeServer(api, ({ url, data }) => {
      for (const { definition_id: id, value } of data?.values || []) answers[id] = value
      return url.endsWith('/saved_metadata/') ? { ...answers } : {}
    })
    const mixed = { ...form, definitions: [...form.definitions, { id: 3, name: 'Rang', expected_data_type: 'RANKING', is_required: false, choices: ['a', 'b'] },
      { id: 4, name: 'Mehrere', expected_data_type: 'MULTI_CHOICE', is_required: false, choices: ['a', 'b'] }] }
    page = await mountPage(StandardMetadataForm, { parameters: {}, sessionId: 1, componentId: 9, form: mixed })
    Object.assign(answers, { 1: '7', 2: 'gut', 3: ['b', 'a'], 4: ['a'] })
    await page.use.submit()
    expect(answers).toEqual({ 1: '7', 2: 'gut', 3: ['b', 'a'], 4: ['a'] })
    expect(server.of('save_metadata/').filter(call => call.method === 'post').map(call => call.data.values)).toEqual([[]])
    await page.use.submit()
    expect(server.of('save_metadata/').filter(call => call.method === 'post')).toHaveLength(1)
  })

  it('stores nothing while they are still on their way', async () => {
    const server = fakeServer(api, async () => new Promise(resolve => setTimeout(() => resolve({ 1: '7' }), 2000)))
    page = await mountPage(StandardMetadataForm, { parameters: {}, sessionId: 1, componentId: 9, form })
    await expect(page.use.submit()).rejects.toThrow('not loaded')
    expect(server.of('save_metadata')).toEqual([])
    await pass(2000)
  })
})

describe('the building block of a presentation', () => {
  const presentation = { playlist: { id: 1, name: 'Bilder' }, trigger_group: { id: 2, name: 'Marker' } }
  const open = async (props = {}) => {
    page = await mountPage(StandardPresentation, { presentation, mayOpen: true, ...props })
  }
  const outcome = () => page.use.submit().then(() => 'on', () => 'stay')

  it('asks before the page goes on without having been shown', async () => {
    await open()
    const first = outcome()
    await pass()
    expect(page.text).toContain(t('views.runner.presentation_missing'))
    await page.click(t('actions.cancel'))
    expect(await first).toBe('stay')
    const again = outcome()
    await pass()
    await page.click(t('views.runner.upload_skip_confirm'))
    expect(await again).toBe('on')
    expect(page.text).not.toContain(t('views.runner.presentation_missing'))
  })

  it('tells the subject who starts it, but neither playlist nor markers', async () => {
    await open({ mayOpen: false })
    expect(page.text).toContain(t('views.runner.presentation_missing_subject'))
    expect(page.text).not.toMatch(/Bilder|Marker/)
    expect(page.button(t('views.runner.presentation_open'))).toBe(null)
    await page.leave()
    await open({ mayOpen: false, shown: true })
    expect(page.text).toBe(t('views.runner.presentation_shown'))
    await page.leave()
    await open()
    expect(page.text).toContain('Bilder')
  })

  it('goes on without a question when shown, voluntary, only a preview, or without a playlist', async () => {
    for (const props of [{ shown: true }, { required: false }, { preview: true }, { presentation: null }]) {
      await open(props)
      expect(await outcome(), JSON.stringify(props)).toBe('on')
      await page.leave()
    }
    page = null
  })
})

describe('a scale that begins at 0', () => {
  const form = (required) => ({
    group_id: 4, group_name: 'Schmerz', group_description: '',
    definitions: [{ id: 1, name: 'Schmerz', expected_data_type: 'SCALE', is_required: required, min_value: 0, max_value: 10 }]
  })
  const chosen = () => page.nodes(node => node.type === 'input' && node.props.checked).map(node => node.props.value)
  const open = async (required, stored) => {
    const server = fakeServer(api, ({ url }) => (url.endsWith('/saved_metadata/') ? stored : {}))
    page = await mountPage(StandardMetadataForm, { parameters: {}, sessionId: 1, componentId: 9, repeat: 1, form: form(required) })
    return server
  }

  it('shows no answer before there is one', async () => {
    await open(true, {})
    expect(page.nodes(node => node.type === 'input')).toHaveLength(11)
    expect(chosen()).toEqual([])
  })

  it('shows and stores a 0 that somebody chose', async () => {
    const server = await open(true, {})
    fire(page.nodes(node => node.type === 'input')[0], 'change')
    await pass()
    expect(chosen()).toEqual([0])
    await page.use.submit()
    expect(server.of('save_metadata')[0].data.values).toEqual([{ definition_id: 1, value: 0 }])
    await page.leave()

    await open(true, { 1: '0' })
    expect(chosen()).toEqual([0])
  })
})
