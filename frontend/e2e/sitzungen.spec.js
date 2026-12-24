import { expect, test } from '@playwright/test'
import { api, checkPage, chooseOption, QUIET_TUTORIAL, rowAction } from './helpers.mjs'

const DEMO = 'Emotionsstudie 2026'
const row = (page, part, person) => page.getByTestId(`sessions-${part}`).locator('tr').filter({ hasText: person })
const rows = (part) => part.locator('tr:not(.section-row):not(.more-row)')

let demo = null

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
  demo = (await api(page, 'GET', '/api/events/')).find(study => study.name === DEMO)
  expect(demo, `Die Demostudie "${DEMO}" fehlt (manage.py demo_data)`).toBeTruthy()
})

test('a session goes from "up next" to "in progress", is interrupted and continued where it stopped', async ({ page }) => {
  for (const session of (await api(page, 'GET', '/api/sessions/')).filter(entry => entry.subject_identifier === 'P-005')) await api(page, 'DELETE', `/api/sessions/${session.id}/?confirm=P-005`)
  await page.goto(`/sessions/launcher?study=${demo.id}`)
  await expect(page, 'die alte Adresse führt auf die neue Seite').toHaveURL(new RegExp(`/sessions/list\\?study=${demo.id}$`))
  await row(page, 'planned', 'P-005').getByTestId('session-start').click()
  await expect(page).toHaveURL(/\/sessions\/runner/)
  await expect(page.locator('.sidebar, .top-bar')).toHaveCount(0)
  await expect(page.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '33')
  await expect(page.getByRole('main')).not.toContainText('P-005')
  await page.getByTestId('runner-menu').click()
  await expect(page.getByRole('menu')).toContainText('P-005 · Gruppe A')
  await expect(page.getByRole('menuitem', { name: 'Stimuluspräsentation' })).toBeVisible()
  await page.keyboard.press('Escape')
  await page.getByRole('button', { name: 'Weiter' }).click()

  const coffee = page.getByRole('radiogroup', { name: /Koffein/ })
  await expect(coffee.getByRole('radio', { name: 'Nein' }), 'nichts ist vorausgewählt').not.toBeChecked()
  await page.getByRole('button', { name: 'Weiter' }).click()
  await expect(page.getByRole('main'), 'ohne Antwort geht es nicht weiter').toContainText('Bitte ausfüllen, das ist ein Pflichtfeld.')
  await page.getByLabel(/Schlaf letzte Nacht/).fill('7')
  await coffee.getByText('Nein', { exact: true }).click()
  await page.getByLabel(/Aktuelle Stimmung/).fill('6')
  await page.getByLabel(/Bemerkungen/).fill('keine')
  await page.getByRole('button', { name: 'Weiter' }).click()
  await expect(page.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '100')
  await page.getByTestId('runner-menu').click()
  await page.getByTestId('runner-pause').click()

  await expect(page).toHaveURL(/\/sessions\/list$/)
  await expect(row(page, 'planned', 'P-005')).toHaveCount(0)
  const open = row(page, 'open', 'P-005')
  await expect(open).toContainText('angefangen')
  await open.getByTestId('session-continue').click()
  await expect(page.getByRole('progressbar'), 'weiter auf der Seite, auf der unterbrochen wurde').toHaveAttribute('aria-valuenow', '100')
})

test('the list: parts, search, filter and the study of the start card belong together', async ({ page }) => {
  const result = await checkPage(page, `/sessions/list?study=${demo.id}`)
  expect(result.problems).toEqual([])
  await page.getByTestId('sessions-view-complete').click()
  await expect(page.getByTestId('sessions-planned')).toHaveCount(0)
  const complete = page.getByTestId('sessions-complete')
  const all = await rows(complete).count()
  expect(all).toBeGreaterThan(1)
  await page.getByRole('searchbox', { name: /Proband, Termin oder Notiz/ }).fill('P-001')
  await expect(rows(complete)).toHaveCount(1)
  await page.getByRole('searchbox', { name: /Proband, Termin oder Notiz/ }).fill('')
  await page.getByTestId('history-more').click()
  await page.locator('#hist-from').fill('1.1.2050')
  await expect(page.locator('.session-list')).toContainText('Keine Sitzung passt')
  await page.getByTestId('sessions-reset').click()
  await expect(rows(complete)).toHaveCount(all)
  await expect(page.locator('#hist-from')).toHaveValue('')

  await rowAction(rows(complete).first(), 'reopen')
  await expect(page, 'eine fertige Sitzung lässt sich zum Berichtigen öffnen').toHaveURL(/\/sessions\/runner/)
})

test('start card: the next appointment is filled in, the link leads to the questionnaire for at home', async ({ page }) => {
  await page.goto(`/sessions/list?study=${demo.id}`)
  await expect(page.locator('#start-study')).toHaveValue(DEMO)
  await expect(page.locator('[data-tour="launcher-start"]')).toBeDisabled()
  await chooseOption(page.locator('[data-tour="launcher-subject"]'), 'P-001')
  await expect(page.locator('#start-appointment')).toHaveValue(/^2\. /)
  await expect(page.locator('[data-tour="launcher-start"]')).toBeEnabled()
  await page.getByText('An diesem Computer, gesperrt').click()
  await expect(page.locator('.mode-hint')).toContainText('Vollbild')
})

test('dates: typed, picked by hand or wrong', async ({ page }) => {
  await page.goto('/masterdata/subjects')
  await page.locator('[data-tour="crud-add"]').click()
  const dialog = page.getByRole('dialog')
  const field = dialog.getByPlaceholder('TT.MM.JJJJ')
  await field.fill('31.02.1990')
  await field.press('Tab')
  await expect(dialog).toContainText('Bitte in der Form TT.MM.JJJJ eingeben.')
  await expect(field).toHaveValue('31.02.1990')
  await field.fill('3.2.90')
  await field.press('Tab')
  await expect(field).toHaveValue('03.02.1990')
  await expect(dialog).not.toContainText('Bitte in der Form')
  await dialog.locator('input[type="date"]').evaluate((input) => { input.value = '1991-05-06'; input.dispatchEvent(new Event('input', { bubbles: true })) })
  await expect(field).toHaveValue('06.05.1991')
})

test('small screens: nothing sticks out, the buttons of long dialogs stay in reach', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 800 })
  const wide = () => page.evaluate(() => { const main = document.querySelector('#main-content'); return main.scrollWidth - main.clientWidth })
  for (const url of ['/', '/sessions/list', '/account']) {
    await page.goto(url)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    expect(await wide(), url).toBeLessThanOrEqual(0)
    expect((await page.locator('.top-bar').boundingBox()).height, url).toBeLessThan(64)
    expect((await page.locator('.user-button').boundingBox()).x + (await page.locator('.user-button').boundingBox()).width, url).toBeLessThanOrEqual(390)
  }
  await page.setViewportSize({ width: 1100, height: 600 })
  await page.goto('/stimuli/playlists')
  await page.locator('.actions-cell button').first().click()
  const dialog = page.getByRole('dialog')
  await expect(dialog.getByRole('button', { name: 'Speichern' })).toBeInViewport({ ratio: 1 })
  await expect(dialog.locator('.stimulus-thumb img').first()).toBeVisible()
  await expect(dialog).not.toContainText('CUSTOM')
})
