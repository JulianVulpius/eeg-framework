import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'
import BaseTransferList from '@/components/ui/BaseTransferList.vue'
import { fakeBrowser, mountPage, restore, t } from '../mountPage.js'

const OPTIONS = ['A', 'B', 'C', 'D'].map((name, index) => ({ id: index + 1, name }))

let page
beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
})
afterEach(async () => {
  await page.leave()
  restore()
})

it.each([
  ['actions.move_up', ['B', 'D'], [2, 1, 4, 3]],
  ['actions.move_up', ['A'], [1, 2, 3, 4]],
  ['actions.move_up', ['A', 'B'], [1, 2, 3, 4]],
  ['actions.move_down', ['A', 'B'], [3, 1, 2, 4]],
  ['actions.move_down', ['C', 'D'], [1, 2, 3, 4]],
  ['actions.move_down', ['D'], [1, 2, 3, 4]]
])('%s moves the chosen entries %s one place', async (action, names, expected) => {
  page = await mountPage(BaseTransferList, {
    modelValue: [1, 2, 3, 4], options: OPTIONS, leftTitle: 'left', rightTitle: 'right', enableOrdering: true,
    'onUpdate:modelValue': (ids) => { page.props.modelValue = ids }
  })
  for (const name of names) await page.click(page.nodes(node => node.props.role === 'option' && node.children.some(child => child.text.trim() === name))[0])
  await page.click(t(action))
  await nextTick()
  expect(page.props.modelValue).toEqual(expected)
})
