import { expect, test } from '@playwright/test'
import { EMPTY_URL, menuChoice } from './helpers.mjs'

test.use({ baseURL: EMPTY_URL, storageState: { cookies: [], origins: [] }, actionTimeout: 10_000 })

const PASSWORD = 'Erste-Studie-2026!'

test('a new installation: first account, first study, first session, first report - only by clicking', async ({ page }) => {
  test.setTimeout(240_000)
  const errors = []
  page.on('pageerror', (error) => errors.push(String(error)))

  await test.step('the first administrator', async () => {
    await page.goto('/')
    await expect(page.getByRole('heading', { name: 'Ersten Administrator anlegen' })).toBeVisible()
    await page.getByLabel('Benutzername').fill('chefin')
    await page.getByLabel('Passwort *', { exact: true }).fill(PASSWORD)
    await page.getByLabel('Passwort wiederholen').fill(PASSWORD)
    await page.getByRole('button', { name: 'Administrator anlegen' }).click()
    const welcome = page.getByRole('dialog', { name: 'Willkommen, chefin!' })
    await expect(welcome).toBeVisible()
    await Promise.all([
      page.waitForResponse(response => response.url().includes('/api/tutorial/') && response.request().method() === 'PATCH'),
      welcome.getByRole('button', { name: 'Später' }).click()
    ])
    const signpost = page.getByTestId('roadmap')
    await expect(signpost).toContainText('Noch keine Studie')
    const menu = page.getByRole('complementary', { name: 'Hauptmenü' })
    for (const name of ['Präsentation', 'Sitzungen', 'Studien', 'Fragebögen']) {
      await expect(menu).toContainText(name, { ignoreCase: true })
    }
    await signpost.getByTestId('roadmap-experiments').click()
    await expect(page.getByTestId('experiment-grid')).toBeVisible()
  })

  await test.step('a playlist without stimuli says where they come from', async () => {
    await page.goto('/stimuli/playlists')
    await page.locator('[data-tour="crud-add"]').click()
    await expect(page.getByRole('dialog')).toContainText('Noch keine Stimuli')
  })

  await test.step('the two devices the framework is built for are there', async () => {
    await page.goto('/masterdata/device-models')
    await expect(page.locator('tbody tr', { hasText: 'Unicorn Hybrid Black' })).toBeVisible()
    await expect(page.locator('tbody tr', { hasText: 'Smartwatch' })).toBeVisible()
    await expect(page.locator('tbody tr')).toHaveCount(2)
  })

  await test.step('a questionnaire with its first question', async () => {
    await page.goto('/metadata/groups')
    await page.locator('[data-tour="crud-add"]').click()
    const dialog = page.getByRole('dialog', { name: 'Neues Formular' })
    await dialog.getByLabel('Name *').fill('Kurzfragebogen')
    await dialog.getByRole('button', { name: 'Anlegen und Fragen hinzufügen' }).click()
    await expect(page).toHaveURL(/\/metadata\/groups\/\d+$/)
    await menuChoice(page.getByTestId('question-new'), 'type-SCALE')
    const question = page.getByTestId('question-dialog')
    await question.locator('#question-name').fill('Müdigkeit')
    await question.getByTestId('question-save').click()
    await expect(page.locator('[data-question="Müdigkeit"]')).toBeVisible()
    await expect(page.getByTestId('form-preview')).toContainText('Müdigkeit')
  })

  await test.step('the study with its appointment and a device', async () => {
    await page.goto('/events')
    await page.locator('[data-tour="crud-add"]').click()
    const dialog = page.getByRole('dialog', { name: 'Neue Studie' })
    await dialog.getByLabel('Name *').fill('Meine erste Studie')
    await dialog.locator('.btn-primary').click()
    await expect(page.getByRole('heading', { name: 'Meine erste Studie', level: 1 })).toBeVisible()
    const design = page.getByTestId('study-design')
    const field = design.getByTestId('design-add').getByRole('combobox')
    await field.click()
    await field.fill('Erster Termin')
    await design.getByRole('option', { name: /neu anlegen/ }).click()
    await expect(design.locator('[data-group="Alle Probanden"] [data-appointment="Erster Termin"]')).toBeVisible()
    await menuChoice(design.getByTestId('design-add-device'), 'device-1')
    await expect(design.getByTestId('design-device')).toContainText('Unicorn Hybrid Black')
  })

  await test.step('the appointment from top to bottom', async () => {
    await page.getByRole('link', { name: 'Erster Termin' }).click()
    const flow = page.getByTestId('flow-builder')
    await flow.getByTestId('flow-new-page-name').fill('Befragung')
    await flow.getByTestId('flow-new-page').click()
    await menuChoice(flow.getByTestId('flow-new-component'), 'kind-METADATA_FORM')
    const dialog = page.getByTestId('component-dialog')
    await dialog.locator('#component-form').click()
    await dialog.getByRole('option', { name: 'Kurzfragebogen', exact: true }).click()
    await dialog.getByTestId('component-save').click()
    await expect(flow.locator('[data-component="Kurzfragebogen"]')).toBeVisible()
    await expect(flow.getByTestId('flow-preview')).toContainText('Müdigkeit')
    await page.getByTestId('builder-back').click()
    await expect(page.getByTestId('study-design')).toBeVisible()
  })

  await test.step('the first subject and the first session', async () => {
    await page.goto('/sessions/list')
    const main = page.getByRole('main')
    await expect(main.getByRole('combobox', { name: 'Studie', exact: true })).toHaveValue('Meine erste Studie')
    await main.getByTitle('Neuer Proband').click()
    const subject = page.getByRole('dialog', { name: 'Neuer Proband' })
    await subject.getByLabel('Kennung *').fill('P-001')
    await expect(subject.getByRole('combobox', { name: 'Gruppe', exact: true })).toHaveValue('Alle Probanden')
    await subject.getByRole('button', { name: 'Speichern' }).click()
    await expect(subject).toBeHidden()
    await expect(main.getByRole('combobox', { name: 'Proband', exact: true })).toHaveValue('P-001')
    await expect(main.locator('[data-tour="launcher-group"]')).toContainText('Alle Probanden')
    await expect(main.getByRole('combobox', { name: 'Termin', exact: true })).toHaveValue('1. Erster Termin')
    await main.getByRole('button', { name: 'Sitzung jetzt starten' }).click()
    await expect(page).toHaveURL(/\/sessions\/runner/)
    const session = page.getByRole('main')
    for (const name of ['Meine erste Studie', 'Erster Termin']) await expect(session).toContainText(name)
    await expect(session, 'Gruppe und Kennung stehen nur im Menü der Versuchsleitung').not.toContainText('Alle Probanden')
    await page.getByTestId('runner-menu').click()
    await expect(session).toContainText('P-001 · Alle Probanden')
    await page.getByTestId('runner-menu').click()
    await expect(session.getByRole('heading', { name: 'Kurzfragebogen' })).toBeVisible()
    await session.getByRole('radiogroup', { name: 'Müdigkeit *' }).getByRole('radio', { name: '4' }).check()
    await session.getByRole('button', { name: /Abschließen/ }).click()
    await expect(session.getByRole('heading', { name: /Sitzung abgeschlossen/ })).toBeVisible()
    await expect(session).toContainText('Der Termin ist abgeschlossen, die Daten sind gespeichert.')
  })

  await test.step('the report, the history and the signpost know the session', async () => {
    await page.getByRole('link', { name: /Erfasste Daten ansehen/ }).click()
    await expect(page).toHaveURL(/\/sessions\/reports\/single\?sessionId=\d+/)
    const report = page.getByRole('main')
    await expect(report.getByRole('heading', { name: 'Sitzungsbericht' })).toBeVisible()
    for (const text of ['Meine erste Studie', 'Erster Termin', 'Alle Probanden', 'P-001', 'chefin']) await expect(report).toContainText(text)
    await expect(report.getByRole('row', { name: 'Müdigkeit 4' })).toBeVisible()

    await report.getByRole('link', { name: 'Sitzungen' }).click()
    await expect(page).toHaveURL(/\/sessions\/list$/)
    const history = page.getByRole('main')
    await expect(history.getByRole('combobox', { name: 'Studie', exact: true })).toHaveValue('Meine erste Studie')
    await expect(history).toContainText('P-001')

    await page.goto('/')
    const signpost = page.getByTestId('roadmap')
    await expect(signpost).toContainText('Meine erste Studie')
    await expect(signpost).toContainText('Abgeschlossen: 1 von 1')
  })

  expect(errors, 'JavaScript-Fehler auf dem Weg').toEqual([])
})
