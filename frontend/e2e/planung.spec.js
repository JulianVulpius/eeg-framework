import { Buffer } from 'node:buffer'
import fs from 'node:fs'
import path from 'node:path'
import { expect, test } from '@playwright/test'
import { api, menuChoice, QUIET_TUTORIAL } from './helpers.mjs'

const PIXEL = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64')

const made = []

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test.afterAll(async ({ browser }) => {
  const page = await browser.newPage({ storageState: 'e2e/.auth/admin.json' })
  await page.goto('/')
  for (const { study, session, identifier } of made) {
    await api(page, 'DELETE', `/api/sessions/${session.id}/?confirm=${encodeURIComponent(identifier)}`)
    await api(page, 'DELETE', `/api/events/${study.id}/`)
  }
  await page.close()
})

const typeOf = async (page, identifier) => (await api(page, 'GET', '/api/component-types/')).find(type => type.identifier === identifier).id
const block = async (page, kind, name, parameter) => api(page, 'POST', '/api/components/', { name, component_type: await typeOf(page, kind), parameter })

async function studyWith (page, name, pages) {
  const steps = []
  for (const [i, components] of pages.entries()) {
    steps.push(await api(page, 'POST', '/api/pages/', { name: `${name} ${['vorher', 'nachher', 'danach'][i]}`, scope: 'ALL', components: components.map(component => component.id) }))
  }
  const appointment = await api(page, 'POST', '/api/page-groups/', { name: `${name} Termin`, pages: steps.map(entry => entry.id) })
  const study = await api(page, 'POST', '/api/events/', { name })
  const group = await api(page, 'POST', '/api/event-management/groups/', { event: study.id, name: 'Alle' })
  await api(page, 'PATCH', `/api/events/${study.id}/`, { page_groups: [appointment.id] })
  await api(page, 'PATCH', `/api/event-management/groups/${group.id}/`, { page_groups: [appointment.id] })
  const subject = await api(page, 'POST', '/api/subjects/', { identifier: `${name}-01` })
  await api(page, 'POST', '/api/event-management/subject-assignments/', { event: study.id, subject: subject.id, group: group.id })
  const session = await api(page, 'POST', '/api/sessions/', { event: study.id, event_group: group.id, subject: subject.id, page_group: appointment.id })
  made.push({ study, session, identifier: subject.identifier })
  return { study, group, appointment, session }
}

async function fakeEngine (page, streams = []) {
  const engine = { started: [], stopped: [], live: null }
  const udp = { enabled: true, host: '127.0.0.1', port: 1000, target: '127.0.0.1:1000', error: null }
  const CORS = { 'Access-Control-Allow-Origin': test.info().project.use.baseURL, 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': '*', 'Access-Control-Allow-Credentials': 'true' }
  const listed = () => engine.started.map(uid => ({
    kind: `lsl:${uid}`, label: 'OpenBCI', running: true, available: true, publishes_lsl: false, needs_lsl: true, config_fields: [], description: '',
    status: { state: 'running', samples: 5, rejected: 0, rate: 250, last_values: null, stream: { name: 'OpenBCI', type: 'EEG', channel_count: 4, nominal_srate: 250, channel_format: 'float32', source_id: 'bci' }, info: {} }
  }))
  await page.routeWebSocket(/:8001\/ws$/, (socket) => {
    socket.onMessage((raw) => {
      const data = JSON.parse(raw)
      if (data.type === 'trigger') socket.send(JSON.stringify({ type: 'ack', id: data.id, ok: true, error: null, engine_wall_ns: '1', udp: 'sent', lsl_time: null }))
    })
    socket.send(JSON.stringify({ type: 'hello', udp_target: udp.target, udp, lsl_markers: false }))
  })
  await page.routeWebSocket(/:8001\/ws\/heartrate/, () => {})
  await page.routeWebSocket(/:8001\/ws\/live/, (socket) => { engine.live = socket })
  await page.route(/:8001\/(lsl|sources)/, async (route) => {
    const request = route.request()
    const url = new URL(request.url())
    const answer = (json) => route.fulfill({ headers: CORS, json })
    if (request.method() === 'OPTIONS') return route.fulfill({ status: 204, headers: CORS })
    if (url.pathname === '/lsl/streams') return answer({ streams })
    if (url.pathname === '/sources') return answer({ sources: listed(), load_errors: {}, lsl_available: true, control: true })
    if (url.pathname === '/sources/lsl/start') {
      const { stream } = request.postDataJSON().config
      engine.started.push(stream)
      return answer({ state: 'running', config: { stream } })
    }
    if (url.pathname.endsWith('/stop')) {
      engine.stopped.push(decodeURIComponent(url.pathname.split('/')[2]))
      engine.started = []
      return answer({ state: 'stopped' })
    }
    if (url.pathname === '/lsl/status') return answer({ available: true, control: true, markers: { active: true }, udp, recording: {}, settings: {}, labrecorder: {}, lan_addresses: [] })
    return answer({})
  })
  return engine
}

test('the same questionnaire before and after keeps both answers', async ({ page }) => {
  const question = await api(page, 'POST', '/api/metadata/definitions/', { name: 'Anspannung jetzt', expected_data_type: 'INTEGER' })
  const form = await api(page, 'POST', '/api/metadata/groups/', { name: `Anspannung ${Date.now()}`, definitions: [question.id] })
  const asked = await block(page, 'METADATA_FORM', 'Anspannung', { metadata_group_id: form.id, show_title: true, scale_matrix: true })
  const { session } = await studyWith(page, 'Doppelt', [[asked], [asked]])
  await page.goto(`/sessions/runner?sessionId=${session.id}`)
  for (const value of ['3', '8']) {
    const field = page.getByLabel(/Anspannung jetzt/).locator('visible=true')
    await expect(field).toHaveValue('')
    await field.fill(value)
    await page.locator('[data-tour="runner-next"]').click()
  }
  await expect(page.locator('[data-tour="runner-finished"]')).toBeVisible()
  await page.goto(`/sessions/reports/single?sessionId=${session.id}`)
  await expect(page.locator('.group-card').filter({ hasText: 'Doppelt vorher' })).toContainText('3')
  await expect(page.locator('.group-card').filter({ hasText: 'Doppelt nachher' })).toContainText('8')
  await page.goto(`/sessions/runner?sessionId=${session.id}`)
  await expect(page.getByLabel(/Anspannung jetzt/).locator('visible=true')).toHaveValue('3')
})

test('the course is fixed with the block, locked in the presentation, and a change shows up in the report', async ({ page }) => {
  await fakeEngine(page)
  const stamp = Date.now()
  const stimuli = []
  for (let i = 1; i <= 6; i++) stimuli.push(await api(page, 'POST', '/api/stimuli/', { name: `Reiz ${stamp}-${i}`, type: 'CUSTOM', description: `Text ${i}`, duration: 0.2 }))
  const playlist = await api(page, 'POST', '/api/playlists/', { name: `Reihe ${stamp}`, stimuli: stimuli.map(stimulus => stimulus.id) })
  const markers = (await api(page, 'GET', '/api/triggers/groups/')).find(group => group.name.includes('Emotionsstudie'))
  const show = await block(page, 'PRESENTATION', `Reihe ${stamp}`, { playlist: playlist.id, trigger_group: markers.id })
  const place = await api(page, 'POST', '/api/pages/', { name: `Seite ${stamp}`, scope: 'ALL', components: [show.id] })

  await page.goto(`/events/pages/${place.id}`)
  await page.getByRole('button', { name: show.name }).first().click()
  const dialog = page.getByTestId('component-dialog')
  await expect(dialog.getByTestId('component-flow-state')).toContainText('Nicht festgelegt')
  await dialog.getByTestId('component-flow').click()
  const course = page.getByTestId('flow-dialog')
  await course.getByLabel(/Reihenfolge je Sitzung mischen/).check()
  await course.getByLabel(/Quadrat für Fotodiode/).check()
  await course.getByLabel(/Automatische Übergangsmarker/).check()
  await expect(course.getByTestId('transition-fills')).toContainText('dauert nur 0,2 s')
  await course.getByLabel(/Automatische Übergangsmarker/).uncheck()
  await course.getByTestId('flow-save').click()
  await expect(course).toHaveCount(0)
  await expect(dialog.getByTestId('component-flow-state')).toContainText('Festgelegt: Fotodiode, gemischte Reihenfolge')
  await dialog.getByTestId('component-save').click()
  await expect(dialog).toHaveCount(0)

  const { session } = await studyWith(page, `Ablauf${stamp}`, [[show]])
  await page.goto(`/sessions/runner?sessionId=${session.id}`)
  await page.getByTestId('presentation-open').click()
  await expect(page.locator('[data-check="flow"]')).toContainText('Ablauf wie geplant')
  const order = async () => (await page.locator('.strip').innerText()).match(/Reiz \d+-\d/g)
  const first = await order()
  expect([...first].sort()).toEqual(stimuli.map(stimulus => stimulus.name))
  await page.reload()
  await expect.poll(order).toEqual(first)

  await page.getByTestId('dock-options').click()
  const diode = page.getByTestId('control-options').getByLabel(/Quadrat für Fotodiode/)
  await expect(diode).toBeChecked()
  await expect(diode).toBeDisabled()
  await page.getByTestId('control-flow-change').click()
  await diode.uncheck()
  await expect(page.getByTestId('control-flow')).toContainText('weicht vom geplanten Ablauf ab')
  await page.getByTestId('control-flow-back').click()
  await expect(diode).toBeChecked()
  await page.getByTestId('control-flow-change').click()
  await diode.uncheck()
  await page.locator('.control-buttons').getByRole('button', { name: 'Start' }).click()
  await expect(page.locator('.complete-message')).toBeVisible({ timeout: 20_000 })
  await expect.poll(async () => (await api(page, 'GET', `/api/sessions/${session.id}/report/`)).presentation_runs[0]?.status).toBe('COMPLETED')

  await page.goto(`/sessions/reports/single?sessionId=${session.id}`)
  await expect(page.getByTestId('run-changes')).toHaveText(/Anders als geplant: Fotodiode aus/)
  await page.getByText('Gemischte Reihenfolge').click()
  await expect(page.locator('.run-order')).toContainText(first.join(', '))
})

test('one presentation after the other: the next one that is planned is ready, and each is logged at its place', async ({ page }) => {
  await fakeEngine(page)
  const stamp = Date.now()
  const stimulus = await api(page, 'POST', '/api/stimuli/', { name: `Kurz ${stamp}`, type: 'CUSTOM', description: 'Text', duration: 0.2 })
  const playlist = await api(page, 'POST', '/api/playlists/', { name: `Zweimal ${stamp}`, stimuli: [stimulus.id] })
  const markers = (await api(page, 'GET', '/api/triggers/groups/')).find(group => group.name.includes('Emotionsstudie'))
  const show = await block(page, 'PRESENTATION', `Zweimal ${stamp}`, { playlist: playlist.id, trigger_group: markers.id })
  const { session } = await studyWith(page, `Zweimal${stamp}`, [[show], [show]])
  await page.goto(`/sessions/runner?sessionId=${session.id}`)
  await page.getByTestId('presentation-open').first().click()
  const start = page.locator('.control-buttons').getByRole('button', { name: 'Start' })
  const check = page.locator('[data-check="playlist"]')
  for (const [step, name] of [`Zweimal${stamp} vorher`, `Zweimal${stamp} nachher`].entries()) {
    await expect(check).toContainText(name)
    await start.click()
    await expect(page.locator('.complete-message')).toBeVisible({ timeout: 20_000 })
    await expect.poll(async () => (await api(page, 'GET', `/api/sessions/${session.id}/presentation/`)).planned.filter(entry => entry.shown).length).toBe(step + 1)
    await page.getByRole('button', { name: 'Noch eine Präsentation' }).click()
  }
  await expect(check).toContainText(`Zweimal${stamp}`)
  await expect(start).toBeVisible()
})

test('a question appears only after the fitting answer', async ({ page }) => {
  const stamp = Date.now()
  const smokes = await api(page, 'POST', '/api/metadata/definitions/', { name: `Rauchen Sie? ${stamp}`, expected_data_type: 'BOOLEAN' })
  const amount = await api(page, 'POST', '/api/metadata/definitions/', { name: `Wie viele am Tag? ${stamp}`, expected_data_type: 'INTEGER' })
  const form = await api(page, 'POST', '/api/metadata/groups/', { name: `Gewohnheiten ${stamp}`, definitions: [smokes.id, amount.id] })
  await page.goto(`/metadata/groups/${form.id}`)
  const second = page.locator(`[data-question="${amount.name}"]`)
  await second.getByTestId('row-menu').click()
  await page.getByRole('menu').getByTestId('row-condition-question').click()
  const dialog = page.getByTestId('condition-dialog')
  await expect(dialog.getByLabel('Ja')).toBeChecked()
  await dialog.getByTestId('condition-save').click()
  await expect(second.getByTestId('question-condition')).toHaveText(`Nur bei „${smokes.name}“: Ja`)
  const preview = page.getByTestId('form-preview')
  await expect(preview).not.toContainText(amount.name)
  await preview.getByText('Ja', { exact: true }).click()
  await expect(preview).toContainText(amount.name)

  await page.locator(`[data-question="${smokes.name}"]`).getByTestId('row-menu').click()
  await expect(page.getByRole('menu').getByTestId('row-condition-question')).toHaveCount(0)
  await page.keyboard.press('Escape')

  const asked = await block(page, 'METADATA_FORM', `Gewohnheiten ${stamp}`, { metadata_group_id: form.id })
  const { session } = await studyWith(page, `Bedingt${stamp}`, [[asked]])
  await page.goto(`/sessions/runner?sessionId=${session.id}`)
  const choose = (name) => page.getByRole('radiogroup').getByText(name, { exact: true }).click()
  await choose('Ja')
  await page.locator('[data-tour="runner-next"]').click()
  await expect(page.locator('.inline-error-message')).toHaveCount(1)
  await page.getByLabel(new RegExp('Wie viele am Tag')).fill('5')
  await choose('Nein')
  await expect(page.getByLabel(new RegExp('Wie viele am Tag'))).toHaveCount(0)
  await page.locator('[data-tour="runner-next"]').click()
  await expect(page.locator('[data-tour="runner-finished"]')).toBeVisible()
  const saved = await api(page, 'GET', `/api/sessions/${session.id}/saved_metadata/?group=${form.id}&component=${asked.id}`)
  expect(saved).toEqual({ [smokes.id]: 'false' })
})

test('a condition survives a new order, and the setup of a device and extra information follow it too', async ({ page }) => {
  const stamp = Date.now()
  const swapped = await api(page, 'POST', '/api/metadata/definitions/', { name: `Akku gewechselt? ${stamp}`, expected_data_type: 'BOOLEAN' })
  const which = await api(page, 'POST', '/api/metadata/definitions/', { name: `Welcher Akku? ${stamp}`, expected_data_type: 'STRING' })
  const condition = { [which.id]: { question: swapped.id, values: ['true'] } }
  const category = await api(page, 'POST', '/api/category/metadata-group/', { name: `Zusatz ${stamp}` })
  const form = await api(page, 'POST', '/api/metadata/groups/', { name: `Gerät ${stamp}`, category: category.id, definitions: [swapped.id, which.id], conditions: condition })

  await page.goto(`/metadata/groups/${form.id}`)
  const second = page.locator(`[data-question="${which.name}"]`)
  await second.getByRole('button', { name: /^Nach oben/ }).click()
  await expect(second.getByTestId('question-below')).toBeVisible()
  await second.getByTestId('question-condition').click()
  await expect(page.getByTestId('condition-dialog').getByLabel('Ja')).toBeChecked()
  await page.getByTestId('condition-dialog').getByRole('button', { name: 'Abbrechen' }).click()
  await second.getByRole('button', { name: /^Nach unten/ }).click()
  await expect(second.getByTestId('question-below')).toHaveCount(0)
  await expect(second.getByTestId('question-condition')).toBeVisible()

  const device = await api(page, 'POST', '/api/device-models/', { name: `Testgerät ${stamp}`, is_eeg: true, default_settings_group_id: form.id })
  const { study, group, appointment, session } = await studyWith(page, `Geraet${stamp}`, [[await block(page, 'DEVICE_SETUP', `Setup ${stamp}`, {})]])
  await api(page, 'POST', '/api/event-management/device-pool/', { event: study.id, device_model: device.id })
  await api(page, 'POST', '/api/event-management/phase-device-configs/', {
    event_group_id: group.id, target_page_group_id: appointment.id, master_device_id: device.id, expected_channels: [] })
  await page.goto(`/sessions/runner?sessionId=${session.id}`)
  await page.getByRole('button', { name: 'Gerät einrichten' }).click()
  const setup = page.getByRole('dialog')
  await expect(setup).toContainText(swapped.name)
  await expect(setup).not.toContainText(which.name)
  await setup.getByText('Nein', { exact: true }).click()
  await setup.getByRole('button', { name: 'Speichern und verwenden' }).click()
  await expect(page.locator('.setup-instances li')).toHaveCount(1)

  const table = (await api(page, 'GET', '/api/content-types/')).find(entry => entry.model === 'session')
  const rule = await api(page, 'POST', '/api/metadata/registry/', { target_table: table.id, allowed_category: category.id })
  await api(page, 'POST', '/api/metadata-instances/save-manual-instance/', {
    group: form.id, content_type: table.id, object_id: session.id, values: [{ definition: swapped.id, value: 'true' }, { definition: which.id, value: 'B2' }] })
  await page.goto('/sessions/list')
  await page.getByRole('searchbox').first().fill(`Geraet${stamp}`)
  await page.getByTestId('row-menu').first().click()
  await page.getByTestId('row-edit-metadata').click()
  const extra = page.getByRole('dialog')
  await expect(extra).toContainText(which.name)
  await extra.getByText('Nein', { exact: true }).click()
  await expect(extra).not.toContainText(which.name)
  await extra.getByRole('button', { name: 'Speichern' }).click()
  await expect.poll(async () => {
    const stored = await api(page, 'GET', `/api/metadata-instances/?content_type=${table.id}&object_id=${session.id}`)
    return (stored.results || stored).find(entry => entry.group === form.id).values.map(entry => entry.value)
  }).toEqual(['false'])
  await api(page, 'DELETE', `/api/metadata/registry/${rule.id}/`)
})

test('nothing a subject needs lies under the bar: the tick of a document, the field reached with Tab', async ({ page }) => {
  const stamp = Date.now()
  await page.setViewportSize({ width: 1366, height: 768 })
  const token = (await page.context().cookies()).find(cookie => cookie.name === 'csrftoken').value
  const uploaded = await page.request.post('/api/media/assets/', {
    headers: { 'X-CSRFToken': token },
    multipart: { file: { name: 'e.pdf', mimeType: 'application/pdf', buffer: Buffer.from('%PDF-1.4') }, media_type: 'DOCUMENT', original_filename: 'e.pdf' }
  })
  const consent = await block(page, 'DOCUMENT', `E2E Einwilligung ${stamp}`, { media_asset_id: (await uploaded.json()).id, require_confirm: true, caption: 'Bitte lesen Sie in Ruhe.' })
  const questions = []
  for (let i = 1; i <= 24; i++) questions.push((await api(page, 'POST', '/api/metadata/definitions/', { name: `E2E ${stamp} Frage ${i}`, expected_data_type: 'STRING' })).id)
  const long = await api(page, 'POST', '/api/metadata/groups/', { name: `E2E lang ${stamp}`, definitions: questions })
  const { session } = await studyWith(page, `E2E-L${stamp}`, [[consent], [await block(page, 'METADATA_FORM', `E2E lang ${stamp}`, { metadata_group_id: long.id })]])

  await page.goto(`/sessions/runner?sessionId=${session.id}&scope=ALL`)
  const bar = page.locator('.unified-bottom-bar')
  const box = async (part) => { const { y, height } = await part.boundingBox(); return { top: y, bottom: y + height } }
  await expect(page.locator('.confirm-box')).toBeVisible()
  expect((await box(page.locator('.confirm-box'))).bottom).toBeLessThanOrEqual((await box(bar)).top)

  await page.locator('.confirm-box input').check()
  await page.getByRole('button', { name: 'Weiter' }).click()
  const fields = page.locator('.component-wrapper input[type="text"]')
  await fields.first().click()
  const limits = { top: (await box(page.locator('.runner-header'))).bottom, bottom: (await box(bar)).top }
  for (const key of ['Tab', 'Shift+Tab']) {
    for (let i = 1; i < questions.length; i++) {
      await page.keyboard.press(key)
      const field = await box(page.locator(':focus'))
      expect(field.top, `${key} ${i}`).toBeGreaterThanOrEqual(limits.top)
      expect(field.bottom, `${key} ${i}`).toBeLessThanOrEqual(limits.bottom)
    }
  }
})

test('one block takes one file or several pictures', async ({ page }) => {
  const stamp = Date.now()
  const place = await api(page, 'POST', '/api/pages/', { name: `Medien ${stamp}`, scope: 'ALL', components: [] })
  await page.goto(`/events/pages/${place.id}`)
  await page.getByTestId('flow-new-component').click()
  await expect(page.getByRole('menu')).not.toContainText('Bildergalerie')
  await page.getByRole('menu').getByTestId('row-kind-MEDIA').click()
  const dialog = page.getByTestId('component-dialog')
  const upload = (...names) => dialog.getByTestId('media-file').setInputFiles(names.map(name => ({ name, mimeType: name.endsWith('.mp3') ? 'audio/mpeg' : 'image/png', buffer: PIXEL })))
  await upload(`a${stamp}.png`)
  await expect(dialog.getByLabel(/Mindestens anzeigen/)).toBeVisible()
  await expect(dialog.getByLabel('Darstellung')).toHaveCount(0)
  await upload(`ton${stamp}.mp3`)
  await expect(dialog).toContainText('Mehrere Dateien auf einmal gehen nur bei Bildern.')
  await upload(`b${stamp}.png`)
  await dialog.getByLabel('Darstellung').selectOption('slideshow')
  await expect(dialog.getByLabel(/Mindestens anzeigen/)).toHaveCount(0)
  await dialog.locator('#component-name').fill(`Zwei Bilder ${stamp}`)
  await dialog.getByTestId('component-save').click()
  await expect(dialog).toHaveCount(0)
  await expect(page.locator('.gallery-block')).toContainText('Bild 1 von 2')
  await page.getByRole('button', { name: `Zwei Bilder ${stamp}` }).first().click()
  await expect(dialog.locator('.picked li')).toHaveCount(2)
  await dialog.getByRole('button', { name: `b${stamp}.png entfernen` }).click()
  await expect(dialog.getByLabel(/Mindestens anzeigen/)).toBeVisible()
  await dialog.getByTestId('component-save').click()
  await expect(dialog).toHaveCount(0)
  await expect(page.locator('.gallery-block')).toHaveCount(0)
  await expect(page.locator('[data-preview-type="MEDIA"] img')).toBeVisible()
})

test('a file of the Unicorn Recorder can be looked at right in the report', async ({ page }) => {
  const upload = await block(page, 'RECORDING_UPLOAD', 'EEG-Datei', {})
  const { session } = await studyWith(page, `Datei${Date.now()}`, [[upload]])
  const lines = ['EEG 1,EEG 2,CNT,BAT,VALID,DT,TRIG']
  for (let i = 0; i < 2500; i++) lines.push([20 * Math.sin(2 * Math.PI * 10 * i / 250), 5, i + 9, 80, 1, 4, i % 1000 === 500 ? 7 : 0].join(','))
  const file = path.join(test.info().outputDir, 'unicorn.csv')
  fs.mkdirSync(path.dirname(file), { recursive: true })
  fs.writeFileSync(file, lines.join('\n'))
  await page.goto(`/sessions/runner?sessionId=${session.id}`)
  await page.locator('.recording-upload input[type="file"]').setInputFiles(file)
  await page.locator('[data-tour="runner-next"]').click()
  await expect(page.locator('[data-tour="runner-finished"]')).toBeVisible()
  await page.goto(`/sessions/reports/single?sessionId=${session.id}`)
  const row = page.locator('.lsl-row')
  await expect(row).toContainText('EEG')
  await expect(row).toContainText('Die Datei enthält 2 Marker, aber keinen aus dieser Sitzung.')
  await row.locator('button').click()
  await expect(page.getByRole('dialog').locator('canvas').first()).toBeVisible()
})

test('any visible stream can be watched with one click', async ({ page }) => {
  const streams = [
    { uid: 'abc', name: 'OpenBCI', type: 'EEG', channel_count: 4, nominal_srate: 250, channel_format: 'float32', source_id: 'bci', hostname: 'lab', duplicate: false },
    { uid: 'mrk', name: 'Marker', type: 'Markers', channel_count: 1, nominal_srate: 0, channel_format: 'string', source_id: 'm', hostname: 'lab', duplicate: false }
  ]
  const engine = await fakeEngine(page, streams)
  await page.goto('/sessions/devices')
  await page.getByTestId('dock-devices').click()
  const panel = page.getByTestId('device-panel')
  await expect(panel).toContainText('OpenBCI')
  await expect(panel.getByTestId('stream-watch')).toHaveCount(1)
  await panel.getByTestId('stream-watch').click()
  await expect(panel.locator('[data-source="lsl:abc"]')).toContainText('verbunden')
  expect(engine.started).toEqual(['abc'])
  await expect(panel.getByTestId('stream-watch')).toHaveCount(0)
  await expect.poll(() => engine.live !== null).toBe(true)
  engine.live.send(JSON.stringify({ type: 'data', streams: {}, meta: [{ key: 'lsl:abc', name: 'OpenBCI', channels: ['ch1', 'ch2', 'ch3', 'ch4'], unit: '', nominal_srate: 250, reduced: true, kind: 'lsl:abc', modality: 'EEG' }] }))
  await expect(page.getByTestId('device-stage')).toContainText('OpenBCI')
  await panel.locator('[data-source="lsl:abc"]').getByRole('button', { name: 'Stopp' }).click()
  await expect(panel.getByTestId('stream-watch')).toHaveCount(1)
  expect(engine.stopped).toEqual(['lsl:abc'])
})

test('a question may be long and starts no second line of data', async ({ page }) => {
  const stamp = Date.now()
  const form = await api(page, 'POST', '/api/metadata/groups/', { name: `Lang ${stamp}`, definitions: [] })
  await page.goto(`/metadata/groups/${form.id}`)
  await menuChoice(page.getByTestId('question-new'), 'type-STRING')
  const text = `Wie haben Sie sich ${stamp} gefühlt, `.repeat(8).trim()
  await page.locator('#question-name').fill(`${text.slice(0, 200)}\n${text.slice(200)}`)
  await page.getByTestId('question-save').click()
  await expect(page.getByTestId('form-preview')).toContainText(text.slice(0, 150))
  const stored = (await api(page, 'GET', `/api/metadata/groups/${form.id}/`)).full_definitions[0].name
  expect(stored).not.toContain('\n')
  expect(stored.length).toBeGreaterThan(200)
})
