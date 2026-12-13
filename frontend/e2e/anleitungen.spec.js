import fs from 'node:fs'
import { expect, test } from '@playwright/test'
import { api, chooseOption, QUIET_TUTORIAL } from './helpers.mjs'

const DEMO = 'Emotionsstudie 2026'

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test('guides: found from the help menu, searched, read, downloaded as one file and printed', async ({ page }) => {
  await page.addInitScript(() => { window.print = () => { window.top.printed = (window.top.printed || 0) + 1 } })
  await page.goto('/')
  await page.locator('[data-tour="help-button"] .help-button').click()
  await page.getByTestId('open-guides').click()
  await expect(page.getByRole('heading', { name: 'Anleitungen', level: 1 })).toBeVisible()
  await expect(page.getByTestId('guides-list').locator('.guide-card')).toHaveCount(6)

  await page.getByTestId('guides-search').fill('Auftrag ChatGPT')
  await expect(page.getByTestId('guides-list').locator('.guide-card')).toHaveCount(1)
  await page.locator('[data-guide="addons-mit-ki"]').getByTestId('guide-open').click()
  await expect(page).toHaveURL(/\/guides\/addons-mit-ki$/)
  const text = page.getByTestId('guide-text')
  await expect(text.getByRole('heading', { name: 'Add-ons mit KI erstellen – kurze Anleitung', level: 1 })).toBeVisible()
  await expect(text.locator('table').first()).toBeVisible()
  await expect(page.getByTestId('guide-go')).toBeVisible()

  const [download] = await Promise.all([page.waitForEvent('download'), page.getByTestId('guide-download').click()])
  expect(download.suggestedFilename()).toBe('Add-ons mit KI erstellen - kurze Anleitung.html')
  const file = fs.readFileSync(await download.path(), 'utf8')
  expect(file.startsWith('<!DOCTYPE html>')).toBe(true)
  expect(file).toContain('Problem für die KI kopieren')
  expect(file).not.toMatch(/<script|<link|<img/i)

  await page.getByTestId('guide-print').click()
  await expect.poll(() => page.evaluate(() => window.printed || 0)).toBe(1)
  await expect(page.locator('[data-testid="guide-print-frame"]')).toHaveCount(1)

  await page.getByTestId('guide-back').click()
  await page.goto('/guides/gibt-es-nicht')
  await expect(page.getByTestId('guides-unknown')).toBeVisible()
  await expect(page.getByTestId('guides-list').locator('.guide-card')).toHaveCount(6)
})

test('builder: a second table is joined by the session, a box plot shows the distribution', async ({ page }) => {
  await page.goto('/')
  const events = await api(page, 'GET', '/api/events/')
  const demo = events.find(event => event.name === DEMO)
  const recipe = await api(page, 'POST', '/api/analysis/recipes/', {
    name: `Lernpfad: Verbinden ${Date.now()}`,
    steps: [{ id: 'a', type: 'source', kind: 'answers', event: String(demo.id) }, { id: 'b', type: 'join', kind: 'answers' },
      { id: 'c', type: 'chart', kind: 'box', x: 'group', y: '' }]
  })
  await page.goto(`/sessions/analysis/builder/${recipe.id}`)
  const join = page.getByTestId('builder-step-1')
  await expect(join.getByTestId('builder-join-left-0')).toHaveValue('session_id')
  await expect(join.getByTestId('builder-join-right-0')).toHaveValue('session_id')
  await expect(join.getByTestId('builder-preview')).toBeVisible()
  await expect(join.locator('.warnings')).toContainText(/Zeilen haben einen Partner/)
  await expect(join.getByTestId('builder-error')).toHaveCount(0)

  const chart = page.getByTestId('builder-step-2')
  await expect(chart.getByTestId('builder-error')).toContainText('Bitte eine Spalte wählen')
  await chart.locator('select[id^="g-y-"]').selectOption({ index: 1 })
  await expect(chart.getByTestId('builder-boxplot')).toBeVisible()
  expect(await chart.getByTestId('boxplot-box').count()).toBeGreaterThan(0)
  await expect(chart.locator('.chart-table')).toContainText('Median')
  await expect(page.getByTestId('builder-save-state')).toHaveText(/Gespeichert/)

  await page.getByTestId('builder-add').click()
  await page.getByTestId('builder-palette').locator('[data-block="compute"]').click()
  const compute = page.getByTestId('builder-step-3')
  await compute.locator('input[type="checkbox"]').nth(0).check()
  await expect(compute.getByTestId('builder-min-valid')).toHaveCount(0)
  await compute.locator('input[type="checkbox"]').nth(1).check()
  await compute.getByTestId('builder-min-valid').fill('1')
  await expect(compute.getByTestId('builder-preview')).toBeVisible()
  await compute.getByTestId('builder-min-valid').fill('9')
  await expect(compute.getByTestId('builder-error')).toContainText('Mindestzahl')

  await api(page, 'DELETE', `/api/analysis/recipes/${recipe.id}/`)
})

test('own frequency bands: status line, the switch in the settings, and the builder offers them', async ({ page }) => {
  await page.goto('/')
  const band = await api(page, 'POST', '/api/frequency-bands/', { name: `E2E Band ${Date.now()}`, low_hz: 8, high_hz: 13, description: '' })
  let recipe = null
  try {
    await page.goto('/masterdata/frequency-bands')
    await expect(page.getByTestId('bands-state')).toContainText('klassischen')
    await page.getByTestId('bands-state').getByRole('link').click()
    await expect(page).toHaveURL(/\/admin\/settings$/)
    await page.getByTestId('settings-bands').check()
    await page.getByRole('button', { name: 'Speichern' }).click()
    await expect.poll(async () => (await api(page, 'GET', '/api/analysis/bands/')).custom).toBe(true)

    await page.goto('/masterdata/frequency-bands')
    await expect(page.getByTestId('bands-state')).toContainText('rechnet mit dieser Liste')
    await expect(page.getByTestId('bands-state')).toContainText(band.name)

    recipe = await api(page, 'POST', '/api/analysis/recipes/', { name: `Lernpfad: Bänder ${Date.now()}`, steps: [{ id: 'a', type: 'source', kind: 'eeg' }] })
    await page.goto(`/sessions/analysis/builder/${recipe.id}`)
    await expect(page.locator('select[id^="src-band-"]')).toContainText(`${band.name} (8–13 Hz)`)
  } finally {
    await api(page, 'PATCH', '/api/admin/settings/', { bands_from_masterdata: false })
    if (recipe) await api(page, 'DELETE', `/api/analysis/recipes/${recipe.id}/`)
    await api(page, 'DELETE', `/api/frequency-bands/${band.id}/`)
  }
  await page.goto('/masterdata/frequency-bands')
  await expect(page.getByTestId('bands-state')).toContainText('klassischen')
})

test('presentation add-on: the wish written in the app is part of the AI template', async ({ page }) => {
  await page.goto('/events/components')
  await page.locator('[data-tour="crud-add"]').click()
  const modal = page.locator('.modal-content')
  await chooseOption(modal.locator('.form-group').filter({ hasText: 'Baustein-Typ' }), 'Add-on')
  await expect(modal.getByTestId('addon-wish-state')).toContainText('Platzhalter')
  await modal.locator('[data-wish-example="1"]').click()
  await expect(modal.getByTestId('addon-wish')).toHaveValue(/Reaktionstest/)
  await expect(modal.getByTestId('addon-wish-state')).toContainText('steht in der KI-Vorlage')
  const [download] = await Promise.all([page.waitForEvent('download'), modal.getByRole('button', { name: /Vorlage herunterladen/ }).click()])
  const template = fs.readFileSync(await download.path(), 'utf8')
  expect(template).toContain('Ein Reaktionstest mit 10 Durchgängen')
  expect(template).not.toContain('HIER IN NORMALEN WORTEN')
})

test('pictures: the manual and a guide show them, and the downloaded guide carries them inside the file', async ({ page }) => {
  const loaded = locator => locator.evaluateAll(images => images.map(image => image.complete && image.naturalWidth))
  await page.goto('/help')
  const inManual = page.locator('img.md-image')
  await expect(inManual.first()).toBeAttached()
  expect(await inManual.count()).toBeGreaterThanOrEqual(8)
  await inManual.first().scrollIntoViewIfNeeded()
  await expect.poll(async () => (await loaded(inManual))[0]).toBe(1280)

  await page.goto('/guides/erste-studie')
  const inGuide = page.locator('img.md-image')
  await expect(inGuide).toHaveCount(1)
  await inGuide.scrollIntoViewIfNeeded()
  await expect.poll(async () => (await loaded(inGuide))[0]).toBe(1280)
  await expect(inGuide).toHaveAttribute('alt', /Wegweiser/)

  const [download] = await Promise.all([page.waitForEvent('download'), page.getByTestId('guide-download').click()])
  const html = fs.readFileSync(await download.path(), 'utf8')
  expect(html).toContain('<img class="md-image" src="data:image/png;base64,')
  expect(html).not.toMatch(/<img[^>]+src="(?!data:)/)
})
