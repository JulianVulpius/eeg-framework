import { describe, expect, it } from 'vitest'
import { chooseStudy, roadmapSteps, sessionProgress, STEP_KEYS, stepDetails } from '@/utils/studies/roadmap'
import { locale } from '../support.js'

const answer = (steps = {}) => ({
  event: { id: 7, name: 'Bachelorarbeit', is_practice: false },
  next: 'sessions',
  steps: [
    { key: 'design', state: 'done', groups: 2, phases: 4, empty_phases: 0, ...steps.design },
    { key: 'subjects', state: 'done', assigned: 8, ungrouped: 2, ...steps.subjects },
    { key: 'devices', state: 'optional', pool: 0, ...steps.devices },
    { key: 'sessions', state: 'next', expected: 12, complete: 3, started: 1, ...steps.sessions },
    { key: 'evaluate', state: 'ready', complete: 3, ...steps.evaluate }
  ]
})

describe('signpost of the start page', () => {
  it('shows every step with its texts, numbers, links and chapter', () => {
    const steps = roadmapSteps(answer())
    expect(steps.map(step => step.key)).toEqual(['design', 'subjects', 'devices', 'sessions', 'evaluate'])
    expect(steps.map(step => step.state)).toEqual(['done', 'done', 'optional', 'next', 'ready'])
    const sessions = steps[3]
    expect(sessions.titleKey).toBe('roadmap.sessions.title')
    expect(sessions.details).toEqual([
      { key: 'roadmap.sessions.detail', params: { complete: 3, expected: 12 } },
      { key: 'roadmap.sessions.started', params: { n: 1 } }
    ])
    expect(sessions.links.map(link => link.to)).toEqual(['/sessions/list?study=7'])
    expect(sessions.help).toBe('5-eine-sitzung-durchfuhren-versuchsleitung')
    expect(steps[0].links[0]).toEqual({ to: '/events/7?tab=design', labelKey: 'roadmap.open_design' })
  })

  it('offers only the pages the role may open', () => {
    const allowed = new Set(['/sessions/list', '/sessions/devices'])
    const steps = roadmapSteps(answer(), { canOpen: (route) => allowed.has(route) })
    expect(steps[0].links).toEqual([])
    expect(steps[2].links.map(link => link.to)).toEqual(['/sessions/devices'])
    expect(steps[3].links.map(link => link.to)).toEqual(['/sessions/list?study=7'])
    expect(steps[4].links).toEqual([])
    const asked = []
    roadmapSteps(answer(), { canOpen: (route) => { asked.push(route); return true } })
    expect(asked).toContain('/events')
    expect(asked).not.toContain('/events/7')
  })

  it('says in numbers where the study stands', () => {
    expect(stepDetails({ key: 'design', groups: 1, phases: 0, empty_phases: 2 })).toEqual([
      { key: 'roadmap.design.detail', params: { groups: 1, phases: 0 } },
      { key: 'roadmap.design.empty', params: { n: 2 } }
    ])
    expect(stepDetails({ key: 'design', groups: 2, phases: 1, empty_phases: 0, empty_groups: 1 })[1]).toEqual({ key: 'roadmap.design.without', params: { n: 1 } })
    expect(stepDetails({ key: 'subjects', assigned: 5, ungrouped: 0 })).toEqual([{ key: 'roadmap.subjects.detail', params: { assigned: 5 } }])
    expect(stepDetails({ key: 'sessions', expected: 0, complete: 0, started: 0 })).toEqual([{ key: 'roadmap.sessions.none', params: {} }])
    expect(stepDetails({ key: 'evaluate', complete: 0 })).toEqual([{ key: 'roadmap.evaluate.none', params: {} }])
    expect(stepDetails({ key: 'devices' })).toEqual([{ key: 'roadmap.devices.detail', params: { pool: 0 } }])
  })

  it('sums up the appointments for the list of studies', () => {
    expect(sessionProgress(answer())).toEqual({ complete: 3, expected: 12 })
    expect(sessionProgress(null)).toEqual({ complete: 0, expected: 0 })
    expect(sessionProgress({ steps: [{ key: 'design' }] })).toEqual({ complete: 0, expected: 0 })
  })

  it('survives answers it does not know', () => {
    expect(roadmapSteps(null)).toEqual([])
    expect(roadmapSteps({ event: { id: 1 } })).toEqual([])
    const odd = roadmapSteps({ event: { id: 1 }, steps: [{ key: 'neu', state: 'done' }, { key: 'design', state: 'seltsam' }] })
    expect(odd.map(step => [step.key, step.state])).toEqual([['design', 'open']])
  })

  it('starts with the study chosen last, else the newest real one', () => {
    const studies = [{ id: 9, is_practice: true }, { id: 5, is_practice: false }, { id: 3, is_practice: false }]
    expect(chooseStudy(studies, null)).toBe(5)
    expect(chooseStudy(studies, '3')).toBe(3)
    expect(chooseStudy(studies, '77')).toBe(5)
    expect(chooseStudy([{ id: 9, is_practice: true }], null)).toBe(9)
    expect(chooseStudy([], '3')).toBe(null)
    expect(chooseStudy(undefined, null)).toBe(null)
  })

  it('every text of the signpost exists in both languages with the same placeholders', () => {
    const placeholders = (text) => (String(text).match(/\{\w+\}/g) || []).sort()
    for (const name of ['de', 'en']) {
      const texts = locale(name).roadmap
      for (const key of STEP_KEYS) {
        expect(texts[key]?.title, `${name}: roadmap.${key}.title`).toBeTruthy()
        expect(texts[key]?.text, `${name}: roadmap.${key}.text`).toBeTruthy()
      }
      for (const state of ['done', 'next', 'open', 'optional', 'ready']) expect(texts.state[state], `${name}: roadmap.state.${state}`).toBeTruthy()
    }
    const de = locale('de').roadmap
    const en = locale('en').roadmap
    for (const step of answer().steps) {
      for (const line of stepDetails({ ...step, empty_phases: 1, ungrouped: 1 })) {
        const [, key, part] = line.key.split('.')
        expect(placeholders(de[key][part]), line.key).toEqual(Object.keys(line.params).map(name => `{${name}}`).sort())
        expect(placeholders(en[key][part]), line.key).toEqual(placeholders(de[key][part]))
      }
    }
  })
})
