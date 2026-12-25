import { isEmpty, keepsZeros, toNumber } from './numbers'
import { columnOf, fail } from './table'

export const MAX_JOIN_KEYS = 3

export const joinColumnKey = (step, key) => `j_${step.id}_${key}`

export function defaultJoinKeys (left, right) {
  const shared = ['session_id', 'subject'].find(key => columnOf(left, key) && columnOf(right, key))
  return shared ? [{ left: shared, right: shared }] : []
}

export function joinOffered (left, right, on) {
  const used = new Set((on || []).map(pair => pair.right))
  const isShared = (column) => Boolean(column.labelKey) && Boolean(columnOf(left, column.key)?.labelKey)
  return right.columns.filter(column => !used.has(column.key) && !isShared(column))
}

export function joinTables (left, right, step) {
  const given = (step.on || []).filter(pair => pair && (pair.left || pair.right)).slice(0, MAX_JOIN_KEYS)
  const on = given.length ? given : defaultJoinKeys(left, right)
  const problem = problemOf(on, left, right)
  if (problem) return problem
  const added = addedColumns(left, right, step, on)
  if (!added.length) return fail('join_no_columns')

  const { partners, doubled } = partnersIn(right.rows, on)
  const rows = []
  let matched = 0
  for (const row of left.rows) {
    const id = idOf(row, on, 'left')
    if (doubled.has(id)) {
      return fail('join_many', { value: on.map(pair => (isEmpty(row[pair.left]) ? '-' : String(row[pair.left]))).join(' · ') })
    }
    const partner = partners.get(id)
    if (partner) matched += 1
    if (partner || step.how !== 'inner') {
      rows.push({ ...row, ...Object.fromEntries(added.map(({ key, source }) => [key, partner?.[source] ?? null])) })
    }
  }
  const replaced = new Set(added.map(column => column.key))
  const columns = [...left.columns.filter(column => !replaced.has(column.key)), ...added.map(({ source, ...column }) => column)]
  return {
    table: { columns, rows },
    warnings: left.rows.length ? [{ code: 'join_matched', params: { matched, total: left.rows.length } }] : []
  }
}

function problemOf (on, left, right) {
  if (!on.length) return fail('join_choose_keys')
  for (const pair of on) {
    if (!pair.left || !pair.right) return fail('join_choose_keys')
    if (!columnOf(left, pair.left)) return fail('column_gone', { key: pair.left })
    if (!columnOf(right, pair.right)) return fail('join_right_gone', { key: pair.right })
  }
  return null
}

function addedColumns (left, right, step, on) {
  const offered = joinOffered(left, right, on)
  const chosen = offered.filter(column => (step.take || []).includes(column.key))
  const names = new Set(left.columns.map(column => column.label))
  return (chosen.length ? chosen : offered).map(column => ({
    ...column, key: joinColumnKey(step, column.key), source: column.key,
    label: !column.labelKey && names.has(column.label) ? `${column.label} (2)` : column.label
  }))
}

function partnersIn (rows, on) {
  const partners = new Map()
  const doubled = new Set()
  for (const row of rows) {
    const id = idOf(row, on, 'right')
    if (id === null) continue
    if (partners.has(id)) doubled.add(id)
    else partners.set(id, row)
  }
  return { partners, doubled }
}

function idOf (row, on, side) {
  const values = on.map(pair => comparable(row[pair[side]]))
  return values.some(value => value) ? JSON.stringify(values) : null
}

function comparable (value) {
  if (isEmpty(value)) return ''
  const number = keepsZeros(value) ? null : toNumber(value)
  return number !== null ? `#${number}` : `=${String(value).trim().toLowerCase()}`
}
