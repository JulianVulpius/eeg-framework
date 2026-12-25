import { describe, expect, it } from 'vitest'
import {
  analysisParams, categoryRows, conditionParams, formatNumber, groupCounts, percent, phaseCounts, phaseLabel,
  progressShares, questionCellLabel, rankRows, stateIcon
} from '@/utils/analysis/studyAnalysis'

describe('Study evaluation', () => {
  it('builds the query from the filters', () => {
    expect(analysisParams({ event: 3, group: '', pageGroup: 9, dateFrom: '2026-01-01', dateTo: '' }))
      .toEqual({ event: 3, page_group: 9, date_from: '2026-01-01' })
    expect(analysisParams(null)).toEqual({})
  })

  it('formats numbers and shares', () => {
    expect(formatNumber(3.14159)).toBe('3.14')
    expect(formatNumber(2, 1)).toBe('2.0')
    expect(formatNumber(null)).toBe('-')
    expect(formatNumber('abc')).toBe('-')
    expect(percent(1, 3)).toBe(33)
    expect(percent(2, 0)).toBe(0)
  })

  it('turns summaries into table rows', () => {
    expect(categoryRows({ n: 4, counts: { gut: 3, mittel: 1, schlecht: 0 } })).toEqual([
      { option: 'gut', count: 3, pct: 75 }, { option: 'mittel', count: 1, pct: 25 }, { option: 'schlecht', count: 0, pct: 0 }
    ])
    expect(rankRows({ n: 2, ranks: { Blau: 1.5, Rot: 2, Gruen: null } }).map(r => r.option)).toEqual(['Blau', 'Rot', 'Gruen'])
    expect(categoryRows(undefined)).toEqual([])
  })

  it('labels phases and progress cells', () => {
    expect(phaseLabel({ group: 'Placebo', phase_order: 1, phase: 'Intro' })).toBe('1. Intro (Placebo)')
    expect(phaseLabel({ phase: 'Intro' })).toBe('Intro')
    expect(stateIcon('complete')).toEqual({ name: 'check', tone: 'ok' })
    expect(stateIcon('missing')).toEqual({ name: 'minus', tone: 'muted' })
    expect(stateIcon('x').name).toBe('info')
    expect(phaseCounts({ complete: 3, missing: 2, started: 0 })).toEqual([
      { state: 'complete', count: 3 }, { state: 'missing', count: 2 }
    ])
  })
})

describe('Progress bar of the study evaluation', () => {
  it('adds up the phases and splits the bar into shares of 100 %', () => {
    const group = { phases: [{ counts: { complete: 2, missing: 1 } }, { counts: { started: 1, complete: 1, empty: 1 } }] }
    expect(groupCounts(group)).toEqual({ complete: 3, started: 1, empty: 1, missing: 1 })
    const parts = progressShares(groupCounts(group))
    expect(parts.map(p => p.state)).toEqual(['complete', 'started', 'empty', 'missing'])
    expect(parts[0].pct).toBe(50)
    expect(Math.round(parts.reduce((sum, p) => sum + p.pct, 0) * 10) / 10).toBe(100)
    expect(progressShares({})).toEqual([])
    expect(progressShares({ complete: 1, started: 2 }).map(p => p.pct)).toEqual([33.3, 66.7])
  })
})

describe('question summary split by a condition', () => {
  it('turns the choice of the select into the query of the server', () => {
    expect(conditionParams('subject:12')).toEqual({ condition_question: '12', condition_from: 'subject' })
    expect(conditionParams('session:3')).toEqual({ condition_question: '3', condition_from: 'session' })
  })

  it('sends nothing for "group and phase" or a broken value', () => {
    for (const value of ['', null, undefined, 'planet:1', 'subject:', 'subject:abc', 'subject:12x', ' subject:1', 12]) {
      expect(conditionParams(value), String(value)).toEqual({})
    }
  })

  it('keeps the condition out of the filters (the biosignal tab has its own condition_question)', () => {
    const params = analysisParams({ event: 7, group: 2, pageGroup: 3, dateFrom: '2026-01-01', dateTo: '2026-02-01' })
    expect(Object.keys(params)).not.toContain('condition_question')
    expect(Object.keys(params)).not.toContain('condition_from')
  })

  it('labels the columns: answer and phase when split, group and phase otherwise', () => {
    const yesNo = { noAnswer: 'keine Antwort', option: (v) => (v === 'true' ? 'Ja' : v === 'false' ? 'Nein' : v) }
    expect(questionCellLabel({ condition: 'rechts', group: '', phase_order: 1, phase: 'Intro' }, yesNo))
      .toBe('rechts · 1. Intro')
    expect(questionCellLabel({ condition: '', group: '', phase_order: 2, phase: 'Test' }, yesNo))
      .toBe('keine Antwort · 2. Test')
    expect(questionCellLabel({ condition: 'true', group: '', phase_order: 1, phase: 'Intro' }, yesNo))
      .toBe('Ja · 1. Intro')
    expect(questionCellLabel({ condition: null, group: 'Placebo', phase_order: 1, phase: 'Intro' }, yesNo))
      .toBe('1. Intro (Placebo)')
    expect(questionCellLabel({ group: '', phase: 'Alle' }, yesNo)).toBe('Alle')
    expect(questionCellLabel({ condition: '', phase: 'Intro' })).toBe('- · Intro')
    expect(questionCellLabel(null)).toBe('')
  })
})
