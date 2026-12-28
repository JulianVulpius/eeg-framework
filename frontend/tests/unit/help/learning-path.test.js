import { describe, expect, it } from 'vitest'
import {
  ADMIN_PATH, LEARNING_PATH, nextInPath, pageTour, pathProgress, recommendedTour, stepKeys, TOURS, wayWords
} from '@/utils/help/tours'
import { locale, lookup } from '../support.js'

const tour = (id) => TOURS.find(item => item.id === id)
const all = TOURS

describe('tours: the learning path (one path since the help was tidied up)', () => {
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
    expect(nextInPath(all, done, 'basics').id).toBe('build_form')
    expect(nextInPath(all, ['build_form'], 'basics').id).toBe('build_appointment')
    expect(nextInPath(all, done, 'admin_role').id).toBe('admin_user')
    expect(nextInPath(all, done, 'build_analysis')).toBe(null)
    expect(nextInPath(all, done, 'admin')).toBe(null)
    expect(nextInPath(all, done, 'lsl')).toBe(null)
    const withoutForms = all.filter(t => t.id !== 'build_form')
    expect(nextInPath(withoutForms, done, 'basics').id).toBe('build_appointment')
  })

  it('the help menu recommends the first open tour of the path and counts the path', () => {
    expect(recommendedTour(all, []).id).toBe('basics')
    expect(recommendedTour(all, ['basics']).id).toBe('build_form')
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

  it('the hands-on tours wait for the real clicks and leave the focus in the dialog while typing', () => {
    for (const id of ['build_form', 'build_appointment', 'build_study', 'build_subjects', 'build_stimulus', 'build_playlist', 'admin_user']) {
      const steps = tour(id).steps
      expect(steps.find(s => s.key === 'add').waitFor, id).toBeTruthy()
      const fill = steps.find(s => s.key === 'fill')
      expect(fill.keepFocus, id).toBe(true)
      expect(fill.waitFor, id).toBeTruthy()
    }
    expect(tour('build_study').steps.find(s => s.key === 'fill').waitFor.routeMatch).toBe('^/events/\\d+$')
    const appointment = tour('build_appointment').steps
    expect(appointment.find(s => s.key === 'fill').waitFor.routeMatch).toBe('^/events/page-groups/\\d+$')
    expect(appointment.filter(s => s.keepFocus).map(s => s.key)).toEqual(['fill', 'page', 'component', 'form', 'preview'])
  })

  it('the frame lies on what the text names, and the card beside what the user has to see', () => {
    const step = (id, key) => tour(id).steps.find(s => s.key === key)
    expect(step('build_session', 'choose').target).toBe('.start-grid')
    expect(step('basics', 'guides').target).toBe('.guides-view')
    expect(step('build_report', 'open').target).toBe('[data-testid="sessions-complete"] [data-tour="history-report"]')
    expect(step('build_export', 'download').placement).toBe('right')
    expect(step('build_presentation', 'choose').placement).toBe('right')
    expect(lookup(locale('de'), 'tour.build_presentation.steps.choose.body')).toContain('„Vorlage: Standardmarker“')
    expect(lookup(locale('en'), 'tour.build_markers.steps.done.body')).toContain('“Template: Standard markers”')
  })

  it('import comes before export in the tour of the data, as in the menu', () => {
    const keys = tour('data').steps.map(s => s.key)
    expect(keys.indexOf('import')).toBeLessThan(keys.indexOf('export'))
  })
})

const HANDS_ON = ['build_report', 'build_export', 'build_stimulus', 'build_playlist', 'build_markers', 'build_presentation',
  'build_take_home']

describe('the learning path after the first session (shortened when the help was tidied up)', () => {
  it('has the hands-on tours after the first session, in the order of the work', () => {
    expect(LEARNING_PATH.slice(LEARNING_PATH.indexOf('build_session'))).toEqual(['build_session', 'build_report', 'analysis',
      'build_export', 'build_stimulus', 'build_playlist', 'build_markers', 'build_presentation', 'build_take_home',
      'build_analysis'])
    for (const id of ['build_location', 'build_category', 'build_registry', 'build_join', 'build_alpha', 'build_stimuli']) {
      expect(tour(id), id).toBeUndefined()
    }
  })

  it('every new tour really waits for the user at least once - it is "Mitmachen", not only showing', () => {
    for (const id of HANDS_ON) expect(tour(id).steps.some(step => step.waitFor), id).toBe(true)
  })

  it('the titles carry no number (the list counts) and every step has its text, in German and English', () => {
    const missing = []
    for (const lang of ['de', 'en']) {
      const data = locale(lang)
      HANDS_ON.forEach((id) => {
        const title = lookup(data, `tour.${id}.title`) || ''
        if (!title || /^\d+ · /.test(title)) missing.push(`${lang}: title of ${id}`)
        if (!lookup(data, `tour.${id}.desc`)) missing.push(`${lang}: tour.${id}.desc`)
        for (const step of tour(id).steps) {
          const keys = stepKeys(id, step)
          for (const key of [keys.title, keys.body]) if (!lookup(data, key)) missing.push(`${lang}: ${key}`)
        }
      })
    }
    expect(missing).toEqual([])
  })
})

describe('learning path for a role with fewer rights', () => {
  it('names the time of what is left and does not promise the rest', () => {
    expect(wayWords('path', LEARNING_PATH.length)).toEqual({ text: 'tour.ways.path.text', n: 40 })
    expect(wayWords('path', 3)).toEqual({ text: 'tour.ways.path.text_part', n: 10 })
    expect(wayWords('admin', ADMIN_PATH.length)).toEqual({ text: 'tour.ways.admin.text', n: 10 })
  })
})
