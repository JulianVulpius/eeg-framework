import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import StimulusView from '@/views/stimuli/StimulusView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, restore } from '../mountPage.js'

const media = vi.hoisted(() => ({ finish: null }))
vi.mock('@/utils/files/media', async (original) => ({
  ...(await original()), canOpenMedia: async () => true, readMediaDuration: () => new Promise(resolve => { media.finish = resolve })
}))
let page
beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { id: 1, is_admin: true }
})
afterEach(async () => {
  await page.leave()
  restore()
})

it('the length read from a file goes to the stimulus it was chosen for, not to the one opened meanwhile', async () => {
  const items = [{ id: 1, name: 'A', type: 'AUDIO', file: '/a.mp3', duration: 3 }, { id: 2, name: 'B', type: 'AUDIO', file: '/b.mp3', duration: 7 }]
  fakeServer(api, ({ url }) => (url === 'stimuli/' ? items : []))
  page = await mountPage(StimulusView, {}, { path: '/stimuli/items' })
  await pass(20)
  const state = page.parts('StimulusView')[0].setupState
  state.openItem(items[0])
  state.takeFile({ name: 'x.mp3' })
  state.openItem(items[1])
  media.finish(99)
  await pass(20)
  expect(state.form.duration).toBe(7)
})
