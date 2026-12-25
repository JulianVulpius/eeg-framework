import { describe, expect, it } from 'vitest'
import {
  ALL_BANDS, answersTable, applyStep, biosignalTable, BLOCK_TYPES, chartData, defaultJoinKeys, describe as summary,
  GROUPED, joinOffered, joinTables, MAX_WIDE_COLUMNS, newStep, ranksOf, RESHAPE_KINDS, runSteps, sourceParams, toNumber,
  tukeyFences
} from '@/utils/analysis'
import { TEMPLATES, templateSteps } from '@/utils/analysis/analysisExamples'
import { helpAnchorFor } from '@/config/helpTopics'
import { tableToCsv } from '@/utils/files/csv'
import { LEARNING_PATH, TOURS } from '@/utils/help/tours'
import { menuRoutes } from '../menuPages'

const TABLE = {
  columns: [{ key: 'subject', label: 'subject', type: 'text' }, { key: 'group', label: 'group', type: 'text' },
    { key: 'a1', label: 'Müdigkeit', type: 'number' }, { key: 'a2', label: 'Schlaf', type: 'number' },
    { key: 'a3', label: 'Stimmung', type: 'text' }],
  rows: [
    { subject: 'S1', group: 'A', a1: 2, a2: 7, a3: 'gut' },
    { subject: 'S2', group: 'A', a1: 4, a2: 5, a3: 'mittel' },
    { subject: 'S3', group: 'B', a1: 5, a2: null, a3: 'schlecht' }
  ]
}
const step = (type, fields) => ({ ...newStep(type), ...fields })

describe('the building blocks', () => {
  it('describe and toNumber work like the server (services/analysis/stats.py)', () => {
    expect([toNumber('2,5'), toNumber(' 3 '), toNumber('abc'), toNumber(''), toNumber(true)]).toEqual([2.5, 3, null, null, null])
    const s = summary([2, 4, '6', null, 'x'])
    expect([s.n, s.mean, s.median, s.min, s.max]).toEqual([3, 4, 4, 2, 6])
    expect(s.sd).toBe(2)
    expect(summary([]).mean).toBe(null)
  })

  it('filter keeps the rows of a condition - numbers as numbers, text without case', () => {
    const rows = (fields) => applyStep(TABLE, step('filter', fields)).table.rows.map(r => r.subject)
    expect(rows({ column: 'a1', op: 'ge', value: '4' })).toEqual(['S2', 'S3'])
    expect(rows({ column: 'group', op: 'eq', value: 'a' })).toEqual(['S1', 'S2'])
    expect(rows({ column: 'a2', op: 'empty' })).toEqual(['S3'])
    expect(rows({ column: 'a3', op: 'contains', value: 'TT' })).toEqual(['S2'])
    expect(applyStep(TABLE, step('filter', { column: '' })).error.code).toBe('choose_column')
    expect(applyStep(TABLE, step('filter', { column: 'gone', op: 'eq', value: 1 })).error.code).toBe('column_gone')
    expect(applyStep(TABLE, step('filter', { column: 'a1', op: 'eq', value: '' })).error.code).toBe('enter_value')
  })

  it('compute adds a column; a missing value leaves it empty', () => {
    const mean = applyStep(TABLE, step('compute', { kind: 'mean', columns: ['a1', 'a2'] })).table
    const key = mean.columns.at(-1).key
    expect(mean.rows.map(r => r[key])).toEqual([4.5, 4.5, null])
    const difference = applyStep(TABLE, step('compute', { kind: 'difference', columns: ['a2', 'a1'], name: 'Schlaf minus Müdigkeit' })).table
    expect(difference.columns.at(-1).label).toBe('Schlaf minus Müdigkeit')
    expect(difference.rows.map(r => r[difference.columns.at(-1).key])).toEqual([5, 1, null])
    const reverse = applyStep(TABLE, step('compute', { kind: 'reverse', columns: ['a1'], low: 1, high: 5 })).table
    expect(reverse.rows.map(r => r[reverse.columns.at(-1).key])).toEqual([4, 2, 1])
    expect(applyStep(TABLE, step('compute', { kind: 'mean', columns: ['a3'] })).error.code).toBe('not_a_number')
    expect(applyStep(TABLE, step('compute', { kind: 'ratio', columns: ['a1'] })).error.code).toBe('choose_two_columns')
    expect(applyStep(TABLE, step('compute', { kind: 'reverse', columns: ['a1'], low: 5, high: 1 })).error.code).toBe('scale_range')
  })

  it('summarize gives n, mean, SD ... per group, or only counts', () => {
    const table = applyStep(TABLE, step('summarize', { by: ['group'], value: 'a1' })).table
    expect(table.columns.map(c => c.key)).toEqual(['group', 'n', 'mean', 'sd', 'se', 'median', 'min', 'max'])
    expect(table.rows.map(r => [r.group, r.n, r.mean])).toEqual([['A', 2, 3], ['B', 1, 5]])
    expect(applyStep(TABLE, step('summarize', { by: ['group'], count: true })).table.rows.map(r => r.n)).toEqual([2, 1])
    expect(applyStep(TABLE, step('summarize', { by: ['group'] })).error.code).toBe('choose_value')
  })

  it('sort puts empty fields last, columns keeps the chosen ones, chart averages equal categories', () => {
    expect(applyStep(TABLE, step('sort', { column: 'a2', direction: 'desc' })).table.rows.map(r => r.subject)).toEqual(['S1', 'S2', 'S3'])
    expect(applyStep(TABLE, step('columns', { keep: ['a1', 'subject'] })).table.columns.map(c => c.key)).toEqual(['subject', 'a1'])
    const chart = chartData(TABLE, { x: 'group', y: 'a1', series: '' })
    expect(chart.labels).toEqual(['A', 'B'])
    expect(chart.datasets[0].data).toEqual([3, 5])
  })

  it('a recipe runs from top to bottom; after an error the blocks below wait', () => {
    const steps = [newStep('source'), step('filter', { column: 'group', op: 'eq', value: 'A' }), step('summarize', { by: [] }),
      step('sort', { column: 'n' })]
    const results = runSteps(TABLE, steps)
    expect(results[1].table.rows.length).toBe(2)
    expect(results[2].error.code).toBe('choose_value')
    expect(results[3].skipped).toBe(true)
    expect(runSteps(null, steps).every(result => result.skipped)).toBe(true)
  })

  it('the data sources become tables, the CSV is ready for JASP', () => {
    const answers = answersTable({ columns: [{ key: 'group', label: 'group', type: 'text', base: true }, { key: 'a1', label: 'Alter', type: 'number', form: 'F' }], rows: [{ group: 'A', a1: 30 }] })
    expect(answers.columns[0].labelKey).toBe('builder.columns.group')
    const bio = biosignalTable({ rows: [{ subject: 'S1', group: 'A', phase_order: 1, phase: 'T1', label: 'Bild', condition: '', value: '71.5', segment: 1, start_s: 0, end_s: 5, session_id: 3, file: 'x.xdf' }] })
    expect(bio.rows[0].value).toBe(71.5)
    expect(sourceParams({ kind: 'eeg', event: '4', band: 'alpha', relative: true, channel: 2 })).toEqual({ event: '4', stream_type: 'EEG', channel: 2, measure: 'band', band: 'alpha', relative: 1 })
    const csv = tableToCsv({ columns: [{ key: 'a', label: 'Name; mit Semikolon' }, { key: 'b', label: 'Wert' }], rows: [{ a: 'x', b: 1 / 3 }] })
    expect(csv.startsWith('﻿"Name; mit Semikolon";Wert\r\n')).toBe(true)
    expect(csv).toContain('x;0,3333333333')
  })

  it('every template starts with the data source', () => {
    for (const template of TEMPLATES) {
      const steps = templateSteps(template.id)
      expect(steps[0].type, template.id).toBe('source')
      expect(new Set(steps.map(s => s.id)).size, template.id).toBe(steps.length)
    }
  })
})

describe('page, tours and texts', () => {
  it('the builder is in the menu with its own help chapter, a tour of its page and one on the learning path', () => {
    expect(menuRoutes).toContain('/sessions/analysis/builder')
    expect(helpAnchorFor('/sessions/analysis/builder')).toBe('7a-analysebaukasten')
    expect(TOURS.find(t => t.id === 'builder').pages).toContain('/sessions/analysis/builder')
    expect(LEARNING_PATH).toContain('build_analysis')
    expect(TOURS.find(t => t.id === 'build_analysis').steps.some(s => s.waitFor)).toBe(true)
  })
})

const LEFT = {
  columns: [{ key: 'subject', label: 'subject', labelKey: 'builder.columns.subject', type: 'text' },
    { key: 'session_id', label: 'session_id', labelKey: 'builder.columns.session_id', type: 'number' },
    { key: 'label', label: 'label', labelKey: 'builder.columns.label', type: 'text' },
    { key: 'value', label: 'value', labelKey: 'builder.columns.value', type: 'number' }],
  rows: [{ subject: 'P1', session_id: 1, label: 'Bild', value: 70 }, { subject: 'P1', session_id: 1, label: 'Ton', value: 75 },
    { subject: 'P2', session_id: 2, label: 'Bild', value: 80 }, { subject: 'P3', session_id: 9, label: 'Bild', value: 60 }]
}
const RIGHT = {
  columns: [{ key: 'subject', label: 'subject', labelKey: 'builder.columns.subject', type: 'text' },
    { key: 'session_id', label: 'session_id', labelKey: 'builder.columns.session_id', type: 'number' },
    { key: 'gender', label: 'gender', labelKey: 'builder.columns.gender', type: 'text' },
    { key: 'a1', label: 'Müdigkeit', type: 'number', form: 'F' }],
  rows: [{ subject: 'P1', session_id: 1, gender: 'w', a1: 3 }, { subject: 'p2 ', session_id: '2', gender: 'm', a1: 5 }]
}
const join = (fields = {}) => ({ ...newStep('join'), id: 'j', ...fields })

describe('the builder joins a second table', () => {
  it('rows get the columns of their partner - by the session by itself, text keys without case and spaces', () => {
    expect(BLOCK_TYPES).toContain('join')
    expect(defaultJoinKeys(LEFT, RIGHT)).toEqual([{ left: 'session_id', right: 'session_id' }])
    const result = joinTables(LEFT, RIGHT, join())
    expect(result.table.columns.map(c => c.key)).toEqual(['subject', 'session_id', 'label', 'value', 'j_j_gender', 'j_j_a1'])
    expect(result.table.rows.map(r => r.j_j_a1)).toEqual([3, 3, 5, null])
    expect(result.warnings).toEqual([{ code: 'join_matched', params: { matched: 3, total: 4 } }])
    expect(joinTables({ ...LEFT, rows: [] }, RIGHT, join()).warnings).toEqual([])
    expect(joinOffered(LEFT, RIGHT, [{ left: 'session_id', right: 'session_id' }]).map(c => c.key)).toEqual(['gender', 'a1'])
    const inner = joinTables(LEFT, RIGHT, join({ on: [{ left: 'subject', right: 'subject' }], how: 'inner', take: ['a1'] }))
    expect(inner.table.columns.map(c => c.key)).toEqual(['subject', 'session_id', 'label', 'value', 'j_j_a1'])
    expect(inner.table.rows.map(r => [r.subject, r.j_j_a1])).toEqual([['P1', 3], ['P1', 3], ['P2', 5]])
  })

  it('what cannot be joined says why', () => {
    const twice = { ...RIGHT, rows: [...RIGHT.rows, { subject: 'P1', session_id: 1, gender: 'w', a1: 9 }] }
    expect(joinTables(LEFT, twice, join()).error).toEqual({ code: 'join_many', params: { value: '1' } })
    expect(joinTables(LEFT, RIGHT, join({ on: [{ left: 'gone', right: 'subject' }] })).error.code).toBe('column_gone')
    expect(joinTables(LEFT, RIGHT, join({ on: [{ left: 'subject', right: 'gone' }] })).error.code).toBe('join_right_gone')
    expect(joinTables(LEFT, RIGHT, join({ on: [{ left: 'subject', right: '' }] })).error.code).toBe('join_choose_keys')
    const noKeys = { columns: [{ key: 'x', label: 'x', type: 'text' }], rows: [] }
    expect(joinTables(noKeys, RIGHT, join()).error.code).toBe('join_choose_keys')
    const onlyKeys = { columns: RIGHT.columns.slice(0, 2), rows: RIGHT.rows }
    expect(joinTables(LEFT, onlyKeys, join()).error.code).toBe('join_no_columns')
    const same = { columns: [{ key: 'session_id', label: 's', type: 'number' }, { key: 'q', label: 'Müdigkeit', type: 'number' }], rows: [{ session_id: 1, q: 1 }] }
    const first = joinTables(LEFT, RIGHT, join()).table
    expect(joinTables(first, same, join({ id: 'k' })).table.columns.at(-1).label).toBe('Müdigkeit (2)')
  })

  it('in a recipe the page answers for the second table; the blocks below wait while it loads', () => {
    const steps = [newStep('source'), join(), { ...newStep('summarize'), by: ['j_j_gender'], value: 'value' }]
    const done = runSteps(LEFT, steps, { join: (step, table) => joinTables(table, RIGHT, step) })
    expect(done[2].table.rows.map(r => [r.j_j_gender, r.n])).toEqual([[null, 1], ['m', 1], ['w', 2]])
    const waiting = runSteps(LEFT, steps, { join: () => ({ pending: true }) })
    expect([waiting[1].pending, waiting[2].skipped]).toEqual([true, true])
    expect(runSteps(LEFT, steps)[1].error.code).toBe('join_no_source')
    expect(runSteps(LEFT, [newStep('source'), newStep('addon')], () => ({ table: LEFT }))[1].table).toBe(LEFT)
  })
})

const near = (value, wanted, digits = 6) => Math.abs(value - wanted) < 0.5 * 10 ** -digits
const keys = (table) => table.columns.map(column => column.key)
const text = (key, label = key) => ({ key, label, type: 'text' })
const number = (key, label = key) => ({ key, label, type: 'number' })
const keyStep = (type, fields) => ({ ...newStep(type), id: 'k', ...fields })
const LONG = {
  columns: [{ key: 'subject', label: 'subject', labelKey: 'builder.columns.subject', type: 'text' }, text('label', 'Stimulus'), number('value', 'Alpha'), number('place', 'Platz')],
  rows: [
    ...[['Ruhe', 0.40, null], ['Lied A', 0.31, 1], ['Lied B', 0.35, 2], ['Lied C', 0.30, 3], ['Lied D', 0.42, 4], ['Lied E', 0.48, 5], ['Lied F', 0.45, 6]]
      .map(([label, value, place]) => ({ subject: 'P01', label, value, place })),
    ...[['Ruhe', 0.20, null], ['Lied A', 0.26, 2], ['Lied B', 0.22, 1], ['Lied C', 0.25, 3]].map(([label, value, place]) => ({ subject: 'P02', label, value, place }))
  ]
}

describe('shaping data', () => {
  it('ranks: 1 = the smallest, equal numbers share the mean of their places (SciPy: rankdata)', () => {
    expect(ranksOf([1, 2, 2, 3, 4, 4, 5, 6, 7, 7])).toEqual([1, 2.5, 2.5, 4, 5.5, 5.5, 7, 8, 9.5, 9.5])
    expect(ranksOf([])).toEqual([])
  })

  it('a rank within each person: the largest value is place 1, ties share, empty fields stay empty', () => {
    const table = { columns: [text('subject'), number('v')], rows: [3, 1, 3, 7, ''].map(v => ({ subject: 'P1', v })).concat([{ subject: 'P2', v: 5 }, { subject: 'P2', v: 9 }]) }
    const all = applyStep(table, keyStep('compute', { kind: 'rank', columns: ['v'] }))
    expect(all.table.rows.map(row => row.calc_k)).toEqual([4.5, 6, 4.5, 2, null, 3, 1])
    const per = applyStep(table, keyStep('compute', { kind: 'rank', columns: ['v'], by: ['subject'] }))
    expect(per.table.rows.map(row => row.calc_k)).toEqual([2.5, 4, 2.5, 1, null, 2, 1])
    const up = applyStep(table, keyStep('compute', { kind: 'rank', columns: ['v'], by: ['subject'], direction: 'asc' }))
    expect(up.table.rows.map(row => row.calc_k)).toEqual([2.5, 1, 2.5, 4, null, 1, 2])
    expect(per.table.columns.at(-1).label).toBe('# (v)')
    expect(newStep('compute').direction).toBe('desc')
  })

  it('the difference to the rest of the same person, as a difference or in percent', () => {
    const base = keyStep('compute', { kind: 'baseline', columns: ['value'], by: ['subject'], condition: 'label', reference: 'ruhe' })
    const result = applyStep(LONG, base)
    expect(result.table.rows.slice(0, 3).map(row => Math.round(row.calc_k * 100) / 100)).toEqual([0, -0.09, -0.05])
    expect(near(result.table.rows[8].calc_k, 0.06)).toBe(true)
    expect(result.warnings).toBe(undefined)
    const percent = applyStep(LONG, { ...base, mode: 'percent' })
    expect(near(percent.table.rows[8].calc_k, 30)).toBe(true)
    expect(percent.table.columns.at(-1).label).toBe('Δ% (Alpha)')
    const gone = { ...LONG, rows: LONG.rows.filter(row => !(row.subject === 'P02' && row.label === 'Ruhe')) }
    const some = applyStep(gone, base)
    expect(some.warnings).toEqual([{ code: 'baseline_some', params: { n: 1 } }])
    expect(some.table.rows.at(-1).calc_k).toBe(null)
    expect(applyStep(LONG, { ...base, reference: 'Pause' }).error).toEqual({ code: 'baseline_missing', params: { value: 'Pause' } })
    expect(applyStep(LONG, { ...base, reference: '' }).error.code).toBe('enter_value')
    expect(applyStep(LONG, { ...base, condition: '' }).error.code).toBe('choose_column')
  })

  it('classes from limits and recoding of values', () => {
    const table = { columns: [number('age'), text('smoker')], rows: [[17, 'ja'], [18, 'Nein'], [29.9, 'ja'], [50, ''], ['', 'vielleicht']].map(([age, smoker]) => ({ age, smoker })) }
    const bins = applyStep(table, keyStep('compute', { kind: 'bins', columns: ['age'], cuts: '50; 18 30' }))
    expect(bins.table.rows.map(row => row.calc_k)).toEqual(['< 18', '≥ 18, < 30', '≥ 18, < 30', '≥ 50', null])
    expect(bins.table.columns.at(-1).type).toBe('text')
    expect(applyStep(table, keyStep('compute', { kind: 'bins', columns: ['age'], cuts: 'jung alt' })).error.code).toBe('bins_cuts')

    const recode = applyStep(table, keyStep('compute', { kind: 'recode', columns: ['smoker'], map: 'ja = 1; nein = 0; vielleicht =' }))
    expect(recode.table.rows.map(row => row.calc_k)).toEqual([1, 0, 1, null, null])
    expect(recode.table.columns.at(-1).type).toBe('number')
    const words = applyStep(table, keyStep('compute', { kind: 'recode', columns: ['smoker'], map: 'ja = Raucher' }))
    expect(words.table.rows.map(row => row.calc_k)).toEqual(['Raucher', 'Nein', 'Raucher', null, 'vielleicht'])
    expect(words.table.columns.at(-1).type).toBe('text')
    expect(applyStep(table, keyStep('compute', { kind: 'recode', columns: ['smoker'], map: 'ohne Zeichen' })).error.code).toBe('recode_map')
  })

  it('outliers by Tukey\'s fences: marked, or filtered out - with the number said', () => {
    const values = [10, 11, 12, 12, 13, 14, 15, 40]
    expect(tukeyFences(values)).toEqual({ low: 8, high: 18 })
    expect(tukeyFences([1, 2, 3])).toEqual({ low: null, high: null })
    const table = { columns: [number('v')], rows: [...values, ''].map(v => ({ v })) }
    const marked = applyStep(table, keyStep('compute', { kind: 'outlier', columns: ['v'] }))
    expect(marked.table.rows.map(row => row.calc_k)).toEqual([0, 0, 0, 0, 0, 0, 0, 1, null])
    const filtered = applyStep(table, keyStep('filter', { column: 'v', op: 'inlier' }))
    expect(filtered.table.rows.length).toBe(8)
    expect(filtered.warnings).toEqual([{ code: 'outliers_removed', params: { n: 1 } }])
    expect(applyStep({ columns: [text('v')], rows: [] }, keyStep('filter', { column: 'v', op: 'inlier' })).error.code).toBe('not_a_number')
  })

  it('a z value within groups; a group without spread is named', () => {
    const table = { columns: [text('g'), number('v')], rows: [['a', 1], ['a', 3], ['b', 5], ['b', 5]].map(([g, v]) => ({ g, v })) }
    const result = applyStep(table, keyStep('compute', { kind: 'zscore', columns: ['v'], by: ['g'] }))
    expect(result.table.rows.map(row => (row.calc_k === null ? null : Math.round(row.calc_k * 1000) / 1000))).toEqual([-0.707, 0.707, null, null])
    expect(result.warnings).toEqual([{ code: 'groups_without_spread', params: { n: 1 } }])
    expect(applyStep({ ...table, rows: table.rows.slice(2) }, keyStep('compute', { kind: 'zscore', columns: ['v'] })).error.code).toBe('no_spread')
    expect(GROUPED).toEqual(['zscore', 'rank', 'baseline', 'outlier'])
  })

  it('columns get new names; an empty name keeps the old one', () => {
    const result = applyStep(LONG, keyStep('columns', { keep: ['subject', 'value'], rename: { value: '  Alpha (relativ) ', subject: ' ', label: 'x' } }))
    expect(result.table.columns).toEqual([LONG.columns[0], { key: 'value', label: 'Alpha (relativ)', type: 'number' }])
    expect(newStep('columns').rename).toEqual({})
  })

  it('wide: one row per person, one column per stimulus - what a paired test needs', () => {
    const wide = applyStep(LONG, keyStep('reshape', { by: ['subject'], names: 'label', value: 'value' }))
    expect(keys(wide.table)).toEqual(['subject', 'w_k_ruhe', 'w_k_lied_a', 'w_k_lied_b', 'w_k_lied_c', 'w_k_lied_d', 'w_k_lied_e', 'w_k_lied_f'])
    expect(wide.table.columns[2]).toEqual({ key: 'w_k_lied_a', label: 'Lied A', type: 'number' })
    expect(wide.table.rows).toEqual([
      { subject: 'P01', w_k_ruhe: 0.4, w_k_lied_a: 0.31, w_k_lied_b: 0.35, w_k_lied_c: 0.3, w_k_lied_d: 0.42, w_k_lied_e: 0.48, w_k_lied_f: 0.45 },
      { subject: 'P02', w_k_ruhe: 0.2, w_k_lied_a: 0.26, w_k_lied_b: 0.22, w_k_lied_c: 0.25, w_k_lied_d: null, w_k_lied_e: null, w_k_lied_f: null }
    ])
    expect(wide.warnings).toBe(undefined)
    const results = runSteps(LONG, [newStep('source'), keyStep('reshape', { by: ['subject'], names: 'label', value: 'value' }),
      { ...newStep('test'), kind: 'paired', first: 'w_k_ruhe', second: 'w_k_lied_a' }])
    expect(results[2].test.n1).toBe(2)

    const twice = { ...LONG, rows: [...LONG.rows, { subject: 'P01', label: 'Ruhe', value: 0.5, place: null }] }
    const averaged = applyStep(twice, keyStep('reshape', { by: ['subject'], names: 'label', value: 'value' }))
    expect(near(averaged.table.rows[0].w_k_ruhe, 0.45)).toBe(true)
    expect(averaged.warnings).toEqual([{ code: 'reshape_several', params: { n: 1 } }])

    expect(applyStep(LONG, keyStep('reshape', { by: ['subject'], names: 'label', value: 'label' })).error.code).toBe('choose_two_columns')
    expect(applyStep(LONG, keyStep('reshape', { by: ['subject'], names: '', value: 'value' })).error.code).toBe('choose_column')
    const many = { columns: [text('n'), number('v')], rows: Array.from({ length: MAX_WIDE_COLUMNS + 1 }, (unused, i) => ({ n: `x${i}`, v: i })) }
    expect(applyStep(many, keyStep('reshape', { names: 'n', value: 'v' })).error).toEqual({ code: 'reshape_too_many', params: { n: 41, max: 40 } })
    expect(applyStep({ columns: many.columns, rows: [{ n: '', v: 1 }] }, keyStep('reshape', { names: 'n', value: 'v' })).error.code).toBe('reshape_no_names')
  })

  it('long: chosen columns are stacked into a name and a value - and back again', () => {
    const table = { columns: [text('subject'), number('before', 'vorher'), number('after', 'nachher')], rows: [{ subject: 'P1', before: 5, after: 3 }, { subject: 'P2', before: 6, after: 6 }] }
    const long = applyStep(table, keyStep('reshape', { kind: 'long', columns: ['before', 'after'] }))
    expect(keys(long.table)).toEqual(['subject', 'l_k_name', 'l_k_value'])
    expect(long.table.rows).toEqual([{ subject: 'P1', l_k_name: 'vorher', l_k_value: 5 }, { subject: 'P1', l_k_name: 'nachher', l_k_value: 3 },
      { subject: 'P2', l_k_name: 'vorher', l_k_value: 6 }, { subject: 'P2', l_k_name: 'nachher', l_k_value: 6 }])
    expect(long.table.columns[2].type).toBe('number')
    expect(applyStep(table, keyStep('reshape', { kind: 'long', columns: ['before'] })).error.code).toBe('choose_two_columns')
    const named = runSteps(table, [newStep('source'), keyStep('reshape', { kind: 'long', columns: ['before', 'after'] })], { label: (column) => `«${column.label}»` })
    expect(named[1].table.rows[0].l_k_name).toBe('«vorher»')
    const back = applyStep(long.table, { ...keyStep('reshape', { by: ['subject'], names: 'l_k_name', value: 'l_k_value' }), id: 'w' })
    expect(back.table.rows).toEqual([{ subject: 'P1', w_w_vorher: 5, w_w_nachher: 3 }, { subject: 'P2', w_w_vorher: 6, w_w_nachher: 6 }])
    expect(RESHAPE_KINDS).toEqual(['wide', 'long', 'unpack'])
  })
})

describe('the measurement as a table', () => {
  it('asks the server for every band, for a property of the stimuli and to leave out disturbances', () => {
    const eeg = { ...newStep('source'), kind: 'eeg', event: '3', channel: 2 }
    expect(sourceParams(eeg)).toEqual({ event: '3', stream_type: 'EEG', channel: 2, measure: 'band', band: 'alpha', relative: 1 })
    expect(sourceParams({ ...eeg, band: ALL_BANDS, relative: false })).toEqual({ event: '3', stream_type: 'EEG', channel: 2, measure: 'bands', relative: 0 })
    expect(sourceParams({ ...eeg, condition_question: '12', exclude: '  Störung ', exclude_buffer: '2,5' }))
      .toEqual({ event: '3', stream_type: 'EEG', channel: 2, measure: 'band', band: 'alpha', relative: 1, condition_question: '12', exclude: 'Störung', exclude_buffer: 2.5 })
    const heart = { ...newStep('source'), kind: 'heartrate', event: '3', exclude: 'Störung' }
    expect(sourceParams(heart)).toEqual({ event: '3', stream_type: 'HeartRate', channel: 0, exclude: 'Störung', exclude_buffer: 1 })
    expect(sourceParams({ ...heart, exclude_buffer: 99 }).exclude_buffer).toBe(30)
    expect(sourceParams({ ...heart, exclude_buffer: '' }).exclude_buffer).toBe(1)
    expect(sourceParams({ ...heart, exclude: '   ' })).toEqual({ event: '3', stream_type: 'HeartRate', channel: 0 })
    expect(sourceParams({ ...newStep('source'), event: '3', exclude: 'x', condition_question: '1' })).toEqual({ event: '3' })
    expect([newStep('source').exclude, newStep('source').exclude_buffer, newStep('source').condition_question]).toEqual(['', 1, ''])
  })

  it('every band becomes a column in place of "value"; own bands carry their name and range', () => {
    const row = { subject: 'P01', group: 'A', phase_order: 1, phase: 'Messung', label: 'Lied A', condition: 'ruhig', value: 0.4, band_alpha: '0.4', band_beta: 0.2,
      segment: 1, start_s: 5, end_s: 25, session_id: 7, file: 'a.xdf' }
    const classic = biosignalTable({ rows: [row], band_columns: ['band_alpha', 'band_beta'], bands: [{ key: 'alpha', name: '', low: 8, high: 13 }, { key: 'beta', name: '', low: 13, high: 30 }] })
    expect(keys(classic)).toEqual(['subject', 'group', 'phase_order', 'phase', 'label', 'condition', 'band_alpha', 'band_beta', 'segment', 'start_s', 'end_s', 'session_id', 'file'])
    expect(classic.columns[6]).toEqual({ key: 'band_alpha', label: 'alpha', labelKey: 'builder.bands.alpha', type: 'number' })
    expect([classic.rows[0].band_alpha, classic.rows[0].band_beta, classic.rows[0].value]).toEqual([0.4, 0.2, undefined])
    const ratio = applyStep(classic, keyStep('compute', { kind: 'ratio', columns: ['band_alpha', 'band_beta'] }))
    expect(ratio.table.rows[0].calc_k).toBe(2)
    const own = biosignalTable({ rows: [{ ...row, band_smr: 0.1 }], band_columns: ['band_smr'], custom_bands: true, bands: [{ key: 'smr', name: 'SMR', low: 12, high: 15 }] })
    expect(own.columns[6]).toEqual({ key: 'band_smr', label: 'SMR (12-15 Hz)', type: 'number' })
    expect(keys(biosignalTable({ rows: [row] }))).toEqual(['subject', 'group', 'phase_order', 'phase', 'label', 'condition', 'value', 'segment', 'start_s', 'end_s', 'session_id', 'file'])
  })
})
