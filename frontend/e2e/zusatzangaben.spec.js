import { expect, test } from '@playwright/test'
import { api, chooseOption, QUIET_TUTORIAL, rowAction } from './helpers.mjs'

const stamp = Date.now()

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

async function formFor (page, model, name) {
  const category = await api(page, 'POST', '/api/category/metadata-group/', { name: `${name} Art` })
  const table = (await api(page, 'GET', '/api/content-types/')).find(entry => entry.model === model)
  const rule = await api(page, 'POST', '/api/metadata/registry/', { target_table: table.id, allowed_category: category.id })
  const shielded = await api(page, 'POST', '/api/metadata/definitions/', { name: `${name} geschirmt?`, expected_data_type: 'BOOLEAN' })
  const door = await api(page, 'POST', '/api/metadata/definitions/', { name: `${name} Türnummer`, expected_data_type: 'STRING', description: 'Steht am Rahmen.' })
  const form = await api(page, 'POST', '/api/metadata/groups/', {
    name, category: category.id, definitions: [shielded.id, door.id], conditions: { [door.id]: { question: shielded.id, values: ['true'] } }
  })
  return { form, rule, shielded, door }
}

test('extra details of a location: add, read, search, change and remove', async ({ page }) => {
  const name = `Raum ${stamp}`
  const { rule, shielded, door } = await formFor(page, 'location', name)
  const [first, second] = [`Labor A ${stamp}`, `Labor B ${stamp}`]
  for (const entry of [first, second]) await api(page, 'POST', '/api/locations/', { name: entry })
  await page.goto('/masterdata/locations')
  const row = (label) => page.locator('tbody tr').filter({ hasText: label })
  const dialog = page.getByRole('dialog')

  await rowAction(row(first), 'edit-metadata')
  await chooseOption(dialog.locator('.form-group').filter({ hasText: 'Formular wählen' }), name)
  await expect(dialog.getByText(door.name)).toHaveCount(0)
  await dialog.getByText('Ja', { exact: true }).click()
  await dialog.getByLabel(door.name).fill('E.042')
  await dialog.getByRole('button', { name: 'Zusatzangaben speichern' }).first().click()
  await expect(dialog.getByRole('heading', { name: 'Vorhandene Zusatzangaben' })).toBeVisible()
  await expect(dialog.getByLabel(door.name)).toHaveValue('E.042')
  await dialog.getByRole('button', { name: 'Ansicht' }).click()
  await expect(dialog.locator('table')).toContainText(`${shielded.name}Ja${door.name}E.042`, { useInnerText: false })
  await page.keyboard.press('Escape')

  await page.getByRole('button', { name: 'Nach Zusatzangaben filtern' }).click()
  await dialog.getByLabel('Frage', { exact: true }).selectOption({ label: door.name })
  await dialog.getByLabel('Vergleich').selectOption('contains')
  await dialog.getByLabel('Wert').fill('042')
  await dialog.getByRole('button', { name: 'Filter anwenden' }).click()
  await expect(row(first)).toHaveCount(1)
  await expect(row(second)).toHaveCount(0)

  await rowAction(row(first), 'view-metadata')
  await dialog.getByRole('button', { name: 'Verwalten' }).click()
  await dialog.getByText('Nein', { exact: true }).click()
  await expect(dialog.getByLabel(door.name)).toHaveCount(0)
  await dialog.getByRole('button', { name: 'Zusatzangaben speichern' }).click()
  await dialog.getByRole('button', { name: 'Ansicht' }).click()
  await expect(dialog.locator('table')).toContainText(`${shielded.name}Nein`)
  await expect(dialog.locator('table')).not.toContainText('E.042')
  await dialog.getByRole('button', { name: 'Verwalten' }).click()
  await dialog.getByTitle('Löschen').click()
  await dialog.getByRole('button', { name: 'Ja', exact: true }).click()
  await expect(dialog.getByRole('heading', { name: 'Vorhandene Zusatzangaben' })).toHaveCount(0)
  await api(page, 'DELETE', `/api/metadata/registry/${rule.id}/`)
})

test('the details of a device are changed in the device and in the study', async ({ page }) => {
  const specs = await formFor(page, 'location', `Technik ${stamp}`)
  const settings = await formFor(page, 'location', `Vorgaben ${stamp}`)
  const device = await api(page, 'POST', '/api/device-models/', {
    name: `Verstärker ${stamp}`, hardware_specs_group_id: specs.form.id, default_settings_group_id: settings.form.id
  })
  await page.goto('/masterdata/device-models')
  await rowAction(page.locator('tbody tr').filter({ hasText: device.name }), 'metadata')
  const dialog = page.getByRole('dialog')
  await dialog.getByText('Ja', { exact: true }).click()
  await dialog.getByLabel(specs.door.name).fill('T1')
  await dialog.getByRole('tab', { name: 'Standardeinstellungen' }).click()
  await dialog.getByText('Ja', { exact: true }).click()
  await dialog.getByLabel(settings.door.name).fill('V1')
  await dialog.getByRole('button', { name: 'Speichern' }).click()
  await expect(dialog).toHaveCount(0)

  const answers = async (instance) => (await api(page, 'GET', `/api/metadata-instances/${instance}/`)).values.map(entry => entry.value).sort()
  expect(await answers(device.hardware_specs)).toEqual(['T1', 'true'])
  expect(await answers(device.default_settings)).toEqual(['V1', 'true'])

  const appointment = await api(page, 'POST', '/api/page-groups/', { name: `Termin ${stamp}`, pages: [] })
  const study = await api(page, 'POST', '/api/events/', { name: `Gerätestudie ${stamp}`, page_groups: [appointment.id], devices: [device.id] })
  const group = await api(page, 'POST', '/api/event-management/groups/', { event: study.id, name: 'Alle', page_groups: [appointment.id] })
  await api(page, 'POST', '/api/event-management/device-pool/', { event: study.id, device_model: device.id }).catch(() => null)
  const config = await api(page, 'POST', '/api/event-management/phase-device-configs/', {
    event_group_id: group.id, target_page_group_id: appointment.id, master_device_id: device.id, expected_channels: []
  })
  await page.goto(`/events/${study.id}?tab=design`)
  await page.getByTestId('design-device').first().click()
  await page.getByTestId('device-dialog').getByRole('button', { name: 'Einstellungen bearbeiten' }).click()
  await dialog.getByLabel(settings.door.name).fill('V2')
  await dialog.getByRole('button', { name: 'Speichern' }).click()
  await expect(dialog.getByLabel(settings.door.name)).toHaveCount(0)
  expect(await answers(config.metadata_instance)).toEqual(['V2', 'true'])
  await api(page, 'DELETE', `/api/events/${study.id}/`)
})
