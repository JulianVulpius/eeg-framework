const ROUNDING = 1e-11
const NUMBER = /^[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?$/i

export const isEmpty = (value) => value === null || value === undefined || (typeof value === 'string' && value.trim() === '')

export const keepsZeros = (value) => typeof value === 'string' && /^\s*0\d/.test(value)

export function toNumber (value) {
  if (value === null || value === undefined || typeof value === 'boolean') return null
  if (typeof value === 'number') return Number.isFinite(value) ? value : null
  const text = String(value).trim().replace(',', '.')
  if (!NUMBER.test(text)) return null
  const number = Number(text)
  return Number.isFinite(number) ? number : null
}

export const numbersOf = (values) => values.map(toNumber).filter(number => number !== null)

export const sumOf = (numbers) => numbers.reduce((sum, number) => sum + number, 0)

export const meanOf = (numbers) => sumOf(numbers) / numbers.length

export function varianceOf (numbers, mean = meanOf(numbers)) {
  return sumOf(numbers.map(number => (number - mean) ** 2)) / (numbers.length - 1)
}

export const isFlat = (spread, numbers) =>
  !(spread > ROUNDING * numbers.reduce((most, number) => Math.max(most, Math.abs(number)), 0))

const ascending = (values) => numbersOf(values).sort((a, b) => a - b)

export function describe (values) {
  const numbers = ascending(values)
  const n = numbers.length
  if (!n) return { n: 0, mean: null, sd: null, se: null, median: null, min: null, max: null }
  const mean = meanOf(numbers)
  const sd = n > 1 ? Math.sqrt(varianceOf(numbers, mean)) : null
  const middle = Math.floor(n / 2)
  const median = n % 2 ? numbers[middle] : (numbers[middle - 1] + numbers[middle]) / 2
  return { n, mean, sd, se: sd === null ? null : sd / Math.sqrt(n), median, min: numbers[0], max: numbers[n - 1] }
}

export function quantile (sorted, share) {
  if (!sorted.length) return null
  const position = (sorted.length - 1) * share
  const low = Math.floor(position)
  const high = Math.ceil(position)
  return sorted[low] + (sorted[high] - sorted[low]) * (position - low)
}

export function tukeyFences (values) {
  const numbers = ascending(values)
  if (numbers.length < 4) return { low: null, high: null }
  const q1 = quantile(numbers, 0.25)
  const q3 = quantile(numbers, 0.75)
  return { low: q1 - 1.5 * (q3 - q1), high: q3 + 1.5 * (q3 - q1) }
}

export function boxStats (values) {
  const numbers = ascending(values)
  if (!numbers.length) return null
  const [q1, median, q3] = [0.25, 0.5, 0.75].map(share => quantile(numbers, share))
  const reach = 1.5 * (q3 - q1)
  const inside = numbers.filter(number => number >= q1 - reach && number <= q3 + reach)
  const low = inside[0]
  const high = inside.at(-1)
  return {
    n: numbers.length, min: numbers[0], q1, median, q3, max: numbers.at(-1), low, high,
    outliers: numbers.filter(number => number < low || number > high), mean: meanOf(numbers)
  }
}

export function ranksOf (numbers) {
  const order = numbers.map((value, index) => ({ value, index })).sort((a, b) => a.value - b.value)
  const ranks = new Array(numbers.length)
  let first = 0
  while (first < order.length) {
    let last = first
    while (last + 1 < order.length && order[last + 1].value === order[first].value) last++
    for (let place = first; place <= last; place++) ranks[order[place].index] = (first + last) / 2 + 1
    first = last + 1
  }
  return ranks
}

export function tieSizes (numbers) {
  const counts = new Map()
  for (const number of numbers) counts.set(number, (counts.get(number) || 0) + 1)
  return [...counts.values()].filter(size => size > 1)
}

export function pairsOf (firsts, seconds) {
  const x = []
  const y = []
  for (let i = 0; i < Math.min(firsts.length, seconds.length); i++) {
    const a = toNumber(firsts[i])
    const b = toNumber(seconds[i])
    if (a !== null && b !== null) {
      x.push(a)
      y.push(b)
    }
  }
  return { x, y }
}

export function compare (a, b) {
  const x = toNumber(a)
  const y = toNumber(b)
  if (x !== null && y !== null) return x - y
  return String(a ?? '').localeCompare(String(b ?? ''), undefined, { numeric: true, sensitivity: 'base' })
}

export function niceTicks (low, high, count = 5) {
  if (!Number.isFinite(low) || !Number.isFinite(high)) return [0, 1]
  if (low === high) return niceTicks(low - 1, high + 1, count)
  const rough = (high - low) / Math.max(1, count)
  const power = 10 ** Math.floor(Math.log10(rough))
  const step = [1, 2, 5, 10].map(factor => factor * power).find(size => size >= rough)
  const first = Math.floor(low / step) * step
  const ticks = []
  for (let value = first; value < high + step * 0.999; value += step) ticks.push(Math.round(value / step) * step)
  return ticks.map(value => Number(value.toPrecision(12)))
}
