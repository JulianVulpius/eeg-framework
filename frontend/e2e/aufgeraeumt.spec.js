import { expect, test } from '@playwright/test'
import { api, QUIET_TUTORIAL, tourCard } from './helpers.mjs'

const DEMO = 'Emotionsstudie 2026'

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test.afterAll(async ({ browser }) => {
  const page = await browser.newPage({ storageState: 'e2e/.auth/admin.json' })
  await page.goto('/')
  await api(page, 'DELETE', '/api/tutorial/learning/')
  await api(page, 'PATCH', '/api/auth/me/', { preferences: { id_column: 'hidden' } })
  await page.close()
})

test('the start page shows the signpost only; the menu has two groups in the order of the work', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByTestId('roadmap')).toBeVisible()
  await expect(page.locator('.start-tile, .dashboard-card')).toHaveCount(0)
  await expect(page.getByTestId('home-hint')).toHaveCount(0)

  const quick = page.locator('[data-tour="quick-start"]')
  await expect(quick.getByTestId('quick-group-run')).toHaveText('Durchführen')
  await expect(quick.getByTestId('quick-group-evaluate')).toHaveText('Auswerten')
  await expect(quick.locator('.quick-action')).toHaveText(['Sitzung starten', 'Präsentation', 'Puls & Signale live', 'Biosignale & LSL',
    'Fragebogen für zu Hause', 'Sitzungsverlauf', 'Studienauswertung', 'Analyse-Baukasten', 'Daten importieren', 'Export'])

  await expect(page.locator('.top-bar .theme-switcher')).toHaveCount(0)
  await page.locator('.user-button').click()
  const theme = page.locator('.user-dropdown .theme-switcher')
  await theme.getByRole('radio', { name: 'Dunkel' }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await theme.getByRole('radio', { name: 'Hell' }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light')
})

test('categories are one menu entry; the page offers every list and the search still finds each', async ({ page }) => {
  await page.goto('/')
  const menu = page.locator('[data-tour="nav-menu"]')
  await expect(menu.getByRole('button', { name: 'Kategorie-Verwaltung' })).toHaveCount(0)
  await menu.getByRole('button', { name: 'Stammdaten' }).click()
  await menu.getByRole('link', { name: 'Kategorien', exact: true }).click()
  await expect(page).toHaveURL(/\/categories\/event$/)

  const kind = page.getByTestId('category-kind')
  await expect(kind.locator('option')).toHaveCount(15)
  await kind.selectOption({ label: 'Stimulus' })
  await expect(page).toHaveURL(/\/categories\/stimulus$/)
  await expect(page.getByTestId('category-kind')).toHaveValue('/categories/stimulus')
  await expect(page.getByTestId('category-hint-link')).toHaveAttribute('href', '/stimuli/items')
  await expect(menu.getByRole('link', { name: 'Kategorien', exact: true })).toHaveClass(/active-nav-link/)

  await page.getByTestId('quick-search-open').click()
  await page.locator('#quick-search-input').fill('Kategorien Playlist')
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/\/categories\/playlist$/)
})

test('a study shows its tabs in the order of the work; the rare ones wait behind "Mehr"', async ({ page }) => {
  const study = (await api(page, 'GET', '/api/events/')).find(entry => entry.name === DEMO)
  await page.goto(`/events/${study.id}`)
  const tabs = page.getByRole('tab')
  const main = ['Allgemein', 'Termine', 'Gruppen', 'Ablauf je Gruppe', 'Probanden', 'Gerätepool']
  await expect(tabs).toHaveText(main)
  const more = page.getByTestId('tabs-more')
  await expect(more).toHaveAttribute('aria-expanded', 'false')
  await more.click()
  await expect(tabs).toHaveText([...main, 'Logo & Poster', 'Mediengalerie', 'Personal', 'Studienrollen'])
  await page.getByRole('tab', { name: 'Personal' }).click()
  await expect(page.getByRole('tab', { name: 'Personal' })).toHaveAttribute('aria-selected', 'true')
  await more.click()
  await expect(tabs).toHaveText([...main, 'Personal'])
})

test('the ID column is one setting of the account, not a tick on every list', async ({ page }) => {
  await page.goto('/events')
  await expect(page.getByRole('heading', { name: 'Studien' })).toBeVisible()
  await expect(page.getByText('ID-Spalte anzeigen')).toHaveCount(0)
  await expect(page.locator('th.id-column')).toHaveCount(0)

  await page.goto('/account')
  const saved = page.waitForResponse(response => response.url().includes('/api/auth/me/') && response.request().method() === 'PATCH')
  await page.getByTestId('id-column-shown').click()
  expect((await saved).ok()).toBe(true)
  await expect(page.getByTestId('id-column-shown')).toHaveAttribute('aria-checked', 'true')

  await page.goto('/events')
  await expect(page.locator('th.id-column')).toHaveCount(1)
  await page.goto('/masterdata/locations')
  await expect(page.locator('th.id-column')).toHaveCount(1)
  await api(page, 'PATCH', '/api/auth/me/', { preferences: { id_column: 'hidden' } })
})

test('"Sitzung starten" and "Studienauswertung" choose the only study themselves; rare fields are folded', async ({ page }) => {
  const real = (await api(page, 'GET', '/api/events/')).filter(entry => !entry.is_practice)
  expect(real.map(entry => entry.name), 'the demo server has one real study').toEqual([DEMO])

  await page.goto('/sessions/launcher')
  await expect(page.locator('[data-tour="launcher-event"]').getByRole('combobox')).toHaveValue(DEMO)
  await expect(page.locator('[data-tour="launcher-subject"]')).not.toHaveClass(/disabled-card/)
  const more = page.getByTestId('launcher-more')
  await expect(more).not.toHaveAttribute('open', '')
  await expect(more.getByLabel('Seiten zeigen für')).toBeHidden()
  await more.locator('summary').click()
  await expect(more.getByLabel('Seiten zeigen für')).toBeVisible()

  await page.goto('/sessions/analysis')
  await expect(page.locator('.filter-card select').first()).toHaveValue(String(real[0].id))
  await expect(page.locator('.tabs')).toBeVisible()
})

test('the history has one export button, one switch for all rows and folds the rare filters', async ({ page }) => {
  await page.goto('/sessions/history')
  const exportButton = page.getByTestId('history-export')
  await expect(exportButton).toHaveText('Export')
  await expect(page.getByRole('button', { name: 'Filter zurücksetzen' })).toHaveCount(0)

  const expand = page.getByTestId('history-expand')
  await expect(expand).toContainText('Alle aufklappen')
  await expand.click()
  await expect(expand).toContainText('Alle zuklappen')

  const more = page.getByTestId('history-more')
  await expect(more).not.toHaveAttribute('open', '')
  await more.locator('summary').click()
  await page.locator('#hist-notes').fill('zzz gibt es nicht')
  await expect(more.locator('summary')).toContainText('1 aktiv')
  await expect(exportButton).toBeDisabled()
  await expect(exportButton).toHaveText('Gefilterte exportieren')
  await page.getByRole('button', { name: 'Filter zurücksetzen' }).click()
  await expect(exportButton).toBeEnabled()
  await exportButton.click()
  await expect(page).toHaveURL(/\/sessions\/export/)
})

test('the presentation asks for three things; the marker cards come with the marker group', async ({ page }) => {
  const groups = await api(page, 'GET', '/api/triggers/groups/')
  expect(groups.length, 'the demo server has a marker group').toBeGreaterThan(0)
  await page.goto('/sessions/control')
  const setup = page.locator('[data-tour="control-setup"]')
  await expect(setup.getByRole('combobox')).toHaveCount(3)
  await expect(page.locator('[data-tour="control-roles"]')).toHaveCount(0)
  await expect(page.getByText('Marker von Hand (Tasten)')).toHaveCount(0)

  const box = setup.getByRole('combobox').nth(2)
  await box.click()
  await box.fill(groups[0].name)
  await setup.getByRole('option', { name: groups[0].name }).first().click()
  await expect(page.locator('[data-tour="control-roles"]')).toBeVisible()
  await expect(page.getByText('Marker von Hand (Tasten)')).toBeVisible()
})

test('the short guide "Messen mit Unicorn und Uhr" is in the list and leads to the presentation', async ({ page }) => {
  await page.goto('/guides')
  const card = page.locator('[data-guide="messen-unicorn-uhr"]')
  await expect(card).toContainText('Messen mit Unicorn und Uhr')
  await card.getByTestId('guide-open').click()
  await expect(page.getByTestId('guide-text')).toContainText('Port 1000')
  await expect(page.getByTestId('guide-text')).toContainText('Puls & Signale live')
  await page.getByTestId('guide-go').click()
  await expect(page).toHaveURL(/\/sessions\/control$/)
})

test('learning path "Termin aufbauen": the appointment grows from the top down, with a page, a questionnaire and its preview', async ({ page }) => {
  const stamp = Date.now()
  const name = `Lernpfad: Termin ${stamp}`
  await page.goto('/guides?tab=tours')
  await page.getByTestId('tour-list').locator('[data-tour-id="build_appointment"]').click()
  const card = tourCard(page)
  await expect(card).toBeVisible()

  const builder = page.getByTestId('flow-builder')
  const actions = {
    'Neuer Termin': () => page.locator('[data-tour="crud-add"]').click(),
    'Name des Termins': async () => {
      const dialog = page.getByRole('dialog').filter({ hasText: 'Verfügbare Seiten' })
      await dialog.getByLabel('Name *').fill(name)
      await dialog.getByRole('button', { name: 'Speichern' }).click()
    },
    'Erste Seite': async () => {
      await builder.getByTestId('flow-new-page-name').fill(`Lernpfad: Seite ${stamp}`)
      await builder.getByTestId('flow-new-page').click()
    },
    'Baustein auf die Seite': () => builder.getByTestId('flow-new-component').first().click(),
    'Fragebogen einfügen': async () => {
      const form = page.getByTestId('flow-new-form')
      await form.getByLabel('Fragebogen (aus einem Formular)').check()
      await form.locator('#flow-new-name').fill(`Lernpfad: Fragebogen ${stamp}`)
      await form.locator('#flow-new-form-pick').selectOption({ index: 1 })
      await form.getByTestId('flow-new-save').click()
    },
    'Aufbau schließen': () => builder.getByTestId('flow-done').click()
  }
  const seen = []
  for (let i = 0; i < 14 && await card.isVisible(); i++) {
    const title = (await card.locator('.tour-title').textContent()).trim()
    seen.push(title)
    await expect(card.locator('.tour-note'), `"${title}" findet sein Element nicht`).toHaveCount(0)
    if (actions[title]) {
      await expect(card.locator('.tour-wait').first()).toBeVisible()
      await actions[title]()
      delete actions[title]
      await expect(card.locator('.tour-title')).not.toHaveText(title)
      continue
    }
    if (title === 'Vorschau') await expect(builder.getByTestId('flow-preview').locator('[data-preview-type="METADATA_FORM"]')).toBeVisible()
    await card.getByRole('button', { name: /^(Weiter|Fertig)$/ }).first().click()
  }
  await expect(card).toBeHidden()
  expect(Object.keys(actions), 'Schritte, die nie kamen').toEqual([])
  expect(seen).toEqual(['Termine', 'Neuer Termin', 'Name des Termins', 'Erste Seite', 'Baustein auf die Seite', 'Fragebogen einfügen',
    'Vorschau', 'Aufbau schließen', 'Termin fertig'])

  await expect(page.locator('tbody tr', { hasText: name })).toBeVisible()
  const made = (await api(page, 'GET', '/api/page-groups/')).find(entry => entry.name === name)
  expect(made.pages).toHaveLength(1)
  await expect.poll(async () => (await api(page, 'GET', '/api/tutorial/')).tutorial.done).toContain('build_appointment')
})
