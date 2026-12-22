import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { BACKEND, SRC, flatten, loadPlainModule, isFile, parseLocale, pythonList, read, report, routeExists, routerPaths, walk }
  from './support.js'

const routes = routerPaths()
const vueSources = walk(SRC, ['.vue']).map(file => ({ file, source: read(file) }))
const dataTours = new Set(vueSources.flatMap(({ source }) => [...source.matchAll(/\bdata-tour="([^"]+)"/g)].map(m => m[1])))
for (const { source } of vueSources.filter(({ source }) => source.includes('<PanelDock'))) {
  for (const m of source.matchAll(/\{ id: '([a-z]+)', icon: '/g)) dataTours.add(`dock-${m[1]}`)
}
for (const { id } of loadPlainModule('frontend/src/config/menuConfig.js').menuStructure) dataTours.add(`menu-${id}`)
const de = flatten(parseLocale('de').data || {})
const en = flatten(parseLocale('en').data || {})
const FAKE_PRACTICE = { practice: { event: { id: 1, name: 'Übung' }, subjects: [{ id: 1, identifier: 'P-1' }], groups: [] } }

const tourNames = (selector) => [...String(selector).matchAll(/\[data-tour="([^"]+)"\]/g)].map(m => m[1])

describe('pages and menu', () => {
  it('the router has its pages', () => {
    for (const page of ['/', '/sessions/list', '/sessions/launcher', '/sessions/history', '/admin/users', '/login']) {
      expect(routeExists(page, routes), `Seite ${page} fehlt in src/router/index.js`).toBe(true)
    }
  })

  it('every page component of the router exists', () => {
    const source = read(path.join(SRC, 'router', 'index.js'))
    const missing = [...source.matchAll(/['"]@\/((?:views|layouts)\/[^'"]+\.vue)['"]/g)]
      .map(m => m[1]).filter(file => !isFile(path.join(SRC, file)))
    expect(missing, report(missing, 'Der Router verweist auf Seiten-Dateien, die es nicht gibt:')).toEqual([])
  })

  it('every menu entry opens a page and has a name in both languages', () => {
    const { menuStructure } = loadPlainModule('frontend/src/config/menuConfig.js')
    const { areaForPath } = loadPlainModule('frontend/src/utils/permissions.js')
    const problems = []
    for (const group of menuStructure) {
      for (const key of [group.titleKey, group.descKey].filter(Boolean)) {
        if (!(key in de) || !(key in en)) problems.push(`Menügruppe ${group.id}: Text ${key} fehlt`)
      }
      const pagesOf = (item) => [item, ...(item.pages || []).flatMap(pagesOf)]
      for (const item of group.items.flatMap(pagesOf)) {
        if (!routeExists(item.route, routes)) problems.push(`${item.route}: keine Seite im Router (Tippfehler?)`)
        if (!areaForPath(item.route)) problems.push(`${item.route}: kein Rechte-Bereich (PATH_AREAS in utils/permissions.js)`)
        if (!(item.labelKey in de) || !(item.labelKey in en)) problems.push(`${item.route}: Text ${item.labelKey} fehlt`)
      }
    }
    expect(problems, report(problems, 'Menü (src/config/menuConfig.js) und Seiten passen nicht zusammen:')).toEqual([])
  })
})

describe('rights areas', () => {
  it('frontend and backend know the same areas and levels', () => {
    const frontend = loadPlainModule('frontend/src/utils/permissions.js')
    const backend = read(path.join(BACKEND, 'eeg_api', 'permissions.py'))
    const problems = []
    for (const name of ['AREAS', 'LEVELS', 'STUDY_TABS', 'OWN_AREAS', 'ADMIN_AREAS']) {
      const python = pythonList(backend, name)
      if (JSON.stringify(python) !== JSON.stringify(frontend[name])) {
        problems.push(`${name}: Backend ${JSON.stringify(python)} - Frontend ${JSON.stringify(frontend[name])}`)
      }
    }
    const tabs = frontend.STUDY_TABS.map(tab => `studies.${tab}`)
    if (JSON.stringify(frontend.STUDY_AREAS) !== JSON.stringify(['studies', 'sessions', ...tabs])) problems.push('STUDY_AREAS: studies, sessions und die Reiter')
    expect(problems, report(problems, 'Die Rechte-Listen von Frontend (utils/permissions.js) und Backend ' +
      '(eeg_api/permissions.py) unterscheiden sich:', 'Beide Listen müssen gleich sein (gleiche Namen, gleiche Reihenfolge).')).toEqual([])
  })

  it('every page area points at existing pages and known areas', () => {
    const { AREAS } = loadPlainModule('frontend/src/utils/permissions.js')
    const source = read(path.join(SRC, 'utils', 'permissions.js'))
    const block = (/const PATH_AREAS = \[([\s\S]*?)\n\]/.exec(source) || [])[1] || ''
    const entries = [...block.matchAll(/\['(\/[^']*)',\s*'(\w+)'\]/g)].map(m => [m[1], m[2]])
    expect(entries.length, 'PATH_AREAS in utils/permissions.js nicht gefunden').toBeGreaterThan(5)
    const problems = []
    for (const [prefix, area] of entries) {
      if (!AREAS.includes(area)) problems.push(`${prefix}: unbekannter Bereich "${area}"`)
      const opens = routes.some(r => r === prefix || r.startsWith(`${prefix}/`))
      if (!opens) problems.push(`${prefix}: keine Seite beginnt so (umbenannt?)`)
    }
    expect(problems, report(problems, 'Rechte je Seite (PATH_AREAS) passen nicht zu den Seiten:')).toEqual([])
  })
})

describe('tours (help menu ?)', () => {
  it('only a change to "done" while the step is shown goes on by itself', () => {
    const { shouldAdvance } = loadPlainModule('frontend/src/utils/tours.js')
    const cases = [[false, true, true], [true, true, false], [false, false, false], [true, false, false]]
    const wrong = cases.filter(([before, now, want]) => shouldAdvance(before, now) !== want)
      .map(([before, now, want]) => `vorher ${before ? 'erledigt' : 'offen'}, jetzt ${now ? 'erledigt' : 'offen'}: erwartet ${want ? 'weiter' : 'stehen bleiben'}`)
    expect(wrong, report(wrong, 'Ein wartender Rundgang-Schritt verhält sich falsch (utils/tours.js, shouldAdvance):',
      'Nur ein Wechsel von offen zu erledigt, während der Schritt zu sehen ist, darf ihn weiterschalten.')).toEqual([])
  })

  it('every step finds its page and its element', () => {
    const { TOURS } = loadPlainModule('frontend/src/utils/tours.js')
    const problems = []
    for (const tour of TOURS) {
      if (tour.needs && !routeExists(tour.needs, routes)) problems.push(`${tour.id}: needs ${tour.needs} ist keine Seite`)
      for (const step of tour.steps) {
        const label = `${tour.id}.${step.key}`
        let route = step.route
        if (typeof route === 'function') {
          try {
            route = route(FAKE_PRACTICE)
          } catch {
            route = ''
          }
        }
        if (route && !routeExists(route, routes)) problems.push(`${label}: Seite ${route} gibt es nicht`)
        const target = step.target
        if (target && !/^[.#[]/.test(target) && !/[\s>:]/.test(target) && !dataTours.has(target)) {
          problems.push(`${label}: kein Element mit data-tour="${target}" in den Komponenten`)
        }
        if (target && target.startsWith('.')) {
          const name = target.slice(1).split(/[\s.:[>]/)[0]
          if (!vueSources.some(({ source }) => source.includes(name))) problems.push(`${label}: CSS-Klasse ${target} kommt nirgends vor`)
        }
        const waits = typeof step.waitFor === 'string' ? [step.waitFor] : step.waitFor?.gone ? [step.waitFor.gone] : []
        for (const name of waits.flatMap(tourNames)) {
          if (!dataTours.has(name)) problems.push(`${label}: wartet auf data-tour="${name}", das es nicht gibt`)
        }
        if (step.waitFor?.route && !routeExists(step.waitFor.route, routes)) {
          problems.push(`${label}: wartet auf die Seite ${step.waitFor.route}, die es nicht gibt`)
        }
      }
    }
    expect(problems, report(problems, 'Touren zeigen ins Leere (src/utils/tours.js):',
      'Ein Element hat sein data-tour="..." verloren oder eine Seite wurde umbenannt. Die Markierung wieder anbringen ' +
      'oder die Tour anpassen.')).toEqual([])
  })
})
