import { describe, it, expect } from 'vitest'
import {
  toFormValue, toApiValue, emptyFormValue, validateValue, formatAnswer, scalePoints, moveRanking, groupScaleBlocks
} from '@/utils/metadataValues'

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
    expect(emptyFormValue(ranking)).toBe('')
    expect(emptyFormValue({ expected_data_type: 'BOOLEAN' })).toBe('')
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
    for (const def of [{ expected_data_type: 'BOOLEAN' }, ranking]) {
      expect(validateValue(def, '', true, t)).toBe('errors.required_field')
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

  it('moves ranking entries', () => {
    expect(moveRanking(['A', 'B', 'C'], 2, -1)).toEqual(['A', 'C', 'B'])
    expect(moveRanking(['A', 'B'], 0, -1)).toEqual(['A', 'B'])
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
