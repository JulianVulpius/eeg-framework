const TINY = 1e-300
const LANCZOS = [
  0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905,
  -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7
]

function logGamma (x) {
  if (x < 0.5) return Math.log(Math.PI / Math.sin(Math.PI * x)) - logGamma(1 - x)
  const shifted = x - 1
  const sum = LANCZOS.slice(1).reduce((total, factor, i) => total + factor / (shifted + i + 1), LANCZOS[0])
  const t = shifted + 7.5
  return 0.5 * Math.log(2 * Math.PI) + (shifted + 0.5) * Math.log(t) - t + Math.log(sum)
}

function betaFraction (x, a, b) {
  const inverse = (value) => (Math.abs(value) < TINY ? 1 / TINY : 1 / value)
  const awayFromZero = (value) => (Math.abs(value) < TINY ? TINY : value)
  let c = 1
  let d = inverse(1 - (a + b) * x / (a + 1))
  let result = d
  for (let m = 1; m <= 300; m++) {
    const even = m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m))
    d = inverse(1 + even * d)
    c = awayFromZero(1 + even / c)
    result *= d * c
    const odd = -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))
    d = inverse(1 + odd * d)
    c = awayFromZero(1 + odd / c)
    result *= d * c
    if (Math.abs(d * c - 1) < 1e-14) break
  }
  return result
}

function incompleteBeta (x, a, b) {
  if (x <= 0) return 0
  if (x >= 1) return 1
  const front = Math.exp(logGamma(a + b) - logGamma(a) - logGamma(b) + a * Math.log(x) + b * Math.log(1 - x))
  if (x < (a + 1) / (a + b + 2)) return front * betaFraction(x, a, b) / a
  return 1 - front * betaFraction(1 - x, b, a) / b
}

function gammaSeries (a, x) {
  let term = 1 / a
  let sum = term
  for (let n = 1; n < 1000; n++) {
    term *= x / (a + n)
    sum += term
    if (Math.abs(term) < Math.abs(sum) * 1e-16) break
  }
  return sum
}

function gammaFraction (a, x) {
  const awayFromZero = (value) => (Math.abs(value) < TINY ? TINY : value)
  let b = x + 1 - a
  let c = 1 / TINY
  let d = 1 / b
  let result = d
  for (let i = 1; i < 1000; i++) {
    const factor = -i * (i - a)
    b += 2
    d = 1 / awayFromZero(factor * d + b)
    c = awayFromZero(b + factor / c)
    result *= d * c
    if (Math.abs(d * c - 1) < 1e-16) break
  }
  return result
}

function upperGamma (a, x) {
  if (!(x > 0)) return 1
  const front = Math.exp(-x + a * Math.log(x) - logGamma(a))
  return x < a + 1 ? Math.max(0, 1 - gammaSeries(a, x) * front) : front * gammaFraction(a, x)
}

export function tTwoSided (t, df) {
  if (!Number.isFinite(t) || !(df > 0)) return null
  return incompleteBeta(df / (df + t * t), df / 2, 0.5)
}

export function tCritical (df, tail = 0.05) {
  if (!(df > 0)) return null
  let low = 0
  let high = 1000
  for (let i = 0; i < 200; i++) {
    const middle = (low + high) / 2
    if (tTwoSided(middle, df) > tail) low = middle
    else high = middle
  }
  return (low + high) / 2
}

export const chi2Upper = (x, df) => (df > 0 && x >= 0 ? upperGamma(df / 2, x / 2) : null)

export const normalTwoSided = (z) => (Number.isFinite(z) ? upperGamma(0.5, z * z / 2) : null)

export function fUpper (f, df1, df2) {
  return f >= 0 && df1 > 0 && df2 > 0 ? incompleteBeta(df2 / (df2 + df1 * f), df2 / 2, df1 / 2) : null
}
