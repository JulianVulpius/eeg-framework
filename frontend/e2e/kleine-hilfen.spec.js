import { expect, test } from '@playwright/test'
import { ADMIN, api, loginAs, rowAction } from './helpers.mjs'

test('"Nichts davon" stands alone - in the editor of a question and in its preview', async ({ page }) => {
  await page.goto('/metadata/definitions')
  await page.locator('[data-tour="crud-add"]').click()
  const dialog = page.getByRole('dialog')
  await dialog.locator('#question-name').fill(`Koffein e2e ${Date.now()}`)
  await dialog.locator('select:has(option[value="MULTI_CHOICE"])').selectOption('MULTI_CHOICE')
  await dialog.locator('textarea:not(#question-name)').first().fill('Kaffee\nTee\nNichts davon')
  const exclusive = dialog.getByTestId('exclusive-choices')
  await expect(exclusive).toBeVisible()
  await exclusive.getByLabel('Nichts davon').check()
  const preview = dialog.locator('.preview-box')
  await preview.getByLabel('Kaffee').check()
  await preview.getByLabel('Tee').check()
  await preview.getByLabel('Nichts davon').check()
  await expect(preview.getByLabel('Kaffee')).not.toBeChecked()
  await expect(preview.getByLabel('Tee')).not.toBeChecked()
  await preview.getByLabel('Tee').check()
  await expect(preview.getByLabel('Nichts davon')).not.toBeChecked()
  await dialog.getByRole('button', { name: 'Speichern' }).click()
  await expect(dialog).toBeHidden()
})

test('the lab standard moves the messages of an account that chose nothing', async ({ page }) => {
  await page.goto('/')
  await api(page, 'PATCH', '/api/auth/me/', { preferences: { toast_position: 'bottom-center' } })
  await page.goto('/admin/settings')
  const section = page.getByTestId('settings-display')
  await expect(section).toBeVisible()
  try {
    await section.getByTestId('display-toast_position').selectOption('top-left')
    await page.getByTestId('save-bar-save').click()
    await expect(page.getByTestId('toasts')).toHaveClass(/toast-top/)
    await expect(page.getByTestId('toasts')).toHaveClass(/toast-left/)
    await page.goto('/account')
    await expect(page.getByTestId('prefs-lab-hint')).toBeVisible()
  } finally {
    const settings = await api(page, 'GET', '/api/admin/settings/')
    await api(page, 'PUT', '/api/admin/settings/', { ...settings, display_defaults: {} })
  }
})

test('closing the window logs out where the lab switched it on', async ({ page, browser }) => {
  const person = await browser.newContext({ storageState: { cookies: [], origins: [] } })
  const reopened = async () => {
    const tab = await person.newPage()
    await loginAs(tab, ADMIN.username, ADMIN.password)
    const kept = (await person.cookies()).filter(cookie => cookie.expires !== -1)
    await person.clearCookies()
    await person.addCookies(kept)
    await tab.goto('/account')
    return tab
  }
  await expect(await reopened(), 'ohne die Einstellung bleibt es, wie es war').toHaveURL(/\/account$/)
  await page.goto('/admin/settings')
  try {
    await page.getByLabel('Beim Schließen des Fensters abmelden').check()
    await page.getByTestId('save-bar-save').click()
    await expect(page.getByTestId('save-bar-save')).toBeHidden()
    await expect(await reopened()).toHaveURL(/\/login/)
  } finally {
    await api(page, 'PATCH', '/api/admin/settings/', { logout_on_close: false })
    await person.close()
  }
})

test('the eye shows the typed password and hides it again', async ({ page }) => {
  await page.goto('/account')
  const field = page.locator('input[autocomplete="new-password"]').first()
  await field.fill('Mein-langes-Passwort')
  await expect(field).toHaveAttribute('type', 'password')
  const eye = field.locator('xpath=..').getByTestId('password-eye')
  await eye.click()
  await expect(field).toHaveAttribute('type', 'text')
  await expect(eye).toHaveAttribute('aria-pressed', 'true')
  await eye.click()
  await expect(field).toHaveAttribute('type', 'password')
})

test('the start page reminds administrators of an old backup - "Später" hides it', async ({ page }) => {
  const old = new Date(Date.now() - 12 * 24 * 60 * 60 * 1000).toISOString()
  await page.route('**/api/admin/backups/', route => route.fulfill({
    json: { folder: 'x', free_space: 1, total_size: 1, has_studies: true, backups: [{ name: 'a.zip', size: 1, created_at: old, kind: 'manual' }] }
  }))
  await page.goto('/')
  await page.evaluate(() => sessionStorage.removeItem('eeg-backup-reminder-later'))
  await page.reload()
  const card = page.getByTestId('backup-reminder')
  await expect(card).toContainText('12 Tage')
  await expect(card.getByTestId('backup-reminder-open')).toHaveAttribute('href', '/admin/backups')
  await card.getByRole('button', { name: 'Später' }).click()
  await expect(card).toBeHidden()
  await page.reload()
  await expect(page.getByTestId('backup-reminder')).toBeHidden()
})

test('a form as a file: save it, take it over again with a preview, nothing doubled', async ({ page }) => {
  await page.goto('/metadata/groups')
  const forms = await api(page, 'GET', '/api/metadata/groups/')
  const source = forms.find(form => (form.assigned_definitions || []).length) || forms[0]
  test.skip(!source, 'no form in this database')
  const download = page.waitForEvent('download')
  await rowAction(page.getByRole('row').filter({ hasText: source.name }).first(), 'form-export')
  const file = await download
  expect(file.suggestedFilename()).toMatch(/\.eeg-form\.json$/)
  const content = JSON.parse(await (await page.request.get(`/api/metadata/groups/${source.id}/export/`)).text())
  expect(content.format).toBe('eeg-framework-form')

  await page.getByTestId('form-import-file').setInputFiles({
    name: 'formular.eeg-form.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(content))
  })
  const preview = page.getByTestId('form-import-preview')
  await expect(preview).toContainText(`${source.name} (`)
  await expect(preview.locator('[data-action="reuse"]').first()).toBeVisible()
  await preview.getByTestId('form-import-confirm').click()
  await expect(preview).toBeHidden()
  const after = await api(page, 'GET', '/api/metadata/groups/')
  const copy = after.find(form => form.name.startsWith(`${source.name} (`))
  expect(copy).toBeTruthy()
  await api(page, 'DELETE', `/api/metadata/groups/${copy.id}/`)

  await page.getByTestId('form-import-file').setInputFiles({
    name: 'kaputt.json', mimeType: 'application/json', buffer: Buffer.from('{"kein": "formular"}')
  })
  await expect(page.getByTestId('toasts')).toContainText('keine Formulardatei')
})

test('a dialog goes to the field that is missing and takes the message away while it is filled in', async ({ page }) => {
  await page.goto('/masterdata/locations')
  await page.locator('[data-tour="crud-add"]').click()
  const dialog = page.getByRole('dialog')
  await dialog.getByRole('button', { name: 'Speichern' }).click()
  await expect(dialog.getByRole('alert')).toContainText('Bitte ausfüllen')
  await expect(dialog.getByLabel('Name')).toBeFocused()
  await page.keyboard.type('Labor')
  await expect(dialog.getByRole('alert')).toHaveCount(0)
})

test('a dialog with tiles starts at the tile that is chosen', async ({ page }) => {
  await page.goto('/sessions/analysis/builder')
  await page.getByRole('button', { name: 'Neue Analyse' }).first().click()
  await expect(page.getByRole('dialog').locator('input[type="radio"]:checked')).toBeFocused()
})
