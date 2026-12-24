import { expect, test } from '@playwright/test'
import { QUIET_TUTORIAL, api, loginAs } from './helpers.mjs'

const AREAS = [
  'studies', 'sessions', 'reports', 'export', 'import', 'subjects', 'stimuli', 'triggers', 'metadata', 'masterdata', 'analyses',
  'users', 'roles', 'settings', 'areas', 'backups', 'server', 'audit', 'test_centre'
]
const PASSWORD = 'Einzeln-Test-2026-x'
let account = null
const hrefs = (links) => links.evaluateAll(found => found.map(link => link.getAttribute('href')))

for (const area of AREAS) {
  test(`only the right "${area}": every page of the menu opens without a refusal`, async ({ page, browser }) => {
    const name = `nur-${area.replace('_', '-')}-${Date.now()}`
    const role = await api(page, 'POST', '/api/roles/', { name, permissions: { [area]: 'edit' } })
    const isNew = !account
    if (isNew) account = await api(page, 'POST', '/api/users/', { username: name, roles: [role.id] })
    else await api(page, 'PATCH', `/api/users/${account.id}/`, { roles: [role.id] })
    const context = await browser.newContext({ storageState: { cookies: [], origins: [] } })
    const desk = await context.newPage()
    await loginAs(desk, account.username, isNew ? account.initial_password : PASSWORD)
    if (isNew) await api(desk, 'POST', '/api/auth/change-password/', { old_password: account.initial_password, new_password: PASSWORD })
    await api(desk, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
    await desk.goto('/')
    await expect(desk.locator('.sidebar a[href]').first()).toBeVisible()
    const pages = new Set(['/'])
    const shown = []
    for (const link of pages) {
      await desk.goto(link)
      await desk.waitForLoadState('networkidle')
      for (const toggle of await desk.locator('.section-toggle[aria-expanded="false"]').all()) await toggle.click({ timeout: 3000 }).catch(() => {})
      for (const next of await hrefs(desk.locator('.sidebar a[href], .section-tabs a[href]'))) pages.add(next)
      for (const text of await desk.getByRole('dialog').allInnerTexts()) shown.push(`${link}: ${text.replace(/\s+/g, ' ').slice(0, 120)}`)
    }
    expect(shown).toEqual([])
    await context.close()
    await api(page, 'PATCH', `/api/users/${account.id}/`, { roles: [] })
    await api(page, 'DELETE', `/api/roles/${role.id}/`)
  })
}
