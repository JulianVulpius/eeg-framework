import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'
import { api, QUIET_TUTORIAL } from './helpers.mjs'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..')
const VERSION = fs.readFileSync(path.join(ROOT, 'VERSION'), 'utf8').trim()

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test('the help menu and the test centre name the version of this installation', async ({ page }) => {
  expect(VERSION, 'the file VERSION names three numbers like 0.24.0').toMatch(/^\d+\.\d+\.\d+$/)
  await page.goto('/')
  await page.locator('[data-tour="help-button"] .help-button').click()
  await expect(page.getByTestId('app-version')).toHaveText(`EEG Framework · Version ${VERSION}`)

  await page.goto('/admin/tests')
  const card = page.getByTestId('installation')
  await expect(card.getByTestId('installation-version')).toHaveText(VERSION)
  await expect(card).toContainText('Projektordner (für die Entwicklung)')
  await expect(card).toContainText('im Projektordner (Datenbank:')
  await expect(card).toContainText('support_package.bat')
})
