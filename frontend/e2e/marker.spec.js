import { expect, test } from '@playwright/test'
import { api } from './helpers.mjs'

async function fakeEngine (page) {
  const engine = { sent: [], socket: null, answers: true }
  const udp = { enabled: true, host: '127.0.0.1', port: 1000, target: '127.0.0.1:1000', error: null }
  await page.routeWebSocket(/:8001\/ws$/, (socket) => {
    if (!engine.answers) return socket.close()
    engine.socket = socket
    socket.onMessage((raw) => {
      const data = JSON.parse(raw)
      if (data.type !== 'trigger') return
      engine.sent.push([data.trigger_value, data.description.replace(/Marker \d+ /, '')])
      socket.send(JSON.stringify({ type: 'ack', id: data.id, ok: true, error: null, engine_wall_ns: '1', udp: 'sent', lsl_time: null }))
    })
    socket.send(JSON.stringify({ type: 'hello', udp_target: udp.target, udp, lsl_markers: false }))
  })
  await page.routeWebSocket(/:8001\/ws\/(heartrate|live)/, () => {})
  return engine
}

const ROLES = ['start', 'end', 'transition_start', 'transition_end', 'pause_start', 'pause_end']

async function prepare (page, stimuli) {
  const stamp = Date.now()
  const definitions = []
  for (const [i, name] of [...ROLES, 'free'].entries()) definitions.push(await api(page, 'POST', '/api/triggers/definitions/', { name: `${name} ${stamp}`, trigger_character: String(200 + i) }))
  const group = await api(page, 'POST', '/api/triggers/groups/', { name: `Gruppe ${stamp}`, triggers: definitions.map(entry => entry.id),
    default_roles: Object.fromEntries(ROLES.map((role, i) => [role, definitions[i].id])) })
  await api(page, 'POST', '/api/triggers/hotkeys/', { group: group.id, definition: definitions[6].id, key_code: 'm' })
  const ids = []
  for (const [i, stimulus] of stimuli.entries()) ids.push((await api(page, 'POST', '/api/stimuli/', { name: `Marker ${stamp} ${i + 1}`, type: 'CUSTOM', description: `Text ${i + 1}`, ...stimulus })).id)
  const playlist = await api(page, 'POST', '/api/playlists/', { name: `Marker ${stamp}`, stimuli: ids })
  await page.goto('/sessions/control')
  for (const [field, text] of [['#control-playlist', playlist.name], ['#control-group', group.name]]) {
    await page.locator(field).fill(text)
    await page.getByRole('option', { name: text }).first().click()
  }
  return { playlist, group }
}

const runs = async (page, playlist) => (await api(page, 'GET', '/api/presentation-runs/')).filter(run => run.playlist_name === playlist.name)
const button = (page, name) => page.locator('.control-buttons').getByRole('button', { name })

test('every marker carries its value, in order, also with pause, key and transition', async ({ page }) => {
  const engine = await fakeEngine(page)
  const { playlist } = await prepare(page, [{ duration: 2 }, { duration: 2, trigger_code: '77' }])
  await page.getByTestId('dock-options').click()
  await page.getByLabel(/Pausefunktion/).check()
  await page.getByLabel(/Automatische Übergangsmarker/).check()
  await page.getByLabel(/Abstand zum Stimuluswechsel/).fill('0.4')
  await page.getByTestId('dock-markers').click()
  await page.getByLabel('Tasten aktivieren').check()
  await button(page, 'Start').click()
  await expect.poll(() => engine.sent.length).toBe(2)
  await page.keyboard.press('m')
  await button(page, 'Pause').click()
  await page.waitForTimeout(600)
  expect(engine.sent.at(-1)[1], 'in der Pause geht nichts weiter').toBe('Pause Start')
  await button(page, 'Weiter').click()
  await expect(page.locator('.complete-message')).toBeVisible({ timeout: 15_000 })
  expect(engine.sent.map(([value, text]) => `${value} ${text.replace(/: .*/, match => match.replace(/ \d{13}/, ''))}`)).toEqual([
    '200 Start: 1', '203 Trans End: 1', expect.stringMatching(/^206 Manual: free/), '204 Pause Start', '205 Pause End', '202 Trans Start Next', '201 End: 1',
    '77 Start: 2', '203 Trans End: 2', '201 End: 2 (Playlist End)'])
  await expect(page.getByTestId('control-state')).toHaveText(/Gespeichert/)

  const [run] = await runs(page, playlist)
  expect(run.status).toBe('COMPLETED')
  const file = await (await page.request.get(`/api/presentation-runs/${run.id}/export/`)).text()
  const rows = file.split('\n').filter(line => /;trigger;/.test(line)).map(line => line.split(';'))
  const head = file.split('\n').find(line => line.includes('trigger_value')).split(';')
  expect(rows.map(row => row[head.indexOf('trigger_value')])).toEqual(engine.sent.map(([value]) => value))
})

test('a run that is stopped is no complete run, and leaving in the middle asks first', async ({ page }) => {
  const engine = await fakeEngine(page)
  const { playlist } = await prepare(page, [{ duration: 30 }])
  await button(page, 'Start').click()
  await expect.poll(() => engine.sent.length).toBe(1)
  await page.getByRole('complementary').first().getByRole('link', { name: 'Sitzungen' }).click()
  await expect(page.getByRole('dialog')).toContainText('Die Präsentation läuft noch')
  await page.getByTestId('leave-stay').click()
  await expect(page.getByTestId('stimulus')).toHaveText('Text 1')
  await button(page, 'Stopp').click()
  await expect.poll(async () => (await runs(page, playlist))[0].status).toBe('STOPPED')
  expect(engine.sent).toHaveLength(1)
})

test('engine and server fail in the middle: the log says so and is stored later', async ({ page }) => {
  const engine = await fakeEngine(page)
  const { playlist } = await prepare(page, [{ duration: 1 }, { duration: 1 }])
  await button(page, 'Start').click()
  await expect.poll(() => engine.sent.length).toBe(1)
  await page.route('**/api/presentation-runs/*/**', route => route.abort())
  engine.answers = false
  await engine.socket.close()
  await expect(page.locator('.complete-message')).toBeVisible()
  await page.getByTestId('dock-log').click()
  await expect(page.locator('[data-panel="log"]')).toContainText('NICHT GESENDET')
  await expect(page.locator('[data-panel="log"]')).toContainText('nicht gespeichert')
  await page.unroute('**/api/presentation-runs/*/**')
  await expect.poll(async () => (await runs(page, playlist))[0].status, { timeout: 20_000 }).toBe('COMPLETED')
  const [run] = await runs(page, playlist)
  const file = await (await page.request.get(`/api/presentation-runs/${run.id}/export/`)).text()
  expect(file.match(/;not_sent;/g)).toHaveLength(3)
  expect(file.match(/;confirmed;/g)).toHaveLength(1)
})
