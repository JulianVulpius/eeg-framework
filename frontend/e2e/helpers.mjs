import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect } from '@playwright/test'

export const ADMIN = { username: 'e2e-admin', password: 'E2e-Test-Passwort-2026', first_name: 'Test', last_name: 'Admin' }

export const DEMO = 'Emotionsstudie 2026'

export const VERSION = fs.readFileSync(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'VERSION'), 'utf8').trim()
export const QUIET_TUTORIAL = Object.freeze({ welcome_seen: true, help_hint_seen: true })

export const EMPTY_URL = `http://127.0.0.1:${Number(process.env.EEG_E2E_EMPTY_PORT || 8011)}`

export const tourCard = (page) => page.locator('.tour-card')

export const box = async (locator) => {
  const rect = await locator.boundingBox()
  return { left: rect.x, top: rect.y, right: rect.x + rect.width, bottom: rect.y + rect.height }
}

export async function expectCardBeside (page, locator) {
  await expect.poll(async () => {
    const [card, other] = [await box(tourCard(page)), await box(locator)]
    return card.right <= other.left || card.left >= other.right || card.bottom <= other.top || card.top >= other.bottom
  }).toBe(true)
}

export async function startTour (page, title) {
  await page.goto('/guides?tab=tours')
  await page.getByTestId('tour-list').locator('.tour-item').filter({ hasText: title }).first().click()
  await expect(tourCard(page)).toBeVisible()
}

export async function startPageTour (page, route) {
  await page.goto(route)
  await page.locator('[data-tour="help-button"] .help-button').click()
  await page.getByTestId('page-tour').click()
}

export async function chooseOption (scope, text) {
  const box = scope.getByRole('combobox').first()
  await box.click()
  await box.fill(text)
  await scope.getByRole('option', { name: text }).first().click()
}

export async function rowAction (row, key) {
  const button = row.getByTestId(`row-${key}`)
  if (await button.count()) return button.first().click()
  await row.getByTestId('row-menu').click()
  await row.page().getByRole('menu').getByTestId(`row-${key}`).click()
}

export const openRow = (row) => row.locator('.row-name, a').first().click()

export async function menuChoice (button, key) {
  await button.click()
  await button.page().getByRole('menu').getByTestId(`row-${key}`).click()
}

export async function api (page, method, url, data) {
  const cookies = await page.context().cookies()
  const token = cookies.find(c => c.name === 'csrftoken')?.value || ''
  const response = await page.request.fetch(url, { method, data, headers: { 'X-CSRFToken': token } })
  if (!response.ok()) throw new Error(`${method} ${url}: ${response.status()} ${await response.text()}`)
  return response.status() === 204 ? null : response.json()
}

const SRC = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'src')

function flatKeys (object, prefix = '', out = new Set()) {
  for (const [key, value] of Object.entries(object)) {
    if (value && typeof value === 'object') flatKeys(value, `${prefix}${key}.`, out)
    else out.add(`${prefix}${key}`)
  }
  return out
}
const TEXT_KEYS = flatKeys(JSON.parse(fs.readFileSync(path.join(SRC, 'locales', 'de.json'), 'utf8')))

export function routerPages (skip = []) {
  const source = fs.readFileSync(path.join(SRC, 'router', 'index.js'), 'utf8')
  const pages = [...source.matchAll(/\bpath:\s*'([^']*)'/g)].map(m => m[1])
    .filter(p => !p.includes('pathMatch') && !p.includes(':'))
    .map(p => (p.startsWith('/') ? p : `/${p}`))
  return [...new Set(pages)].filter(p => !skip.includes(p))
}

const EXPECTED_NOISE = /:8001|ERR_CONNECTION_REFUSED|WebSocket|Failed to load resource|AxiosError|Request failed with status code|Network Error/i

export const PAGE_TIMEOUT = 15_000

function watchPage (page) {
  const problems = []
  const notes = []
  const state = { crashed: false }
  const onError = (error) => problems.push(`JavaScript-Fehler: ${error.message}`)
  const onCrash = () => {
    state.crashed = true
    problems.push('der Browser-Tab ist abgestürzt (Page crashed)')
  }
  const onConsole = (message) => {
    const text = message.text()
    if (message.type() === 'error' && !EXPECTED_NOISE.test(text) && !EXPECTED_NOISE.test(message.location()?.url || '')) {
      problems.push(`Fehlermeldung in der Konsole: ${text}`)
    }
  }
  const onResponse = (response) => {
    const url = response.url()
    if (!url.includes('/api/')) return
    if (response.status() >= 500) problems.push(`Serverfehler ${response.status()}: ${url}`)
    else if ([403, 404].includes(response.status())) notes.push(`${response.status()}: ${url}`)
  }
  page.on('pageerror', onError)
  page.on('console', onConsole)
  page.on('response', onResponse)
  page.on('crash', onCrash)
  return {
    problems,
    notes,
    unreachable: false,
    get crashed () { return state.crashed },
    stop () {
      page.off('pageerror', onError)
      page.off('console', onConsole)
      page.off('response', onResponse)
      page.off('crash', onCrash)
    }
  }
}

const A11Y_MAX = 6

export function accessibilityProblems (page) {
  return page.evaluate(() => {
    const problems = []
    const visible = (el) => {
      if (el.closest('[aria-hidden="true"], [hidden], [inert]')) return false
      const style = getComputedStyle(el)
      return style.visibility !== 'hidden' && style.display !== 'none' && el.getClientRects().length > 0
    }
    const text = (el) => (el?.textContent || '').replace(/\s+/g, ' ').trim()
    const byIds = (ids) => String(ids || '').split(/\s+/).map(id => id && document.getElementById(id))
      .filter(Boolean).map(text).join(' ').trim()
    const describe = (el) => {
      const classes = [...el.classList].slice(0, 2).map(c => `.${c}`).join('')
      const column = el.closest('th') ? text(el.closest('th')).slice(0, 30) : ''
      const area = column ? `Spalte ${column}` : (el.closest('[data-tour]')?.getAttribute('data-tour') ||
        el.closest('header, nav, aside, .modal, .card, section, form')?.classList?.[0] || '')
      return `<${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ''}${classes}>${area ? ` in "${area}"` : ''}`
    }
    const nameOf = (el) => {
      const label = el.getAttribute('aria-label')?.trim() || byIds(el.getAttribute('aria-labelledby'))
      if (label) return label
      const copy = el.cloneNode(true)
      copy.querySelectorAll('[aria-hidden="true"]').forEach(node => node.remove())
      const alts = [...copy.querySelectorAll('img[alt]')].map(img => img.getAttribute('alt')).join(' ').trim()
      return text(copy) || alts || el.getAttribute('title')?.trim() || el.getAttribute('value')?.trim() || ''
    }
    const controls = 'button, a[href], [role="button"], [role="link"], [role="tab"], [role="menuitem"], [role="switch"]'
    for (const el of document.querySelectorAll(controls)) {
      if (visible(el) && !nameOf(el)) {
        problems.push(`Knopf/Link ohne Namen: ${describe(el)} - Text, aria-label oder title ergänzen`)
      }
    }
    const fields = 'input:not([type=hidden]):not([type=submit]):not([type=button]):not([type=reset]):not([type=image]), select, textarea'
    for (const el of document.querySelectorAll(fields)) {
      if (!visible(el)) continue
      const labelled = el.getAttribute('aria-label')?.trim() || byIds(el.getAttribute('aria-labelledby')) ||
        [...(el.labels || [])].some(label => text(label)) || el.getAttribute('title')?.trim() ||
        el.getAttribute('placeholder')?.trim()
      if (!labelled) problems.push(`Eingabefeld ohne Beschriftung: ${describe(el)} - <label for>, aria-label oder title`)
    }
    for (const img of document.querySelectorAll('img')) {
      if (visible(img) && !img.hasAttribute('alt')) problems.push(`Bild ohne alt: ${describe(img)} - alt="" für reine Zierde`)
    }
    const counts = new Map()
    for (const el of document.querySelectorAll('[id]')) if (el.id) counts.set(el.id, (counts.get(el.id) || 0) + 1)
    for (const [id, count] of counts) {
      if (count > 1) problems.push(`id "${id}" gibt es ${count}-mal - eine Beschriftung (for) trifft dann das falsche Feld`)
    }
    return problems
  })
}

const CONTRAST_MAX = 5

export function contrastProblems (page) {
  return page.evaluate(() => {
    const parse = (color) => {
      const match = String(color).match(/rgba?\(([^)]+)\)/)
      if (!match) return null
      const parts = match[1].split(/[, /]+/).map(Number)
      return { r: parts[0], g: parts[1], b: parts[2], a: parts.length > 3 ? parts[3] : 1 }
    }
    const over = (top, under) => ({ r: top.r * top.a + under.r * (1 - top.a), g: top.g * top.a + under.g * (1 - top.a),
      b: top.b * top.a + under.b * (1 - top.a), a: 1 })
    const luminance = ({ r, g, b }) => {
      const channel = (value) => { value /= 255; return value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4 }
      return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)
    }
    const ratio = (one, two) => {
      const [light, dark] = [luminance(one), luminance(two)].sort((a, b) => b - a)
      return (light + 0.05) / (dark + 0.05)
    }
    const hex = ({ r, g, b }) => '#' + [r, g, b].map(value => Math.round(value).toString(16).padStart(2, '0')).join('')
    const moving = (el) => {
      for (let node = el; node && node.nodeType === 1; node = node.parentElement) {
        if (node.getAnimations && node.getAnimations().some(animation => animation.playState === 'running')) return true
      }
      return false
    }
    const background = (el) => {
      const layers = []
      for (let node = el; node && node.nodeType === 1; node = node.parentElement) {
        const style = getComputedStyle(node)
        if (style.backgroundImage && style.backgroundImage !== 'none') return null
        const color = parse(style.backgroundColor)
        if (color && color.a > 0) {
          layers.push(color)
          if (color.a === 1) break
        }
      }
      const root = parse(getComputedStyle(document.documentElement).backgroundColor)
      let result = root && root.a === 1 ? root : { r: 255, g: 255, b: 255, a: 1 }
      for (const layer of layers.reverse()) result = over(layer, result)
      return result
    }
    const off = '[disabled], [aria-disabled="true"], .disabled-card'
    const found = new Map()
    const note = (foreground, back, needed, example, what) => {
      const value = ratio(foreground, back)
      if (value >= needed) return
      const key = `${hex(foreground)} auf ${hex(back)}`
      if (!found.has(key)) found.set(key, `Kontrast ${value.toFixed(2)} statt ${needed} (${key}): ${what} „${example.slice(0, 40)}“`)
    }
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const words = node.textContent.trim()
      const el = node.parentElement
      if (words.length < 2 || !el || el.closest(`[aria-hidden="true"], svg, option, ${off}`)) continue
      if (!el.getClientRects().length) continue
      const style = getComputedStyle(el)
      if (style.visibility === 'hidden' || style.display === 'none' || moving(el)) continue
      let opacity = 1
      for (let up = el; up && up.nodeType === 1; up = up.parentElement) opacity *= Number(getComputedStyle(up).opacity)
      const back = background(el)
      const color = parse(style.color)
      if (!back || !color || opacity === 0) continue
      const size = parseFloat(style.fontSize)
      const large = size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700)
      const classes = [...el.classList].slice(0, 2).map(name => `.${name}`).join('')
      note(over({ ...color, a: color.a * opacity }, back), back, large ? 3 : 4.5, words, `<${el.tagName.toLowerCase()}${classes}>`)
    }
    for (const field of document.querySelectorAll('input[placeholder], textarea[placeholder]')) {
      if (!field.getClientRects().length || field.value || field.matches(off) || field.closest(off) || moving(field)) continue
      const color = parse(getComputedStyle(field, '::placeholder').color)
      const back = background(field)
      if (color && back) note(over(color, back), back, 4.5, field.getAttribute('placeholder'), 'Platzhalter')
    }
    return [...found.values()]
  })
}

const LAYOUT_MAX = 5

function layoutProblems (page) {
  return page.evaluate(() => {
    const problems = []
    const root = document.documentElement
    if (root.scrollWidth - root.clientWidth > 2) problems.push(`die Seite ist ${root.scrollWidth - root.clientWidth} px breiter als das Fenster`)
    const tooHigh = document.querySelector('.layout-wrapper') ? root.scrollHeight - root.clientHeight : 0
    if (tooHigh > 2) problems.push(`Kopfzeile und Menü rutschen beim Rollen ${tooHigh} px aus dem Fenster`)
    const describe = (el) => `<${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ''}${[...el.classList].slice(0, 2).map(name => `.${name}`).join('')}>`
    const seen = new Set()
    const note = (el, text) => {
      const key = `${describe(el)} ${text.replace(/\d+/g, 'n')}`
      if (!seen.has(key)) { seen.add(key); problems.push(`${describe(el)} ${text}`) }
    }
    const controls = 'input:not([type=checkbox]):not([type=radio]):not([type=hidden]):not([type=range]):not([type=color]):not([type=file]), ' +
      'select, textarea, button, a.btn-primary, a.btn-secondary'
    for (const el of document.querySelectorAll(controls)) {
      const box = el.getBoundingClientRect()
      if (!box.width || !box.height || el.closest('[aria-hidden="true"], [hidden], .sr-only, .skip-link')) continue
      const style = getComputedStyle(el)
      if (style.visibility === 'hidden' || style.display === 'none' || style.position === 'fixed') continue
      if (/^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName) && box.width < 44) note(el, `ist nur ${Math.round(box.width)} px breit`)
      if (/^(BUTTON|A)$/.test(el.tagName) && el.scrollWidth - el.clientWidth > 2) {
        note(el, `"${el.textContent.trim().slice(0, 40)}": der Text ist ${el.scrollWidth - el.clientWidth} px breiter als der Knopf`)
      }
      const frame = el.closest('.card, .tour-card, .modal-content, .help-panel')
      let inScroller = false
      for (let parent = el.parentElement; frame && parent && parent !== frame; parent = parent.parentElement) {
        if (/(auto|scroll)/.test(getComputedStyle(parent).overflowX)) { inScroller = true; break }
      }
      if (frame && frame !== el && !inScroller) {
        const edge = frame.getBoundingClientRect()
        const out = Math.max(box.right - edge.right, edge.left - box.left)
        if (out > 2) note(el, `"${el.textContent.trim().slice(0, 40)}" steht ${Math.round(out)} px über ${describe(frame)} hinaus`)
      }
      let scrolls = false
      for (let parent = el.parentElement; parent && parent !== document.body; parent = parent.parentElement) {
        const overflow = getComputedStyle(parent).overflowX
        if (/(auto|scroll)/.test(overflow)) { scrolls = true; break }
        if (/(hidden|clip)/.test(overflow)) {
          const frame = parent.getBoundingClientRect()
          const out = Math.max(box.right - frame.right, frame.left - box.left)
          if (out > 2) note(el, `ragt ${Math.round(out)} px aus ${describe(parent)} heraus und ist dort abgeschnitten`)
          break
        }
      }
      if (!scrolls && box.right > window.innerWidth + 2) note(el, `liegt ${Math.round(box.right - window.innerWidth)} px rechts außerhalb des Fensters`)
    }
    return problems
  })
}

function firstOf (found, max, topic, things) {
  const lines = found.slice(0, max).map(problem => `${topic}: ${problem}`)
  return found.length > max ? [...lines, `${topic}: ... und ${found.length - max} weitere ${things}`] : lines
}

export async function checkPage (page, url, { allowForbidden = false, timeout = PAGE_TIMEOUT } = {}) {
  const watch = watchPage(page)
  try {
    await page.goto(url, { timeout })
    const shown = await page.locator('#main-content, .auth-card, #app').first()
      .waitFor({ state: 'visible', timeout }).then(() => true, () => false)
    if (!shown) {
      const title = await page.title().catch(() => '')
      const where = (() => { try { return new URL(page.url()).pathname } catch { return page.url() } })()
      watch.problems.push(/django/i.test(title)
        ? `zeigt eine Seite von Django ("${title}", ${where}) statt der App - die Adresse kollidiert mit einer ` +
          'Adresse des Servers (backend/core/urls.py, SERVER_PREFIXES)'
        : `nach ${timeout / 1000} s ist von der App nichts zu sehen (Seitentitel "${title}", Adresse ${where})`)
      watch.unreachable = true
      return watch
    }
    await page.waitForLoadState('networkidle', { timeout: 4000 }).catch(() => {})
    await page.waitForTimeout(250)
    const pathname = new URL(page.url()).pathname
    if (!allowForbidden && pathname.startsWith('/forbidden')) watch.problems.push('landet auf "Kein Zugriff" (/forbidden)')
    if (pathname.startsWith('/login')) watch.problems.push('landet auf der Anmeldung (abgemeldet?)')
    if (await page.locator('.not-found').count()) watch.problems.push('zeigt "Diese Seite existiert nicht" (404)')
    const text = await page.locator('body').innerText()
    const raw = [...new Set(text.match(/[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+/g) || [])].filter(t => TEXT_KEYS.has(t))
    if (raw.length) watch.problems.push(`rohe Textschlüssel statt Text: ${raw.slice(0, 8).join(', ')}`)
    const a11y = await accessibilityProblems(page).catch(() => [])
    watch.problems.push(...firstOf(a11y, A11Y_MAX, 'Barrierefreiheit', 'Stellen'))
    const faint = await contrastProblems(page).catch(() => [])
    watch.problems.push(...firstOf(faint, CONTRAST_MAX, 'Lesbarkeit', 'Farbpaare'))
    const layout = await layoutProblems(page).catch(() => [])
    watch.problems.push(...firstOf(layout, LAYOUT_MAX, 'Platz', 'Stellen'))
  } catch (error) {
    watch.problems.push(`lässt sich nicht öffnen: ${String(error?.message || error).split('\n')[0]}`)
    watch.unreachable = true
  } finally {
    watch.stop()
  }
  return watch
}

export async function checkPages (page, urls, { deadline = Infinity, ...options } = {}) {
  const results = []
  let current = null
  let crashed = false
  const use = (tab) => {
    current = tab
    crashed = false
    tab.on('crash', () => { crashed = true })
  }
  const usable = async () => !crashed && !current.isClosed() && await Promise.race([
    current.evaluate(() => true).then(() => true, () => false),
    new Promise(resolve => setTimeout(() => resolve(false), 3000))
  ])
  use(page)
  let unreachableInARow = 0
  for (const [index, url] of urls.entries()) {
    if (Date.now() > deadline) {
      results.push({ url: '(Zeit abgelaufen)', notes: [],
        problems: [`${urls.length - index} Seite(n) nicht mehr geprüft: ${urls.slice(index).join(', ')}`] })
      break
    }
    if (!(await usable())) use(await current.context().newPage())
    const result = await checkPage(current, url, options)
    results.push({ url, problems: result.problems, notes: result.notes })
    unreachableInARow = result.unreachable ? unreachableInARow + 1 : 0
    if (unreachableInARow >= 3 && index < urls.length - 1) {
      results.push({ url: '(Abbruch)', notes: [],
        problems: [`${unreachableInARow} Seiten nacheinander ließen sich nicht öffnen - läuft der Testserver noch? ` +
          `Nicht geprüft: ${urls.slice(index + 1).join(', ')}`] })
      break
    }
  }
  return { results, page: current }
}

export const failureLines = (results) =>
  results.filter(r => r.problems.length).map(r => `${r.url}\n      ${r.problems.join('\n      ')}`)

export async function loginAs (page, username, password) {
  await page.request.get('/api/auth/state/')
  const token = (await page.context().cookies()).find(c => c.name === 'csrftoken')?.value || ''
  const response = await page.request.post('/api/auth/login/', { data: { username, password }, headers: { 'X-CSRFToken': token } })
  if (!response.ok()) throw new Error(`Login ${username}: ${response.status()} ${await response.text()}`)
}

export async function demoIds (page) {
  const events = await api(page, 'GET', '/api/events/')
  const event = events.find(study => study.name === DEMO)
  if (!event) return { event: null, session: null, subject: null, pageGroup: null }
  const sessions = await api(page, 'GET', `/api/sessions/?event=${event.id}`)
  const first = (Array.isArray(sessions) ? sessions : sessions.results || [])[0]
  return { event: event.id, session: first?.id ?? null, subject: first?.subject ?? null, pageGroup: first?.page_group ?? null }
}
