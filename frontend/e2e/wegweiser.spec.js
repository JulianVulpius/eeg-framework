import { expect, test } from '@playwright/test'
import { api, QUIET_TUTORIAL } from './helpers.mjs'

const DEMO = 'Emotionsstudie 2026'
const helpButton = (page) => page.locator('[data-tour="help-button"] .help-button')

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
})

async function openSignpost (page) {
  const answer = await api(page, 'GET', '/api/events/')
  const studies = (Array.isArray(answer) ? answer : answer.results).filter(study => !study.is_practice)
  const demo = studies.find(study => study.name === DEMO)
  expect(demo, `Die Demo-Studie "${DEMO}" fehlt (manage.py demo_data)`).toBeTruthy()
  const roadmap = await api(page, 'GET', `/api/events/${demo.id}/roadmap/`)
  await page.goto('/')
  const card = page.getByTestId('roadmap')
  await expect(card.locator('li[data-step]')).toHaveCount(5)
  if (studies.length > 1) await page.getByTestId('my-studies').locator(`[data-study="${demo.id}"]`).click()
  await expect(card.getByTestId('roadmap-name')).toContainText(DEMO)
  const sessions = roadmap.steps.find(step => step.key === 'sessions')
  await expect(card.getByTestId('roadmap-next')).toContainText(`Abgeschlossen: ${sessions.complete} von ${sessions.expected}`)
  return { card, roadmap }
}

test('the signpost shows where the demo study stands and leads to the next step', async ({ page }) => {
  const { card, roadmap } = await openSignpost(page)
  const step = Object.fromEntries(roadmap.steps.map(entry => [entry.key, entry]))

  expect(roadmap.next).toBe('sessions')
  await expect(card.getByRole('heading', { name: 'Wegweiser' })).toBeVisible()
  for (const entry of roadmap.steps) {
    await expect(card.locator(`li[data-step="${entry.key}"]`)).toHaveAttribute('data-state', entry.state)
  }
  await expect(card.locator('li[data-step="design"]')).toContainText('Erledigt')
  await expect(card.locator('li[data-step="design"]')).toContainText(`Gruppen: ${step.design.groups} · Termine mit Seiten: ${step.design.phases}`)
  await expect(card.locator('li[data-step="subjects"]')).toContainText(`Zugeordnet: ${step.subjects.assigned}`)
  await expect(card.locator('li[data-step="evaluate"]')).toContainText(`Abgeschlossene Sitzungen: ${step.evaluate.complete}`)

  const next = card.locator('li[aria-current="step"]')
  await expect(next).toHaveCount(1)
  await expect(next).toHaveAttribute('data-step', 'sessions')
  await expect(next).toContainText('Sitzungen durchführen')
  await expect(next).toContainText('Als Nächstes')
  const panel = card.getByTestId('roadmap-next')
  await expect(panel).toContainText('Sitzungen durchführen')
  const design = card.locator('li[data-step="design"]')
  await expect(design.getByRole('link', { name: 'Aufbau der Studie' })).toBeHidden()
  await design.locator('summary').click()
  await expect(design.getByRole('link', { name: 'Aufbau der Studie' })).toBeVisible()
  await expect(card.locator('a.btn-primary')).toHaveCount(1)
  await panel.getByRole('link', { name: 'Sitzungen' }).click()
  await expect(page).toHaveURL(/\/sessions\/list\?study=\d+$/)
})

test('the signpost folds away and stays folded after a reload', async ({ page }) => {
  const { card } = await openSignpost(page)
  const toggle = card.getByTestId('roadmap-toggle')
  await expect(toggle).toHaveAttribute('aria-expanded', 'true')
  await expect(toggle).toHaveText('Wegweiser einklappen')

  await toggle.click()
  await expect(toggle).toHaveAttribute('aria-expanded', 'false')
  await expect(toggle).toHaveText('Wegweiser ausklappen')
  await expect(card.locator('#roadmap-body')).toBeHidden()

  await page.reload()
  await expect(page.getByTestId('roadmap-toggle')).toHaveAttribute('aria-expanded', 'false')
  await expect(page.locator('#roadmap-body')).toBeHidden()
  await expect(page.locator('.start-tile, .dashboard-card')).toHaveCount(0)

  await page.getByTestId('roadmap-toggle').click()
  await expect(page.locator('#roadmap-body')).toBeVisible()
  await expect(page.getByTestId('roadmap').locator('li[data-step]')).toHaveCount(5)
})

test('help for this page: signpost, help menu and F1 show the right chapter of the manual', async ({ page }) => {
  const { card } = await openSignpost(page)

  await card.getByTestId('roadmap-next').getByRole('link', { name: 'Im Handbuch nachlesen' }).click()
  await expect(page).toHaveURL(/\/help#5-eine-sitzung-durchfuhren-versuchsleitung$/)
  await expect(page.getByRole('heading', { name: '5. Eine Sitzung durchführen (Versuchsleitung)' })).toBeInViewport()

  const search = page.getByRole('searchbox')
  await search.fill('Wegweiser')
  await page.locator('.handbook-toc').getByRole('link', { name: 'Einstieg: der Weg zur ersten Studie' }).click()
  await expect(page).toHaveURL(/\/help#einstieg-der-weg-zur-ersten-studie$/)
  await expect(page.getByRole('heading', { name: 'Einstieg: der Weg zur ersten Studie' })).toBeInViewport()
  await expect(search).toHaveValue('Wegweiser')
  await page.locator('.handbook-text').getByRole('link', { name: 'Glossar', exact: true }).first().click()
  await expect(page).toHaveURL(/\/help#glossar$/)
  await expect(page.getByRole('heading', { name: 'Glossar', exact: true })).toBeInViewport()

  const entry = page.getByTestId('page-help')
  await helpButton(page).click()
  await expect(page.locator('.help-panel')).toBeVisible()
  await expect(entry).toHaveCount(0)

  const drawer = page.getByTestId('help-drawer')
  const chapter = page.getByTestId('help-drawer-chapter')
  await page.goto('/sessions/export')
  await helpButton(page).click()
  await expect(entry).toContainText('Hilfe zu dieser Seite')
  await entry.click()
  await expect(drawer).toBeVisible()
  await expect(chapter).toHaveValue('6-nach-der-sitzung-verlauf-berichte-export-import')
  await expect(drawer.getByRole('heading', { name: '6. Nach der Sitzung: Verlauf, Berichte, Export, Import' })).toBeVisible()
  await expect(page).toHaveURL(/\/sessions\/export$/)
  await expect(page.locator('.help-panel')).toBeHidden()

  await page.goto('/metadata/groups')
  await expect(helpButton(page)).toBeVisible()
  await expect(drawer).toHaveCount(0)
  await page.keyboard.press('F1')
  await expect(chapter).toHaveValue('4-formulare-und-zusatzangaben')
  await expect(drawer.getByRole('heading', { name: '4. Formulare und Zusatzangaben' })).toBeVisible()
  await expect(page).toHaveURL(/\/metadata\/groups$/)
  await page.keyboard.press('F1')
  await expect(drawer).toHaveCount(0)

  await page.goto('/')
  await expect(helpButton(page)).toBeVisible()
  await page.keyboard.press('F1')
  await expect(chapter).toHaveValue('einstieg-der-weg-zur-ersten-studie')
  await expect(drawer.getByRole('heading', { name: 'Einstieg: der Weg zur ersten Studie' })).toBeVisible()
  await expect(page).toHaveURL(/\/$/)
})

test('several studies: the last one worked on comes first, a click shows its signpost', async ({ page }) => {
  const made = []
  for (let n = 1; n <= 6; n++) made.push(await api(page, 'POST', '/api/events/', { name: `Startseite ${n} ${Date.now()}` }))
  try {
    await page.goto('/')
    const list = page.getByTestId('my-studies')
    const rows = list.locator('[data-study]')
    await expect(rows).toHaveCount(5)
    await expect(rows.first()).toContainText(made[5].name)
    await expect(rows.first()).toContainText('Noch keine Sitzungen geplant')
    await list.getByTestId('my-studies-more').click()
    await expect(list.locator(`[data-study="${made[0].id}"]`)).toBeVisible()

    await api(page, 'PATCH', `/api/events/${made[1].id}/`, { description: 'Heute bearbeitet' })
    await page.reload()
    await expect(rows.first()).toContainText(made[1].name)
    await rows.nth(1).click()
    await expect(rows.nth(1)).toHaveAttribute('aria-pressed', 'true')
    await expect(page.getByTestId('roadmap-name')).toContainText(made[5].name)
    await page.reload()
    await expect(page.getByTestId('roadmap-name')).toContainText(made[5].name)
    await page.setViewportSize({ width: 390, height: 800 })
  } finally {
    for (const study of made) await api(page, 'DELETE', `/api/events/${study.id}/`)
  }
})
