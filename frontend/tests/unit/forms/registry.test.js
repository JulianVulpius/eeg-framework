import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { useAuth } from '@/composables/useAuth'
import api from '@/services/api'
import MetaDataRegistryView from '@/views/forms/MetaDataRegistryView.vue'
import { fakeBrowser, fakeServer, fire, mountPage, pass, restore, t, textOf } from '../mountPage.js'

const SUBJECT_TABLE = 7
const item = (id, category, isRequired) => ({ id, target_table: SUBJECT_TABLE, allowed_category: category, is_active: true, is_required: isRequired })
const ANSWERS = {
  'metadata/registry/': [item(1, 11, true), item(2, 12, false), item(3, 13, false)],
  'category/metadata-group/': [11, 12, 13, 14].map(id => ({ id, name: `Bereich ${id}` })),
  'content-types/': [{ id: SUBJECT_TABLE, model: 'subjectprofile' }, { id: 8, model: 'stimulus' }, { id: 9, model: 'location' }]
}

let page
beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { id: 1, is_admin: true, levels: {} }
})
afterEach(async () => {
  await page.leave()
  restore()
})

const setRequired = async (category, checked) => {
  const [box] = page.nodes(node => node.props.type === 'checkbox' && node.props.value === category)
  Object.assign(box, { checked, _value: category })
  await fire(box, 'change')
  await pass()
}

it('sends only what was changed for a table', async () => {
  const server = fakeServer(api, ({ url }) => ANSWERS[url] || {})
  page = await mountPage(MetaDataRegistryView)
  await pass(10)
  page.parts('RowName')[0].emit('open')
  await pass()
  const [lists] = page.parts('BaseTransferList')
  lists.emit('update:modelValue', [11, 12, 14])
  await pass()
  await setRequired(11, false)
  await setRequired(12, true)
  await fire(page.nodes(node => node.type === 'form')[0], 'submit')
  await pass(10)

  const sent = server.calls.filter(call => call.method !== 'get').map(({ method, url, data }) => [method, url, data])
  expect(sent).toEqual([
    ['delete', 'metadata/registry/3/', undefined],
    ['post', 'metadata/registry/', { target_table: SUBJECT_TABLE, allowed_category: 14, is_active: true, is_required: false, description: 'Assigned via UI' }],
    ['patch', 'metadata/registry/1/', { is_required: false }],
    ['patch', 'metadata/registry/2/', { is_required: true }]
  ])
})

it.each([['click', {}], ['input', { data: 'S' }]])('opens the list of the free tables with %s', async (event, details) => {
  fakeServer(api, ({ url }) => ANSWERS[url] || {})
  page = await mountPage(MetaDataRegistryView)
  await pass(10)
  await page.click(t('views.registry.add_button'))
  const [field] = page.nodes(node => node.props.placeholder === t('views.registry.search_table'))
  await fire(field, event, details)
  await pass()
  expect(page.nodes(node => node.type === 'li' && node.props.role === 'option').map(textOf)).toEqual(['Stimuli', 'Standorte'])
})
