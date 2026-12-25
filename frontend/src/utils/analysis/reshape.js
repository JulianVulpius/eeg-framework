import { isEmpty, keepsZeros, meanOf, numbersOf, toNumber } from './numbers'
import { cellsOf, chosenKeys, columnOf, fail, groupsOf, needColumn, needColumns, slugOf, uniqueKeys, withWarnings } from './table'

export const MAX_WIDE_COLUMNS = 40
export const MAX_UNPACK_FIELDS = 30
export const MAX_UNPACK_ROWS = 50000

export const wideKey = (stepId, label) => `w_${stepId}_${slugOf(label)}`

export function runReshape (table, step, context = {}) {
  if (step.kind === 'unpack') return unpack(table, step)
  if (step.kind === 'long') return toLong(table, step, context.labelOf || (column => column.label))
  return toWide(table, step)
}

function toLong (table, step, labelOf) {
  const stacked = (step.columns || []).map(key => columnOf(table, key)).filter(Boolean)
  if (stacked.length < 2) return fail('choose_two_columns')
  const rest = table.columns.filter(column => !stacked.includes(column))
  const name = { key: `l_${step.id}_name`, label: 'name', labelKey: 'builder.reshape.name_column', type: 'text' }
  const value = {
    key: `l_${step.id}_value`, label: 'value', labelKey: 'builder.reshape.value_column',
    type: stacked.every(column => column.type === 'number') ? 'number' : 'text'
  }
  const rows = table.rows.flatMap(row => stacked.map(column => ({
    ...cellsOf(row, rest), [name.key]: labelOf(column), [value.key]: row[column.key]
  })))
  return { table: { columns: [...rest, name, value], rows } }
}

function toWide (table, step) {
  const by = chosenKeys(step.by)
  const problem = needColumns(table, by) || needColumns(table, [step.names, step.value])
  if (problem) return problem
  if (step.names === step.value || by.includes(step.names) || by.includes(step.value)) return fail('choose_two_columns')
  const named = table.rows.filter(row => !isEmpty(row[step.names]))
  const labels = [...new Set(named.map(row => String(row[step.names])))]
  if (!labels.length) return fail('reshape_no_names')
  if (labels.length > MAX_WIDE_COLUMNS) return fail('reshape_too_many', { n: labels.length, max: MAX_WIDE_COLUMNS })

  const keys = uniqueKeys(labels, label => wideKey(step.id, label))
  const kept = by.map(key => columnOf(table, key))
  const { type } = columnOf(table, step.value)
  let averaged = 0
  const rows = [...groupsOf(named, by).values()].map(indexes => {
    const members = indexes.map(index => named[index])
    const cells = labels.map(label => {
      const values = members.filter(row => String(row[step.names]) === label).map(row => row[step.value]).filter(cell => !isEmpty(cell))
      if (values.length > 1) averaged += 1
      return [keys.get(label), oneOf(values, type)]
    })
    return { ...cellsOf(members[0], kept), ...Object.fromEntries(cells) }
  })
  const columns = [...kept, ...labels.map(label => ({ key: keys.get(label), label, type: type === 'number' ? 'number' : 'text' }))]
  return withWarnings({ table: { columns, rows } }, averaged ? [{ code: 'reshape_several', params: { n: averaged } }] : [])
}

function oneOf (values, type) {
  if (type !== 'number') return values[0] ?? null
  const numbers = numbersOf(values)
  return numbers.length ? meanOf(numbers) : null
}

function unpack (table, step) {
  const problem = needColumn(table, step.value)
  if (problem) return problem
  const lists = table.rows.map(row => listIn(row[step.value]))
  const entries = lists.flatMap(list => list || [])
  const fields = [...new Set(entries.flatMap(entry => (isObject(entry) ? Object.keys(entry) : ['value'])))].slice(0, MAX_UNPACK_FIELDS)
  if (!fields.length) return fail('unpack_no_list')
  if (entries.length > MAX_UNPACK_ROWS) return fail('unpack_too_many', { n: entries.length, max: MAX_UNPACK_ROWS })

  const rest = table.columns.filter(column => column.key !== step.value)
  const position = { key: `u_${step.id}_nr`, label: 'nr', labelKey: 'builder.reshape.position_column', type: 'number' }
  const keys = uniqueKeys(fields, name => `u_${step.id}_${slugOf(name)}`)
  const rows = table.rows.flatMap((row, index) => (lists[index] || []).map((entry, place) => {
    const object = isObject(entry) ? entry : { value: entry }
    return { ...cellsOf(row, rest), [position.key]: place + 1, ...Object.fromEntries(fields.map(name => [keys.get(name), plain(object[name])])) }
  }))
  const added = fields.map(name => ({ key: keys.get(name), label: name, type: typeOf(rows, keys.get(name)) }))
  for (const { key } of added.filter(column => column.type === 'number')) {
    for (const row of rows) row[key] = toNumber(row[key])
  }
  const skipped = lists.filter((list, index) => !list && !isEmpty(table.rows[index][step.value])).length
  return withWarnings({ table: { columns: [...rest, position, ...added], rows } },
    skipped ? [{ code: 'unpack_skipped', params: { n: skipped } }] : [])
}

function listIn (cell) {
  if (Array.isArray(cell)) return cell
  if (typeof cell !== 'string' || !cell.trim().startsWith('[')) return null
  try {
    const value = JSON.parse(cell)
    return Array.isArray(value) ? value : null
  } catch {
    return null
  }
}

const isObject = (entry) => entry !== null && typeof entry === 'object' && !Array.isArray(entry)

function plain (value) {
  if (value === null || value === undefined) return null
  if (typeof value === 'boolean') return Number(value)
  return typeof value === 'object' ? JSON.stringify(value) : value
}

function typeOf (rows, key) {
  const filled = rows.map(row => row[key]).filter(cell => cell !== null && cell !== '')
  return filled.length && filled.every(cell => toNumber(cell) !== null && !keepsZeros(cell)) ? 'number' : 'text'
}
