import { expect, test } from '@playwright/test'
import { api, checkPage, demoIds, QUIET_TUTORIAL } from './helpers.mjs'

let demo = { event: null, session: null, subject: null, pageGroup: null }

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
  demo = await demoIds(page)
  test.skip(!demo.event, 'Die Demostudie fehlt (manage.py demo_data ist beim Start fehlgeschlagen - siehe Server-Ausgabe).')
})

test('history lists the sessions of the demo study', async ({ page }) => {
  const result = await checkPage(page, '/sessions/list')
  expect(result.problems).toEqual([])
  const table = page.locator('.table-container')
  await expect(table).toContainText('Abgeschlossen')
  await expect(table).toContainText('P-001')
})

test('the report of a demo session shows its answers', async ({ page }) => {
  expect(demo.session, 'Die Demostudie hat keine Sitzung').toBeTruthy()
  const result = await checkPage(page, `/sessions/reports/single?sessionId=${demo.session}`)
  expect(result.problems).toEqual([])
  await expect(page.locator('.report-content')).toBeVisible()
})

test('the combined and the phase report show the demo sessions', async ({ page }) => {
  expect(demo.subject && demo.pageGroup, 'Die Demositzung hat keinen Probanden / keinen Termin').toBeTruthy()
  let result = await checkPage(page, `/sessions/reports/combined?eventId=${demo.event}&subjectId=${demo.subject}`)
  expect(result.problems).toEqual([])
  await expect(page.locator('.report-content')).toBeVisible()
  await expect(page.locator('[data-test="report-unavailable"]')).toHaveCount(0)
  result = await checkPage(page, `/sessions/reports/page-groups?eventId=${demo.event}&pageGroupId=${demo.pageGroup}`)
  expect(result.problems).toEqual([])
  await expect(page.locator('.report-content')).toBeVisible()
})

test('a printed report is complete, on white paper and without the menu, even with the help open', async ({ page }) => {
  const sheet = { width: 718, height: 1047 }
  await page.emulateMedia({ colorScheme: 'dark' })
  await page.route('**/api/sessions/*/report/', async (route) => {
    const answer = await route.fetch()
    const report = await answer.json()
    const recorded = { recording_type: 'LSL', name: 'sub-P001_ses-S001_task-Default_run-001_eeg.xdf', url: '/media/e.xdf' }
    await route.fulfill({ response: answer, json: { ...report, uploaded_files: [...report.uploaded_files, recorded] } })
  })
  await page.goto(`/sessions/reports/page-groups?eventId=${demo.event}&pageGroupId=${demo.pageGroup}`)
  await expect(page.locator('.report-content')).toBeVisible()
  await page.keyboard.press('F1')
  await expect(page.locator('.help-drawer')).toBeVisible()
  const paper = await page.pdf({ format: 'A4', margin: { top: '10mm', right: '10mm', bottom: '10mm', left: '10mm' } })
  const sheets = paper.toString('latin1').match(/\/Type\s*\/Page\b(?!s)/g).length

  await page.setViewportSize(sheet)
  await page.emulateMedia({ media: 'print', colorScheme: 'dark' })
  const report = await page.evaluate(() => document.querySelector('#main-content').scrollHeight)
  expect(report).toBeGreaterThan(sheet.height)
  expect(await page.evaluate(() => document.documentElement.scrollWidth), 'nothing is wider than the sheet').toBeLessThanOrEqual(sheet.width)
  expect(sheets * sheet.height).toBeGreaterThanOrEqual(report)
  expect((sheets - 1) * sheet.height, 'no empty sheet at the end').toBeLessThan(report)
  await expect(page.locator('.sidebar')).toBeHidden()
  await expect(page.locator('.help-drawer')).toBeHidden()
  await expect(page.locator('h1')).toHaveCSS('color', 'rgb(15, 23, 42)')

  await page.goto(`/sessions/analysis?event=${demo.event}`)
  await expect(page.locator('.progress-table').first().locator('..')).toHaveCSS('max-height', 'none')
})

test('a report opened without its selection explains what is missing', async ({ page }) => {
  for (const url of ['/sessions/reports/single', '/sessions/reports/combined?eventId=undefined',
    '/sessions/reports/page-groups']) {
    const result = await checkPage(page, url)
    expect(result.problems, url).toEqual([])
    const hint = page.locator('[data-test="report-unavailable"]')
    await expect(hint, url).toBeVisible()
    await hint.getByRole('link').click()
    await expect(page).toHaveURL(/\/sessions\/list/)
  }
})

test('the export has the documented columns and pseudonyms only', async ({ page }) => {
  const wide = await page.request.get(`/api/export/sessions/?layout=wide&event=${demo.event}`)
  expect(wide.status()).toBe(200)
  const text = (await wide.text()).replace(/^\uFEFF/, '')
  const header = text.split(/\r?\n/)[0].split(';')
  expect(header.slice(0, 6)).toEqual(['session_id', 'study', 'group', 'phase_order', 'page_group', 'subject'])
  expect(text).toContain('P-001')
  expect(text, 'Namen der Probanden gehören nicht in den Export').not.toContain('Becker')
  const long = await page.request.get(`/api/export/sessions/?layout=long&event=${demo.event}`)
  const longHeader = (await long.text()).replace(/^\uFEFF/, '').split(/\r?\n/)[0].split(';')
  expect(longHeader).toEqual(['session_id', 'study', 'group', 'phase_order', 'page_group', 'subject', 'start',
    'form', 'component', 'question', 'data_type', 'value', 'source'])
  const result = await checkPage(page, '/sessions/export')
  expect(result.problems).toEqual([])
})

test('the export of the list takes the sessions shown and lets go of them again', async ({ page }) => {
  await page.goto('/sessions/list')
  const shown = page.getByTestId('sessions-view-complete')
  await expect(shown.locator('.count')).toHaveText(/[1-9]/)
  await page.locator('#sessions-search').fill('P-00')
  await shown.click()
  const number = Number(await shown.locator('.count').textContent())
  const button = page.getByTestId('history-export')
  await expect(button).toHaveText('Gefilterte exportieren')
  await button.click()
  await expect(page).toHaveURL(/\/sessions\/export/)
  const listed = page.getByTestId('export-listed')
  await expect(listed).toContainText(`${number} Sitzung`)
  await expect(page.locator('.export-layout')).toContainText(new RegExp(`${number}\\s*Sitzung`))
  await listed.getByRole('button', { name: 'Aufheben' }).click()
  await expect(listed).toHaveCount(0)
})

test('checking a file saves nothing, says so and shows the result', async ({ page }) => {
  await page.goto('/sessions/import')
  await page.locator('#import-file').setInputFiles({ name: 'liste.csv', mimeType: 'text/csv', buffer: Buffer.from('identifier;gender\nNEU-901;F\n') })
  await page.getByRole('button', { name: 'Prüfen', exact: true }).click()
  await expect(page.getByRole('heading', { name: /noch nichts gespeichert/ })).toBeInViewport()
  await expect(page.getByText('Gespeichert', { exact: true })).toHaveCount(0)
  const people = await api(page, 'GET', '/api/subjects/')
  expect(people.filter(person => person.identifier === 'NEU-901')).toEqual([])
})

test('the evaluation opens with the demo study', async ({ page }) => {
  const result = await checkPage(page, `/sessions/analysis?event=${demo.event}`)
  expect(result.problems).toEqual([])
  await expect(page.locator('#main-content')).toContainText('Emotionsstudie 2026')
  const analysis = await api(page, 'GET', `/api/analysis/study/?event=${demo.event}`)
  await expect(page.locator('.progress-table tbody tr')).toHaveCount(analysis.progress.groups.flatMap(group => group.subjects).length)

  await page.getByRole('tab', { name: 'Fragebögen' }).click()
  await expect(page.locator('.question-card')).toHaveCount(analysis.questions.questions.length)
  const file = page.waitForEvent('download')
  await page.getByRole('button', { name: 'CSV' }).click()
  expect((await file).suggestedFilename()).toMatch(/\.csv$/)
  await page.getByLabel('Suchen').fill(analysis.questions.questions[0].question)
  await expect(page.locator('.question-card').first()).toContainText(analysis.questions.questions[0].question)

  await page.getByRole('tab', { name: 'Biosignale' }).click()
  const { available } = await api(page, 'GET', `/api/analysis/biosignals/?event=${demo.event}`)
  await expect(page.locator('#bio-type option')).toHaveCount(available.length + 1)
})
