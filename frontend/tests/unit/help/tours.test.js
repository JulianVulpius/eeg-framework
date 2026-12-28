import { describe, expect, it } from 'vitest'
import { extraPages, menuStructure } from '@/config/menuConfig'
import {
  availableTours, LEARNING_PATH, pageStep, pageTour, placePopover, recommendedTour, routeMatches, shouldAdvance, stepKeys,
  stepRoute, targetSelector, TOURS, unionBox, waitDone
} from '@/utils/help/tours'
import { scrollBlock } from '@/utils/ui/layout'
import { menuRoutes } from '../menuPages'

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

  it('starts at the page that is open, but keeps an introduction before the first page', () => {
    const admin = TOURS.find(tour => tour.id === 'admin')
    expect(admin.steps[pageStep(admin, '/admin/backups')].key).toBe('backups')
    expect(pageStep(admin, '/admin/users')).toBe(0)
    expect(pageStep(admin, '/somewhere')).toBe(0)
    const tour = { steps: [{ key: 'intro' }, { key: 'list', route: '/a' }, { key: 'next', route: '/b' }] }
    expect([pageStep(tour, '/a'), pageStep(tour, '/b'), pageStep({ ...tour, practice: true }, '/b')]).toEqual([0, 2, 0])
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

  it('shows a target that is higher than the window from its beginning, any other in the middle', () => {
    expect(scrollBlock(2122, 768)).toBe('start')
    expect(scrollBlock(400, 768)).toBe('center')
  })
})

describe('what the first full click test run found', () => {
  it('the tour card keeps clear of an open list in its target', () => {
    const field = { top: 120, left: 260, bottom: 260, right: 1380, width: 1120, height: 140 }
    const list = { top: 235, left: 290, bottom: 310, right: 1350, width: 1060, height: 75 }
    const both = unionBox(field, list)
    expect(both).toEqual({ top: 120, left: 260, bottom: 310, right: 1380, width: 1120, height: 190 })
    const card = placePopover(both, { width: 380, height: 220 }, { width: 1400, height: 900 })
    expect(card.top).toBeGreaterThanOrEqual(list.bottom)
    expect(unionBox(field, null)).toBe(field)
  })
})

describe('tours: a step that is already done waits for "Weiter"', () => {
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

const NEW = ['masterdata', 'subjects', 'categories', 'stimuli', 'triggers']
const MORE = ['take_home', 'devices', 'account']
const tour = (id) => TOURS.find(item => item.id === id)

describe('tours of master data, categories, stimuli and triggers', () => {
  it('exist, show only (no practice, nothing to edit) and explain their pages', () => {
    for (const id of NEW) {
      expect(tour(id), id).toBeTruthy()
      expect(tour(id).edit, id).toBeUndefined()
      expect(tour(id).pages.length, id).toBeGreaterThan(0)
      expect(LEARNING_PATH, id).not.toContain(id)
    }
  })

  it('the tours of the remaining pages explain their pages, show only', () => {
    for (const id of MORE) {
      expect(tour(id), id).toBeTruthy()
      expect(tour(id).edit, id).toBeUndefined()
      expect(tour(id).pages.length, id).toBeGreaterThan(0)
    }
    for (const key of ['signpost', 'search', 'fullscreen']) expect(tour('basics').steps.some(step => step.key === key), key).toBe(true)
    expect(tour('admin').steps.some(step => step.route === '/admin/mail')).toBe(true)
  })

  it('every page of the menu, the quick start and the account is opened by a tour', () => {
    const routes = new Set()
    for (const item of TOURS) {
      if (item.needs) routes.add(item.needs)
      for (const step of item.steps) if (typeof step.route === 'string') routes.add(step.route.split('?')[0])
    }
    const explained = (route) => route.startsWith('/categories/') || ['/masterdata/manufacturers', '/events/components', '/triggers/definitions', '/help', '/'].includes(route)
    const pages = [...menuRoutes,
      ...extraPages.map(entry => entry.route)]
    expect(pages.filter(route => !routes.has(route) && !explained(route))).toEqual([])
  })

  it('every area of the menu has a tour that opens one of its pages', () => {
    const routes = new Set()
    for (const item of TOURS) {
      if (item.needs) routes.add(item.needs)
      for (const step of item.steps) if (typeof step.route === 'string') routes.add(step.route)
    }
    const without = menuStructure.filter(area => !area.items.some(entry => routes.has(entry.route))).map(area => area.id)
    expect(without).toEqual([])
  })
})

describe('the card of a tour never leaves the window', () => {
  const view = { width: 1400, height: 900 }
  const pop = { width: 380, height: 220 }
  const inside = (pos) => pos.top >= 8 && pos.top + pop.height <= view.height - 8 && pos.left >= 8 && pos.left + pop.width <= view.width - 8

  it('a target below, above or beside the window: the card stays where its buttons can be clicked', () => {
    const below = { top: 1240, bottom: 1700, left: 280, right: 1360, width: 1080, height: 460 }
    for (const wanted of ['right', 'top', 'bottom', 'left']) expect(inside(placePopover(below, pop, view, wanted)), wanted).toBe(true)
    const above = { top: -900, bottom: -500, left: 280, right: 1360, width: 1080, height: 400 }
    for (const wanted of ['right', 'top', 'bottom', 'left']) expect(inside(placePopover(above, pop, view, wanted)), wanted).toBe(true)
    const beside = { top: 300, bottom: 400, left: 2000, right: 2300, width: 300, height: 100 }
    expect(inside(placePopover(beside, pop, view, 'left'))).toBe(true)
    const seen = { top: 200, bottom: 260, left: 600, right: 800, width: 200, height: 60 }
    expect(placePopover(seen, pop, view, 'bottom')).toEqual({ top: 272, left: 510, side: 'bottom' })
    expect(placePopover(seen, pop, view, 'right')).toEqual({ top: 120, left: 812, side: 'right' })
    const huge = { top: 0, bottom: 900, left: 0, right: 1400, width: 1400, height: 900 }
    expect(inside(placePopover(huge, pop, view, 'right'))).toBe(true)
  })
})
