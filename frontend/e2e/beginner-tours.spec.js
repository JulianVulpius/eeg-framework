import { expect, test } from '@playwright/test'
import { api, box, DEMO, expectCardBeside, QUIET_TUTORIAL, startTour, tourCard } from './helpers.mjs'

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test.afterAll(async ({ browser }) => {
  const page = await browser.newPage({ storageState: 'e2e/.auth/admin.json' })
  await page.goto('/')
  await api(page, 'DELETE', '/api/tutorial/learning/')
  await page.close()
})

async function walk (page, actions = {}) {
  const card = tourCard(page)
  const seen = []
  for (let i = 0; i < 16 && await card.isVisible(); i++) {
    const title = (await card.locator('.tour-title').textContent()).trim()
    seen.push(title)
    await expect(card.locator('.tour-note'), `"${title}" does not find its element`).toHaveCount(0)
    const ready = card.locator('.tour-wait, [data-testid="tour-already-done"]')
    if (actions[title]) await expect(ready.first()).toBeVisible()
    if (actions[title] && await card.locator('[data-testid="tour-already-done"]').isVisible()) delete actions[title]
    if (actions[title] && (await actions[title]()) !== false) {
      delete actions[title]
      await expect(card.locator('.tour-title')).not.toHaveText(title)
      continue
    }
    const skip = card.getByRole('button', { name: 'Schritt überspringen' })
    if (await skip.isVisible()) { await skip.click(); continue }
    await card.getByRole('button', { name: /^(Weiter|Fertig)$/ }).first().click()
  }
  await expect(card).toBeHidden()
  expect(Object.keys(actions), 'steps that never came').toEqual([])
  return seen
}

const modal = (page) => page.locator('.modal-content')

const reopenDialog = (page) => page.evaluate(async () => {
  const dialog = document.querySelector('.modal-content')
  document.activeElement.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
  while (dialog.isConnected) await null
  document.querySelector('[data-tour="crud-add"]').click()
})


test('open a report - a click on the subject opens the report', async ({ page }) => {
  await startTour(page, 'Bericht öffnen')
  const finished = page.getByTestId('sessions-complete').locator('[data-tour="history-report"]').first()
  await walk(page, {
    'Bericht öffnen': async () => {
      await expect.poll(async () => (await box(finished)).top - (await box(page.locator('.tour-spotlight'))).top).toBeCloseTo(6, 0)
      await finished.click()
    }
  })
  await expect(page).toHaveURL(/\/sessions\/reports\/combined/)
})

test('export data - the download goes on and the page says where the file is', async ({ page }) => {
  await startTour(page, 'Daten exportieren')
  await walk(page, {
    Herunterladen: async () => {
      await expect(page.locator('.download-btn')).toBeEnabled()
      await Promise.all([page.waitForEvent('download'), page.locator('.download-btn').click()])
    }
  })
  await expect(page.getByTestId('export-done')).toContainText('Downloadordner')
})

test('create a stimulus and a playlist - a stimulus without a file, then a playlist with it', async ({ page }) => {
  const name = `Lernpfad: Entspannen ${Date.now()}`
  const picture = `Lernpfad: Beispielbild ${Date.now()}`
  await startTour(page, 'Stimulus anlegen')
  await walk(page, {
    'Neuer Stimulus': () => page.locator('[data-tour="crud-add"]').click(),
    Ausfüllen: async () => {
      await reopenDialog(page)
      await expectCardBeside(page, modal(page))
      await modal(page).locator('input.form-control').first().fill(name)
      await modal(page).locator('select:has(option[value="CUSTOM"])').selectOption('CUSTOM')
      await modal(page).getByPlaceholder('00:00:00').fill('5')
      await modal(page).locator('textarea').fill('Bitte entspannen Sie sich.')
      await modal(page).getByRole('button', { name: 'Speichern' }).click()
    },
    'Jetzt ein Bild': () => page.locator('[data-tour="crud-add"]').click(),
    'Bild ausfüllen': async () => {
      await modal(page).locator('input.form-control').first().fill(picture)
      await modal(page).locator('select:has(option[value="CUSTOM"])').selectOption('IMAGE')
      await modal(page).getByTestId('stimulus-sample').click()
      await expect(modal(page)).toContainText('beispielbild.png')
      await modal(page).getByPlaceholder('00:00:00').fill('3')
      await modal(page).getByRole('button', { name: 'Speichern' }).click()
    }
  })
  await expect(page.getByRole('row').filter({ hasText: name })).toBeVisible()
  await expect(page.getByRole('row').filter({ hasText: picture })).toBeVisible()

  await startTour(page, 'Playlist anlegen')
  await walk(page, {
    'Neue Playlist': () => page.locator('[data-tour="crud-add"]').click(),
    Ausfüllen: async () => {
      await modal(page).locator('input.form-control').first().fill(`Lernpfad: Playlist ${Date.now()}`)
      await modal(page).locator('.transfer-box').first().locator('li').filter({ hasText: name }).click()
      await expect(modal(page).locator('.transfer-box').nth(1)).toContainText(name)
      await modal(page).getByRole('button', { name: 'Speichern' }).click()
    }
  })
})

test('take over markers - "From a template" on the marker groups adds the standard markers (or they are there)', async ({ page }) => {
  await startTour(page, 'Marker übernehmen')
  await walk(page, {
    'Aus Vorlage': () => page.getByTestId('template-open').click(),
    'Vorlage wählen': async () => {
      const card = page.locator('[data-pack="markers"]')
      await expect(card).toBeVisible()
      if (await card.evaluate(el => el.classList.contains('is-added'))) return false
      await card.locator('input[type="checkbox"]').check()
    },
    Hinzufügen: async () => {
      const chosen = await page.locator('[data-pack="markers"].is-chosen').count()
      if (chosen) await page.getByTestId('templates-add').click()
      else await page.locator('.template-picker .modal-close-x').click()
    }
  })
  await expect(page).toHaveURL(/\/triggers\/groups/)
  await expect(page.getByRole('row').filter({ hasText: 'Standardmarker' }).first()).toBeVisible()
})

test('play a presentation - every element is there up to the start (no engine here)', async ({ page }) => {
  await startTour(page, 'Präsentation abspielen')
  const seen = await walk(page)
  expect(seen).toContain('Playlist und Marker wählen')
  expect(seen).toContain('Das Protokoll')
})

test('make a take-home questionnaire - the file is made for one subject', async ({ page }) => {
  await startTour(page, 'Fragebogen für zu Hause erstellen')
  await walk(page, {
    'Datei erstellen': async () => {
      await page.locator('#take-home-study').selectOption({ label: DEMO })
      const head = page.locator('[data-test="subjects"] thead input[type="checkbox"]')
      await head.check()
      await head.uncheck()
      await page.locator('[data-test="subjects"] tbody input[type="checkbox"]').first().check()
      await Promise.all([page.waitForEvent('download'), page.locator('[data-test="make-files"]').click()])
    }
  })
})

test('the page of the guides opens the glossary beside the page', async ({ page }) => {
  await page.goto('/guides?tab=keys')
  await page.getByTestId('open-glossary').click()
  await expect(page.getByTestId('help-drawer-text').getByRole('heading', { name: 'Glossar' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Anleitungen', level: 1 })).toBeVisible()
})
