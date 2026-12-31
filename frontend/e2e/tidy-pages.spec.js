import { expect, test } from '@playwright/test'
import { api, DEMO, menuChoice, QUIET_TUTORIAL, tourCard } from './helpers.mjs'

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

test('the start page shows the signpost only; the menu has its groups in the order of the work', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByTestId('roadmap')).toBeVisible()
  await expect(page.locator('.start-tile, .dashboard-card')).toHaveCount(0)
  await expect(page.getByTestId('home-hint')).toHaveCount(0)

  const menu = page.locator('[data-tour="nav-menu"]')
  await expect(menu.locator('.nav-caption')).toHaveText(['Durchführen', 'Vorbereiten', 'Auswerten', 'Verwaltung'])
  await expect(menu.locator('.nav-link')).toHaveText(['Startseite', 'Sitzungen', 'Probanden', 'Präsentation', 'Geräte & Aufnahme', 'Fragebogen für zu Hause',
    'Studien', 'Termine', 'Fragebögen', 'Stimuli', 'Marker', 'Studienauswertung', 'Analysebaukasten', 'Daten importieren', 'Export'])

  await page.setViewportSize({ width: 1366, height: 768 })
  await page.getByTestId('menu-toggle-admin').click()
  await expect(menu.locator('.nav-link').last(), 'what opens can be seen, too').toBeInViewport()

  await expect(page.locator('.top-bar .theme-switcher')).toHaveCount(0)
  await page.locator('.user-button').click()
  const theme = page.locator('.user-dropdown .theme-switcher')
  await theme.getByRole('radio', { name: 'Dunkel' }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await theme.getByRole('radio', { name: 'Hell' }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light')
})

test('categories are one page of the lab lists; it offers every list and the search still finds each', async ({ page }) => {
  await page.goto('/')
  const menu = page.locator('[data-tour="nav-menu"]')
  await menu.getByTestId('menu-toggle-admin').click()
  await menu.getByRole('link', { name: 'Laborlisten' }).click()
  await page.getByTestId('section-tabs').getByRole('link', { name: 'Kategorien', exact: true }).click()
  await expect(page).toHaveURL(/\/categories\/event$/)

  const kind = page.getByTestId('category-kind')
  await expect(kind.locator('option')).toHaveCount(15)
  await kind.selectOption({ label: 'Stimulus' })
  await expect(page).toHaveURL(/\/categories\/stimulus$/)
  await expect(page.getByTestId('category-kind')).toHaveValue('/categories/stimulus')
  await expect(page.getByTestId('category-hint-link')).toHaveAttribute('href', '/stimuli/items')
  await expect(menu.getByRole('link', { name: 'Laborlisten' })).toHaveClass(/active-nav-link/)

  await page.getByTestId('quick-search-open').click()
  await page.locator('#quick-search-input').fill('Kategorien Playlist')
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/\/categories\/playlist$/)
})

test('a study has five tabs, each with its own address', async ({ page }) => {
  const study = (await api(page, 'GET', '/api/events/')).find(entry => entry.name === DEMO)
  await page.goto(`/events/${study.id}`)
  const tabs = page.getByRole('tab')
  await expect(tabs).toHaveText(['Übersicht', 'Aufbau', 'Probanden', 'Team', 'Angaben & Medien'])
  await expect(page.getByTestId('study-overview')).toBeVisible()
  await tabs.nth(3).click()
  await expect(page).toHaveURL(/\?tab=team$/)
  await page.goto(`/events/${study.id}?tab=subjects`)
  await expect(page.getByTestId('study-subjects')).toBeVisible()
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

test('sessions and study evaluation choose the only study themselves; rare fields are folded', async ({ page }) => {
  const real = (await api(page, 'GET', '/api/events/')).filter(entry => !entry.is_practice)
  expect(real.map(entry => entry.name), 'the demo server has one real study').toEqual([DEMO])

  await page.goto('/sessions/list')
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

test('the list of sessions has one export button and folds the rare filters', async ({ page }) => {
  await page.goto('/sessions/list')
  const exportButton = page.getByTestId('history-export')
  await expect(exportButton).toHaveText('Export')
  await expect(page.getByRole('button', { name: 'Filter zurücksetzen' })).toHaveCount(0)

  const more = page.getByTestId('history-more')
  await expect(more).toHaveAttribute('aria-expanded', 'false')
  await expect(page.locator('#hist-from')).toHaveCount(0)
  await more.click()
  await page.locator('#hist-from').fill('01.01.2050')
  await expect(more).toContainText('1 aktiv')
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
  await page.getByTestId('dock-markers').click()
  await expect(page.locator('[data-panel="markers"]')).toContainText('Wählen Sie oben eine Markergruppe')
  await expect(page.locator('[data-tour="control-roles"]')).toHaveCount(0)
  await expect(page.getByText('Marker von Hand (Tasten)')).toHaveCount(0)

  const box = setup.getByRole('combobox').nth(2)
  await box.click()
  await box.fill(groups[0].name)
  await setup.getByRole('option', { name: groups[0].name }).first().click()
  await expect(page.locator('[data-tour="control-roles"]')).toBeVisible()
  await expect(page.getByText('Marker von Hand (Tasten)')).toBeVisible()
})

test('the short guide about measuring with Unicorn and watch is in the list and leads to the presentation', async ({ page }) => {
  await page.goto('/guides')
  const card = page.locator('[data-guide="measuring-unicorn-watch"]')
  await expect(card).toContainText('Messen mit Unicorn und Uhr')
  await card.getByTestId('guide-open').click()
  await expect(page.getByTestId('guide-text')).toContainText('Port 1000')
  await expect(page.getByTestId('guide-text')).toContainText('Geräte & Aufnahme')
  await page.getByTestId('guide-go').click()
  await expect(page).toHaveURL(/\/sessions\/control$/)
})

test('learning path about building an appointment: the appointment grows from the top down, with a page, a questionnaire and its preview', async ({ page }) => {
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
      const dialog = page.getByTestId('appointment-dialog')
      await dialog.getByLabel('Name *').fill(name)
      await dialog.getByTestId('appointment-save').click()
    },
    'Erste Seite': async () => {
      await builder.getByTestId('flow-new-page-name').fill(`Lernpfad: Seite ${stamp}`)
      await builder.getByTestId('flow-new-page').click()
    },
    'Baustein auf die Seite': () => menuChoice(builder.getByTestId('flow-new-component').first(), 'kind-METADATA_FORM'),
    'Fragebogen einfügen': async () => {
      const form = page.getByTestId('component-dialog')
      await form.locator('.settings').getByRole('combobox').first().click()
      await form.getByRole('option').first().click()
      await form.locator('#component-name').fill(`Lernpfad: Fragebogen ${stamp}`)
      await form.getByTestId('component-save').click()
    }
  }
  const seen = []
  for (let i = 0; i < 14 && await card.isVisible(); i++) {
    const title = (await card.locator('.tour-title').textContent()).trim()
    seen.push(title)
    await expect(card.locator('.tour-note'), `"${title}" does not find its element`).toHaveCount(0)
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
  expect(Object.keys(actions), 'steps that never came').toEqual([])
  expect(seen).toEqual(['Termine', 'Neuer Termin', 'Name des Termins', 'Erste Seite', 'Baustein auf die Seite', 'Fragebogen einfügen',
    'Vorschau', 'Termin fertig'])

  await expect(page.getByTestId('builder-name')).toHaveValue(name)
  const made = (await api(page, 'GET', '/api/page-groups/')).find(entry => entry.name === name)
  expect(made.pages).toHaveLength(1)
  await expect.poll(async () => (await api(page, 'GET', '/api/tutorial/')).tutorial.done).toContain('build_appointment')
})
