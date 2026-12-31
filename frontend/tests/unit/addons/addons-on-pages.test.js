import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ANALYSIS_ADDON_EXAMPLES } from '@/addons/analysis/index.js'
import { addonIn } from '@/addons/inLanguage'
import { ADDON_TASKS } from '@/addons/tasks'
import AddonAiAssistant from '@/components/domain/addons/AddonAiAssistant.vue'
import AddonComponentEditor from '@/components/domain/addons/AddonComponentEditor.vue'
import TemplatePicker from '@/components/domain/studies/TemplatePicker.vue'
import { useAuth } from '@/composables/useAuth'
import api from '@/services/api'
import { checkAnalysisAddon } from '@/utils/addons/analysisAddons'
import AnalysisBuilderListView from '@/views/analysis/AnalysisBuilderListView.vue'
import AnalysisBuilderView from '@/views/analysis/AnalysisBuilderView.vue'
import { fakeBrowser, fakeServer, fire, mountPage, pass, restore } from '../mountPage.js'

vi.mock('@/components/domain/studies/MediaPicker.vue', () => ({ default: { __name: 'MediaPicker', inheritAttrs: false, render: () => null } }))

const codeOf = (key, language) => checkAnalysisAddon(addonIn(ANALYSIS_ADDON_EXAMPLES.find(example => example.key === key).code, language)).code
const installed = (id, key, language, more = {}) => {
  const { code, manifest } = checkAnalysisAddon(codeOf(key, language))
  return { id, name: manifest.name, kind: manifest.kind, html: code, manifest, mine: true, checksum: String(id), ...more }
}

let page, server
beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { id: 5, username: 'nina', is_admin: true, levels: {}, own: [], roles: [], study_grants: [], preferences: {} }
})
afterEach(async () => {
  await page.leave()
  restore()
})
const open = async (view, options, answer) => {
  server = fakeServer(api, answer)
  page = await mountPage(view, options.props, options)
  await pass(50)
  await page.speak('en')
}

describe('the list of the analysis builder in English', () => {
  const button = (key) => page.node(node => node.type === 'button' && node.props['data-example'] === key)
  const openList = (addons) => open(AnalysisBuilderListView, { path: '/sessions/analysis/builder' }, ({ method, url, data }) => {
    if (method === 'get') return url === 'analysis/addons/' ? addons : []
    return { id: 9, notes: [], ...checkAnalysisAddon(data.html).manifest }
  })

  it('an add-on taken over in German counts as there, a new one comes in English', async () => {
    await openList([installed(1, 'percent_of_max', 'de')])
    expect([button('percent_of_max').props.disabled, button('percent_of_max').props['data-outdated']]).toEqual([true, null])
    await page.click(button('recording_quality'))
    expect(server.of('post analysis/addons/')[0].data.html).toContain('"name": "Signal quality"')
    expect(button('recording_quality').props.disabled).toBe(true)
  })

  it('an update keeps the language it was taken over in, so saved settings go on fitting', async () => {
    const manifest = { ...installed(1, 'labchart_text', 'de').manifest, version: '1' }
    await openList([installed(1, 'labchart_text', 'de', { manifest })])
    expect(button('labchart_text').props['data-outdated']).toBe('yes')
    await page.click(button('labchart_text'))
    expect(server.of('patch analysis/addons/1/')[0].data.html).toBe(codeOf('labchart_text', 'de'))
  })
})

describe('an analysis in English', () => {
  const openAnalysis = (addons, step) => open(AnalysisBuilderView, { path: '/sessions/analysis/builder/7', route: '/sessions/analysis/builder/:id' }, ({ url }) => {
    if (url === 'analysis/recipes/7/') return { id: 7, name: 'A', description: '', mine: true, pictures: {}, steps: [{ id: 's0', type: 'source', ...step }] }
    return url === 'analysis/addons/' ? addons : []
  })
  const offered = () => page.nodes(node => node.type === 'button' && node.props['data-example']).map(node => node.props['data-example'])

  it('does not offer what is there in German, and knows the reader for LabChart by both names', async () => {
    await openAnalysis([installed(1, 'recording_quality', 'de')], { kind: 'recording' })
    expect(offered()).toEqual(['recording_response', 'recording_heart', 'recording_response_mne'])
    for (const language of ['de', 'en']) {
      await page.leave()
      await openAnalysis([installed(3, 'labchart_text', language)], { kind: 'addon', example: 'labchart_text' })
      expect(page.parts('AnalysisBuilderView')[0].setupState.steps[0].addon, language).toBe('3')
      expect(page.node('builder-sample'), language).not.toBe(null)
    }
  })
})

describe('a task taken over in English', () => {
  const REST = addonIn(ADDON_TASKS.find(task => task.key === 'rest_eeg').code, 'en')
  const pick = (place) => open(TemplatePicker, { props: { place }, path: '/?templates=1' }, ({ method, url }) => {
    if (url === 'component-types/') return [{ id: 4, identifier: 'ADDON' }]
    if (url === 'templates/experiments/') return method === 'get' ? [{ id: 'alpha_eyes', tasks: ['rest_eeg'], allowed: true }] : { templates: [], created: [] }
    return []
  })

  it('comes in English, alone and as part of a ready experiment', async () => {
    await pick('components')
    await page.click(page.node('task-add-rest_eeg'))
    expect(server.of('post components/')[0].data.parameter.html).toBe(REST)
    await page.leave()
    await pick('appointments')
    await page.click(page.node('experiment-add-alpha_eyes'))
    expect(server.of('post templates/experiments/')[0].data.tasks.rest_eeg.html).toBe(REST)
  })

  it('and as an example in the editor of a component', async () => {
    const saved = vi.fn()
    await open(AddonComponentEditor, { props: { modelValue: {}, 'onUpdate:modelValue': saved } }, () => [])
    await fire(page.node(node => node.props.id === 'addon-example'), 'change', { target: { value: 'rest_eeg' } })
    const { html, settings } = saved.mock.lastCall[0]
    expect([html, settings.first]).toEqual([REST.trim(), 'Eyes open'])
  })
})

describe('the assistant for add-ons in English', () => {
  it('puts in an English example answer and tries it on an English table', async () => {
    await open(AddonAiAssistant, { props: { isOpen: true } }, () => [])
    const assistant = page.parts('AddonAiAssistant')[0].setupState
    for (const [form, name] of [[{ kind: 'step' }, 'Learning path: Doubling'], [{ kind: 'recording', template: 'heart' }, 'Heart rate per section'],
      [{ kind: 'recording', python: true }, 'Response to markers (MNE)']]) {
      Object.assign(assistant.form, { python: false, ...form })
      expect(checkAnalysisAddon(assistant.practiceAnswer()).manifest.name).toBe(name)
    }
    expect(assistant.table.columns.map(column => column.label)).toEqual(['Subject', 'Group', 'Value A', 'Value B'])
  })
})
