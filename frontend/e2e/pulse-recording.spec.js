import { expect, test } from '@playwright/test'
import { api } from './helpers.mjs'

const CORS = { 'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*' }

async function fakeEngine (page) {
  const engine = {
    udp: { enabled: true, host: '127.0.0.1', port: 1000, target: '127.0.0.1:1000', error: null },
    markers: [], watch: null, saved: []
  }
  const hello = () => ({ type: 'hello', udp_target: engine.udp.target, udp: engine.udp, lsl_markers: false })
  await page.routeWebSocket(/:8001\/ws$/, (socket) => {
    socket.onMessage((raw) => {
      const data = JSON.parse(raw)
      if (data.type !== 'trigger') return
      engine.markers.push(data.trigger_value)
      socket.send(JSON.stringify({ type: 'ack', id: data.id, ok: true, error: null, engine_wall_ns: '1', udp: engine.udp.enabled ? 'sent' : 'off', lsl_time: null }))
    })
    socket.send(JSON.stringify(hello()))
  })
  await page.routeWebSocket(/:8001\/ws\/heartrate/, (socket) => { engine.watch = socket })
  await page.route(/:8001\/lsl\/settings/, async (route) => {
    if (route.request().method() === 'OPTIONS') return route.fulfill({ status: 204, headers: CORS })
    const change = route.request().postDataJSON()
    engine.saved.push(change)
    if (change.udp_port > 65535) return route.fulfill({ status: 400, headers: CORS, json: { detail: { errors: { udp_port: 'port 1-65535' } } } })
    if ('udp_markers' in change) engine.udp.enabled = change.udp_markers
    if ('udp_host' in change) engine.udp.host = change.udp_host
    if ('udp_port' in change) engine.udp.port = change.udp_port
    engine.udp.target = engine.udp.enabled ? `${engine.udp.host}:${engine.udp.port}` : ''
    return route.fulfill({ headers: CORS, json: { udp: engine.udp, markers: { active: false } } })
  })
  return engine
}

async function choose (page, index, text) {
  const setup = page.locator('[data-tour="control-setup"]')
  const box = setup.getByRole('combobox').nth(index)
  await box.click()
  await box.fill(text)
  await setup.getByRole('option', { name: text }).first().click()
}

test('the marker target is visible, can be changed and tried out on the page of the presentation', async ({ page }) => {
  const engine = await fakeEngine(page)
  await page.goto('/sessions/control')
  await expect(page.getByTestId('marker-target-text')).toContainText('127.0.0.1:1000')

  await page.getByTestId('marker-test').click()
  await expect(page.getByTestId('marker-test-result')).toContainText('an 127.0.0.1:1000 gesendet')
  expect(engine.markers).toEqual(['1'])

  await page.getByTestId('marker-target-edit').click()
  const form = page.getByTestId('marker-target-form')
  await form.getByLabel('Rechner mit dem Unicorn Recorder').fill('192.168.1.50')
  await form.getByLabel('Port').fill('1001')
  await form.getByRole('button', { name: 'Speichern' }).click()
  await expect(form).toHaveCount(0)
  await expect(page.getByTestId('marker-target-text')).toContainText('192.168.1.50:1001')

  await page.getByTestId('plan-recorder').uncheck()
  await expect(page.getByTestId('marker-target')).toHaveCount(0)
  await expect(page.getByTestId('plan-log')).toContainText('nur im Protokoll')
  expect(engine.saved).toEqual([{ udp_host: '192.168.1.50', udp_port: 1001 }, { udp_markers: false }])
})

test('the pulse is recorded with the presentation and lands with the markers in the session', async ({ page }) => {
  const stamp = Date.now()
  const stimulus = await api(page, 'POST', '/api/stimuli/', { name: `Reiz ${stamp}`, type: 'CUSTOM', description: 'Hallo', duration: 3 })
  const playlist = await api(page, 'POST', '/api/playlists/', { name: `Playlist ${stamp}`, stimuli: [stimulus.id] })
  const [first, last] = (await api(page, 'GET', '/api/triggers/definitions/')).map(d => d.id)
  const group = await api(page, 'POST', '/api/triggers/groups/', { name: `Gruppe ${stamp}`, triggers: [first, last], default_roles: { start: first, end: last } })
  const session = (await api(page, 'GET', '/api/sessions/'))[0]
  const before = (await api(page, 'GET', `/api/biosignal-streams/?session=${session.id}`)).map(s => s.id)

  const engine = await fakeEngine(page)
  await page.goto(`/sessions/control?sessionId=${session.id}`)
  await page.getByTestId('plan-pulse').check()
  await expect(page.locator('[data-check="pulse"]')).toContainText('Noch kein Signal')
  await expect.poll(() => engine.watch !== null).toBe(true)
  await page.getByTestId('plan-pulse').uncheck()
  engine.watch.send(JSON.stringify({ bpm: 74 }))
  await expect(page.locator('[data-check="pulse"]')).toContainText('nicht angehakt')
  await expect(page.getByTestId('pulse-row')).toBeHidden()
  await page.getByTestId('plan-pulse').check()
  await expect(page.getByTestId('pulse-live')).toContainText('74 bpm')

  await choose(page, 1, playlist.name)
  await choose(page, 2, group.name)
  await page.getByTestId('dock-markers').click()
  const roles = page.locator('[data-tour="control-roles"]')
  await expect(roles).toBeVisible()
  const start = page.locator('.control-buttons').getByRole('button', { name: 'Start' })
  await expect(start).toBeEnabled()
  await start.click()
  await expect(page.getByTestId('pulse-live')).toContainText('wird aufgezeichnet')
  await expect(page.getByTestId('plan-pulse')).toBeDisabled()
  for (const bpm of [75, 76, 77]) engine.watch.send(JSON.stringify({ bpm }))
  await expect(page.getByTestId('pulse-saved')).toContainText('3 Messwerte', { timeout: 20_000 })

  const streams = (await api(page, 'GET', `/api/biosignal-streams/?session=${session.id}`)).filter(s => !before.includes(s.id))
  expect(streams).toHaveLength(1)
  expect(streams[0].ended_at).toBeTruthy()
  expect(streams[0].notes).toContain(playlist.name)
  const data = await api(page, 'GET', `/api/biosignal-streams/${streams[0].id}/data/`)
  expect(data.points.map(p => p.v)).toEqual([75, 76, 77])
  expect(data.markers.filter(m => m.kind === 'trigger').length).toBeGreaterThan(0)

  await api(page, 'DELETE', `/api/biosignal-streams/${streams[0].id}/`)
  await api(page, 'DELETE', `/api/triggers/groups/${group.id}/`)
  await api(page, 'DELETE', `/api/playlists/${playlist.id}/`)
})

test('a pulse without a session cannot be started', async ({ page }) => {
  await fakeEngine(page)
  await page.goto('/sessions/control')
  await page.getByTestId('plan-pulse').check()
  await expect(page.locator('[data-check="pulse"]')).toContainText('Für den Puls eine Sitzung wählen')
  await expect(page.getByTestId('pulse-row')).toContainText('Wählen Sie oben eine Sitzung')
  await page.getByTestId('plan-pulse').uncheck()
  await expect(page.locator('[data-check="pulse"]')).toHaveCount(0)
})
