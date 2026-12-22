import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { START_HELP, STEP_HELP, STEP_KEYS, chooseStudy, roadmapSteps, sessionProgress, stepDetails } from '@/utils/roadmap'
import { helpAnchorFor, helpTopics } from '@/config/helpTopics'

const SRC = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'src')
const read = (file) => fs.readFileSync(path.join(SRC, ...file.split('/')), 'utf8')
const locale = (name) => JSON.parse(read(`locales/${name}.json`))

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

describe('signpost of the start page (iteration 20)', () => {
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

  it('the start page shows the signpost to everybody who may see studies, and it can be folded away', () => {
    const home = read('views/HomeView.vue')
    expect(home).toMatch(/<template v-if="hasRoadmap">[\s\S]*<RoadmapCard /)
    expect(home).toContain('<MyStudies v-if="studies.length > 1"')
    expect(home).toContain("const hasRoadmap = computed(() => auth.canOpen('/events'))")
    const card = read('components/home/RoadmapCard.vue')
    expect(home).toContain('api.get(`events/${id}/roadmap/`')
    expect(card).toContain(':aria-expanded="open ? \'true\' : \'false\'"')
    expect(card).toContain(':aria-current="step === nextStep ? \'step\' : undefined"')
    expect(card).toMatch(/try \{ return localStorage\.getItem\(key\) \} catch/)
  })
})

describe('help for the page that is open (iteration 20)', () => {
  it('finds the chapter of a page by the longest matching start', () => {
    expect(helpAnchorFor('/')).toBe('einstieg-der-weg-zur-ersten-studie')
    expect(helpAnchorFor('/account')).toBe('1-erste-schritte')
    expect(helpAnchorFor('/events')).toBe('3-eine-studie-aufbauen-studienleitung')
    expect(helpAnchorFor('/events/12')).toBe('3-eine-studie-aufbauen-studienleitung')
    expect(helpAnchorFor('/masterdata/subjects')).toBe('3-eine-studie-aufbauen-studienleitung')
    expect(helpAnchorFor('/metadata/groups')).toBe('4-formulare-und-zusatzangaben')
    expect(helpAnchorFor('/sessions/runner')).toBe('5-eine-sitzung-durchfuhren-versuchsleitung')
    expect(helpAnchorFor('/sessions/reports/single')).toBe('6-nach-der-sitzung-verlauf-berichte-export-import')
    expect(helpAnchorFor('/sessions/analysis')).toBe('7-auswertung')
    expect(helpAnchorFor('/admin/settings')).toBe('8-administration')
    expect(helpAnchorFor('/my-data/fill')).toBe('11-meine-daten-probanden')
    expect(helpAnchorFor('/gibt-es-nicht')).toBe('einstieg-der-weg-zur-ersten-studie')
    expect(helpAnchorFor('/eventsXY')).toBe('einstieg-der-weg-zur-ersten-studie')
    expect(helpAnchorFor('/help')).toBe(null)
    expect(helpAnchorFor(undefined)).toBe('einstieg-der-weg-zur-ersten-studie')
  })

  it('the steps of the signpost and the page help use the same chapters', () => {
    const anchors = new Set(helpTopics.map(([, anchor]) => anchor))
    for (const anchor of [...Object.values(STEP_HELP), START_HELP]) expect(anchors.has(anchor), anchor).toBe(true)
  })

  it('the help menu offers it first and F1 opens it', () => {
    const menu = read('components/tour/TourMenu.vue')
    expect(menu).toContain('<button v-if="pageHelp" type="button" class="help-row page-help" data-testid="page-help" @click="showPageHelp">')
    expect(menu).toMatch(/if \(event\.key !== 'F1' \|\| event\.ctrlKey \|\| event\.altKey \|\| event\.metaKey\) return\s+event\.preventDefault\(\)\s+if \(!pageHelp\.value \|\| tour\.active\.value\) return/)
    expect(menu).toContain("window.removeEventListener('keydown', onKeydown)")
    expect(menu.indexOf('data-testid="page-help"')).toBeLessThan(menu.indexOf('data-testid="page-tour"'))
    expect(menu.indexOf('data-testid="page-tour"')).toBeLessThan(menu.indexOf('data-testid="next-tour"'))
    for (const name of ['de', 'en']) expect(locale(name).help.this_page, name).toBeTruthy()
  })
})
