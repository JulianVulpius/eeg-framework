import { test, expect } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { api, demoIds } from '../../e2e/helpers.mjs'

const target = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..', 'docs', 'images')

const scrollTo = selector => async page => {
  await page.locator(selector).first().evaluate(element => element.scrollIntoView({ block: 'start' }))
  await page.mouse.wheel(0, -90)
}

const CHANNELS = ['Fz', 'C3', 'Cz', 'C4', 'Pz', 'PO7', 'Oz', 'PO8']

async function signals (page) {
  const answer = (json) => (route) => route.fulfill({ headers: { 'access-control-allow-origin': '*' }, json })
  await page.route(/:8001\/lsl\/status/, answer({
    available: true, control: true, versions: {}, active_mode: 'local', mode: 'local', restart_needed: false, markers: { active: true, name: 'EEGFramework-Markers', pushed: 0 },
    labrecorder: { reachable: true, host: '127.0.0.1', port: 22345 }, recording: { recording: false }, hostname: '', lan_addresses: [], recording_dir: '', settings: null
  }))
  await page.route(/:8001\/lsl\/streams/, answer({ streams: [] }))
  await page.route(/:8001\/sources$/, answer({ sources: [], load_errors: {} }))
  await page.routeWebSocket(/:8001\/ws$/, (socket) => {
    socket.onMessage((raw) => {
      const data = JSON.parse(raw)
      if (data.type === 'trigger') socket.send(JSON.stringify({ type: 'ack', id: data.id, ok: true, error: null, engine_wall_ns: '1', udp: 'sent', lsl_time: null }))
    })
    const udp = { enabled: true, host: '127.0.0.1', port: 1000, target: '127.0.0.1:1000', error: null }
    socket.send(JSON.stringify({ type: 'hello', udp_target: udp.target, udp, lsl_markers: true }))
  })
  await page.routeWebSocket(/:8001\/ws\/heartrate/, (socket) => {
    let k = 0
    const timer = setInterval(() => {
      k++
      try { socket.send(JSON.stringify({ bpm: Math.round(74 + 6 * Math.sin(k / 11) + 3 * Math.sin(k / 3.7)) })) } catch { clearInterval(timer) }
    }, 500)
  })
  await page.routeWebSocket(/:8001\/ws\/live/, (socket) => {
    socket.send(JSON.stringify({ type: 'data', streams: {}, meta: [{ key: 'unicorn', name: 'Unicorn', channels: CHANNELS, unit: 'microvolts', nominal_srate: 250, reduced: true, kind: 'unicorn', modality: 'EEG', quality: true }] }))
    let t = 0
    const timer = setInterval(() => {
      const chunk = { t: [], min: [], max: [] }
      for (let i = 0; i < 5; i++) {
        t += 0.02
        const values = CHANNELS.map((_, c) => 12 * Math.sin(t * (9 + c)) + 8 * Math.sin(t * 2.3 + c) + 6 * Math.sin(t * 41 + c * 3))
        chunk.t.push(t); chunk.min.push(values.map(v => v - 4)); chunk.max.push(values.map(v => v + 4))
      }
      try { socket.send(JSON.stringify({ type: 'data', streams: { unicorn: chunk } })) } catch { clearInterval(timer) }
    }, 100)
  })
}

const PICTURES = [
  ['start-page', () => '/'],
  ['study', ids => `/events/${ids.event}?tab=design`],
  ['appointment-design', ids => `/events/page-groups/${ids.pageGroup}`, async page => { await page.locator('.flow-page').nth(1).locator('.flow-page-name').click() }],
  ['questionnaire-editor', ids => `/metadata/groups/${ids.form}`],
  ['add-subjects', ids => `/events/${ids.event}?tab=subjects`, async page => {
    await page.getByTestId('subjects-add').click()
    await page.getByTestId('add-subjects').getByRole('tab').nth(1).click()
    await page.locator('#series-count').fill('20')
    await page.getByTestId('add-subjects-random').check()
  }],
  ['start-session', () => '/sessions/list'],
  ['presentation', ids => `/sessions/control?sessionId=${ids.session}`, async page => {
    await page.evaluate(() => { localStorage.setItem('eeg.desk.presentation', '["record","signals"]') })
    await page.reload()
    const list = page.locator('#control-playlist')
    await list.fill('Emotionale Bilder')
    await page.getByRole('option', { name: 'Emotionale Bilder' }).first().click()
    await page.waitForTimeout(6000)
    await page.locator('.control-buttons .btn-primary').click()
    await page.waitForTimeout(3600)
    await page.evaluate(() => document.documentElement.removeAttribute('data-motion'))
    await page.waitForTimeout(400)
  }, 'allow'],
  ['live-heart-rate', ids => `/sessions/devices?sessionId=${ids.session}`, async page => { await page.waitForTimeout(28_000) }],
  ['questionnaire-at-home', ids => `/sessions/take-home?event=${ids.event}`],
  ['export', ids => `/sessions/export?event=${ids.event}`, async page => { await page.locator('input[name="export-format"]').nth(1).check() }],
  ['import-mapping', ids => `/sessions/import?kind=answers&event=${ids.event}`, async (page, ids, language) => {
    const template = await (await page.request.get(`/api/import/answers/template/?event=${ids.event}`)).text()
    const questions = template.split(/\r?\n/)[0].split(';').slice(5).filter(name => !name.includes('[')).map(name => name.split(' - ').pop().replace(/"/g, ''))
    const [time, code, ...rest] = language === 'de' ? ['Zeitstempel', 'Ihr Code', ...questions.slice(0, 2)] : ['Timestamp', 'Your code', ...questions.slice(0, 2)]
    const text = `${[time, code, ...rest].join(';')}\n24.12.2026 10:02;P-001;7;ja\n24.12.2026 11:15;P-002;6;nein\n`
    await page.locator('#import-file').setInputFiles({ name: language === 'de' ? 'umfrage.csv' : 'survey.csv', mimeType: 'text/csv', buffer: Buffer.from(text) })
    await page.locator('.file-line .btn-primary').click()
    await page.getByTestId('column-mapping').waitFor()
    await page.waitForTimeout(700)
  }],
  ['report', ids => `/sessions/reports/single?sessionId=${ids.session}&eventId=${ids.event}&subjectId=${ids.subject}`],
  ['analysis', ids => `/sessions/analysis?event=${ids.event}`],
  ['analysis-builder', ids => `/sessions/analysis/builder/${ids.recipe}`, scrollTo('[data-testid="builder-step-2"]')],
  ['roles', () => '/admin/roles', async page => { await page.locator('.role-list button, .role-list [role="button"]').nth(3).click() }],
  ['recording-addon', ids => `/sessions/analysis/builder/${ids.recording}`, async page => {
    await page.getByTestId('recording-run').click()
    await expect(page.getByTestId('addon-pictures')).toBeVisible()
    await page.getByTestId('recording-addon').evaluate(element => element.scrollIntoView({ block: 'start' }))
    await page.mouse.wheel(0, -90)
    await page.waitForTimeout(600)
  }]
]

const only = (process.env.EEG_PICTURES || '').split(',').filter(Boolean)

for (const language of ['de', 'en']) {
  test(`pictures of the app with the demo study (${language})`, async ({ page }) => {
    test.setTimeout(300_000)
    await signals(page)
    await page.goto('/')
    const ids = await demoIds(page)
    expect(ids.event, 'the demo study exists (manage.py demo_data)').toBeTruthy()
    await api(page, 'PATCH', '/api/auth/me/', { language })
    await page.addInitScript(() => { try { sessionStorage.setItem('eeg-backup-reminder-later', '1') } catch {} })
    await page.goto('/sessions/analysis/builder')
    await page.getByTestId('builder-new').click()
    await page.locator('[data-template="practice_join"]').click()
    await page.getByTestId('builder-name').fill(language === 'de' ? 'Fragebogen und Messung' : 'Questionnaire and measurement')
    await page.getByTestId('builder-create').click()
    await expect(page).toHaveURL(/\/sessions\/analysis\/builder\/\d+$/)
    ids.recipe = Number(page.url().split('/').pop())
    const forms = await api(page, 'GET', '/api/metadata/groups/')
    ids.form = [...forms].sort((a, b) => (b.assigned_definitions || []).length - (a.assigned_definitions || []).length)[0].id
    await page.goto('/sessions/analysis/builder')
    const [added] = await Promise.all([page.waitForResponse(response => response.request().method() === 'POST' && response.url().endsWith('/api/analysis/addons/')),
      page.locator('[data-example="recording_response"]').click()])
    const addon = await added.json()
    ids.recording = (await api(page, 'POST', '/api/analysis/recipes/', {
      name: language === 'de' ? 'Reaktion auf den Zielreiz' : 'Response to the target',
      steps: [{ id: 'recording', type: 'source', kind: 'recording', addon: String(addon.id), sample: true, settings: {} }]
    })).id
    await api(page, 'PATCH', '/api/auth/me/preferences/', { animations: 'off' }).catch(() => null)
    const folder = path.join(target, language)
    fs.mkdirSync(folder, { recursive: true })
    try {
      for (const [name, route, prepare, animations = 'disabled'] of PICTURES.filter(([name]) => !only.length || only.includes(name))) {
        await page.goto(route(ids))
        await expect(page.locator('html')).toHaveAttribute('lang', language)
        await page.waitForLoadState('networkidle')
        await page.locator('main h1, main h2, .page-title').first().waitFor({ timeout: 15_000 })
        await page.evaluate(() => document.fonts.ready)
        if (prepare) await prepare(page, ids, language)
        await page.addStyleTag({ content: '.toast-container, .toast { display: none !important } * { caret-color: transparent !important }' })
        await page.waitForTimeout(400)
        await page.screenshot({ path: path.join(folder, `${name}.png`), animations })
        if (name === 'presentation') { await page.locator('.complete-message').waitFor({ timeout: 60_000 }); await page.waitForTimeout(4000) }
      }
    } finally {
      for (const id of [ids.recipe, ids.recording]) await api(page, 'DELETE', `/api/analysis/recipes/${id}/`).catch(() => null)
      await api(page, 'DELETE', `/api/analysis/addons/${addon.id}/`).catch(() => null)
      await api(page, 'PATCH', '/api/auth/me/', { language: 'de' })
    }
  })
}
