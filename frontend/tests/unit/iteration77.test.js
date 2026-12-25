import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import de from '@/locales/de.json'
import { ADDON_EXAMPLES } from '@/addons/examples/index.js'
import { COMPONENT_KINDS, parameterOf, parameterReady } from '@/utils/componentKinds'
import { answersOf, conditionText, isBelow, isUsable, keptCondition, possibleSources, shownOf, shownQuestions } from '@/utils/conditions'
import { isWatched } from '@/utils/lsl'
import { choosePlanned, emptyFlow, flowOf, flowSummary, isSameFlow, mixedOrder } from '@/utils/presentationFlow'
import { isAnalysable } from '@/utils/triggerAnalysis'

const t = (key, params = {}) => key.split('.').reduce((at, part) => at[part], de).replace(/\{(\w+)\}/g, (_, name) => params[name])

const QUESTIONS = [
  { id: 1, name: 'Rauchen Sie?', expected_data_type: 'BOOLEAN' },
  { id: 2, name: 'Wie viele?', expected_data_type: 'INTEGER', condition: { question: 1, values: ['true'] } },
  { id: 3, name: 'Welche Marke?', expected_data_type: 'STRING', condition: { question: 2, min: 10 } },
  { id: 4, name: 'Getränke', expected_data_type: 'MULTI_CHOICE', choices: ['Tee', 'Kaffee', 'nichts'] },
  { id: 5, name: 'Wann zuletzt?', expected_data_type: 'STRING', condition: { question: 4, values: ['Tee', 'Kaffee'] } }
]

const takeHome = () => {
  const page = readFileSync(new URL('../../../backend/eeg_api/resources/fragebogen.html', import.meta.url), 'utf8')
  return new Function(`${page.match(/<script id="logik">([\s\S]*?)<\/script>/)[1]}; return EEGLogik`)()
}
const forHome = (questions) => questions.map(({ expected_data_type: type, ...rest }) => ({ type, required: true, ...rest }))

describe('questions that depend on an earlier answer', () => {
  const CASES = [
    [{}, [1, 4]],
    [{ 1: true }, [1, 2, 4]],
    [{ 1: true, 2: 12 }, [1, 2, 3, 4]],
    [{ 1: true, 2: '9' }, [1, 2, 4]],
    [{ 1: false, 2: 12 }, [1, 4]],
    [{ 4: ['Kaffee'] }, [1, 4, 5]],
    [{ 4: ['nichts'] }, [1, 4]]
  ]

  it('appear and vanish with it, in the session and in the questionnaire for home', () => {
    const logic = takeHome()
    for (const [values, expected] of CASES) {
      expect([...shownQuestions(QUESTIONS, values)], JSON.stringify(values)).toEqual(expected)
      const home = logic.shown(forHome(QUESTIONS), values)
      expect(Object.keys(home).filter(id => home[id]).map(Number), JSON.stringify(values)).toEqual(expected)
    }
  })

  it('are always shown when the condition cannot be read any more', () => {
    for (const condition of [{ question: 99, values: ['x'] }, { question: 1, values: ['vielleicht'] }, { question: 2 }]) {
      const list = [...QUESTIONS.slice(0, 2), { id: 9, name: 'x', expected_data_type: 'STRING', condition }]
      expect(shownQuestions(list, {}).has(9)).toBe(true)
      expect(takeHome().shown(forHome(list), {})[9]).toBe(true)
      expect(conditionText(list[2], list, t)).toBe(de.conditions.void)
    }
    const circle = [{ ...QUESTIONS[0], condition: { question: 2, min: 1 } }, QUESTIONS[1]]
    expect(shownQuestions(circle, {}).size).toBe(0)
  })

  it('are not asked for and not sent from home while they are hidden', () => {
    const logic = takeHome()
    const data = { pages: [{ components: [{ id: '7.1', type: 'form', questions: forHome(QUESTIONS) }] }] }
    const values = { '7.1': { 1: false, 2: '12', 3: 'X', 4: ['nichts'], 5: '' } }
    expect(logic.pageErrors(data.pages[0], values)).toEqual([])
    expect(logic.answer(data, values, 'now', 'de').answers['7.1']).toEqual({ 1: 'false', 2: '', 3: '', 4: ['nichts'], 5: '' })
    expect(logic.pageErrors(data.pages[0], { '7.1': { 1: true, 4: ['nichts'] } }).map(error => error.question)).toEqual([2])
  })

  it('offer only earlier questions with fixed answers and say in words when they appear', () => {
    expect(possibleSources(QUESTIONS, QUESTIONS[4]).map(question => question.id)).toEqual([1, 2, 4])
    expect(possibleSources(QUESTIONS, QUESTIONS[0])).toEqual([])
    expect(conditionText(QUESTIONS[1], QUESTIONS, t)).toBe('Nur bei „Rauchen Sie?“: Ja')
    expect(conditionText(QUESTIONS[2], QUESTIONS, t)).toBe('Nur bei „Wie viele?“: ab 10')
    expect(conditionText(QUESTIONS[4], QUESTIONS, t)).toBe('Nur bei „Getränke“: Tee, Kaffee')
    expect(isUsable({ question: 3, values: ['x'] }, QUESTIONS[2])).toBe(false)
  })

  it('hide in every form and send nothing for a hidden question', () => {
    expect(shownOf(QUESTIONS, { 1: false }).map(question => question.id)).toEqual([1, 4])
    expect(answersOf(QUESTIONS.slice(0, 3), { 1: false, 2: '12', 3: 'X' }))
      .toEqual([{ definition: 1, value: 'false' }, { definition: 2, value: '' }, { definition: 3, value: '' }])
    for (const name of ['domain/DeviceMetadataManagerModal', 'domain/metadata/MetaDataManagerModal', 'domain/event/PhaseConfigMetadataModal', 'domain/runner/DeviceInstanceModal']) {
      const code = readFileSync(new URL(`../../src/components/${name}.vue`, import.meta.url), 'utf8')
      expect([code.includes('<AnswerFields'), /answersOf\(|saveAnsweredForm/.test(code)], name).toEqual([true, true])
    }
    const fields = readFileSync(new URL('../../src/components/domain/metadata/AnswerFields.vue', import.meta.url), 'utf8')
    expect(fields).toContain('in shownOf(')
  })

  it('stay editable when the order or an answer type changes', () => {
    const moved = [QUESTIONS[1], QUESTIONS[0]]
    expect([isBelow(moved[0], moved), isBelow(QUESTIONS[1], QUESTIONS), isBelow(QUESTIONS[0], QUESTIONS)]).toEqual([true, false, false])
    expect(possibleSources(moved, moved[0]).map(question => question.id)).toEqual([1])
    const retyped = [{ ...QUESTIONS[0], expected_data_type: 'STRING' }, QUESTIONS[1]]
    expect(keptCondition(retyped[1], retyped)).toBeNull()
    expect(keptCondition(QUESTIONS[1], QUESTIONS)).toEqual({ question: 1, values: ['true'] })
  })
})

describe('the course of a presentation', () => {
  it('is compared and put into words', () => {
    const flow = { ...emptyFlow(), autoTransition: true, transitionTimeS: 2, shuffle: true }
    expect(isSameFlow(flow, { ...flow })).toBe(true)
    expect(isSameFlow(flow, { ...flow, transitionTimeS: 3 })).toBe(false)
    expect(isSameFlow(emptyFlow(), { ...emptyFlow(), transitionTimeS: 3 })).toBe(true)
    expect(flowSummary(flow, t)).toBe('Übergangsmarker 2 s, gemischte Reihenfolge')
    expect(flowSummary(emptyFlow(), t)).toBe(de.presentation_flow.short.plain)
    expect(flowOf(null)).toEqual(emptyFlow())
  })

  it('mixes the same way for one session and differently for others', () => {
    const items = Array.from({ length: 12 }, (_, i) => i)
    const orders = Array.from({ length: 40 }, (_, session) => mixedOrder(items, `${session}:5:1:0`))
    expect(mixedOrder(items, '7:5:1:0')).toEqual(orders[7])
    expect(new Set(orders.map(String)).size).toBe(40)
    orders.forEach(order => expect([...order].sort((a, b) => a - b)).toEqual(items))
    const first = Array.from({ length: 1200 }, (_, session) => mixedOrder([0, 1, 2, 3], `${session}:1:1:0`)[0])
    for (const item of [0, 1, 2, 3]) expect(Math.abs(first.filter(entry => entry === item).length - 300)).toBeLessThan(75)
  })

  it('belongs to the right place when a playlist is shown twice', () => {
    const before = { component_id: 5, repeat: 0, playlist: 1, shown: true }
    const after = { component_id: 5, repeat: 1, playlist: 1, shown: false }
    const other = { component_id: 6, repeat: 0, playlist: 2, shown: false }
    const planned = [before, after, other]
    expect(choosePlanned(planned)).toBe(after)
    expect(choosePlanned(planned, { playlist: 1 })).toBe(after)
    expect(choosePlanned(planned, { playlist: 1, component: 5, repeat: 0 })).toBe(before)
    expect(choosePlanned(planned, { playlist: 2, component: 5, repeat: 0 })).toBe(other)
    expect(choosePlanned([])).toBe(null)
  })
})

describe('one block for pictures, sound and video', () => {
  it('replaces the gallery and reads what is stored', () => {
    expect(COMPONENT_KINDS.some(kind => kind.id === 'GALLERY')).toBe(false)
    expect(parameterOf('MEDIA', { media_asset_id: 4, caption: 'x' })).toMatchObject({ media_asset_ids: [4], caption: 'x', layout: 'grid' })
    expect(parameterOf('MEDIA', { media_asset_ids: [4, 5], layout: 'slideshow' })).toMatchObject({ media_asset_ids: [4, 5], layout: 'slideshow' })
    expect(parameterReady('MEDIA', parameterOf('MEDIA', {}))).toBe(false)
  })
})

describe('signals and examples', () => {
  it('a stream that is already shown gets no second button', () => {
    const stream = { uid: 'u1', name: 'OpenBCI', source_id: 's1' }
    expect(isWatched(stream, [])).toBe(false)
    expect(isWatched(stream, [{ running: true, kind: 'lsl:u1' }])).toBe(true)
    expect(isWatched(stream, [{ running: true, kind: 'unicorn', status: { stream: { source_id: 's1', name: 'OpenBCI' } } }])).toBe(true)
    expect(isWatched({ ...stream, source_id: '' }, [{ running: true, kind: 'x', status: { stream: { source_id: '', name: 'OpenBCI' } } }])).toBe(false)
  })

  it('markers can be checked in BDF and EDF files too', () => {
    expect(['a.csv', 'a.BDF', 'a.edf'].every(isAnalysable)).toBe(true)
    expect(isAnalysable('a.xdf')).toBe(false)
  })

  it('there is one example, the rest are ready-made tasks', () => {
    expect(ADDON_EXAMPLES.map(example => example.key)).toEqual(['reaction_time'])
  })
})
