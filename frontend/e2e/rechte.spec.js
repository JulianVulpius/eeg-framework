import { expect, test } from '@playwright/test'
import { PAGE_TIMEOUT, api } from './helpers.mjs'

test('a role with one tab of a study, and the rights overview of a person', async ({ page }) => {
  await page.goto('/admin/roles')
  await page.locator('[data-tour="role-new"]').click()
  const name = `E2E Medien ${Date.now()}`
  await page.locator('#role-name').fill(name)
  await page.locator('[data-matrix-group="content"] tr[data-area="studies"] input[value="view"]').check()
  await page.locator('[data-testid="rights-tabs-toggle"]').click()
  const media = page.locator('tr[data-area="studies.media"]')
  await media.locator('[data-inherit="studies.media"]').uncheck()
  await media.locator('input[value="edit"]').check()
  await page.locator('[data-own="sessions"]').check()
  await page.locator('.role-editor button[type="submit"]').click()

  await expect.poll(async () => (await api(page, 'GET', '/api/roles/')).find(role => role.name === name)?.permissions,
    { timeout: PAGE_TIMEOUT }).toMatchObject({ studies: 'view', 'studies.media': 'edit' })
  const role = (await api(page, 'GET', '/api/roles/')).find(item => item.name === name)
  const username = `e2e-medien-${Date.now()}`
  await api(page, 'POST', '/api/users/', { username, roles: [role.id] })

  await page.goto('/admin/users')
  await page.locator(`[data-testid="user-rights"][aria-label$=": ${username}"]`).click()
  const overview = page.locator('[data-testid="rights-overview"]')
  await expect(overview).toBeVisible()
  await expect(overview).toContainText(name)
})

test('no development label, the help menu names the license', async ({ page }) => {
  await page.goto('/')
  await expect(page.locator('[data-tour="help-button"] .help-button')).toBeVisible({ timeout: PAGE_TIMEOUT })
  await expect(page).toHaveTitle('EEG Framework')
  await page.locator('[data-tour="help-button"] .help-button').click()
  await expect(page.locator('[data-testid="app-license"]')).toContainText('AGPL')
})
