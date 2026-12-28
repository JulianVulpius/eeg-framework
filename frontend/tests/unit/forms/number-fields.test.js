import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/services/api'
import AddonComponentEditor from '@/components/domain/addons/AddonComponentEditor.vue'
import ComponentSettings from '@/components/domain/studies/ComponentSettings.vue'
import QuestionDialog from '@/components/domain/forms/QuestionDialog.vue'
import DateInput from '@/components/ui/DateInput.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import FrequencyBandView from '@/views/masterdata/FrequencyBandView.vue'
import AnalysisBuilderView from '@/views/analysis/AnalysisBuilderView.vue'
import { fakeBrowser, fakeServer, fire, mountPage, pass, restore, t } from '../mountPage.js'

vi.mock('@vueup/vue-quill', () => ({ QuillEditor: () => null }))
vi.mock('@/components/domain/studies/MediaPicker.vue', () => ({ default: { __name: 'MediaPicker', inheritAttrs: false, render: () => null } }))

let page, server
beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  server = fakeServer(api, () => [])
})
afterEach(async () => {
  await page.leave()
  restore()
})
const field = (id) => page.node(node => node.props.id === id)
const type = async (id, text) => {
  for (let end = 1; end <= text.length; end++) await fire(field(id), 'input', { target: { value: text.slice(0, end) } })
  await fire(field(id), 'change')
  await pass()
}

describe('a number is typed as it is meant', () => {
  it('in the settings of an add-on: limits and standard values wait until the number is complete', async () => {
    const manifest = { name: 'H3', version: '1', outputs: [], settings: [{ key: 'dauer', label: 'Dauer', type: 'number', min: 5, max: 100, default: 50 }] }
    const html = `<script type="application/json" id="eeg-addon">${JSON.stringify(manifest)}</script><script>eeg.complete({})</script>`
    const saved = vi.fn()
    page = await mountPage(AddonComponentEditor, { modelValue: { html, settings: {} }, 'onUpdate:modelValue': value => saved(value.settings.dauer) })
    expect(field('addon-setting-dauer').props.value).toBe('50')
    for (const [text, value, problem] of [['30', 30, ''], ['7,5 h', 50, t('errors.invalid_number')], ['3', 5, t('views.runner.limit_min', { min: 5 })]]) {
      await type('addon-setting-dauer', text)
      expect([field('addon-setting-dauer').props.value, saved.mock.lastCall[0]], text).toEqual([text, value])
      expect(page.text, text).toContain(problem)
    }
  })

  it('in the seconds of a picture, where only whole seconds count', async () => {
    const start = { media_asset_ids: [1], min_seconds: 3 }
    page = await mountPage(ComponentSettings, { kind: 'MEDIA', modelValue: start, 'onUpdate:modelValue': value => { page.props.modelValue = value } })
    page.parts('ComponentSettings')[0].setupState.assets = [{ id: 1, media_type: 'IMAGE' }]
    await pass()
    await type('component-seconds', '2,5')
    expect([field('component-seconds').props.value, page.props.modelValue.min_seconds]).toEqual(['2,5', ''])
    expect(page.text).toContain(t('errors.invalid_whole_number'))
  })

  it('in a question: Enter goes through the check of the form as the button does', async () => {
    page = await mountPage(QuestionDialog, { kind: 'FLOAT' })
    const requestSubmit = vi.fn()
    await fire(field('question-name'), 'keydown', { key: 'Enter', target: { form: { requestSubmit } } })
    await pass()
    expect([requestSubmit.mock.calls.length, server.of('post')]).toEqual([1, []])
  })

  it('in a test of the builder: nothing is compared with 0 because the number cannot be read', async () => {
    const steps = [{ id: 'a', type: 'source', kind: 'practice', practice: 'demo' }, { id: 'b', type: 'test', kind: 'onesample', value: 'sleep', mu: 7.5 }]
    server.answer = ({ url }) => (url === 'analysis/recipes/7/' ? { id: 7, name: 'Schlaf', mine: true, steps, pictures: {} } : [])
    page = await mountPage(AnalysisBuilderView, {}, { path: '/sessions/analysis/builder/7', route: '/sessions/analysis/builder/:id' })
    await pass(500)
    const sentence = 'verglichen mit'
    expect(field('t-mu-b').props.value).toBe('7,5')
    expect(page.text).toContain(`${sentence} 7,50`)
    await type('t-mu-b', '7,5 h')
    await pass(500)
    expect(page.text).not.toContain(sentence)
    expect(page.text).toContain(t('builder.errors.enter_value'))
  })
})

it.each([['number', NumberInput, () => t('errors.invalid_number')], ['day', DateInput, () => t('date_input.unreadable', { form: t('date_input.date') })]])(
  'a %s that cannot be read is also told to a screen reader', async (_kind, component, problem) => {
    page = await mountPage(component, { id: 'feld' })
    await type('feld', 'morgen')
    await fire(field('feld'), 'blur')
    await pass()
    expect(page.nodes(node => node.props.role === 'alert').map(node => node.text)).toEqual([problem()])
  })

it('the list of frequency bands shows its limits like the dialog', async () => {
  server.answer = ({ url }) => (url === 'frequency-bands/' ? [{ id: 1, name: 'Sigma', low_hz: 12.5, high_hz: 15 }] : [])
  page = await mountPage(FrequencyBandView)
  await pass(50)
  expect(page.text).toContain('12,5')
  expect(page.text).not.toContain('12.5')
})
