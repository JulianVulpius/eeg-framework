import { describe, it, expect } from 'vitest'
import {
  toFormValue, toApiValue, validateValue, formatAnswer, scalePoints, groupScaleBlocks
} from '@/utils/forms/metadataValues'
import { withSwapped } from '@/utils/values'

const t = (key, params) => (params ? `${key}:${JSON.stringify(params)}` : key)

describe('metadata values', () => {
  const scale = { expected_data_type: 'SCALE', min_value: 1, max_value: 7 }
  const choice = { expected_data_type: 'CHOICE', choices: ['red', 'green'] }
  const ranking = { expected_data_type: 'RANKING', choices: ['A', 'B', 'C'] }

  it('builds scale points with a default range', () => {
    expect(scalePoints(scale)).toEqual([1, 2, 3, 4, 5, 6, 7])
    expect(scalePoints({ expected_data_type: 'SCALE' })).toEqual([1, 2, 3, 4, 5])
  })

  it('converts stored strings for the widgets', () => {
    expect(toFormValue({ expected_data_type: 'BOOLEAN' }, 'true')).toBe(true)
    expect(toFormValue(scale, '4')).toBe(4)
    expect(toFormValue(ranking, '["C","A"]')).toEqual(['C', 'A', 'B'])
    expect(toFormValue(ranking)).toBe('')
    expect(toFormValue({ expected_data_type: 'BOOLEAN' })).toBe('')
    expect(toFormValue({ expected_data_type: 'BOOLEAN' }, '')).toBe('')
  })

  it('converts widget values for the API', () => {
    expect(toApiValue({ expected_data_type: 'BOOLEAN' }, false)).toBe('false')
    expect(toApiValue({ expected_data_type: 'BOOLEAN' }, '')).toBe('')
    expect(toApiValue(ranking, '')).toEqual([])
    expect(toApiValue(ranking, ['B', 'A', 'C'])).toEqual(['B', 'A', 'C'])
    expect(toApiValue(scale, '')).toBe('')
  })

  it('validates like the API', () => {
    expect(validateValue(scale, '', true, t)).toBe('errors.required_field')
    expect(validateValue(scale, '', false, t)).toBe('')
    expect(validateValue({ expected_data_type: 'STRING' }, '  ', true, t)).toBe('errors.required_field')
    for (const [def, missing] of [[{ expected_data_type: 'BOOLEAN' }, 'errors.required_field'], [ranking, 'views.runner.rank_missing']]) {
      expect(validateValue(def, '', true, t)).toBe(missing)
      expect(validateValue(def, '', false, t)).toBe('')
    }
    expect(validateValue({ expected_data_type: 'BOOLEAN' }, false, true, t)).toBe('')
    expect(validateValue(scale, 8, true, t)).toContain('limit_between')
    expect(validateValue(choice, 'blue', true, t)).toBe('errors.required_field')
    expect(validateValue(choice, 'red', true, t)).toBe('')
    expect(validateValue({ expected_data_type: 'INTEGER', min_value: 18 }, 17, true, t)).toContain('limit_min')
  })

  it('formats answers for reports', () => {
    expect(formatAnswer('RANKING', '["B","A"]', t)).toBe('1. B, 2. A')
    expect(formatAnswer('SCALE', '4', t, scale)).toBe('4 / 7')
    expect(formatAnswer('BOOLEAN', 'true', t)).toBe('common.yes')
    expect(formatAnswer('STRING', '', t)).toBe('-')
  })

  it('puts only questions with the same ends of the scale into one matrix', () => {
    const named = (id, low, high) => ({ id, expected_data_type: 'SCALE', scale_min_label: low, scale_max_label: high })
    const blocks = groupScaleBlocks([named(1, 'nie', 'immer'), named(2, 'nie', 'immer'), named(3, 'nie', 'oft'), named(4, 'nie', 'oft')])
    expect(blocks.map(block => [block.kind, block.defs.map(question => question.id), block.minLabel, block.maxLabel]))
      .toEqual([['matrix', [1, 2], 'nie', 'immer'], ['matrix', [3, 4], 'nie', 'oft']])
    expect(groupScaleBlocks([named(1), named(2)], false).map(block => block.kind)).toEqual(['single', 'single'])
  })

  it('moves an entry of a list by one place, never over the ends', () => {
    const list = ['A', 'B', 'C']
    expect([withSwapped(list, 2, -1), withSwapped(list, 0, 1)]).toEqual([['A', 'C', 'B'], ['B', 'A', 'C']])
    for (const [at, step] of [[0, -1], [2, 1], [-1, 1]]) expect(withSwapped(list, at, step)).toEqual(['A', 'B', 'C'])
  })

  it('keeps to the limits of a question and accepts the limit itself', () => {
    const whole = { expected_data_type: 'INTEGER', min_value: 18, max_value: 99 }
    expect([17, 18, 99, 100].map(value => validateValue(whole, value, true, t)))
      .toEqual(['views.runner.limit_min:{"min":"18"}', '', '', 'views.runner.limit_max:{"max":"99"}'])
    const between = 'views.runner.limit_between:{"min":1,"max":7}'
    expect([0, 1, 7, 8, 3.5].map(value => validateValue(scale, value, true, t))).toEqual([between, '', '', between, between])
    const text = { expected_data_type: 'STRING', max_length: 5 }
    expect(['Haus', 'Hause', 'Häuser'].map(value => validateValue(text, value, true, t))).toEqual(['', '', 'views.runner.limit_length:{"max":5}'])
    expect(validateValue({ expected_data_type: 'STRING' }, 'x'.repeat(5000), true, t)).toBe('')
  })

  it('reads answers however they were stored', () => {
    expect(['true', 'True', true, 'false', 'False', false].map(raw => toFormValue({ expected_data_type: 'BOOLEAN' }, raw)))
      .toEqual([true, true, true, false, false, false])
    expect(toFormValue({ expected_data_type: 'DATE' }, '2026-03-04T10:00:00Z')).toBe('2026-03-04')
    expect(toFormValue(ranking, '["C","weg","A"]')).toEqual(['C', 'A', 'B'])
    expect([toFormValue(ranking, 'kaputt'), toFormValue(ranking, '{}')]).toEqual([['A', 'B', 'C'], ['A', 'B', 'C']])
    expect(toApiValue(ranking, '')).toEqual([])
  })

  it('shows every kind of answer in the language of the page', () => {
    expect(['true', 'True', true, 'false'].map(raw => formatAnswer('BOOLEAN', raw, t))).toEqual(['common.yes', 'common.yes', 'common.yes', 'common.no'])
    expect([formatAnswer('DATE', '2026-03-04T10:30', t), formatAnswer('DATETIME', '2026-03-04T10:30', t)]).toEqual(['04.03.2026', '04.03.2026, 10:30'])
    expect(formatAnswer('DATETIME', '2026-03-04T10:30', t, null, 'en')).toBe('2026-03-04, 10:30')
    expect(formatAnswer('DATE', 'irgendwann', t)).toBe('irgendwann')
    const long = (value) => formatAnswer('JSON', JSON.stringify(value), t)
    expect(long([1, 2])).toBe('[1,2]')
    expect(long(Array(200).fill(1))).toBe('views.report.json_list:{"n":200}')
    expect(long(Object.fromEntries(Array(50).fill().map((_, at) => [`k${at}`, at])))).toBe('views.report.json_object:{"n":50}')
    expect(formatAnswer('JSON', 'x'.repeat(300), t)).toBe(`${'x'.repeat(120)} …`)
  })

  it('groups scale questions with the same scale into a matrix', () => {
    const q = (id, extra = {}) => ({ id, expected_data_type: 'SCALE', min_value: 1, max_value: 5, scale_min_label: 'no', scale_max_label: 'yes', ...extra })
    const text = { id: 9, expected_data_type: 'STRING' }
    const blocks = groupScaleBlocks([q(1), q(2), q(3), text, q(4), q(5, { max_value: 7 }), q(6, { max_value: 7 })])
    expect(blocks.map(b => b.kind)).toEqual(['matrix', 'single', 'single', 'matrix'])
    expect(blocks[0].defs.map(d => d.id)).toEqual([1, 2, 3])
    expect(blocks[0].points).toEqual([1, 2, 3, 4, 5])
    expect(blocks[2].def.id).toBe(4)
    expect(blocks[3].defs.map(d => d.id)).toEqual([5, 6])
    expect(groupScaleBlocks([q(1), q(2)], false).map(b => b.kind)).toEqual(['single', 'single'])
  })
})
