import { expect, test } from '@playwright/test'

const STATE = {
  mode: 'local', fixed: false, driver: true, this_computer: true, computer: 'LAB-A', version: '1.1.0', local_database: true, pending: null, last: null,
  connection: { host: '', port: 5432, name: 'eeg', user: 'eeg', sslmode: 'prefer', media_root: '', has_password: false },
  computers: [], content: { studies: 2, subjects: 8, sessions: 12, forms: 1, stimuli: 3 }
}

async function fakeServer (page, answers) {
  const calls = []
  await page.route('**/api/admin/server/**', async (route) => {
    const request = route.request()
    const url = new URL(request.url()).pathname
    const body = request.postDataJSON?.() ?? null
    calls.push([request.method(), url, body])
    const answer = answers(request.method(), url, body)
    await route.fulfill({ status: answer.status || 200, json: answer.json })
  })
  return calls
}

test('a computer is moved to a server: create the database, check, order, cancel', async ({ page }) => {
  let created = false
  let state = { ...STATE }
  const calls = await fakeServer(page, (method, url, body) => {
    if (url.endsWith('/prepare/')) { created = true; return { json: { user: true, database: true } } }
    if (url.endsWith('/test/')) {
      if (!created) return { status: 400, json: { error_code: 'SERVER', code: 'database', params: { name: body.name }, detail: 'does not exist' } }
      return { json: { server_version: '16.4', encrypted: false, state: 'empty', version: '', content: null, computers: [] } }
    }
    if (method === 'POST') state = { ...state, pending: { action: body.action, connection: { host: body.connection.host } } }
    if (method === 'DELETE') state = { ...state, pending: null }
    return { json: state }
  })
  await page.goto('/')
  await page.getByRole('button', { name: 'Verwaltung' }).click()
  await page.getByRole('link', { name: 'Server & Rechner' }).click()
  await expect(page.getByTestId('server-state')).toContainText('speichert seine Daten selbst')
  await page.getByLabel('Adresse des Servers').fill('EEG-SERVER')
  await page.getByLabel('Passwort', { exact: true }).fill('langes-passwort')
  await page.getByLabel('Gemeinsamer Ordner für Bilder').fill('\\\\EEG-SERVER\\eeg-medien')
  await page.getByTestId('server-check').click()
  await expect(page.getByTestId('server-problem')).toContainText('noch nicht')

  await page.getByLabel('Passwort von PostgreSQL').fill('admin-passwort')
  await page.getByRole('button', { name: 'Datenbank anlegen' }).click()
  await expect(page.getByTestId('server-found')).toContainText('PostgreSQL 16.4')
  await expect(page.getByTestId('server-found')).toContainText('nicht verschlüsselt')

  await page.getByTestId('server-transfer').click()
  await page.getByTestId('server-order').click()
  await expect(page.getByTestId('server-pending')).toContainText('auf den Server EEG-SERVER um')
  const ordered = calls.find(([method, url]) => method === 'POST' && url.endsWith('/admin/server/'))
  expect(ordered[2]).toEqual(expect.objectContaining({ action: 'transfer' }))
  expect(ordered[2].connection).toEqual(expect.objectContaining({ host: 'EEG-SERVER', media_root: '\\\\EEG-SERVER\\eeg-medien', port: 5432 }))
  await page.getByTestId('server-cancel').click()
  await expect(page.getByTestId('server-connect')).toBeVisible()
})

test('a computer on the server shows its neighbours; a filled server is never offered for a move', async ({ page }) => {
  const computers = [
    { computer: 'LAB-A', version: '1.1.0', address: '192.168.1.20', since: '2026-12-22T08:00:00Z', own: true },
    { computer: 'LAB-B', version: '1.0.9', address: '192.168.1.21', since: '2026-12-22T08:05:00Z', own: false }]
  let state = { ...STATE, mode: 'server', connection: { ...STATE.connection, host: 'EEG-SERVER', media_root: '/srv/eeg' }, computers }
  await fakeServer(page, (_method, url) => (url.endsWith('/test/')
    ? { json: { server_version: '16.4', encrypted: true, state: 'framework', version: '1.1.0', content: STATE.content, computers: [] } }
    : { json: state }))
  await page.goto('/admin/server')
  await expect(page.getByTestId('server-computers').locator('tbody tr')).toHaveCount(2)
  await expect(page.getByTestId('server-state')).toContainText('Nicht alle Rechner haben dieselbe Version')
  await expect(page.getByTestId('server-back')).toBeVisible()
  await expect(page.getByTestId('server-connect')).toHaveCount(0)

  state = { ...STATE, connection: { ...STATE.connection, host: 'EEG-SERVER', media_root: '/srv/eeg', has_password: true } }
  await page.reload()
  await page.getByTestId('server-check').click()
  await expect(page.getByTestId('server-found')).toContainText('liegen schon Daten')
  await expect(page.getByTestId('server-transfer')).toHaveCount(0)
  await expect(page.getByTestId('server-only-connect')).toBeVisible()
})

test('from a tablet the page only shows the state', async ({ page }) => {
  await fakeServer(page, () => ({ json: { ...STATE, this_computer: false } }))
  await page.goto('/admin/server')
  await expect(page.getByTestId('server-elsewhere')).toBeVisible()
  await expect(page.getByTestId('server-connect')).toHaveCount(0)
})
