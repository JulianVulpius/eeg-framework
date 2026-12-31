import fs from 'node:fs'
import { expect, test } from '@playwright/test'
import { api, QUIET_TUTORIAL } from './helpers.mjs'

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

const withLabNetwork = async (page, addresses) => {
  const patch = async (route) => {
    const response = await route.fetch()
    const body = await response.json()
    const user = body.user !== undefined ? body.user : body
    if (user && typeof user === 'object') user.lab_network = { on: true, addresses }
    await route.fulfill({ response, json: body })
  }
  await page.route('**/api/auth/state/', patch)
  await page.route('**/api/auth/me/', patch)
}

test('lab network: the header says how tablets reach the app, with a QR code', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByTestId('lab-network-button')).toHaveCount(0)

  await withLabNetwork(page, ['http://192.168.1.20:8000'])
  await page.goto('/')
  await page.getByTestId('lab-network-button').click()
  const dialog = page.getByRole('dialog', { name: /Labornetz/ })
  await expect(dialog).toBeVisible()
  await expect(dialog.getByTestId('lab-network-address')).toHaveText('http://192.168.1.20:8000')
  await expect(dialog.locator('.qr svg')).toHaveCount(1)
  await expect(dialog).toContainText('Solange das EEG Framework auf diesem Rechner läuft')
  await dialog.getByRole('button', { name: 'Schließen' }).last().click()
  await expect(dialog).toHaveCount(0)

  await page.unrouteAll({ behavior: 'ignoreErrors' })
  await withLabNetwork(page, [])
  await page.goto('/')
  await page.getByTestId('lab-network-button').click()
  await expect(page.getByTestId('lab-network-none')).toBeVisible()
  await page.keyboard.press('Escape')

  await page.setViewportSize({ width: 820, height: 1100 })
  await expect(page.getByTestId('lab-network-button')).toBeHidden()
  await page.locator('[data-tour="help-button"] .help-button').click()
  await page.getByTestId('menu-lab-network').click()
  await expect(page.getByRole('dialog', { name: /Labornetz/ })).toBeVisible()
})

test('help package and demo study: administration, test centre', async ({ page }) => {
  await page.goto('/admin/tests')
  const card = page.getByTestId('support-card')
  await expect(card).toBeVisible()
  const [download] = await Promise.all([page.waitForEvent('download'), card.getByTestId('help-package-download').click()])
  expect(download.suggestedFilename()).toMatch(/^EEG-Framework-Help-Package_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}\.zip$/)
  const bytes = fs.readFileSync(await download.path())
  expect(bytes.subarray(0, 2).toString()).toBe('PK')
  expect(bytes.includes(Buffer.from('overview.txt'))).toBe(true)
  expect(bytes.includes(Buffer.from('db.sqlite3'))).toBe(false)

  await expect(card.getByTestId('demo-state')).toContainText('Emotionsstudie 2026')
  await card.getByTestId('demo-delete').click()
  const question = page.getByRole('dialog', { name: /Beispielstudie entfernen/ })
  await expect(question).toBeVisible()
  await question.getByRole('button', { name: /Abbrechen/ }).click()
  await expect(card.getByTestId('demo-state')).toContainText('ist angelegt')
})
