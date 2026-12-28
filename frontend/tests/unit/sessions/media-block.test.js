import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import StandardDeviceSetup from '@/components/domain/runner/StandardDeviceSetup.vue'
import StandardDocumentBlock from '@/components/domain/runner/StandardDocumentBlock.vue'
import StandardGalleryBlock from '@/components/domain/runner/StandardGalleryBlock.vue'
import StandardMediaBlock from '@/components/domain/runner/StandardMediaBlock.vue'
import { needsScreen } from '@/composables/useIdleLogout'
import api from '@/services/api'
import { fakeBrowser, fakeServer, fire, mountPage, offline, pass, restore, t } from '../mountPage.js'

let page
beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
})
afterEach(async () => {
  await page.leave()
  restore()
})

const open = async (parameters) => {
  page = await mountPage(StandardMediaBlock, { parameters, media: { media_type: 'VIDEO', url: '/media/film.mp4', name: 'Film' } })
  return Object.assign(page.node(node => node.type === 'video'), { currentTime: 0, seeking: false, paused: true })
}
const playTo = async (film, time) => {
  film.currentTime = time
  await fire(film, 'timeupdate')
}
const windTo = async (film, time) => {
  Object.assign(film, { currentTime: time, seeking: true })
  await fire(film, 'seeking')
  await fire(film, 'timeupdate')
  film.seeking = false
  return film.currentTime
}

it('a film that has to be watched to the end can be wound back, but not past what was seen', async () => {
  const film = await open({ require_complete: true })
  expect(film.props.controlslist).toBe('noplaybackrate')
  await playTo(film, 8)
  expect(await windTo(film, 30)).toBe(8)
  expect(await windTo(film, 3)).toBe(3)
  expect(await windTo(film, 7)).toBe(7)
  await playTo(film, 40)
  await fire(film, 'ended')
  expect(await windTo(film, 60)).toBe(60)
  expect(page.text).not.toContain(t('views.runner.media_play_to_end'))
})

it('leaving the page while a film is playing shows no error: the browser reports the last time only afterwards', async () => {
  const film = await open({ require_complete: true })
  await playTo(film, 8)
  await page.leave()
  await expect(playTo(film, 8.2)).resolves.toBeUndefined()
  await expect(windTo(film, 30)).resolves.toBe(8.2)
})

const cross = { media_type: 'IMAGE', url: '/media/kreuz.png', name: 'Kreuz' }
it.each([
  ['a picture with a minimum time', StandardMediaBlock, { parameters: { min_seconds: 2 }, media: cross }],
  ['a gallery that turns its pages itself', StandardGalleryBlock, { parameters: { layout: 'slideshow', auto_advance_seconds: 1 }, gallery: [cross, cross] }]
])('%s keeps the screen on until the time is over', async (_name, block, props) => {
  page = await mountPage(block, props)
  await pass(1500)
  expect(needsScreen()).toBe(true)
  await pass(500)
  expect(needsScreen()).toBe(false)
})

it('any other film can be wound to every place', async () => {
  const film = await open({})
  expect(film.props.controlslist).toBeFalsy()
  expect(await windTo(film, 30)).toBe(30)
})

describe('the page does not go on', () => {
  it('while the confirmation of a document is not stored, which counts only for its own place', async () => {
    let isDown = true
    const server = fakeServer(api, () => {
      if (isDown) throw offline()
      return { confirmed_at: '2026-12-27T10:00:00Z' }
    })
    page = await mountPage(StandardDocumentBlock, { parameters: { require_confirm: true }, componentId: 3, repeat: 1, sessionId: 12 })
    page.node(node => node.props.type === 'checkbox').props['onUpdate:modelValue'](true)
    await expect(page.use.submit()).rejects.toThrow('Network Error')
    isDown = false
    await page.use.submit()
    expect(server.calls.map(call => call.data)).toEqual([{ component_id: 3, repeat: 1 }, { component_id: 3, repeat: 1 }])
  })

  it('while a device has no setup', async () => {
    const planned = [{ id: 7, device_model_id: 1, device_name: 'Kappe' }, { id: 8, device_model_id: 2, device_name: 'Uhr' },
      { id: 9, device_model_id: 3, device_name: 'Gurt' }]
    const setups = [{ id: 1, phase_config: null, device_model: 3, final_channels: {} }]
    fakeServer(api, ({ url }) => (url.includes('phase-device-configs') ? planned : setups))
    page = await mountPage(StandardDeviceSetup, { parameters: { require_all_devices: true }, needed: [1, 3], sessionId: 12, eventId: 5, pageGroupId: 10 })
    await pass(10)
    await expect(page.use.submit()).rejects.toThrow('device setup missing')
    await pass()
    expect(page.text).toContain(t('views.runner.device_setup_required', { devices: 'Kappe' }))
    expect(page.text).not.toContain('Kappe, ')
  })
})
