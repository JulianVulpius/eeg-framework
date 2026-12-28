import { MAX_KENDALL, kendall, pearson, spearman } from './correlation'
import { tCritical } from './distributions'
import { boxStats, describe, isEmpty, meanOf, niceTicks, numbersOf, toNumber } from './numbers'
import { shownNumber } from '@/utils/numberText'
import { hasRepeatedPerson, needColumn, needColumns, peopleIn, plainStatColumn, statColumn, withWarnings } from './table'

const MIN_BINS = 2
const MAX_BINS = 50
const DATA = { scatter: scatterData, box: boxData, means: meansData, hist: histogramData }

export function runChart (table, step) {
  const problem = missingColumn(table, step)
  if (problem) return problem
  const result = { table, chart: (DATA[step.kind] || chartData)(table, step) }
  return withWarnings(result, step.kind === 'scatter' ? repeatedPeople(table, step) : [])
}

function repeatedPeople (table, step) {
  const rows = table.rows.filter(row => pointOf(row, step))
  if (!hasRepeatedPerson(peopleIn(table, rows))) return []
  const colours = [...new Set(rows.map(row => seriesOf(row, step)))]
  const isWithinOne = colours.some(colour => hasRepeatedPerson(peopleIn(table, rows.filter(row => seriesOf(row, step) === colour))))
  return [{ code: isWithinOne ? 'scatter_repeated' : 'scatter_repeated_all', params: {} }]
}

function missingColumn (table, step) {
  const missingY = needColumn(table, step.y, { number: true })
  if (step.kind === 'hist') return missingY
  const missingX = needColumn(table, step.x, { number: step.kind === 'scatter' })
  return missingX || missingY || needColumns(table, step.series ? [step.series] : [])
}

const nameOf = (value) => (isEmpty(value) ? '-' : String(value))
const seriesOf = (row, step) => (step.series ? nameOf(row[step.series]) : '')

function placesOf (table, step) {
  const values = new Map()
  const labels = new Set()
  const series = new Set()
  for (const row of table.rows) {
    const y = toNumber(row[step.y])
    if (y === null) continue
    const x = nameOf(row[step.x])
    const name = seriesOf(row, step)
    const place = JSON.stringify([x, name])
    labels.add(x)
    series.add(name)
    if (!values.has(place)) values.set(place, [])
    values.get(place).push(y)
  }
  return { labels: [...labels], series: [...series], valuesAt: (x, name) => values.get(JSON.stringify([x, name])) }
}

function boxesOf ({ labels, series, valuesAt }, statsOf) {
  const boxesAt = (x) => series.filter(name => valuesAt(x, name)).map(name => ({ x, series: name, ...statsOf(valuesAt(x, name)) }))
  return labels.flatMap(boxesAt)
}

export function chartData (table, step) {
  const { labels, series, valuesAt } = placesOf(table, step)
  const datasets = series.map(name => ({
    label: name, data: labels.map(x => (valuesAt(x, name) ? meanOf(valuesAt(x, name)) : null))
  }))
  return { labels, datasets }
}

export function boxData (table, step) {
  const places = placesOf(table, step)
  return { kind: 'box', labels: places.labels, series: places.series, boxes: boxesOf(places, boxStats) }
}

export function meansData (table, step) {
  const places = placesOf(table, step)
  const error = step.error === 'ci' ? 'ci' : 'se'
  const boxes = boxesOf(places, values => {
    const { n, mean, sd, se } = describe(values)
    const reach = (se ?? 0) * (error === 'ci' && n > 1 ? tCritical(n - 1) : 1)
    return { n, mean, sd, se, low: mean - reach, high: mean + reach }
  })
  return { kind: 'means', error, labels: places.labels, series: places.series, boxes }
}

export function histogramData (table, step) {
  const numbers = numbersOf(table.rows.map(row => row[step.y]))
  if (!numbers.length) return { kind: 'hist', labels: [], datasets: [], edges: [], n: 0 }
  const low = Math.min(...numbers)
  const high = Math.max(...numbers)
  const edges = low === high ? [low, low + 1] : niceTicks(low, high, binsFor(step, numbers.length))
  const counts = new Array(edges.length - 1).fill(0)
  for (const number of numbers) counts[Math.max(0, edges.slice(1, -1).filter(edge => number >= edge).length)] += 1
  const tidy = (value) => shownNumber(Number(value.toPrecision(6)))
  const labels = counts.map((count, index) => `${tidy(edges[index])} … ${tidy(edges[index + 1])}`)
  return { kind: 'hist', labels, datasets: [{ label: '', data: counts }], edges, n: numbers.length }
}

function binsFor (step, count) {
  const wanted = toNumber(step.bins)
  if (Number.isInteger(wanted) && wanted >= MIN_BINS && wanted <= MAX_BINS) return wanted
  return Math.min(30, Math.max(5, Math.ceil(Math.log2(count)) + 1))
}

function pointOf (row, step) {
  const x = toNumber(row[step.x])
  const y = toNumber(row[step.y])
  return x === null || y === null ? null : { x, y }
}

export function scatterData (table, step) {
  const groups = new Map()
  for (const row of table.rows) {
    const point = pointOf(row, step)
    if (!point) continue
    const name = seriesOf(row, step)
    if (!groups.has(name)) groups.set(name, [])
    groups.get(name).push(point)
  }
  const datasets = [...groups].map(([label, data]) => ({ label, data }))
  return {
    kind: 'scatter', datasets, fits: datasets.map(({ label, data }) => ({ series: label, ...fitOf(data) })),
    all: datasets.length > 1 ? fitOf(datasets.flatMap(set => set.data)) : null
  }
}

function fitOf (points) {
  const xs = points.map(point => point.x)
  const ys = points.map(point => point.y)
  const ranks = spearman(xs, ys)
  const pairs = xs.length <= MAX_KENDALL ? kendall(xs, ys) : { tau: null, p: null }
  return {
    ...pearson(xs, ys), rho: ranks.rho, p_rho: ranks.p, tau: pairs.tau, p_tau: pairs.p,
    from: xs.length ? Math.min(...xs) : null, to: xs.length ? Math.max(...xs) : null
  }
}

const textColumn = (key, names) => ({ key, label: names[key] || key, type: 'text' })

const pick = (object, keys) => Object.fromEntries(keys.map(key => [key, object[key] ?? null]))

export function scatterTable (chart, names = {}) {
  const stats = ['n', 'r', 'r2', 'p', 'slope', 'intercept', 'rho', 'p_rho', 'tau', 'p_tau']
  const rowOf = (fit, series) => ({ series, ...pick({ ...fit, r2: fit.r === null ? null : fit.r * fit.r }, stats) })
  const rows = chart.fits.map(fit => rowOf(fit, fit.series))
  if (chart.all) rows.push(rowOf(chart.all, names.all || 'all'))
  return { columns: [...(chart.datasets.length > 1 ? [textColumn('series', names)] : []), ...stats.map(statColumn)], rows }
}

export function meansTable (chart, names = {}) {
  const stats = ['n', 'mean', 'sd', 'se', 'bar_low', 'bar_high']
  const rows = chart.boxes.map(box => ({ x: box.x, series: box.series, ...pick({ ...box, bar_low: box.low, bar_high: box.high }, stats) }))
  return { columns: [...placeColumns(chart, names), ...stats.map(statColumn)], rows }
}

export function boxTable (chart, names = {}) {
  const stats = ['n', 'min', 'q1', 'median', 'q3', 'max']
  const rows = chart.boxes.map(box => ({ x: box.x, series: box.series, ...pick(box, stats), outliers: box.outliers.length }))
  return { columns: [...placeColumns(chart, names), ...[...stats, 'outliers'].map(plainStatColumn)], rows }
}

function placeColumns (chart, names) {
  return [textColumn('x', names), ...(chart.series.some(name => name !== '') ? [textColumn('series', names)] : [])]
}
