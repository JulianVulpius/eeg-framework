import { normalTwoSided, tTwoSided } from './distributions'
import { isFlat, meanOf, pairsOf, ranksOf, sumOf, tieSizes } from './numbers'

export const MAX_KENDALL = 2000
const MAX_EXACT = 50

export function pearson (firsts, seconds) {
  const { x, y } = pairsOf(firsts, seconds)
  const n = x.length
  const none = { n, r: null, p: null, slope: null, intercept: null }
  if (n < 3) return none
  const meanX = meanOf(x)
  const meanY = meanOf(y)
  const spreadX = sumOf(x.map(value => (value - meanX) ** 2))
  const spreadY = sumOf(y.map(value => (value - meanY) ** 2))
  const together = sumOf(x.map((value, i) => (value - meanX) * (y[i] - meanY)))
  if (isFlat(Math.sqrt(spreadX / n), x) || isFlat(Math.sqrt(spreadY / n), y)) return none
  const r = Math.max(-1, Math.min(1, together / Math.sqrt(spreadX * spreadY)))
  const p = Math.abs(r) === 1 ? 0 : tTwoSided(r * Math.sqrt((n - 2) / (1 - r * r)), n - 2)
  const slope = together / spreadX
  return { n, r, p, slope, intercept: meanY - slope * meanX }
}

export function spearman (firsts, seconds) {
  const { x, y } = pairsOf(firsts, seconds)
  if (x.length < 3) return { n: x.length, rho: null, p: null }
  const { r, p } = pearson(ranksOf(x), ranksOf(y))
  return { n: x.length, rho: r, p }
}

export function kendall (firsts, seconds) {
  const { x, y } = pairsOf(firsts, seconds)
  const n = x.length
  const none = { n, tau: null, p: null, exact: false }
  if (n < 3) return none
  const { concordant, discordant } = countOrders(x, y)
  const tiesX = tieSums(x)
  const tiesY = tieSums(y)
  const total = n * (n - 1) / 2
  if (tiesX.pairs === total || tiesY.pairs === total) return none
  const tau = (concordant - discordant) / Math.sqrt((total - tiesX.pairs) * (total - tiesY.pairs))
  if (!tiesX.pairs && !tiesY.pairs && n < MAX_EXACT) {
    return { n, tau, p: exactKendall(n, Math.min(discordant, total - discordant)), exact: true }
  }
  const m = n * (n - 1)
  const variance = (m * (2 * n + 5) - tiesX.b - tiesY.b) / 18 + (2 * tiesX.pairs * tiesY.pairs) / m +
    (tiesX.a * tiesY.a) / (9 * m * (n - 2))
  return { n, tau, p: normalTwoSided((concordant - discordant) / Math.sqrt(variance)), exact: false }
}

function countOrders (x, y) {
  let concordant = 0
  let discordant = 0
  for (let i = 0; i < x.length; i++) {
    for (let j = i + 1; j < x.length; j++) {
      const order = Math.sign(x[i] - x[j]) * Math.sign(y[i] - y[j])
      if (order > 0) concordant += 1
      else if (order < 0) discordant += 1
    }
  }
  return { concordant, discordant }
}

function tieSums (numbers) {
  const sizes = tieSizes(numbers)
  return {
    pairs: sumOf(sizes.map(size => size * (size - 1) / 2)),
    a: sumOf(sizes.map(size => size * (size - 1) * (size - 2))),
    b: sumOf(sizes.map(size => size * (size - 1) * (2 * size + 5)))
  }
}

function exactKendall (n, inversions) {
  let probabilities = [1]
  for (let size = 2; size <= n; size++) {
    const next = new Array(probabilities.length + size - 1).fill(0)
    probabilities.forEach((probability, start) => {
      for (let shift = 0; shift < size; shift++) next[start + shift] += probability / size
    })
    probabilities = next
  }
  return Math.min(1, 2 * sumOf(probabilities.slice(0, inversions + 1)))
}
