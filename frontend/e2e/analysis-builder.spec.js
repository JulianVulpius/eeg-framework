import { expect, test } from '@playwright/test'
import { api, DEMO, QUIET_TUTORIAL, startTour, tourCard } from './helpers.mjs'

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test.afterAll(async ({ browser }) => {
  const page = await browser.newPage({ storageState: 'e2e/.auth/admin.json' })
  await page.goto('/')
  await api(page, 'DELETE', '/api/tutorial/learning/')
  await page.close()
})

const GOES_ON_BY_ITSELF_WHEN_THE_STUDY_IS_KNOWN = '1 · Die Daten'

async function walk (page, actions = {}) {
  const card = tourCard(page)
  for (let i = 0; i < 16 && await card.isVisible(); i++) {
    await page.waitForLoadState('networkidle').catch(() => {})
    const title = (await card.locator('.tour-title').textContent()).trim()
    await expect(card.locator('.tour-note'), `"${title}" does not find its element`).toHaveCount(0)
    if (actions[title]) {
      await expect(card.locator('.tour-wait, [data-testid="tour-already-done"]').first()).toBeVisible()
      if (await card.locator('[data-testid="tour-already-done"]').isVisible()) {
        delete actions[title]
      } else {
        await actions[title]()
        delete actions[title]
        await expect(card.locator('.tour-title')).not.toHaveText(title)
        continue
      }
    }
    await card.getByRole('button', { name: /^(Weiter|Fertig)$/ }).first().click()
  }
  await expect(card).toBeHidden()
  expect(Object.keys(actions).filter(title => title !== GOES_ON_BY_ITSELF_WHEN_THE_STUDY_IS_KNOWN), 'steps that never came').toEqual([])
}

test('build an analysis of your own - from the template to the chart, saved by itself', async ({ page }) => {
  await startTour(page, 'Eigene Analyse bauen')
  await walk(page, {
    'Neue Analyse': () => page.getByTestId('builder-new').click(),
    'Eine Vorlage wählen': async () => {
      await page.locator('[data-template="questions"]').click()
      await page.getByTestId('builder-name').fill(`Lernpfad: Meine Analyse ${Date.now()}`)
      await page.getByTestId('builder-create').click()
    },
    [GOES_ON_BY_ITSELF_WHEN_THE_STUDY_IS_KNOWN]: () => page.getByTestId('builder-study').selectOption({ label: DEMO }),
    '2 · Zusammenfassen': () => page.getByTestId('builder-value').selectOption({ index: 2 })
  })
  await expect(page.getByTestId('builder-chart')).toBeVisible()
  await expect(page.getByTestId('builder-error')).toHaveCount(0)
  await expect(page.getByTestId('builder-save-state')).toHaveText(/Gespeichert/)
  const [download] = await Promise.all([page.waitForEvent('download'), page.getByTestId('builder-csv').click()])
  expect(download.suggestedFilename()).toMatch(/\.csv$/)

  await page.reload()
  await expect(page.getByTestId('builder-chart')).toBeVisible()
})

test('a block added by hand says what is missing, and goes again', async ({ page }) => {
  const recipe = await api(page, 'POST', '/api/analysis/recipes/', {
    name: `Lernpfad: Handarbeit ${Date.now()}`, steps: [{ id: 'a', type: 'source', kind: 'answers' }]
  })
  await page.goto(`/sessions/analysis/builder/${recipe.id}`)
  await page.getByTestId('builder-study').selectOption({ label: DEMO })
  await expect(page.getByTestId('builder-step-0').getByTestId('builder-preview')).toBeVisible()
  await page.getByTestId('builder-add').click()
  await page.getByTestId('builder-palette').locator('[data-block="filter"]').click()
  await expect(page.getByTestId('builder-error')).toContainText('Bitte eine Spalte wählen')
  const filter = page.getByTestId('builder-step-1')
  await filter.locator('select').first().selectOption({ label: 'Gruppe' })
  await filter.locator('select').nth(1).selectOption('filled')
  await expect(filter.getByTestId('builder-preview')).toBeVisible()
  await filter.getByTestId('builder-remove').click()
  await expect(page.getByTestId('builder-step-1')).toHaveCount(0)
})

test('add-ons: a LabChart file read by the example, then % of the maximum', async ({ page }) => {
  await page.goto('/sessions/analysis/builder')
  for (const key of ['labchart_text', 'percent_of_max']) {
    const button = page.locator(`[data-example="${key}"]`)
    if (await button.isEnabled()) {
      await button.click()
      await expect(button).toBeDisabled()
    }
  }
  await page.getByTestId('builder-new').click()
  await page.locator('[data-template="labchart"]').click()
  await page.getByTestId('builder-name').fill(`Lernpfad: LabChart ${Date.now()}`)
  await page.getByTestId('builder-create').click()
  await expect(page.getByTestId('builder-source-addon')).not.toHaveValue('')
  await page.getByTestId('builder-sample').click()
  const source = page.getByTestId('builder-step-0')
  await expect(source.getByTestId('builder-preview')).toContainText('Zeilen: 12')
  await expect(source.getByTestId('builder-addon-chart')).toContainText('labchart-example.txt')
  await page.getByTestId('builder-files').setInputFiles('e2e/fixtures/labchart-example.txt')
  await expect(source.getByTestId('builder-preview')).toContainText('Zeilen: 12')
  await expect(page.getByTestId('builder-file-names')).toContainText('labchart-example.txt')

  await page.getByTestId('builder-step-1').getByLabel('Wert', { exact: true }).fill('Grip Force')
  await expect(page.getByTestId('builder-step-2').getByTestId('builder-chart')).toBeVisible()

  await page.getByTestId('builder-add').click()
  await page.getByTestId('builder-palette').locator('[data-block="addon"]').filter({ hasText: 'Prozent vom Maximum' }).click()
  const addon = page.getByTestId('builder-step-3')
  await expect(addon.getByTestId('builder-error')).toContainText('Welche Spalte?')
  await addon.locator('[data-setting="value"]').selectOption({ label: 'Maximum' })
  await expect(addon.getByTestId('builder-preview')).toContainText('% vom Maximum')
  await expect(addon.getByTestId('builder-preview')).toContainText('100')
  await expect(page.getByTestId('builder-save-state')).toHaveText(/Gespeichert/)

  await page.reload()
  await expect(page.getByTestId('builder-step-0').getByTestId('builder-preview')).toContainText('Zeilen: 12')
  await expect(page.getByTestId('builder-step-0').getByTestId('builder-addon-chart')).toBeVisible()
  await expect(page.getByTestId('builder-step-3').getByTestId('builder-preview')).toContainText('% vom Maximum')
})

test('an example add-on is added and works as a block of an analysis', async ({ page }) => {
  await page.goto('/sessions/analysis/builder', { waitUntil: 'networkidle' })
  const example = page.locator('[data-example="percent_of_max"]')
  await expect(example).toBeVisible()
  if (await example.isEnabled()) await example.click()
  await expect(example).toBeDisabled()
  await page.locator('.builder-card').filter({ hasText: 'Lernpfad: Meine Analyse' }).first().getByRole('link', { name: 'Öffnen' }).click()
  await page.getByTestId('builder-add').click()
  await page.locator('.palette-item[data-addon-name="Prozent vom Maximum"]').click()
  await page.locator('.builder-step[data-type="addon"] [data-setting="value"]').selectOption({ label: 'Mittelwert' })
  await expect(page.locator('.builder-step[data-type="addon"]').getByTestId('builder-preview')).toContainText('% vom Maximum')
})

test('the add-on assistant: describe, order, practice answer, trial, save', async ({ page }) => {
  await page.goto('/sessions/analysis/builder')
  await page.getByTestId('addon-ai-open').click()
  await page.locator('[data-wish-example="1"]').click()
  await page.getByTestId('assistant-next').click()
  await expect(page.getByTestId('assistant-order')).toHaveValue(/vorher und nachher[\s\S]*"kind": "step"/)
  await page.getByTestId('assistant-next').click()
  await page.getByTestId('assistant-answer').fill('<html>kein Add-on</html>')
  await expect(page.getByTestId('assistant-problem')).toContainText('eeg-analysis')
  await page.getByTestId('assistant-practice').click()
  await expect(page.getByTestId('assistant-ok')).toContainText('Lernpfad: Verdoppeln')
  await page.getByTestId('assistant-next').click()
  await expect(page.getByTestId('assistant-result')).toBeVisible()
  await expect(page.getByTestId('assistant').getByTestId('builder-preview')).toContainText('Mal 2')
  await page.getByTestId('assistant-save').click()
  await expect(page.getByTestId('builder-addons')).toContainText('Lernpfad: Verdoppeln')
})

test('an example on the example study runs every block, and the blocks open as a dialog in view', async ({ page }) => {
  await page.goto('/sessions/analysis/builder')
  await page.getByTestId('builder-new').click()
  const groups = page.locator('[data-template-group]')
  await expect(groups).toHaveCount(3)
  await expect(page.locator('[data-template-group="demo"] [data-template]')).toHaveCount(5)
  await page.locator('[data-template="demo_repeated"]').click()
  await page.getByTestId('builder-name').fill(`Lernpfad: Beispiel ${Date.now()}`)
  await page.getByTestId('builder-create').click()
  const steps = page.locator('.builder-step')
  await expect(steps).toHaveCount(10)
  await expect(page.getByTestId('builder-step-0').getByTestId('builder-preview')).toContainText('Zeilen: 90')
  await expect(page.getByTestId('builder-error')).toHaveCount(0)
  await expect(page.locator('.builder-step[data-type="test"]')).toHaveCount(3)
  await expect(page.locator('.test-verdict').first()).toBeVisible()

  await page.getByTestId('builder-add').click()
  const palette = page.getByTestId('builder-palette')
  await expect(palette).toBeInViewport()
  await palette.locator('[data-block="sort"]').click()
  await expect(palette).toHaveCount(0)
  await expect(page.getByTestId('builder-step-10')).toBeInViewport()
})

test('the test centre shows the last runs and the door to the test page (nothing is started here)', async ({ page }) => {
  await page.goto('/admin/tests')
  await expect(page.getByRole('heading', { name: 'Testzentrum', level: 1 })).toBeVisible()
  await expect(page.getByTestId('tests-open')).toBeEnabled()
  await expect(page.getByTestId('tests-runs').or(page.getByTestId('tests-no-runs'))).toBeVisible()
  const check = page.getByTestId('system-check')
  await expect(check.locator('[data-check]')).toHaveCount(10)
  for (const part of ['database', 'files']) await expect(check.locator(`[data-check="${part}"]`)).toHaveAttribute('data-state', 'ok')
  await expect(check.locator('[data-check="program"]')).toContainText('Version')
  await expect(page.getByTestId('system-check-result')).toBeVisible()
})
