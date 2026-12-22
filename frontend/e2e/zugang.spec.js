import { Buffer } from 'node:buffer'
import crypto from 'node:crypto'
import { expect, test } from '@playwright/test'
import { QUIET_TUTORIAL, api, chooseOption } from './helpers.mjs'

const PASSWORD = 'Zugang-Test-2026'

function totp (secret, shift = 0) {
  const bits = [...secret.replace(/\s/g, '')].map(c => 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'.indexOf(c).toString(2).padStart(5, '0')).join('')
  const key = Buffer.from(bits.match(/.{8}/g).map(b => parseInt(b, 2)))
  const step = Buffer.alloc(8)
  step.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 30000) + shift))
  const digest = crypto.createHmac('sha1', key).update(step).digest()
  return String((digest.readUInt32BE(digest[19] & 15) & 0x7fffffff) % 1e6).padStart(6, '0')
}

const newcomer = (browser) => browser.newContext({ storageState: { cookies: [], origins: [] }, locale: 'de-DE' })

test('a role asks for the second factor: set up, sign in with the code, reset by the administrator', async ({ page, browser }) => {
  await page.goto('/admin/roles')
  const name = `Sicher ${Date.now()}`
  await page.getByRole('button', { name: 'Neue Rolle' }).click()
  await page.locator('#role-name').fill(name)
  await page.getByLabel('Zweiten Faktor verlangen').check()
  await page.getByRole('button', { name: 'Speichern', exact: true }).click()
  await expect(page.locator('.role-item', { hasText: name })).toBeVisible()
  const role = (await api(page, 'GET', '/api/roles/')).find(item => item.name === name)
  expect(role.require_two_factor).toBe(true)
  const username = `sicher${Date.now()}`
  const user = await api(page, 'POST', '/api/users/', { username, roles: [role.id] })

  const context = await newcomer(browser)
  const phone = await context.newPage()
  await phone.goto('/login')
  await phone.getByLabel('Benutzername').fill(username)
  await phone.locator('#login-pass').fill(user.initial_password)
  await phone.getByRole('button', { name: 'Anmelden', exact: true }).click()
  await expect(phone).toHaveURL(/change-password/)
  const fields = phone.locator('input[type="password"]')
  await fields.nth(0).fill(user.initial_password)
  await fields.nth(1).fill(PASSWORD)
  await fields.nth(2).fill(PASSWORD)
  await phone.getByRole('button', { name: 'Passwort ändern' }).click()

  await expect(phone).toHaveURL(/two-factor/)
  await phone.screenshot({ path: '/tmp/zf1.png' })
  await phone.goto('/events')
  await expect(phone).toHaveURL(/two-factor/)
  await phone.locator('#two-factor-password').fill(PASSWORD)
  await phone.getByRole('button', { name: 'Weiter', exact: true }).click()
  await expect(phone.locator('.two-factor .qr svg')).toBeVisible()
  await phone.getByText('Schlüssel von Hand eingeben').click()
  const secret = await phone.getByTestId('two-factor-secret').innerText()
  await phone.screenshot({ path: '/tmp/zf2.png' })
  await phone.locator('#two-factor-code').fill('000000')
  await phone.getByRole('button', { name: 'Einschalten' }).click()
  await expect(phone.getByTestId('two-factor')).toContainText('Uhrzeit des EEG Frameworks')
  await phone.locator('#two-factor-code').fill(totp(secret, -1))
  await phone.getByRole('button', { name: 'Einschalten' }).click()
  await expect(phone.getByTestId('two-factor-codes').locator('li')).toHaveCount(8)
  const recovery = await phone.getByTestId('two-factor-codes').locator('code').first().innerText()
  await phone.getByTestId('two-factor-saved').click()
  await expect(phone).toHaveURL(/\/$/)

  await context.clearCookies()
  await phone.goto('/login')
  await phone.getByLabel('Benutzername').fill(username)
  await phone.locator('#login-pass').fill(PASSWORD)
  await phone.getByRole('button', { name: 'Anmelden', exact: true }).click()
  await expect(phone.locator('#login-code')).toBeFocused()
  await phone.reload()
  await phone.locator('#login-code').fill('123')
  await expect(phone.getByRole('button', { name: 'Anmelden', exact: true })).toBeDisabled()
  await phone.locator('#login-code').fill(recovery)
  await phone.getByRole('button', { name: 'Anmelden', exact: true }).click()
  await expect(phone.locator('.sidebar')).toBeVisible()
  await context.close()

  await page.goto('/admin/users')
  const row = page.locator('tr', { hasText: username })
  await expect(row.getByTestId('user-two-factor')).toBeVisible()
  await row.getByRole('button', { name: /Zweiten Faktor zurücksetzen/ }).click()
  await page.locator('.modal-content').getByRole('button', { name: 'Zweiten Faktor zurücksetzen' }).click()
  await expect(row.getByTestId('user-two-factor')).toHaveCount(0)
})

test('administrator role takes the access rules only', async ({ page }) => {
  await page.goto('/admin/roles')
  await page.locator('.role-item', { hasText: 'Administrator' }).click()
  await expect(page.locator('#role-name')).toBeDisabled()
  await page.getByLabel('Anmelden erlaubt').selectOption('lab')
  await page.getByTestId('save-admin-access').click()
  await expect.poll(async () => (await api(page, 'GET', '/api/roles/')).find(role => role.is_admin).login_place).toBe('lab')
  await page.getByLabel('Anmelden erlaubt').selectOption('anywhere')
  await page.getByTestId('save-admin-access').click()
  await expect.poll(async () => (await api(page, 'GET', '/api/roles/')).find(role => role.is_admin).login_place).toBe('anywhere')
})

test('settings: networks of the lab and the entrance for participants', async ({ page }) => {
  await page.goto('/admin/settings')
  const card = page.getByTestId('settings-access')
  await card.getByLabel('Netze des Labors').fill('labor')
  await page.getByRole('button', { name: 'Speichern', exact: true }).click()
  await expect(card).toContainText('192.168.1.0/24 angeben')
  await card.getByLabel('Netze des Labors').fill('192.168.10.0/24, 10.0.0.0/8')
  await card.getByLabel('Eigener Eingang für Teilnehmer').check()
  await expect(card.getByTestId('entrance-restart')).toContainText('Labornetz')
  await page.getByRole('button', { name: 'Speichern', exact: true }).click()
  await expect.poll(async () => (await api(page, 'GET', '/api/admin/settings/')).lab_networks).toEqual(['192.168.10.0/24', '10.0.0.0/8'])
  await api(page, 'PATCH', '/api/admin/settings/', { lab_networks: [], participant_entrance: false })
})

test('a phone opens a questionnaire with the invitation code and nothing else', async ({ page, browser }) => {
  await page.goto('/')
  const session = (await api(page, 'GET', '/api/sessions/')).at(-1)
  await api(page, 'POST', `/api/sessions/${session.id}/reset/`, {})
  const invitation = await api(page, 'POST', `/api/sessions/${session.id}/invitation/`, { days: 1 })
  expect(invitation.done).toBe(false)

  const context = await newcomer(browser)
  const phone = await context.newPage()
  await phone.setViewportSize({ width: 390, height: 800 })
  await phone.goto('/login')
  await phone.getByTestId('to-join').click()
  await phone.getByLabel('Einladungscode').fill('aaaaabbbbb')
  await phone.getByRole('button', { name: 'Weiter' }).click()
  await expect(phone.locator('main')).toContainText('Diesen Code gibt es nicht')
  await phone.goto(`/join/${invitation.code.toLowerCase()}`)
  await expect(phone.getByRole('heading', { name: 'Willkommen' })).toBeVisible()
  await phone.screenshot({ path: '/tmp/join1.png' })
  await phone.goto('/events')
  await expect(phone).toHaveURL(/\/join$/)
  await phone.getByTestId('join-start').click()
  await expect(phone.locator('.session-runner .progress')).toBeVisible()
  await expect(phone.locator('.sidebar')).toHaveCount(0)
  await phone.screenshot({ path: '/tmp/join2.png' })
  await context.close()
})

test('the launcher makes the invitation when phones can reach the computer', async ({ page }) => {
  await page.route('**/api/auth/state/', async (route) => {
    const response = await route.fetch()
    const body = await response.json()
    if (body.user) Object.assign(body.user, { phones_reach: true, tutorial: { ...body.user.tutorial, ...QUIET_TUTORIAL } })
    await route.fulfill({ response, json: body })
  })
  await page.route('**/api/sessions/*/invitation/', route => route.fulfill({
    json: route.request().method() === 'GET'
      ? { exists: false, done: false, reachable: true }
      : { exists: true, code: 'ABCDE-FGHJK', valid_until: '2027-01-05T10:00:00Z', ended: false, done: false, reachable: true, first_used_at: null, addresses: ['http://192.168.1.20:8002/join/ABCDE-FGHJK'] }
  }))
  await page.route('**/api/sessions/', route => (route.request().method() === 'POST'
    ? route.fulfill({ status: 201, json: { id: 4711, subject_entry: false } }) : route.continue()))
  await page.goto('/sessions/launcher')
  await chooseOption(page.locator('[data-tour="launcher-event"]'), 'Emotionsstudie')
  await page.waitForLoadState('networkidle')
  await chooseOption(page.locator('[data-tour="launcher-subject"]'), 'P')
  await expect(page.locator('[data-tour="launcher-group"]')).toBeVisible()
  await chooseOption(page.locator('[data-tour="launcher-phase"]'), '1.')
  await page.getByTestId('launcher-invite').check()
  await page.screenshot({ path: '/tmp/launcher.png', fullPage: true })
  await expect(page.getByText('Probandenmodus').first()).toHaveCount(0)
  await page.getByRole('button', { name: 'Einladung erstellen' }).click()
  await expect(page.getByTestId('invitation-code')).toHaveText('ABCDE-FGHJK')
  await expect(page.getByTestId('invitation-ticket').locator('svg').first()).toBeVisible()
  await page.screenshot({ path: '/tmp/einladung.png' })
})

test('home questionnaire: the e-mail template follows deadline and address', async ({ page }) => {
  await page.goto('/sessions/take-home')
  await expect(page.locator('#take-home-study')).not.toHaveValue('')
  await page.locator('[data-test="subjects"] tbody input[type="checkbox"]:not([disabled])').first().check()
  await page.locator('#take-home-reply').fill('labor@example.org')
  const download = page.waitForEvent('download')
  await page.locator('[data-test="make-files"]').click()
  await download
  await page.getByTestId('mail-toggle').click()
  const box = page.getByTestId('take-home-mail')
  await expect(box.getByLabel('Text', { exact: true })).toHaveValue(/an labor@example\.org/)
  await box.getByLabel('Bitte antworten bis').fill('2027-01-05')
  await expect(box.getByLabel('Text', { exact: true })).toHaveValue(/bis 05\.01\.2027/)
  await expect(box.getByTestId('mail-open')).toHaveAttribute('href', /^mailto:\?subject=Fragebogen.*05\.01\.2027/)
  await page.screenshot({ path: '/tmp/mail.png', fullPage: true })
})
