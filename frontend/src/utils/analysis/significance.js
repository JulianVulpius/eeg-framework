import { pearson } from './correlation'
import { chi2Upper, fUpper, normalTwoSided, tCritical, tTwoSided } from './distributions'
import { describe, isEmpty, isFlat, meanOf, numbersOf, pairsOf, ranksOf, sumOf, tieSizes, toNumber, varianceOf } from './numbers'
import { fail } from './table'

const MAX_EXACT = 50

export function welchTest (firsts, seconds) {
  const x = numbersOf(firsts)
  const y = numbersOf(seconds)
  if (x.length < 2 || y.length < 2) return fail('test_too_few', { n: Math.min(x.length, y.length) })
  const varianceX = varianceOf(x)
  const varianceY = varianceOf(y)
  const partX = varianceX / x.length
  const partY = varianceY / y.length
  if (isFlat(Math.sqrt(partX + partY), [...x, ...y])) return fail('test_no_spread')
  const mean1 = meanOf(x)
  const mean2 = meanOf(y)
  const df = (partX + partY) ** 2 / (partX ** 2 / (x.length - 1) + partY ** 2 / (y.length - 1))
  const pooled = Math.sqrt(((x.length - 1) * varianceX + (y.length - 1) * varianceY) / (x.length + y.length - 2))
  return {
    test: {
      kind: 'welch', n1: x.length, mean1, sd1: Math.sqrt(varianceX), n2: y.length, mean2, sd2: Math.sqrt(varianceY),
      ...tResult(mean1 - mean2, Math.sqrt(partX + partY), df), d: (mean1 - mean2) / pooled
    }
  }
}

export function pairedTest (firsts, seconds) {
  const { x, y } = pairsOf(firsts, seconds)
  const n = x.length
  if (n < 2) return fail('test_too_few', { n })
  const differences = x.map((value, i) => value - y[i])
  const sd = Math.sqrt(varianceOf(differences))
  if (isFlat(sd, [...x, ...y])) return fail('test_no_spread')
  const difference = meanOf(differences)
  return {
    test: {
      kind: 'paired', n1: n, mean1: meanOf(x), sd1: Math.sqrt(varianceOf(x)), n2: n, mean2: meanOf(y), sd2: Math.sqrt(varianceOf(y)),
      ...tResult(difference, sd / Math.sqrt(n), n - 1), d: difference / sd
    }
  }
}

export function oneSampleTest (values, mu = 0) {
  const x = numbersOf(values)
  const n = x.length
  if (n < 2) return fail('test_too_few', { n })
  const mean = meanOf(x)
  const sd = Math.sqrt(varianceOf(x))
  if (isFlat(sd, x)) return fail('test_no_spread')
  return {
    test: {
      kind: 'onesample', n1: n, mean1: mean, sd1: sd, mu, ...tResult(mean - mu, sd / Math.sqrt(n), n - 1), d: (mean - mu) / sd
    }
  }
}

function tResult (difference, standardError, df) {
  const t = difference / standardError
  const reach = tCritical(df) * standardError
  return { difference, low: difference - reach, high: difference + reach, t, df, p: tTwoSided(t, df) }
}

export function mannWhitney (firsts, seconds) {
  const x = numbersOf(firsts)
  const y = numbersOf(seconds)
  const n1 = x.length
  const n2 = y.length
  if (n1 < 2 || n2 < 2) return fail('test_too_few', { n: Math.min(n1, n2) })
  const all = [...x, ...y]
  const ties = tieSizes(all)
  if (ties[0] === all.length) return fail('test_no_spread')
  const u = sumOf(ranksOf(all).slice(0, n1)) - n1 * (n1 + 1) / 2
  const exact = !ties.length && n1 < MAX_EXACT && n2 < MAX_EXACT
  let p
  if (exact) {
    p = twoSidedFromCounts(countsOfU(n1, n2), u)
  } else {
    const total = n1 + n2
    const sigma = Math.sqrt(n1 * n2 / 12 * (total + 1 - tieCorrection(ties) / (total * (total - 1))))
    p = normalWithContinuity(u - n1 * n2 / 2, sigma)
  }
  return { test: { kind: 'mannwhitney', n1, n2, ...sideStats(x, 1), ...sideStats(y, 2), u, p, exact, rb: 2 * u / (n1 * n2) - 1 } }
}

export function wilcoxonTest (firsts, seconds) {
  const { x, y } = pairsOf(firsts, seconds)
  const all = x.map((value, i) => value - y[i])
  const differences = all.filter(difference => difference !== 0)
  const n = differences.length
  if (n < 2) return all.length >= 2 ? fail('test_no_spread') : fail('test_too_few', { n: all.length })
  const sizes = differences.map(Math.abs)
  const ties = tieSizes(sizes)
  const total = n * (n + 1) / 2
  const plus = sumOf(ranksOf(sizes).filter((rank, i) => differences[i] > 0))
  const exact = !ties.length && n === all.length && n < MAX_EXACT
  let p
  if (exact) {
    p = twoSidedFromCounts(countsOfRankSums(n), plus)
  } else {
    const sigma = Math.sqrt(n * (n + 1) * (2 * n + 1) / 24 - tieCorrection(ties) / 48)
    p = normalWithContinuity(plus - total / 2, sigma)
  }
  return {
    test: {
      kind: 'wilcoxon', n1: x.length, n2: y.length, ...sideStats(x, 1), ...sideStats(y, 2), w: plus, used: n, p, exact,
      rb: (2 * plus - total) / total
    }
  }
}

function sideStats (numbers, side) {
  const { mean, sd, median } = describe(numbers)
  return { [`mean${side}`]: mean, [`sd${side}`]: sd, [`median${side}`]: median }
}

const tieCorrection = (sizes) => sumOf(sizes.map(size => size ** 3 - size))

const normalWithContinuity = (distance, sigma) => normalTwoSided(Math.max(0, Math.abs(distance) - 0.5) / sigma)

function countsOfU (m, n) {
  let previous = Array.from({ length: n + 1 }, () => [1])
  for (let i = 1; i <= m; i++) {
    const row = [[1]]
    for (let j = 1; j <= n; j++) {
      const above = previous[j]
      const left = row[j - 1]
      row.push(Array.from({ length: i * j + 1 }, (unused, u) => (above[u - j] || 0) + (left[u] || 0)))
    }
    previous = row
  }
  return previous[n]
}

function countsOfRankSums (n) {
  const counts = new Array(n * (n + 1) / 2 + 1).fill(0)
  counts[0] = 1
  for (let rank = 1; rank <= n; rank++) {
    for (let sum = counts.length - 1; sum >= rank; sum--) counts[sum] += counts[sum - rank]
  }
  return counts
}

function twoSidedFromCounts (counts, at) {
  const lower = sumOf(counts.filter((count, value) => value <= at))
  const upper = sumOf(counts.filter((count, value) => value >= at))
  return Math.min(1, 2 * Math.min(lower, upper) / sumOf(counts))
}

export function anovaTest (groups) {
  const filled = groups.map(group => ({ name: group.name, values: numbersOf(group.values) })).filter(group => group.values.length)
  if (filled.length < 2) return fail('test_choose_groups', { n: filled.length })
  const smallest = Math.min(...filled.map(group => group.values.length))
  if (smallest < 2) return fail('test_too_few', { n: smallest })
  const all = filled.flatMap(group => group.values)
  const grandMean = meanOf(all)
  const sides = filled.map(({ name, values }) => {
    const mean = meanOf(values)
    return { name, n: values.length, mean, sd: Math.sqrt(varianceOf(values, mean)) }
  })
  const between = sumOf(sides.map(side => side.n * (side.mean - grandMean) ** 2))
  const within = sumOf(filled.map(({ values }, i) => sumOf(values.map(value => (value - sides[i].mean) ** 2))))
  const df1 = sides.length - 1
  const df2 = all.length - sides.length
  if (isFlat(Math.sqrt(within / df2), all)) return fail('test_no_spread')
  const f = (between / df1) / (within / df2)
  return {
    test: { kind: 'anova', sides, f, df1, df2, p: fUpper(f, df1, df2), eta2: between / (between + within), n1: smallest, n2: smallest }
  }
}

export function chiSquare (firsts, seconds) {
  const { rows, columns, counts } = crossTable(firsts, seconds)
  if (rows.length < 2 || columns.length < 2) return fail('test_one_category')
  const rowSums = counts.map(sumOf)
  const columnSums = columns.map((unused, index) => sumOf(counts.map(row => row[index])))
  const n = sumOf(rowSums)
  const yates = rows.length === 2 && columns.length === 2
  const cells = counts.flatMap((row, index) => row.map((observed, c) => ({ observed, expected: rowSums[index] * columnSums[c] / n })))
  const plain = sumOf(cells.map(({ observed, expected }) => (observed - expected) ** 2 / expected))
  const corrected = sumOf(cells.map(({ observed, expected }) => Math.max(0, Math.abs(observed - expected) - 0.5) ** 2 / expected))
  const chi2 = yates ? corrected : plain
  const df = (rows.length - 1) * (columns.length - 1)
  return {
    test: {
      kind: 'chi2', chi2, df, p: chi2Upper(chi2, df), v: Math.sqrt(plain / (n * Math.min(rows.length - 1, columns.length - 1))),
      n, yates, min_expected: Math.min(...cells.map(cell => cell.expected)), rows, columns, counts, n1: n, n2: n
    }
  }
}

function crossTable (firsts, seconds) {
  const pairs = []
  for (let i = 0; i < Math.min(firsts.length, seconds.length); i++) {
    if (!isEmpty(firsts[i]) && !isEmpty(seconds[i])) pairs.push([String(firsts[i]), String(seconds[i])])
  }
  const rows = [...new Set(pairs.map(pair => pair[0]))]
  const columns = [...new Set(pairs.map(pair => pair[1]))]
  const counts = rows.map(() => columns.map(() => 0))
  for (const [row, column] of pairs) counts[rows.indexOf(row)][columns.indexOf(column)] += 1
  return { rows, columns, counts }
}

export function cronbach (items) {
  if (items.length < 2) return fail('choose_two_columns')
  const length = Math.min(...items.map(item => item.values.length))
  const people = Array.from({ length }, (unused, i) => items.map(item => toNumber(item.values[i])))
    .filter(answers => answers.every(answer => answer !== null))
  const n = people.length
  if (n < 3) return fail('cronbach_too_few', { n })
  const every = items.map((unused, index) => index)
  const alpha = alphaOf(people, every)
  if (alpha === null) return fail('test_no_spread')
  const sides = items.map((item, index) => {
    const others = every.filter(other => other !== index)
    const rest = people.map(answers => sumOf(others.map(other => answers[other])))
    return {
      name: item.name, r_it: pearson(people.map(answers => answers[index]), rest).r,
      alpha_without: items.length > 2 ? alphaOf(people, others) : null
    }
  })
  return { test: { kind: 'cronbach', alpha, items: items.length, n, sides, n1: n, n2: n } }
}

function alphaOf (people, columns) {
  const totalVariance = varianceOf(people.map(answers => sumOf(columns.map(column => answers[column]))))
  if (isFlat(Math.sqrt(totalVariance), people.flat())) return null
  const itemVariance = sumOf(columns.map(column => varianceOf(people.map(answers => answers[column]))))
  return columns.length / (columns.length - 1) * (1 - itemVariance / totalVariance)
}

const EFFECT_LIMITS = { d: [0.2, 0.5, 0.8], r: [0.1, 0.3, 0.5], eta2: [0.01, 0.06, 0.14] }
const EFFECT_WORDS = ['tiny', 'small', 'medium', 'large']
const ALPHA_WORDS = [[0.9, 'excellent'], [0.8, 'good'], [0.7, 'acceptable'], [0.6, 'questionable']]

export function effectWord (measure, value) {
  const size = Math.abs(Number(value))
  if (!Number.isFinite(size)) return null
  const limits = EFFECT_LIMITS[measure] || EFFECT_LIMITS.d
  return EFFECT_WORDS[limits.filter(limit => size >= limit).length]
}

export const effectSize = (d) => effectWord('d', d)

export function alphaWord (alpha) {
  if (!Number.isFinite(Number(alpha))) return null
  return ALPHA_WORDS.find(([limit]) => alpha >= limit)?.[1] || 'poor'
}
