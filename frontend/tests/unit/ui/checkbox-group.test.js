import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import SearchableCheckboxGroup from '@/components/ui/SearchableCheckboxGroup.vue'
import { fakeBrowser, mountPage, pass, restore } from '../mountPage.js'

let page
beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
})
afterEach(async () => {
  await page.leave()
  restore()
})

it('a search does not go on hiding entries when its field is gone', async () => {
  const entries = (name, n) => Array.from({ length: n }, (_, id) => ({ id, name: `${name} ${id}` }))
  page = await mountPage(SearchableCheckboxGroup, { modelValue: [], options: entries('Termin', 9) })
  const search = () => page.node(node => node.props.type === 'text')
  search().props['onUpdate:modelValue']('Termin 7')
  await pass()
  expect(page.nodes(node => node.props.type === 'checkbox')).toHaveLength(1)
  page.props.options = entries('Messung', 2)
  await pass()
  expect(search()).toBeNull()
  expect(page.nodes(node => node.props.type === 'checkbox')).toHaveLength(2)
})
