import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { quickActions } from '@/config/menuConfig'
import {
  ADMIN_PATH, LEARNING_PATH, TOURS, nextInPath, pageTour, pathProgress, recommendedTour, shouldAdvance, stepKeys, waitDone
} from '@/utils/tours'
import { DEFAULT_PREFERENCES, PREFERENCE_CHOICES, applyPreferences, toastDuration, toastPlacement, withDefaults } from '@/utils/preferences'
import { passwordChecks, passwordOk, usernameOk } from '@/utils/passwordRules'
import { isShortcutKey } from '@/utils/shortcuts'
import { preflightIcon, preflightState } from '@/utils/preflight'
import { isFullscreen, toggleFullscreen } from '@/utils/fullscreen'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const SRC = path.resolve(HERE, '..', '..', 'src')
const BACKEND = path.resolve(HERE, '..', '..', '..', 'backend', 'eeg_api')
const locale = (name) => JSON.parse(fs.readFileSync(path.join(SRC, 'locales', `${name}.json`), 'utf8'))
const lookup = (doc, key) => key.split('.').reduce((node, part) => (node == null ? undefined : node[part]), doc)
const tour = (id) => TOURS.find(t => t.id === id)
const all = TOURS

describe('tours: a step that is already done waits for "Weiter" (iteration 29)', () => {
  it('only a change to "done" while the step is shown goes on by itself', () => {
    expect(shouldAdvance(false, true)).toBe(true)
    expect(shouldAdvance(true, true)).toBe(false)
    expect(shouldAdvance(false, false)).toBe(false)
    expect(shouldAdvance(true, false)).toBe(false)
  })

  it('a page whose address follows a pattern can be waited for', () => {
    const wait = { routeMatch: '^/events/\\d+$' }
    expect(waitDone(wait, null, '/events/12')).toBe(true)
    expect(waitDone(wait, null, '/events/pages')).toBe(false)
    expect(waitDone(wait, null, '')).toBe(false)
  })
})

describe('tours: the learning path (iteration 29, one path since the help was tidied up)', () => {
  const done = []
  it('every tour on a path exists, the hands-on tours are on a path and every other tour explains a page', () => {
    const ids = new Set(all.map(t => t.id))
    for (const id of [...LEARNING_PATH, ...ADMIN_PATH]) expect(ids.has(id) ? id : `${id} fehlt`).toBe(id)
    for (const t of all.filter(item => item.id.startsWith('build_'))) expect(LEARNING_PATH).toContain(t.id)
    for (const t of all.filter(item => item.id.startsWith('admin_'))) expect(ADMIN_PATH).toContain(t.id)
    for (const t of all.filter(item => !LEARNING_PATH.includes(item.id) && !ADMIN_PATH.includes(item.id))) {
      expect((t.pages || []).length, t.id).toBeGreaterThan(0)
    }
  })

  it('the next tour is the next one of the path that is available and not done', () => {
    expect(nextInPath(all, done, 'basics').id).toBe('build_question')
    expect(nextInPath(all, ['build_form'], 'build_question').id).toBe('build_appointment')
    expect(nextInPath(all, done, 'admin_role').id).toBe('admin_user')
    expect(nextInPath(all, done, 'build_analysis')).toBe(null)
    expect(nextInPath(all, done, 'admin')).toBe(null)
    expect(nextInPath(all, done, 'lsl')).toBe(null)
    const withoutForms = all.filter(t => t.id !== 'build_form')
    expect(nextInPath(withoutForms, done, 'build_question').id).toBe('build_appointment')
  })

  it('the help menu recommends the first open tour of the path and counts the path', () => {
    expect(recommendedTour(all, []).id).toBe('basics')
    expect(recommendedTour(all, ['basics']).id).toBe('build_question')
    expect(recommendedTour(all, LEARNING_PATH)).toBe(null)
    expect(pathProgress(all, ['basics', 'session'])).toEqual({ done: 1, total: LEARNING_PATH.length })
    expect(pathProgress(all, ['admin_role'], ADMIN_PATH)).toEqual({ done: 1, total: ADMIN_PATH.length })
  })

  it('a page is explained by the tour with the longest matching start', () => {
    expect(pageTour(all, '/sessions/analysis/builder/3').id).toBe('builder')
    expect(pageTour(all, '/sessions/analysis').id).toBe('analysis')
    expect(pageTour(all, '/events/page-groups').id).toBe('study')
    expect(pageTour(all, '/').id).toBe('basics')
    expect(pageTour(all, '/guides')).toBe(null)
  })

  it('every step of every tour has a title and a text in German and in English', () => {
    for (const name of ['de', 'en']) {
      const doc = locale(name)
      const missing = []
      for (const t of all) {
        for (const key of [`tour.${t.id}.title`, `tour.${t.id}.desc`]) if (typeof lookup(doc, key) !== 'string') missing.push(key)
        for (const step of t.steps) {
          const keys = stepKeys(t.id, step)
          for (const key of [keys.title, keys.body]) if (typeof lookup(doc, key) !== 'string') missing.push(key)
        }
      }
      expect(missing.length ? `${name}: ${missing.join(', ')}` : '').toBe('')
    }
  })

  it('the hands-on tours wait for the real clicks and leave the focus in the dialog while typing', () => {
    for (const id of ['build_question', 'build_form', 'build_subjects']) {
      const steps = tour(id).steps
      expect(steps.find(s => s.key === 'add').waitFor).toBe('.modal-content')
      const fill = steps.find(s => s.key === 'fill')
      expect(fill.keepFocus).toBe(true)
      expect(fill.waitFor.gone).toBe('.modal-content')
    }
    expect(tour('build_study').steps.find(s => s.key === 'fill').waitFor.routeMatch).toBe('^/events/\\d+$')
    const appointment = tour('build_appointment').steps
    expect(appointment.find(s => s.key === 'fill').waitFor).toBe('[data-testid="flow-builder"]')
    expect(appointment.find(s => s.key === 'close').waitFor.gone).toBe('[data-testid="flow-builder"]')
    expect(appointment.filter(s => s.keepFocus).map(s => s.key)).toEqual(['fill', 'page', 'component', 'form', 'preview', 'close'])
  })

  it('the names the tours suggest are the ones "Lernpfad aufräumen" removes (services/learning.py)', () => {
    const service = fs.readFileSync(path.join(BACKEND, 'services', 'learning.py'), 'utf8')
    expect(service).toMatch("PREFIXES = ('lernpfad', 'learning path')")
    expect(service).toMatch("SUBJECT_PREFIX = 'LP-'")
    const de = locale('de').tour
    expect(de.build_question.steps.fill.body).toMatch('„Lernpfad: Müdigkeit“')
    expect(de.build_subjects.steps.fill.body).toMatch('„LP-001“')
    expect(locale('en').tour.build_question.steps.fill.body).toMatch('“Learning path: tiredness”')
  })

  it('import comes before export in the tour of the data, as in the menu', () => {
    const keys = tour('data').steps.map(s => s.key)
    expect(keys.indexOf('import')).toBeLessThan(keys.indexOf('export'))
  })
})

describe('menu: after the session, in the order of the work (iteration 29)', () => {
  it('history, evaluation, import, export', () => {
    const routes = quickActions.map(qa => qa.route)
    const order = ['/sessions/history', '/sessions/analysis', '/sessions/import', '/sessions/export'].map(r => routes.indexOf(r))
    expect(order.every(i => i >= 0)).toBe(true)
    expect([...order].sort((a, b) => a - b)).toEqual(order)
    expect(order[3] - order[0]).toBe(4)
    expect(routes[order[1] + 1]).toBe('/sessions/analysis/builder')
  })
})

describe('personal settings (iteration 29)', () => {
  it('the same choices as the server', () => {
    const server = fs.readFileSync(path.join(BACKEND, 'preferences.py'), 'utf8')
    for (const [key, values] of Object.entries(PREFERENCE_CHOICES)) {
      expect(server).toMatch(`'${key}': (${values.map(v => `'${v}'`).join(', ')})`)
    }
  })

  it('unknown keys and values fall back to the defaults', () => {
    expect(withDefaults({ density: 'compact', colour: 'pink', font_scale: 'huge' })).toEqual({ ...DEFAULT_PREFERENCES, density: 'compact' })
    expect(withDefaults(null)).toEqual(DEFAULT_PREFERENCES)
  })

  it('how long a message stays: errors and warnings longer', () => {
    expect(toastDuration({}, 'success')).toBe(4500)
    expect(toastDuration({ toast_duration: 'short' }, 'success')).toBe(2500)
    expect(toastDuration({ toast_duration: 'long' }, 'info')).toBe(8000)
    expect(toastDuration({}, 'error')).toBeGreaterThan(toastDuration({}, 'success'))
  })

  it('where messages appear', () => {
    expect(toastPlacement('bottom-center')).toEqual({ vertical: 'bottom', horizontal: 'center' })
    expect(toastPlacement('nonsense')).toEqual({ vertical: 'top', horizontal: 'right' })
  })

  it('text size, density and animations land on <html>', () => {
    const set = {}
    applyPreferences({ font_scale: 'large', density: 'compact' }, { setAttribute: (k, v) => { set[k] = v } })
    expect(set).toEqual({ 'data-font-scale': 'large', 'data-density': 'compact', 'data-motion': 'system' })
    applyPreferences({}, null)
  })
})

describe('password rules on the page (iteration 29)', () => {
  const strict = { min_length: 10, require_digit: true, require_mixed_case: true, require_special: true }
  it('the list ticks itself off while typing', () => {
    expect(passwordChecks('', strict).map(c => c.key)).toEqual(['length', 'digit', 'mixed_case', 'special'])
    expect(passwordChecks('Labor-EEG-2026', strict).every(c => c.ok)).toBe(true)
    expect(passwordChecks('laboreeg2026', strict).filter(c => !c.ok).map(c => c.key)).toEqual(['mixed_case', 'special'])
    expect(passwordChecks('Ölmühle-2026', strict).every(c => c.ok)).toBe(true)
  })

  it('by default only the length; the second entry must match when it is asked for', () => {
    expect(passwordChecks('abc', null).map(c => c.key)).toEqual(['length'])
    expect(passwordOk('achtlang', null)).toBe(true)
    expect(passwordOk('achtlang', null, 'achtlanG')).toBe(false)
    expect(passwordOk('achtlang', null, 'achtlang')).toBe(true)
  })

  it('user names', () => {
    expect(usernameOk('ab', null)).toBe(false)
    expect(usernameOk(' abc ', null)).toBe(true)
    expect(usernameOk('abc', { username_min_length: 5 })).toBe(false)
  })

  it('the same limits as the server', () => {
    const server = fs.readFileSync(path.join(BACKEND, 'password_policy.py'), 'utf8')
    expect(server).toMatch("LIMITS = {'password_min_length': (6, 64), 'username_min_length': (1, 30)}")
    const settings = fs.readFileSync(path.join(SRC, 'utils', 'systemSettings.js'), 'utf8')
    expect(settings).toMatch('password_min_length: [6, 64]')
    expect(settings).toMatch('username_min_length: [1, 30]')
  })
})

describe('keyboard shortcuts (iteration 29)', () => {
  it('the key ? opens the shortcuts - not while typing', () => {
    expect(isShortcutKey({ key: '?', target: { tagName: 'BODY' } })).toBe(true)
    expect(isShortcutKey({ key: '?', target: { tagName: 'INPUT' } })).toBe(false)
    expect(isShortcutKey({ key: '?', target: { tagName: 'DIV', isContentEditable: true } })).toBe(false)
    expect(isShortcutKey({ key: '?', ctrlKey: true, target: { tagName: 'BODY' } })).toBe(false)
    expect(isShortcutKey({ key: 'k', target: { tagName: 'BODY' } })).toBe(false)
  })
})

describe('checks before a presentation: not chosen yet is not an error (iteration 29)', () => {
  it('five states', () => {
    expect(preflightState({ ok: true })).toBe('ok')
    expect(preflightState({ ok: true, warn: true })).toBe('warn')
    expect(preflightState({ ok: false, todo: true })).toBe('todo')
    expect(preflightState({ ok: false, waiting: true, todo: true })).toBe('wait')
    expect(preflightState({ ok: false })).toBe('err')
    expect(['ok', 'warn', 'wait', 'todo', 'err'].map(preflightIcon).map(icon => `${icon.name}/${icon.tone}`))
      .toEqual(['check/ok', 'alert/warn', 'hourglass/muted', 'circle/muted', 'x/error'])
  })
})

describe('full screen (iteration 29)', () => {
  it('in and out, a refusal of the browser stays quiet', async () => {
    const calls = []
    const doc = {
      fullscreenElement: null,
      documentElement: { requestFullscreen: () => { calls.push('in'); return Promise.reject(new Error('no gesture')) } },
      exitFullscreen: () => { calls.push('out'); return Promise.resolve() }
    }
    expect(isFullscreen(doc)).toBe(false)
    await toggleFullscreen(doc)
    doc.fullscreenElement = {}
    await toggleFullscreen(doc)
    expect(calls).toEqual(['in', 'out'])
    await toggleFullscreen(null)
  })
})

describe('the pages of iteration 29 are where they should be', () => {
  it('the order buttons of a transfer list sit below the list (no overhang)', () => {
    const source = fs.readFileSync(path.join(SRC, 'components', 'ui', 'BaseTransferList.vue'), 'utf8')
    expect(source).not.toMatch('list-with-controls')
    const right = source.slice(source.lastIndexOf('role="listbox"'))
    expect(right).toMatch('class="order-controls"')
  })

  it('the welcome cards start a tour on a click', () => {
    const source = fs.readFileSync(path.join(SRC, 'components', 'tour', 'TourWelcome.vue'), 'utf8')
    expect(source).toMatch('@click="startOne(way.first)"')
    expect(source).not.toMatch('class="tour-chip"')
    expect(source).not.toMatch('<ul class="welcome-list">')
  })
})
