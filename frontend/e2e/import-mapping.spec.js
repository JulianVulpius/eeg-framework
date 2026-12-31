import { expect, test } from '@playwright/test'
import { api, demoIds, QUIET_TUTORIAL } from './helpers.mjs'

const pictures = process.env.EEG_E2E_PICTURES
const look = async (page, name, width = 1366) => {
  if (!pictures) return
  await page.setViewportSize({ width, height: 1500 })
  await page.waitForTimeout(600)
  await page.screenshot({ path: `${pictures}/${name}.png` })
  await page.setViewportSize({ width: 1400, height: 900 })
}
const table = (name, text) => ({ name, mimeType: 'text/csv', buffer: Buffer.from(text) })
const check = (page) => page.getByRole('button', { name: 'Prüfen', exact: true }).click()

let demo

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
  demo = await demoIds(page)
})

test('a list with other column names is assigned in the app, imported and taken back', async ({ page }) => {
  const list = table('meine liste.csv', 'Laufnr;Geschl.;Lieblingsfarbe\nIMP-1;w;rot\nIMP-2;x;blau\nIMP-3;rot;gelb\n')
  await page.goto('/sessions/import')
  await page.locator('#import-file').setInputFiles(list)
  await check(page)
  const mapping = page.getByTestId('column-mapping')
  await expect(mapping).toBeVisible()
  await expect(mapping).toContainText('IMP-1')
  await look(page, 'zuordnen')
  await mapping.getByLabel('Bedeutung von Laufnr').selectOption({ label: 'Kennung des Probanden' })
  await mapping.getByTestId('mapping-check').click()
  await expect(page.getByText('2 werden übernommen')).toBeVisible()
  await expect(page.getByTestId('column-mapping')).toBeVisible()
  await look(page, 'geprueft')

  const waiting = page.waitForEvent('download')
  await page.getByTestId('import-failed-rows').click()
  const file = await waiting
  expect(file.suggestedFilename()).toBe('meine liste_Fehlerzeilen.csv')

  await page.getByRole('button', { name: 'Importieren (2 Zeilen)' }).click()
  await expect(page.getByRole('heading', { name: /Import abgeschlossen/ })).toBeVisible()
  await look(page, 'importiert')
  await page.getByTestId('import-undo').click()
  await page.getByRole('dialog').getByRole('button', { name: 'Import zurücknehmen' }).click()
  await expect(page.getByTestId('import-undone')).toContainText('zurückgenommen')
  const people = await api(page, 'GET', '/api/subjects/')
  expect(people.filter(person => person.identifier.startsWith('IMP-'))).toEqual([])

  await page.locator('#import-file').setInputFiles(list)
  await check(page)
  await expect(page.getByText('2 werden übernommen')).toBeVisible()
  await expect(page.getByText('Die Zuordnung vom letzten Mal ist schon eingestellt.')).toHaveCount(1)
})

test('a survey with other wording is assigned to the questions and one appointment', async ({ page }) => {
  await page.goto(`/sessions/import?kind=answers&event=${demo.event}`)
  await page.locator('#import-file').setInputFiles(table('umfrage.csv', 'Zeitstempel,Ihr Code,Wie geht es Ihnen?\n1.1.2026,P-001,3\n1.1.2026,P-002,4\n'))
  await check(page)
  const mapping = page.getByTestId('column-mapping')
  await expect(mapping.getByLabel('Bedeutung von Ihr Code')).toHaveValue('subject')
  await look(page, 'umfrage')
  await look(page, 'umfrage-tablet', 800)
  const question = mapping.getByLabel('Bedeutung von Wie geht es Ihnen?')
  const scale = await question.locator('optgroup option').filter({ hasText: /./ }).evaluateAll(options => options.map(option => option.value))
  expect(scale.length).toBeGreaterThan(8)
  await expect(page.locator('#mapping-phase option')).not.toHaveCount(1)
})

test('overwriting shows the old value next to the new one before anything is saved', async ({ page }) => {
  const made = await api(page, 'POST', '/api/subjects/', { identifier: 'IMP-9', gender: 'M' })
  await page.goto('/sessions/import?kind=subjects')
  await page.locator('#import-mode').selectOption('overwrite')
  await page.locator('#import-file').setInputFiles(table('liste.csv', 'Kennung;Geschlecht\nIMP-9;w\nIMP-10;w\n'))
  await check(page)
  await expect(page.getByTestId('import-replaced')).toContainText('1 vorhandener Wert wird ersetzt')
  await page.getByLabel('nur Zeilen, die etwas ersetzen').check()
  await expect(page.locator('.import-card tbody tr')).toHaveCount(1)
  await page.getByRole('button', { name: 'Werte der Zeile 2 anzeigen' }).click()
  await expect(page.locator('.values-table')).toContainText('Geschlecht')
  await expect(page.locator('.values-table tbody tr td')).toHaveText(['Geschlecht', 'Männlich', 'Weiblich'])
  await look(page, 'altneu')
  await api(page, 'DELETE', `/api/subjects/${made.id}/`)
})

test('the dialog for adding subjects leads to the import with the study chosen', async ({ page }) => {
  await page.goto(`/events/${demo.event}?tab=subjects`)
  await page.getByTestId('subjects-add').click()
  await look(page, 'hinzufuegen')
  await page.getByTestId('add-subjects-import').click()
  await expect(page.locator('#import-event')).toHaveValue(String(demo.event))
  await expect(page.getByRole('tab', { selected: true })).toContainText('Probanden')
})

test('a file dropped on the field is taken like a chosen one', async ({ page }) => {
  await page.goto('/sessions/import?kind=subjects')
  const dropped = await page.evaluateHandle(() => {
    const data = new DataTransfer()
    data.items.add(new File(['Kennung\nIMP-20\n'], 'gezogen.csv', { type: 'text/csv' }))
    return data
  })
  await page.getByTestId('file-field').dispatchEvent('drop', { dataTransfer: dropped })
  await expect(page.getByTestId('file-field-names')).toHaveText('gezogen.csv')
  await check(page)
  await expect(page.getByText('1 wird übernommen')).toBeVisible()
})
