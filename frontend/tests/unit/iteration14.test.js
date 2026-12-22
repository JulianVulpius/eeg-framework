import { describe, expect, it } from 'vitest'
import {
  emptyFormValue, formatAnswer, formatDateValue, parseMulti, toApiValue, toDatetimeLocal, toFormValue, toggleMulti,
  validateValue
} from '@/utils/metadataValues'
import { engineBaseUrl } from '@/utils/network'
import {
  TOURS, availableTours, pageTour, placePopover, recommendedTour, routeMatches, stepKeys, stepRoute, targetSelector, waitDone
} from '@/utils/tours'
import { DATA_OPTIONS, sessionMatches } from '@/utils/sessionFilters'
import { FORM_TABLES, IMPORT_KINDS, importAllowed } from '@/utils/dataImport'
import { RANGES, formatBytes, validateSettings } from '@/utils/systemSettings'

const t = (key, params) => (params ? `${key}:${JSON.stringify(params)}` : key)
const multi = { expected_data_type: 'MULTI_CHOICE', choices: ['Rot', 'Blau', 'Grün'], min_value: 1, max_value: 2 }

describe('question types multiple choice, date, date and time', () => {
  it('keeps ticked options in the order of the question', () => {
    expect(parseMulti('["Grün","Rot"]', multi)).toEqual(['Rot', 'Grün'])
    expect(toggleMulti(['Grün'], 'Rot', multi)).toEqual(['Rot', 'Grün'])
    expect(toggleMulti(['Rot', 'Grün'], 'Rot', multi)).toEqual(['Grün'])
    expect(emptyFormValue(multi)).toEqual([])
    expect(toFormValue(multi, '["Blau"]')).toEqual(['Blau'])
    expect(toApiValue(multi, ['Blau'])).toEqual(['Blau'])
  })

  it('checks how many options are ticked', () => {
    expect(validateValue(multi, [], true, t)).toBe('errors.required_field')
    expect(validateValue(multi, [], false, t)).toBe('')
    expect(validateValue(multi, ['Rot', 'Blau', 'Grün'], false, t)).toContain('limit_multi_max')
    expect(validateValue(multi, ['Rot'], false, t)).toBe('')
  })

  it('reads, checks and shows dates', () => {
    const date = { expected_data_type: 'DATE' }
    const moment = { expected_data_type: 'DATETIME' }
    expect(toFormValue(date, '2026-11-15')).toBe('2026-11-15')
    expect(toFormValue(moment, '2026-11-15T14:30:05')).toBe('2026-11-15T14:30')
    expect(toDatetimeLocal('2026-11-15 08:00')).toBe('2026-11-15T08:00')
    expect(validateValue(date, '15.11.2026', false, t)).toBe('views.runner.invalid_date')
    expect(validateValue(moment, '2026-11-15T14:30', true, t)).toBe('')
    expect(formatDateValue('2026-11-15T14:30', true, 'de')).toBe('15.11.2026, 14:30')
    expect(formatDateValue('2026-11-15', false, 'en')).toBe('2026-11-15')
    expect(formatAnswer('DATE', '2026-11-15', t)).toBe('15.11.2026')
    expect(formatAnswer('MULTI_CHOICE', '["Rot","Blau"]', t)).toBe('Rot, Blau')
    expect(formatAnswer('MULTI_CHOICE', '[]', t)).toBe('-')
  })
})

describe('engine address in the lab network', () => {
  it('uses the computer of the page instead of localhost', () => {
    expect(engineBaseUrl('http://localhost:8001', '192.168.1.20')).toBe('http://192.168.1.20:8001/')
    expect(engineBaseUrl('http://localhost:8001/', 'localhost')).toBe('http://localhost:8001/')
    expect(engineBaseUrl('http://lab-pc:8001', '192.168.1.20')).toBe('http://lab-pc:8001/')
    expect(engineBaseUrl('', '')).toBe('http://localhost:8001/')
  })
})

describe('tours', () => {
  const auth = (pages, subject = null, subjectOnly = false) => ({
    canOpen: (path) => pages.includes(path),
    subject: { value: subject },
    isSubjectOnly: { value: subjectOnly }
  })

  it('every tour has steps with unique keys and a final step', () => {
    for (const tour of TOURS) {
      const keys = tour.steps.map(s => s.key)
      expect(new Set(keys).size).toBe(keys.length)
      expect(keys.length).toBeGreaterThan(2)
      expect(stepKeys(tour.id, tour.steps[0]).title).toBe(`tour.${tour.id}.steps.${tour.steps[0].key}.title`)
    }
  })

  it('offers the tours of the pages a role opens', () => {
    const experimenter = availableTours(auth(['/sessions/list', '/sessions/runner']))
    expect(experimenter.map(t => t.id)).toEqual(['basics', 'session', 'history'])
    expect(availableTours(auth([], { id: 1 }, true)).map(t => t.id)).toEqual(['subject'])
    expect(recommendedTour(experimenter, []).id).toBe('basics')
    expect(recommendedTour(experimenter, ['basics'])).toBeNull()
    expect(pageTour(experimenter, '/sessions/list').id).toBe('session')
    expect(pageTour(availableTours(auth(['/sessions/list'])), '/sessions/list?x=1').id).toBe('history')
    expect(pageTour(experimenter, '/events')).toBeNull()
  })

  it('finds targets, pages and wait conditions', () => {
    expect(targetSelector('launcher-event')).toBe('[data-tour="launcher-event"]')
    expect(targetSelector('.table-container')).toBe('.table-container')
    expect(stepRoute({ route: (ctx) => `/events/${ctx.practice.event.id}` }, { practice: { event: { id: 7 } } })).toBe('/events/7')
    expect(routeMatches('/sessions/analysis', { event: '3' }, '/sessions/analysis?event=3')).toBe(true)
    expect(routeMatches('/sessions/analysis', {}, '/sessions/analysis?event=3')).toBe(false)
    const doc = { querySelector: (s) => (s === '.here' ? {} : null) }
    expect(waitDone('.here', doc, '/')).toBe(true)
    expect(waitDone({ route: '/sessions/runner' }, doc, '/sessions/runner')).toBe(true)
    expect(waitDone({ gone: '.here' }, doc, '/')).toBe(false)
    expect(waitDone(null, doc, '/')).toBe(false)
  })

  it('places the card next to the element and inside the window', () => {
    const view = { width: 1200, height: 800 }
    const pop = { width: 300, height: 200 }
    const below = placePopover({ top: 100, bottom: 140, left: 500, right: 600, width: 100, height: 40 }, pop, view, 'bottom')
    expect(below).toEqual({ top: 152, left: 400, side: 'bottom' })
    const flipped = placePopover({ top: 700, bottom: 760, left: 10, right: 60, width: 50, height: 60 }, pop, view, 'bottom')
    expect(flipped.side).toBe('top')
    expect(flipped.left).toBe(8)
    expect(placePopover(null, pop, view).side).toBe('center')
  })
})

describe('required forms, table forms, backup settings', () => {
  it('filters sessions with a missing required form', () => {
    expect(DATA_OPTIONS).toContain('forms_missing')
    const session = { start_datetime: '2026-11-15T10:00:00' }
    expect(sessionMatches(session, { forms_missing: ['Zusatz'] }, { data: 'forms_missing' })).toBe(true)
    expect(sessionMatches(session, { forms_missing: [] }, { data: 'forms_missing' })).toBe(false)
  })

  it('allows the table import with the right of any of its tables', () => {
    const tableForms = IMPORT_KINDS.find(k => k.key === 'table-forms')
    expect(importAllowed(tableForms, (area) => area === 'stimuli')).toBe(true)
    expect(importAllowed(tableForms, () => false)).toBe(false)
    expect(importAllowed(IMPORT_KINDS[0], (area) => area === 'subjects')).toBe(true)
    expect(FORM_TABLES.subjectprofile).toBe('subjects')
  })

  it('checks the backup settings like the backend', () => {
    expect(RANGES.auto_backup_days).toEqual([1, 30])
    const form = { idle_logout_minutes: 30, max_failed_logins: 5, lock_minutes: 15, audit_retention_days: 0,
      mail_retention_days: 0, auto_backup_days: 0, auto_backup_keep: 14 }
    expect(Object.keys(validateSettings(form, t))).toEqual(['auto_backup_days'])
    expect(formatBytes(2.5 * 1024 * 1024)).toBe('2.5 MB')
  })
})
