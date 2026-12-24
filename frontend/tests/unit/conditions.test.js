import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { answersOf, shownOf } from '@/utils/conditions'
import { BACKEND, read } from './safety/support.js'

const { cases } = JSON.parse(read(path.join(BACKEND, 'eeg_api', 'tests', 'golden', 'conditions.json')))
const page = read(path.join(BACKEND, 'eeg_api', 'resources', 'fragebogen.html'))
const home = new Function(`${page.match(/<script id="logik">([\s\S]*?)<\/script>/)[1]}; return EEGLogik`)()
const forHome = (questions) => questions.map(({ expected_data_type: type, ...rest }) => ({ type, required: true, ...rest }))

describe('the same questions are asked by the server, in the session and at home', () => {
  it('the shared table is there', () => {
    expect(cases.length).toBeGreaterThanOrEqual(25)
  })

  it.each(cases.map(entry => [entry.name, entry]))('%s', (_name, { questions, answers, shown }) => {
    expect(shownOf(questions, answers).map(question => question.id), 'src/utils/conditions.js').toEqual(shown)
    const atHome = home.shown(forHome(questions), answers)
    expect(questions.map(question => question.id).filter(id => atHome[id]), 'resources/fragebogen.html').toEqual(shown)
    const kept = answersOf(questions, answers).filter(answer => ![null, ''].includes(answer.value) && !shown.includes(answer.definition))
    expect(kept, 'an answer to a hidden question is stored').toEqual([])
  })
})
