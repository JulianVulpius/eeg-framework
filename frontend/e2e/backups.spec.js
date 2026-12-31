import { expect, test } from '@playwright/test'
import { api, QUIET_TUTORIAL } from './helpers.mjs'

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test('a backup is made, its restore ordered and taken back, and it is deleted again', async ({ page }) => {
  test.setTimeout(90_000)
  const errors = []
  page.on('pageerror', (error) => errors.push(String(error)))

  await page.goto('/admin/backups')
  await expect(page.getByRole('heading', { name: 'Sicherungen', level: 1 })).toBeVisible()
  const list = page.getByTestId('backup-list')

  let name = ''
  await test.step('a backup without media', async () => {
    await page.getByTestId('backup-media').uncheck()
    await page.getByTestId('backup-now').click()
    const toast = page.getByText(/Sicherung eeg_backup_.*\.zip erstellt\./)
    await expect(toast).toBeVisible({ timeout: 30_000 })
    name = /(eeg_backup_\S+\.zip)/.exec(await toast.innerText())[1]
    const row = list.getByRole('row').filter({ hasText: name })
    await expect(row).toContainText('von Hand')
  })

  const row = () => list.getByRole('row').filter({ hasText: name })

  await test.step('the restore needs the typed name', async () => {
    await row().getByRole('button', { name: 'Zurückspielen …' }).click()
    const dialog = page.getByRole('dialog', { name: 'Sicherung zurückspielen' })
    await expect(dialog).toContainText('Diese Sicherung enthält keine Dateien')
    const order = dialog.getByTestId('backup-order-restore')
    await expect(order).toBeDisabled()
    await dialog.getByLabel('Zur Bestätigung den Namen der Sicherung eintippen').fill(name.slice(0, -1))
    await expect(order).toBeDisabled()
    await dialog.getByLabel('Zur Bestätigung den Namen der Sicherung eintippen').fill(name)
    await order.click()
    await expect(dialog).toBeHidden()
    const pending = page.getByTestId('restore-pending')
    await expect(pending).toContainText('Wiederherstellung vorgemerkt')
    await expect(pending).toContainText(name)
    await expect(row().getByRole('button', { name: 'Zurückspielen …' })).toBeDisabled()
    await expect(row().getByRole('button', { name: 'Löschen' })).toHaveCount(0)
  })

  await test.step('the order is taken back', async () => {
    await page.getByRole('button', { name: 'Vormerkung aufheben' }).click()
    await expect(page.getByTestId('restore-pending')).toHaveCount(0)
    await expect(row().getByRole('button', { name: 'Zurückspielen …' })).toBeEnabled()
  })

  await test.step('the backup made by hand is deleted', async () => {
    await row().getByRole('button', { name: 'Löschen' }).click()
    await page.getByRole('button', { name: 'Ja, löschen' }).click()
    await expect(row()).toHaveCount(0)
  })

  expect(errors).toEqual([])
})
