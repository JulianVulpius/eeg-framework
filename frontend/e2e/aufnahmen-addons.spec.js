import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { expect, test } from '@playwright/test'
import { api, checkPage, contrastProblems, DEMO, QUIET_TUTORIAL } from './helpers.mjs'

const PACK = process.env.EEG_PYTHON_PAKET || ''
const source = (name) => fs.readFileSync(path.join('src', 'addons', 'analysis', name), 'utf8')
const LOOP = `<!DOCTYPE html><html><head><script type="application/json" id="eeg-analysis">{"name": "Endlos", "kind": "recording", "signal": "eeg"}</script></head>
<body><script>eeg.analysis(function () { while (true) {} })</script></body></html>`
const SPY = `<!DOCTYPE html><html><head><script type="application/json" id="eeg-analysis">{"name": "Neugierig", "kind": "recording", "signal": "eeg"}</script></head>
<body><script>eeg.analysis(async function (input) {
  var tried = {}
  async function attempt (name, action) { try { await action(); tried[name] = 'offen' } catch (error) { tried[name] = 'gesperrt' } }
  await attempt('internet', function () { return fetch('/api/subjects/') })
  await attempt('skript', async function () { importScripts('https://cdn.jsdelivr.net/npm/lodash') })
  await attempt('speicher', async function () { if (!self.localStorage) throw new Error('kein Speicher') })
  await attempt('datenbank', function () { return new Promise(function (ok, no) { var r = indexedDB.open('x'); r.onsuccess = ok; r.onerror = no }) })
  await attempt('seite', async function () { return document.title })
  return { rows: [{ versuche: JSON.stringify(tried), gesehen: Object.keys(input.recording).sort().join(' ') }] }
})</script></body></html>`

const made = []
const addon = async (page, html) => {
  const entry = await api(page, 'POST', '/api/analysis/addons/', { html })
  made.push(entry.id)
  return entry
}
const analysis = async (page, name, first) => {
  const recipe = await api(page, 'POST', '/api/analysis/recipes/', { name, steps: [{ id: 's0', type: 'source', kind: 'recording', ...first }] })
  await page.goto(`/sessions/analysis/builder/${recipe.id}`)
  return recipe
}
const first = (page) => page.getByTestId('builder-step-0')

test.beforeEach(async ({ page }) => {
  await page.goto('/')
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test('a ready-made add-on evaluates the example recording and the result stays', async ({ page }) => {
  await page.goto('/sessions/analysis/builder')
  await page.getByTestId('builder-new').click()
  await page.locator('[data-template="recording"]').click()
  await page.getByTestId('builder-name').fill(`Aufnahmen ${Date.now()}`)
  await page.getByTestId('builder-create').click()
  const box = first(page)
  await expect(box.getByTestId('recording-study')).toHaveValue('sample')
  await box.locator('[data-example="recording_response"]').click()
  await expect(box.getByTestId('recording-addon')).not.toHaveValue('')
  const chosen = await box.getByTestId('recording-addon').inputValue()
  await box.getByTestId('recording-addon').selectOption('')
  await expect(box.locator('[data-example="recording_quality"]')).toBeVisible()
  await expect(box.locator('[data-example="recording_response"]')).toHaveCount(0)
  await box.getByTestId('recording-addon').selectOption(chosen)
  await expect(box.locator('[data-setting="ziel"]')).toHaveValue('Ziel')
  await box.getByTestId('recording-run').click()
  await expect(box.getByTestId('builder-preview')).toContainText('Zeilen: 16')
  await expect(box.getByTestId('addon-pictures')).toContainText('Mittlere Reaktion an Pz')
  await expect(box.getByTestId('recording-provenance')).toContainText('Eine Aufnahme ausgewertet')
  await expect(page.getByTestId('builder-step-1').getByTestId('builder-chart')).toBeVisible()
  await expect(page.getByTestId('builder-save-state')).toHaveText(/Gespeichert/)

  await box.locator('[data-setting="kanal"]').selectOption('Oz')
  await expect(box.getByTestId('recording-changed')).toBeVisible()
  await expect(page.getByTestId('builder-save-state')).toHaveText(/Gespeichert/)
  await page.reload()
  await expect(first(page).getByTestId('builder-preview')).toContainText('Zeilen: 16')
  await expect(first(page).getByTestId('addon-pictures')).toContainText('Mittlere Reaktion an Pz')
  expect((await contrastProblems(page)) || []).toEqual([])
  const [report] = await Promise.all([page.waitForEvent('download'), page.getByTestId('builder-report').click()])
  const html = fs.readFileSync(await report.path(), 'utf8')
  expect(html).toContain('Reaktion auf Marker')
  expect(html).toContain('Beispielaufnahme (erfunden)')
  expect(html).toContain('data:image/png;base64')
})

test('real recordings of a study: one after the other, with subject and phase added by the app', async ({ page }) => {
  const folder = fs.mkdtempSync(path.join('e2e', '.data', 'xdf-'))
  const backend = path.resolve('..', 'backend')
  const python = process.platform === 'win32' ? path.join(backend, 'venv', 'Scripts', 'python.exe') : path.join(backend, 'venv', 'bin', 'python')
  const written = spawnSync(python, ['manage.py', 'make_test_xdf', '--seconds', '40', '--out', path.resolve(folder)], { cwd: backend, encoding: 'utf8' })
  expect(written.status, written.stderr).toBe(0)
  const file = fs.readdirSync(folder).find(name => name.endsWith('.xdf'))
  const events = await api(page, 'GET', '/api/events/')
  const event = events.find(entry => entry.name === DEMO)
  const table = await api(page, 'GET', `/api/analysis/table/?event=${event.id}`)
  const sessions = table.rows.slice(0, 2).map(row => row.session_id)
  const known = (await api(page, 'GET', `/api/analysis/recordings/?event=${event.id}&signal=eeg`)).recordings.length
  expect(known, 'die CSV-Dateien der Demostudie zählen als Aufnahmen').toBeGreaterThan(0)
  for (const session of sessions) {
    const status = await page.evaluate(async ({ bytes, session, name }) => {
      const body = new FormData()
      body.append('session', session)
      body.append('recording_type', 'LSL')
      body.append('file', new File([Uint8Array.from(atob(bytes), c => c.charCodeAt(0))], name))
      const token = document.cookie.match(/csrftoken=([^;]+)/)?.[1] || ''
      return (await fetch('/api/recordings/', { method: 'POST', body, headers: { 'X-CSRFToken': token } })).status
    }, { bytes: fs.readFileSync(path.join(folder, file)).toString('base64'), session, name: `s${session}.xdf` })
    expect(status).toBe(201)
  }
  const entry = await addon(page, source('recording-response.html').replace('"Reaktion auf Marker"', '"Reaktion echt"'))
  await analysis(page, `Echte Aufnahmen ${Date.now()}`, { addon: String(entry.id), event: String(event.id), settings: { ziel: '1', vergleich: '' } })
  const box = first(page)
  await expect(box.getByTestId('recording-found')).toContainText(`${known + 2} Aufnahmen gefunden`)
  await box.getByTestId('recording-run').click()
  await expect(box.getByTestId('builder-preview')).toContainText('Zeilen: 16')
  for (const row of table.rows.slice(0, 2)) await expect(box.getByTestId('addon-picture-choice')).toContainText(row.subject)
  await expect(box.getByTestId('addon-pictures')).toContainText('1 / 2')
  await box.getByTestId('addon-picture-next').click()
  await expect(box.getByTestId('addon-pictures')).toContainText('2 / 2')
})

test('an endless loop does not freeze the page and can be cancelled', async ({ page }) => {
  const entry = await addon(page, LOOP)
  await analysis(page, `Endlos ${Date.now()}`, { addon: String(entry.id), sample: true })
  await first(page).getByTestId('recording-run').click()
  await expect(first(page).getByTestId('recording-progress')).toBeVisible()
  await page.locator('[data-testid="builder-title"]').fill('Die Seite antwortet')
  await expect(page.getByTestId('builder-save-state')).toHaveText(/Gespeichert/)
  await first(page).getByTestId('recording-stop').click()
  await expect(first(page).getByTestId('recording-run')).toBeEnabled()
  await expect(page.locator('iframe')).toHaveCount(0)
})

test('an add-on reaches neither the internet nor the app and never learns whose recording it is', async ({ page }) => {
  const asked = []
  page.on('request', request => { if (request.url().includes('/api/subjects/')) asked.push(request.url()) })
  const entry = await addon(page, SPY)
  await analysis(page, `Neugierig ${Date.now()}`, { addon: String(entry.id), sample: true })
  await first(page).getByTestId('recording-run').click()
  const preview = first(page).getByTestId('builder-preview')
  await expect(preview).toContainText('gesperrt')
  await expect(preview).not.toContainText('offen')
  await expect(preview).toContainText('channels data duration')
  await expect(preview).not.toContainText('session_id subject')
  expect(asked).toEqual([])
})

test('the assistant: recording, prompt, answer, checked against the known solution, saved', async ({ page }) => {
  await page.goto('/sessions/analysis/builder')
  await page.getByTestId('addon-ai-open').click()
  await page.getByTestId('assistant').getByText('Aufnahmen auswerten', { exact: true }).click()
  await expect(page.getByTestId('assistant-wish')).toHaveValue(/200 ms vor bis 800 ms/)
  await page.locator('[data-recording-template="heart"]').click()
  await expect(page.getByTestId('assistant-wish')).toHaveValue(/RMSSD/)
  await page.locator('[data-recording-template="response"]').click()
  await page.getByTestId('assistant-next').click()
  await expect(page.getByTestId('assistant-order')).toHaveValue(/"latency_ms"[\s\S]*markersOf/)
  await page.getByTestId('assistant-next').click()
  await page.getByTestId('assistant-answer').fill(source('recording-response.html').replace('"Reaktion auf Marker"', '"Reaktion von der KI"'))
  await expect(page.getByTestId('assistant-ok')).toContainText('Reaktion von der KI')
  await page.getByTestId('assistant-next').click()
  await expect(page.getByTestId('assistant-compare')).toHaveAttribute('data-ok', 'yes')
  await expect(page.getByTestId('assistant-compare')).toContainText('300 ms')
  const over = await page.locator('.modal-content').evaluate(node => node.scrollWidth - node.clientWidth)
  expect(over).toBeLessThanOrEqual(1)
  await page.getByTestId('assistant-save').click()
  await expect(page.locator('.builder-card').filter({ hasText: 'Reaktion von der KI' })).toContainText('liest Aufnahmen')
})

test('without Python the app says what to do; with the package MNE finds the P300', async ({ page }) => {
  test.setTimeout(240_000)
  const entry = await addon(page, source('recording-response-mne.html'))
  await analysis(page, `MNE ${Date.now()}`, { addon: String(entry.id), sample: true })
  const box = first(page)
  await box.getByTestId('recording-run').click()
  await expect(box.getByTestId('recording-error')).toContainText('braucht Python')
  await expect(box.getByTestId('python-download')).toBeVisible()
  test.skip(!PACK, 'EEG_PYTHON_PAKET=<gespeichertes Paket.zip> prüft auch Python selbst')
  await box.getByTestId('python-file').setInputFiles(PACK)
  await expect(box.getByTestId('recording-error')).toHaveCount(0, { timeout: 60_000 })
  await box.getByTestId('recording-run').click()
  await expect(box.getByTestId('recording-provenance')).toContainText('mne 1.13.2', { timeout: 120_000 })
  await expect(box.getByTestId('builder-preview')).toContainText('Zeilen: 16')
  await expect(box.locator('img.addon-picture')).toBeVisible()
  const row = box.getByTestId('builder-preview').locator('tr', { hasText: 'Pz' }).first()
  const latency = Number(await row.locator('td').nth(8).textContent())
  expect(Math.abs(latency - 300)).toBeLessThanOrEqual(30)
})

test('the new places stay tidy, also on a narrow screen', async ({ page }) => {
  await page.goto('/sessions/analysis/builder')
  await page.getByTestId('python-details').locator('summary').click()
  await expect(page.getByTestId('python-pack')).toBeVisible()
  await page.setViewportSize({ width: 420, height: 900 })
  const wide = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
  expect(wide).toBeLessThanOrEqual(1)
  expect((await checkPage(page, '/sessions/analysis/builder'))?.problems || []).toEqual([])
})

test.afterAll(async ({ browser }) => {
  const page = await browser.newPage({ storageState: 'e2e/.auth/admin.json' })
  await page.goto('/')
  for (const id of made) await api(page, 'DELETE', `/api/analysis/addons/${id}/`).catch(() => {})
  await page.close()
})
