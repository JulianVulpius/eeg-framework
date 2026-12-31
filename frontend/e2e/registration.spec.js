import { expect, test } from '@playwright/test'
import { QUIET_TUTORIAL, api } from './helpers.mjs'

const TEXT = 'Ich nehme freiwillig teil.\n\nIch kann jederzeit ohne Angabe von Gründen aufhören.'
const newcomer = (browser) => browser.newContext({ storageState: { cookies: [], origins: [] }, locale: 'de-DE', viewport: { width: 390, height: 844 } })

test.beforeEach(async ({ page }) => { await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL) })

const prepare = async (page) => {
  const list = await api(page, 'GET', '/api/events/')
  const event = (Array.isArray(list) ? list : list.results).find(study => study.name === 'Emotionsstudie 2026')
  await page.goto(`/events/${event.id}?tab=subjects`)
  const tab = page.getByRole('button', { name: 'Probanden', exact: true }).or(page.getByRole('tab', { name: 'Probanden', exact: true }))
  if (!await page.getByTestId('enrolment-open').or(page.getByTestId('enrolment-card')).first().isVisible().catch(() => false)) await tab.first().click()
  return event
}

test.afterEach(async ({ page }) => { await api(page, 'PATCH', '/api/admin/settings/', { invitation_address: '' }) })

test('people register with the phone, the team accepts them, the questionnaire opens', async ({ page, browser, baseURL }) => {
  await api(page, 'PATCH', '/api/admin/settings/', { invitation_address: baseURL.replace(/\/$/, '') })
  const event = await prepare(page)
  await page.getByTestId('enrolment-open').click()
  const card = page.getByTestId('enrolment-card')
  await card.getByTestId('enrolment-new').click()
  const group = page.locator('#enrolment-form-group')
  if (await group.count()) await group.selectOption({ index: 1 })
  await page.getByRole('checkbox', { name: 'Vorname' }).check()
  await page.getByRole('checkbox', { name: 'Nachname' }).check()
  await expect(page.getByTestId('enrolment-create')).toBeDisabled()
  await page.locator('#enrolment-text').fill(TEXT)
  await page.getByTestId('enrolment-create').click()
  const code = await card.getByTestId('enrolment-code').innerText()
  await expect(card.locator('.qr svg')).toBeVisible()
  const address = await card.locator('.address').innerText()
  expect(address).toContain(`/join/${code}`)
  await expect(card).toContainText('Es warten: 0')

  const phones = []
  for (const [first, last] of [['Anna', 'Müller'], ['Ben', 'Schmidt'], ['Cem', 'Yılmaz']]) {
    const context = await newcomer(browser)
    const phone = await context.newPage()
    await phone.goto(address)
    await expect(phone.getByTestId('enrol-text')).toContainText('jederzeit ohne Angabe von Gründen')
    const send = phone.getByRole('button', { name: 'Anmeldung absenden' })
    await expect(send).toBeDisabled()
    await phone.getByTestId('enrol-consent').check()
    if (first === 'Anna') {
      await phone.setViewportSize({ width: 390, height: 500 })
      const [tools, sheet] = await Promise.all(['.auth-tools', '.auth-card'].map(part => phone.locator(part).boundingBox()))
      expect(sheet.y, 'the card starts below the buttons and not above the edge of the screen').toBeGreaterThanOrEqual(tools.y + tools.height)
      await send.click()
      await expect(phone.getByLabel('Vorname')).toBeFocused()
      await expect(phone.getByTestId('enrol-form').locator('.input-invalid')).toHaveCount(2)
    }
    await phone.getByLabel('Vorname').fill(first)
    await phone.getByLabel('Nachname').fill(last)
    await send.click()
    await expect(phone.getByTestId('enrol-number')).toHaveText(String(phones.length + 1))
    phones.push({ context, phone })
  }
  await phones[0].phone.reload()
  await expect(phones[0].phone.getByTestId('enrol-number')).toHaveText('1')

  await expect(card).toContainText('Es warten: 3', { timeout: 15000 })
  await expect(card.locator('tr[data-number="1"]')).toContainText('Anna Müller')
  const suggested = await card.getByTestId('enrolment-identifier').inputValue()
  await card.locator('tr[data-number="1"]').getByRole('button', { name: 'Annehmen' }).click()
  await expect(card).toContainText('Es warten: 2')
  await expect(page.getByTestId('study-subjects').locator('.table-container')).toContainText(suggested)

  const anna = phones[0].phone
  await expect(anna.getByTestId('enrol-identifier')).toContainText(suggested, { timeout: 15000 })
  await anna.getByTestId('join-start').click()
  await expect(anna).toHaveURL(/my-data\/fill/)

  await card.locator('tr[data-number="2"]').getByRole('button', { name: 'Ablehnen' }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Ablehnen' }).click()
  await expect(phones[1].phone.getByTestId('enrol-end')).toContainText('Bitte sprechen Sie das Studienteam an', { timeout: 15000 })
  await phones[1].phone.getByRole('button', { name: 'Andere Person an diesem Gerät anmelden' }).click()
  await expect(phones[1].phone.getByTestId('enrol-form')).toBeVisible()

  await page.goto('/')
  const studies = (await api(page, 'GET', '/api/events/mine/')).studies
  expect(studies.find(study => study.id === event.id).waiting).toBe(1)
  await prepare(page)
  await card.getByTestId('enrolment-end').click()
  await page.getByRole('dialog').getByRole('button', { name: 'Link beenden' }).click()
  await expect(card.getByTestId('enrolment-link')).toHaveCount(0)
  await expect(card).toContainText('Es warten: 1')
  await card.locator('tr[data-number="3"]').getByRole('button', { name: 'Annehmen' }).click()
  await expect(phones[2].phone.getByTestId('join-start')).toBeVisible({ timeout: 15000 })
  await card.getByTestId('enrolment-accepted').locator('summary').click()
  await card.getByTestId('enrolment-accepted').getByRole('button', { name: 'Text ansehen' }).first().click()
  await expect(page.getByRole('dialog')).toContainText('Ich nehme freiwillig teil.')
  for (const { context } of phones) await context.close()
})

test('one tablet for several people: the team chooses the group, everybody gets the next identifier', async ({ page, browser }) => {
  const event = await prepare(page)
  const card = page.getByTestId('enrolment-card')
  const open = page.getByTestId('enrolment-open')
  await expect(card.or(open).first()).toBeVisible()
  if (await open.isVisible()) await open.click()
  await card.getByTestId('enrolment-new').click()
  await page.locator('#enrolment-form-group').selectOption({ label: 'Das Team entscheidet beim Annehmen' })
  for (const name of ['Vorname', 'Nachname']) await page.getByRole('checkbox', { name }).uncheck()
  await page.locator('#enrolment-text').fill(TEXT)
  await page.getByTestId('enrolment-create').click()
  const code = await card.getByTestId('enrolment-code').first().innerText()

  const context = await newcomer(browser)
  const tablet = await context.newPage()
  await tablet.goto(`/join/${code}`)
  await tablet.getByTestId('enrol-consent').check()
  await tablet.getByRole('button', { name: 'Anmeldung absenden' }).click()
  await expect(tablet.getByTestId('enrol-number')).toHaveText('1')
  await api(page, 'POST', '/api/auth/enrol/', { code, consent: true })

  const all = card.getByTestId('enrolment-accept-all')
  await expect(all).toBeVisible({ timeout: 15000 })
  await expect(all).toBeDisabled()
  const start = `TAB${Date.now()}-07`
  await card.getByTestId('enrolment-identifier').fill(start)
  await card.getByTestId('enrolment-group').selectOption({ index: 1 })
  await all.click()
  await expect(card).toContainText('Es warten: 0')
  const people = (await api(page, 'GET', `/api/enrolments/?event=${event.id}`)).accepted.map(row => row.identifier)
  expect(people).toEqual(expect.arrayContaining([start, start.replace('-07', '-08')]))
  await expect(card.getByTestId('enrolment-identifier')).toHaveCount(0)

  await expect(tablet.getByTestId('join-start')).toBeVisible({ timeout: 15000 })
  await tablet.route('**/api/auth/join/', route => route.fulfill({ status: 403, json: { error_code: 'INVITATION_DONE', detail: 'Fertig' } }))
  await tablet.reload()
  await expect(tablet.getByTestId('join-closed')).toContainText('fertig ausgefüllt')
  await tablet.unroute('**/api/auth/join/')
  await tablet.getByTestId('join-next').click()
  await expect(tablet.getByTestId('enrol-form')).toBeVisible()
  await expect(tablet.getByTestId('enrol-consent')).not.toBeChecked()
  await context.close()
  for (const link of (await api(page, 'GET', `/api/enrolments/?event=${event.id}`)).links.filter(item => !item.ended)) await api(page, 'POST', `/api/enrolments/${link.id}/end/`, {})
})
