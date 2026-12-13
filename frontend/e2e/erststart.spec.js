import { expect, test } from '@playwright/test'
import { EMPTY_URL } from './helpers.mjs'

test.use({ baseURL: EMPTY_URL, storageState: { cookies: [], origins: [] }, actionTimeout: 10_000 })

const PASSWORD = 'Erste-Studie-2026!'
const newEntry = (page) => page.getByRole('dialog', { name: /^Neu(e|er|es) / })

async function addEntry (page, path, name) {
  await page.goto(path)
  await page.locator('[data-tour="crud-add"]').click()
  const dialog = newEntry(page)
  await dialog.getByLabel('Name *').fill(name)
  return dialog
}

async function saveEntry (page, dialog, name) {
  await dialog.getByRole('button', { name: 'Speichern' }).click()
  await expect(dialog).toBeHidden()
  await expect(page.locator('tbody tr', { hasText: name })).toBeVisible()
}

async function savePanel (page, scope) {
  const answered = page.waitForResponse(response => ['PUT', 'PATCH', 'POST'].includes(response.request().method()))
  await scope.getByRole('button', { name: 'Speichern' }).click()
  expect((await answered).ok(), 'Speichern wurde vom Server abgelehnt').toBe(true)
}

async function pick (scope, field, text) {
  const box = scope.getByRole('combobox', { name: field, exact: true })
  await expect(async () => {
    await box.click()
    await box.fill(text)
    await scope.getByRole('option', { name: text, exact: true }).click({ timeout: 2_000 })
  }).toPass({ timeout: 15_000 })
  await expect(box).toHaveValue(text)
}

async function assign (scope, leftTitle, name) {
  await scope.getByRole('listbox', { name: leftTitle }).getByRole('option', { name }).click()
  await scope.getByRole('button', { name: 'Ausgewählte übernehmen', exact: true }).click()
}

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
    for (const name of ['Präsentation', 'Sitzung starten', 'Sitzungsverlauf', 'Studienaufbau', 'Fragen & Formulare']) {
      await expect(menu).toContainText(name, { ignoreCase: true })
    }
  })

  await test.step('the two devices the framework is built for are there', async () => {
    await page.goto('/masterdata/device-models')
    await expect(page.locator('tbody tr', { hasText: 'Unicorn Hybrid Black' })).toBeVisible()
    await expect(page.locator('tbody tr', { hasText: 'Smartwatch' })).toBeVisible()
    await expect(page.locator('tbody tr')).toHaveCount(2)
  })

  await test.step('a question and a form', async () => {
    const question = await addEntry(page, '/metadata/definitions', 'Müdigkeit')
    await question.getByLabel('Erwarteter Datentyp *').selectOption({ label: 'Skala (Likert)' })
    await saveEntry(page, question, 'Müdigkeit')

    const form = await addEntry(page, '/metadata/groups', 'Kurzfragebogen')
    await assign(form, 'Verfügbare Fragen', 'Müdigkeit')
    await expect(form.getByRole('listbox', { name: 'Fragen des Formulars (Reihenfolge)' }).getByRole('option')).toHaveText(['Müdigkeit'])
    await saveEntry(page, form, 'Kurzfragebogen')
  })

  await test.step('a component, a page, an appointment', async () => {
    const component = await addEntry(page, '/events/components', 'Fragebogen vorher')
    await pick(component, 'Baustein-Typ *', 'Fragebogen')
    await pick(component, 'Formular suchen...', 'Kurzfragebogen')
    await saveEntry(page, component, 'Fragebogen vorher')
    await expect(page.locator('tbody tr', { hasText: 'Fragebogen vorher' })).toContainText('Fragebogen')

    const pageDialog = await addEntry(page, '/events/pages', 'Befragung')
    await assign(pageDialog, 'Verfügbare Bausteine', 'Fragebogen vorher')
    await saveEntry(page, pageDialog, 'Befragung')

    const appointment = await addEntry(page, '/events/page-groups', 'Erster Termin')
    await assign(appointment, 'Verfügbare Seiten', 'Befragung')
    await saveEntry(page, appointment, 'Erster Termin')
  })

  await test.step('the study with its appointment, a device and a group', async () => {
    const study = await addEntry(page, '/events', 'Meine erste Studie')
    await study.getByRole('button', { name: 'Speichern' }).click()
    await expect(page.getByRole('heading', { name: 'Studie: Meine erste Studie' })).toBeVisible()
    const main = page.getByRole('main')
    const tab = (name) => main.getByRole('tab', { name, exact: true })

    await tab('Termine').click()
    await assign(main, 'Verfügbare Termine', 'Erster Termin')
    await savePanel(page, main)

    await tab('Gerätepool').click()
    await assign(main, 'Verfügbare Geräte', 'Unicorn Hybrid Black (g.tec)')
    await savePanel(page, main)

    await tab('Gruppen').click()
    await main.getByRole('button', { name: 'Neue Gruppe' }).click()
    const group = page.getByRole('dialog', { name: 'Neue Gruppe' })
    await group.getByLabel('Name der Gruppe *').fill('Gruppe A')
    await group.getByRole('button', { name: 'Speichern' }).click()
    await expect(main.locator('tbody tr', { hasText: 'Gruppe A' })).toContainText('Keine Termine')

    await tab('Ablauf je Gruppe').click()
    await main.locator('.group-card', { hasText: 'Gruppe A' }).click()
    await expect(main.locator('.group-card.active')).toContainText('Gruppe A')
    await main.locator('label.radio-item', { hasText: 'Erster Termin' }).click()
    await expect(main.locator('.phase-card')).toContainText('Erster Termin')
    await tab('Gruppen').click()
    await expect(main.locator('tbody tr', { hasText: 'Gruppe A' })).toContainText('1. Erster Termin')
  })

  await test.step('the first subject and the first session', async () => {
    await page.goto('/sessions/launcher')
    const main = page.getByRole('main')
    await expect(main.getByRole('combobox', { name: 'Studie suchen...', exact: true })).toHaveValue('Meine erste Studie')
    await main.getByRole('button', { name: 'Neuer Proband' }).click()
    const subject = page.getByRole('dialog', { name: 'Neuer Proband' })
    await subject.getByLabel('Kennung *').fill('P-001')
    await expect(subject.getByRole('combobox', { name: 'Gruppe', exact: true })).toHaveValue('Gruppe A')
    await subject.getByRole('button', { name: 'Speichern' }).click()
    await expect(subject).toBeHidden()
    await expect(main.getByRole('combobox', { name: 'Proband suchen...' })).toHaveValue('P-001')
    await expect(main).toContainText('Gruppe automatisch gewählt')
    await expect(main.getByRole('combobox', { name: 'Termin suchen...' })).toHaveValue('1. Erster Termin')
    await main.getByRole('button', { name: 'Sitzung jetzt starten' }).click()
    await expect(page).toHaveURL(/\/sessions\/runner/)
    const session = page.getByRole('main')
    for (const name of ['Meine erste Studie', 'Erster Termin', 'Gruppe A']) await expect(session).toContainText(name)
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
    for (const text of ['Meine erste Studie', 'Erster Termin', 'Gruppe A', 'P-001', 'chefin']) await expect(report).toContainText(text)
    await expect(report.getByRole('row', { name: 'Müdigkeit 4' })).toBeVisible()

    await report.getByRole('link', { name: 'Sitzungsverlauf' }).click()
    await expect(page).toHaveURL(/\/sessions\/history$/)
    const history = page.getByRole('main')
    await expect(history).toContainText('Meine erste Studie')
    await expect(history).toContainText('P-001')

    await page.goto('/')
    const signpost = page.getByTestId('roadmap')
    await expect(signpost).toContainText('Meine erste Studie')
    await expect(signpost.locator('li[data-step="sessions"]')).toContainText('Abgeschlossen: 1 von 1')
  })

  expect(errors, 'JavaScript-Fehler auf dem Weg').toEqual([])
})
