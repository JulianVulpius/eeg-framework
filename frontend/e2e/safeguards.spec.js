import { expect, test } from '@playwright/test'
import { api, demoIds, QUIET_TUTORIAL, rowAction } from './helpers.mjs'

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test('quick search opens pages by mouse and keyboard and finds a subject by its code', async ({ page }) => {
  await page.goto('/')
  await page.getByTestId('quick-search-open').click()
  const dialog = page.getByRole('dialog', { name: 'Schnellsuche' })
  const input = dialog.getByRole('combobox')
  await expect(input).toBeFocused()
  await input.fill('proband')
  await dialog.locator('.quick-label', { hasText: /^Probanden$/ }).click()
  await expect(page).toHaveURL(/\/masterdata\/subjects$/)
  await expect(dialog).toBeHidden()

  await page.keyboard.press('Control+k')
  await expect(input).toBeFocused()
  await input.fill('standorte')
  await expect(dialog.getByRole('option').first()).toContainText('Standorte')
  await input.press('Enter')
  await expect(page).toHaveURL(/\/masterdata\/locations$/)

  await page.keyboard.press('Control+k')
  await input.fill('P-004')
  const subject = dialog.getByRole('option').filter({ hasText: 'Proband' }).first()
  await expect(subject).toContainText('P-004')
  await subject.click()
  await expect(page).toHaveURL(/\/masterdata\/subjects\?search=P-004$/)
  await expect(page.locator('tbody tr')).toHaveCount(1)
  await expect(page.locator('tbody tr')).toContainText('P-004')

  await page.keyboard.press('Control+k')
  await input.fill('gibtesnicht')
  await expect(dialog.getByRole('status')).toContainText('gibtesnicht')
  await input.press('Escape')
  await expect(dialog).toBeHidden()
})

test('a dialog asks before unsaved input is thrown away', async ({ page }) => {
  await page.goto('/masterdata/locations')
  const add = page.getByRole('button', { name: 'Neuer Standort' })

  await add.click()
  const dialog = page.getByRole('dialog', { name: 'Neuer Standort' })
  await expect(dialog).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()

  await add.click()
  const name = dialog.locator('input[type="text"]').first()
  await name.fill('Labor E2E')
  await page.keyboard.press('Escape')
  const question = page.getByTestId('discard-bar')
  await expect(question).toBeVisible()
  await expect(dialog).toBeVisible()
  await question.getByRole('button', { name: 'Weiter bearbeiten' }).click()
  await expect(question).toBeHidden()
  await expect(name).toHaveValue('Labor E2E')

  await dialog.getByRole('button', { name: 'Schließen', exact: true }).click()
  await expect(question).toBeVisible()
  await page.getByTestId('discard-changes').click()
  await expect(dialog).toBeHidden()
  await expect(page.locator('tbody')).not.toContainText('Labor E2E')

  await add.click()
  await name.fill('Labor nach dem Abmelden')
  const signedIn = await page.context().cookies()
  await page.context().clearCookies({ name: signedIn.find(cookie => cookie.httpOnly).name })
  await dialog.getByRole('button', { name: 'Speichern' }).click()
  const warning = page.getByRole('dialog').filter({ hasText: 'Sie sind abgemeldet.' })
  await warning.getByRole('button', { name: 'OK' }).click()
  await expect(name).toHaveValue('Labor nach dem Abmelden')
  await page.context().addCookies(signedIn)
  await dialog.getByRole('button', { name: 'Speichern' }).click()
  await expect(dialog).toBeHidden()
  const { id } = (await api(page, 'GET', '/api/locations/')).find(location => location.name === 'Labor nach dem Abmelden')
  await api(page, 'DELETE', `/api/locations/${id}/`)
})

test('after a lost login a page without open input leads to the login and claims nothing', async ({ page }) => {
  const { pageGroup } = await demoIds(page)
  await page.goto(`/events/page-groups/${pageGroup}`)
  const down = page.getByRole('button', { name: /^Nach unten/ }).first()
  await expect(down).toBeEnabled()
  const session = (await page.context().cookies()).find(cookie => cookie.httpOnly)
  await page.context().clearCookies({ name: session.name })
  await down.click()
  await expect(page).toHaveURL(/\/login/)
  await expect(page.getByRole('dialog')).toHaveCount(0)
})

test('a building block is copied from its row', async ({ page }) => {
  const types = await api(page, 'GET', '/api/component-types/')
  const textType = types.find(type => type.identifier === 'TEXT_BLOCK')
  expect(textType, 'the component type TEXT_BLOCK is missing').toBeTruthy()
  const name = `E2E Baustein ${Date.now()}`
  const original = await api(page, 'POST', '/api/components/', {
    name, component_type: textType.id, category: null, description: '', parameter: { text: '<p>Hallo</p>' }
  })
  let copyId = null
  try {
    await page.goto('/events/components')
    const copied = page.waitForResponse(response => response.request().method() === 'POST' &&
      response.url().includes(`/api/components/${original.id}/copy/`))
    await rowAction(page.locator('tbody tr', { hasText: name }), 'copy')
    const response = await copied
    expect(response.status()).toBe(201)
    const copy = await response.json()
    copyId = copy.id
    expect(copy.name).toBe(`${name} (Kopie)`)
    expect(copy.parameter.text).toBe('<p>Hallo</p>')
    await expect(page.locator('tbody tr', { hasText: `${name} (Kopie)` })).toBeVisible()
  } finally {
    if (copyId) await api(page, 'DELETE', `/api/components/${copyId}/`)
    await api(page, 'DELETE', `/api/components/${original.id}/`)
  }
})

test('the design of a study is copied without its subjects', async ({ page }) => {
  const studies = await api(page, 'GET', '/api/events/')
  const original = studies.find(study => study.name === 'Emotionsstudie 2026')
  expect(original, 'the demo study is missing').toBeTruthy()
  const name = `E2E Kopie ${Date.now()}`
  let copyId = null
  try {
    await page.goto('/events')
    await rowAction(page.locator('tbody tr', { hasText: 'Emotionsstudie 2026' }), 'copy')
    const dialog = page.getByRole('dialog', { name: /Studie kopieren/ })
    await expect(dialog.locator('#copy-study-name')).toHaveValue('Emotionsstudie 2026 (Kopie)')

    await dialog.locator('#copy-study-name').fill('emotionsstudie 2026')
    await dialog.getByRole('button', { name: 'Studie kopieren' }).click()
    await expect(dialog).toContainText('Eine Studie mit diesem Namen gibt es schon.')

    await dialog.locator('#copy-study-name').fill(name)
    const copied = page.waitForResponse(response => response.request().method() === 'POST' &&
      response.url().includes(`/api/events/${original.id}/copy/`))
    await dialog.getByRole('button', { name: 'Studie kopieren' }).click()
    const copy = await (await copied).json()
    copyId = copy.id
    expect(copy.name).toBe(name)
    await expect(page).toHaveURL(new RegExp(`/events/${copyId}\\?tab=design$`))

    const groupsOf = async (id) => (await api(page, 'GET', `/api/event-management/groups/?event=${id}`)).map(g => g.name).sort()
    expect(await groupsOf(copyId)).toEqual(await groupsOf(original.id))
    expect((await groupsOf(copyId)).length).toBeGreaterThan(0)
    expect(await api(page, 'GET', `/api/event-management/subject-assignments/?event=${copyId}`)).toEqual([])
    expect(Object.keys(await api(page, 'GET', `/api/sessions/status/?event=${copyId}`))).toEqual([])
  } finally {
    if (copyId) await api(page, 'DELETE', `/api/events/${copyId}/`)
  }
})

test('the runner says so when there is no session to show', async ({ page }) => {
  await page.goto('/sessions/runner')
  const state = page.getByTestId('runner-load-failed')
  await expect(state).toContainText('Keine Sitzung gewählt.')
  await expect(state.getByRole('link', { name: /Zurück/ })).toBeVisible()
})
