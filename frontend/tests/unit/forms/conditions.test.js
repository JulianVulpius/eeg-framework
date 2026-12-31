import path from 'node:path'
import { describe, expect, it } from 'vitest'
import i18n from '@/i18n'
import de from '@/locales/de.json'
import {
  answersOf, conditionText, isBelow, isUsable, keptCondition, possibleSources, shownOf, shownQuestions
} from '@/utils/forms/conditions'
import { BACKEND, read } from '../support.js'

i18n.global.locale.value = 'de'

const { cases } = JSON.parse(read(path.join(BACKEND, 'eeg_api', 'tests', 'golden', 'conditions.json')))
const page = read(path.join(BACKEND, 'eeg_api', 'resources', 'questionnaire.html'))
const home = new Function(`${page.match(/<script id="logic">([\s\S]*?)<\/script>/)[1]}; return EEGLogic`)()
const forHome = (questions) => questions.map(({ expected_data_type: type, ...rest }) => ({ type, required: true, ...rest }))

describe('the same questions are asked by the server, in the session and at home', () => {
  it('the shared table is there', () => {
    expect(cases.length).toBeGreaterThanOrEqual(25)
  })

  it.each(cases.map(entry => [entry.name, entry]))('%s', (_name, { questions, answers, shown }) => {
    expect(shownOf(questions, answers).map(question => question.id), 'src/utils/forms/conditions.js').toEqual(shown)
    const atHome = home.shown(forHome(questions), answers)
    expect(questions.map(question => question.id).filter(id => atHome[id]), 'resources/questionnaire.html').toEqual(shown)
    const kept = answersOf(questions, answers).filter(answer => ![null, ''].includes(answer.value) && !shown.includes(answer.definition))
    expect(kept, 'an answer to a hidden question is stored').toEqual([])
  })
})

const german = (key, params = {}) => key.split('.').reduce((at, part) => at[part], de).replace(/\{(\w+)\}/g, (_, name) => params[name])
const QUESTIONS = [
  { id: 1, name: 'Rauchen Sie?', expected_data_type: 'BOOLEAN' },
  { id: 2, name: 'Wie viele?', expected_data_type: 'INTEGER', condition: { question: 1, values: ['true'] } },
  { id: 3, name: 'Welche Marke?', expected_data_type: 'STRING', condition: { question: 2, min: 10 } },
  { id: 4, name: 'Getränke', expected_data_type: 'MULTI_CHOICE', choices: ['Tee', 'Kaffee', 'nichts'] },
  { id: 5, name: 'Wann zuletzt?', expected_data_type: 'STRING', condition: { question: 4, values: ['Tee', 'Kaffee'] } }
]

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
    for (const [values, expected] of CASES) {
      expect([...shownQuestions(QUESTIONS, values)], JSON.stringify(values)).toEqual(expected)
      const atHome = home.shown(forHome(QUESTIONS), values)
      expect(Object.keys(atHome).filter(id => atHome[id]).map(Number), JSON.stringify(values)).toEqual(expected)
    }
  })

  it('are always shown when the condition cannot be read any more', () => {
    for (const condition of [{ question: 99, values: ['x'] }, { question: 1, values: ['vielleicht'] }, { question: 2 }]) {
      const list = [...QUESTIONS.slice(0, 2), { id: 9, name: 'x', expected_data_type: 'STRING', condition }]
      expect(shownQuestions(list, {}).has(9)).toBe(true)
      expect(home.shown(forHome(list), {})[9]).toBe(true)
      expect(conditionText(list[2], list, german)).toBe(de.conditions.void)
    }
    const circle = [{ ...QUESTIONS[0], condition: { question: 2, min: 1 } }, QUESTIONS[1]]
    expect(shownQuestions(circle, {}).size).toBe(0)
  })

  it('are not asked for and not sent from home while they are hidden', () => {
    const data = { pages: [{ components: [{ id: '7.1', type: 'form', questions: forHome(QUESTIONS) }] }] }
    const values = { '7.1': { 1: false, 2: '12', 3: 'X', 4: ['nichts'], 5: '' } }
    expect(home.pageErrors(data.pages[0], values)).toEqual([])
    expect(home.answer(data, values, 'now', 'de').answers['7.1']).toEqual({ 1: 'false', 2: '', 3: '', 4: ['nichts'], 5: '' })
    expect(home.pageErrors(data.pages[0], { '7.1': { 1: true, 4: ['nichts'] } }).map(error => error.question)).toEqual([2])
  })

  it('offer only earlier questions with fixed answers and say in words when they appear', () => {
    expect(possibleSources(QUESTIONS, QUESTIONS[4]).map(question => question.id)).toEqual([1, 2, 4])
    expect(possibleSources(QUESTIONS, QUESTIONS[0])).toEqual([])
    expect(conditionText(QUESTIONS[1], QUESTIONS, german)).toBe('Nur bei „Rauchen Sie?“: Ja')
    expect(conditionText(QUESTIONS[2], QUESTIONS, german)).toBe('Nur bei „Wie viele?“: ab 10')
    expect(conditionText({ condition: { question: 2, min: 2.5, max: 7.25 } }, QUESTIONS, german)).toBe('Nur bei „Wie viele?“: 2,5 bis 7,25')
    expect(conditionText(QUESTIONS[4], QUESTIONS, german)).toBe('Nur bei „Getränke“: Tee, Kaffee')
    expect(isUsable({ question: 3, values: ['x'] }, QUESTIONS[2])).toBe(false)
  })

  it('hide in every form and send nothing for a hidden question', () => {
    expect(shownOf(QUESTIONS, { 1: false }).map(question => question.id)).toEqual([1, 4])
    expect(answersOf(QUESTIONS.slice(0, 3), { 1: false, 2: '12', 3: 'X' }))
      .toEqual([{ definition: 1, value: 'false' }, { definition: 2, value: '' }, { definition: 3, value: '' }])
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
