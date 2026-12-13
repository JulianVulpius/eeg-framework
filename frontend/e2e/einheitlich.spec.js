import { expect, test } from '@playwright/test'
import { api, demoIds, QUIET_TUTORIAL } from './helpers.mjs'

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

const titlePlace = async (page, url) => {
  await page.goto(url)
  const title = page.locator('main h1').first()
  await expect(title).toBeVisible()
  const box = await title.boundingBox()
  return { x: Math.round(box.x), y: Math.round(box.y) }
}

test('the title stands at the same place on every page and the lead looks the same', async ({ page }) => {
  await page.setViewportSize({ width: 1700, height: 900 })
  const first = await titlePlace(page, '/events')
  for (const url of ['/', '/account', '/sessions/heartrate', '/sessions/history', '/admin/settings', '/guides', '/sessions/control', '/masterdata/subjects']) {
    expect(await titlePlace(page, url), url).toEqual(first)
  }
  const styles = []
  for (const url of ['/sessions/control', '/sessions/analysis', '/admin/backups', '/admin/users', '/sessions/import']) {
    await page.goto(url)
    const lead = page.locator('main .page-lead').first()
    await expect(lead).toBeVisible()
    styles.push(await lead.evaluate(el => { const s = getComputedStyle(el); return `${s.fontSize} ${s.color}` }))
  }
  expect(new Set(styles).size).toBe(1)
})

test('dates are written in the language of the app, in lists, reports and the analysis', async ({ page }) => {
  await page.goto('/masterdata/subjects')
  await expect(page.locator('tbody tr').first()).toContainText(/\d{2}\.\d{2}\.\d{4}/)
  await expect(page.locator('tbody')).not.toContainText(/\d{2}-\d{2}-\d{4}/)

  await page.goto('/sessions/history')
  await page.getByTestId('history-expand').click()
  await expect(page.locator('.timestamp-cell').first()).toContainText(/^\s*\d{2}\.\d{2}\.\d{4}, \d{2}:\d{2}/)

  const demo = await demoIds(page)
  await page.goto(`/sessions/analysis?event=${demo.event}`)
  await expect(page.locator('[role="tabpanel"]')).toContainText(/\d{2}\.\d{2}\.\d{4}/)
  await expect(page.locator('[role="tabpanel"]')).not.toContainText(/\d{4}-\d{2}-\d{2}/)
})

test('a list wider than the window keeps its row buttons in reach', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 })
  await page.goto('/stimuli/items')
  const edit = page.locator('tbody tr').first().locator('.actions-cell button').first()
  await expect(edit).toBeVisible()
  const box = await edit.boundingBox()
  expect(box.x + box.width).toBeLessThanOrEqual(1280)
  const frame = await page.locator('.table-container').boundingBox()
  const table = await page.locator('.table-container > table').boundingBox()
  expect(Math.round(table.width)).toBeLessThanOrEqual(Math.round(frame.width))
})

test('choosing a file speaks German and shows the name of the file', async ({ page }) => {
  await page.goto('/sessions/import')
  const field = page.locator('.file-field')
  await expect(field.getByText('Datei wählen')).toBeVisible()
  await expect(field.getByTestId('file-field-names')).toHaveText('Keine Datei gewählt')
  await page.locator('#import-file').setInputFiles({ name: 'probanden.csv', mimeType: 'text/csv', buffer: Buffer.from('identifier\nP-900\n') })
  await expect(field.getByTestId('file-field-names')).toHaveText('probanden.csv')
  await expect(page.getByRole('button', { name: 'Prüfen', exact: true })).toBeEnabled()
})

test('the standard signals carry German names; the tabs of the analysis are real tabs', async ({ page }) => {
  await page.goto('/sessions/heartrate')
  await expect(page.getByTestId('hr-live-label')).toHaveText(/Herzfrequenz \(Live\)/i)
  await expect(page.locator('#hr-modality')).toContainText('Herzfrequenz')
  await expect(page.locator('#hr-modality')).not.toContainText('Heart rate')

  await page.goto('/masterdata/modalities')
  await expect(page.locator('tbody')).toContainText('in der App: „Herzfrequenz“')

  const demo = await demoIds(page)
  await page.goto(`/sessions/analysis?event=${demo.event}`)
  const questions = page.getByRole('tab', { name: 'Fragebögen' })
  await questions.click()
  await expect(questions).toHaveAttribute('aria-selected', 'true')
  await page.keyboard.press('ArrowRight')
  await expect(page.getByRole('tab', { name: 'Biosignale' })).toHaveAttribute('aria-selected', 'true')
})

test('the reports of the history are quiet buttons of one kind', async ({ page }) => {
  await page.goto('/sessions/history')
  await page.getByTestId('history-expand').click()
  for (const name of ['Gesamtbericht', 'Terminbericht', 'Einzelbericht']) {
    await expect(page.getByRole('button', { name, exact: true }).first()).toHaveClass(/btn-secondary/)
  }
})

test('buttons and dialogs name what they create, and a list of one creator has no creator column', async ({ page }) => {
  await page.goto('/events')
  await expect(page.locator('[data-tour="crud-add"]')).toHaveText(/Neue Studie/)

  await page.goto('/masterdata/locations')
  await page.locator('[data-tour="crud-add"]').click()
  const dialog = page.getByRole('dialog', { name: 'Neuer Standort' })
  await expect(dialog).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()

  await page.goto('/stimuli/items')
  await expect(page.locator('[data-tour="crud-add"]')).toHaveText(/Neuer Stimulus/)
  await expect(page.locator('tbody tr').first()).toBeVisible()
  const stimuli = await api(page, 'GET', '/api/stimuli/')
  const names = new Set(stimuli.map(item => item.creator || ''))
  await expect(page.locator('thead th', { hasText: 'Ersteller' })).toHaveCount(names.size > 1 ? 1 : 0)
})

test('the descriptions the app ships are German in a German app', async ({ page }) => {
  await page.goto('/masterdata/modalities')
  await expect(page.locator('tbody tr', { hasText: 'EDA' }).first()).toContainText('Hautleitwert.')
  await expect(page.locator('tbody')).not.toContainText('Skin conductance.')
  await page.goto('/masterdata/component-types')
  await expect(page.locator('tbody')).not.toContainText('A formatted text')
})

test('a narrow window opens with the page; the menu button brings the menu', async ({ page }) => {
  await page.setViewportSize({ width: 800, height: 900 })
  await page.goto('/events')
  const menu = page.locator('aside.sidebar')
  await expect(menu).toHaveClass(/sidebar-closed/)
  await expect(menu.getByRole('link').first()).toBeHidden()
  await page.locator('.hamburger-btn').click()
  await expect(menu).not.toHaveClass(/sidebar-closed/)
  await expect(menu.getByRole('link').first()).toBeVisible()
})
