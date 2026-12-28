import { expect, test } from '@playwright/test'
import { ADMIN, QUIET_TUTORIAL, api, demoIds, loginAs, openRow } from './helpers.mjs'

let stamp = 0
let made = null

async function studyWith (page, blocks) {
  stamp = Date.now()
  const types = await api(page, 'GET', '/api/component-types/')
  const pages = []
  for (const [name, kind, parameter] of blocks) {
    const block = await api(page, 'POST', '/api/components/', { name: `${name} ${stamp}`, component_type: types.find(type => type.identifier === kind).id, parameter })
    pages.push(await api(page, 'POST', '/api/pages/', { name: `Seite ${name}`, scope: 'ALL', components: [block.id] }))
  }
  const appointment = await api(page, 'POST', '/api/page-groups/', { name: `Termin ${stamp}`, pages: pages.map(entry => entry.id) })
  const event = await api(page, 'POST', '/api/events/', { name: `Ablauf ${stamp}`, page_groups: [appointment.id] })
  const group = await api(page, 'POST', '/api/event-management/groups/', { event: event.id, name: 'Alle' })
  await api(page, 'PATCH', `/api/event-management/groups/${group.id}/`, { page_groups: [appointment.id] })
  const subject = await api(page, 'POST', '/api/subjects/', { identifier: `ABL${stamp}` })
  await api(page, 'POST', '/api/event-management/subject-assignments/', { event: event.id, subject: subject.id, group: group.id })
  made = { event, group, subject, appointment }
  return made
}

async function form (page, names) {
  const questions = []
  for (const name of names) questions.push(await api(page, 'POST', '/api/metadata/definitions/', { name: `${name} ${Date.now()}`, expected_data_type: 'SCALE', min_value: 1, max_value: 7 }))
  return api(page, 'POST', '/api/metadata/groups/', { name: `Befinden ${Date.now()}`, definitions: questions.map(question => question.id) })
}

const startSession = (page, { event, group, subject, appointment }) => api(page, 'POST', '/api/sessions/', {
  event: event.id, event_group: group.id, subject: subject.id, page_group: appointment.id, start_datetime: new Date().toISOString() })

test.afterEach(async ({ page }) => {
  if (!made) return
  const sessions = (await api(page, 'GET', '/api/sessions/')).filter(entry => entry.subject_identifier === made.subject.identifier)
  for (const session of sessions) await api(page, 'DELETE', `/api/sessions/${session.id}/?confirm=${made.subject.identifier}`)
  await api(page, 'DELETE', `/api/events/${made.event.id}/`).catch(() => {})
  await api(page, 'DELETE', `/api/subjects/${made.subject.id}/`).catch(() => {})
  made = null
})

test('subject mode starts and ends without a warning, and open answers are not lost on the way out', async ({ page }) => {
  const questions = await form(page, ['Wach', 'Ruhig'])
  const { event } = await studyWith(page, [['Text', 'TEXT_BLOCK', { text: '<p>Guten Tag</p>' }], ['Befinden', 'METADATA_FORM', { metadata_group_id: questions.id, scale_matrix: true }]])
  const refused = []
  page.on('response', response => { if (response.status() >= 400) refused.push(`${response.status()} ${response.url()}`) })
  await page.goto(`/sessions/list?study=${event.id}`)
  await page.getByTestId('start-mode-locked').check({ force: true })
  await page.getByTestId('sessions-planned').getByTestId('session-start').click()
  await expect(page.getByRole('button', { name: 'Beenden' })).toBeVisible()
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await page.getByRole('button', { name: 'Weiter' }).click()
  for (const row of await page.locator('.matrix-row').all()) await row.getByRole('radio', { name: /: 6$/ }).check()

  await page.getByRole('button', { name: 'Beenden' }).click()
  await page.getByTestId('leave-save').click()
  await page.locator('#kiosk-secret').fill('falsch')
  await page.getByRole('dialog').getByRole('button', { name: 'Beenden' }).click()
  await expect(page.getByRole('dialog')).toContainText('PIN oder Passwort ist falsch.')
  await page.locator('#kiosk-secret').fill(ADMIN.password)
  await page.getByRole('dialog').getByRole('button', { name: 'Beenden' }).click()
  await expect(page).toHaveURL(/\/sessions\/list$/)
  await expect(page.getByRole('heading', { name: 'Sitzungen' })).toBeVisible()
  expect(refused.filter(line => !line.includes('/kiosk/exit/'))).toEqual([])

  const session = (await api(page, 'GET', '/api/sessions/')).find(entry => entry.subject_identifier === made.subject.identifier)
  const blueprint = await api(page, 'GET', `/api/sessions/${session.id}/blueprint/`)
  const place = blueprint.pages[1].components[0]
  const saved = await api(page, 'GET', `/api/sessions/${session.id}/saved_metadata/?group=${questions.id}&component=${place.id}`)
  expect(Object.values(saved)).toEqual(['6', '6'])
})

test('when subject mode ends before a presentation, the team is on the page that starts it', async ({ page }) => {
  const playlist = (await api(page, 'GET', '/api/playlists/'))[0]
  const { event } = await studyWith(page, [['Text', 'TEXT_BLOCK', { text: '<p>Hallo</p>' }], ['Bilder', 'PRESENTATION', { playlist: playlist.id, required: true }]])
  await page.goto(`/sessions/list?study=${event.id}`)
  await page.getByTestId('start-mode-locked').check({ force: true })
  await page.getByTestId('sessions-planned').getByTestId('session-start').click()
  await page.getByRole('button', { name: 'Weiter' }).click()
  await expect(page.getByText('startet die Versuchsleitung')).toBeVisible()
  await expect(page.getByTestId('presentation-open')).toHaveCount(0)

  await page.getByRole('button', { name: 'Beenden' }).click()
  await page.locator('#kiosk-secret').fill(ADMIN.password)
  await page.getByRole('dialog').getByRole('button', { name: 'Beenden' }).click()
  await expect(page).toHaveURL(/\/sessions\/runner\?sessionId=\d+&scope=ALL&page=2$/)
  await expect(page.getByTestId('presentation-open')).toBeVisible()
})

test('the automatic sign-out keeps a page that was filled in completely', async ({ page, browser }) => {
  const questions = await form(page, ['Wach', 'Ruhig'])
  const study = await studyWith(page, [['Befinden', 'METADATA_FORM', { metadata_group_id: questions.id, scale_matrix: true }]])
  const session = await startSession(page, study)
  const context = await browser.newContext({ storageState: { cookies: [], origins: [] } })
  try {
    const left = await context.newPage()
    await loginAs(left, ADMIN.username, ADMIN.password)
    await left.clock.install()
    await left.goto(`/sessions/runner?sessionId=${session.id}&scope=ALL`)
    await expect(left.locator('.matrix-row')).toHaveCount(2)
    for (const row of await left.locator('.matrix-row').all()) await row.getByRole('radio', { name: /: 4$/ }).check()
    await left.clock.fastForward('31:00')
    await expect(left).toHaveURL(/\/login\?expired=1/)
  } finally { await context.close() }
  const saved = await api(page, 'GET', `/api/sessions/${session.id}/saved_metadata/?group=${questions.id}`)
  expect(Object.values(saved)).toEqual(['4', '4'])
})

test('a presentation that was not shown is asked about, and the end names what is open', async ({ page }) => {
  const playlist = (await api(page, 'GET', '/api/playlists/'))[0]
  const study = await studyWith(page, [['Text', 'TEXT_BLOCK', { text: '<p>Hallo</p>' }], ['Bilder', 'PRESENTATION', { playlist: playlist.id, required: true }]])
  const session = await startSession(page, study)
  await page.goto(`/sessions/runner?sessionId=${session.id}&scope=ALL`)
  await page.getByRole('button', { name: 'Weiter' }).click()

  await page.getByTestId('presentation-open').click()
  await expect(page).toHaveURL(/\/sessions\/control/)
  await page.getByTestId('control-back').click()
  await expect(page.locator('.progress'), 'zurück auf derselben Seite').toHaveText(/Seite 2 von 2/)

  await page.getByRole('button', { name: 'Abschließen' }).click()
  await expect(page.getByRole('dialog')).toContainText('noch nicht vollständig gezeigt')
  await page.getByRole('dialog').getByRole('button', { name: 'Abbrechen' }).click()
  await expect(page.getByTestId('presentation-open')).toBeVisible()
  await page.getByRole('button', { name: 'Abschließen' }).click()
  await page.getByRole('button', { name: 'Trotzdem fortfahren' }).click()
  await expect(page.getByRole('heading', { name: 'Hier fehlt noch etwas' })).toBeVisible()
  await page.getByTestId('runner-open-pages').getByRole('button', { name: /Seite Bilder/ }).click()
  await expect(page.getByTestId('presentation-open')).toBeVisible()
})

test('answers survive a server that is gone for a moment, in both directions', async ({ page }) => {
  const questions = await form(page, ['Wach'])
  const study = await studyWith(page, [['Befinden', 'METADATA_FORM', { metadata_group_id: questions.id, scale_matrix: false }], ['Text', 'TEXT_BLOCK', { text: '<p>Danke</p>' }]])
  const session = await startSession(page, study)
  const down = (route) => route.fulfill({ status: 503, body: '' })
  await page.goto(`/sessions/runner?sessionId=${session.id}&scope=ALL`)
  await page.getByRole('radio', { name: '5', exact: true }).check({ force: true })
  await page.route('**/save_metadata/', down)
  await page.getByRole('button', { name: 'Weiter' }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'OK' }).click()
  await expect(page.locator('.progress')).toHaveText(/Seite 1 von 2/)
  await expect(page.getByRole('radio', { name: '5', exact: true })).toBeChecked()
  await page.unroute('**/save_metadata/')
  await page.getByRole('button', { name: 'Weiter' }).click()
  await expect(page.getByRole('main')).toContainText('Danke')

  await page.route('**/saved_metadata/**', down)
  await page.goto(`/sessions/runner?sessionId=${session.id}&scope=ALL&page=1`)
  await expect(page.getByTestId('form-load-failed')).toBeVisible()
  const warning = page.getByRole('dialog').getByRole('button', { name: 'OK' })
  if (await warning.isVisible()) await warning.click()
  await page.getByRole('button', { name: 'Weiter' }).click()
  await expect(page.locator('.progress'), 'ohne geladene Antworten geht es nicht weiter').toHaveText(/Seite 1 von 2/)
  await page.unroute('**/saved_metadata/**')
  await page.getByTestId('form-load-failed').getByRole('button').click()
  await expect(page.getByRole('radio', { name: '5', exact: true })).toBeChecked()
})

test('small helps: next identifier, missing pages, numbers of the export in sight', async ({ page }) => {
  const study = await studyWith(page, [])
  const known = (await api(page, 'GET', '/api/subjects/')).map(person => person.identifier)
  await page.goto('/masterdata/subjects')
  await page.getByRole('button', { name: 'Neuer Proband' }).click()
  const suggested = await page.getByLabel(/Kennung/).inputValue()
  expect(suggested).not.toBe('')
  expect(known).not.toContain(suggested)

  await page.goto(`/events/${study.event.id}?tab=design`)
  await page.getByTestId('design-empty-step').getByRole('link', { name: 'Seiten anlegen' }).click()
  await expect(page).toHaveURL(new RegExp(`/events/page-groups/${study.appointment.id}`))

  await page.setViewportSize({ width: 1366, height: 768 })
  const { event } = await demoIds(page)
  await page.goto(`/sessions/export?event=${event}`)
  await expect(page.getByRole('button', { name: 'Herunterladen', exact: true })).toBeInViewport({ ratio: 1 })
})

test('a marker group can be saved with the right to edit alone, and only the changed key changes', async ({ page, browser }) => {
  const now = Date.now()
  const [first, second] = await api(page, 'GET', '/api/triggers/definitions/')
  const group = await api(page, 'POST', '/api/triggers/groups/', { name: `Tasten ${now}`, triggers: [first.id, second.id] })
  for (const [definition, key] of [[first.id, 'a'], [second.id, 'b']]) await api(page, 'POST', '/api/triggers/hotkeys/', { group: group.id, definition, key_code: key })
  const keys = async () => (await api(page, 'GET', '/api/triggers/hotkeys/')).filter(entry => entry.group === group.id).sort((a, b) => a.id - b.id)
  const before = await keys()
  const role = await api(page, 'POST', '/api/roles/', { name: `Marker ${now}`, permissions: { triggers: 'edit' } })
  const account = await api(page, 'POST', '/api/users/', { username: `marker${now}`, roles: [role.id] })
  const other = await browser.newContext({ storageState: { cookies: [], origins: [] } })
  const desk = await other.newPage()
  await loginAs(desk, `marker${now}`, account.initial_password)
  await api(desk, 'POST', '/api/auth/change-password/', { old_password: account.initial_password, new_password: 'Marker-Test-2026-x' })
  await api(desk, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
  await desk.goto('/triggers/groups')
  await openRow(desk.locator('tbody tr', { hasText: group.name }))
  const dialog = desk.getByRole('dialog')
  await expect(dialog.locator('.hotkey-input')).toHaveCount(2)
  await dialog.locator('.hotkey-input').first().fill('x')
  await dialog.getByRole('button', { name: 'Speichern' }).click()
  await expect(dialog).toHaveCount(0)
  await other.close()
  const after = await keys()
  expect(after.map(entry => entry.id)).toEqual(before.map(entry => entry.id))
  expect(after.map(entry => entry.key_code).sort().join()).toMatch(/^(b,x|a,x)$/)
  await api(page, 'DELETE', `/api/triggers/groups/${group.id}/`)
  await api(page, 'DELETE', `/api/roles/${role.id}/`).catch(() => {})
})
