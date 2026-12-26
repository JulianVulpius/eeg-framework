import { COMPUTE_KINDS, GROUPED } from './blocks'
import { describe, isEmpty, isFlat, keepsZeros, meanOf, numbersOf, ranksOf, sumOf, toNumber, tukeyFences } from './numbers'
import { chosenKeys, columnOf, fail, groupsOf, needColumn, needColumns, withWarnings } from './table'

const OF_ALL_COLUMNS = ['mean', 'sum']
const OF_TWO_COLUMNS = ['difference', 'ratio']
const CALCULATIONS = { mean, sum, difference, ratio, reverse, zscore, rank, baseline, outlier, bins, recode }

export const computeKey = (step) => `calc_${step.id}`

export function runCompute (table, step) {
  if (!COMPUTE_KINDS.includes(step.kind)) return fail('choose_option')
  const chosen = chosenKeys(step.columns)
  const needed = OF_TWO_COLUMNS.includes(step.kind) ? 2 : 1
  if (chosen.length < needed) return fail(needed === 2 ? 'choose_two_columns' : 'choose_column')
  const keys = OF_ALL_COLUMNS.includes(step.kind) ? chosen : chosen.slice(0, needed)
  const by = GROUPED.includes(step.kind) ? chosenKeys(step.by) : []
  const problem = needColumns(table, keys, { number: step.kind !== 'recode' }) || needColumns(table, by)
  if (problem) return problem

  const result = CALCULATIONS[step.kind]({ table, step, keys, by, numbers: table.rows.map(row => toNumber(row[keys[0]])) })
  if (result.error) return result
  const key = computeKey(step)
  const label = computeLabel(step, keys.map(name => columnOf(table, name).label))
  const columns = [...table.columns.filter(column => column.key !== key), { key, label, type: result.type || 'number' }]
  const rows = table.rows.map((row, index) => ({ ...row, [key]: result.cells[index] }))
  return withWarnings({ table: { columns, rows } }, result.warnings || [])
}

function computeLabel (step, labels) {
  const name = String(step.name || '').trim()
  if (name) return name
  const [a = '?', b = '?'] = labels
  return {
    mean: `Ø (${labels.join(', ')})`, sum: `Σ (${labels.join(', ')})`, difference: `${a} − ${b}`, ratio: `${a} / ${b}`,
    reverse: `${a} (r)`, zscore: `z (${a})`, rank: `# (${a})`, baseline: `${step.mode === 'percent' ? 'Δ%' : 'Δ'} (${a})`,
    bins: `[${a}]`, recode: `${a} *`, outlier: `! (${a})`
  }[step.kind] || a
}

function mean ({ table, step, keys }) {
  const needed = isEmpty(step.min_valid) ? keys.length : toNumber(step.min_valid)
  if (!Number.isInteger(needed) || needed < 1 || needed > keys.length) return fail('min_valid_range', { max: keys.length })
  return { cells: ofFilledRows(table, keys, needed, meanOf) }
}

function sum ({ table, keys }) {
  return { cells: ofFilledRows(table, keys, keys.length, sumOf) }
}

function ofFilledRows (table, keys, needed, calculate) {
  return table.rows.map(row => {
    const filled = numbersOf(keys.map(key => row[key]))
    return filled.length < needed ? null : calculate(filled)
  })
}

function difference ({ table, keys }) {
  return { cells: ofFilledRows(table, keys, 2, ([a, b]) => a - b) }
}

function ratio ({ table, keys }) {
  return { cells: ofFilledRows(table, keys, 2, ([a, b]) => (b === 0 ? null : a / b)) }
}

function reverse ({ step, numbers }) {
  const low = toNumber(step.low)
  const high = toNumber(step.high)
  if (low === null || high === null || low >= high) return fail('scale_range')
  return { cells: numbers.map(number => (number === null ? null : low + high - number)) }
}

function perGroup ({ table, by, numbers }, calculate) {
  const cells = new Array(numbers.length).fill(null)
  for (const indexes of groupsOf(table.rows, by).values()) {
    const results = calculate(indexes.map(index => numbers[index]), indexes)
    results?.forEach((result, position) => { cells[indexes[position]] = result })
  }
  return cells
}

const eachNumber = (numbers, calculate) => numbers.map(number => (number === null ? null : calculate(number)))

function zscore (task) {
  let flat = 0
  const cells = perGroup(task, numbers => {
    const { mean: middle, sd } = describe(numbers)
    if (!isFlat(sd, numbersOf(numbers))) return eachNumber(numbers, number => (number - middle) / sd)
    flat += 1
    return null
  })
  if (flat && !task.by.length) return fail('no_spread')
  return { cells, warnings: flat ? [{ code: 'groups_without_spread', params: { n: flat } }] : [] }
}

function rank (task) {
  const sign = task.step.direction === 'asc' ? 1 : -1
  return {
    cells: perGroup(task, numbers => {
      const ranks = ranksOf(numbersOf(numbers).map(number => sign * number))
      return eachNumber(numbers, () => ranks.shift())
    })
  }
}

function baseline (task) {
  const { table, step } = task
  const problem = needColumn(table, step.condition)
  if (problem) return problem
  if (isEmpty(step.reference)) return fail('enter_value')
  const plain = (value) => String(value).trim().toLowerCase()
  const isReference = (row) => !isEmpty(row[step.condition]) && plain(row[step.condition]) === plain(step.reference)
  let found = 0
  let missing = 0
  const cells = perGroup(task, (numbers, indexes) => {
    const references = numbersOf(numbers.filter((number, position) => isReference(table.rows[indexes[position]])))
    if (!references.length) {
      missing += 1
      return null
    }
    found += 1
    const reference = meanOf(references)
    if (step.mode !== 'percent') return eachNumber(numbers, number => number - reference)
    return eachNumber(numbers, number => (reference === 0 ? null : (number - reference) / Math.abs(reference) * 100))
  })
  if (!found) return fail('baseline_missing', { value: String(step.reference).trim() })
  return { cells, warnings: missing ? [{ code: 'baseline_some', params: { n: missing } }] : [] }
}

function outlier (task) {
  return {
    cells: perGroup(task, numbers => {
      const { low, high } = tukeyFences(numbers)
      return eachNumber(numbers, number => Number(low !== null && (number < low || number > high)))
    })
  }
}

function bins ({ step, numbers }) {
  const cuts = [...new Set(numbersOf(String(step.cuts ?? '').split(/[;\s]+/)))].sort((a, b) => a - b)
  if (!cuts.length) return fail('bins_cuts')
  const names = [`< ${cuts[0]}`, ...cuts.map((cut, index) => (index + 1 < cuts.length ? `≥ ${cut}, < ${cuts[index + 1]}` : `≥ ${cut}`))]
  return { type: 'text', cells: eachNumber(numbers, number => names[cuts.filter(cut => number >= cut).length]) }
}

function recode ({ table, step, keys }) {
  const pairs = String(step.map ?? '').split(/[;\n]+/).map(part => part.split('='))
    .filter(([from, ...to]) => from.trim() && to.length)
    .map(([from, ...to]) => [from.trim().toLowerCase(), to.join('=').trim()])
  if (!pairs.length) return fail('recode_map')
  const targets = new Map(pairs)
  const cells = table.rows.map(row => {
    const cell = row[keys[0]]
    if (isEmpty(cell)) return null
    const target = targets.get(String(cell).trim().toLowerCase()) ?? cell
    return target === '' ? null : target
  })
  const isNumeric = cells.every(cell => cell === null || (toNumber(cell) !== null && !keepsZeros(cell)))
  return {
    type: isNumeric ? 'number' : 'text',
    cells: cells.map(cell => (cell === null ? null : (isNumeric ? toNumber : String)(cell)))
  }
}
