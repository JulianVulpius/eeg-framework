import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import {
  ALL_BANDS, BLOCK_ICONS, BLOCK_TYPES, CHART_KINDS, COLUMN_TESTS, COMPUTE_KINDS, ERROR_BARS, FILTER_OPS, GROUPED, GROUP_TESTS, MAX_UNPACK_ROWS, MAX_WIDE_COLUMNS,
  PAIR_STATS, PRACTICE_TABLES, RESHAPE_KINDS, TEST_KINDS, alphaWord, anovaTest, applyStep, biosignalTable, chi2Upper, chiSquare, cronbach, effectWord, fUpper,
  histogramData, joinTables, kendall, mannWhitney, meansData, meansTable, newStep, normalTwoSided, oneSampleTest, ranksOf, runSteps, scatterData, scatterTable,
  sourceParams, spearman, testTables, tukeyFences, wideKey, wilcoxonTest
} from '@/utils/analysisBuilder'
import { TEMPLATES, practiceTable, templateSteps } from '@/utils/analysisExamples'
import { stepSettings } from '@/utils/reportSettings'
import { buildSrcdoc, checkAddon } from '@/utils/addons'
import { placePopover } from '@/utils/tours'
import { MAX_SCALE_POINTS, SLIDER_FROM_POINTS, groupScaleBlocks, isSliderScale, sliderStart, validateValue } from '@/utils/metadataValues'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const read = (...parts) => fs.readFileSync(path.resolve(HERE, '..', '..', ...parts), 'utf8')
const locale = (name) => JSON.parse(read('src', 'locales', `${name}.json`))
const lookup = (data, key) => key.split('.').reduce((node, part) => (node == null ? undefined : node[part]), data)
const near = (value, wanted, digits = 6) => Math.abs(value - wanted) < 0.5 * 10 ** -digits
const keys = (table) => table.columns.map(column => column.key)

const text = (key, label = key) => ({ key, label, type: 'text' })
const number = (key, label = key) => ({ key, label, type: 'number' })
const step = (type, fields) => ({ ...newStep(type), id: 'k', ...fields })

const LONG = {
  columns: [{ key: 'subject', label: 'subject', labelKey: 'builder.columns.subject', type: 'text' }, text('label', 'Stimulus'), number('value', 'Alpha'), number('place', 'Platz')],
  rows: [
    ...[['Ruhe', 0.40, null], ['Lied A', 0.31, 1], ['Lied B', 0.35, 2], ['Lied C', 0.30, 3], ['Lied D', 0.42, 4], ['Lied E', 0.48, 5], ['Lied F', 0.45, 6]]
      .map(([label, value, place]) => ({ subject: 'P01', label, value, place })),
    ...[['Ruhe', 0.20, null], ['Lied A', 0.26, 2], ['Lied B', 0.22, 1], ['Lied C', 0.25, 3]].map(([label, value, place]) => ({ subject: 'P02', label, value, place }))
  ]
}

const CTRL = [4.17, 5.58, 5.18, 6.11, 4.50, 4.61, 5.17, 4.53, 5.33, 5.14]
const TRT1 = [4.81, 4.17, 4.41, 3.59, 5.87, 3.83, 6.03, 4.89, 4.32, 4.69]
const TRT2 = [6.31, 5.12, 5.54, 5.50, 5.37, 5.29, 4.92, 6.15, 5.80, 5.26]
const SLEEP_1 = [0.7, -1.6, -0.2, -1.2, -0.1, 3.4, 3.7, 0.8, 0.0, 2.0]
const SLEEP_2 = [1.9, 0.8, 1.1, 0.1, -0.1, 4.4, 5.5, 1.6, 4.6, 3.4]
const DEPRESSION_1 = [1.83, 0.50, 1.62, 2.48, 1.68, 1.88, 1.55, 3.06, 1.30]
const DEPRESSION_2 = [0.878, 0.647, 0.598, 2.05, 1.06, 1.29, 1.06, 3.14, 1.29]
const plants = () => ({
  columns: [text('subject'), text('group', 'Gruppe'), number('weight', 'Gewicht')],
  rows: [...CTRL.map((weight, i) => ({ subject: `c${i}`, group: 'ctrl', weight })), ...TRT1.map((weight, i) => ({ subject: `a${i}`, group: 'trt1', weight })),
    ...TRT2.map((weight, i) => ({ subject: `b${i}`, group: 'trt2', weight }))]
})
const cases = (counts, rowNames, columnNames) => counts.flatMap((row, r) => row.flatMap((n, c) => Array.from({ length: n }, () => ({ a: rowNames[r], b: columnNames[c] }))))

describe('shaping data (iteration 54)', () => {
  it('ranks: 1 = the smallest, equal numbers share the mean of their places (SciPy: rankdata)', () => {
    expect(ranksOf([1, 2, 2, 3, 4, 4, 5, 6, 7, 7])).toEqual([1, 2.5, 2.5, 4, 5.5, 5.5, 7, 8, 9.5, 9.5])
    expect(ranksOf([])).toEqual([])
  })

  it('a rank within each person: the largest value is place 1, ties share, empty fields stay empty', () => {
    const table = { columns: [text('subject'), number('v')], rows: [3, 1, 3, 7, ''].map(v => ({ subject: 'P1', v })).concat([{ subject: 'P2', v: 5 }, { subject: 'P2', v: 9 }]) }
    const all = applyStep(table, step('compute', { kind: 'rank', columns: ['v'] }))
    expect(all.table.rows.map(row => row.calc_k)).toEqual([4.5, 6, 4.5, 2, null, 3, 1])
    const per = applyStep(table, step('compute', { kind: 'rank', columns: ['v'], by: ['subject'] }))
    expect(per.table.rows.map(row => row.calc_k)).toEqual([2.5, 4, 2.5, 1, null, 2, 1])
    const up = applyStep(table, step('compute', { kind: 'rank', columns: ['v'], by: ['subject'], direction: 'asc' }))
    expect(up.table.rows.map(row => row.calc_k)).toEqual([2.5, 1, 2.5, 4, null, 1, 2])
    expect(per.table.columns.at(-1).label).toBe('# (v)')
    expect(newStep('compute').direction).toBe('desc')
  })

  it('the difference to the rest of the same person, as a difference or in percent', () => {
    const base = step('compute', { kind: 'baseline', columns: ['value'], by: ['subject'], condition: 'label', reference: 'ruhe' })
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
    const bins = applyStep(table, step('compute', { kind: 'bins', columns: ['age'], cuts: '50; 18 30' }))
    expect(bins.table.rows.map(row => row.calc_k)).toEqual(['< 18', '≥ 18, < 30', '≥ 18, < 30', '≥ 50', null])
    expect(bins.table.columns.at(-1).type).toBe('text')
    expect(applyStep(table, step('compute', { kind: 'bins', columns: ['age'], cuts: 'jung alt' })).error.code).toBe('bins_cuts')

    const recode = applyStep(table, step('compute', { kind: 'recode', columns: ['smoker'], map: 'ja = 1; nein = 0; vielleicht =' }))
    expect(recode.table.rows.map(row => row.calc_k)).toEqual([1, 0, 1, null, null])
    expect(recode.table.columns.at(-1).type).toBe('number')
    const words = applyStep(table, step('compute', { kind: 'recode', columns: ['smoker'], map: 'ja = Raucher' }))
    expect(words.table.rows.map(row => row.calc_k)).toEqual(['Raucher', 'Nein', 'Raucher', null, 'vielleicht'])
    expect(words.table.columns.at(-1).type).toBe('text')
    expect(applyStep(table, step('compute', { kind: 'recode', columns: ['smoker'], map: 'ohne Zeichen' })).error.code).toBe('recode_map')
  })

  it('outliers by Tukey\'s fences: marked, or filtered out - with the number said', () => {
    const values = [10, 11, 12, 12, 13, 14, 15, 40]
    expect(tukeyFences(values)).toEqual({ low: 8, high: 18 })
    expect(tukeyFences([1, 2, 3])).toEqual({ low: null, high: null })
    const table = { columns: [number('v')], rows: [...values, ''].map(v => ({ v })) }
    const marked = applyStep(table, step('compute', { kind: 'outlier', columns: ['v'] }))
    expect(marked.table.rows.map(row => row.calc_k)).toEqual([0, 0, 0, 0, 0, 0, 0, 1, null])
    const filtered = applyStep(table, step('filter', { column: 'v', op: 'inlier' }))
    expect(filtered.table.rows.length).toBe(8)
    expect(filtered.warnings).toEqual([{ code: 'outliers_removed', params: { n: 1 } }])
    expect(applyStep({ columns: [text('v')], rows: [] }, step('filter', { column: 'v', op: 'inlier' })).error.code).toBe('not_a_number')
  })

  it('a z value within groups; a group without spread is named', () => {
    const table = { columns: [text('g'), number('v')], rows: [['a', 1], ['a', 3], ['b', 5], ['b', 5]].map(([g, v]) => ({ g, v })) }
    const result = applyStep(table, step('compute', { kind: 'zscore', columns: ['v'], by: ['g'] }))
    expect(result.table.rows.map(row => (row.calc_k === null ? null : Math.round(row.calc_k * 1000) / 1000))).toEqual([-0.707, 0.707, null, null])
    expect(result.warnings).toEqual([{ code: 'groups_without_spread', params: { n: 1 } }])
    expect(applyStep({ ...table, rows: table.rows.slice(2) }, step('compute', { kind: 'zscore', columns: ['v'] })).error.code).toBe('no_spread')
    expect(GROUPED).toEqual(['zscore', 'rank', 'baseline', 'outlier'])
  })

  it('columns get new names; an empty name keeps the old one', () => {
    const result = applyStep(LONG, step('columns', { keep: ['subject', 'value'], rename: { value: '  Alpha (relativ) ', subject: ' ', label: 'x' } }))
    expect(result.table.columns).toEqual([LONG.columns[0], { key: 'value', label: 'Alpha (relativ)', type: 'number' }])
    expect(newStep('columns').rename).toEqual({})
  })

  it('wide: one row per person, one column per stimulus - what a paired test needs', () => {
    const wide = applyStep(LONG, step('reshape', { by: ['subject'], names: 'label', value: 'value' }))
    expect(keys(wide.table)).toEqual(['subject', 'w_k_ruhe', 'w_k_lied_a', 'w_k_lied_b', 'w_k_lied_c', 'w_k_lied_d', 'w_k_lied_e', 'w_k_lied_f'])
    expect(wide.table.columns[2]).toEqual({ key: 'w_k_lied_a', label: 'Lied A', type: 'number' })
    expect(wide.table.rows).toEqual([
      { subject: 'P01', w_k_ruhe: 0.4, w_k_lied_a: 0.31, w_k_lied_b: 0.35, w_k_lied_c: 0.3, w_k_lied_d: 0.42, w_k_lied_e: 0.48, w_k_lied_f: 0.45 },
      { subject: 'P02', w_k_ruhe: 0.2, w_k_lied_a: 0.26, w_k_lied_b: 0.22, w_k_lied_c: 0.25, w_k_lied_d: null, w_k_lied_e: null, w_k_lied_f: null }
    ])
    expect(wide.warnings).toBe(undefined)
    const results = runSteps(LONG, [newStep('source'), step('reshape', { by: ['subject'], names: 'label', value: 'value' }),
      { ...newStep('test'), kind: 'paired', first: 'w_k_ruhe', second: 'w_k_lied_a' }])
    expect(results[2].test.n1).toBe(2)

    const twice = { ...LONG, rows: [...LONG.rows, { subject: 'P01', label: 'Ruhe', value: 0.5, place: null }] }
    const averaged = applyStep(twice, step('reshape', { by: ['subject'], names: 'label', value: 'value' }))
    expect(near(averaged.table.rows[0].w_k_ruhe, 0.45)).toBe(true)
    expect(averaged.warnings).toEqual([{ code: 'reshape_several', params: { n: 1 } }])

    expect(applyStep(LONG, step('reshape', { by: ['subject'], names: 'label', value: 'label' })).error.code).toBe('choose_two_columns')
    expect(applyStep(LONG, step('reshape', { by: ['subject'], names: '', value: 'value' })).error.code).toBe('choose_column')
    const many = { columns: [text('n'), number('v')], rows: Array.from({ length: MAX_WIDE_COLUMNS + 1 }, (unused, i) => ({ n: `x${i}`, v: i })) }
    expect(applyStep(many, step('reshape', { names: 'n', value: 'v' })).error).toEqual({ code: 'reshape_too_many', params: { n: 41, max: 40 } })
    expect(applyStep({ columns: many.columns, rows: [{ n: '', v: 1 }] }, step('reshape', { names: 'n', value: 'v' })).error.code).toBe('reshape_no_names')
  })

  it('long: chosen columns are stacked into a name and a value - and back again', () => {
    const table = { columns: [text('subject'), number('before', 'vorher'), number('after', 'nachher')], rows: [{ subject: 'P1', before: 5, after: 3 }, { subject: 'P2', before: 6, after: 6 }] }
    const long = applyStep(table, step('reshape', { kind: 'long', columns: ['before', 'after'] }))
    expect(keys(long.table)).toEqual(['subject', 'l_k_name', 'l_k_value'])
    expect(long.table.rows).toEqual([{ subject: 'P1', l_k_name: 'vorher', l_k_value: 5 }, { subject: 'P1', l_k_name: 'nachher', l_k_value: 3 },
      { subject: 'P2', l_k_name: 'vorher', l_k_value: 6 }, { subject: 'P2', l_k_name: 'nachher', l_k_value: 6 }])
    expect(long.table.columns[2].type).toBe('number')
    expect(applyStep(table, step('reshape', { kind: 'long', columns: ['before'] })).error.code).toBe('choose_two_columns')
    const named = runSteps(table, [newStep('source'), step('reshape', { kind: 'long', columns: ['before', 'after'] })], { label: (column) => `«${column.label}»` })
    expect(named[1].table.rows[0].l_k_name).toBe('«vorher»')
    const back = applyStep(long.table, { ...step('reshape', { by: ['subject'], names: 'l_k_name', value: 'l_k_value' }), id: 'w' })
    expect(back.table.rows).toEqual([{ subject: 'P1', w_w_vorher: 5, w_w_nachher: 3 }, { subject: 'P2', w_w_vorher: 6, w_w_nachher: 6 }])
    expect(RESHAPE_KINDS).toEqual(['wide', 'long', 'unpack'])
  })
})

describe('means with error bars and a histogram (iteration 55)', () => {
  it('the mean of every category with one standard error or the 95 % interval (SciPy: sem, t.interval)', () => {
    const table = plants()
    const se = applyStep(table, { ...newStep('chart'), kind: 'means', x: 'group', y: 'weight' })
    expect(se.table).toBe(table)
    expect(se.chart.kind).toBe('means')
    expect(se.chart.error).toBe('se')
    expect(se.chart.labels).toEqual(['ctrl', 'trt1', 'trt2'])
    const box = se.chart.boxes[0]
    expect(near(box.mean, 5.032)).toBe(true)
    expect(near(box.se, 0.1843897)).toBe(true)
    expect(near(box.low, 5.032 - 0.1843897) && near(box.high, 5.032 + 0.1843897)).toBe(true)
    const ci = meansData(table, { x: 'group', y: 'weight', series: '', error: 'ci' })
    expect(near(ci.boxes[0].low, 4.6148816) && near(ci.boxes[0].high, 5.4491184)).toBe(true)
    const numbers = meansTable(ci, { x: 'Gruppe' })
    expect(keys(numbers)).toEqual(['x', 'n', 'mean', 'sd', 'se', 'bar_low', 'bar_high'])
    expect(numbers.rows.map(row => row.n)).toEqual([10, 10, 10])
    const split = meansData({ columns: [], rows: [{ g: 'a', s: 'x', v: 1 }, { g: 'b', s: 'y', v: 2 }, { g: 'a', s: 'y', v: 4 }, { g: 'a', s: 'y', v: 6 }] }, { x: 'g', y: 'v', series: 's' })
    expect(split.boxes.map(b => [b.x, b.series, b.n, b.low, b.high])).toEqual([['a', 'x', 1, 1, 1], ['a', 'y', 2, 4, 6], ['b', 'y', 1, 2, 2]])
    expect(keys(meansTable(split))).toEqual(['x', 'series', 'n', 'mean', 'sd', 'se', 'bar_low', 'bar_high'])
    expect(ERROR_BARS).toEqual(['se', 'ci'])
    expect(applyStep(table, { ...newStep('chart'), kind: 'means', x: 'group', y: 'group' }).error.code).toBe('not_a_number')
  })

  it('a histogram: classes of the same width, every value counted once', () => {
    const table = plants()
    const result = applyStep(table, { ...newStep('chart'), kind: 'hist', y: 'weight' })
    expect(result.chart.kind).toBe('hist')
    expect(result.chart.n).toBe(30)
    expect(result.chart.datasets[0].data.reduce((sum, n) => sum + n, 0)).toBe(30)
    expect(result.chart.labels.length).toBe(result.chart.edges.length - 1)
    expect(result.chart.edges[0] <= 3.59 && result.chart.edges.at(-1) >= 6.31).toBe(true)
    const four = histogramData({ columns: [], rows: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map(v => ({ v })) }, { y: 'v', bins: 5 })
    expect(four.edges).toEqual([0, 2, 4, 6, 8, 10])
    expect(four.datasets[0].data).toEqual([2, 2, 2, 2, 3])
    expect(four.labels[0]).toBe('0 … 2')
    expect(histogramData({ columns: [], rows: [] }, { y: 'v' }).n).toBe(0)
    expect(histogramData({ columns: [], rows: [{ v: 3 }, { v: 3 }] }, { y: 'v' }).datasets[0].data).toEqual([2])
    expect(applyStep(table, { ...newStep('chart'), kind: 'hist', y: 'group' }).error.code).toBe('not_a_number')
    expect(CHART_KINDS).toEqual(['bar', 'line', 'box', 'means', 'hist', 'scatter'])
  })
})

describe('statistics (iteration 56) - the numbers a statistics program gives', () => {
  it('the distributions behind the tests (SciPy: chi2.sf, 2 * norm.sf, f.sf)', () => {
    expect(near(chi2Upper(3.84, 1), 0.0500435, 7)).toBe(true)
    expect(near(chi2Upper(12.3, 4), 0.0152544, 7)).toBe(true)
    expect(near(chi2Upper(2, 7), 0.9598404, 7)).toBe(true)
    expect(Math.abs(chi2Upper(40, 10) / 1.694474393e-05 - 1) < 1e-8).toBe(true)
    expect(near(normalTwoSided(1.96), 0.0499958, 7)).toBe(true)
    expect(near(normalTwoSided(-1), 0.3173105, 7)).toBe(true)
    expect(Math.abs(normalTwoSided(6) / 1.973175290e-09 - 1) < 1e-8).toBe(true)
    expect(normalTwoSided(0)).toBe(1)
    expect(near(fUpper(4.846, 2, 27), 0.0159110, 7)).toBe(true)
    expect(near(fUpper(0.4, 3, 12), 0.7555447, 7)).toBe(true)
    expect(near(fUpper(1.7, 5, 100), 0.1415233, 7)).toBe(true)
  })

  it('Spearman and Kendall: exact p without ties, the approximation with ties (SciPy: spearmanr, kendalltau)', () => {
    const x = [1.2, 2.4, 3.1, 4.8, 5.0, 6.7, 7.1, 8.9]
    const y = [2.1, 1.9, 3.8, 4.1, 6.0, 5.5, 8.2, 7.9]
    const tx = [1, 2, 2, 3, 4, 4, 5, 6, 7, 7]
    const ty = [2, 1, 3, 3, 5, 4, 6, 6, 8, 9]
    expect(near(spearman(x, y).rho, 0.9285714) && near(spearman(x, y).p, 0.0008630, 7)).toBe(true)
    expect(near(spearman(tx, ty).rho, 0.9630815) && Math.abs(spearman(tx, ty).p / 7.772909505e-06 - 1) < 1e-8).toBe(true)
    const exact = kendall(x, y)
    expect(near(exact.tau, 0.7857143) && near(exact.p, 0.0055060, 7) && exact.exact).toBe(true)
    const tied = kendall(tx, ty)
    expect(near(tied.tau, 0.8941795) && near(tied.p, 0.0005263, 7) && !tied.exact).toBe(true)
    expect(spearman([1, 2], [2, 1])).toEqual({ n: 2, rho: null, p: null })
    expect(kendall([1, 2, 3], [5, 5, 5]).tau).toBe(null)
    expect(spearman([1, 'x', 3, 4, ''], [2, 9, 1, 5, 7]).n).toBe(3)
  })

  it('the scatter plot names the rank correlations beside r', () => {
    const table = { columns: [number('x'), number('y')], rows: [1.2, 2.4, 3.1, 4.8, 5.0, 6.7, 7.1, 8.9].map((x, i) => ({ x, y: [2.1, 1.9, 3.8, 4.1, 6.0, 5.5, 8.2, 7.9][i] })) }
    const numbers = scatterTable(scatterData(table, { x: 'x', y: 'y' }))
    expect(keys(numbers)).toEqual(['n', 'r', 'r2', 'p', 'slope', 'intercept', 'rho', 'p_rho', 'tau', 'p_tau'])
    expect(near(numbers.rows[0].rho, 0.9285714) && near(numbers.rows[0].tau, 0.7857143)).toBe(true)
    expect(numbers.columns.find(column => column.key === 'p_tau').format).toBe('p')
  })

  it('"Zusammenfassen" with a second column: the relationship per person (SciPy: pearsonr, spearmanr, kendalltau)', () => {
    const result = applyStep(LONG, { ...newStep('summarize'), by: ['subject'], value: 'place', with: 'value' })
    expect(keys(result.table)).toEqual(['subject', ...PAIR_STATS])
    const [one, two] = result.table.rows
    expect(one.n).toBe(6)
    expect(near(one.r, 0.8559202) && near(one.rho, 0.7714286) && near(one.tau, 0.6)).toBe(true)
    expect(two.n).toBe(3)
    expect(applyStep(LONG, { ...newStep('summarize'), value: 'place', with: 'place' }).error.code).toBe('choose_two_columns')
    expect(applyStep(LONG, { ...newStep('summarize'), value: 'place', with: 'label' }).error.code).toBe('not_a_number')
    expect(keys(applyStep(LONG, { ...newStep('summarize'), by: ['subject'], value: 'value' }).table)).toEqual(['subject', 'n', 'mean', 'sd', 'se', 'median', 'min', 'max'])
  })

  it('one group against a value (SciPy: ttest_1samp)', () => {
    const { test } = oneSampleTest([0.31, -0.12, 0.45, 0.6, 0.22, -0.05, 0.38, 0.51, 0.09, 0.27], 0.1)
    expect(near(test.t, 2.2230371) && near(test.p, 0.0532992, 7) && test.df === 9).toBe(true)
    expect(near(test.low, -0.0029212) && near(test.high, 0.3349212)).toBe(true)
    expect(near(test.difference, 0.166)).toBe(true)
    expect(oneSampleTest([1], 0).error.code).toBe('test_too_few')
    expect(oneSampleTest([2, 2, 2], 0).error.code).toBe('test_no_spread')
  })

  it('Mann-Whitney U (SciPy: mannwhitneyu, exact and with ties)', () => {
    const exact = mannWhitney([1.1, 2.5, 3.3, 4.7, 5.2], [3.9, 6.1, 7.4, 8.8, 9.0, 10.3]).test
    expect(exact.u).toBe(2)
    expect(near(exact.p, 0.0173160, 7) && exact.exact).toBe(true)
    expect(near(exact.rb, 2 * 2 / 30 - 1)).toBe(true)
    const tied = mannWhitney([1, 2, 2, 3, 4], [2, 3, 4, 4, 5, 6]).test
    expect(tied.u).toBe(5.5)
    expect(near(tied.p, 0.0933772, 7) && !tied.exact).toBe(true)
    expect(mannWhitney([1], [2, 3]).error.code).toBe('test_too_few')
    expect(mannWhitney([2, 2], [2, 2]).error.code).toBe('test_no_spread')
  })

  it('Wilcoxon signed rank (SciPy: wilcoxon; R: V and the p of its help page)', () => {
    const exact = wilcoxonTest(DEPRESSION_1, DEPRESSION_2).test
    expect(exact.w).toBe(40)
    expect(exact.p).toBe(0.0390625)
    expect(exact.exact).toBe(true)
    const sleep = wilcoxonTest(SLEEP_1, SLEEP_2).test
    expect(sleep.w).toBe(0)
    expect(sleep.used).toBe(9)
    expect(near(sleep.p, 0.0090907, 7) && !sleep.exact).toBe(true)
    expect(sleep.rb).toBe(-1)
    const zeros = wilcoxonTest([5, 7, 3, 9, 6, 6, 8, 4, 7, 10, 2, 5], [4, 7, 5, 6, 6, 3, 9, 1, 4, 8, 2, 3]).test
    expect(zeros.used).toBe(9)
    expect(Math.min(zeros.w, 45 - zeros.w)).toBe(5.5)
    expect(near(zeros.p, 0.0475923, 7)).toBe(true)
    expect(wilcoxonTest([1, 2, 3], [1, 2, 3]).error.code).toBe('test_no_spread')
  })

  it('one-way ANOVA (SciPy: f_oneway; R: summary(aov(weight ~ group, PlantGrowth)))', () => {
    const { test } = anovaTest([{ name: 'ctrl', values: CTRL }, { name: 'trt1', values: TRT1 }, { name: 'trt2', values: TRT2 }])
    expect(near(test.f, 4.8460879) && near(test.p, 0.0159100, 7)).toBe(true)
    expect([test.df1, test.df2]).toEqual([2, 27])
    expect(near(test.eta2, 0.2641483)).toBe(true)
    expect(test.sides.map(side => side.n)).toEqual([10, 10, 10])
    expect(anovaTest([{ name: 'a', values: [1, 2] }]).error.code).toBe('test_choose_groups')
    expect(anovaTest([{ name: 'a', values: [1, 1] }, { name: 'b', values: [2, 2] }]).error.code).toBe('test_no_spread')
  })

  it('chi squared: Yates for 2 x 2, Cramér\'s V from the uncorrected value (SciPy: chi2_contingency, association)', () => {
    const small = cases([[12, 5], [6, 14]], ['A', 'B'], ['ja', 'nein'])
    const two = chiSquare(small.map(row => row.a), small.map(row => row.b)).test
    expect(near(two.chi2, 4.5439392) && near(two.p, 0.0330355, 7) && two.df === 1 && two.yates).toBe(true)
    expect(near(two.v, 0.4046938) && near(two.min_expected, 8.2702703)).toBe(true)
    expect(two.counts).toEqual([[12, 5], [6, 14]])
    const wide = cases([[10, 20, 30], [25, 15, 10]], ['A', 'B'], ['x', 'y', 'z'])
    const three = chiSquare(wide.map(row => row.a), wide.map(row => row.b)).test
    expect(near(three.chi2, 16.3690476) && near(three.p, 0.0002789, 7) && three.df === 2 && !three.yates).toBe(true)
    expect(near(three.v, 0.3857584)).toBe(true)
    expect(chiSquare(['a', 'a'], ['x', 'y']).error.code).toBe('test_one_category')
  })

  it('Cronbach\'s alpha with the item statistics (numpy, from the formula)', () => {
    const items = [[4, 5, 3, 4, 2, 5, 3, 4, 1, 2], [3, 5, 3, 5, 2, 4, 2, 4, 2, 2], [4, 4, 2, 5, 1, 5, 3, 3, 1, 3], [2, 5, 4, 4, 3, 4, 3, 5, 2, 1]]
    const { test } = cronbach(items.map((values, i) => ({ name: `Frage ${i + 1}`, values })))
    expect(near(test.alpha, 0.8996145)).toBe(true)
    expect(test.sides.map(side => Math.round(side.alpha_without * 1e6) / 1e6)).toEqual([0.81485, 0.828221, 0.905709, 0.923259])
    expect(test.sides.map(side => Math.round(side.r_it * 1e6) / 1e6)).toEqual([0.922953, 0.903728, 0.688884, 0.625119])
    expect([test.items, test.n]).toEqual([4, 10])
    const two = cronbach([{ name: 'a', values: [1, 2, 3, 4, ''] }, { name: 'b', values: [2, 2, 3, 5, 5] }]).test
    expect(two.n).toBe(4)
    expect(two.sides[0].alpha_without).toBe(null)
    expect(cronbach([{ name: 'a', values: [1, 2] }, { name: 'b', values: [2, 1] }]).error).toEqual({ code: 'cronbach_too_few', params: { n: 2 } })
    expect(cronbach([{ name: 'a', values: [1, 2, 3] }]).error.code).toBe('choose_two_columns')
  })

  it('effect sizes and alpha in words (rules of thumb)', () => {
    expect([0.05, 0.2, -0.4, 0.6].map(value => effectWord('r', value))).toEqual(['tiny', 'small', 'medium', 'large'])
    expect([0.005, 0.03, 0.1, 0.2].map(value => effectWord('eta2', value))).toEqual(['tiny', 'small', 'medium', 'large'])
    expect(effectWord('r', NaN)).toBe(null)
    expect([0.95, 0.85, 0.72, 0.65, 0.3].map(alphaWord)).toEqual(['excellent', 'good', 'acceptable', 'questionable', 'poor'])
  })
})

describe('the "Test" block with the new tests (iteration 56)', () => {
  it('the kinds, and which form each one needs', () => {
    expect(TEST_KINDS).toEqual(['welch', 'paired', 'mannwhitney', 'wilcoxon', 'anova', 'onesample', 'chi2', 'cronbach'])
    expect(GROUP_TESTS).toEqual(['welch', 'mannwhitney', 'anova'])
    expect(COLUMN_TESTS).toEqual(['paired', 'wilcoxon'])
    expect([newStep('test').mu, newStep('test').columns]).toEqual([0, []])
  })

  it('ANOVA takes every group of the column and says that it does not name the one that differs', () => {
    const table = plants()
    const result = applyStep(table, { ...newStep('test'), kind: 'anova', value: 'weight', group: 'group' })
    expect(result.table).toBe(table)
    expect(result.test.names).toEqual(['ctrl', 'trt1', 'trt2'])
    expect(result.warnings).toEqual([{ code: 'anova_which', params: {} }])
    const numbers = testTables(result.test, { side: 'Gruppe' })
    expect(numbers.sides.rows.map(row => row.name)).toEqual(['ctrl', 'trt1', 'trt2'])
    expect(keys(numbers.result)).toEqual(['f', 'df1', 'df2', 'p', 'eta2'])
    const one = { ...table, rows: table.rows.filter(row => row.group === 'ctrl') }
    expect(applyStep(one, { ...newStep('test'), kind: 'anova', value: 'weight', group: 'group' }).error).toEqual({ code: 'test_one_group', params: { n: 1 } })
  })

  it('Mann-Whitney: two groups by themselves, three ask which two; ties are named', () => {
    const table = plants()
    const base = { ...newStep('test'), kind: 'mannwhitney', value: 'weight', group: 'group' }
    expect(applyStep(table, base).error).toEqual({ code: 'test_choose_groups', params: { n: 3 } })
    const result = applyStep(table, { ...base, a: 'ctrl', b: 'trt2' })
    expect(result.test.kind).toBe('mannwhitney')
    expect(result.warnings).toEqual([])
    const numbers = testTables(result.test, { side: 'Gruppe' })
    expect(keys(numbers.sides)).toEqual(['name', 'n', 'median', 'mean', 'sd'])
    expect(keys(numbers.result)).toEqual(['u', 'p', 'rb'])
    const tied = { columns: table.columns, rows: [1, 2, 2, 3, 4].map((weight, i) => ({ subject: `a${i}`, group: 'a', weight }))
      .concat([2, 3, 4, 4, 5, 6].map((weight, i) => ({ subject: `b${i}`, group: 'b', weight }))) }
    expect(applyStep(tied, base).warnings.map(warning => warning.code)).toEqual(['test_small', 'test_ties'])
  })

  it('Wilcoxon: two columns; pairs without a difference are named', () => {
    const table = { columns: [text('subject'), number('one', 'Mittel 1'), number('two', 'Mittel 2')], rows: SLEEP_1.map((one, i) => ({ subject: `P${i}`, one, two: SLEEP_2[i] })) }
    const result = applyStep(table, { ...newStep('test'), kind: 'wilcoxon', first: 'one', second: 'two' })
    expect(result.test.names).toEqual(['Mittel 1', 'Mittel 2'])
    expect(result.test.keys).toEqual(['one', 'two'])
    expect(result.warnings).toEqual([{ code: 'test_ties', params: {} }, { code: 'test_zero_differences', params: { n: 1 } }])
    expect(keys(testTables(result.test).result)).toEqual(['w', 'n_used', 'p', 'rb'])
  })

  it('one group against a value: the default is 0; an empty field counts as 0', () => {
    const table = { columns: [text('subject'), number('rho', 'Zusammenhang')], rows: [0.31, -0.12, 0.45, 0.6, 0.22, -0.05, 0.38, 0.51, 0.09, 0.27].map((rho, i) => ({ subject: `P${i}`, rho })) }
    const result = applyStep(table, { ...newStep('test'), kind: 'onesample', value: 'rho' })
    expect(result.test.mu).toBe(0)
    expect(near(result.test.difference, 0.266)).toBe(true)
    expect(result.warnings).toEqual([])
    expect(applyStep(table, { ...newStep('test'), kind: 'onesample', value: 'rho', mu: '' }).test.mu).toBe(0)
    expect(near(applyStep(table, { ...newStep('test'), kind: 'onesample', value: 'rho', mu: '0,1' }).test.t, 2.2230371)).toBe(true)
    expect(applyStep(table, { ...newStep('test'), kind: 'onesample', value: 'rho', mu: 'null' }).error.code).toBe('enter_value')
    const numbers = testTables(result.test, { side: 'Spalte' })
    expect(numbers.sides.rows).toEqual([{ name: 'Zusammenhang', n: 10, mean: result.test.mean1, sd: result.test.sd1 }])
    expect(keys(numbers.result)).toEqual(['mu', 'difference', 'ci_low', 'ci_high', 't', 'df', 'p', 'd'])
  })

  it('chi squared: the table of counts, and a warning when a field expects fewer than five', () => {
    const rows = cases([[12, 5], [6, 14]], ['A', 'B'], ['ja', 'nein'])
    const table = { columns: [text('a', 'Gruppe'), text('b', 'Antwort')], rows }
    const result = applyStep(table, { ...newStep('test'), kind: 'chi2', first: 'a', second: 'b' })
    expect(result.warnings).toEqual([])
    const numbers = testTables(result.test, { side: 'Gruppe' })
    expect(numbers.sides.columns.map(column => column.label)).toEqual(['Gruppe', 'ja', 'nein', 'total'])
    expect(numbers.sides.rows).toEqual([{ name: 'A', c0: 12, c1: 5, total: 17 }, { name: 'B', c0: 6, c1: 14, total: 20 }])
    expect(keys(numbers.result)).toEqual(['chi2', 'df', 'p', 'v', 'n'])
    const few = { columns: table.columns, rows: cases([[3, 1], [1, 3]], ['A', 'B'], ['ja', 'nein']) }
    expect(applyStep(few, { ...newStep('test'), kind: 'chi2', first: 'a', second: 'b' }).warnings).toEqual([{ code: 'test_small', params: { n: 8 } }, { code: 'chi2_expected', params: { value: 2 } }])
    expect(applyStep(table, { ...newStep('test'), kind: 'chi2', first: 'a', second: 'a' }).error.code).toBe('choose_two_columns')
  })

  it('Cronbach\'s alpha: the questions as columns', () => {
    const items = [[4, 5, 3, 4, 2, 5, 3, 4, 1, 2], [3, 5, 3, 5, 2, 4, 2, 4, 2, 2], [4, 4, 2, 5, 1, 5, 3, 3, 1, 3]]
    const table = { columns: [number('q1', 'Frage 1'), number('q2', 'Frage 2'), number('q3', 'Frage 3'), text('note')], rows: items[0].map((unused, i) => ({ q1: items[0][i], q2: items[1][i], q3: items[2][i], note: '' })) }
    const result = applyStep(table, { ...newStep('test'), kind: 'cronbach', columns: ['q1', 'q2', 'q3', 'q1'] })
    expect(result.test.items).toBe(3)
    expect(near(result.test.alpha, 0.9232595)).toBe(true)
    expect(result.warnings).toEqual([])
    const numbers = testTables(result.test, { side: 'Frage' })
    expect(keys(numbers.sides)).toEqual(['name', 'r_it', 'alpha_without'])
    expect(numbers.sides.rows.map(row => row.name)).toEqual(['Frage 1', 'Frage 2', 'Frage 3'])
    expect(keys(numbers.result)).toEqual(['alpha', 'items', 'n'])
    expect(applyStep(table, { ...newStep('test'), kind: 'cronbach', columns: ['q1'] }).error.code).toBe('choose_two_columns')
    expect(applyStep(table, { ...newStep('test'), kind: 'cronbach', columns: ['q1', 'note'] }).error.code).toBe('not_a_number')
  })
})

describe('the measurement as a table (iteration 57)', () => {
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
    const ratio = applyStep(classic, step('compute', { kind: 'ratio', columns: ['band_alpha', 'band_beta'] }))
    expect(ratio.table.rows[0].calc_k).toBe(2)
    const own = biosignalTable({ rows: [{ ...row, band_smr: 0.1 }], band_columns: ['band_smr'], custom_bands: true, bands: [{ key: 'smr', name: 'SMR', low: 12, high: 15 }] })
    expect(own.columns[6]).toEqual({ key: 'band_smr', label: 'SMR (12-15 Hz)', type: 'number' })
    expect(keys(biosignalTable({ rows: [row] }))).toEqual(['subject', 'group', 'phase_order', 'phase', 'label', 'condition', 'value', 'segment', 'start_s', 'end_s', 'session_id', 'file'])
  })
})

describe('the new parts are known everywhere (iterations 54-56)', () => {
  it('the block "reshape" has an icon and the server accepts it', () => {
    expect(BLOCK_TYPES).toContain('reshape')
    expect(BLOCK_ICONS.reshape).toBeTruthy()
    const server = read('..', 'backend', 'eeg_api', 'views', 'analysis_builder.py')
    const types = /STEP_TYPES = \(([^)]*)\)/.exec(server)[1]
    for (const type of [...BLOCK_TYPES, 'source', 'addon']) expect(types, type).toContain(`'${type}'`)
    expect(FILTER_OPS).toContain('inlier')
    expect(COMPUTE_KINDS.slice(6)).toEqual(['rank', 'baseline', 'bins', 'recode', 'outlier'])
  })

  it('every choice, error and hint has a text in both languages', () => {
    const errors = ['bins_cuts', 'recode_map', 'baseline_missing', 'reshape_no_names', 'reshape_too_many', 'test_one_group', 'test_one_category', 'cronbach_too_few']
    const warnings = ['outliers_removed', 'groups_without_spread', 'baseline_some', 'reshape_several', 'test_ties', 'test_zero_differences', 'chi2_expected', 'anova_which']
    const stats = ['rho', 'p_rho', 'tau', 'p_tau', 'bar_low', 'bar_high', 'count', 'total', 'mu', 'u', 'w', 'n_used', 'rb', 'f', 'df1', 'df2', 'eta2', 'chi2', 'v', 'alpha',
      'items', 'r_it', 'alpha_without']
    const sizes = ['tiny', 'small', 'medium', 'large']
    const wanted = ['builder.blocks.reshape.title', 'builder.blocks.reshape.desc', 'builder.filter.inlier_note', 'builder.columns.rename', 'builder.columns.rename_same',
      'builder.compute.direction', 'builder.compute.rank_desc', 'builder.compute.rank_asc', 'builder.compute.condition', 'builder.compute.reference',
      'builder.compute.mode', 'builder.compute.mode_difference', 'builder.compute.mode_percent', 'builder.compute.cuts', 'builder.compute.map',
      'builder.compute.map_example', 'builder.compute.by.other', 'builder.compute.by.baseline', 'builder.reshape.kind', 'builder.reshape.names',
      'builder.reshape.value', 'builder.reshape.by', 'builder.reshape.columns', 'builder.reshape.name_column', 'builder.reshape.value_column',
      'builder.summarize.with', 'builder.summarize.note_with', 'builder.chart.error', 'builder.chart.bins', 'builder.chart.bins_auto', 'builder.chart.y_hist',
      'builder.chart.note_means', 'builder.chart.note_hist', 'builder.test.groups', 'builder.test.mu', 'builder.test.cat_first', 'builder.test.cat_second',
      'builder.test.items', 'builder.test.item', 'builder.source.all_bands', 'builder.source.condition', 'builder.source.exclude', 'builder.source.exclude_example',
      'builder.source.exclude_buffer', 'builder.source.exclude_help', 'builder.source.excluded', 'builder.source.excluded_none',
      ...FILTER_OPS.map(op => `builder.filter.ops.${op}`), ...COMPUTE_KINDS.map(kind => `builder.compute.kinds.${kind}`),
      ...COMPUTE_KINDS.slice(5).map(kind => `builder.compute.notes.${kind}`), ...RESHAPE_KINDS.flatMap(kind => [`builder.reshape.kinds.${kind}`, `builder.reshape.notes.${kind}`]),
      ...CHART_KINDS.map(kind => `builder.chart.kinds.${kind}`), ...ERROR_BARS.flatMap(kind => [`builder.chart.errors.${kind}`, `builder.chart.means_title.${kind}`, `builder.chart.means_numbers.${kind}`]),
      ...TEST_KINDS.flatMap(kind => [`builder.test.kinds.${kind}`, `builder.test.notes.${kind}`, `builder.test.sentence.${kind}`]),
      ...['yes', 'no', 'anova_yes', 'anova_no', 'chi2_yes', 'chi2_no', 'one_yes', 'one_no'].map(name => `builder.test.verdict.${name}`),
      ...sizes.flatMap(name => [`builder.test.size.${name}`, `builder.test.size_r.${name}`, `builder.test.size_eta.${name}`]),
      ...['excellent', 'good', 'acceptable', 'questionable', 'poor'].map(name => `builder.test.alpha.${name}`),
      ...stats.map(name => `builder.stats.${name}`), ...errors.map(name => `builder.errors.${name}`), ...warnings.map(name => `builder.warnings.${name}`)]
    for (const language of ['de', 'en']) {
      const data = locale(language)
      const missing = wanted.filter(key => typeof lookup(data, key) !== 'string' || !lookup(data, key).trim())
      expect(missing, language).toEqual([])
    }
  })

  it('the report says what was set in the new blocks', () => {
    const names = { subject: 'Proband', label: 'Stimulus', value: 'Alpha', q1: 'Frage 1', q2: 'Frage 2' }
    const say = { t: (key) => key, column: (key) => names[key] || '', above: (key) => names[key] || '', study: () => '', group: () => '', phase: () => '',
      addon: () => '', analysis: () => '', band: () => '' }
    expect(stepSettings({ type: 'reshape', kind: 'wide', by: ['subject'], names: 'label', value: 'value' }, say))
      .toEqual(['builder.reshape.kind: builder.reshape.kinds.wide', 'builder.reshape.names: Stimulus · builder.reshape.value: Alpha', 'builder.reshape.by: Proband'])
    expect(stepSettings({ type: 'reshape', kind: 'long', columns: ['q1', 'q2'] }, say))
      .toEqual(['builder.reshape.kind: builder.reshape.kinds.long', 'builder.reshape.columns: Frage 1, Frage 2'])
    expect(stepSettings({ type: 'compute', kind: 'baseline', columns: ['value'], by: ['subject'], condition: 'label', reference: 'Ruhe', mode: 'percent' }, say))
      .toEqual(['builder.compute.kind: builder.compute.kinds.baseline', 'builder.compute.columns: Alpha',
        'builder.compute.condition: Stimulus = Ruhe · builder.compute.mode_percent', 'builder.report.by: Proband'])
    expect(stepSettings({ type: 'compute', kind: 'rank', columns: ['value'], by: [], direction: 'asc' }, say)[2]).toBe('builder.compute.direction: builder.compute.rank_asc')
    const sayNames = { ...say, t: (key, params) => (params ? `${key}(${params.from}|${params.to})` : key) }
    expect(stepSettings({ type: 'columns', keep: ['value'], rename: { value: 'Alpha (relativ)', label: 'weg' } }, sayNames))
      .toEqual(['builder.columns.keep: Alpha', 'builder.columns.renamed(Alpha|Alpha (relativ))'])
    expect(stepSettings({ type: 'filter', column: 'value', op: 'inlier', value: '' }, say)).toEqual(['Alpha builder.filter.ops.inlier'])
    expect(stepSettings({ type: 'summarize', by: ['subject'], value: 'value', with: 'q1', count: false }, say))
      .toEqual(['builder.summarize.value: Alpha', 'builder.summarize.with: Frage 1', 'builder.report.by: Proband'])
    expect(stepSettings({ type: 'chart', kind: 'means', x: 'label', y: 'value', series: '', error: 'ci' }, say))
      .toEqual(['builder.chart.kind: builder.chart.kinds.means', 'x: Stimulus · y: Alpha', 'builder.chart.error: builder.chart.errors.ci'])
    expect(stepSettings({ type: 'chart', kind: 'hist', y: 'value', bins: 8 }, say)).toEqual(['builder.chart.kind: builder.chart.kinds.hist', 'Alpha · builder.chart.bins: 8'])
    expect(stepSettings({ type: 'test', kind: 'cronbach', columns: ['q1', 'q2'] }, say)[1]).toBe('builder.test.items: Frage 1, Frage 2')
    expect(stepSettings({ type: 'test', kind: 'chi2', first: 'label', second: 'subject' }, say)[1]).toBe('Stimulus × Proband')
    expect(stepSettings({ type: 'test', kind: 'onesample', value: 'value', mu: '' }, say)[1]).toBe('builder.test.value: Alpha · builder.test.mu: 0')
    expect(stepSettings({ type: 'test', kind: 'wilcoxon', first: 'q1', second: 'q2' }, say)[1]).toBe('Frage 1 − Frage 2')
    expect(stepSettings({ type: 'source', kind: 'eeg', event: '3', channel: 0, band: ALL_BANDS, relative: false, exclude: ' Störung ', exclude_buffer: 2 }, say))
      .toEqual(['builder.source.kind: builder.source.kinds.eeg', 'analysis.study: -', 'builder.source.channel: 1', 'builder.source.band: builder.source.all_bands',
        'builder.source.exclude: Störung (± 2 s)'])
    for (const type of [...BLOCK_TYPES, 'source', 'addon']) expect(stepSettings(newStep(type), say).length > 0, type).toBe(true)
  })
})

describe('a scale with many points is a slider (iteration 58)', () => {
  const scale = (min, max, extra = {}) => ({ id: `${min}-${max}`, name: 'Frage', expected_data_type: 'SCALE', min_value: min, max_value: max, ...extra })

  it('up to 11 points buttons, from 12 a slider; the server allows up to 101', () => {
    expect([SLIDER_FROM_POINTS, MAX_SCALE_POINTS]).toEqual([12, 101])
    expect([scale(1, 5), scale(0, 10), scale(1, 12), scale(0, 100)].map(isSliderScale)).toEqual([false, false, true, true])
    expect(isSliderScale({ expected_data_type: 'INTEGER', min_value: 0, max_value: 100 })).toBe(false)
    expect(isSliderScale({ expected_data_type: 'SCALE' })).toBe(false)
    expect(sliderStart(scale(0, 100))).toBe(50)
    const server = read('..', 'backend', 'eeg_api', 'serializers', 'metadata.py')
    expect(/MAX_SCALE_POINTS = (\d+)/.exec(server)[1]).toBe(String(MAX_SCALE_POINTS))
  })

  it('a slider is never a row of a matrix; the answers are checked like every scale', () => {
    const blocks = groupScaleBlocks([scale(1, 10), scale(1, 10), scale(0, 100), scale(0, 100), scale(1, 10)])
    expect(blocks.map(block => block.kind)).toEqual(['matrix', 'single', 'single', 'single'])
    expect(blocks[0].defs.length).toBe(2)
    const t = (key) => key
    expect(validateValue(scale(0, 100), 100, true, t)).toBe('')
    expect(validateValue(scale(0, 100), 37, true, t)).toBe('')
    expect(validateValue(scale(0, 100), 101, true, t)).toBe('views.runner.limit_between')
    expect(validateValue(scale(0, 100), '', true, t)).toBeTruthy()
  })

  it('the questionnaire for at home follows the same rule', () => {
    const file = read('..', 'backend', 'eeg_api', 'resources', 'fragebogen.html')
    expect(file).toContain(`var SLIDER_FROM_POINTS = ${SLIDER_FROM_POINTS}`)
    expect(file).toContain("type: 'range'")
    expect(file).toContain('sliderHint')
  })

  it('the new templates and the slider have texts in both languages', () => {
    const wanted = ['views.runner.slider_hint', 'views.runner.slider_empty', 'views.metadata.scale_slider_hint',
      ...['eeg_conditions', 'sleep', 'mood', 'disturbance_markers'].flatMap(id => [`templates.packs.${id}.title`, `templates.packs.${id}.text`])]
    for (const language of ['de', 'en']) {
      const data = locale(language)
      expect(wanted.filter(key => typeof lookup(data, key) !== 'string' || !lookup(data, key).trim()), language).toEqual([])
    }
    const server = read('..', 'backend', 'eeg_api', 'services', 'templates.py')
    const packs = [...server.slice(server.indexOf('PACKS = {')).matchAll(/^ {4}'([a-z_]+)': \('/gm)].map(match => match[1])
    expect(packs.length).toBe(11)
    expect(packs.filter(id => !lookup(locale('de'), `templates.packs.${id}.title`) || !lookup(locale('en'), `templates.packs.${id}.title`))).toEqual([])
  })
})

describe('the single values of an add-on become rows (iteration 59)', () => {
  const entries = [{ stimulus: 'Lied A', rating: 7, rank: 2, known: true }, { stimulus: 'Lied B', rating: 4, rank: 1, extra: { a: 1 } }]
  const table = {
    columns: [text('subject'), text('list', 'Reize: Einzelwerte'), number('age', 'Alter')],
    rows: [{ subject: 'P1', list: JSON.stringify(entries), age: 30 }, { subject: 'P2', list: '', age: 40 }, { subject: 'P3', list: 'kaputt', age: 50 },
      { subject: 'P4', list: [3, '5'], age: 60 }]
  }

  it('one row per entry, a column per field; nothing saved is left out silently, no list is named', () => {
    const result = applyStep(table, step('reshape', { kind: 'unpack', value: 'list' }))
    expect(keys(result.table)).toEqual(['subject', 'age', 'u_k_nr', 'u_k_stimulus', 'u_k_rating', 'u_k_rank', 'u_k_known', 'u_k_extra', 'u_k_value'])
    expect(result.table.columns.slice(2).map(column => column.type)).toEqual(['number', 'text', 'number', 'number', 'number', 'text', 'number'])
    expect(result.table.columns[3].label).toBe('stimulus')
    expect(result.table.rows).toEqual([
      { subject: 'P1', age: 30, u_k_nr: 1, u_k_stimulus: 'Lied A', u_k_rating: 7, u_k_rank: 2, u_k_known: 1, u_k_extra: null, u_k_value: null },
      { subject: 'P1', age: 30, u_k_nr: 2, u_k_stimulus: 'Lied B', u_k_rating: 4, u_k_rank: 1, u_k_known: null, u_k_extra: '{"a":1}', u_k_value: null },
      { subject: 'P4', age: 60, u_k_nr: 1, u_k_stimulus: null, u_k_rating: null, u_k_rank: null, u_k_known: null, u_k_extra: null, u_k_value: 3 },
      { subject: 'P4', age: 60, u_k_nr: 2, u_k_stimulus: null, u_k_rating: null, u_k_rank: null, u_k_known: null, u_k_extra: null, u_k_value: 5 }
    ])
    expect(result.warnings).toEqual([{ code: 'unpack_skipped', params: { n: 1 } }])
    expect(applyStep(table, step('reshape', { kind: 'unpack', value: 'subject' })).error.code).toBe('unpack_no_list')
    expect(applyStep(table, step('reshape', { kind: 'unpack', value: '' })).error.code).toBe('choose_column')
    const huge = { columns: [text('list')], rows: [{ list: JSON.stringify(Array.from({ length: MAX_UNPACK_ROWS + 1 }, () => 1)) }] }
    expect(applyStep(huge, step('reshape', { kind: 'unpack', value: 'list' })).error).toEqual({ code: 'unpack_too_many', params: { n: 50001, max: 50000 } })
  })

  it('from there to the agreement per person: rank and rating of every stimulus', () => {
    const people = { columns: [text('subject'), text('list')], rows: ['P1', 'P2'].map((subject, p) => ({ subject,
      list: JSON.stringify([1, 2, 3, 4, 5].map(i => ({ stimulus: `S${i}`, rank: i, rating: p ? i : 10 - 2 * i }))) })) }
    const results = runSteps(people, [newStep('source'), step('reshape', { kind: 'unpack', value: 'list' }),
      { ...newStep('summarize'), by: ['subject'], value: 'u_k_rank', with: 'u_k_rating' }])
    expect(results[2].table.rows.map(row => [row.subject, row.n, row.rho, row.tau])).toEqual([['P1', 5, -1, -1], ['P2', 5, 1, 1]])
    expect(stepSettings({ type: 'reshape', kind: 'unpack', value: 'list' }, { t: (key) => key, column: () => '', above: () => 'Reize: Einzelwerte' }))
      .toEqual(['builder.reshape.kind: builder.reshape.kinds.unpack', 'builder.reshape.list: Reize: Einzelwerte'])
  })
})

describe('ready tasks (iteration 59)', () => {
  const FILES = ['rest-eeg', 'breathing', 'oddball', 'go-nogo', 'stroop', 'n-back', 'stimulus-block', 'paired-comparison']
  const KEYS = ['rest_eeg', 'breathing', 'oddball', 'go_nogo', 'stroop', 'n_back', 'stimulus_block', 'paired_comparison']
  const task = (name) => read('src', 'addons', 'tasks', `${name}.html`)

  it('every task passes the add-on check without a hint and is listed', () => {
    const index = read('src', 'addons', 'tasks', 'index.js')
    for (const [i, name] of FILES.entries()) {
      const result = checkAddon(task(name))
      expect(result.ok, name).toBe(true)
      expect(result.notes, name).toEqual([])
      expect(index, name).toContain(`'./${name}.html?raw'`)
      expect(index, name).toContain(`key: '${KEYS[i]}'`)
    }
    expect((index.match(/\.html\?raw'/g) || []).length).toBe(FILES.length)
  })

  it('every task speaks German and English, sends every marker it names and saves every result it names', () => {
    for (const name of FILES) {
      const code = task(name)
      const { manifest } = checkAddon(code)
      expect(code, name).toContain("eeg.language === 'en'")
      expect(manifest.triggers.filter(trigger => !code.includes(`'${trigger.code}'`)).map(trigger => trigger.code), name).toEqual([])
      expect(manifest.outputs.filter(output => !code.includes(`${output.key}:`)).map(output => output.key), name).toEqual([])
      expect(manifest.outputs.some(output => output.type === 'json'), name).toBe(name !== 'breathing')
      expect(/Math\.random\(\)\s*-\s*0?\.5/.test(code), name).toBe(false)
    }
  })

  it('the marker codes of the tasks do not overlap - not with each other, not with the standard markers or the disturbances', () => {
    const seen = new Map()
    for (const name of FILES) {
      for (const trigger of checkAddon(task(name)).manifest.triggers) {
        expect(seen.has(trigger.code), `${trigger.code} in ${name} and ${seen.get(trigger.code)}`).toBe(false)
        seen.set(trigger.code, name)
        const number = Number(trigger.code)
        expect(number >= 20 && number <= 89, `${name}: ${trigger.code}`).toBe(true)
      }
    }
    expect(seen.size).toBe(28)
  })

  it('an add-on knows the number of its session (for an order that takes turns); a test run counts as 0', () => {
    expect(buildSrcdoc('<html><head></head></html>', { session: 7 })).toContain('"session":7')
    expect(buildSrcdoc('<html><head></head></html>', {})).toContain('"session":0')
    expect(read('src', 'utils', 'addons.js')).toContain('session: Number(C.session) || 0')
    expect(task('stimulus-block')).toContain('eeg.session')
    expect(read('src', 'addons', 'aiTemplate.js').match(/eeg\.session/g).length).toBe(2)
  })

  it('the cards of the tasks and the new texts of the builder exist in both languages', () => {
    const wanted = ['templates.tasks_title', 'templates.tasks_intro', 'templates.tasks_after', 'templates.tasks_no_right', 'templates.task_add', 'templates.task_done',
      'templates.task_done_media', 'templates.task_markers', 'templates.task_media', 'builder.reshape.list', 'builder.reshape.position_column',
      'builder.errors.unpack_no_list', 'builder.errors.unpack_too_many', 'builder.warnings.unpack_skipped',
      ...['rest', 'body', 'attention', 'memory', 'stimuli'].map(kind => `templates.task_kinds.${kind}`),
      ...KEYS.flatMap(key => [`templates.tasks.${key}.title`, `templates.tasks.${key}.text`])]
    for (const language of ['de', 'en']) {
      const data = locale(language)
      expect(wanted.filter(key => typeof lookup(data, key) !== 'string' || !lookup(data, key).trim()), language).toEqual([])
    }
  })
})

describe('two whole experiments (iteration 60)', () => {
  const NAMES = { eyes: ['Augen auf', 'Augen zu'], eyesWord: 'Augen', rest: 'Ruhe', delta: 'Alpha minus Ruhe' }
  it('the practice tables: a resting measurement like the EEG source gives it, and stimuli with rating, rank and alpha', () => {
    expect(PRACTICE_TABLES.slice(0, 4)).toEqual(['answers', 'pulse', 'rest', 'stimuli'])
    const rest = practiceTable('rest', { eyes: ['Eyes open', 'Eyes closed'] })
    expect(keys(rest)).toEqual(['subject', 'label', 'segment', 'value'])
    expect(rest.rows.length).toBe(48)
    expect(rest.rows.slice(0, 4).map(row => [row.subject, row.label, row.segment])).toEqual([['P01', 'Eyes open', 1], ['P01', 'Eyes closed', 2],
      ['P01', 'Eyes open', 3], ['P01', 'Eyes closed', 4]])
    const stimuli = practiceTable('stimuli', NAMES)
    expect(keys(stimuli)).toEqual(['subject', 'stimulus', 'position', 'rating', 'rank', 'alpha'])
    expect(stimuli.rows.length).toBe(60)
    expect(stimuli.rows[0]).toEqual({ subject: 'P01', stimulus: 'Ruhe', position: 0, rating: null, rank: null, alpha: 0.31 })
    expect(stimuli.rows.slice(1, 6).map(row => row.position)).toEqual([1, 2, 3, 4, 5])
    for (const subject of ['P01', 'P10']) {
      expect(stimuli.rows.filter(row => row.subject === subject && row.rank !== null).map(row => row.rank).sort()).toEqual([1, 2, 3, 4, 5])
    }
    for (const column of [...rest.columns, ...stimuli.columns]) expect(Boolean(column.labelKey), column.key).toBe(true)
  })

  it('alpha with eyes closed: the blocks give the numbers a statistics program gives (SciPy: paired t = -5.5203, df = 11, p = 0.00018)', () => {
    const steps = templateSteps('practice_alpha', NAMES)
    expect(steps.map(step => step.type)).toEqual(['source', 'summarize', 'chart', 'reshape', 'test'])
    expect([steps[4].first, steps[4].second]).toEqual(['', ''])
    steps[4].first = wideKey('breit', 'Augen auf')
    steps[4].second = wideKey('breit', 'Augen zu')
    const results = runSteps(practiceTable('rest', NAMES), steps)
    expect(results[1].table.rows.length).toBe(24)
    expect(results[2].chart.boxes.map(box => [box.x, box.n, Math.round(box.mean * 100) / 100])).toEqual([['Augen auf', 12, 0.19], ['Augen zu', 12, 0.26]])
    expect(keys(results[3].table)).toEqual(['subject', 'w_breit_augen_auf', 'w_breit_augen_zu'])
    const test = results[4].test
    expect(near(test.t, -5.5202522) && test.df === 11 && near(test.p, 0.0001806, 7)).toBe(true)
    expect(near(test.d, -1.5935596)).toBe(true)
    expect(results[4].warnings).toEqual([])
  })

  it('comparing stimuli: all points look like a relationship, the honest test across the people leaves it open', () => {
    const steps = templateSteps('practice_stimuli', NAMES)
    expect(steps.map(step => step.type)).toEqual(['source', 'compute', 'filter', 'chart', 'summarize', 'test'])
    expect(steps[5].value).toBe('')
    steps[5].value = 'rho'
    const results = runSteps(practiceTable('stimuli', NAMES), steps)
    expect(results[1].warnings).toBe(undefined)
    expect(results[1].table.columns.at(-1).label).toBe('Alpha minus Ruhe')
    expect(results[2].table.rows.length).toBe(50)
    const all = results[3].chart.fits[0]
    expect(all.n === 50 && near(all.r, 0.3131688) && near(all.p, 0.0267971, 7)).toBe(true)
    expect(results[4].table.rows.map(row => Math.round(row.rho * 100) / 100)).toEqual([0.82, 0.82, 0.87, 0.67, 1, 0.55, 0.16, 0.39, -0.7, -0.8])
    const test = results[5].test
    expect(near(test.mean1, 0.3785796) && near(test.t, 1.8582359) && near(test.p, 0.096083, 6)).toBe(true)
  })

  it('the templates for a real measurement: the same blocks on the EEG of a study', () => {
    const alpha = templateSteps('alpha_eyes', { ...NAMES, eyes: ['Eyes open', 'Eyes closed'], eyesWord: 'Eyes' })
    expect(alpha.map(step => step.type)).toEqual(['source', 'filter', 'summarize', 'chart', 'reshape', 'test'])
    expect([alpha[0].kind, alpha[0].band, alpha[1].value]).toEqual(['eeg', 'alpha', 'Eyes'])
    expect([alpha[5].first, alpha[5].second]).toEqual(['w_breit_eyes_open', 'w_breit_eyes_closed'])
    const rows = practiceTable('rest', { eyes: ['Eyes open', 'Eyes closed'] }).rows
    const measured = { columns: practiceTable('rest').columns, rows: [...rows, { subject: 'P01', label: 'End of the resting measurement', segment: 5, value: 0.2 },
      { subject: 'P01', label: '', segment: 0, value: 0.2 }] }
    const results = runSteps(measured, alpha)
    expect(near(results[5].test.t, -5.5202522)).toBe(true)

    const compare = templateSteps('stimuli_compare', NAMES)
    expect(compare.map(step => step.type)).toEqual(['source', 'reshape', 'join', 'compute', 'filter', 'summarize', 'test'])
    expect([compare[1].kind, compare[1].value]).toEqual(['unpack', ''])
    expect(compare[2].on).toEqual([{ left: 'session_id', right: 'session_id' }, { left: 'u_werte_stimulus', right: 'label' }])
    const entries = (alphas) => JSON.stringify([{ stimulus: 'Ruhe', kind: 'rest', position: 0, rating: null, rank: null },
      ...alphas.map((unused, i) => ({ stimulus: `Lied ${i}`, kind: 'audio', position: i + 1, rating: [2, 5, 6, 9][i], rank: 4 - i }))])
    const answers = { columns: [text('subject'), number('session_id'), text('a7', 'Reize: Einzelwerte')],
      rows: [{ subject: 'P1', session_id: 1, a7: entries([1, 2, 3, 4]) }, { subject: 'P2', session_id: 2, a7: entries([1, 2, 3, 4]) }] }
    const eeg = { columns: [number('session_id'), text('label'), number('value')], rows: [1, 2].flatMap(session => [
      { session_id: session, label: 'Ruhe', value: 0.2 }, { session_id: session, label: 'Pause', value: 0.3 }, { session_id: session, label: 'Pause', value: 0.3 },
      ...[0, 1, 2, 3].map(i => ({ session_id: session, label: `Lied ${i}`, value: 0.2 + (session === 1 ? i : -i) * 0.01 }))]) }
    compare[1].value = 'a7'
    const joined = runSteps(answers, compare, { join: (join, table) => joinTables(table, eeg, join) })
    expect(joined[2].warnings).toEqual([{ code: 'join_matched', params: { matched: 10, total: 10 } }])
    expect(joined[5].table.rows.map(row => [row.subject, row.n, row.rho])).toEqual([['P1', 4, 1], ['P2', 4, -1]])
    expect(joined[6].test.mean1).toBe(0)
  })

  it('the examples and the templates for a real measurement stand at the end of the list', () => {
    expect(TEMPLATES.filter(template => template.group !== 'demo').map(template => template.id).slice(-4))
      .toEqual(['practice_alpha', 'alpha_eyes', 'practice_stimuli', 'stimuli_compare'])
  })

  it('the words of the practice data are the words the tasks write into their markers', () => {
    const rest = read('src', 'addons', 'tasks', 'rest-eeg.html')
    const block = read('src', 'addons', 'tasks', 'stimulus-block.html')
    for (const language of ['de', 'en']) {
      const data = locale(language)
      for (const key of ['builder.practice.eyes.open', 'builder.practice.eyes.closed']) expect(rest, key).toContain(`'${lookup(data, key)}'`)
      expect(block, language).toContain(`rest: '${lookup(data, 'builder.practice.rest')}'`)
      expect(lookup(data, 'builder.practice.eyes.open').toLowerCase()).toContain(lookup(data, 'builder.practice.eyes.word').toLowerCase())
      const wanted = ['builder.practice.tables.rest', 'builder.practice.tables.stimuli', 'builder.practice.song', 'builder.practice.delta',
        ...['stimulus', 'position', 'rating', 'rank', 'alpha'].map(key => `builder.practice.columns.${key}`),
        ...['practice_alpha', 'alpha_eyes', 'practice_stimuli', 'stimuli_compare'].flatMap(id => [`builder.templates.${id}.title`, `builder.templates.${id}.desc`]),
        'templates.places.appointments.title', 'templates.places.appointments.intro', 'templates.experiment_add', 'templates.experiment_done',
        'templates.experiment_meta', 'templates.experiments_after',
        ...['alpha_eyes', 'stimuli_compare'].flatMap(id => [`templates.experiments.${id}.title`, `templates.experiments.${id}.text`])]
      expect(wanted.filter(key => typeof lookup(data, key) !== 'string' || !lookup(data, key).trim()), language).toEqual([])
    }
    const server = read('..', 'backend', 'eeg_api', 'services', 'templates.py')
    expect([...server.slice(server.indexOf('\nEXPERIMENTS = {')).matchAll(/^ {4}'([a-z_]+)': \{$/gm)].map(match => match[1])).toEqual(['alpha_eyes', 'stimuli_compare'])
  })
})

describe('the card of a tour never leaves the window (iteration 60)', () => {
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
