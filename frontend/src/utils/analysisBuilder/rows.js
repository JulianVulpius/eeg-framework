import { FILTER_OPS, PAIR_STATS, STATS } from './blocks'
import { MAX_KENDALL, kendall, pearson, spearman } from './correlation'
import { compare, describe, isEmpty, toNumber, tukeyFences } from './numbers'
import { cellsOf, chosenKeys, columnOf, fail, groupsOf, needColumn, needColumns, plainStatColumn, statColumn } from './table'

export function runFilter (table, step) {
  const problem = needColumn(table, step.column, { number: step.op === 'inlier' })
  if (problem) return problem
  if (!FILTER_OPS.includes(step.op)) return fail('choose_option')
  if (step.op === 'inlier') return withoutOutliers(table, step.column)
  if (!['empty', 'filled'].includes(step.op) && isEmpty(step.value)) return fail('enter_value')
  const number = columnOf(table, step.column).type === 'number'
  return { table: { ...table, rows: table.rows.filter(row => matches(row[step.column], step.op, step.value, number)) } }
}

function withoutOutliers (table, key) {
  const { low, high } = tukeyFences(table.rows.map(row => row[key]))
  const rows = table.rows.filter(row => {
    const value = toNumber(row[key])
    return value === null || low === null || (value >= low && value <= high)
  })
  return { table: { ...table, rows }, warnings: [{ code: 'outliers_removed', params: { n: table.rows.length - rows.length } }] }
}

function matches (cell, op, wanted, number) {
  if (op === 'empty') return isEmpty(cell)
  if (op === 'filled') return !isEmpty(cell)
  if (isEmpty(cell)) return false
  const text = String(cell).trim().toLowerCase()
  const wantedText = String(wanted ?? '').trim().toLowerCase()
  if (op === 'contains') return String(cell).toLowerCase().includes(wantedText)
  if (number && (toNumber(cell) === null || toNumber(wanted) === null)) return false
  if (!number && op === 'eq') return text === wantedText
  if (!number && op === 'ne') return text !== wantedText
  const order = compare(cell, wanted)
  return { eq: order === 0, ne: order !== 0, gt: order > 0, ge: order >= 0, lt: order < 0, le: order <= 0 }[op] ?? false
}

export function runColumns (table, step) {
  const kept = table.columns.filter(column => (step.keep || []).includes(column.key))
  if (!kept.length) return fail('choose_columns')
  const columns = kept.map(column => {
    const name = String(step.rename?.[column.key] ?? '').trim()
    if (!name) return column
    const { labelKey, ...rest } = column
    return { ...rest, label: name.slice(0, 80) }
  })
  return { table: { columns, rows: table.rows.map(row => cellsOf(row, columns)) } }
}

export function runSort (table, step) {
  const problem = needColumn(table, step.column)
  if (problem) return problem
  const sign = step.direction === 'desc' ? -1 : 1
  const rows = [...table.rows].sort((first, second) => {
    const [a, b] = [first[step.column], second[step.column]]
    if (isEmpty(a) || isEmpty(b)) return Number(isEmpty(a)) - Number(isEmpty(b))
    return sign * compare(a, b)
  })
  return { table: { ...table, rows } }
}

export function runSummarize (table, step) {
  const by = chosenKeys(step.by)
  const paired = Boolean(step.value && step.with)
  if (!step.value && !step.count) return needColumns(table, by) || fail('choose_value')
  const problem = needColumns(table, by) || needColumns(table, [step.value, paired && step.with].filter(Boolean), { number: true })
  if (problem) return problem
  if (paired && step.with === step.value) return fail('choose_two_columns')

  const names = statsOf(step, paired)
  const grouped = by.map(key => columnOf(table, key))
  const rows = [...groupsOf(table.rows, by).values()].map(indexes => {
    const members = indexes.map(index => table.rows[index])
    const values = members.map(row => (step.value ? row[step.value] : 1))
    const summary = paired ? together(values, members.map(row => row[step.with])) : describe(values)
    return { ...cellsOf(members[0], grouped), ...Object.fromEntries(names.map(name => [name, summary[name]])) }
  })
  rows.sort((a, b) => by.map(key => compare(a[key], b[key])).find(order => order) || 0)
  return { table: { columns: [...grouped, ...names.map(paired ? statColumn : plainStatColumn)], rows } }
}

function statsOf (step, paired) {
  if (paired) return PAIR_STATS
  return step.value ? STATS : ['n']
}

function together (values, others) {
  const { n, r } = pearson(values, others)
  return { n, r, rho: spearman(values, others).rho, tau: n <= MAX_KENDALL ? kendall(values, others).tau : null }
}
