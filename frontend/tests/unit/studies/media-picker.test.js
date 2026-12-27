import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h, reactive } from 'vue'
import api from '@/services/api'
import MediaPicker from '@/components/domain/studies/MediaPicker.vue'
import { fakeBrowser, fakeServer, fire, mountPage, pass, restore, t } from '../mountPage.js'

const FILES = [
  { id: 1, original_filename: 'wald.png', media_type: 'IMAGE', file: '/a.png' },
  { id: 2, original_filename: 'glocke.mp3', media_type: 'AUDIO', file: '/b.mp3' },
  { id: 3, original_filename: 'film.mp4', media_type: 'VIDEO', file: '/c.mp4' }
]
let page, server, chosen
const open = async (props) => {
  page = await mountPage({
    render: () => h(MediaPicker, { modelValue: chosen.ids, multiple: true, ...props, 'onUpdate:modelValue': (ids) => { chosen.ids = ids } })
  })
  await pass()
}
const offered = () => page.parts('MediaPicker')[0].setupState.free.map(entry => entry.id)
const upload = async (...files) => {
  await fire(page.node('media-file'), 'change', { target: { files, value: '' } })
  await pass()
}
const sound = () => new File(['x'], 'ton.mp3', { type: 'audio/mpeg' })
const problem = () => page.parts('MediaPicker')[0].setupState.problem

beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  chosen = reactive({ ids: [1] })
  let next = 10
  server = fakeServer(api, ({ method, data }) =>
    (method === 'get' ? FILES : { id: next++, original_filename: data.get('original_filename'), media_type: data.get('media_type'), file: '/n' }))
})
afterEach(async () => {
  await page?.leave()
  page = null
  restore()
})

describe('choosing files', () => {
  it('the button to upload stands above the list that opens by itself', async () => {
    chosen.ids = []
    await open({ kinds: ['IMAGE'] })
    const order = page.nodes(node => node.props['data-testid'] === 'media-upload' || node.props.role === 'combobox')
    expect(order.map(node => node.type)).toEqual(['button', 'input'])
  })

  it('a gallery takes several pictures, sounds only alone', async () => {
    await open({ kinds: ['IMAGE', 'AUDIO', 'VIDEO'] })
    expect(offered()).toEqual([])
    await upload(sound())
    expect(problem()).not.toBe('')
    expect([chosen.ids, server.of('post').length]).toEqual([[1], 0])
  })

  it('an add-on takes pictures and sounds together, but no film', async () => {
    await open({ kinds: ['IMAGE', 'AUDIO'], mixed: true })
    expect(offered()).toEqual([2])
    await upload(sound(), sound())
    expect([problem(), chosen.ids]).toEqual(['', [1, 10, 11]])
    await upload(new File(['x'], 'film.mp4', { type: 'video/mp4' }))
    expect([problem() !== '', chosen.ids.length]).toEqual([true, 3])
  })

  it('takes out the file whose button was pressed, even next to one that no longer exists', async () => {
    chosen.ids = [99, 1, 2]
    await open({ kinds: ['IMAGE', 'AUDIO'], mixed: true })
    const press = (key, name) => page.nodes(node => node.props['aria-label'] === t(`views.components.gallery_${key}`, { name }))[0]
    await fire(press('up', 'glocke.mp3'), 'click')
    expect(chosen.ids).toEqual([2, 1])
    await fire(press('remove', 'wald.png'), 'click')
    expect(chosen.ids).toEqual([2])
  })
})
