import { expect, test } from '@playwright/test'
import { api, QUIET_TUTORIAL } from './helpers.mjs'

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test.afterEach(async ({ page }) => {
  await api(page, 'PUT', '/api/admin/settings/', { hidden_modules: [] })
})

test('hiding "EEG & Biosignale" and "Puls von der Uhr" takes them out of menu, search and tours', async ({ page }) => {
  await page.goto('/admin/settings')
  await page.getByTestId('section-tabs').getByRole('link', { name: 'Bereiche ein- und ausblenden' }).click()
  await expect(page).toHaveURL(/\/admin\/areas$/)
  const card = page.getByTestId('settings-modules')
  await expect(card.locator('.module-option')).toHaveCount(7)
  await card.getByTestId('module-biosignals').uncheck()
  await card.getByTestId('module-heartrate').uncheck()
  await page.getByTestId('save-bar-save').click()
  await expect(page.getByTestId('save-bar')).toHaveCount(0)

  const menu = page.getByRole('complementary')
  await expect(menu.getByRole('link', { name: 'Geräte & Aufnahme' })).toHaveCount(0)
  await expect(menu.getByRole('link', { name: 'Sitzungen' })).toBeVisible()
  await expect(menu.getByRole('link', { name: 'Probanden' })).toBeVisible()
  await menu.getByRole('link', { name: 'Laborlisten' }).click()
  await expect(page.getByTestId('section-tabs').getByRole('link')).toHaveText(['Standorte', 'Kategorien'])

  await page.getByTestId('quick-search-open').click()
  await page.locator('#quick-search-input').fill('Herzfrequenz')
  await expect(page.getByRole('dialog').getByText('Geräte & Aufnahme', { exact: true })).toHaveCount(0)
  await page.keyboard.press('Escape')
  await page.goto('/sessions/heartrate')
  await expect(page.getByTestId('hidden-area-banner')).toContainText('ausgeblendet')
  await page.locator('[data-tour="help-button"] .help-button').click()
  await expect(page.locator('.help-panel')).toBeVisible()
  await expect(page.getByTestId('page-tour')).toHaveCount(0)
  await page.keyboard.press('Escape')
  await page.getByTestId('hidden-area-banner').getByRole('link', { name: 'Bereiche einstellen' }).click()
  await expect(page).toHaveURL(/\/admin\/areas/)

  await page.getByTestId('module-biosignals').check()
  await page.getByTestId('module-heartrate').check()
  await page.getByTestId('save-bar-save').click()
  await expect(menu.getByRole('link', { name: 'Geräte & Aufnahme' })).toBeVisible()
  await page.goto('/sessions/heartrate')
  await expect(page.getByTestId('hidden-area-banner')).toHaveCount(0)
})

test('the language button shows a globe and the name of the language, no flag', async ({ page }) => {
  await page.goto('/')
  const button = page.locator('.language-switcher .switcher-btn')
  await expect(button).toContainText('English')
  await expect(button.locator('svg.app-icon')).toHaveCount(1)
  expect(await button.textContent()).not.toMatch(/[\u{1F1E6}-\u{1F1FF}]/u)
})

test('the menu of the administration leads to the areas (iteration 66)', async ({ page }) => {
  await page.goto('/')
  const menu = page.getByRole('complementary')
  await menu.getByTestId('menu-toggle-admin').click()
  await menu.getByRole('link', { name: 'Einstellungen' }).click()
  await page.getByTestId('section-tabs').getByRole('link', { name: 'Bereiche ein- und ausblenden' }).click()
  await expect(page.getByRole('heading', { name: 'Bereiche ein- und ausblenden', level: 1 })).toBeVisible()
  await expect(page.getByTestId('save-bar')).toHaveCount(0)
})
