import { expect, test } from '@playwright/test'
import { api, checkPage, demoIds, QUIET_TUTORIAL } from './helpers.mjs'

let demo = { event: null, session: null, subject: null, pageGroup: null }

test.beforeEach(async ({ page }) => {
  await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
  demo = await demoIds(page)
  test.skip(!demo.event, 'Die Demo-Studie fehlt (manage.py demo_data ist beim Start fehlgeschlagen - siehe Server-Ausgabe).')
})

test('history lists the sessions of the demo study', async ({ page }) => {
  const result = await checkPage(page, '/sessions/history')
  expect(result.problems).toEqual([])
  await page.getByRole('button', { name: /Alle aufklappen/ }).click()
  const table = page.locator('.table-container')
  await expect(table).toContainText('Emotionsstudie 2026')
  await expect(table).toContainText('P-001')
})

test('the report of a demo session shows its answers', async ({ page }) => {
  expect(demo.session, 'Die Demo-Studie hat keine Sitzung').toBeTruthy()
  const result = await checkPage(page, `/sessions/reports/single?sessionId=${demo.session}`)
  expect(result.problems).toEqual([])
  await expect(page.locator('.report-content')).toBeVisible()
})

test('the combined and the phase report show the demo sessions', async ({ page }) => {
  expect(demo.subject && demo.pageGroup, 'Die Demo-Sitzung hat keinen Probanden / keinen Termin').toBeTruthy()
  let result = await checkPage(page, `/sessions/reports/combined?eventId=${demo.event}&subjectId=${demo.subject}`)
  expect(result.problems).toEqual([])
  await expect(page.locator('.report-content')).toBeVisible()
  await expect(page.locator('[data-test="report-unavailable"]')).toHaveCount(0)
  result = await checkPage(page, `/sessions/reports/page-groups?eventId=${demo.event}&pageGroupId=${demo.pageGroup}`)
  expect(result.problems).toEqual([])
  await expect(page.locator('.report-content')).toBeVisible()
})

test('a report opened without its selection explains what is missing', async ({ page }) => {
  for (const url of ['/sessions/reports/single', '/sessions/reports/combined?eventId=undefined',
    '/sessions/reports/page-groups']) {
    const result = await checkPage(page, url)
    expect(result.problems, url).toEqual([])
    const hint = page.locator('[data-test="report-unavailable"]')
    await expect(hint, url).toBeVisible()
    await hint.getByRole('link').click()
    await expect(page).toHaveURL(/\/sessions\/history/)
  }
})

test('the export has the documented columns and pseudonyms only', async ({ page }) => {
  const wide = await page.request.get(`/api/export/sessions/?layout=wide&event=${demo.event}`)
  expect(wide.status()).toBe(200)
  const text = (await wide.text()).replace(/^﻿/, '')
  const header = text.split(/\r?\n/)[0].split(';')
  expect(header.slice(0, 6)).toEqual(['session_id', 'study', 'group', 'phase_order', 'page_group', 'subject'])
  expect(text).toContain('P-001')
  expect(text, 'Namen der Probanden gehören nicht in den Export').not.toContain('Becker')
  const long = await page.request.get(`/api/export/sessions/?layout=long&event=${demo.event}`)
  const longHeader = (await long.text()).replace(/^﻿/, '').split(/\r?\n/)[0].split(';')
  expect(longHeader).toEqual(['session_id', 'study', 'group', 'phase_order', 'page_group', 'subject', 'start',
    'form', 'component', 'question', 'data_type', 'value', 'source'])
  const result = await checkPage(page, '/sessions/export')
  expect(result.problems).toEqual([])
})

test('the evaluation opens with the demo study', async ({ page }) => {
  const result = await checkPage(page, `/sessions/analysis?event=${demo.event}`)
  expect(result.problems).toEqual([])
  await expect(page.locator('#main-content')).toContainText('Emotionsstudie 2026')
  const analysis = await api(page, 'GET', `/api/analysis/study/?event=${demo.event}`)
  expect(analysis).toBeTruthy()
})
