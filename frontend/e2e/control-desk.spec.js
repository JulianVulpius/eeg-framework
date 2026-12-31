import { expect, test } from '@playwright/test'
import { api } from './helpers.mjs'

async function fakeEngine (page) {
  const engine = { markers: [], watch: null, live: null }
  const udp = { enabled: true, host: '127.0.0.1', port: 1000, target: '127.0.0.1:1000', error: null }
  await page.routeWebSocket(/:8001\/ws$/, (socket) => {
    socket.onMessage((raw) => {
      const data = JSON.parse(raw)
      if (data.type !== 'trigger') return
      engine.markers.push(data.description)
      socket.send(JSON.stringify({ type: 'ack', id: data.id, ok: true, error: null, engine_wall_ns: '1', udp: 'sent', lsl_time: null }))
    })
    socket.send(JSON.stringify({ type: 'hello', udp_target: udp.target, udp, lsl_markers: false }))
  })
  await page.routeWebSocket(/:8001\/ws\/heartrate/, (socket) => { engine.watch = socket })
  await page.routeWebSocket(/:8001\/ws\/live/, (socket) => { engine.live = socket })
  await page.route(/:8001\/lsl\/status/, route => route.fulfill({
    headers: { 'Access-Control-Allow-Origin': test.info().project.use.baseURL, 'Access-Control-Allow-Credentials': 'true' },
    json: { available: false, control: true, udp }
  }))
  return engine
}

async function pick (page, field, text) {
  await page.locator(field).fill(text)
  await page.getByRole('option', { name: text }).first().click()
}

async function playlistOf (page, stimuli) {
  const stamp = Date.now()
  const made = []
  for (const [i, stimulus] of stimuli.entries()) made.push(await api(page, 'POST', '/api/stimuli/', { name: `Regie ${stamp} ${i + 1}`, type: 'CUSTOM', description: `Text ${i + 1}`, ...stimulus }))
  return api(page, 'POST', '/api/playlists/', { name: `Regie ${stamp}`, stimuli: made.map(item => item.id) })
}

const GROUP = 'Emotionsstudie'

test('clean at first, everything open on demand, and the browser remembers it', async ({ page }) => {
  await fakeEngine(page)
  await page.goto('/sessions/control')
  const open = page.locator('.dock-panel:visible')
  await expect(open).toHaveCount(1)
  await expect(open).toContainText('EEG mit dem Unicorn Recorder')
  await page.getByTestId('dock-all').click()
  await expect(open).toHaveCount(await page.locator('.dock-tab').count())
  await page.reload()
  await expect(page.getByTestId('dock-all')).toHaveText('Alles schließen')
  await page.getByTestId('dock-all').click()
  await expect(open).toHaveCount(0)
  await page.getByTestId('dock-log').click()
  await page.reload()
  await expect(open).toHaveCount(1)
  await expect(open).toContainText('Protokoll')

  const menu = page.getByRole('complementary').first()
  expect((await menu.boundingBox()).width).toBeLessThan(80)
  await menu.getByRole('link', { name: 'Geräte & Aufnahme' }).click()
  await expect(page).toHaveURL(/\/sessions\/devices/)
  await page.goto('/sessions/list')
  expect((await menu.boundingBox()).width).toBeGreaterThan(200)
})

test('the pre-check leads to what is missing; playlist and marker group belong together from then on', async ({ page }) => {
  await fakeEngine(page)
  const playlist = await playlistOf(page, [{ duration: 0.4 }])
  await page.goto('/sessions/control')
  await page.locator('[data-check="playlist"]').click()
  await expect(page.locator('#control-playlist')).toBeFocused()
  await pick(page, '#control-playlist', playlist.name)
  await pick(page, '#control-group', GROUP)
  await expect(page.getByTestId('control-say')).toContainText('1 Stimulus')
  await page.locator('.control-buttons').getByRole('button', { name: 'Start' }).click()
  await expect(page.locator('.complete-message')).toBeVisible()
  await expect(page.getByTestId('control-say')).toContainText('Unicorn Recorder')
  await page.reload()
  await pick(page, '#control-playlist', playlist.name)
  await expect(page.locator('#control-group')).toHaveValue(new RegExp(GROUP))
  await expect(page.getByTestId('preflight-open').locator('[data-check="group"]')).toHaveCount(0)
})

test('a window for the participant shows only the stimuli; closed in the middle, the run goes on here', async ({ page }) => {
  const engine = await fakeEngine(page)
  const playlist = await playlistOf(page, [{ duration: 2 }, { duration: 4 }, { duration: 1 }])
  await page.goto('/sessions/control')
  await pick(page, '#control-playlist', playlist.name)
  await pick(page, '#control-group', GROUP)
  const [popup] = await Promise.all([page.waitForEvent('popup'), page.getByTestId('participant-toggle').click()])
  await expect(popup.getByTestId('participant-wait')).toHaveText('Gleich geht es los.')
  await expect(page.getByTestId('participant-toggle')).toHaveAttribute('aria-pressed', 'true')

  await page.locator('.control-buttons').getByRole('button', { name: 'Start' }).click()
  await expect(popup.getByTestId('stimulus')).toHaveText('Text 1')
  await expect(page.getByTestId('stage-mirror')).toContainText('Text 1')
  await expect(popup.locator('button, input, a')).toHaveCount(0)
  await expect(popup.getByTestId('stimulus')).toHaveText('Text 2')
  await popup.close()
  await expect(page.locator('.stage-home').getByTestId('stimulus')).toHaveText('Text 2')
  await expect(page.getByTestId('stage-mirror')).toHaveCount(0)
  await expect(page.locator('.complete-message')).toBeVisible({ timeout: 15_000 })
  expect(engine.markers.map(text => text.replace(/Regie \d+ /, ''))).toEqual(['Start: 1', 'End: 1', 'Start: 2', 'End: 2', 'Start: 3', 'End: 3 (Playlist End)'])
  await page.getByTestId('dock-log').click()
  await expect(page.locator('[data-panel="log"]')).toContainText('Probandenfenster geschlossen')
})

test('a stimulus without a duration can be left also with the black screen in between', async ({ page }) => {
  await fakeEngine(page)
  const playlist = await playlistOf(page, [{ duration: 0 }, { duration: 0.3 }])
  await page.goto('/sessions/control')
  await pick(page, '#control-playlist', playlist.name)
  await pick(page, '#control-group', GROUP)
  await page.getByTestId('dock-options').click()
  await page.getByLabel(/Warten nach jedem Stimulus/).check()
  await page.locator('.control-buttons').getByRole('button', { name: 'Start' }).click()
  await expect(page.getByTestId('stimulus')).toHaveText('Text 1')
  const next = page.getByRole('button', { name: 'Nächster Stimulus' })
  await next.click()
  await expect(page.getByTestId('stimulus')).toHaveText('')
  await expect(page.getByTestId('control-say')).toContainText('Schwarzes Bild')
  await next.click()
  await expect(page.locator('.complete-message')).toBeVisible()
})

test('one button records the pulse into the session, from a chest strap as well', async ({ page }) => {
  const engine = await fakeEngine(page)
  const session = (await api(page, 'GET', '/api/sessions/'))[0]
  const before = (await api(page, 'GET', `/api/biosignal-streams/?session=${session.id}`)).map(stream => stream.id)
  await page.goto('/sessions/lsl')
  await expect(page).toHaveURL(/\/sessions\/devices$/)
  const start = page.getByTestId('record-start')
  await expect(start).toBeDisabled()
  await expect(page.getByTestId('record-say')).toContainText('Wählen Sie oben eine Sitzung')
  await page.goto(`/sessions/devices?sessionId=${session.id}`)
  await expect(start).toBeEnabled()
  await expect.poll(() => engine.live !== null).toBe(true)
  engine.live.send(JSON.stringify({ type: 'data', streams: {}, meta: [
    { key: 'ble_heartrate', name: 'BLE-HeartRate', channels: ['heart_rate', 'rr_interval'], unit: 'bpm', nominal_srate: 0, reduced: false, kind: 'ble_heartrate', modality: 'HR' },
    { key: 'unicorn', name: 'Unicorn', channels: ['Fz', 'Cz'], unit: 'microvolts', nominal_srate: 250, reduced: true, kind: 'unicorn', modality: 'EEG' }
  ] }))
  const beat = (t, bpm) => engine.live.send(JSON.stringify({ type: 'data', streams: { ble_heartrate: { t: [t], min: [[bpm, 800]], max: [[bpm, 800]] }, unicorn: { t: [t], min: [[1, 2]], max: [[3, 4]] } } }))
  beat(1, 81)
  await expect(page.getByTestId('hr-live-value')).toHaveText('81')
  await expect(page.getByTestId('hr-signals').locator('.signal-tile')).toHaveCount(2)
  await page.locator('[data-kind="unicorn"]').click()
  await expect(page.getByTestId('device-stage').locator('canvas')).toBeVisible()

  await start.click()
  await expect(page.getByTestId('record-state')).toHaveText('Aufnahme läuft')
  for (const [i, bpm] of [82, 83, 84].entries()) beat(2 + i, bpm)
  await expect(page.getByTestId('record-say')).toContainText('3 Messwerte')
  await page.getByTestId('record-stop').click()
  await expect(page.getByTestId('record-say')).toContainText('3 Messwerte')
  await expect(page.getByTestId('record-state')).toHaveText('Gespeichert')
  const made = (await api(page, 'GET', `/api/biosignal-streams/?session=${session.id}`)).filter(stream => !before.includes(stream.id))
  expect(made).toHaveLength(1)
  expect(made[0].ended_at).toBeTruthy()
  expect((await api(page, 'GET', `/api/biosignal-streams/${made[0].id}/data/`)).points.map(point => point.v)).toEqual([82, 83, 84])
  await page.getByTestId('dock-files').click()
  await expect(page.getByTestId('session-recordings')).toContainText('3 Messwerte')
  await api(page, 'DELETE', `/api/biosignal-streams/${made[0].id}/`)
})

test('on a narrow screen the panels stand below the stage, on a low one the menu stays in place', async ({ page }) => {
  await fakeEngine(page)
  const playlist = await playlistOf(page, [{ duration: 1 }, { duration: 1 }])
  await page.setViewportSize({ width: 768, height: 1024 })
  await page.goto('/sessions/control')
  await pick(page, '#control-playlist', playlist.name)
  const parts = ['.desk-head', '.desk-stage', '.strip', '.desk-bar', '.dock-tabs', '.dock-panels']
  const places = async () => Promise.all(parts.map(part => page.locator(part).boundingBox()))
  for (const all of [false, true]) {
    if (all) await page.getByTestId('dock-all').click()
    const boxes = await places()
    for (let i = 1; i < boxes.length; i++) expect(boxes[i].y, `${parts[i]} below ${parts[i - 1]}`).toBeGreaterThanOrEqual(boxes[i - 1].y + boxes[i - 1].height - 1)
  }
  expect(await page.evaluate(() => document.querySelector('main').scrollWidth <= document.querySelector('main').clientWidth)).toBe(true)
  await page.setViewportSize({ width: 1366, height: 600 })
  await expect(page.locator('.sidebar-rail')).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollHeight)).toBe(600)
})
