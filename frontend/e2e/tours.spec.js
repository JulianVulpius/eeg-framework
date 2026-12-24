import { expect, test } from '@playwright/test'
import { api, chooseOption, startPageTour, startTour, tourCard, QUIET_TUTORIAL } from './helpers.mjs'

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test('the help menu shows three things; the learning path stands on the page of the guides', async ({ page }) => {
  await page.goto('/events')
  await page.locator('[data-tour="help-button"] .help-button').click()
  const panel = page.locator('.help-panel')
  await expect(panel).toBeVisible()
  await expect(panel.getByTestId('page-help')).toBeVisible()
  await expect(panel.getByTestId('page-tour')).toContainText('Studien, Seiten, Bausteine, Termine und Gruppen')
  await expect(panel.getByTestId('next-tour')).toContainText('Grundlagen')
  await expect(panel.locator('button')).toHaveCount(3)
  await panel.getByTestId('open-tours').click()
  await expect(page).toHaveURL(/\/guides\?tab=tours/)
  const list = page.getByTestId('tour-list')
  for (const title of ['Grundlagen', 'Fragebogen anlegen', 'Termin aufbauen', 'Eigene Analyse bauen', 'Rolle anlegen', 'Administration']) {
    await expect(list.getByRole('button', { name: title }).first()).toBeVisible()
  }
  await expect(list.locator('[data-way="path"] .tour-item')).toHaveCount(15)
  await expect(list.getByTestId('tour-progress-path')).toContainText('von 15')
  await page.goto('/guides')
  await page.locator('[data-tour="help-button"] .help-button').click()
  await expect(page.getByTestId('page-tour')).toHaveCount(0)
})

test('basics tour shows every step and is marked done', async ({ page }) => {
  await startTour(page, 'Grundlagen')
  const card = tourCard(page)
  await expect(card).toContainText('Willkommen im EEG Framework')
  for (let i = 0; i < 12 && await card.isVisible(); i++) {
    const button = card.getByRole('button', { name: /Weiter|Fertig/ }).filter({ hasNotText: 'Weiter mit' })
    await expect(button).toBeEnabled()
    await button.click()
  }
  await expect(card).toBeHidden()
  await expect.poll(async () => (await api(page, 'GET', '/api/tutorial/')).tutorial.done).toContain('basics')
})

test('session tour waits for the real clicks in the practice study', async ({ page }) => {
  await startPageTour(page, '/sessions/list')
  const card = tourCard(page)
  await expect(card).toContainText('Wir üben mit echten Klicks')
  const practice = (await api(page, 'GET', '/api/tutorial/')).practice
  expect(practice.event.name).toContain('Übung')
  await card.getByRole('button', { name: 'Weiter' }).click()

  await expect(page).toHaveURL(/\/sessions\/list/)
  await expect(card).toContainText('1. Studie wählen')
  await chooseOption(page.locator('[data-tour="launcher-event"]'), practice.event.name)
  await expect(card).toContainText('2. Proband wählen')
  await chooseOption(page.locator('[data-tour="launcher-subject"]'), practice.subjects[0].identifier)
  await expect(card).toContainText('3. Gruppe')
  await card.getByRole('button', { name: 'Weiter' }).click()
  await expect(card).toContainText('4. Termin')
  await expect(card.getByTestId('tour-already-done')).toBeVisible()
  await page.waitForTimeout(600)
  await expect(card).toContainText('4. Termin')
  await card.getByRole('button', { name: 'Weiter' }).click()
  await expect(card).toContainText('Wer füllt aus?')
  await card.getByRole('button', { name: 'Weiter' }).click()
  await expect(card).toContainText('5. Sitzung starten')
  await page.locator('[data-tour="launcher-start"]').click()

  await expect(page).toHaveURL(/\/sessions\/runner/)
  await expect(card).toContainText('Die Sitzung, Seite für Seite')
  await card.getByRole('button', { name: 'Weiter' }).click()
  await expect(card).toContainText('Seite ausfüllen')
  await card.getByRole('button', { name: 'Weiter' }).click()
  await expect(card).toContainText('6. Abschließen')
  const pageArea = page.locator('[data-tour="runner-page"]')
  await pageArea.getByRole('radio', { name: '4' }).first().check()
  await pageArea.locator('input[type="number"]').first().fill('7')
  await page.locator('[data-tour="runner-next"]').click()
  await expect(card).toContainText('Sitzung abgeschlossen')
  await card.getByRole('button', { name: 'Fertig' }).click()
  await expect(card).toBeHidden()
})

test('practice study can be created and deleted on the page of the tours', async ({ page }) => {
  await page.goto('/guides?tab=tours')
  const panel = page.getByTestId('tour-list')
  const create = panel.getByRole('button', { name: 'Übungsstudie anlegen' })
  const remove = panel.getByRole('button', { name: 'Übungsstudie löschen' })
  await expect(create.or(remove)).toBeVisible()
  if (await create.isVisible()) await create.click()
  await expect(remove).toBeVisible()
  await page.goto('/events')
  await expect(page.locator('.table-container')).toContainText('Übung')
  await page.goto('/guides?tab=tours')
  await page.getByTestId('tour-list').getByRole('button', { name: 'Übungsstudie löschen' }).click()
  await page.getByRole('dialog').getByRole('button', { name: /Löschen|Bestätigen|Ja/ }).last().click()
  await expect.poll(async () => (await api(page, 'GET', '/api/tutorial/')).practice).toBeNull()
})

test('welcome dialog is offered once', async ({ page }) => {
  await page.goto('/')
  await api(page, 'PATCH', '/api/tutorial/', { reset: true, done: [], welcome_seen: false, dismissed: false })
  await page.reload()
  const dialog = page.getByRole('dialog').filter({ hasText: 'Willkommen' })
  await expect(dialog).toBeVisible()
  await dialog.getByRole('button', { name: 'Später' }).click()
  await expect.poll(async () => (await api(page, 'GET', '/api/tutorial/')).tutorial.welcome_seen).toBe(true)
  await page.reload()
  await page.waitForTimeout(1500)
  await expect(page.getByRole('dialog').filter({ hasText: 'Möchten Sie einen kurzen Rundgang' })).toHaveCount(0)
})

for (const [title, desc, route] of [
  ['Laborlisten', 'Standorte, Geräte, Kanäle und Biosignalarten', '/masterdata/locations'],
  ['Probanden', 'Alle Probanden, ihre Angaben', '/masterdata/subjects'],
  ['Studie aufbauen', 'Studien, Seiten, Bausteine', '/events'],
  ['Formulare & Zusatzangaben', 'Formulare, Fragen', '/metadata/groups'],
  ['Kategorien', 'Etiketten zum Ordnen', '/categories/metadata-group'],
  ['Stimuli & Playlisten', 'Bilder, Töne, Videos und Aufgaben', '/stimuli/items'],
  ['Marker', 'Marker für die EEG-Aufnahme', '/triggers/definitions'],
  ['Fragebogen für zu Hause', 'Ein Fragebogen als Datei per E-Mail', '/sessions/take-home'],
  ['Geräte & Aufnahme', 'Uhr und EEG verbinden', '/sessions/devices'],
  ['Präsentation & Marker', 'Stimuli zeigen und Marker', '/sessions/control'],
  ['Mein Konto & Darstellung', 'Darstellung, Profil, Passwort', '/account']
]) {
  test(`"Diese Seite erklären" on ${route}: the tour "${title}" finds every element and runs to its end`, async ({ page }) => {
    await page.goto(route)
    await page.locator('[data-tour="help-button"] .help-button').click()
    await expect(page.getByTestId('page-tour')).toContainText(desc)
    await page.getByTestId('page-tour').click()
    const card = tourCard(page)
    await expect(card).toBeVisible()
    await expect(card.locator('.tour-name')).toHaveText(title)
    for (let i = 0; i < 12 && await card.isVisible(); i++) {
      await expect(card.locator('.tour-note')).toHaveCount(0)
      const button = card.getByRole('button', { name: /Weiter|Fertig/ }).filter({ hasNotText: 'Weiter mit' })
      await expect(button).toBeEnabled()
      await button.click()
    }
    await expect(card).toBeHidden()
    if (route === '/events') await api(page, 'DELETE', '/api/tutorial/practice/')
  })
}

test('a list of categories says what it sorts, links there and counts the entries', async ({ page }) => {
  const name = `Kategorie e2e ${Date.now()}`
  const kind = await api(page, 'POST', '/api/category/metadata-group/', { name, description: '' })
  try {
    await page.goto('/categories/metadata-group')
    const hint = page.getByTestId('category-hint')
    await expect(hint).toContainText('Ordnet die Formulare')
    await expect(hint).toContainText('Zusatzformulare')
    await expect(page.getByTestId('category-hint-link')).toHaveAttribute('href', '/metadata/groups')
    const row = page.getByRole('row').filter({ hasText: name })
    await expect(row.getByTestId('category-used')).toHaveText('0')
    await page.goto('/masterdata/frequency-bands')
    await expect(page.getByTestId('bands-state')).toContainText('klassischen')
  } finally {
    await api(page, 'DELETE', `/api/category/metadata-group/${kind.id}/`)
  }
})

test('the key ? opens the keyboard shortcuts on the page of the guides, with the way to the glossary', async ({ page }) => {
  await page.goto('/events')
  await expect(page.getByRole('heading', { name: 'Studien' })).toBeVisible()
  await page.locator('main').click({ position: { x: 10, y: 10 } })
  await page.keyboard.type('?')
  await expect(page).toHaveURL(/\/guides\?tab=keys/)
  await expect(page.getByTestId('shortcut-table')).toContainText('Schnellsuche')
  await page.getByTestId('open-glossary').click()
  await expect(page.getByTestId('help-drawer-text').getByRole('heading', { name: 'Glossar' })).toBeVisible()
  await expect(page.locator('.discover-modal')).toHaveCount(0)
})
