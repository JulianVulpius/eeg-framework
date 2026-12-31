import fs from 'node:fs'
import { pathToFileURL } from 'node:url'
import { expect, test } from '@playwright/test'
import { api, DEMO, QUIET_TUTORIAL } from './helpers.mjs'

const QUESTIONS = ['Schlaf letzte Nacht (Stunden)', 'Heute schon Koffein getrunken?', 'Aktuelle Stimmung (1 bis 10)', 'Bemerkungen']

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

async function demoStudy (page) {
  const answer = await api(page, 'GET', '/api/events/')
  const demo = (Array.isArray(answer) ? answer : answer.results).find(study => study.name === DEMO)
  expect(demo, `The demo study "${DEMO}" is missing (manage.py demo_data)`).toBeTruthy()
  return demo
}

async function openPage (page, identifier) {
  await page.goto('/sessions/take-home')
  await expect(page.getByRole('heading', { name: 'Fragebogen für zu Hause', level: 1 })).toBeVisible()
  await page.locator('#take-home-study').selectOption({ label: DEMO })
  const row = page.locator('[data-test="subjects"] tbody tr').filter({ hasText: identifier })
  await expect(row).toBeVisible()
  return row
}

async function chooseOnly (page, identifier) {
  const head = page.locator('[data-test="subjects"] thead input[type="checkbox"]')
  await head.check()
  await head.uncheck()
  await page.getByLabel(`${identifier} auswählen`).check()
  await expect(page.locator('[data-test="make-files"]')).toHaveText(/Datei erstellen$/)
}

test('a questionnaire goes home as a file and comes back as answers of the session', async ({ page, context }, testInfo) => {
  test.setTimeout(120_000)
  const row = await openPage(page, 'P-006')
  await expect(page.locator('#take-home-appointment option')).toHaveCount(2)
  await expect(page.locator('[data-test="content"]')).toContainText('Seiten: 2, Fragen: 4.')
  await expect(page.locator('[data-test="content"]')).toContainText('Nicht in die Datei kommen Seiten, die nur für die Versuchsleitung sind (1).')
  await expect(row).toContainText('noch keine Datei')

  await chooseOnly(page, 'P-006')
  await page.locator('#take-home-reply').fill('studie@uni.example')
  await page.locator('#take-home-note').fill('Bitte bis Freitag ausfüllen.')
  const [made] = await Promise.all([page.waitForEvent('download'), page.locator('[data-test="make-files"]').click()])
  expect(made.suggestedFilename()).toBe('Fragebogen_P-006_Termin1.html')
  const questionnaire = testInfo.outputPath(made.suggestedFilename())
  await made.saveAs(questionnaire)
  await expect(page.locator('[data-test="made"]')).toContainText('„Fragebogen_P-006_Termin1.html“ liegt jetzt im Downloadordner.')
  await expect(row).toContainText('Datei erstellt, Antwort fehlt')
  const carried = fs.readFileSync(questionnaire, 'utf8').match(/<script id="data" type="application\/json">([\s\S]*?)<\/script>/)[1]
  expect(carried).toContain('"identifier":"P-006"')
  for (const hidden of ['Lea', 'Schulz', 'Gruppe B', 'Termin Neutral', 'Für das Studienteam']) {
    expect(carried, `"${hidden}" is in the file for the subject`).not.toContain(hidden)
  }

  const home = await context.newPage()
  const problems = []
  const requests = []
  home.on('pageerror', error => problems.push(error.message))
  home.on('console', message => { if (message.type() === 'error') problems.push(message.text()) })
  home.on('request', request => { if (!/^(file|blob|data):/.test(request.url())) requests.push(request.url()) })
  await home.addInitScript(() => {
    const read = Storage.prototype.getItem
    const write = Storage.prototype.setItem
    const note = () => { window.firstStorageUse ??= performance.now() }
    window.openedAt = performance.now()
    Storage.prototype.getItem = function (key) { note(); return read.call(this, key) }
    Storage.prototype.setItem = function (key, value) { note(); return write.call(this, key, value) }
  })
  await home.goto(pathToFileURL(questionnaire).href)
  await expect(home.locator('#study')).toHaveText(DEMO)
  expect(await home.evaluate(() => window.firstStorageUse - window.openedAt),
    'right after opening the browser sometimes hands out an empty storage for files').toBeGreaterThan(50)
  await expect(home.locator('#meta')).toHaveText('Kennung P-006 · Termin 1')
  await expect(home.locator('.note-box')).toContainText('Bitte bis Freitag ausfüllen.')
  await home.locator('#start').click()
  await expect(home.locator('h1')).toHaveText('Seite 1 von 2')
  await expect(home.locator('.text')).toContainText('Willkommen zur Emotionsstudie')
  await home.locator('#next').click()
  await expect(home.locator('h1')).toHaveText('Seite 2 von 2')
  for (const question of QUESTIONS) await expect(home.getByText(question, { exact: false }).first()).toBeVisible()

  await home.locator('#next').click()
  await expect(home.locator('#page-problem')).toHaveText('3 Antworten fehlen noch oder passen nicht.')
  await home.getByLabel(QUESTIONS[0]).fill('7,5')
  await home.getByRole('radiogroup', { name: QUESTIONS[1] }).getByRole('radio', { name: 'Ja' }).check()
  await home.getByLabel(QUESTIONS[2]).fill('viele')
  await home.locator('#next').click()
  await expect(home.locator('#page-problem')).toHaveText('Eine Antwort fehlt noch oder passt nicht.')
  await expect(home.locator('.q-error:visible').first()).toHaveText('Bitte eine Zahl eingeben.')
  await home.getByLabel(QUESTIONS[2]).fill('8')

  await home.reload()
  await expect(home.locator('#restored')).toHaveText('Ihre bisherigen Eingaben sind wieder da.')
  await home.locator('#start').click()
  await expect(home.locator('h1')).toHaveText('Seite 2 von 2')
  await expect(home.getByLabel(QUESTIONS[0])).toHaveValue('7,5')
  await expect(home.getByRole('radiogroup', { name: QUESTIONS[1] }).getByRole('radio', { name: 'Ja' })).toBeChecked()
  await home.getByLabel(QUESTIONS[3]).fill('Alles gut – „Grüße“')
  await home.locator('#next').click()
  await expect(home.locator('h1')).toHaveText('Fast geschafft')
  await expect(home.locator('#reply-to')).toHaveText('studie@uni.example')
  const [saved] = await Promise.all([home.waitForEvent('download'), home.locator('#save').click()])
  expect(saved.suggestedFilename()).toBe('Antwort_P-006_Termin1.json')
  const answerFile = testInfo.outputPath(saved.suggestedFilename())
  await saved.saveAs(answerFile)
  await expect(home.locator('#saved')).toHaveText('Gespeichert: Antwort_P-006_Termin1.json')
  expect(problems, 'errors in the questionnaire').toEqual([])
  expect(requests, 'the questionnaire loaded something from the network').toEqual([])
  await home.close()

  await page.locator('#take-home-files').setInputFiles([answerFile, questionnaire])
  await page.locator('[data-test="check"]').click()
  const result = page.locator('[data-test="result"]')
  await expect(result.locator('.result-title')).toHaveText('Ergebnis der Prüfung, noch ist nichts gespeichert')
  const answers = result.locator('li.answer')
  await expect(answers).toHaveCount(2)
  await expect(page.locator('[data-test="total"]')).toHaveText('2 Dateien: 1 in Ordnung, 1 mit Problem')
  await expect(answers.nth(0)).toContainText('Das ist der Fragebogen selbst, nicht die Antwortdatei.')
  await expect(answers.nth(1)).toContainText(`P-006 · Termin 1 · ${DEMO}`)
  await expect(answers.nth(1)).toContainText('4 Antworten werden gespeichert.')
  await answers.nth(1).locator('summary').click()
  const lines = answers.nth(1).locator('tbody tr')
  await expect(lines).toHaveCount(4)
  await expect(lines.nth(0)).toContainText('7,5')
  await expect(lines.nth(1)).toContainText('Ja')
  await expect(lines.nth(3)).toContainText('Alles gut – „Grüße“')
  await page.locator('[data-test="save"]').click()
  await expect(result.locator('.result-title')).toHaveText('Gespeichert')
  await expect(answers.nth(1)).toContainText('4 Antworten gespeichert.')
  await expect(row).toContainText('Antwort eingelesen')

  await answers.nth(1).getByRole('link', { name: 'Zum Bericht' }).click()
  await expect(page).toHaveURL(/\/sessions\/reports\/single\?sessionId=\d+/)
  await expect(page.getByText('Alles gut – „Grüße“').first()).toBeVisible()
  await expect(page.getByText('zu Hause ausgefüllt am').first()).toBeVisible()
})

test('an answer code from a mail is read, and an answer that is already there stays', async ({ page }, testInfo) => {
  const demo = await demoStudy(page)
  const overview = await api(page, 'GET', `/api/take-home/overview/?event=${demo.id}`)
  const target = overview.rows.find(entry => entry.identifier === 'P-005' && entry.order === 1)
  expect(target, 'P-005 is missing in the demo study').toBeTruthy()
  const token = (await page.context().cookies()).find(cookie => cookie.name === 'csrftoken')?.value || ''
  const made = await page.request.post('/api/take-home/files/', {
    data: { items: [{ subject: target.subject, phase: target.phase }] }, headers: { 'X-CSRFToken': token }
  })
  expect(made.ok(), await made.text()).toBeTruthy()
  const data = JSON.parse((await made.text()).match(/<script id="data" type="application\/json">([\s\S]*?)<\/script>/)[1])
  const form = data.pages.flatMap(entry => entry.components).find(component => component.type === 'form')
  const id = (name) => form.questions.find(question => question.name === name).id
  const answer = (mood) => ({
    format: 'eeg-framework-antwort', version: 1, session: data.session, key: data.key, identifier: data.identifier,
    study: data.study, appointment: data.appointment, filled_at: new Date().toISOString(), language: 'de',
    answers: { [form.id]: { [id(QUESTIONS[0])]: '6.5', [id(QUESTIONS[1])]: 'false', [id(QUESTIONS[2])]: mood, [id(QUESTIONS[3])]: 'per Code' } }
  })
  const pack = (object) => Buffer.from(JSON.stringify(object), 'utf8').toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
  const code = pack(answer('4')).match(/.{1,64}/g)
  const mail = ['Hallo,', 'hier mein Antwortcode:', '> EEG-ANTWORT:', ...code.map(line => `> ${line}`), '> :ENDE', 'Viele Grüße'].join('\n')

  const row = await openPage(page, 'P-005')
  await expect(row).toContainText('Datei erstellt, Antwort fehlt')
  await page.getByRole('button', { name: 'Antwortcode aus einer E-Mail einfügen' }).click()
  await page.locator('#take-home-code').fill(mail)
  await page.locator('[data-test="check"]').click()
  const answers = page.locator('[data-test="result"] li.answer')
  await expect(answers).toHaveCount(1)
  await expect(answers.first()).toContainText('Antwortcode 1')
  await expect(answers.first()).toContainText('4 Antworten werden gespeichert.')
  await page.locator('[data-test="save"]').click()
  await expect(answers.first()).toContainText('4 Antworten gespeichert.')
  await expect(row).toContainText('Antwort eingelesen')

  const changed = testInfo.outputPath('Antwort_P-005_geaendert.json')
  fs.writeFileSync(changed, JSON.stringify(answer('9')))
  await page.getByRole('button', { name: 'Weitere Antworten einlesen' }).click()
  await page.locator('#take-home-files').setInputFiles([changed])
  await page.locator('[data-test="check"]').click()
  await expect(answers.first()).toContainText('1 Antwort steht schon anders in der Sitzung und bleibt, wie sie ist.')
  await expect(page.locator('[data-test="save"]')).toHaveCount(0)
  await page.locator('[data-test="overwrite"]').check()
  await expect(answers.first()).toContainText('1 Antwort wird gespeichert.')
  await answers.first().locator('summary').click()
  await expect(answers.first().locator('tbody tr').filter({ hasText: QUESTIONS[2] })).toContainText('ersetzt die Antwort in der Sitzung')
  await page.locator('[data-test="save"]').click()
  await expect(answers.first()).toContainText('1 Antwort gespeichert.')
  const report = await api(page, 'GET', `/api/sessions/${data.session}/saved_metadata/`)
  expect(report[id(QUESTIONS[2])]).toBe('9')

  await api(page, 'POST', `/api/sessions/${data.session}/reset/`, {})
  await page.getByRole('button', { name: 'Weitere Antworten einlesen' }).click()
  await page.locator('#take-home-files').setInputFiles([changed])
  await page.locator('[data-test="check"]').click()
  await expect(answers.first()).toContainText('Die Sitzung wurde zurückgesetzt, nachdem der Fragebogen erstellt wurde.')
})

test('the page is in the menu, has its help chapter and is linked from the launcher', async ({ page }) => {
  await page.goto('/sessions/list')
  await page.getByRole('link', { name: 'Zu Hause ausfüllen lassen' }).click()
  await expect(page).toHaveURL(/\/sessions\/take-home/)
  await expect(page.getByRole('heading', { name: 'Fragebogen für zu Hause', level: 1 })).toBeVisible()
  await expect(page.locator('[data-tour="help-button"] .help-button')).toBeVisible()
  await page.keyboard.press('F1')
  await expect(page.getByTestId('help-drawer-chapter')).toHaveValue('5a-fragebogen-fur-zu-hause')
  await expect(page.getByTestId('help-drawer').getByRole('heading', { name: '5a. Fragebogen für zu Hause' })).toBeVisible()
  await expect(page).toHaveURL(/\/sessions\/take-home/)
})
