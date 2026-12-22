import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { ICONS, ICON_NAMES } from '@/utils/icons'
import { EXPERIMENT_ICONS, PACK_ICONS, TEMPLATE_PLACES, packsFor, taskAdded, taskComponentName } from '@/utils/templates'
import { MODULES, MODULE_IDS, cleanHidden, moduleOf, routeHidden } from '@/utils/modules'
import { menuStructure } from '@/config/menuConfig'
import { menuPages, menuRoutes } from './menuPages'
import { TOURS, availableTours } from '@/utils/tours'
import { roadmapSteps } from '@/utils/roadmap'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..')
const SRC = path.join(ROOT, 'src')
const read = (...parts) => fs.readFileSync(path.join(ROOT, ...parts), 'utf8')
const walk = (dir, out = []) => {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) walk(full, out)
    else if (/\.(vue|js|json)$/.test(entry.name)) out.push(full)
  }
  return out
}
const FILES = walk(SRC)
const locale = (language) => JSON.parse(read('src', 'locales', `${language}.json`))
const lookup = (data, key) => key.split('.').reduce((node, part) => node?.[part], data)

describe('the symbols of the app', () => {
  it('every symbol is drawn from plain paths on the grid of the logo', () => {
    expect(ICON_NAMES.length).toBeGreaterThan(60)
    for (const name of ICON_NAMES) {
      expect(ICONS[name].length, name).toBeGreaterThan(0)
      for (const d of ICONS[name]) expect(d, name).toMatch(/^M[\d.\s-]/)
      for (const match of ICONS[name].join(' ').matchAll(/M(-?[\d.]+)[ ,](-?[\d.]+)/g)) {
        const [x, y] = [Number(match[1]), Number(match[2])]
        expect(x >= 0 && x <= 24 && y >= 0 && y <= 24, `${name} M${x} ${y}`).toBe(true)
      }
    }
    expect(ICONS.pulse).toEqual(['M2 12h3.5l2-5 3 10 3-14 3 13 2-4H22'])
  })

  it('every symbol the pages ask for exists', () => {
    const asked = new Set()
    for (const file of FILES) {
      const text = fs.readFileSync(file, 'utf8')
      for (const match of text.matchAll(/<AppIcon[^>]*?\sname="([a-zA-Z]+)"/g)) asked.add(match[1])
      for (const match of text.matchAll(/<AppIcon[^>]*?:name="([^"]+)"/g)) {
        for (const word of match[1].matchAll(/(?:^|[?:|]\s*)'([a-zA-Z]+)'/g)) asked.add(word[1])
      }
    }
    const fromData = [...menuStructure.flatMap(section => section.items.map(entry => entry.icon)), ...menuPages.map(page => page.icon).filter(Boolean), ...MODULES.map(module => module.icon),
      ...Object.values(PACK_ICONS), ...Object.values(EXPERIMENT_ICONS)]
    for (const name of fromData) asked.add(name)
    for (const match of read('src', 'addons', 'tasks', 'index.js').matchAll(/icon: '([a-zA-Z]+)'/g)) asked.add(match[1])
    for (const match of read('src', 'utils', 'analysisBuilder.js').matchAll(/icon: '([a-zA-Z]+)'/g)) asked.add(match[1])
    const blocks = /export const BLOCK_ICONS = \{([^}]*)\}/.exec(read('src', 'utils', 'analysisBuilder.js'))[1]
    for (const match of blocks.matchAll(/: '([a-zA-Z]+)'/g)) asked.add(match[1])
    expect([...asked].filter(name => !ICONS[name])).toEqual([])
    expect(asked.size).toBeGreaterThan(50)
  })

  it('no coloured emoji is left in the pages, the texts or the data of the app', () => {
    const EMOJI = /[\u{1F000}-\u{1FAFF}⚡✅✨❓⏳⭐❌]|.️/u
    const found = []
    for (const file of FILES) {
      fs.readFileSync(file, 'utf8').split('\n').forEach((line, index) => {
        if (EMOJI.test(line)) found.push(`${path.relative(SRC, file)}:${index + 1}`)
      })
    }
    expect(found).toEqual([])
  })

  it('lists of tours and guides show words, no symbol for every entry', () => {
    for (const item of TOURS) expect(item.icon, item.id).toBeUndefined()
    expect(read('src', 'utils', 'guides.js')).not.toMatch(/icon:/)
    for (const file of ['components/tour/TourMenu.vue', 'components/tour/TourList.vue', 'components/tour/TourOverlay.vue',
      'views/GuidesView.vue']) {
      expect(fs.readFileSync(path.join(SRC, file), 'utf8'), file).not.toMatch(/\{\{ (item|guide|feature|tour\.state\.tour|tour\.suggested\.value)\.icon \}\}/)
    }
    expect(read('src', 'config', 'languageConfig.js')).not.toMatch(/emoji/)
  })
})

describe('ready content where it is needed', () => {
  const PACKS = [
    { id: 'markers', kind: 'markers' }, { id: 'mood', kind: 'form' }, { id: 'texts', kind: 'texts' },
    { id: 'consent', kind: 'consent' }, { id: 'demographics', kind: 'form' }
  ]

  it('each page shows its own kind of packs', () => {
    expect(packsFor(PACKS, 'forms').map(pack => pack.id)).toEqual(['mood', 'demographics'])
    expect(packsFor(PACKS, 'components').map(pack => pack.id)).toEqual(['texts', 'consent'])
    expect(packsFor(PACKS, 'markers').map(pack => pack.id)).toEqual(['markers'])
    expect(packsFor(PACKS, 'nonsense')).toEqual([])
    expect(packsFor(null, 'forms')).toEqual([])
    expect(TEMPLATE_PLACES.components.tasks).toBe(true)
    const server = read('..', 'backend', 'eeg_api', 'services', 'templates.py')
    const kinds = new Set([...server.slice(server.indexOf('\nPACKS = {')).matchAll(/: \('([a-z]+)', \(/g)].map(match => match[1]))
    expect([...kinds].filter(kind => !Object.values(TEMPLATE_PLACES).some(place => place.kinds.includes(kind)))).toEqual([])
  })

  it('a ready task counts as there in either language', () => {
    expect(taskComponentName(' Oddball (Töne) ', 'de')).toBe('Vorlage – Oddball (Töne)')
    expect(taskComponentName('Oddball (tones)', 'en')).toBe('Template – Oddball (tones)')
    const titles = { de: 'Oddball (Töne)', en: 'Oddball (tones)' }
    expect(taskAdded(titles, [{ name: 'template – oddball (TONES)' }])).toBe(true)
    expect(taskAdded(titles, [{ name: 'Vorlage – Stroop' }])).toBe(false)
  })

  it('the page "Vorlagen" is gone - its content is on four pages, the ready experiments on the appointments', () => {
    expect(menuRoutes).not.toContain('/events/templates')
    expect(fs.existsSync(path.join(SRC, 'views', 'events', 'TemplatesView.vue'))).toBe(false)
    expect(read('src', 'router', 'index.js')).toMatch(/path: 'events\/templates',\s*redirect: '\/events\/page-groups'/)
    for (const [file, place] of [['views/events/ComponentManagerView.vue', 'components'], ['views/metadata/MetaDataGroupView.vue', 'forms'],
      ['views/triggers/TriggerGroupView.vue', 'markers'], ['views/events/PageGroupView.vue', 'appointments']]) {
      expect(fs.readFileSync(path.join(SRC, file), 'utf8'), file).toContain(`<TemplatePicker place="${place}"`)
    }
    expect(read('src', 'components', 'domain', 'TemplatePicker.vue')).toContain('data-testid="experiment-grid"')
    for (const item of TOURS) expect(JSON.stringify(item.steps), item.id).not.toContain('/events/templates')
  })
})

describe('areas a lab can hide', () => {
  it('every area names pages of the menu, and the server knows the same areas', () => {
    const old = ['/sessions/lsl', '/sessions/heartrate']
    for (const route of old) expect(read('src', 'router', 'index.js')).toMatch(new RegExp(`path: '${route.slice(1)}',\\s*redirect: \\(to\\) => \\(\\{ path: '/sessions/devices'`))
    const pages = [...menuRoutes, ...old]
    for (const module of MODULES) {
      for (const start of module.routes) expect(pages.some(route => route === start || route.startsWith(`${start}/`)), `${module.id} ${start}`).toBe(true)
    }
    const server = read('..', 'backend', 'eeg_api', 'models', 'system_settings.py')
    const ids = /OPTIONAL_MODULES = \(([^)]*)\)/.exec(server)[1].match(/'([a-z_]+)'/g).map(word => word.slice(1, -1))
    expect(ids).toEqual(MODULE_IDS)
    for (const language of ['de', 'en']) {
      const data = locale(language)
      for (const id of MODULE_IDS) {
        for (const key of [`modules.items.${id}.title`, `modules.items.${id}.text`]) expect(typeof lookup(data, key), `${language} ${key}`).toBe('string')
      }
    }
  })

  it('a page belongs to at most one area, only the page of the devices to two; the core of a study never', () => {
    expect(moduleOf('/sessions/lsl')?.id).toBe('biosignals')
    expect(moduleOf('/masterdata/eeg-channels?x=1')?.id).toBe('biosignals')
    expect(moduleOf('/stimuli/items')?.id).toBe('presentation')
    expect(moduleOf('/sessions/analysis/builder#addons')?.id).toBe('analysis_builder')
    expect(moduleOf('/sessions/analysis')).toBeNull()
    expect(moduleOf('/sessions/heartrates')).toBeNull()
    for (const route of ['/events', '/events/page-groups', '/sessions/list', '/metadata/groups', '/masterdata/subjects', '/admin/settings']) {
      expect(moduleOf(route), route).toBeNull()
    }
    const all = MODULES.flatMap(module => module.routes)
    expect(all.filter((route, i) => all.indexOf(route) !== i)).toEqual(['/sessions/devices'])
  })

  it('hidden is hidden only for the parts the lab switched off', () => {
    expect(routeHidden('/sessions/heartrate', ['heartrate'])).toBe(true)
    expect(routeHidden('/sessions/heartrate', [])).toBe(false)
    expect(routeHidden('/sessions/heartrate', undefined)).toBe(false)
    expect(routeHidden('/sessions/devices', ['heartrate'])).toBe(false)
    expect(routeHidden('/sessions/devices', ['biosignals'])).toBe(false)
    expect(routeHidden('/sessions/devices', ['heartrate', 'biosignals'])).toBe(true)
    expect(routeHidden('/events', ['heartrate', 'biosignals'])).toBe(false)
    expect(cleanHidden(['heartrate', 'nonsense', 'biosignals', 'heartrate'])).toEqual(['biosignals', 'heartrate'])
    expect(cleanHidden('heartrate')).toEqual([])
  })

  it('a hidden area brings no tour, but the rights stay as they are', () => {
    const hidden = ['markers', 'biosignals']
    const auth = {
      isSubjectOnly: { value: false }, subject: { value: null }, can: () => true,
      canOpen: () => true, offers: (route) => !routeHidden(route, hidden)
    }
    const ids = availableTours(auth).map(item => item.id)
    expect(ids).not.toContain('build_markers')
    expect(ids).toContain('devices')
    expect(availableTours({ ...auth, offers: (route) => !routeHidden(route, [...hidden, 'heartrate']) }).map(item => item.id)).not.toContain('devices')
    expect(ids).toContain('basics')
    expect(ids).toContain('build_form')
    expect(availableTours({ ...auth, offers: undefined }).map(item => item.id)).toContain('build_markers')
    const authFile = read('src', 'composables', 'useAuth.js')
    expect(authFile).toMatch(/const offers = \(path\) => canOpen\(path\) && !isHidden\(path\)/)
    expect(read('src', 'router', 'index.js')).toContain('if (!auth.canOpen(to.path))')
    const data = { event: { id: 1 }, steps: ['design', 'subjects', 'devices', 'sessions', 'evaluate'].map(key => ({ key, state: 'open' })) }
    expect(roadmapSteps(data, { skip: ['devices'] }).map(step => step.key)).toEqual(['design', 'subjects', 'sessions', 'evaluate'])
    expect(roadmapSteps(data).length).toBe(5)
    for (const file of ['layouts/MainLayout.vue', 'components/ui/QuickSearch.vue', 'components/home/RoadmapCard.vue', 'views/categories/CategoryManagerView.vue']) {
      expect(fs.readFileSync(path.join(SRC, file), 'utf8'), file).toContain('auth.offers')
    }
  })
})
