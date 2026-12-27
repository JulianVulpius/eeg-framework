import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import StandardMediaBlock from '@/components/domain/runner/StandardMediaBlock.vue'
import { fakeBrowser, fire, mountPage, restore, t } from '../mountPage.js'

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

it('any other film can be wound to every place', async () => {
  const film = await open({})
  expect(film.props.controlslist).toBeFalsy()
  expect(await windTo(film, 30)).toBe(30)
})
