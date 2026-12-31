import { expect, test } from '@playwright/test'
import { api, QUIET_TUTORIAL } from './helpers.mjs'

const OLD_TEXT = '<p>Bitte beachten:</p><ul><li>Punkt eins</li><li class="ql-indent-1">Punkt zwei</li></ul>' +
  '<ol><li>Schritt 1</li><li>Schritt 2</li></ol>' +
  '<p><a href="https://example.org/" rel="noopener noreferrer" target="_blank">Mehr dazu</a></p>'
const ITEMS = ['Punkt eins', 'Punkt zwei', 'Schritt 1', 'Schritt 2']

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test('an old text block keeps its lists in the editor and when it is saved', async ({ page }) => {
  const types = await api(page, 'GET', '/api/component-types/')
  const textType = types.find(type => type.identifier === 'TEXT_BLOCK')
  expect(textType, 'the component type TEXT_BLOCK is missing').toBeTruthy()
  const name = `E2E Textbaustein ${Date.now()}`
  const created = await api(page, 'POST', '/api/components/', {
    name, component_type: textType.id, category: null, description: '', parameter: { text: OLD_TEXT }
  })
  try {
    await page.goto('/events/components')
    await page.locator('tbody tr', { hasText: name }).getByRole('button', { name: 'Bearbeiten' }).click()
    const editor = page.getByRole('dialog').locator('.ql-editor')
    await expect(editor.locator('li[data-list="bullet"]'), 'bullet list in the editor').toHaveCount(2)
    await expect(editor.locator('li[data-list="ordered"]'), 'numbered list in the editor').toHaveCount(2)
    await expect(editor.locator('li.ql-indent-1')).toContainText('Punkt zwei')
    const shown = page.getByRole('dialog').locator('.text-block-card').getByText('Mehr dazu')
    await expect(shown, 'a link opens beside the session').toHaveAttribute('target', '_blank')

    const saved = page.waitForResponse(response => response.request().method() === 'PUT' &&
      response.url().includes(`/api/components/${created.id}/`))
    await page.getByRole('dialog').getByRole('button', { name: 'Speichern' }).click()
    expect((await saved).status()).toBe(200)
    const text = (await api(page, 'GET', `/api/components/${created.id}/`)).parameter.text
    for (const item of ITEMS) expect(text, `"${item}" ging beim Speichern verloren`).toContain(item)
    expect((text.match(/<li\b/g) || []).length).toBe(ITEMS.length)
  } finally {
    await api(page, 'DELETE', `/api/components/${created.id}/`)
  }
})
