import fs from 'node:fs'
import { expect, test } from '@playwright/test'
import { api, QUIET_TUTORIAL } from './helpers.mjs'

const SLEEP_A = [0.7, -1.6, -0.2, -1.2, -0.1, 3.4, 3.7, 0.8, 0.0, 2.0]
const SLEEP_B = [1.9, 0.8, 1.1, 0.1, -0.1, 4.4, 5.5, 1.6, 4.6, 3.4]
const AGES = [21, 34, 25, 41, 29, 23, 38, 27, 45, 31]

const tableSource = (columns, rows) => ({ id: 'a', type: 'source', kind: 'addon', data: { columns, rows } })
const sleepLong = () => tableSource(
  [{ key: 'subject', label: 'Proband', type: 'text' }, { key: 'medicine', label: 'Mittel', type: 'text' }, { key: 'age', label: 'Alter', type: 'number' },
    { key: 'extra', label: 'Mehr Schlaf', type: 'number' }],
  [...SLEEP_A.map((extra, i) => ({ subject: `P${i + 1}`, medicine: 'A', age: AGES[i], extra })),
    ...SLEEP_B.map((extra, i) => ({ subject: `P${i + 11}`, medicine: 'B', age: AGES[i] + 1, extra }))])
const created = []
const make = async (page, name, steps) => {
  const recipe = await api(page, 'POST', '/api/analysis/recipes/', { name: `Lernpfad: ${name} ${Date.now()}`, steps })
  created.push(recipe.id)
  return recipe
}
const saved = async (download) => fs.readFileSync(await download.path())

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test.afterAll(async ({ browser }) => {
  const page = await browser.newPage({ storageState: 'e2e/.auth/admin.json' })
  await page.goto('/')
  for (const id of created) await api(page, 'DELETE', `/api/analysis/recipes/${id}/`).catch(() => {})
  await api(page, 'DELETE', '/api/tutorial/learning/')
  await page.close()
})

test('builder: scatter plot with correlation, a t test with the numbers of R, pictures and the report', async ({ page }) => {
  await page.goto('/')
  const recipe = await make(page, 'Schlaf', [sleepLong(),
    { id: 'b', type: 'chart', kind: 'scatter', x: 'age', y: 'extra', series: '' },
    { id: 'c', type: 'test', kind: 'welch', value: 'extra', group: 'medicine', a: '', b: '' },
    { id: 'd', type: 'chart', kind: 'box', x: 'medicine', y: 'extra', series: '' }])
  await page.goto(`/sessions/analysis/builder/${recipe.id}`)

  const scatter = page.getByTestId('builder-step-1')
  await expect(scatter.locator('[data-testid="builder-chart"][data-kind="scatter"] canvas')).toBeVisible()
  await expect(scatter.locator('.chart-table')).toContainText('r (Korrelation)')
  await expect(scatter.locator('.chart-table')).toContainText('20')
  expect((await scatter.getByTestId('builder-chart-x').locator('option').allTextContents()).slice(1)).toEqual(['Alter', 'Mehr Schlaf'])
  const [picture] = await Promise.all([page.waitForEvent('download'), scatter.getByTestId('chart-save').click()])
  expect(picture.suggestedFilename()).toBe('Diagramm - Mehr Schlaf - Alter.png')
  expect((await saved(picture)).subarray(1, 4).toString()).toBe('PNG')

  const result = page.getByTestId('builder-step-2').getByTestId('builder-test-result')
  await expect(result.locator('.test-sentence')).toContainText('t(17,78) = -1,86; p = 0,079; d = -0,83')
  await expect(result.locator('.test-sentence')).toContainText('A im Mittel 0,75 (n = 10), B im Mittel 2,33 (n = 10)')
  await expect(result.locator('.test-verdict')).toContainText('nicht statistisch signifikant')
  await expect(result.locator('.test-verdict')).toContainText('groß')
  await expect(page.getByTestId('builder-step-2').locator('.warnings li')).toHaveText([/enthält 2 Tests/])

  const box = page.getByTestId('builder-step-3')
  await expect(box.getByTestId('builder-boxplot')).toBeVisible()
  const [boxPicture] = await Promise.all([page.waitForEvent('download'), box.getByTestId('chart-save').click()])
  expect(boxPicture.suggestedFilename()).toMatch(/^Boxplot .*Mehr Schlaf - Mittel\.png$/)
  const png = await saved(boxPicture)
  expect(png.subarray(1, 4).toString()).toBe('PNG')
  expect(png.length).toBeGreaterThan(3000)

  await page.getByTestId('builder-add').click()
  await page.getByTestId('builder-palette').locator('[data-block="test"]').click()
  const second = page.getByTestId('builder-step-4')
  await second.getByTestId('builder-test-kind').selectOption('paired')
  await expect(second.getByTestId('builder-error')).toContainText('Bitte eine Spalte wählen')
  await second.getByTestId('builder-test-first').selectOption({ label: 'Alter' })
  await second.getByTestId('builder-test-second').selectOption({ label: 'Mehr Schlaf' })
  await expect(second.getByTestId('builder-test-result')).toContainText('Paare')
  await expect(second.locator('.warnings')).toContainText('enthält 3 Tests')
  await expect(page.getByTestId('builder-step-2').locator('.warnings')).toContainText('enthält 3 Tests')
  await expect(page.getByTestId('builder-save-state')).toHaveText(/Gespeichert/)

  const [report] = await Promise.all([page.waitForEvent('download'), page.getByTestId('builder-report').click()])
  expect(report.suggestedFilename()).toMatch(/^Lernpfad - Schlaf \d+\.html$/)
  const html = (await saved(report)).toString('utf8')
  expect(html).toContain('<html lang="de">')
  expect(html).toContain('t(17,78) = -1,86; p = 0,079; d = -0,83')
  expect(html).toContain('Was wird verglichen: Zwei Gruppen verschiedener Personen (Welch-t-Test)')
  expect(html).toContain('x: Alter · y: Mehr Schlaf')
  expect((html.match(/<img src="data:image\/png;base64,/g) || []).length).toBe(2)
  expect(html).toContain('Ergebnis: die letzte Tabelle')
  expect(html).not.toMatch(/<script|<link|(src|href)="(?!data:)/i)

  await page.evaluate(() => localStorage.setItem('ui-theme', 'dark'))
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await expect(box.getByTestId('builder-boxplot')).toBeVisible()
  const looks = (base64) => page.evaluate(async (data) => {
    const image = new Image()
    image.src = `data:image/png;base64,${data}`
    await image.decode()
    const canvas = document.createElement('canvas')
    canvas.width = image.width
    canvas.height = image.height
    const context = canvas.getContext('2d')
    context.drawImage(image, 0, 0)
    const pixels = context.getImageData(0, 0, image.width, image.height).data
    let darkest = 255
    for (let i = 0; i < pixels.length; i += 4) darkest = Math.min(darkest, (pixels[i] + pixels[i + 1] + pixels[i + 2]) / 3)
    return { corner: [pixels[0], pixels[1], pixels[2]], darkest }
  }, base64)
  for (const step of [scatter, box]) {
    const [dark] = await Promise.all([page.waitForEvent('download'), step.getByTestId('chart-save').click()])
    const picture = await looks((await saved(dark)).toString('base64'))
    expect(picture.corner, 'a saved picture has a white background in the dark theme too').toEqual([255, 255, 255])
    expect(picture.darkest, 'and dark writing on it').toBeLessThan(150)
  }
  await expect(scatter.locator('[data-testid="builder-chart"]')).not.toHaveAttribute('data-force-theme', 'light')
  const [darkReport] = await Promise.all([page.waitForEvent('download'), page.getByTestId('builder-report').click()])
  const darkHtml = (await saved(darkReport)).toString('utf8')
  const first = /<img src="data:image\/png;base64,([^"]+)"/.exec(darkHtml)[1]
  expect((await looks(first)).corner).toEqual([255, 255, 255])
  await page.evaluate(() => localStorage.setItem('ui-theme', 'light'))
})

test('builder: the result of another saved analysis is joined; one level only', async ({ page }) => {
  await page.goto('/')
  const pulse = await make(page, 'Puls pro Person', [
    tableSource([{ key: 'subject', label: 'Proband', type: 'text' }, { key: 'pulse', label: 'Puls', type: 'number' }],
      [{ subject: 'P1', pulse: 61 }, { subject: 'P1', pulse: 65 }, { subject: 'P2', pulse: 72 }, { subject: 'P3', pulse: 80 }]),
    { id: 'b', type: 'summarize', by: ['subject'], value: 'pulse', count: false }])
  const answers = await make(page, 'Antworten', [
    tableSource([{ key: 'subject', label: 'Proband', type: 'text' }, { key: 'mood', label: 'Stimmung', type: 'number' }],
      [{ subject: 'P1', mood: 4 }, { subject: 'P2', mood: 2 }, { subject: 'P4', mood: 5 }]),
    { id: 'b', type: 'join', kind: 'analysis', recipe: '' }])
  await page.goto(`/sessions/analysis/builder/${answers.id}`)
  const join = page.getByTestId('builder-step-1')
  await expect(join.getByTestId('builder-error')).toContainText('Bitte wählen, welche Analyse dazukommt')
  await expect(join.getByTestId('builder-join-study')).toHaveCount(0)
  await expect(join.getByTestId('builder-join-analysis').locator(`option[value="${answers.id}"]`)).toHaveCount(0)
  await join.getByTestId('builder-join-analysis').selectOption(String(pulse.id))
  await join.getByTestId('builder-join-left-0').selectOption('subject')
  await join.getByTestId('builder-join-right-0').selectOption('subject')
  const preview = join.getByTestId('builder-preview')
  await expect(preview).toContainText('Mittelwert')
  await expect(preview).toContainText('63')
  await expect(join.locator('.warnings')).toContainText('2 von 3 Zeilen haben einen Partner')
  await expect(page.getByTestId('builder-save-state')).toHaveText(/Gespeichert/)

  const third = await make(page, 'Dritte', [
    tableSource([{ key: 'subject', label: 'Proband', type: 'text' }, { key: 'x', label: 'X', type: 'number' }], [{ subject: 'P1', x: 1 }]),
    { id: 'b', type: 'join', kind: 'analysis', recipe: String(answers.id), on: [{ left: 'subject', right: 'subject' }] }])
  await page.goto(`/sessions/analysis/builder/${third.id}`)
  await expect(page.getByTestId('builder-step-1').getByTestId('builder-error')).toContainText('nur eine Stufe tief')
})

test('guides of the lab: written in the app, read, downloaded, a draft, deleted', async ({ page }) => {
  const title = `E2E Hauben ${Date.now()}`
  await page.goto('/guides')
  await expect(page.getByTestId('guides-list').locator('.guide-card')).toHaveCount(8)
  await page.getByTestId('lab-guide-new').click()
  await expect(page).toHaveURL(/\/guides\/neu$/)
  await expect(page.getByTestId('lab-guide-text')).toHaveValue(/## Wofür ist das\?/)
  await expect(page.getByTestId('lab-guide-preview')).toContainText('Schritt für Schritt')
  await page.getByTestId('lab-guide-save').click()
  await expect(page.getByTestId('lab-guide-problems')).toContainText('Bitte einen Titel eingeben')

  await page.getByTestId('lab-guide-title').fill(title)
  await page.getByTestId('lab-guide-summary').fill('Schrank B 2, zweites Fach')
  await page.getByTestId('lab-guide-text').fill('## Wo?\n\nIm Schrank **B 2**.\n\n<script>window.hacked = 1</script>\n\n1. aufschließen\n2. Haube nehmen')
  const preview = page.getByTestId('lab-guide-preview')
  await expect(preview.locator('h1')).toHaveText(title)
  await expect(preview.locator('strong')).toHaveText('B 2')
  await expect(preview).toContainText('<script>window.hacked = 1</script>')
  expect(await page.evaluate(() => window.hacked)).toBeUndefined()
  await page.getByTestId('lab-guide-save').click()

  await expect(page).toHaveURL(/\/guides\/labor-\d+$/)
  await expect(page.getByTestId('guide-text').locator('h1')).toHaveText(title)
  await expect(page.getByTestId('lab-guide-origin')).toContainText('Diese Anleitung hat Ihr Labor geschrieben')
  const [download] = await Promise.all([page.waitForEvent('download'), page.getByTestId('guide-download').click()])
  expect(download.suggestedFilename()).toBe(`${title}.html`)
  const file = (await saved(download)).toString('utf8')
  expect(file).toContain('Anleitung des Labors')
  expect(file).toContain('&lt;script&gt;window.hacked = 1&lt;/script&gt;')
  expect(file).not.toMatch(/<script|<link|<img/i)

  await page.getByTestId('guide-back').click()
  const card = page.getByTestId('lab-guides-list').locator('.guide-card').filter({ hasText: title })
  await expect(card).toContainText('Schrank B 2, zweites Fach')
  await page.getByTestId('guides-search').fill('aufschließen Haube')
  await expect(page.getByTestId('guides-list').locator('.guide-card')).toHaveCount(0)
  await expect(card).toBeVisible()
  await page.getByTestId('guides-search').fill('')

  await card.getByTestId('guide-open').click()
  await page.getByTestId('lab-guide-edit').click()
  await page.getByTestId('lab-guide-published').uncheck()
  await page.getByTestId('lab-guide-save').click()
  await expect(page.getByTestId('lab-guide-form')).toHaveCount(0)
  await page.getByTestId('guide-back').click()
  await expect(card.getByTestId('lab-guide-draft')).toBeVisible()
  await card.getByTestId('guide-open').click()
  await page.getByTestId('lab-guide-edit').click()
  await page.getByTestId('lab-guide-delete').click()
  await page.getByRole('dialog').getByRole('button', { name: /Löschen|Bestätigen|Ja/ }).last().click()
  await expect(page).toHaveURL(/\/guides$/)
  await expect(page.getByTestId('lab-guides-list').locator('.guide-card').filter({ hasText: title })).toHaveCount(0)
})

test('the example that joins questionnaire and measurement - practice data, joined, drawn and tested', async ({ page }) => {
  await page.goto('/sessions/analysis/builder')
  await page.getByTestId('builder-new').click()
  await page.locator('[data-template="practice_join"]').click()
  await page.getByTestId('builder-name').fill(`Lernpfad: Verbinden ${Date.now()}`)
  await page.getByTestId('builder-create').click()
  await expect(page).toHaveURL(/\/sessions\/analysis\/builder\/\d+$/)
  await page.getByTestId('builder-test-value').selectOption({ label: 'Puls bei der Aufgabe' })

  await expect(page.getByTestId('builder-step-0').locator('.warnings')).toContainText('Übungsdaten. Sie sind erfunden')
  await expect(page.getByTestId('builder-step-1').locator('.warnings')).toContainText('20 von 20 Zeilen haben einen Partner')
  await expect(page.getByTestId('builder-step-2').locator('.chart-table')).toContainText('0,705')
  await expect(page.getByTestId('builder-step-3').getByTestId('builder-boxplot')).toBeVisible()
  await expect(page.getByTestId('builder-step-4').locator('.test-sentence')).toContainText('t(17,49) = -2,60; p = 0,018')
  await expect(page.getByTestId('builder-step-4').locator('.test-verdict')).toContainText('statistisch signifikant')
  await expect(page.getByTestId('builder-error')).toHaveCount(0)
  await expect(page.getByTestId('builder-save-state')).toHaveText(/Gespeichert/)
})
