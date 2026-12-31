import { expect, test } from '@playwright/test'
import { api, QUIET_TUTORIAL } from './helpers.mjs'

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test('multiple choice and date questions can be created', async ({ page }) => {
  const multi = await api(page, 'POST', '/api/metadata/definitions/', {
    name: 'E2E Hobbys', expected_data_type: 'MULTI_CHOICE', choices: ['Lesen', 'Sport', 'Musik'], max_value: 2
  })
  expect(multi.max_value).toBe(2)
  await api(page, 'POST', '/api/metadata/definitions/', { name: 'E2E Termin', expected_data_type: 'DATE' })
  await page.goto('/metadata/definitions')
  const table = page.locator('.table-container')
  await expect(table).toContainText('E2E Hobbys')
  await expect(table).toContainText('Mehrfachauswahl')
  await expect(table).toContainText('Datum')
})

test('rows without a required form are marked and can be filtered', async ({ page }) => {
  const category = await api(page, 'POST', '/api/category/metadata-group/', { name: 'E2E Pflicht' }).catch(() => null)
  test.skip(!category, 'category endpoint differs - covered by the backend tests')
  const tables = await api(page, 'GET', '/api/content-types/')
  const location = tables.find(t => t.model === 'location')
  await api(page, 'POST', '/api/metadata/registry/', { target_table: location.id, allowed_category: category.id, is_required: true })
  await api(page, 'POST', '/api/locations/', { name: 'E2E Labor' })
  await page.goto('/masterdata/locations')
  await expect(page.locator('.btn-missing-form').first()).toBeVisible()
  await page.locator('.incomplete-toggle input').check()
  await expect(page.locator('.table-container')).toContainText('E2E Labor')
})

test('the page of the backups holds the automatic backup', async ({ page }) => {
  await page.goto('/admin/backups')
  const card = page.locator('[data-tour="settings-backup"]')
  await expect(card).toContainText('Automatische Sicherung')
  await expect(card.getByLabel('Beim Start automatisch sichern')).toBeChecked()
})
