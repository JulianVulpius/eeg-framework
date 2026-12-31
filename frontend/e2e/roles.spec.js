import { expect, test } from '@playwright/test'
import { ADMIN, PAGE_TIMEOUT, api, checkPages, failureLines, loginAs, QUIET_TUTORIAL } from './helpers.mjs'

test.use({ storageState: { cookies: [], origins: [] } })

const PASSWORD = 'E2e-Rollen-Passwort-2026'
const ADMIN_PAGES = ['/admin/users', '/admin/roles', '/admin/audit-log', '/admin/mail', '/admin/settings']

async function loginWithRole (page, roleKey) {
  await loginAs(page, ADMIN.username, ADMIN.password)
  const roles = await api(page, 'GET', '/api/roles/')
  const role = roles.find(r => r.key === roleKey)
  expect(role, `the standard role ${roleKey} is missing`).toBeTruthy()
  const username = `e2e-${roleKey}`
  const existing = (await api(page, 'GET', '/api/users/')).find(u => u.username === username)
  const created = existing
    ? await api(page, 'POST', `/api/users/${existing.id}/reset-password/`)
    : await api(page, 'POST', '/api/users/', { username, roles: [role.id] })
  await api(page, 'POST', '/api/auth/logout/')
  await page.context().clearCookies()
  await loginAs(page, username, created.initial_password)
  await api(page, 'POST', '/api/auth/change-password/', { old_password: created.initial_password, new_password: PASSWORD })
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
}

async function menuLinks (page) {
  await page.goto('/')
  await page.locator('[data-tour="nav-menu"]').waitFor({ timeout: PAGE_TIMEOUT })
  const links = await page.locator('[data-tour="nav-menu"] a').evaluateAll(as => as.map(a => a.getAttribute('href')))
  return [...new Set(links.filter(href => href && href.startsWith('/')))]
}

for (const roleKey of ['study_lead', 'experimenter', 'analyst']) {
  test(`role ${roleKey}: menu pages work, administration stays closed`, async ({ page }) => {
    test.setTimeout(240_000)
    const deadline = Date.now() + 240_000 - 60_000
    await loginWithRole(page, roleKey)
    const links = await menuLinks(page)
    expect(links.length, 'the menu of the role is empty').toBeGreaterThan(2)
    expect(links.filter(href => href.startsWith('/admin')), 'administration in the menu of a role without the right for it').toEqual([])
    const { results, page: tab } = await checkPages(page, links, { deadline })
    for (const result of results) {
      const refused = result.notes.filter(note => note.startsWith('403'))
      if (refused.length) test.info().annotations.push({ type: 'Hinweis', description: `${result.url}: ${refused.join(', ')}` })
    }
    const failures = failureLines(results)
    expect(failures, `Pages in the menu of the role ${roleKey} have problems:\n  ${failures.join('\n  ')}`).toEqual([])
    for (const url of ADMIN_PAGES) {
      await tab.goto(url)
      await expect(tab, `${url} has to be locked for ${roleKey}`).toHaveURL(/\/forbidden/)
    }
    const response = await tab.request.get('/api/users/')
    expect(response.status(), 'the user list of the API has to be locked').toBe(403)
  })
}

test('role analyst: no "new" buttons, no saving', async ({ page }) => {
  await loginWithRole(page, 'analyst')
  for (const url of ['/stimuli/items', '/masterdata/locations', '/metadata/definitions']) {
    await page.goto(url)
    await expect(page.locator('.table-container')).toBeVisible()
    await expect(page.locator('[data-tour="crud-add"]'), `${url}: a "new" button for the role for analysis only`).toHaveCount(0)
  }
  const cookies = await page.context().cookies()
  const token = cookies.find(c => c.name === 'csrftoken')?.value || ''
  const response = await page.request.post('/api/locations/', { data: { name: 'Darf nicht entstehen' }, headers: { 'X-CSRFToken': token } })
  expect(response.status()).toBe(403)
})
