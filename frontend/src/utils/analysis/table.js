import { isEmpty } from './numbers'

const THREE_DIGITS = [
  'r', 'r2', 'slope', 'intercept', 't', 'd', 'dz', 'difference', 'ci_low', 'ci_high', 'mean', 'sd', 'se', 'median', 'bar_low',
  'bar_high', 'rho', 'tau', 'mu', 'rb', 'f', 'eta2', 'chi2', 'v', 'alpha', 'r_it', 'alpha_without'
]
const NUMBER_LOOK = {
  ...Object.fromEntries(THREE_DIGITS.map(name => [name, { digits: 3 }])),
  df: { digits: 2 }, u: { digits: 1 }, w: { digits: 1 }, p: { format: 'p' }, p_rho: { format: 'p' }, p_tau: { format: 'p' }
}

export const fail = (code, params = {}) => ({ error: { code, params } })

export const columnOf = (table, key) => table.columns.find(column => column.key === key)

export function needColumn (table, key, { number = false } = {}) {
  if (!key) return fail('choose_column')
  const column = columnOf(table, key)
  if (!column) return fail('column_gone', { key })
  if (number && column.type !== 'number') return fail('not_a_number', { column: column.label })
  return null
}

export function needColumns (table, keys, options) {
  for (const key of keys) {
    const problem = needColumn(table, key, options)
    if (problem) return problem
  }
  return null
}

export function peopleIn (table, rows) {
  if (!columnOf(table, 'subject')) return []
  return rows.map(row => row.subject).filter(subject => !isEmpty(subject)).map(String)
}

export const hasRepeatedPerson = (people) => new Set(people).size < people.length

export const chosenKeys = (keys) => (keys || []).filter(Boolean)

export const cellsOf = (row, columns) => Object.fromEntries(columns.map(column => [column.key, row[column.key]]))

export const withWarnings = (result, warnings) => (warnings.length ? { ...result, warnings } : result)

export function groupsOf (rows, by) {
  const groups = new Map()
  rows.forEach((row, index) => {
    const id = JSON.stringify(by.map(key => (isEmpty(row[key]) ? '' : String(row[key]))))
    if (!groups.has(id)) groups.set(id, [])
    groups.get(id).push(index)
  })
  return groups
}

export const knownColumn = (key, type) => ({ key, label: key, labelKey: `builder.columns.${key}`, type })

export const columnLabel = (column, t, te) => (column.labelKey && te(column.labelKey) ? t(column.labelKey) : column.label)

export const plainStatColumn = (name) => ({ key: name, label: name, labelKey: `builder.stats.${name}`, type: 'number' })

export const statColumn = (name) => ({ ...plainStatColumn(name), ...NUMBER_LOOK[name] })

export function uniqueKeys (names, keyOf) {
  const keys = new Map()
  names.forEach((name, index) => {
    const key = keyOf(name)
    keys.set(name, [...keys.values()].includes(key) ? `${key}_${index}` : key)
  })
  return keys
}

export function slugOf (text) {
  const plain = String(text).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
  return plain.replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '').slice(0, 30) || 'x'
}
