import { expect, test } from '@playwright/test'
import { api, checkPages, demoIds, failureLines, routerPages, QUIET_TUTORIAL } from './helpers.mjs'

const TEST_TIME = 300_000

const SKIP = ['/login', '/change-password', '/forbidden', '/sessions/runner', '/my-data', '/my-data/fill']

async function pagesToCheck (page) {
  const pages = routerPages(SKIP)
  const demo = await demoIds(page)
  pages.push('/categories/event', '/categories/subject-profile-info')
  if (demo.event) pages.push(`/events/${demo.event}`, `/sessions/analysis?event=${demo.event}`)
  if (demo.session) pages.push(`/sessions/reports/single?sessionId=${demo.session}`)
  if (demo.subject) pages.push(`/sessions/reports/combined?eventId=${demo.event}&subjectId=${demo.subject}`)
  if (demo.pageGroup) pages.push(`/sessions/reports/page-groups?eventId=${demo.event}&pageGroupId=${demo.pageGroup}`)
  return pages
}

async function checkAll (page, language) {
  const deadline = Date.now() + TEST_TIME - 30_000
  await api(page, 'PATCH', '/api/auth/me/', { language })
  const { results, page: tab } = await checkPages(page, await pagesToCheck(page), { deadline })
  for (const result of results.filter(r => r.notes.length)) {
    test.info().annotations.push({ type: 'Hinweis', description: `${result.url}: ${result.notes.join(', ')}` })
  }
  return { failures: failureLines(results), tab }
}

test.describe('every page opens without errors', () => {
  test.beforeEach(async ({ page }) => {
    await api(page, 'PATCH', '/api/tutorial/', QUIET_TUTORIAL)
  })

  test.afterEach(async ({ page }) => {
    await api(page, 'PATCH', '/api/auth/me/', { language: 'de' })
  })

  test('in German', async ({ page }) => {
    test.setTimeout(TEST_TIME)
    const { failures } = await checkAll(page, 'de')
    expect(failures, `Diese Seiten haben Probleme (Deutsch):\n  ${failures.join('\n  ')}`).toEqual([])
  })

  test('in English', async ({ page }) => {
    test.setTimeout(TEST_TIME)
    const { failures, tab } = await checkAll(page, 'en')
    await expect(tab.locator('html')).toHaveAttribute('lang', 'en')
    expect(failures, `Diese Seiten haben Probleme (Englisch):\n  ${failures.join('\n  ')}`).toEqual([])
  })
  test.describe('in the dark theme', () => {
    test.use({ colorScheme: 'dark' })

    test('every page stays readable', async ({ page }) => {
      test.setTimeout(TEST_TIME)
      const { failures, tab } = await checkAll(page, 'de')
      await expect(tab.locator('html')).toHaveAttribute('data-theme', 'dark')
      expect(failures, `Diese Seiten haben Probleme (dunkles Farbschema):\n  ${failures.join('\n  ')}`).toEqual([])
    })
  })

  test.describe('on a tablet held upright', () => {
    test.use({ viewport: { width: 768, height: 1024 }, hasTouch: true })

    test('every page fits', async ({ page }) => {
      test.setTimeout(TEST_TIME)
      const { failures } = await checkAll(page, 'de')
      expect(failures, `Diese Seiten haben Probleme (Tablet hochkant, 768 × 1024):\n  ${failures.join('\n  ')}`).toEqual([])
    })
  })
})
