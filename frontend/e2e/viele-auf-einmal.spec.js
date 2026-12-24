import fs from 'node:fs'
import { expect, test } from '@playwright/test'
import { api, QUIET_TUTORIAL } from './helpers.mjs'

const DEMO = 'Emotionsstudie 2026'

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

const openPage = async (page) => {
  await page.goto('/sessions/take-home')
  await page.locator('#take-home-study').selectOption({ label: DEMO })
  await expect(page.locator('[data-test="subjects"] tbody tr').first()).toBeVisible()
}
const chooseOnly = async (page, ...identifiers) => {
  const head = page.locator('[data-test="subjects"] thead input[type="checkbox"]')
  await head.check()
  await head.uncheck()
  for (const identifier of identifiers) await page.getByLabel(`${identifier} auswählen`).check()
}
const rowOf = (page, identifier) => page.locator('[data-test="subjects"] tbody tr').filter({ hasText: identifier })

const answerOf = (data) => {
  const form = data.pages.flatMap(entry => entry.components).find(component => component.type === 'form')
  const values = { 'Schlaf letzte Nacht (Stunden)': '7', 'Heute schon Koffein getrunken?': 'false', 'Aktuelle Stimmung (1 bis 10)': '6', Bemerkungen: 'per E-Mail' }
  return {
    format: 'eeg-framework-antwort', version: 1, session: data.session, key: data.key, identifier: data.identifier, study: data.study,
    appointment: data.appointment, filled_at: new Date().toISOString(), language: 'de',
    answers: { [form.id]: Object.fromEntries(form.questions.map(question => [question.id, values[question.name]])) }
  }
}
const mailWith = (answer) => [
  'From: probe@example.org', 'To: studie@example.org', 'Subject: Antwort', 'MIME-Version: 1.0', 'Content-Type: multipart/mixed; boundary="teil"', '',
  '--teil', 'Content-Type: text/plain; charset=utf-8', '', 'Hallo, anbei meine Antwort.', '--teil',
  'Content-Type: application/json; name="Antwort.json"', 'Content-Disposition: attachment; filename="Antwort.json"', 'Content-Transfer-Encoding: base64', '',
  Buffer.from(JSON.stringify(answer), 'utf8').toString('base64').replace(/(.{76})/g, '$1\n'), '--teil--', ''
].join('\r\n')

const fresh = async (page, order, ...identifiers) => {
  for (const session of await api(page, 'GET', '/api/sessions/')) {
    if (session.event_name === DEMO && session.phase_order === order && identifiers.includes(session.subject_identifier)) {
      await api(page, 'POST', `/api/sessions/${session.id}/reset/`, {})
    }
  }
}

test('drafts for the mail program, a reminder without new files and an answer straight from a saved e-mail', async ({ page }, testInfo) => {
  await fresh(page, 1, 'P-005', 'P-006')
  await openPage(page)
  await page.locator('#take-home-appointment').selectOption({ index: 0 })
  await chooseOnly(page, 'P-005', 'P-006')
  await expect(page.getByTestId('take-home-mail')).toHaveCount(0)
  await page.getByTestId('drafts').check()
  const box = page.getByTestId('take-home-mail')
  await expect(box.getByTestId('mail-open')).toHaveCount(0)
  await box.getByLabel('Betreff').fill('Ihr Fragebogen')
  const button = page.locator('[data-test="make-files"]')
  await expect(button).toHaveText('2 Dateien und Entwürfe erstellen (ZIP)')
  const [made, request] = await Promise.all([page.waitForEvent('download'), page.waitForRequest('**/api/take-home/files/'), button.click()])
  expect(made.suggestedFilename()).toBe('Frageboegen_Termin1.zip')
  expect(request.postDataJSON().mail.subject).toBe('Ihr Fragebogen')
  const packed = testInfo.outputPath('pack.zip')
  await made.saveAs(packed)
  for (const name of ['E-Mails/E-Mail_P-005_Termin1.eml', 'Fragebogen_P-006_Termin1.html']) expect(fs.readFileSync(packed).includes(name), name).toBe(true)
  await expect(page.locator('[data-test="made"]')).toContainText('Im Ordner „E-Mails“ liegt je Proband ein Entwurf')
  await page.getByTestId('drafts').uncheck()

  await page.getByTestId('remind').click()
  await expect(box.getByTestId('mail-missing')).toContainText('P-006')
  await expect(box.getByLabel('Text', { exact: true })).toHaveValue(/noch keine Antwort/)
  await expect(box.getByTestId('mail-open')).toHaveAttribute('href', /subject=Erinnerung/)
  await page.getByTestId('remind').click()

  await chooseOnly(page, 'P-006')
  const [file] = await Promise.all([page.waitForEvent('download'), button.click()])
  const questionnaire = testInfo.outputPath('bogen.html')
  await file.saveAs(questionnaire)
  const data = JSON.parse(fs.readFileSync(questionnaire, 'utf8').match(/<script id="daten" type="application\/json">([\s\S]*?)<\/script>/)[1])
  const files = [
    { name: 'Antwort.eml', mimeType: 'message/rfc822', buffer: Buffer.from(mailWith(answerOf(data)), 'utf8') },
    { name: 'Antwort.msg', mimeType: 'application/octet-stream', buffer: Buffer.from('d0cf11e0a1b11ae1', 'hex') }
  ]
  const carried = await page.evaluateHandle(given => {
    const transfer = new DataTransfer()
    for (const { name, text } of given) transfer.items.add(new File([Uint8Array.from(atob(text), char => char.charCodeAt(0))], name))
    return transfer
  }, files.map(({ name, buffer }) => ({ name, text: buffer.toString('base64') })))
  await page.locator('[data-test="read"] .file-field').dispatchEvent('drop', { dataTransfer: carried })
  await page.locator('[data-test="check"]').click()
  await expect(page.locator('[data-test="total"]')).toHaveText('2 Dateien: 1 in Ordnung, 1 mit Problem')
  const answers = page.locator('[data-test="result"] li.answer')
  await expect(answers.nth(0)).toContainText('E-Mails im Outlook-Format (.msg) kann die App nicht lesen.')
  await expect(answers.nth(1)).toContainText('P-006 · Termin 1')
  await page.locator('[data-test="save"]').click()
  await expect(rowOf(page, 'P-006')).toContainText('Antwort eingelesen')
})

test('links for many: a table with codes, and the code opens the questionnaire of that subject', async ({ page, browser }) => {
  await openPage(page)
  await expect(page.getByTestId('links')).toHaveCount(0)
  await api(page, 'PATCH', '/api/admin/settings/', { invitation_address: 'http://192.168.1.20:8002' })
  try {
    await openPage(page)
    await page.locator('#take-home-appointment').selectOption({ index: 1 })
    await chooseOnly(page, 'P-005', 'P-006')
    await page.getByTestId('links').click()
    const box = page.getByTestId('take-home-links')
    await box.getByLabel('Gültig für').selectOption('30')
    const [table] = await Promise.all([page.waitForEvent('download'), page.getByTestId('links-make').click()])
    expect(table.suggestedFilename()).toBe('Einladungen_Termin2.csv')
    const lines = fs.readFileSync(await table.path(), 'utf8').trim().split('\r\n').map(line => line.split(';'))
    expect(lines.map(line => line[0].replace('\uFEFF', ''))).toEqual(['Proband', 'P-005', 'P-006'])
    expect(lines[1][1]).toBe(`http://192.168.1.20:8002/join/${lines[1][2]}`)
    await expect(page.getByTestId('links-lab')).toBeVisible()
    await expect(rowOf(page, 'P-005')).toContainText('Link erstellt, Antwort fehlt')
    const [sheets] = await Promise.all([page.waitForEvent('popup'), box.getByRole('button', { name: 'Alle Zettel drucken' }).click()])
    await expect(sheets.locator('section')).toHaveCount(2)
    await expect(sheets.locator('section').nth(1)).toContainText('Kennung P-006')
    await sheets.close()

    const context = await browser.newContext({ storageState: { cookies: [], origins: [] }, locale: 'de-DE' })
    const phone = await context.newPage()
    await phone.goto(`/join/${lines[1][2]}`)
    await expect(phone.getByRole('heading', { name: 'Willkommen' })).toBeVisible()
    await context.close()
  } finally {
    await api(page, 'PATCH', '/api/admin/settings/', { invitation_address: '' })
  }
})

test('recordings of several sessions are assigned by their names and imported at once', async ({ page }) => {
  const sessions = await api(page, 'GET', '/api/sessions/')
  const wanted = sessions.filter(session => session.event_name === DEMO && ['P-001', 'P-002'].includes(session.subject_identifier))
    .filter((session, index, all) => all.findIndex(other => other.subject_identifier === session.subject_identifier) === index)
    .sort((a, b) => a.subject_identifier.localeCompare(b.subject_identifier))
  expect(wanted.length).toBe(2)
  const text = ['Time,EEG 1,EEG 2', ...Array.from({ length: 600 }, (_, index) => `${(index / 250).toFixed(4)},${index % 7},${index % 5}`)].join('\n')
  const file = (name) => ({ name, mimeType: 'text/csv', buffer: Buffer.from(text) })
  await page.goto('/sessions/devices')
  await page.getByTestId('dock-files').click()
  const panel = page.locator('[data-panel="files"]')
  await panel.locator('#incoming-files').setInputFiles([
    ...wanted.map(session => file(`${session.subject_identifier}_${session.page_group_name.replace(/ /g, '_')}.csv`)), file('Probelauf.csv')
  ])
  const rows = panel.getByTestId('incoming-file')
  await expect(rows).toHaveCount(3)
  for (const [index, session] of wanted.entries()) {
    await expect(rows.nth(index).getByRole('combobox')).toHaveValue(new RegExp(`^${session.subject_identifier} · ${session.page_group_name} · `))
  }
  await expect(rows.nth(2).getByRole('button', { name: 'Importieren' })).toBeDisabled()
  await rows.nth(2).getByRole('combobox').click()
  await rows.nth(2).getByRole('option', { name: /^P-001/ }).first().click()
  await expect(panel.getByTestId('foreign-name')).toHaveCount(0)
  await rows.nth(1).getByRole('combobox').click()
  await rows.nth(1).getByRole('option', { name: /^P-001/ }).first().click()
  await expect(rows.nth(1).getByTestId('foreign-name')).toHaveText('Der Dateiname nennt P-002, die Sitzung gehört zu P-001.')
  await rows.nth(1).getByRole('combobox').click()
  await rows.nth(1).getByRole('option', { name: 'Sitzung wählen' }).click()
  await panel.getByTestId('incoming-all').click()
  const results = panel.getByTestId('incoming-results').locator('li')
  await expect(results).toHaveCount(2)
  await expect(results.first()).toContainText('liegt jetzt in der Sitzung P-001')
  await expect(rows).toHaveCount(1)
})
