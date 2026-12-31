import { expect, test } from '@playwright/test'
import { accessibilityProblems, api, QUIET_TUTORIAL } from './helpers.mjs'

const helpButton = (page) => page.locator('[data-tour="help-button"] .help-button')

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

test('F1 in the middle of a form: the help opens beside the dialog and nothing typed is lost', async ({ page }) => {
  await page.goto('/masterdata/locations')
  await page.getByRole('button', { name: 'Neuer Standort' }).click()
  const dialog = page.getByRole('dialog', { name: 'Neuer Standort' })
  const name = dialog.locator('input[type="text"]').first()
  await name.fill('Labor Hilfe')

  await page.keyboard.press('F1')
  const drawer = page.getByTestId('help-drawer')
  const chapter = page.getByTestId('help-drawer-chapter')
  await expect(drawer).toBeVisible()
  await expect(chapter).toHaveValue('3c-laborlisten-und-kategorien')
  await expect(drawer.getByRole('heading', { name: '3c. Laborlisten und Kategorien' })).toBeVisible()
  await expect(page).toHaveURL(/\/masterdata\/locations$/)
  await expect(dialog).toBeVisible()
  await expect(name).toHaveValue('Labor Hilfe')
  await expect(name).toBeFocused()
  await page.keyboard.type(' 2')
  await expect(name).toHaveValue('Labor Hilfe 2')
  const dialogBox = await dialog.boundingBox()
  const drawerBox = await drawer.boundingBox()
  expect(dialogBox.x + dialogBox.width, 'the dialog lies under the help drawer').toBeLessThanOrEqual(drawerBox.x + 1)

  await chapter.selectOption('glossar')
  await expect(drawer.getByRole('heading', { name: 'Glossar', exact: true })).toBeVisible()
  await page.getByTestId('help-drawer-close').click()
  await expect(drawer).toHaveCount(0)
  await expect(dialog).toBeVisible()
  await expect(name).toHaveValue('Labor Hilfe 2')
  await expect(name).toBeFocused()

  await page.keyboard.press('Escape')
  await page.getByTestId('discard-changes').click()
  await expect(dialog).toBeHidden()
  await expect(page.locator('tbody')).not.toContainText('Labor Hilfe')
})

test('the help drawer: links stay inside, the whole manual opens in its own window, the drawer waits for F1', async ({ page, context }) => {
  await page.goto('/sessions/list')
  await expect(helpButton(page)).toBeVisible()
  await page.keyboard.press('F1')
  const drawer = page.getByTestId('help-drawer')
  const chapter = page.getByTestId('help-drawer-chapter')
  await expect(chapter).toHaveValue('5-eine-sitzung-durchfuhren-versuchsleitung')
  await expect(drawer.getByRole('heading', { name: 'Hilfe aus dem Handbuch' })).toBeFocused()
  expect(await accessibilityProblems(page)).toEqual([])

  await drawer.getByRole('link', { name: 'Kapitel 5a' }).first().click()
  await expect(chapter).toHaveValue('5a-fragebogen-fur-zu-hause')
  await expect(drawer.getByRole('heading', { name: '5a. Fragebogen für zu Hause' })).toBeVisible()
  await expect(page).toHaveURL(/\/sessions\/list$/)

  const [manual] = await Promise.all([context.waitForEvent('page'), page.getByTestId('help-drawer-full').click()])
  await expect(manual).toHaveURL(/\/help#5a-fragebogen-fur-zu-hause$/)
  await expect(manual.getByRole('heading', { name: '5a. Fragebogen für zu Hause' })).toBeInViewport()
  await manual.close()

  await page.keyboard.press('Control+k')
  const search = page.getByRole('dialog', { name: 'Schnellsuche' }).getByRole('combobox')
  await search.fill('standorte')
  await search.press('Enter')
  await expect(page).toHaveURL(/\/masterdata\/locations$/)
  await expect(chapter).toHaveValue('5a-fragebogen-fur-zu-hause')
  await page.keyboard.press('F1')
  await expect(chapter).toHaveValue('3c-laborlisten-und-kategorien')
  await page.keyboard.press('F1')
  await expect(drawer).toHaveCount(0)

  await page.keyboard.press('F1')
  await expect(drawer.getByRole('heading', { name: 'Hilfe aus dem Handbuch' })).toBeFocused()
  await page.keyboard.press('Escape')
  await expect(drawer).toHaveCount(0)
})

test('an English account reads the English manual - beside the page and on the manual page', async ({ page }) => {
  await api(page, 'PATCH', '/api/auth/me/', { language: 'en' })
  try {
    await page.goto('/sessions/analysis')
    await expect(helpButton(page)).toBeVisible()
    await page.keyboard.press('F1')
    const drawer = page.getByTestId('help-drawer')
    await expect(page.getByTestId('help-drawer-chapter')).toHaveValue('7-auswertung')
    await expect(drawer.getByRole('heading', { name: '7. Evaluation' })).toBeVisible()
    await expect(drawer.getByRole('heading', { name: 'Help from the manual' })).toBeVisible()
    await expect(drawer).not.toContainText('{#')
    await expect(drawer).toContainText('Study evaluation')

    await page.goto('/help#glossar')
    await expect(page.getByRole('heading', { name: 'Glossary', exact: true })).toBeInViewport()
    await page.locator('.handbook-toc').getByRole('link', { name: '1. First steps' }).click()
    await expect(page).toHaveURL(/\/help#1-erste-schritte$/)
    await expect(page.getByRole('heading', { name: '1. First steps' })).toBeInViewport()
    await expect(page.locator('.handbook-text')).not.toContainText('{#')
    await helpButton(page).click()
    await expect(page.locator('.help-panel')).toContainText('Open the manual')
    await expect(page.locator('.help-panel')).not.toContainText('German')
  } finally {
    await api(page, 'PATCH', '/api/auth/me/', { language: 'de' })
  }
})

test('on a narrow window the help lies over the page and F1 closes it again', async ({ page }) => {
  await page.setViewportSize({ width: 900, height: 800 })
  await page.goto('/sessions/export')
  await expect(helpButton(page)).toBeVisible()
  const main = page.locator('.main-content')
  const before = await main.boundingBox()
  await page.keyboard.press('F1')
  const drawer = page.getByTestId('help-drawer')
  await expect(drawer).toBeVisible()
  await expect(page.getByTestId('help-drawer-chapter')).toHaveValue('6-nach-der-sitzung-verlauf-berichte-export-import')
  const box = await drawer.boundingBox()
  expect(Math.round(box.x + box.width)).toBe(900)
  expect((await main.boundingBox()).width, 'the page became narrower instead of being covered').toBe(before.width)
  await page.keyboard.press('F1')
  await expect(drawer).toHaveCount(0)
})

test('before the login the app speaks the language of the installation, else the one of the browser', async ({ browser, baseURL }) => {
  const visit = async (locale, installed = '') => {
    const context = await browser.newContext({ baseURL, locale, storageState: { cookies: [], origins: [] } })
    const page = await context.newPage()
    if (installed) {
      await page.route('**/api/auth/state/', async (route) => {
        try {
          const response = await route.fetch()
          await route.fulfill({ response, json: { ...(await response.json()), default_language: installed } })
        } catch {
        }
      })
    }
    await page.goto('/login')
    return { context, page }
  }
  const stored = (page) => page.evaluate(() => localStorage.getItem('user-locale'))

  const german = await visit('de-DE')
  await expect(german.page.getByRole('heading', { name: 'Anmelden' })).toBeVisible()
  await expect(german.page.locator('html')).toHaveAttribute('lang', 'de')
  await german.context.close()
  const english = await visit('en-US')
  await expect(english.page.getByRole('heading', { name: 'Log in' })).toBeVisible()
  await english.context.close()

  const installed = await visit('de-DE', 'en')
  await expect(installed.page.getByRole('heading', { name: 'Log in' })).toBeVisible()
  await expect(installed.page.locator('html')).toHaveAttribute('lang', 'en')
  expect(await stored(installed.page)).toBe(null)
  await installed.page.getByRole('button', { name: /Deutsch/ }).click()
  await expect(installed.page.getByRole('heading', { name: 'Anmelden' })).toBeVisible()
  expect(await stored(installed.page)).toBe('de')
  await installed.page.reload()
  await expect(installed.page.getByRole('heading', { name: 'Anmelden' })).toBeVisible()
  await installed.context.close()
})
