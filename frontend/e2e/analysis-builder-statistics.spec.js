import fs from 'node:fs'
import { expect, test } from '@playwright/test'
import { api, QUIET_TUTORIAL } from './helpers.mjs'

const CTRL = [4.17, 5.58, 5.18, 6.11, 4.50, 4.61, 5.17, 4.53, 5.33, 5.14]
const TRT1 = [4.81, 4.17, 4.41, 3.59, 5.87, 3.83, 6.03, 4.89, 4.32, 4.69]
const TRT2 = [6.31, 5.12, 5.54, 5.50, 5.37, 5.29, 4.92, 6.15, 5.80, 5.26]
const SLEEP_A = [0.7, -1.6, -0.2, -1.2, -0.1, 3.4, 3.7, 0.8, 0.0, 2.0]
const SLEEP_B = [1.9, 0.8, 1.1, 0.1, -0.1, 4.4, 5.5, 1.6, 4.6, 3.4]

const tableSource = (columns, rows) => ({ id: 'a', type: 'source', kind: 'addon', data: { columns, rows } })
const plants = () => tableSource(
  [{ key: 'subject', label: 'Pflanze', type: 'text' }, { key: 'group', label: 'Behandlung', type: 'text' }, { key: 'weight', label: 'Gewicht', type: 'number' }],
  [...CTRL.map((weight, i) => ({ subject: `c${i}`, group: 'Kontrolle', weight })), ...TRT1.map((weight, i) => ({ subject: `a${i}`, group: 'Dünger 1', weight })),
    ...TRT2.map((weight, i) => ({ subject: `b${i}`, group: 'Dünger 2', weight }))])
const sleepLong = () => tableSource(
  [{ key: 'subject', label: 'Proband', type: 'text' }, { key: 'medicine', label: 'Mittel', type: 'text' }, { key: 'extra', label: 'Mehr Schlaf', type: 'number' }],
  [...SLEEP_A.map((extra, i) => ({ subject: `P${i + 1}`, medicine: 'A', extra })), ...SLEEP_B.map((extra, i) => ({ subject: `P${i + 1}`, medicine: 'B', extra }))])

const created = []
const cleanup = []
const make = async (page, name, steps) => {
  const recipe = await api(page, 'POST', '/api/analysis/recipes/', { name: `Lernpfad: ${name} ${Date.now()}`, steps })
  created.push(recipe.id)
  return recipe
}
const saved = async (download) => fs.readFileSync(await download.path())
const addBlock = async (page, type) => {
  await page.getByTestId('builder-add').click()
  await page.getByTestId('builder-palette').locator(`[data-block="${type}"]`).click()
}

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test.afterAll(async ({ browser }) => {
  const page = await browser.newPage({ storageState: 'e2e/.auth/admin.json' })
  await page.goto('/')
  for (const id of created) await api(page, 'DELETE', `/api/analysis/recipes/${id}/`).catch(() => {})
  for (const url of cleanup) await api(page, 'DELETE', url).catch(() => {})
  await api(page, 'DELETE', '/api/tutorial/learning/').catch(() => {})
  await page.close()
})

test('builder: error bars, a histogram, ANOVA with the numbers of R, and all of it in the report', async ({ page }) => {
  await page.goto('/')
  const recipe = await make(page, 'Pflanzen', [plants(),
    { id: 'b', type: 'chart', kind: 'means', x: 'group', y: 'weight', series: '', error: 'ci' },
    { id: 'c', type: 'chart', kind: 'hist', x: '', y: 'weight', series: '', bins: '' },
    { id: 'd', type: 'test', kind: 'anova', value: 'weight', group: 'group' },
    { id: 'e', type: 'compute', kind: 'rank', columns: ['weight'], by: ['group'], direction: 'desc', name: '' }])
  await page.goto(`/sessions/analysis/builder/${recipe.id}`)

  const means = page.getByTestId('builder-step-1')
  await expect(means.getByTestId('builder-means')).toBeVisible()
  await expect(means.getByTestId('builder-means').locator('circle.mean')).toHaveCount(3)
  await expect(means.locator('.chart-table summary')).toContainText('95-%-Konfidenzintervall')
  await expect(means.locator('.chart-table')).toContainText('5,032')
  await expect(means.locator('.chart-table')).toContainText('4,615')
  await means.getByTestId('builder-chart-error').selectOption('se')
  await expect(means.locator('.chart-table summary')).toContainText('Standardfehler')
  await expect(means.locator('.chart-table')).toContainText('0,184')
  const [picture] = await Promise.all([page.waitForEvent('download'), means.getByTestId('chart-save').click()])
  expect(picture.suggestedFilename()).toBe('Mittelwerte mit Fehlerbalken - Gewicht - Behandlung.png')
  expect((await saved(picture)).subarray(1, 4).toString()).toBe('PNG')

  const hist = page.getByTestId('builder-step-2')
  await expect(hist.locator('[data-testid="builder-chart"][data-kind="hist"] canvas')).toBeVisible()
  await expect(hist.getByTestId('builder-chart-x')).toHaveCount(0)

  const anova = page.getByTestId('builder-step-3').getByTestId('builder-test-result')
  await expect(anova.locator('.test-sentence')).toContainText('F(2; 27) = 4,85; p = 0,016; η² = 0,264')
  await expect(anova.locator('.test-verdict')).toContainText('Mindestens eine weicht von den anderen ab')
  await expect(page.getByTestId('builder-step-3').locator('.warnings')).toContainText('Post-hoc-Test')
  await expect(page.getByTestId('builder-step-3').getByTestId('builder-test-a')).toHaveCount(0)

  const rank = page.getByTestId('builder-step-4')
  await expect(rank.locator('thead')).toContainText('# (Gewicht)')
  await expect(rank.locator('tbody tr').first()).toHaveText(/4,17\s*10$/)

  const [report] = await Promise.all([page.waitForEvent('download'), page.getByTestId('builder-report').click()])
  const html = (await saved(report)).toString('utf8')
  expect(html).toContain('F(2; 27) = 4,85; p = 0,016')
  expect(html).toContain('Was zeigen die Balken: ± 1 Standardfehler')
  expect(html).toContain('Welcher Wert bekommt Rang 1: der größte')
  expect((html.match(/<img src="data:image\/png;base64,/g) || []).length).toBe(2)
  expect(html).not.toMatch(/<script|<link|(src|href)="(?!data:)/i)
})

test('builder: from long to wide by clicking, then Wilcoxon; a reference per person; new names', async ({ page }) => {
  await page.goto('/')
  const recipe = await make(page, 'Schlaf breit', [sleepLong()])
  await page.goto(`/sessions/analysis/builder/${recipe.id}`)

  await addBlock(page, 'reshape')
  const wide = page.getByTestId('builder-step-1')
  await expect(wide.getByTestId('builder-error')).toContainText('Bitte eine Spalte wählen')
  await wide.getByTestId('builder-reshape-names').selectOption({ label: 'Mittel' })
  await wide.getByTestId('builder-reshape-value').selectOption({ label: 'Mehr Schlaf' })
  await wide.getByLabel('Proband', { exact: true }).check()
  await expect(wide.locator('thead th')).toHaveText(['Proband', 'A', 'B'])
  await expect(wide.locator('.step-result')).toContainText('10')

  await addBlock(page, 'test')
  const test2 = page.getByTestId('builder-step-2')
  await test2.getByTestId('builder-test-kind').selectOption('wilcoxon')
  await test2.getByTestId('builder-test-first').selectOption({ label: 'A' })
  await test2.getByTestId('builder-test-second').selectOption({ label: 'B' })
  await expect(test2.getByTestId('builder-test-result').locator('.test-sentence')).toContainText('W = 0; p = 0,009; r (rangbiserial) = -1')
  await expect(test2.locator('.warnings')).toContainText('Paare mit der Differenz 0: 1.')
  await expect(test2.locator('.warnings')).toContainText('genähert')

  await test2.getByTestId('builder-test-kind').selectOption('paired')
  await expect(test2.getByTestId('builder-test-result').locator('.test-sentence')).toContainText('t(9) = -4,06; p = 0,003')

  await addBlock(page, 'columns')
  const columns = page.getByTestId('builder-step-3')
  await columns.getByLabel('A', { exact: true }).check()
  await columns.getByLabel('Proband', { exact: true }).check()
  await columns.getByTestId('builder-rename').locator('summary').click()
  await columns.getByTestId('builder-rename').getByLabel('A', { exact: true }).fill('Mittel A (h)')
  await expect(columns.locator('thead th')).toHaveText(['Proband', 'Mittel A (h)'])
  await expect(page.getByTestId('builder-save-state')).toHaveText(/Gespeichert/)
  const [csv] = await Promise.all([page.waitForEvent('download'), page.getByTestId('builder-csv').click()])
  expect((await saved(csv)).toString('utf8')).toContain('Proband;Mittel A (h)')
})

test('builder: the single values of an add-on become rows; agreement per person, then one group against 0', async ({ page }) => {
  const alpha = [[0.21, 0.25, 0.24, 0.31, 0.35], [0.30, 0.28, 0.33, 0.36, 0.41], [0.18, 0.22, 0.21, 0.20, 0.27], [0.40, 0.38, 0.45, 0.47, 0.52],
    [0.26, 0.31, 0.29, 0.30, 0.28], [0.33, 0.35, 0.39, 0.38, 0.44]]
  const rows = alpha.map((values, p) => ({ subject: `P${p + 1}`,
    list: JSON.stringify(values.map((value, i) => ({ stimulus: `Lied ${'ABCDE'[i]}`, rating: 3 + i, rank: 5 - i, alpha: value }))) }))
  await page.goto('/')
  const recipe = await make(page, 'Einzelwerte', [tableSource(
    [{ key: 'subject', label: 'Proband', type: 'text' }, { key: 'list', label: 'Reize: Einzelwerte', type: 'text' }], rows)])
  await page.goto(`/sessions/analysis/builder/${recipe.id}`)

  await addBlock(page, 'reshape')
  const unpack = page.getByTestId('builder-step-1')
  await unpack.getByTestId('builder-reshape-kind').selectOption('unpack')
  expect((await unpack.getByTestId('builder-reshape-list').locator('option').allTextContents()).slice(1)).toEqual(['Reize: Einzelwerte'])
  await unpack.getByTestId('builder-reshape-list').selectOption({ label: 'Reize: Einzelwerte' })
  await expect(unpack.locator('thead th')).toHaveText(['Proband', 'Nr.', 'stimulus', 'rating', 'rank', 'alpha'])
  await expect(unpack.locator('.step-result')).toContainText('Zeilen: 30')

  await addBlock(page, 'summarize')
  const per = page.getByTestId('builder-step-2')
  await per.getByTestId('builder-value').selectOption({ label: 'rating' })
  await per.getByTestId('builder-with').selectOption({ label: 'alpha' })
  await per.getByLabel('Proband', { exact: true }).check()
  await expect(per.locator('thead th')).toHaveText(['Proband', 'n', 'r (Korrelation)', 'ρ (Spearman)', 'τ (Kendall)'])
  expect(await per.locator('thead th').nth(3).evaluate(node => getComputedStyle(node).textTransform)).toBe('none')
  await expect(per.locator('tbody tr')).toHaveCount(6)
  await expect(per.locator('tbody tr').first()).toContainText('0,900')

  await addBlock(page, 'test')
  const test3 = page.getByTestId('builder-step-3')
  await test3.getByTestId('builder-test-kind').selectOption('onesample')
  await test3.getByTestId('builder-test-value').selectOption({ label: 'ρ (Spearman)' })
  await expect(test3.getByTestId('builder-test-mu')).toHaveValue('0')
  const sentence = test3.getByTestId('builder-test-result').locator('.test-sentence')
  await expect(sentence).toContainText('(n = 6), verglichen mit 0')
  await expect(sentence).toContainText('t(5) = ')
  await expect(test3.locator('.warnings')).toContainText('Nur 6 Werte')
  await expect(page.getByTestId('builder-save-state')).toHaveText(/Gespeichert/)
})

test('ready tasks: one click makes a component of a task; its markers and settings are there', async ({ page }) => {
  await page.goto('/events/components')
  await page.getByTestId('template-open').click()
  const grid = page.getByTestId('task-grid')
  await expect(grid.locator('.task-row')).toHaveCount(8)
  const card = grid.locator('[data-task="rest_eeg"]')
  await expect(card).toContainText('Marker 21, 22, 29')
  await expect(grid.locator('[data-task="stimulus_block"]')).toContainText('braucht Bilder oder Töne')
  if (!(await card.getByText('schon da').isVisible())) {
    await page.getByTestId('task-add-rest_eeg').click()
    await expect(page.getByText(/steht jetzt unter „Bausteine“/)).toBeVisible()
  }
  await expect(card.getByText('schon da')).toBeVisible()
  await expect(page.getByTestId('task-add-rest_eeg')).toHaveCount(0)

  const components = await api(page, 'GET', '/api/components/')
  const made = components.find(component => component.name === 'Vorlage: Ruhe-EEG (Augen auf / Augen zu)')
  cleanup.push(`/api/components/${made.id}/`)
  expect(made.parameter.manifest.triggers.map(trigger => trigger.code)).toEqual(['21', '22', '29'])
  expect(made.parameter.settings).toEqual({ seconds: 60, repeats: 2, first: 'Augen auf', tone: true, countdown: 5 })
  expect(made.parameter.warnings).toEqual([])
  expect(made.parameter.metadata_group_id).toBeTruthy()
  await page.reload()
  await page.getByTestId('template-open').click()
  await expect(page.getByTestId('task-grid').locator('[data-task="rest_eeg"]').getByText('schon da')).toBeVisible()
})

test('a scale from 0 to 100 is a slider: no answer until it is moved', async ({ page }) => {
  await page.goto('/')
  const question = await api(page, 'POST', '/api/metadata/definitions/', { name: `E2E Anspannung ${Date.now()}`, expected_data_type: 'SCALE', min_value: 0,
    max_value: 100, scale_min_label: 'gar nicht', scale_max_label: 'extrem' })
  cleanup.push(`/api/metadata/definitions/${question.id}/`)
  await page.goto('/metadata/definitions')
  await page.locator('tr', { hasText: question.name }).locator('.btn-icon').first().click()
  const slider = page.getByTestId('scale-slider')
  await expect(slider).toBeVisible()
  await expect(slider).toContainText('gar nicht')
  await expect(slider.locator('output')).toHaveText('-')
  await expect(slider).toContainText('Bitte den Regler bewegen oder anklicken')
  await slider.locator('input[type=range]').focus()
  await page.keyboard.press('ArrowRight')
  await expect(slider.locator('output')).toHaveText('51')
  await expect(slider).not.toContainText('Bitte den Regler bewegen')
  await expect(page.locator('.modal, [role="dialog"]').first()).toContainText('ab 12 Punkten')
})

const openExample = async (page, template, name) => {
  await page.goto('/sessions/analysis/builder')
  await page.getByTestId('builder-new').click()
  await page.locator(`[data-template="${template}"]`).click()
  await page.getByTestId('builder-name').fill(`${name} ${Date.now()}`)
  await page.getByTestId('builder-create').click()
  await expect(page).toHaveURL(/\/sessions\/analysis\/builder\/\d+$/)
}

test('the example with alpha while the eyes are closed - a resting measurement, averaged, reshaped and tested', async ({ page }) => {
  await openExample(page, 'practice_alpha', 'Lernpfad: Alpha')
  await page.getByTestId('builder-test-first').selectOption({ label: 'Augen auf' })
  await page.getByTestId('builder-test-second').selectOption({ label: 'Augen zu' })
  await expect(page.getByTestId('builder-test-result').locator('.test-sentence')).toContainText('t(11) = -5,52; p < 0,001; d_z = -1,59')
  await expect(page.getByTestId('builder-means').locator('circle.mean')).toHaveCount(2)
  await expect(page.locator('.builder-step[data-type="source"] .warnings')).toContainText('Übungsdaten')
})

test('the example "Reize vergleichen" - all points look like a relationship, the test across the people leaves it open', async ({ page }) => {
  await openExample(page, 'practice_stimuli', 'Lernpfad: Reize')
  await page.getByTestId('builder-test-value').selectOption({ label: 'ρ (Spearman)' })
  const scatter = page.locator('.builder-step[data-type="chart"]')
  await expect(scatter.locator('.chart-table')).toContainText('0,313')
  await expect(scatter.locator('.chart-table')).toContainText('0,027')
  await expect(scatter.locator('.warnings li')).toHaveCount(2)
  await expect(scatter.locator('.warnings .warning-text')).toHaveText([/^Derselbe Proband steht in mehreren Zeilen/])
  const sentence = page.getByTestId('builder-test-result').locator('.test-sentence')
  await expect(sentence).toContainText('Mittelwert 0,38 (n = 10), verglichen mit 0')
  await expect(sentence).toContainText('t(9) = 1,86; p = 0,096')
  await expect(page.getByTestId('builder-test-result').locator('.test-verdict')).toContainText('nicht statistisch signifikant')
})

test('ready experiments: "From a template" on the appointments page makes the whole appointment', async ({ page }) => {
  await page.goto('/events/page-groups')
  await page.getByTestId('template-open').click()
  const grid = page.getByTestId('experiment-grid')
  const card = grid.locator('[data-experiment="alpha_eyes"]')
  await expect(card).toContainText('Termin mit 5 Seiten · Aufgabe: Ruhe-EEG (Augen auf / Augen zu)')
  await page.getByTestId('experiment-add-alpha_eyes').click()
  await expect(card.getByText('schon da')).toBeVisible()
  await page.locator('.template-picker .modal-close-x').click()
  const name = 'Vorlage: Experiment Alpha bei geschlossenen Augen'
  await expect(page.locator('.data-table')).toContainText(name)
  await page.goto('/events/components')
  await page.getByTestId('template-open').click()
  await expect(page.getByTestId('task-grid').locator('[data-task="rest_eeg"]').getByText('schon da')).toBeVisible()
  await page.goto('/metadata/groups')
  await page.getByTestId('template-open').click()
  await expect(page.locator('[data-pack="mood"]').getByText('schon da')).toBeVisible()

  const appointment = (await api(page, 'GET', '/api/page-groups/')).find(entry => entry.name === name)
  cleanup.push(`/api/page-groups/${appointment.id}/`)
  for (const page_ of (await api(page, 'GET', '/api/pages/')).filter(entry => entry.name.startsWith(name))) cleanup.push(`/api/pages/${page_.id}/`)
  for (const component of (await api(page, 'GET', '/api/components/')).filter(entry => entry.name.startsWith(name) || entry.name === 'Vorlage: Ruhe-EEG (Augen auf / Augen zu)')) {
    cleanup.push(`/api/components/${component.id}/`)
  }
})
