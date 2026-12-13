import { test, expect } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { api, demoIds } from '../../e2e/helpers.mjs'

const target = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..', 'docs', 'bilder')

const scrollTo = selector => async page => {
  await page.locator(selector).first().evaluate(element => element.scrollIntoView({ block: 'start' }))
  await page.mouse.wheel(0, -90)
}

const PICTURES = [
  ['startseite', () => '/'],
  ['studie', ids => `/events/${ids.event}`, async page => { await page.locator('[role="tab"]').nth(3).click() }],
  ['termin-aufbauen', () => '/events/page-groups'],
  ['sitzung-starten', () => '/sessions/launcher'],
  ['puls-live', () => '/sessions/heartrate'],
  ['fragebogen-zu-hause', ids => `/sessions/take-home?event=${ids.event}`],
  ['bericht', ids => `/sessions/reports/single?sessionId=${ids.session}&eventId=${ids.event}&subjectId=${ids.subject}`],
  ['auswertung', ids => `/sessions/analysis?event=${ids.event}`],
  ['analyse-baukasten', ids => `/sessions/analysis/builder/${ids.recipe}`, scrollTo('[data-testid="builder-step-2"]')],
  ['rollen', () => '/admin/roles']
]

for (const language of ['de', 'en']) {
  test(`pictures of the app with the demo study (${language})`, async ({ page }) => {
    await page.goto('/')
    const ids = await demoIds(page)
    expect(ids.event, 'the demo study exists (manage.py demo_data)').toBeTruthy()
    await api(page, 'PATCH', '/api/auth/me/', { language })
    await page.addInitScript(() => { try { sessionStorage.setItem('eeg-backup-reminder-later', '1') } catch {} })
    await page.goto('/sessions/analysis/builder')
    await page.getByTestId('builder-new').click()
    await page.locator('[data-template="practice_join"]').click()
    await page.getByTestId('builder-name').fill(language === 'de' ? 'Fragebogen und Messung' : 'Questionnaire and measurement')
    await page.getByTestId('builder-create').click()
    await expect(page).toHaveURL(/\/sessions\/analysis\/builder\/\d+$/)
    ids.recipe = Number(page.url().split('/').pop())
    await api(page, 'PATCH', '/api/auth/me/preferences/', { animations: 'off' }).catch(() => null)
    const folder = path.join(target, language)
    fs.mkdirSync(folder, { recursive: true })
    try {
      for (const [name, route, prepare] of PICTURES) {
        await page.goto(route(ids))
        await expect(page.locator('html')).toHaveAttribute('lang', language)
        await page.waitForLoadState('networkidle')
        await page.locator('main h1, main h2, .page-title').first().waitFor({ timeout: 15_000 })
        await page.evaluate(() => document.fonts.ready)
        if (prepare) await prepare(page)
        await page.addStyleTag({ content: '.toast-container, .toast { display: none !important } * { caret-color: transparent !important }' })
        await page.waitForTimeout(400)
        await page.screenshot({ path: path.join(folder, `${name}.png`), animations: 'disabled' })
      }
    } finally {
      await api(page, 'DELETE', `/api/analysis/recipes/${ids.recipe}/`).catch(() => null)
      await api(page, 'PATCH', '/api/auth/me/', { language: 'de' })
    }
  })
}
