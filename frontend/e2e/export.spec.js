import fs from 'node:fs'
import { expect, test } from '@playwright/test'
import { api, checkPage, demoIds, QUIET_TUTORIAL } from './helpers.mjs'

let demo

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
  demo = await demoIds(page)
  test.skip(!demo.event, 'The demo study is missing (manage.py demo_data).')
})

const saved = async (page, button) => {
  const [file] = await Promise.all([page.waitForEvent('download'), button.click()])
  return { name: file.suggestedFilename(), path: await file.path() }
}

test('one row per subject as an Excel file, its explanation, and the same settings again next time', async ({ page }) => {
  await page.goto(`/sessions/export?event=${demo.event}`)
  await expect(page.getByTestId('export-last')).toHaveCount(0)
  await page.getByText('Tabelle je Proband').click()
  await expect(page.getByLabel('Dateiart')).toHaveValue('xlsx')
  await page.getByTestId('export-complete').check()
  const load = page.getByRole('button', { name: 'Herunterladen', exact: true })
  await expect(load).toBeEnabled()
  const table = await saved(page, load)
  expect(table.name).toMatch(/^Emotionsstudie_2026_Probanden_\d{4}-\d\d-\d\d_\d{4}\.xlsx$/)
  expect(fs.readFileSync(table.path).subarray(0, 2).toString()).toBe('PK')
  await expect(page.getByTestId('export-done')).toContainText(table.name)

  await page.getByLabel('Dateiart').selectOption('semicolon')
  await expect(page.getByTestId('export-done')).toHaveCount(0)
  const explained = await saved(page, page.getByTestId('export-codebook'))
  expect(explained.name).toMatch(/^Emotionsstudie_2026_Probanden_Erklaerung_/)
  const text = fs.readFileSync(explained.path, 'utf-8')
  expect(text).toContain('Spalte;Bedeutung;Formular;Frage;Art der Antwort;Mögliche Werte;Leeres Feld')
  expect(text).toContain('true = ja, false = nein')

  await page.goto('/sessions/list')
  await page.goto(`/sessions/export?event=${demo.event}`)
  await expect(page.getByRole('radio', { name: /Tabelle je Sitzung/ })).toBeChecked()
  const last = page.getByTestId('export-last')
  await expect(last).toContainText('Tabelle je Proband')
  await expect(last).toContainText('Nur abgeschlossene Sitzungen')
  await last.getByRole('button').click()
  await expect(page.getByRole('radio', { name: /Tabelle je Proband/ })).toBeChecked()
  await expect(page.getByLabel('Dateiart')).toHaveValue('xlsx')
  await expect(page.getByTestId('export-complete')).toBeChecked()
  await expect(last).toHaveCount(0)
})

test('BIDS says what it is for and can leave out the original files', async ({ page }) => {
  await page.goto(`/sessions/export?event=${demo.event}`)
  await expect(page.getByTestId('export-leave-out')).toHaveCount(0)
  await page.getByText('BIDS (EEG-Standard)').click()
  await expect(page.getByLabel('Dateiart')).toHaveCount(0)
  await expect(page.getByTestId('export-codebook')).toHaveCount(0)
  const asked = page.waitForRequest(request => request.url().includes('export/sessions') && request.url().includes('originals=0'))
  await page.getByTestId('export-leave-out').check()
  await asked
  await expect(page.getByText('Die Originale bleiben in der App')).toBeVisible()
  const result = await checkPage(page, '/sessions/export')
  expect(result.problems).toEqual([])
})
