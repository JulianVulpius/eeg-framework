import { describe, expect, it } from 'vitest'
import {
  applyStep, boxData, boxStats, boxTable, CHART_KINDS, ERROR_BARS, formatCell, histogramData, meansData, meansTable,
  newStep, niceTicks, pearson, quantile, scatterData, scatterTable
} from '@/utils/analysis'

describe('box plot and scale scores', () => {
  it('quartiles like R and JASP (type 7), whiskers after Tukey, outliers apart', () => {
    expect([quantile([1, 2, 3, 4], 0.25), quantile([1, 2, 3, 4], 0.5), quantile([7], 0.75), quantile([], 0.5)]).toEqual([1.75, 2.5, 7, null])
    const stats = boxStats([1, 2, 3, 4, 5, 6, 7, 8, 100, 'x', null])
    expect([stats.n, stats.q1, stats.median, stats.q3, stats.low, stats.high, stats.outliers]).toEqual([9, 3, 5, 7, 1, 8, [100]])
    expect(boxStats(['x', ''])).toBe(null)
  })

  it('the chart block gives the boxes per category and series, and their numbers as a table', () => {
    expect(CHART_KINDS).toContain('box')
    const table = { columns: [{ key: 'g', label: 'Gruppe', type: 'text' }, { key: 's', label: 'Termin', type: 'text' }, { key: 'v', label: 'Wert', type: 'number' }],
      rows: [{ g: 'A', s: 'T1', v: 1 }, { g: 'A', s: 'T1', v: 3 }, { g: 'A', s: 'T2', v: 5 }, { g: 'B', s: 'T1', v: 10 }, { g: 'B', s: 'T1', v: null }] }
    const result = applyStep(table, { ...newStep('chart'), kind: 'box', x: 'g', y: 'v', series: 's' })
    expect(result.table).toBe(table)
    expect(result.chart.kind).toBe('box')
    expect(result.chart.boxes.map(b => [b.x, b.series, b.n, b.median])).toEqual([['A', 'T1', 2, 2], ['A', 'T2', 1, 5], ['B', 'T1', 1, 10]])
    const numbers = boxTable(result.chart, { x: 'Gruppe', series: 'Termin' })
    expect(numbers.columns.map(c => c.key)).toEqual(['x', 'series', 'n', 'min', 'q1', 'median', 'q3', 'max', 'outliers'])
    expect(numbers.columns[0].label).toBe('Gruppe')
    expect(boxTable(boxData(table, { x: 'g', y: 'v', series: '' })).columns.map(c => c.key)).not.toContain('series')
    expect(applyStep(table, { ...newStep('chart'), kind: 'box', x: 'g', y: 'g' }).error.code).toBe('not_a_number')
    expect(boxData(table, { x: 'g', y: 'none', series: '' }).boxes).toEqual([])
  })

  it('the axis gets round steps', () => {
    expect(niceTicks(0.3, 9.7)).toEqual([0, 2, 4, 6, 8, 10])
    expect(niceTicks(60, 80)).toEqual([60, 65, 70, 75, 80])
    expect(niceTicks(5, 5)).toEqual([4, 4.5, 5, 5.5, 6])
    expect(niceTicks(NaN, 1)).toEqual([0, 1])
  })

  it('a mean may be allowed with missing answers - only when asked for, a sum never', () => {
    const table = { columns: ['a', 'b', 'c'].map(key => ({ key, label: key, type: 'number' })), rows: [{ a: 1, b: 2, c: 3 }, { a: 1, b: null, c: 3 }, { a: null, b: null, c: 3 }] }
    const mean = (min_valid, kind = 'mean') => {
      const result = applyStep(table, { ...newStep('compute'), id: 'k', kind, columns: ['a', 'b', 'c'], min_valid })
      return result.error ? result.error.code : result.table.rows.map(row => row.calc_k)
    }
    expect(newStep('compute').min_valid).toBe('')
    expect(mean('')).toEqual([2, null, null])
    expect(mean(2)).toEqual([2, 2, null])
    expect(mean('1')).toEqual([2, 2, 3])
    expect(mean(3)).toEqual([2, null, null])
    expect([mean(0), mean(4), mean(1.5), mean('x')]).toEqual(['min_valid_range', 'min_valid_range', 'min_valid_range', 'min_valid_range'])
    expect(mean(1, 'sum')).toEqual([6, null, null])
  })
})

const near = (value, wanted, digits = 6) => Math.abs(value - wanted) < 0.5 * 10 ** -digits
const WT = [2.620, 2.875, 2.320, 3.215, 3.440, 3.460, 3.570, 3.190, 3.150, 3.440]
const MPG = [21.0, 21.0, 22.8, 21.4, 18.7, 18.1, 14.3, 24.4, 22.8, 19.2]

describe('scatter plot with correlation', () => {
  it('Pearson: weight and consumption of the first ten cars of mtcars', () => {
    const result = pearson(WT, MPG)
    expect(result.n).toBe(10)
    expect(near(result.r, -0.5991894)).toBe(true)
    expect(near(result.p, 0.0671539)).toBe(true)
    expect(near(result.slope, -4.2852244)).toBe(true)
    expect(near(result.intercept, 33.7741818)).toBe(true)
  })

  it('pairs with a gap do not count; too few pairs or no spread give no r', () => {
    expect(pearson([1, 2, '', 4, 5], [2, 4, 6, null, 10]).n).toBe(3)
    expect(pearson([1, 2], [1, 2]).r).toBe(null)
    expect(pearson([1, 1, 1], [1, 2, 3]).r).toBe(null)
    expect(pearson([1, 2, 3], [2, 4, 6]).r).toBe(1)
    expect(pearson([1, 2, 3], [2, 4, 6]).p).toBe(0)
  })

  it('the block: points per series, a fit for each and one for all; x must be a number', () => {
    const table = { columns: [{ key: 'wt', label: 'Gewicht', type: 'number' }, { key: 'mpg', label: 'Verbrauch', type: 'number' }, { key: 'am', label: 'Getriebe', type: 'text' }],
      rows: WT.map((wt, i) => ({ wt, mpg: MPG[i], am: i < 3 ? 'Hand' : 'Automatik' })) }
    expect(CHART_KINDS).toContain('scatter')
    const all = applyStep(table, { type: 'chart', kind: 'scatter', x: 'wt', y: 'mpg', series: '' })
    expect(all.table).toBe(table)
    expect(all.chart.kind).toBe('scatter')
    expect(all.chart.datasets.length).toBe(1)
    expect(all.chart.datasets[0].data.length).toBe(10)
    expect(near(all.chart.fits[0].r, -0.5991894)).toBe(true)
    expect(all.chart.fits[0].from).toBe(2.32)
    expect(all.chart.fits[0].to).toBe(3.57)
    expect(all.chart.all).toBe(null)

    const split = scatterData(table, { x: 'wt', y: 'mpg', series: 'am' })
    expect(split.datasets.map(set => set.label)).toEqual(['Hand', 'Automatik'])
    expect(split.fits.map(fit => fit.n)).toEqual([3, 7])
    expect(near(split.all.r, -0.5991894)).toBe(true)
    const numbers = scatterTable(split, { series: 'Getriebe', all: 'alle zusammen' })
    expect(numbers.columns.map(column => column.key)).toEqual(['series', 'n', 'r', 'r2', 'p', 'slope', 'intercept', 'rho', 'p_rho', 'tau', 'p_tau'])
    expect(numbers.rows.map(row => row.series)).toEqual(['Hand', 'Automatik', 'alle zusammen'])
    expect(near(numbers.rows[2].r2, 0.5991894 ** 2)).toBe(true)
    expect(scatterTable(all.chart).columns.map(column => column.key)).toEqual(['n', 'r', 'r2', 'p', 'slope', 'intercept', 'rho', 'p_rho', 'tau', 'p_tau'])

    expect(applyStep(table, { type: 'chart', kind: 'scatter', x: 'am', y: 'mpg', series: '' }).error.code).toBe('not_a_number')

    const cars = (names) => ({ columns: [text('subject'), ...table.columns], rows: table.rows.map((row, i) => ({ ...row, subject: names[i % names.length] })) })
    const hintsOf = (rows, series = '') => applyStep(rows, { type: 'chart', kind: 'scatter', x: 'wt', y: 'mpg', series }).warnings
    expect(hintsOf(cars(['P1', 'P2', 'P3']))).toEqual([{ code: 'scatter_repeated', params: {} }])
    expect(hintsOf(cars(table.rows.map((row, i) => `P${i}`)))).toBeUndefined()

    const twice = { columns: [text('subject'), ...table.columns], rows: [0, 1].flatMap(am => table.rows.map((row, i) => ({ ...row, am, subject: `P${i}` }))) }
    expect(hintsOf(twice, 'am')).toEqual([{ code: 'scatter_repeated_all', params: {} }])
  })

  it('a p value is never written as "0.00" nor rounded to the limit 0.05; r and effect sizes get three digits', () => {
    expect(formatCell(0.002833, 'number', { format: 'p' })).toBe('0.003')
    expect(formatCell(0.00002, 'number', { format: 'p' })).toBe('< 0.001')
    expect([0.0494, 0.04951, 0.04996, 0.05, 0.05004, 0.05049, 0.0506].map(p => formatCell(p, 'number', { format: 'p' })))
      .toEqual(['0.049', '0.0495', '0.04996', '0.050', '0.05004', '0.0505', '0.051'])
    expect(formatCell(-0.5991894, 'number', { digits: 3 })).toBe('-0.599')
    expect(formatCell(12.345, 'number')).toBe('12.35')
    expect(formatCell(10, 'number', { digits: 3 })).toBe('10')
    const p = scatterTable(scatterData({ columns: [], rows: [] }, { x: 'a', y: 'b' })).columns.find(column => column.key === 'p')
    expect(p.format).toBe('p')
  })
})

const keys = (table) => table.columns.map(column => column.key)
const text = (key, label = key) => ({ key, label, type: 'text' })
const number = (key, label = key) => ({ key, label, type: 'number' })
const CTRL = [4.17, 5.58, 5.18, 6.11, 4.50, 4.61, 5.17, 4.53, 5.33, 5.14]
const TRT1 = [4.81, 4.17, 4.41, 3.59, 5.87, 3.83, 6.03, 4.89, 4.32, 4.69]
const TRT2 = [6.31, 5.12, 5.54, 5.50, 5.37, 5.29, 4.92, 6.15, 5.80, 5.26]
const plants = () => ({
  columns: [text('subject'), text('group', 'Gruppe'), number('weight', 'Gewicht')],
  rows: [...CTRL.map((weight, i) => ({ subject: `c${i}`, group: 'ctrl', weight })), ...TRT1.map((weight, i) => ({ subject: `a${i}`, group: 'trt1', weight })),
    ...TRT2.map((weight, i) => ({ subject: `b${i}`, group: 'trt2', weight }))]
})

describe('means with error bars and a histogram', () => {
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
