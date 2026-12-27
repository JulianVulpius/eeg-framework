import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'
import PlaylistShuffle from '@/components/domain/stimuli/PlaylistShuffle.vue'
import MediaPicker from '@/components/domain/studies/MediaPicker.vue'
import TriggerShuffle from '@/components/domain/triggers/TriggerShuffle.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import BaseTransferList from '@/components/ui/BaseTransferList.vue'
import MetadataValueInput from '@/components/ui/MetadataValueInput.vue'
import { hasUnsaved } from '@/composables/useUnsaved'
import api from '@/services/api'
import { fakeBrowser, fakeServer, fire, mountPage, pass, restore, t } from '../mountPage.js'

let page
const listed = [{ id: 1, name: 'A' }, { id: 2, name: 'B' }]
const images = listed.map(({ id, name }) => ({ id, media_type: 'IMAGE', original_filename: name, file: '/x.png' }))
const labelled = (label) => () => page.nodes(node => node.type === 'button' && node.props['aria-label'] === label)[0]
const entry = (role) => () => page.nodes(node => node.props.role === role)[0]
const ranking = { id: 1, expected_data_type: 'RANKING', choices: ['A', 'B'] }

const open = async (part, props, value) => {
  const model = ref(value)
  page = await mountPage({ render: () => h(BaseModal, { isOpen: true, title: 'x' }, () => h('form', [
    h(part, { ...props, modelValue: model.value, 'onUpdate:modelValue': (next) => { model.value = next } })])) })
  await pass(10)
}

beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  document.getElementById = () => null
  fakeServer(api, () => images)
})
afterEach(async () => { await page.leave(); restore() })

it.each([
  ['order of a ranking', MetadataValueInput, { def: ranking }, ['A', 'B'], [labelled(t('views.runner.rank_down', { item: 'A' }))]],
  ['playlist', PlaylistShuffle, { availableItems: listed }, [], [entry('button')]],
  ['markers of a group', TriggerShuffle, { allOptions: listed }, [], [entry('button')]],
  ['channels of a device', BaseTransferList, { options: listed, leftTitle: 'l', rightTitle: 'r' }, [],
    [entry('option'), labelled(t('actions.transfer_add'))]],
  ['order of images', MediaPicker, { kinds: ['IMAGE'], multiple: true }, [1, 2], [labelled(t('views.components.gallery_down', { name: 'A' }))]]
])('a dialog asks before it drops what was changed with a click: %s', async (_name, part, props, value, clicks) => {
  await open(part, props, value)
  for (const search of page.nodes(node => String(node.props.class).includes('shuffle-search'))) search.dispatchEvent({ type: 'input' })
  expect(hasUnsaved(), 'looking for an entry changes nothing').toBe(false)
  for (const button of clicks) await page.click(button())
  expect(hasUnsaved()).toBe(true)
})

it('an entry chosen from a list without typing counts as well', async () => {
  await open(BaseSearchSelect, { options: listed, inputId: 'x' }, null)
  const field = page.node(node => node.props.id === 'x')
  await fire(field, 'focus')
  for (const key of ['ArrowDown', 'ArrowDown', 'Enter']) await fire(field, 'keydown', { key })
  expect(hasUnsaved()).toBe(true)
})
