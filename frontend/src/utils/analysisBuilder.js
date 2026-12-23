export const SOURCE_KINDS = ['answers', 'heartrate', 'eeg', 'recording', 'addon', 'practice']
export const BLOCK_TYPES = ['filter', 'columns', 'compute', 'reshape', 'summarize', 'join', 'sort', 'chart', 'test']
export const BLOCK_ICONS = { source: 'table', filter: 'filter', columns: 'columns', compute: 'calc', reshape: 'swap', summarize: 'sigma', join: 'join', sort: 'sort', chart: 'chart', test: 'scale', addon: 'puzzle' }
export const JOIN_KINDS = ['answers', 'heartrate', 'eeg', 'analysis', 'practice']
export const PRACTICE_TABLES = ['answers', 'pulse', 'rest', 'stimuli', 'demo', 'demo_long']
export const TEST_KINDS = ['welch', 'paired', 'mannwhitney', 'wilcoxon', 'anova', 'onesample', 'chi2', 'cronbach']
export const GROUP_TESTS = ['welch', 'mannwhitney', 'anova']
export const COLUMN_TESTS = ['paired', 'wilcoxon']
export const SMALL_SAMPLE = 10
export const JOIN_HOW = ['left', 'inner']
export const MAX_JOIN_KEYS = 3
export const FILTER_OPS = ['eq', 'ne', 'gt', 'ge', 'lt', 'le', 'contains', 'empty', 'filled', 'inlier']
export const COMPUTE_KINDS = ['mean', 'sum', 'difference', 'ratio', 'reverse', 'zscore', 'rank', 'baseline', 'bins', 'recode', 'outlier']
export const GROUPED = ['zscore', 'rank', 'baseline', 'outlier']
export const RESHAPE_KINDS = ['wide', 'long', 'unpack']
export const STATS = ['n', 'mean', 'sd', 'se', 'median', 'min', 'max']
export const PAIR_STATS = ['n', 'r', 'rho', 'tau']
export const MAX_KENDALL = 2000
export const CHART_KINDS = ['bar', 'line', 'box', 'means', 'hist', 'scatter']
export const ERROR_BARS = ['se', 'ci']
export const BANDS = ['delta', 'theta', 'alpha', 'beta', 'gamma']
export const ALL_BANDS = '__all'
export const MAX_EXCLUDE_BUFFER = 30
export const MAX_STEPS = 40
export const PREVIEW_ROWS = 8

const ONE_COLUMN = ['reverse', 'zscore', 'rank', 'baseline', 'bins', 'recode', 'outlier']
const TWO_COLUMNS = ['difference', 'ratio']

let counter = 0
export function stepId () {
  counter += 1
  return `s${Date.now().toString(36)}${counter.toString(36)}${Math.floor(Math.random() * 1296).toString(36)}`
}

export function newStep (type) {
  const id = stepId()
  switch (type) {
    case 'source': return { id, type, kind: 'answers', event: '', group: '', page_group: '', stream_type: 'HeartRate', channel: 0, band: 'alpha', relative: true,
      addon: '', settings: {}, files: [], data: null, read_at: '',
      practice: 'answers', sample: false, table: '', run: null,
      condition_question: '', exclude: '', exclude_buffer: 1 }
    case 'addon': return { id, type, addon: '', settings: {} }
    case 'filter': return { id, type, column: '', op: 'eq', value: '' }
    case 'columns': return { id, type, keep: [], rename: {} }
    case 'compute': return { id, type, kind: 'mean', columns: [], name: '', low: 1, high: 5, min_valid: '', by: [], direction: 'desc',
      condition: '', reference: '', mode: 'difference', cuts: '', map: '' }
    case 'reshape': return { id, type, kind: 'wide', by: [], names: '', value: '', columns: [] }
    case 'join': return { id, type, kind: 'answers', event: '', group: '', page_group: '', stream_type: 'HeartRate', channel: 0, band: 'alpha',
      relative: true, on: [], how: 'left', take: [], recipe: '', practice: 'pulse' }
    case 'test': return { id, type, kind: 'welch', value: '', group: '', a: '', b: '', first: '', second: '', mu: 0, columns: [] }
    case 'summarize': return { id, type, by: [], value: '', count: false, with: '' }
    case 'sort': return { id, type, column: '', direction: 'asc' }
    case 'chart': return { id, type, kind: 'bar', x: '', y: '', series: '', error: 'se', bins: '' }
    default: return { id, type }
  }
}

export function withIds (steps) {
  return (Array.isArray(steps) ? steps : []).map(step => (step && step.id ? step : { ...step, id: stepId() }))
}

export function toNumber (value) {
  if (value === null || value === undefined || typeof value === 'boolean') return null
  if (typeof value === 'number') return Number.isFinite(value) ? value : null
  const text = String(value).trim().replace(',', '.')
  if (text === '' || !/^[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?$/i.test(text)) return null
  const number = Number(text)
  return Number.isFinite(number) ? number : null
}

export const isEmpty = (value) => value === null || value === undefined || (typeof value === 'string' && value.trim() === '')

export function describe (values) {
  const numbers = values.map(toNumber).filter(n => n !== null).sort((a, b) => a - b)
  const n = numbers.length
  if (!n) return { n: 0, mean: null, sd: null, se: null, median: null, min: null, max: null }
  const mean = numbers.reduce((sum, x) => sum + x, 0) / n
  const sd = n > 1 ? Math.sqrt(numbers.reduce((sum, x) => sum + (x - mean) ** 2, 0) / (n - 1)) : null
  const middle = Math.floor(n / 2)
  const median = n % 2 ? numbers[middle] : (numbers[middle - 1] + numbers[middle]) / 2
  return { n, mean, sd, se: sd === null ? null : sd / Math.sqrt(n), median, min: numbers[0], max: numbers[n - 1] }
}

const fail = (code, params = {}) => ({ error: { code, params } })
const columnOf = (table, key) => table.columns.find(column => column.key === key)

function needColumn (table, key, { number = false } = {}) {
  if (!key) return fail('choose_column')
  const column = columnOf(table, key)
  if (!column) return fail('column_gone', { key })
  if (number && column.type !== 'number') return fail('not_a_number', { column: column.label })
  return null
}

function compare (a, b) {
  const x = toNumber(a)
  const y = toNumber(b)
  if (x !== null && y !== null) return x - y
  return String(a ?? '').localeCompare(String(b ?? ''), undefined, { numeric: true, sensitivity: 'base' })
}

function matches (cell, op, wanted, number) {
  if (op === 'empty') return isEmpty(cell)
  if (op === 'filled') return !isEmpty(cell)
  if (isEmpty(cell)) return false
  if (op === 'contains') return String(cell).toLowerCase().includes(String(wanted ?? '').trim().toLowerCase())
  if (number) {
    const x = toNumber(cell)
    const y = toNumber(wanted)
    if (x === null || y === null) return false
    return { eq: x === y, ne: x !== y, gt: x > y, ge: x >= y, lt: x < y, le: x <= y }[op] ?? false
  }
  const a = String(cell).trim().toLowerCase()
  const b = String(wanted ?? '').trim().toLowerCase()
  if (op === 'eq') return a === b
  if (op === 'ne') return a !== b
  const order = compare(cell, wanted)
  return { gt: order > 0, ge: order >= 0, lt: order < 0, le: order <= 0 }[op] ?? false
}

const groupId = (row, by) => JSON.stringify(by.map(key => (isEmpty(row[key]) ? '' : String(row[key]))))
function groupsOf (rows, by) {
  const groups = new Map()
  rows.forEach((row, index) => {
    const id = groupId(row, by)
    if (!groups.has(id)) groups.set(id, [])
    groups.get(id).push(index)
  })
  return groups
}

export function ranksOf (numbers) {
  const order = numbers.map((value, index) => ({ value, index })).sort((a, b) => a.value - b.value)
  const ranks = new Array(numbers.length)
  for (let i = 0; i < order.length;) {
    let j = i
    while (j + 1 < order.length && order[j + 1].value === order[i].value) j++
    for (let k = i; k <= j; k++) ranks[order[k].index] = (i + j) / 2 + 1
    i = j + 1
  }
  return ranks
}

function tieSizes (numbers) {
  const counts = new Map()
  for (const value of numbers) counts.set(value, (counts.get(value) || 0) + 1)
  return [...counts.values()].filter(size => size > 1)
}

export function tukeyFences (values) {
  const numbers = values.map(toNumber).filter(n => n !== null).sort((a, b) => a - b)
  if (numbers.length < 4) return { low: null, high: null }
  const q1 = quantile(numbers, 0.25)
  const q3 = quantile(numbers, 0.75)
  return { low: q1 - 1.5 * (q3 - q1), high: q3 + 1.5 * (q3 - q1) }
}

function runFilter (table, step) {
  const problem = needColumn(table, step.column, { number: step.op === 'inlier' })
  if (problem) return problem
  if (!FILTER_OPS.includes(step.op)) return fail('choose_option')
  if (step.op === 'inlier') {
    const { low, high } = tukeyFences(table.rows.map(row => row[step.column]))
    const rows = table.rows.filter(row => {
      const x = toNumber(row[step.column])
      return x === null || low === null || (x >= low && x <= high)
    })
    return { table: { ...table, rows }, warnings: [{ code: 'outliers_removed', params: { n: table.rows.length - rows.length } }] }
  }
  if (!['empty', 'filled'].includes(step.op) && isEmpty(step.value)) return fail('enter_value')
  const number = columnOf(table, step.column).type === 'number'
  return { table: { ...table, rows: table.rows.filter(row => matches(row[step.column], step.op, step.value, number)) } }
}

function runColumns (table, step) {
  const keep = (step.keep || []).filter(key => columnOf(table, key))
  if (!keep.length) return fail('choose_columns')
  const wanted = new Set(keep)
  const names = step.rename || {}
  const columns = table.columns.filter(column => wanted.has(column.key)).map(column => {
    const name = String(names[column.key] ?? '').trim()
    if (!name) return column
    const { labelKey, ...rest } = column
    return { ...rest, label: name.slice(0, 80) }
  })
  return { table: { columns, rows: table.rows.map(row => Object.fromEntries(columns.map(c => [c.key, row[c.key]]))) } }
}

export function computeKey (step) {
  return `calc_${step.id}`
}

function computeLabel (step, labels) {
  if (step.name && String(step.name).trim()) return String(step.name).trim()
  const [a = '?', b = '?'] = labels
  return { mean: `Ø (${labels.join(', ')})`, sum: `Σ (${labels.join(', ')})`, difference: `${a} − ${b}`, ratio: `${a} / ${b}`,
    reverse: `${a} (r)`, zscore: `z (${a})`, rank: `# (${a})`, baseline: `${step.mode === 'percent' ? 'Δ%' : 'Δ'} (${a})`, bins: `[${a}]`,
    recode: `${a} *`, outlier: `! (${a})` }[step.kind] || a
}

function runCompute (table, step) {
  if (!COMPUTE_KINDS.includes(step.kind)) return fail('choose_option')
  const keys = (step.columns || []).filter(Boolean)
  const needed = TWO_COLUMNS.includes(step.kind) ? 2 : 1
  if (keys.length < needed) return fail(needed === 2 ? 'choose_two_columns' : 'choose_column')
  const used = ONE_COLUMN.includes(step.kind) ? keys.slice(0, 1) : TWO_COLUMNS.includes(step.kind) ? keys.slice(0, 2) : keys
  for (const key of used) {
    const problem = needColumn(table, key, { number: step.kind !== 'recode' })
    if (problem) return problem
  }
  const by = GROUPED.includes(step.kind) ? (step.by || []).filter(Boolean) : []
  for (const key of by) {
    const problem = needColumn(table, key)
    if (problem) return problem
  }
  const labels = used.map(key => columnOf(table, key).label)
  const rows = table.rows
  const first = used[0]
  const perRow = () => new Array(rows.length).fill(null)
  const warnings = []
  let type = 'number'
  let value
  if (step.kind === 'mean' || step.kind === 'sum') {
    let need = used.length
    if (step.kind === 'mean' && !isEmpty(step.min_valid)) {
      need = toNumber(step.min_valid)
      if (need === null || !Number.isInteger(need) || need < 1 || need > used.length) return fail('min_valid_range', { max: used.length })
    }
    value = (row) => {
      const numbers = used.map(key => toNumber(row[key])).filter(n => n !== null)
      if (numbers.length < need) return null
      const sum = numbers.reduce((total, n) => total + n, 0)
      return step.kind === 'sum' ? sum : sum / numbers.length
    }
  } else if (step.kind === 'difference' || step.kind === 'ratio') {
    value = (row) => {
      const a = toNumber(row[used[0]])
      const b = toNumber(row[used[1]])
      if (a === null || b === null) return null
      if (step.kind === 'difference') return a - b
      return b === 0 ? null : a / b
    }
  } else if (step.kind === 'reverse') {
    const low = toNumber(step.low)
    const high = toNumber(step.high)
    if (low === null || high === null || low >= high) return fail('scale_range')
    value = (row) => {
      const a = toNumber(row[first])
      return a === null ? null : low + high - a
    }
  } else if (step.kind === 'zscore') {
    const result = perRow()
    let flat = 0
    for (const indexes of groupsOf(rows, by).values()) {
      const { mean, sd } = describe(indexes.map(i => rows[i][first]))
      if (!sd) { flat += 1; continue }
      for (const i of indexes) {
        const a = toNumber(rows[i][first])
        result[i] = a === null ? null : (a - mean) / sd
      }
    }
    if (flat && !by.length) return fail('no_spread')
    if (flat) warnings.push({ code: 'groups_without_spread', params: { n: flat } })
    value = (row, i) => result[i]
  } else if (step.kind === 'rank') {
    const result = perRow()
    for (const indexes of groupsOf(rows, by).values()) {
      const filled = indexes.filter(i => toNumber(rows[i][first]) !== null)
      const numbers = filled.map(i => toNumber(rows[i][first]))
      const ranks = ranksOf(step.direction === 'asc' ? numbers : numbers.map(n => -n))
      filled.forEach((i, k) => { result[i] = ranks[k] })
    }
    value = (row, i) => result[i]
  } else if (step.kind === 'baseline') {
    const condition = needColumn(table, step.condition)
    if (condition) return condition
    if (isEmpty(step.reference)) return fail('enter_value')
    const wanted = String(step.reference).trim().toLowerCase()
    const result = perRow()
    let found = 0
    let missing = 0
    for (const indexes of groupsOf(rows, by).values()) {
      const references = indexes.filter(i => !isEmpty(rows[i][step.condition]) && String(rows[i][step.condition]).trim().toLowerCase() === wanted)
        .map(i => toNumber(rows[i][first])).filter(n => n !== null)
      if (!references.length) { missing += 1; continue }
      found += 1
      const reference = references.reduce((sum, n) => sum + n, 0) / references.length
      for (const i of indexes) {
        const a = toNumber(rows[i][first])
        if (a === null) continue
        result[i] = step.mode === 'percent' ? (reference === 0 ? null : (a - reference) / Math.abs(reference) * 100) : a - reference
      }
    }
    if (!found) return fail('baseline_missing', { value: String(step.reference).trim() })
    if (missing) warnings.push({ code: 'baseline_some', params: { n: missing } })
    value = (row, i) => result[i]
  } else if (step.kind === 'outlier') {
    const result = perRow()
    for (const indexes of groupsOf(rows, by).values()) {
      const { low, high } = tukeyFences(indexes.map(i => rows[i][first]))
      for (const i of indexes) {
        const a = toNumber(rows[i][first])
        if (a !== null) result[i] = low !== null && (a < low || a > high) ? 1 : 0
      }
    }
    value = (row, i) => result[i]
  } else if (step.kind === 'bins') {
    const cuts = [...new Set(String(step.cuts ?? '').split(/[;\s]+/).map(toNumber).filter(n => n !== null))].sort((a, b) => a - b)
    if (!cuts.length) return fail('bins_cuts')
    type = 'text'
    value = (row) => {
      const a = toNumber(row[first])
      if (a === null) return null
      let i = 0
      while (i < cuts.length && a >= cuts[i]) i++
      return i === 0 ? `< ${cuts[0]}` : i === cuts.length ? `≥ ${cuts[i - 1]}` : `≥ ${cuts[i - 1]}, < ${cuts[i]}`
    }
  } else {
    const pairs = String(step.map ?? '').split(/[;\n]+/).map(part => part.split('='))
      .filter(parts => parts.length >= 2 && parts[0].trim() !== '').map(parts => [parts[0].trim().toLowerCase(), parts.slice(1).join('=').trim()])
    if (!pairs.length) return fail('recode_map')
    const lookup = new Map(pairs)
    const out = rows.map(row => {
      const cell = row[first]
      if (isEmpty(cell)) return null
      const hit = lookup.get(String(cell).trim().toLowerCase())
      return hit === undefined ? cell : (hit === '' ? null : hit)
    })
    const numeric = out.every(cell => cell === null || toNumber(cell) !== null)
    type = numeric ? 'number' : 'text'
    value = (row, i) => (out[i] === null ? null : numeric ? toNumber(out[i]) : String(out[i]))
  }
  const key = computeKey(step)
  const column = { key, label: computeLabel(step, labels), type }
  const columns = [...table.columns.filter(c => c.key !== key), column]
  const result = { table: { columns, rows: rows.map((row, i) => ({ ...row, [key]: value(row, i) })) } }
  return warnings.length ? { ...result, warnings } : result
}

const slugOf = (text) => String(text).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '_')
  .replace(/^_+|_+$/g, '').slice(0, 30) || 'x'
export const MAX_WIDE_COLUMNS = 40
export const wideKey = (stepId, label) => `w_${stepId}_${slugOf(label)}`
export const MAX_UNPACK_FIELDS = 30
export const MAX_UNPACK_ROWS = 50000

function listOf (cell) {
  if (Array.isArray(cell)) return cell
  if (typeof cell !== 'string' || !cell.trim().startsWith('[')) return null
  try {
    const value = JSON.parse(cell)
    return Array.isArray(value) ? value : null
  } catch {
    return null
  }
}

function runUnpack (table, step) {
  const problem = needColumn(table, step.value)
  if (problem) return problem
  const rest = table.columns.filter(column => column.key !== step.value)
  const fields = []
  const lists = []
  let skipped = 0
  let total = 0
  for (const row of table.rows) {
    const list = isEmpty(row[step.value]) ? null : listOf(row[step.value])
    if (!list) {
      if (!isEmpty(row[step.value])) skipped += 1
      lists.push(null)
      continue
    }
    lists.push(list)
    total += list.length
    for (const entry of list) {
      const names = entry !== null && typeof entry === 'object' && !Array.isArray(entry) ? Object.keys(entry) : ['value']
      for (const name of names) if (!fields.includes(name) && fields.length < MAX_UNPACK_FIELDS) fields.push(name)
    }
  }
  if (!fields.length) return fail('unpack_no_list')
  if (total > MAX_UNPACK_ROWS) return fail('unpack_too_many', { n: total, max: MAX_UNPACK_ROWS })
  const keyOf = new Map()
  fields.forEach((name, index) => {
    let key = `u_${step.id}_${slugOf(name)}`
    if ([...keyOf.values()].includes(key)) key = `${key}_${index}`
    keyOf.set(name, key)
  })
  const numberKey = `u_${step.id}_nr`
  const plain = (value) => (value === null || value === undefined ? null : typeof value === 'boolean' ? (value ? 1 : 0)
    : typeof value === 'object' ? JSON.stringify(value) : value)
  const rows = []
  table.rows.forEach((row, index) => {
    const list = lists[index]
    if (!list) return
    const base = Object.fromEntries(rest.map(column => [column.key, row[column.key]]))
    list.forEach((entry, position) => {
      const object = entry !== null && typeof entry === 'object' && !Array.isArray(entry) ? entry : { value: entry }
      rows.push({ ...base, [numberKey]: position + 1, ...Object.fromEntries(fields.map(name => [keyOf.get(name), plain(object[name])])) })
    })
  })
  const typeOf = (key) => (rows.every(row => row[key] === null || row[key] === '' || toNumber(row[key]) !== null) && rows.some(row => toNumber(row[key]) !== null) ? 'number' : 'text')
  const added = fields.map(name => ({ key: keyOf.get(name), label: name, type: typeOf(keyOf.get(name)) }))
  for (const column of added) {
    if (column.type === 'number') for (const row of rows) row[column.key] = toNumber(row[column.key])
  }
  const columns = [...rest, { key: numberKey, label: 'nr', labelKey: 'builder.reshape.position_column', type: 'number' }, ...added]
  return skipped ? { table: { columns, rows }, warnings: [{ code: 'unpack_skipped', params: { n: skipped } }] } : { table: { columns, rows } }
}

function runReshape (table, step, context = {}) {
  const labelOf = context.labelOf || ((column) => column.label)
  if (step.kind === 'unpack') return runUnpack(table, step)
  if (step.kind === 'long') {
    const keys = (step.columns || []).filter(key => columnOf(table, key))
    if (keys.length < 2) return fail('choose_two_columns')
    const stacked = keys.map(key => columnOf(table, key))
    const rest = table.columns.filter(column => !keys.includes(column.key))
    const nameKey = `l_${step.id}_name`
    const valueKey = `l_${step.id}_value`
    const columns = [...rest, { key: nameKey, label: 'name', labelKey: 'builder.reshape.name_column', type: 'text' },
      { key: valueKey, label: 'value', labelKey: 'builder.reshape.value_column', type: stacked.every(c => c.type === 'number') ? 'number' : 'text' }]
    const rows = table.rows.flatMap(row => stacked.map(column => ({
      ...Object.fromEntries(rest.map(c => [c.key, row[c.key]])), [nameKey]: labelOf(column), [valueKey]: row[column.key]
    })))
    return { table: { columns, rows } }
  }
  const by = (step.by || []).filter(Boolean)
  for (const key of by) {
    const problem = needColumn(table, key)
    if (problem) return problem
  }
  const names = needColumn(table, step.names)
  if (names) return names
  const value = needColumn(table, step.value)
  if (value) return value
  if (step.names === step.value || by.includes(step.names) || by.includes(step.value)) return fail('choose_two_columns')
  const number = columnOf(table, step.value).type === 'number'
  const labels = []
  for (const row of table.rows) {
    if (isEmpty(row[step.names])) continue
    const label = String(row[step.names])
    if (!labels.includes(label)) labels.push(label)
  }
  if (!labels.length) return fail('reshape_no_names')
  if (labels.length > MAX_WIDE_COLUMNS) return fail('reshape_too_many', { n: labels.length, max: MAX_WIDE_COLUMNS })
  const keyOf = new Map()
  labels.forEach((label, index) => {
    let key = wideKey(step.id, label)
    if ([...keyOf.values()].includes(key)) key = `${key}_${index}`
    keyOf.set(label, key)
  })
  const groups = new Map()
  for (const row of table.rows) {
    if (isEmpty(row[step.names])) continue
    const id = groupId(row, by)
    if (!groups.has(id)) groups.set(id, { row, cells: new Map() })
    const cells = groups.get(id).cells
    const label = String(row[step.names])
    if (!cells.has(label)) cells.set(label, [])
    cells.get(label).push(row[step.value])
  }
  let averaged = 0
  const rows = [...groups.values()].map(({ row, cells }) => {
    const out = Object.fromEntries(by.map(key => [key, row[key]]))
    for (const label of labels) {
      const values = (cells.get(label) || []).filter(cell => !isEmpty(cell))
      if (values.length > 1) averaged += 1
      if (!values.length) out[keyOf.get(label)] = null
      else if (number) {
        const numbers = values.map(toNumber).filter(n => n !== null)
        out[keyOf.get(label)] = numbers.length ? numbers.reduce((sum, n) => sum + n, 0) / numbers.length : null
      } else out[keyOf.get(label)] = values[0]
    }
    return out
  })
  const columns = [...by.map(key => columnOf(table, key)), ...labels.map(label => ({ key: keyOf.get(label), label, type: number ? 'number' : 'text' }))]
  return averaged ? { table: { columns, rows }, warnings: [{ code: 'reshape_several', params: { n: averaged } }] } : { table: { columns, rows } }
}

function runSummarize (table, step) {
  const by = (step.by || []).filter(Boolean)
  for (const key of by) {
    const problem = needColumn(table, key)
    if (problem) return problem
  }
  if (step.value) {
    const problem = needColumn(table, step.value, { number: true })
    if (problem) return problem
  } else if (!step.count) {
    return fail('choose_value')
  }
  const paired = Boolean(step.value) && Boolean(step.with)
  if (paired) {
    const problem = needColumn(table, step.with, { number: true })
    if (problem) return problem
    if (step.with === step.value) return fail('choose_two_columns')
  }
  const groups = new Map()
  for (const row of table.rows) {
    const id = JSON.stringify(by.map(key => (isEmpty(row[key]) ? '' : row[key])))
    if (!groups.has(id)) groups.set(id, { row, values: [], others: [] })
    groups.get(id).values.push(step.value ? row[step.value] : 1)
    if (paired) groups.get(id).others.push(row[step.with])
  }
  const stats = paired ? PAIR_STATS : step.value ? STATS : ['n']
  const columns = [...by.map(key => columnOf(table, key)),
    ...stats.map(name => ({ key: name, label: name, labelKey: `builder.stats.${name}`, type: 'number', ...(paired ? NUMBER_LOOK[name] : {}) }))]
  const together = (values, others) => {
    const linear = pearson(values, others)
    return { n: linear.n, r: linear.r, rho: spearman(values, others).rho, tau: linear.n <= MAX_KENDALL ? kendall(values, others).tau : null }
  }
  const rows = [...groups.values()].map(({ row, values, others }) => {
    const summary = paired ? together(values, others) : step.value ? describe(values) : { n: values.length }
    return { ...Object.fromEntries(by.map(key => [key, row[key]])), ...Object.fromEntries(stats.map(name => [name, summary[name]])) }
  })
  rows.sort((a, b) => {
    for (const key of by) {
      const order = compare(a[key], b[key])
      if (order) return order
    }
    return 0
  })
  return { table: { columns, rows } }
}

function runSort (table, step) {
  const problem = needColumn(table, step.column)
  if (problem) return problem
  const sign = step.direction === 'desc' ? -1 : 1
  const rows = [...table.rows].sort((a, b) => {
    const emptyA = isEmpty(a[step.column])
    const emptyB = isEmpty(b[step.column])
    if (emptyA || emptyB) return emptyA === emptyB ? 0 : emptyA ? 1 : -1
    return sign * compare(a[step.column], b[step.column])
  })
  return { table: { ...table, rows } }
}

function runChart (table, step) {
  if (step.kind === 'hist') {
    const column = needColumn(table, step.y, { number: true })
    return column || { table, chart: histogramData(table, step) }
  }
  const x = needColumn(table, step.x, { number: step.kind === 'scatter' })
  if (x) return x
  const y = needColumn(table, step.y, { number: true })
  if (y) return y
  if (step.series) {
    const series = needColumn(table, step.series)
    if (series) return series
  }
  const chart = step.kind === 'box' ? boxData(table, step) : step.kind === 'means' ? meansData(table, step)
    : step.kind === 'scatter' ? scatterData(table, step) : chartData(table, step)
  return { table, chart }
}

function lnGamma (x) {
  const c = [0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059,
    12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7]
  if (x < 0.5) return Math.log(Math.PI / Math.sin(Math.PI * x)) - lnGamma(1 - x)
  x -= 1
  let sum = c[0]
  for (let i = 1; i < 9; i++) sum += c[i] / (x + i)
  const t = x + 7.5
  return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(sum)
}

function betaInc (x, a, b) {
  if (x <= 0) return 0
  if (x >= 1) return 1
  const front = Math.exp(lnGamma(a + b) - lnGamma(a) - lnGamma(b) + a * Math.log(x) + b * Math.log(1 - x))
  const fraction = (xx, aa, bb) => {
    const tiny = 1e-300
    let c = 1
    let d = 1 - (aa + bb) * xx / (aa + 1)
    d = Math.abs(d) < tiny ? 1 / tiny : 1 / d
    let h = d
    for (let m = 1; m <= 300; m++) {
      const m2 = 2 * m
      let term = m * (bb - m) * xx / ((aa + m2 - 1) * (aa + m2))
      d = 1 + term * d; d = Math.abs(d) < tiny ? 1 / tiny : 1 / d
      c = 1 + term / c; c = Math.abs(c) < tiny ? tiny : c
      h *= d * c
      term = -(aa + m) * (aa + bb + m) * xx / ((aa + m2) * (aa + m2 + 1))
      d = 1 + term * d; d = Math.abs(d) < tiny ? 1 / tiny : 1 / d
      c = 1 + term / c; c = Math.abs(c) < tiny ? tiny : c
      const delta = d * c
      h *= delta
      if (Math.abs(delta - 1) < 1e-14) break
    }
    return h
  }
  return x < (a + 1) / (a + b + 2) ? front * fraction(x, a, b) / a : 1 - front * fraction(1 - x, b, a) / b
}

export function tTwoSided (t, df) {
  if (!Number.isFinite(t) || !(df > 0)) return null
  return betaInc(df / (df + t * t), df / 2, 0.5)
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

const meanOf = (values) => values.reduce((sum, x) => sum + x, 0) / values.length
const varianceOf = (values, mean = meanOf(values)) => values.reduce((sum, x) => sum + (x - mean) ** 2, 0) / (values.length - 1)

export function pearson (xs, ys) {
  const pairs = []
  for (let i = 0; i < Math.min(xs.length, ys.length); i++) {
    const x = toNumber(xs[i])
    const y = toNumber(ys[i])
    if (x !== null && y !== null) pairs.push([x, y])
  }
  const n = pairs.length
  const empty = { n, r: null, p: null, slope: null, intercept: null }
  if (n < 3) return empty
  const mx = meanOf(pairs.map(pair => pair[0]))
  const my = meanOf(pairs.map(pair => pair[1]))
  let sxx = 0
  let syy = 0
  let sxy = 0
  for (const [x, y] of pairs) {
    sxx += (x - mx) ** 2
    syy += (y - my) ** 2
    sxy += (x - mx) * (y - my)
  }
  if (!(sxx > 0) || !(syy > 0)) return empty
  const r = Math.max(-1, Math.min(1, sxy / Math.sqrt(sxx * syy)))
  const p = Math.abs(r) === 1 ? 0 : tTwoSided(r * Math.sqrt((n - 2) / (1 - r * r)), n - 2)
  const slope = sxy / sxx
  return { n, r, p, slope, intercept: my - slope * mx }
}

export function scatterData (table, step) {
  const label = (value) => (isEmpty(value) ? '-' : String(value))
  const groups = new Map()
  for (const row of table.rows) {
    const x = toNumber(row[step.x])
    const y = toNumber(row[step.y])
    if (x === null || y === null) continue
    const s = step.series ? label(row[step.series]) : ''
    if (!groups.has(s)) groups.set(s, [])
    groups.get(s).push({ x, y })
  }
  const datasets = [...groups.entries()].map(([name, data]) => ({ label: name, data }))
  const fit = (points) => {
    const xs = points.map(point => point.x)
    const ys = points.map(point => point.y)
    const result = pearson(xs, ys)
    const ranks = spearman(xs, ys)
    const pairs = xs.length <= MAX_KENDALL ? kendall(xs, ys) : { tau: null, p: null }
    return { ...result, rho: ranks.rho, p_rho: ranks.p, tau: pairs.tau, p_tau: pairs.p, from: xs.length ? Math.min(...xs) : null, to: xs.length ? Math.max(...xs) : null }
  }
  const fits = datasets.map(set => ({ series: set.label, ...fit(set.data) }))
  const all = datasets.length > 1 ? fit(datasets.flatMap(set => set.data)) : null
  return { kind: 'scatter', datasets, fits, all }
}

export function scatterTable (chart, names = {}) {
  const withSeries = chart.datasets.length > 1
  const stats = ['n', 'r', 'r2', 'p', 'slope', 'intercept', 'rho', 'p_rho', 'tau', 'p_tau']
  const columns = [...(withSeries ? [{ key: 'series', label: names.series || 'series', type: 'text' }] : []),
    ...stats.map(name => ({ key: name, label: name, labelKey: `builder.stats.${name}`, type: 'number', ...NUMBER_LOOK[name] }))]
  const row = (fit, series) => ({ series, n: fit.n, r: fit.r, r2: fit.r === null ? null : fit.r * fit.r, p: fit.p, slope: fit.slope, intercept: fit.intercept,
    rho: fit.rho ?? null, p_rho: fit.p_rho ?? null, tau: fit.tau ?? null, p_tau: fit.p_tau ?? null })
  return { columns, rows: [...chart.fits.map(fit => row(fit, fit.series)), ...(chart.all ? [row(chart.all, names.all || 'all')] : [])] }
}

const NUMBER_LOOK = { p: { format: 'p' }, r: { digits: 3 }, r2: { digits: 3 }, slope: { digits: 3 }, intercept: { digits: 3 },
  t: { digits: 3 }, df: { digits: 2 }, d: { digits: 3 }, dz: { digits: 3 }, difference: { digits: 3 }, ci_low: { digits: 3 }, ci_high: { digits: 3 },
  mean: { digits: 3 }, sd: { digits: 3 }, se: { digits: 3 }, median: { digits: 3 }, bar_low: { digits: 3 }, bar_high: { digits: 3 },
  rho: { digits: 3 }, p_rho: { format: 'p' }, tau: { digits: 3 }, p_tau: { format: 'p' }, mu: { digits: 3 }, u: { digits: 1 }, w: { digits: 1 },
  rb: { digits: 3 }, f: { digits: 3 }, eta2: { digits: 3 }, chi2: { digits: 3 }, v: { digits: 3 }, alpha: { digits: 3 }, r_it: { digits: 3 },
  alpha_without: { digits: 3 } }

const numbersOf = (values) => values.map(toNumber).filter(n => n !== null)

export function welchTest (a, b) {
  const x = numbersOf(a)
  const y = numbersOf(b)
  if (x.length < 2 || y.length < 2) return fail('test_too_few', { n: Math.min(x.length, y.length) })
  const m1 = meanOf(x)
  const m2 = meanOf(y)
  const v1 = varianceOf(x, m1)
  const v2 = varianceOf(y, m2)
  const part1 = v1 / x.length
  const part2 = v2 / y.length
  if (!(part1 + part2 > 0)) return fail('test_no_spread')
  const se = Math.sqrt(part1 + part2)
  const difference = m1 - m2
  const t = difference / se
  const df = (part1 + part2) ** 2 / (part1 ** 2 / (x.length - 1) + part2 ** 2 / (y.length - 1))
  const reach = tCritical(df) * se
  const pooled = Math.sqrt(((x.length - 1) * v1 + (y.length - 1) * v2) / (x.length + y.length - 2))
  return { test: { kind: 'welch', n1: x.length, mean1: m1, sd1: Math.sqrt(v1), n2: y.length, mean2: m2, sd2: Math.sqrt(v2), difference,
    low: difference - reach, high: difference + reach, t, df, p: tTwoSided(t, df), d: difference / pooled } }
}

export function pairedTest (first, second) {
  const x = []
  const y = []
  for (let i = 0; i < Math.min(first.length, second.length); i++) {
    const a = toNumber(first[i])
    const b = toNumber(second[i])
    if (a !== null && b !== null) { x.push(a); y.push(b) }
  }
  const n = x.length
  if (n < 2) return fail('test_too_few', { n })
  const differences = x.map((value, i) => value - y[i])
  const difference = meanOf(differences)
  const variance = varianceOf(differences, difference)
  if (!(variance > 0)) return fail('test_no_spread')
  const sd = Math.sqrt(variance)
  const se = sd / Math.sqrt(n)
  const t = difference / se
  const reach = tCritical(n - 1) * se
  const m1 = meanOf(x)
  const m2 = meanOf(y)
  return { test: { kind: 'paired', n1: n, mean1: m1, sd1: Math.sqrt(varianceOf(x, m1)), n2: n, mean2: m2, sd2: Math.sqrt(varianceOf(y, m2)),
    difference, low: difference - reach, high: difference + reach, t, df: n - 1, p: tTwoSided(t, n - 1), d: difference / sd } }
}

function repeatedPerson (table, rows) {
  if (!columnOf(table, 'subject')) return false
  const seen = new Set()
  for (const row of rows) {
    if (isEmpty(row.subject)) continue
    const person = String(row.subject)
    if (seen.has(person)) return true
    seen.add(person)
  }
  return false
}

export function testGroups (table, step) {
  const groups = []
  for (const row of table.rows) {
    if (isEmpty(row[step.group]) || toNumber(row[step.value]) === null) continue
    const name = String(row[step.group])
    if (!groups.includes(name)) groups.push(name)
  }
  return groups
}

function runTest (table, step) {
  const kind = step.kind
  if (!TEST_KINDS.includes(kind)) return fail('choose_option')
  const label = (key) => columnOf(table, key).label
  let result
  let names
  let repeated
  let keys = []
  if (COLUMN_TESTS.includes(kind)) {
    const first = needColumn(table, step.first, { number: true })
    if (first) return first
    const second = needColumn(table, step.second, { number: true })
    if (second) return second
    if (step.first === step.second) return fail('choose_two_columns')
    const used = table.rows.filter(row => toNumber(row[step.first]) !== null && toNumber(row[step.second]) !== null)
    result = (kind === 'paired' ? pairedTest : wilcoxonTest)(used.map(row => row[step.first]), used.map(row => row[step.second]))
    keys = [step.first, step.second]
    names = keys.map(label)
    repeated = repeatedPerson(table, used)
  } else if (kind === 'chi2') {
    const first = needColumn(table, step.first)
    if (first) return first
    const second = needColumn(table, step.second)
    if (second) return second
    if (step.first === step.second) return fail('choose_two_columns')
    const used = table.rows.filter(row => !isEmpty(row[step.first]) && !isEmpty(row[step.second]))
    result = chiSquare(used.map(row => row[step.first]), used.map(row => row[step.second]))
    keys = [step.first, step.second]
    names = keys.map(label)
    repeated = repeatedPerson(table, used)
  } else if (kind === 'cronbach') {
    keys = [...new Set((step.columns || []).filter(Boolean))]
    if (keys.length < 2) return fail('choose_two_columns')
    for (const key of keys) {
      const problem = needColumn(table, key, { number: true })
      if (problem) return problem
    }
    const used = table.rows.filter(row => keys.every(key => toNumber(row[key]) !== null))
    result = cronbach(keys.map(key => ({ name: label(key), values: used.map(row => row[key]) })))
    names = keys.map(label)
    repeated = repeatedPerson(table, used)
  } else if (kind === 'onesample') {
    const value = needColumn(table, step.value, { number: true })
    if (value) return value
    const mu = isEmpty(step.mu) ? 0 : toNumber(step.mu)
    if (mu === null) return fail('enter_value')
    const used = table.rows.filter(row => toNumber(row[step.value]) !== null)
    result = oneSampleTest(used.map(row => row[step.value]), mu)
    keys = [step.value]
    names = keys.map(label)
    repeated = repeatedPerson(table, used)
  } else {
    const value = needColumn(table, step.value, { number: true })
    if (value) return value
    const group = needColumn(table, step.group)
    if (group) return group
    if (step.group === step.value) return fail('choose_two_columns')
    const groups = testGroups(table, step)
    const rowsOf = (name) => table.rows.filter(row => !isEmpty(row[step.group]) && String(row[step.group]) === name && toNumber(row[step.value]) !== null)
    let sides
    if (kind === 'anova') {
      if (groups.length < 2) return fail('test_one_group', { n: groups.length })
      sides = groups.map(rowsOf)
      result = anovaTest(groups.map((name, i) => ({ name, values: sides[i].map(row => row[step.value]) })))
      names = groups
    } else {
      const chosen = [step.a, step.b].map(name => (isEmpty(name) ? '' : String(name)))
      let pair = chosen
      if (!chosen[0] && !chosen[1]) {
        if (groups.length !== 2) return fail('test_choose_groups', { n: groups.length })
        pair = groups
      } else if (!chosen[0] || !chosen[1] || chosen[0] === chosen[1]) {
        return fail('test_choose_groups', { n: groups.length })
      }
      const gone = pair.find(name => !groups.includes(name))
      if (gone !== undefined) return fail('test_group_gone', { value: gone })
      sides = pair.map(rowsOf)
      result = (kind === 'welch' ? welchTest : mannWhitney)(sides[0].map(row => row[step.value]), sides[1].map(row => row[step.value]))
      names = pair
    }
    repeated = sides.some(rows => repeatedPerson(table, rows))
  }
  if (result.error) return result
  const test = { ...result.test, names, keys, repeated }
  const warnings = []
  if (test.repeated) warnings.push({ code: 'test_repeated', params: {} })
  const smallest = Math.min(test.n1, test.n2 ?? test.n1)
  if (smallest < SMALL_SAMPLE) warnings.push({ code: 'test_small', params: { n: smallest } })
  if (['mannwhitney', 'wilcoxon'].includes(kind) && !test.exact) warnings.push({ code: 'test_ties', params: {} })
  if (kind === 'wilcoxon' && test.used < test.n1) warnings.push({ code: 'test_zero_differences', params: { n: test.n1 - test.used } })
  if (kind === 'chi2' && test.min_expected < 5) warnings.push({ code: 'chi2_expected', params: { value: Math.round(test.min_expected * 10) / 10 } })
  if (kind === 'anova' && test.sides.length > 2 && test.p < 0.05) warnings.push({ code: 'anova_which', params: {} })
  return { table, test, warnings }
}

export function testTables (test, names = {}) {
  const look = (name) => ({ key: name, label: name, labelKey: `builder.stats.${name}`, type: 'number', ...NUMBER_LOOK[name] })
  const side = { key: 'name', label: names.side || 'group', type: 'text' }
  const nameOf = (i, fallback) => test.names?.[i] ?? fallback
  const one = (keys, values) => ({ columns: keys.map(look), rows: [values] })
  if (test.kind === 'anova') {
    return {
      sides: { columns: [side, look('n'), look('mean'), look('sd')], rows: test.sides.map((row, i) => ({ ...row, name: nameOf(i, row.name) })) },
      result: one(['f', 'df1', 'df2', 'p', 'eta2'], { f: test.f, df1: test.df1, df2: test.df2, p: test.p, eta2: test.eta2 })
    }
  }
  if (test.kind === 'chi2') {
    const columns = [side, ...test.columns.map((name, c) => ({ key: `c${c}`, label: name, type: 'number' })),
      { key: 'total', label: 'total', labelKey: 'builder.stats.total', type: 'number' }]
    const rows = test.rows.map((name, r) => ({ name, ...Object.fromEntries(test.counts[r].map((count, c) => [`c${c}`, count])),
      total: test.counts[r].reduce((sum, count) => sum + count, 0) }))
    return { sides: { columns, rows }, result: one(['chi2', 'df', 'p', 'v', 'n'], { chi2: test.chi2, df: test.df, p: test.p, v: test.v, n: test.n }) }
  }
  if (test.kind === 'cronbach') {
    return {
      sides: { columns: [side, look('r_it'), look('alpha_without')], rows: test.sides.map((row, i) => ({ ...row, name: nameOf(i, row.name) })) },
      result: one(['alpha', 'items', 'n'], { alpha: test.alpha, items: test.items, n: test.n })
    }
  }
  if (test.kind === 'onesample') {
    return {
      sides: { columns: [side, look('n'), look('mean'), look('sd')], rows: [{ name: nameOf(0, ''), n: test.n1, mean: test.mean1, sd: test.sd1 }] },
      result: one(['mu', 'difference', 'ci_low', 'ci_high', 't', 'df', 'p', 'd'],
        { mu: test.mu, difference: test.difference, ci_low: test.low, ci_high: test.high, t: test.t, df: test.df, p: test.p, d: test.d })
    }
  }
  const ranks = ['mannwhitney', 'wilcoxon'].includes(test.kind)
  const sides = {
    columns: [side, look('n'), ...(ranks ? [look('median')] : []), look('mean'), look('sd')],
    rows: [1, 2].map(i => ({ name: nameOf(i - 1, ''), n: test[`n${i}`], ...(ranks ? { median: test[`median${i}`] } : {}), mean: test[`mean${i}`], sd: test[`sd${i}`] }))
  }
  if (test.kind === 'mannwhitney') return { sides, result: one(['u', 'p', 'rb'], { u: test.u, p: test.p, rb: test.rb }) }
  if (test.kind === 'wilcoxon') return { sides, result: one(['w', 'n_used', 'p', 'rb'], { w: test.w, n_used: test.used, p: test.p, rb: test.rb }) }
  const effect = test.kind === 'paired' ? 'dz' : 'd'
  return { sides, result: one(['difference', 'ci_low', 'ci_high', 't', 'df', 'p', effect],
    { difference: test.difference, ci_low: test.low, ci_high: test.high, t: test.t, df: test.df, p: test.p, [effect]: test.d }) }
}

export function effectSize (d) {
  const size = Math.abs(Number(d))
  if (!Number.isFinite(size)) return null
  return size < 0.2 ? 'tiny' : size < 0.5 ? 'small' : size < 0.8 ? 'medium' : 'large'
}

function gammaQ (a, x) {
  if (!(x > 0)) return 1
  const front = Math.exp(-x + a * Math.log(x) - lnGamma(a))
  if (x < a + 1) {
    let term = 1 / a
    let sum = term
    for (let n = 1; n < 1000; n++) {
      term *= x / (a + n)
      sum += term
      if (Math.abs(term) < Math.abs(sum) * 1e-16) break
    }
    return Math.max(0, 1 - sum * front)
  }
  const tiny = 1e-300
  let b = x + 1 - a
  let c = 1 / tiny
  let d = 1 / b
  let h = d
  for (let i = 1; i < 1000; i++) {
    const an = -i * (i - a)
    b += 2
    d = an * d + b
    if (Math.abs(d) < tiny) d = tiny
    c = b + an / c
    if (Math.abs(c) < tiny) c = tiny
    d = 1 / d
    const delta = d * c
    h *= delta
    if (Math.abs(delta - 1) < 1e-16) break
  }
  return front * h
}
export const chi2Upper = (x, df) => (df > 0 && x >= 0 ? gammaQ(df / 2, x / 2) : null)
export const normalTwoSided = (z) => (Number.isFinite(z) ? gammaQ(0.5, z * z / 2) : null)
export const fUpper = (f, d1, d2) => (f >= 0 && d1 > 0 && d2 > 0 ? betaInc(d2 / (d2 + d1 * f), d2 / 2, d1 / 2) : null)

const pairsOf = (xs, ys) => {
  const x = []
  const y = []
  for (let i = 0; i < Math.min(xs.length, ys.length); i++) {
    const a = toNumber(xs[i])
    const b = toNumber(ys[i])
    if (a !== null && b !== null) { x.push(a); y.push(b) }
  }
  return { x, y }
}

export function spearman (xs, ys) {
  const { x, y } = pairsOf(xs, ys)
  if (x.length < 3) return { n: x.length, rho: null, p: null }
  const result = pearson(ranksOf(x), ranksOf(y))
  return { n: x.length, rho: result.r, p: result.p }
}

function kendallExact (n, c) {
  let probabilities = [1]
  for (let j = 2; j <= n; j++) {
    const next = new Array(probabilities.length + j - 1).fill(0)
    for (let k = 0; k < next.length; k++) {
      let sum = 0
      for (let i = 0; i < j && i <= k; i++) if (k - i < probabilities.length) sum += probabilities[k - i]
      next[k] = sum / j
    }
    probabilities = next
  }
  let p = 0
  for (let k = 0; k <= c && k < probabilities.length; k++) p += probabilities[k]
  return Math.min(1, 2 * p)
}

export function kendall (xs, ys) {
  const { x, y } = pairsOf(xs, ys)
  const n = x.length
  if (n < 3) return { n, tau: null, p: null, exact: false }
  let concordant = 0
  let discordant = 0
  for (let i = 0; i < n; i++) {
    for (let j = i + 1; j < n; j++) {
      const sign = Math.sign(x[i] - x[j]) * Math.sign(y[i] - y[j])
      if (sign > 0) concordant += 1
      else if (sign < 0) discordant += 1
    }
  }
  const sums = (numbers) => {
    const sizes = tieSizes(numbers)
    return { pairs: sizes.reduce((sum, t) => sum + t * (t - 1) / 2, 0), a: sizes.reduce((sum, t) => sum + t * (t - 1) * (t - 2), 0),
      b: sizes.reduce((sum, t) => sum + t * (t - 1) * (2 * t + 5), 0) }
  }
  const tx = sums(x)
  const ty = sums(y)
  const total = n * (n - 1) / 2
  if (tx.pairs === total || ty.pairs === total) return { n, tau: null, p: null, exact: false }
  const s = concordant - discordant
  const tau = s / Math.sqrt((total - tx.pairs) * (total - ty.pairs))
  if (!tx.pairs && !ty.pairs && n < 50) return { n, tau, p: kendallExact(n, Math.min(discordant, total - discordant)), exact: true }
  const m = n * (n - 1)
  const variance = (m * (2 * n + 5) - tx.b - ty.b) / 18 + (2 * tx.pairs * ty.pairs) / m + (tx.a * ty.a) / (9 * m * (n - 2))
  return { n, tau, p: normalTwoSided(s / Math.sqrt(variance)), exact: false }
}

export function oneSampleTest (values, mu = 0) {
  const x = numbersOf(values)
  const n = x.length
  if (n < 2) return fail('test_too_few', { n })
  const mean = meanOf(x)
  const variance = varianceOf(x, mean)
  if (!(variance > 0)) return fail('test_no_spread')
  const sd = Math.sqrt(variance)
  const se = sd / Math.sqrt(n)
  const difference = mean - mu
  const reach = tCritical(n - 1) * se
  return { test: { kind: 'onesample', n1: n, mean1: mean, sd1: sd, mu, difference, low: difference - reach, high: difference + reach,
    t: difference / se, df: n - 1, p: tTwoSided(difference / se, n - 1), d: difference / sd } }
}

function mannWhitneyCounts (m, n) {
  let previous = Array.from({ length: n + 1 }, () => [1])
  for (let i = 1; i <= m; i++) {
    const row = [[1]]
    for (let j = 1; j <= n; j++) {
      const counts = new Array(i * j + 1).fill(0)
      const above = previous[j]
      const left = row[j - 1]
      for (let u = 0; u < counts.length; u++) counts[u] = (u >= j && u - j < above.length ? above[u - j] : 0) + (u < left.length ? left[u] : 0)
      row.push(counts)
    }
    previous = row
  }
  return previous[n]
}
const twoSidedFromCounts = (counts, at) => {
  const total = counts.reduce((sum, c) => sum + c, 0)
  let lower = 0
  let upper = 0
  counts.forEach((c, value) => {
    if (value <= at) lower += c
    if (value >= at) upper += c
  })
  return Math.min(1, 2 * Math.min(lower, upper) / total)
}

export function mannWhitney (a, b) {
  const x = numbersOf(a)
  const y = numbersOf(b)
  if (x.length < 2 || y.length < 2) return fail('test_too_few', { n: Math.min(x.length, y.length) })
  const n1 = x.length
  const n2 = y.length
  const all = [...x, ...y]
  const ranks = ranksOf(all)
  const u = ranks.slice(0, n1).reduce((sum, rank) => sum + rank, 0) - n1 * (n1 + 1) / 2
  const ties = tieSizes(all)
  if (ties.length === 1 && ties[0] === all.length) return fail('test_no_spread')
  const exact = !ties.length && n1 < 50 && n2 < 50
  let p
  if (exact) p = twoSidedFromCounts(mannWhitneyCounts(n1, n2), u)
  else {
    const total = n1 + n2
    const sigma = Math.sqrt(n1 * n2 / 12 * (total + 1 - ties.reduce((sum, t) => sum + t ** 3 - t, 0) / (total * (total - 1))))
    p = normalTwoSided(Math.max(0, Math.abs(u - n1 * n2 / 2) - 0.5) / sigma)
  }
  const m1 = describe(x)
  const m2 = describe(y)
  return { test: { kind: 'mannwhitney', n1, mean1: m1.mean, sd1: m1.sd, median1: m1.median, n2, mean2: m2.mean, sd2: m2.sd, median2: m2.median,
    u, p, exact, rb: 2 * u / (n1 * n2) - 1 } }
}

export function wilcoxonTest (first, second) {
  const { x, y } = pairsOf(first, second)
  const all = x.map((value, i) => value - y[i])
  const differences = all.filter(d => d !== 0)
  const n = differences.length
  if (n < 2) return all.length >= 2 ? fail('test_no_spread') : fail('test_too_few', { n: all.length })
  const sizes = differences.map(Math.abs)
  const ranks = ranksOf(sizes)
  const plus = ranks.reduce((sum, rank, i) => sum + (differences[i] > 0 ? rank : 0), 0)
  const minus = n * (n + 1) / 2 - plus
  const ties = tieSizes(sizes)
  const exact = !ties.length && n === all.length && n < 50
  let p
  if (exact) {
    const counts = new Array(n * (n + 1) / 2 + 1).fill(0)
    counts[0] = 1
    for (let k = 1; k <= n; k++) for (let s = counts.length - 1; s >= k; s--) counts[s] += counts[s - k]
    p = twoSidedFromCounts(counts, plus)
  } else {
    const sigma = Math.sqrt(n * (n + 1) * (2 * n + 1) / 24 - ties.reduce((sum, t) => sum + t ** 3 - t, 0) / 48)
    p = normalTwoSided(Math.max(0, Math.abs(plus - n * (n + 1) / 4) - 0.5) / sigma)
  }
  const m1 = describe(x)
  const m2 = describe(y)
  return { test: { kind: 'wilcoxon', n1: x.length, mean1: m1.mean, sd1: m1.sd, median1: m1.median, n2: y.length, mean2: m2.mean, sd2: m2.sd,
    median2: m2.median, w: plus, used: n, p, exact, rb: (plus - minus) / (plus + minus) } }
}

export function anovaTest (groups) {
  const sides = groups.map(group => ({ name: group.name, values: numbersOf(group.values) })).filter(side => side.values.length)
  if (sides.length < 2) return fail('test_choose_groups', { n: sides.length })
  const small = Math.min(...sides.map(side => side.values.length))
  if (small < 2) return fail('test_too_few', { n: small })
  const total = sides.reduce((sum, side) => sum + side.values.length, 0)
  const grand = sides.reduce((sum, side) => sum + side.values.reduce((s, v) => s + v, 0), 0) / total
  let between = 0
  let within = 0
  const rows = sides.map(side => {
    const mean = meanOf(side.values)
    between += side.values.length * (mean - grand) ** 2
    within += side.values.reduce((sum, v) => sum + (v - mean) ** 2, 0)
    return { name: side.name, n: side.values.length, mean, sd: Math.sqrt(varianceOf(side.values, mean)) }
  })
  if (!(within > 0)) return fail('test_no_spread')
  const df1 = sides.length - 1
  const df2 = total - sides.length
  const f = (between / df1) / (within / df2)
  return { test: { kind: 'anova', sides: rows, f, df1, df2, p: fUpper(f, df1, df2), eta2: between / (between + within), n1: small, n2: small } }
}

export function chiSquare (firsts, seconds) {
  const rowNames = []
  const columnNames = []
  const pairs = []
  for (let i = 0; i < Math.min(firsts.length, seconds.length); i++) {
    if (isEmpty(firsts[i]) || isEmpty(seconds[i])) continue
    const a = String(firsts[i])
    const b = String(seconds[i])
    if (!rowNames.includes(a)) rowNames.push(a)
    if (!columnNames.includes(b)) columnNames.push(b)
    pairs.push([rowNames.indexOf(a), columnNames.indexOf(b)])
  }
  if (rowNames.length < 2 || columnNames.length < 2) return fail('test_one_category')
  const counts = rowNames.map(() => columnNames.map(() => 0))
  for (const [r, c] of pairs) counts[r][c] += 1
  const n = pairs.length
  const rowSums = counts.map(row => row.reduce((sum, c) => sum + c, 0))
  const columnSums = columnNames.map((unused, c) => counts.reduce((sum, row) => sum + row[c], 0))
  const yates = rowNames.length === 2 && columnNames.length === 2
  let plain = 0
  let corrected = 0
  let smallest = Infinity
  counts.forEach((row, r) => row.forEach((observed, c) => {
    const expected = rowSums[r] * columnSums[c] / n
    smallest = Math.min(smallest, expected)
    plain += (observed - expected) ** 2 / expected
    corrected += Math.max(0, Math.abs(observed - expected) - 0.5) ** 2 / expected
  }))
  const chi2 = yates ? corrected : plain
  const df = (rowNames.length - 1) * (columnNames.length - 1)
  return { test: { kind: 'chi2', chi2, df, p: chi2Upper(chi2, df), v: Math.sqrt(plain / (n * Math.min(rowNames.length - 1, columnNames.length - 1))),
    n, yates, min_expected: smallest, rows: rowNames, columns: columnNames, counts, n1: n, n2: n } }
}

export function cronbach (items) {
  const k = items.length
  if (k < 2) return fail('choose_two_columns')
  const length = Math.min(...items.map(item => item.values.length))
  const complete = []
  for (let i = 0; i < length; i++) {
    const row = items.map(item => toNumber(item.values[i]))
    if (row.every(value => value !== null)) complete.push(row)
  }
  const n = complete.length
  if (n < 3) return fail('cronbach_too_few', { n })
  const alphaOf = (columns) => {
    const totals = complete.map(row => columns.reduce((sum, c) => sum + row[c], 0))
    const totalVariance = varianceOf(totals)
    if (!(totalVariance > 0)) return null
    const itemVariance = columns.reduce((sum, c) => sum + varianceOf(complete.map(row => row[c])), 0)
    return columns.length / (columns.length - 1) * (1 - itemVariance / totalVariance)
  }
  const every = items.map((unused, c) => c)
  const alpha = alphaOf(every)
  if (alpha === null) return fail('test_no_spread')
  const rows = items.map((item, c) => {
    const others = every.filter(other => other !== c)
    const rest = complete.map(row => others.reduce((sum, other) => sum + row[other], 0))
    return { name: item.name, r_it: pearson(complete.map(row => row[c]), rest).r, alpha_without: k > 2 ? alphaOf(others) : null }
  })
  return { test: { kind: 'cronbach', alpha, items: k, n, sides: rows, n1: n, n2: n } }
}

export function effectWord (measure, value) {
  const size = Math.abs(Number(value))
  if (!Number.isFinite(size)) return null
  const limits = { d: [0.2, 0.5, 0.8], r: [0.1, 0.3, 0.5], eta2: [0.01, 0.06, 0.14] }[measure] || [0.2, 0.5, 0.8]
  return size < limits[0] ? 'tiny' : size < limits[1] ? 'small' : size < limits[2] ? 'medium' : 'large'
}
export const alphaWord = (alpha) => (!Number.isFinite(Number(alpha)) ? null : alpha >= 0.9 ? 'excellent' : alpha >= 0.8 ? 'good' : alpha >= 0.7 ? 'acceptable'
  : alpha >= 0.6 ? 'questionable' : 'poor')

export function meansData (table, step) {
  const label = (value) => (isEmpty(value) ? '-' : String(value))
  const labels = []
  const series = []
  const cells = new Map()
  for (const row of table.rows) {
    const y = toNumber(row[step.y])
    if (y === null) continue
    const x = label(row[step.x])
    const s = step.series ? label(row[step.series]) : ''
    if (!labels.includes(x)) labels.push(x)
    if (!series.includes(s)) series.push(s)
    const id = JSON.stringify([x, s])
    if (!cells.has(id)) cells.set(id, { x, series: s, values: [] })
    cells.get(id).values.push(y)
  }
  const interval = step.error === 'ci'
  const boxes = []
  for (const x of labels) {
    for (const s of series) {
      const values = cells.get(JSON.stringify([x, s]))?.values
      if (!values) continue
      const n = values.length
      const mean = meanOf(values)
      const sd = n > 1 ? Math.sqrt(varianceOf(values, mean)) : null
      const se = sd === null ? null : sd / Math.sqrt(n)
      const reach = se === null ? 0 : interval ? tCritical(n - 1) * se : se
      boxes.push({ x, series: s, n, mean, sd, se, low: mean - reach, high: mean + reach })
    }
  }
  return { kind: 'means', error: interval ? 'ci' : 'se', labels, series, boxes }
}

export function meansTable (chart, names = {}) {
  const withSeries = chart.series.length > 1 || chart.series[0] !== ''
  const stats = ['n', 'mean', 'sd', 'se', 'bar_low', 'bar_high']
  const columns = [{ key: 'x', label: names.x || 'x', type: 'text' }, ...(withSeries ? [{ key: 'series', label: names.series || 'series', type: 'text' }] : []),
    ...stats.map(name => ({ key: name, label: name, labelKey: `builder.stats.${name}`, type: 'number', ...NUMBER_LOOK[name] }))]
  return { columns, rows: chart.boxes.map(box => ({ x: box.x, series: box.series, n: box.n, mean: box.mean, sd: box.sd, se: box.se, bar_low: box.low, bar_high: box.high })) }
}

export function histogramData (table, step) {
  const numbers = numbersOf(table.rows.map(row => row[step.y]))
  if (!numbers.length) return { kind: 'hist', labels: [], datasets: [], edges: [], n: 0 }
  const low = Math.min(...numbers)
  const high = Math.max(...numbers)
  let wanted = toNumber(step.bins)
  if (wanted === null || !Number.isInteger(wanted) || wanted < 2 || wanted > 50) wanted = Math.min(30, Math.max(5, Math.ceil(Math.log2(numbers.length)) + 1))
  const edges = low === high ? [low, low + 1] : niceTicks(low, high, wanted)
  const counts = new Array(edges.length - 1).fill(0)
  for (const value of numbers) {
    let i = edges.length - 2
    while (i > 0 && value < edges[i]) i--
    counts[i] += 1
  }
  const tidy = (value) => String(Number(value.toPrecision(6)))
  const labels = counts.map((unused, i) => `${tidy(edges[i])} … ${tidy(edges[i + 1])}`)
  return { kind: 'hist', labels, datasets: [{ label: '', data: counts }], edges, n: numbers.length }
}

export function quantile (sorted, p) {
  if (!sorted.length) return null
  const position = (sorted.length - 1) * p
  const low = Math.floor(position)
  const high = Math.ceil(position)
  return sorted[low] + (sorted[high] - sorted[low]) * (position - low)
}

export function boxStats (values) {
  const numbers = values.map(toNumber).filter(n => n !== null).sort((a, b) => a - b)
  if (!numbers.length) return null
  const q1 = quantile(numbers, 0.25)
  const median = quantile(numbers, 0.5)
  const q3 = quantile(numbers, 0.75)
  const reach = 1.5 * (q3 - q1)
  const inside = numbers.filter(n => n >= q1 - reach && n <= q3 + reach)
  const low = inside[0]
  const high = inside[inside.length - 1]
  return { n: numbers.length, min: numbers[0], q1, median, q3, max: numbers[numbers.length - 1], low, high,
    outliers: numbers.filter(n => n < low || n > high), mean: numbers.reduce((sum, x) => sum + x, 0) / numbers.length }
}

export function boxData (table, step) {
  const label = (value) => (isEmpty(value) ? '-' : String(value))
  const labels = []
  const series = []
  const groups = new Map()
  for (const row of table.rows) {
    const y = toNumber(row[step.y])
    if (y === null) continue
    const x = label(row[step.x])
    const s = step.series ? label(row[step.series]) : ''
    if (!labels.includes(x)) labels.push(x)
    if (!series.includes(s)) series.push(s)
    const id = `${x}\u0000${s}`
    if (!groups.has(id)) groups.set(id, [])
    groups.get(id).push(y)
  }
  const boxes = []
  for (const x of labels) {
    for (const s of series) {
      const values = groups.get(`${x}\u0000${s}`)
      if (values) boxes.push({ x, series: s, ...boxStats(values) })
    }
  }
  return { kind: 'box', labels, series, boxes }
}

export function boxTable (chart, names = {}) {
  const withSeries = chart.series.some(s => s !== '')
  const stats = ['n', 'min', 'q1', 'median', 'q3', 'max']
  const columns = [{ key: 'x', label: names.x || 'x', type: 'text' }, ...(withSeries ? [{ key: 'series', label: names.series || 'series', type: 'text' }] : []),
    ...stats.map(name => ({ key: name, label: name, labelKey: `builder.stats.${name}`, type: 'number' })),
    { key: 'outliers', label: 'outliers', labelKey: 'builder.stats.outliers', type: 'number' }]
  return { columns, rows: chart.boxes.map(box => ({ ...Object.fromEntries(['x', 'series', ...stats].map(key => [key, box[key]])), outliers: box.outliers.length })) }
}

export function niceTicks (low, high, count = 5) {
  if (!Number.isFinite(low) || !Number.isFinite(high)) return [0, 1]
  if (low === high) { low -= 1; high += 1 }
  const rough = (high - low) / Math.max(1, count)
  const power = 10 ** Math.floor(Math.log10(rough))
  const step = [1, 2, 5, 10].map(m => m * power).find(size => size >= rough)
  const first = Math.floor(low / step) * step
  const ticks = []
  for (let value = first; value < high + step * 0.999; value += step) ticks.push(Math.round(value / step) * step)
  return ticks.map(value => Number(value.toPrecision(12)))
}

const joinValue = (value) => {
  if (isEmpty(value)) return ''
  const number = toNumber(value)
  return number !== null ? `#${number}` : `=${String(value).trim().toLowerCase()}`
}

export function defaultJoinKeys (left, right) {
  for (const key of ['session_id', 'subject']) {
    if (columnOf(left, key) && columnOf(right, key)) return [{ left: key, right: key }]
  }
  return []
}

export const joinColumnKey = (step, key) => `j_${step.id}_${key}`

export function joinOffered (left, right, on) {
  const used = new Set((on || []).map(pair => pair.right))
  const shared = (column) => Boolean(column.labelKey) && Boolean(columnOf(left, column.key)?.labelKey)
  return right.columns.filter(column => !used.has(column.key) && !shared(column))
}

export function joinTables (left, right, step) {
  const pairs = ((step.on || []).filter(pair => pair && (pair.left || pair.right)).slice(0, MAX_JOIN_KEYS))
  const on = pairs.length ? pairs : defaultJoinKeys(left, right)
  if (!on.length) return fail('join_choose_keys')
  for (const pair of on) {
    if (!pair.left || !pair.right) return fail('join_choose_keys')
    if (!columnOf(left, pair.left)) return fail('column_gone', { key: pair.left })
    if (!columnOf(right, pair.right)) return fail('join_right_gone', { key: pair.right })
  }
  const keyOf = (row, side) => JSON.stringify(on.map(pair => joinValue(row[pair[side]])))
  const blank = JSON.stringify(on.map(() => ''))
  const index = new Map()
  const doubled = new Set()
  for (const row of right.rows) {
    const key = keyOf(row, 'right')
    if (key === blank) continue
    if (index.has(key)) doubled.add(key)
    else index.set(key, row)
  }
  const offered = joinOffered(left, right, on)
  const wanted = (step.take || []).filter(key => offered.some(column => column.key === key))
  const taken = wanted.length ? offered.filter(column => wanted.includes(column.key)) : offered
  if (!taken.length) return fail('join_no_columns')
  const names = new Set(left.columns.map(column => column.label))
  const added = taken.map(column => ({ ...column, key: joinColumnKey(step, column.key), source: column.key,
    ...(column.labelKey || !names.has(column.label) ? {} : { label: `${column.label} (2)` }) }))
  const rows = []
  let matched = 0
  for (const row of left.rows) {
    const key = keyOf(row, 'left')
    if (doubled.has(key)) {
      return fail('join_many', { value: on.map(pair => (isEmpty(row[pair.left]) ? '-' : String(row[pair.left]))).join(' · ') })
    }
    const partner = key === blank ? null : index.get(key)
    if (partner) matched += 1
    else if (step.how === 'inner') continue
    rows.push({ ...row, ...Object.fromEntries(added.map(column => [column.key, partner ? partner[column.source] ?? null : null])) })
  }
  const columns = [...left.columns.filter(column => !added.some(a => a.key === column.key)), ...added.map(({ source, ...column }) => column)]
  return { table: { columns, rows }, warnings: left.rows.length ? [{ code: 'join_matched', params: { matched, total: left.rows.length } }] : [] }
}

export function chartData (table, step) {
  const label = (value) => (isEmpty(value) ? '-' : String(value))
  const labels = []
  const series = []
  const sums = new Map()
  for (const row of table.rows) {
    const y = toNumber(row[step.y])
    if (y === null) continue
    const x = label(row[step.x])
    const s = step.series ? label(row[step.series]) : ''
    if (!labels.includes(x)) labels.push(x)
    if (!series.includes(s)) series.push(s)
    const id = `${x}\u0000${s}`
    const entry = sums.get(id) || { sum: 0, n: 0 }
    entry.sum += y
    entry.n += 1
    sums.set(id, entry)
  }
  const datasets = series.map(s => ({
    label: s,
    data: labels.map(x => {
      const entry = sums.get(`${x}\u0000${s}`)
      return entry ? entry.sum / entry.n : null
    })
  }))
  return { labels, datasets }
}

const RUNNERS = { filter: runFilter, columns: runColumns, compute: runCompute, reshape: runReshape, summarize: runSummarize, sort: runSort, chart: runChart,
  test: runTest }

export function applyStep (table, step, context = {}) {
  const run = RUNNERS[step?.type]
  if (!run) return fail('unknown_block')
  try {
    return run(table, step, context)
  } catch (error) {
    return fail('unexpected', { message: String(error?.message || error) })
  }
}

export function runSteps (source, steps, runners = null) {
  const addonRunner = typeof runners === 'function' ? runners : runners?.addon || null
  const joinRunner = typeof runners === 'function' ? null : runners?.join || null
  const context = { labelOf: typeof runners === 'function' ? null : runners?.label || null }
  const results = []
  let table = source
  steps.forEach((step, index) => {
    if (index === 0) {
      results.push(source ? { table: source } : { skipped: true })
      return
    }
    if (!table) {
      results.push({ skipped: true })
      return
    }
    const result = step.type === 'addon'
      ? (addonRunner ? addonRunner(step, table) : fail('addon_missing'))
      : step.type === 'join'
        ? (joinRunner ? joinRunner(step, table) : fail('join_no_source'))
        : applyStep(table, step, context)
    results.push(result)
    table = result.error || result.pending ? null : result.table
  })
  const tests = results.filter(result => result.test).length
  if (tests > 1) {
    for (const result of results) {
      if (result.test) result.warnings = [...(result.warnings || []), { code: 'test_many', params: { n: tests } }]
    }
  }
  return results
}

export function lastTable (results) {
  for (let i = results.length - 1; i >= 0; i--) {
    if (results[i]?.table) return results[i].table
  }
  return null
}

const PRACTICE = {
  stress_before: [7, 5, 5, 6, 5, 5, 6, 5, 7, 4, 7, 5, 5, 4, 6, 6, 6, 5, 6, 9],
  stress_after: [5, 2, 4, 4, 3, 3, 3, 1, 4, 2, 6, 5, 6, 3, 7, 7, 7, 6, 7, 10],
  tired: [4, 4, 4, 4, 4, 1, 2, 3, 4, 1, 4, 3, 3, 3, 4, 2, 4, 3, 2, 3],
  pulse_rest: [68.0, 74.3, 72.4, 72.3, 77.7, 60.8, 64.2, 60.1, 67.4, 74.0, 67.9, 71.0, 56.5, 68.9, 62.6, 78.7, 73.3, 73.7, 67.7, 71.7],
  pulse_task: [74.5, 74.3, 78.3, 73.6, 75.1, 60.1, 67.4, 59.5, 66.7, 68.3, 74.9, 76.4, 64.4, 72.9, 76.2, 89.3, 85.2, 78.4, 74.1, 88.4]
}
const PRACTICE_COLUMNS = { answers: ['stress_before', 'stress_after', 'tired'], pulse: ['pulse_rest', 'pulse_task'] }

const REST_ALPHA = [[0.17, 0.184, 0.25, 0.275], [0.184, 0.201, 0.279, 0.31], [0.134, 0.137, 0.223, 0.241], [0.233, 0.233, 0.308, 0.313],
  [0.215, 0.205, 0.187, 0.215], [0.187, 0.188, 0.339, 0.303], [0.21, 0.217, 0.291, 0.281], [0.193, 0.213, 0.213, 0.218],
  [0.177, 0.184, 0.267, 0.245], [0.17, 0.17, 0.178, 0.173], [0.204, 0.231, 0.294, 0.304], [0.193, 0.21, 0.278, 0.291]]
const STIMULI = [
  [0.31, [4, 7, 3, 0.3], [0, 9, 1, 0.326], [3, 3, 5, 0.292], [2, 6, 4, 0.303], [1, 7, 2, 0.321]],
  [0.186, [1, 8, 1, 0.207], [0, 1, 5, 0.164], [2, 6, 2, 0.187], [4, 8, 3, 0.17], [3, 5, 4, 0.168]],
  [0.206, [1, 6, 3, 0.207], [4, 7, 2, 0.227], [0, 4, 4, 0.179], [3, 4, 5, 0.189], [2, 9, 1, 0.218]],
  [0.238, [4, 5, 4, 0.222], [1, 8, 2, 0.243], [3, 7, 3, 0.222], [2, 10, 1, 0.244], [0, 2, 5, 0.237]],
  [0.202, [3, 10, 1, 0.226], [0, 4, 5, 0.191], [4, 6, 2, 0.22], [1, 5, 3, 0.204], [2, 3, 4, 0.188]],
  [0.228, [1, 7, 3, 0.234], [3, 3, 5, 0.239], [2, 6, 2, 0.239], [4, 3, 4, 0.229], [0, 8, 1, 0.244]],
  [0.252, [1, 8, 2, 0.241], [2, 6, 3, 0.263], [3, 4, 4, 0.245], [4, 4, 5, 0.245], [0, 10, 1, 0.252]],
  [0.263, [0, 8, 2, 0.266], [1, 10, 1, 0.265], [3, 3, 3, 0.265], [4, 3, 5, 0.26], [2, 4, 4, 0.267]],
  [0.223, [2, 8, 2, 0.227], [0, 6, 3, 0.23], [3, 5, 4, 0.231], [1, 9, 1, 0.214], [4, 3, 5, 0.229]],
  [0.255, [4, 9, 1, 0.238], [0, 2, 5, 0.254], [1, 6, 3, 0.246], [2, 8, 2, 0.236], [3, 4, 4, 0.256]]
]
const DEMO = {
  sex: 'wmmwmmmwmwmwwmwmmwwmwmwwwmwmmm',
  coffee: 'njnnjjjjjnjnjjjjjnnjnjjjnnnjjn',
  age: [25, 28, 21, 25, 29, 30, 31, 21, 28, 21, 31, 27, 19, 22, 30, 34, null, 20, 31, 22, 32, 29, 34, 30, 30, 25, 24, 19, 29, 28],
  q1: [5, 4, 4, 5, 3, 4, 3, 3, 4, 3, 5, 4, 5, 5, 4, 5, 3, 4, 4, 3, 3, 3, 4, 1, 4, 4, 3, 3, 3, 3],
  q2: [5, 4, 5, 4, 3, 4, 4, 4, 3, 3, 3, 3, 4, 3, 3, 4, 3, 3, 5, 4, 1, 4, 3, 2, 4, 4, 3, 3, 3, 2],
  q3: [1, 2, 1, 1, 3, 2, 3, 2, 2, 4, 3, 2, 2, 3, 3, 2, 2, 3, 3, 3, 5, 1, 2, 3, 3, 1, 4, 2, 4, 3],
  q4: [5, 4, 5, 4, 4, 4, 4, null, 4, 3, 4, 3, 4, 4, 5, 3, 4, 3, 4, 4, 2, 4, 3, 3, 3, 3, 3, 3, 3, 3],
  q5: [4, 3, 5, 5, 4, 4, 4, 4, 5, 3, 3, 4, 3, 4, 3, 3, 4, 4, 4, 3, 1, 3, 4, 2, 4, 4, 3, 3, 3, 3],
  sleep: [8.0, 7.1, 8.6, 7.3, 7.0, 7.3, 7.6, 7.1, 6.6, 7.6, 6.8, 8.4, 7.1, 7.2, 7.4, 6.8, 6.9, 6.5, 7.1, 6.2, 6.5, 7.5, 5.7, 5.6, 8.0, 6.5, 6.3, 6.1, 5.6, 6.2],
  heart_rate: [
    [67.1, 72.1, 72.2], [60.9, 71.2, 63.0], [61.2, 68.6, 65.0], [72.0, 75.5, 77.5], [64.0, 68.0, 65.9], [72.5, 83.1, 75.6],
    [63.6, 70.4, 67.7], [69.1, 75.3, 74.0], [73.6, 82.1, 76.8], [75.2, 79.9, 76.9], [70.1, 77.2, 71.4], [72.1, 82.8, 74.9],
    [64.9, 75.2, 68.3], [75.1, 83.6, 82.8], [65.2, 80.3, 69.6], [69.7, 82.1, 71.9], [62.7, 67.1, 68.9], [60.1, 69.2, 61.2],
    [74.0, 79.5, 76.6], [68.3, 80.6, 73.9], [66.4, 77.9, 69.7], [76.3, 86.4, 76.3], [59.2, 69.4, 61.6], [68.4, 74.7, 74.2],
    [63.5, 73.8, 67.8], [68.8, 78.7, 75.8], [68.5, 79.4, 73.0], [70.4, 77.8, 73.5], [71.6, 81.4, 75.0], [60.8, 70.6, 63.8]
  ],
  alpha: [
    [0.287, 0.248, 0.295], [0.214, 0.146, 0.222], [0.19, 0.158, 0.165], [0.23, 0.191, 0.23], [0.163, 0.12, 0.174], [0.244, 0.183, 0.26],
    [0.179, 0.132, 0.177], [0.231, 0.186, 0.193], [0.263, 0.22, 0.251], [0.266, 0.205, 0.269], [0.182, 0.13, 0.198], [0.22, 0.164, 0.221],
    [0.286, 0.214, 0.276], [0.262, 0.205, 0.243], [0.267, 0.198, 0.282], [0.228, 0.182, 0.205], [0.193, 0.145, 0.181], [0.252, 0.188, 0.215],
    [0.258, 0.233, 0.24], [0.213, 0.162, 0.238], [0.185, 0.12, 0.158], [0.262, 0.185, 0.252], [0.244, 0.194, 0.204], [0.221, 0.159, 0.214],
    [0.193, 0.134, 0.192], [0.231, 0.187, 0.225], [0.269, 0.205, 0.266], [0.249, 0.198, 0.226], [0.198, 0.153, 0.213], [0.253, 0.229, 0.248]
  ],
  rt: [536, 555, 561, 509, 1480, 576, 445, 492, 479, 589, 625, 555, 507, 455, 399, 465, 485, 439, 461, 393, 505, 418, 1390, 481, 469, 498, 559, 552, 546, 527],
  errors: [4, 2, 1, 4, 2, 1, 5, 3, 0, 4, 3, 0, 3, 2, 2, 2, 1, 2, 2, 1, 3, 3, 1, 2, 1, 2, 4, 4, 3, 2]
}
const person = (i) => `P${String(i + 1).padStart(2, '0')}`

function restTable (names) {
  const eyes = names.eyes?.length === 2 ? names.eyes : ['Augen auf', 'Augen zu']
  const base = (key, type) => ({ key, label: key, labelKey: `builder.columns.${key}`, type })
  const rows = REST_ALPHA.flatMap((values, i) => [0, 2, 1, 3].map((at, section) => ({
    subject: person(i), label: eyes[at < 2 ? 0 : 1], segment: section + 1, value: values[at]
  })))
  return { columns: [base('subject', 'text'), base('label', 'text'), base('segment', 'number'), base('value', 'number')], rows }
}

function stimuliTable (names) {
  const rest = names.rest || 'Ruhe'
  const songs = names.songs?.length === 5 ? names.songs : ['Lied A', 'Lied B', 'Lied C', 'Lied D', 'Lied E']
  const own = (key, type) => ({ key, label: key, labelKey: `builder.practice.columns.${key}`, type })
  const columns = [{ key: 'subject', label: 'subject', labelKey: 'builder.columns.subject', type: 'text' }, own('stimulus', 'text'), own('position', 'number'),
    own('rating', 'number'), own('rank', 'number'), own('alpha', 'number')]
  const rows = STIMULI.flatMap(([atRest, ...played], i) => [
    { subject: person(i), stimulus: rest, position: 0, rating: null, rank: null, alpha: atRest },
    ...played.map(([song, rating, rank, alpha], at) => ({ subject: person(i), stimulus: songs[song], position: at + 1, rating, rank, alpha }))
  ])
  return { columns, rows }
}

const DEMO_QUESTIONS = ['q1', 'q2', 'q3', 'q4', 'q5']

function demoTable (names) {
  const groups = names.demoGroups?.length === 3 ? names.demoGroups : ['Training', 'Entspannung', 'Kontrolle']
  const sexes = names.sexes?.length === 2 ? names.sexes : ['w', 'm']
  const yesNo = names.yesNo?.length === 2 ? names.yesNo : ['ja', 'nein']
  const base = (key, type) => ({ key, label: key, labelKey: `builder.columns.${key}`, type })
  const own = (key, type) => ({ key, label: key, labelKey: `builder.practice.columns.${key}`, type })
  const columns = [base('subject', 'text'), base('group', 'text'), own('sex', 'text'), own('age', 'number'), own('coffee', 'text'),
    ...DEMO_QUESTIONS.map(key => own(key, 'number')), own('sleep', 'number')]
  const rows = DEMO.age.map((age, i) => ({
    subject: person(i), group: groups[Math.floor(i / 10)], sex: sexes[DEMO.sex[i] === 'w' ? 0 : 1], age,
    coffee: yesNo[DEMO.coffee[i] === 'j' ? 0 : 1], ...Object.fromEntries(DEMO_QUESTIONS.map(key => [key, DEMO[key][i]])), sleep: DEMO.sleep[i]
  }))
  return { columns, rows }
}

function demoLongTable (names) {
  const conditions = names.conditions?.length === 3 ? names.conditions : ['Ruhe', 'Aufgabe', 'Erholung']
  const base = (key, type) => ({ key, label: key, labelKey: `builder.columns.${key}`, type })
  const own = (key, type) => ({ key, label: key, labelKey: `builder.practice.columns.${key}`, type })
  const columns = [base('subject', 'text'), own('condition', 'text'), own('heart_rate', 'number'), own('alpha', 'number'),
    own('rt', 'number'), own('errors', 'number')]
  const rows = DEMO.heart_rate.flatMap((rates, i) => conditions.map((condition, c) => ({
    subject: person(i), condition, heart_rate: rates[c], alpha: DEMO.alpha[i][c],
    rt: c === 1 ? DEMO.rt[i] : null, errors: c === 1 ? DEMO.errors[i] : null
  })))
  return { columns, rows }
}

export function practiceTable (name = 'answers', names = {}) {
  const which = PRACTICE_TABLES.includes(name) ? name : 'answers'
  if (which === 'rest') return restTable(names)
  if (which === 'stimuli') return stimuliTable(names)
  if (which === 'demo') return demoTable(names)
  if (which === 'demo_long') return demoLongTable(names)
  const groups = names.groups?.length === 2 ? names.groups : ['Entspannung', 'Kontrolle']
  const base = (key) => ({ key, label: key, labelKey: `builder.columns.${key}`, type: 'text' })
  const columns = [base('subject'), ...(which === 'answers' ? [base('group')] : []),
    ...PRACTICE_COLUMNS[which].map(key => ({ key, label: key, labelKey: `builder.practice.columns.${key}`, type: 'number' }))]
  const rows = PRACTICE.pulse_rest.map((unused, i) => ({
    subject: `P${String(i + 1).padStart(2, '0')}`,
    ...(which === 'answers' ? { group: groups[i < 10 ? 0 : 1] } : {}),
    ...Object.fromEntries(PRACTICE_COLUMNS[which].map(key => [key, PRACTICE[key][i]]))
  }))
  return { columns, rows }
}

export function answersTable (data) {
  const columns = (data?.columns || []).map(column => (column.base
    ? { key: column.key, label: column.key, labelKey: `builder.columns.${column.key}`, type: column.type }
    : { key: column.key, label: column.label, type: column.type, form: column.form }))
  return { columns, rows: data?.rows || [] }
}

const BIOSIGNAL_COLUMNS = [
  ['subject', 'text'], ['group', 'text'], ['phase_order', 'number'], ['phase', 'text'], ['label', 'text'],
  ['condition', 'text'], ['value', 'number'], ['segment', 'number'], ['start_s', 'number'], ['end_s', 'number'],
  ['session_id', 'number'], ['file', 'text']
]

export function biosignalTable (data) {
  const bandKeys = Array.isArray(data?.band_columns) ? data.band_columns.map(String) : []
  const known = new Map((data?.bands || []).map(band => [`band_${band.key}`, band]))
  const bandColumn = (key) => {
    const short = key.replace(/^band_/, '')
    const band = known.get(key)
    if (!data?.custom_bands && BANDS.includes(short)) return { key, label: short, labelKey: `builder.bands.${short}`, type: 'number' }
    return { key, label: band ? `${band.name || band.key} (${band.low}-${band.high} Hz)` : short, type: 'number' }
  }
  const base = (key, type) => ({ key, label: key, labelKey: `builder.columns.${key}`, type })
  const columns = BIOSIGNAL_COLUMNS.flatMap(([key, type]) => (key === 'value' && bandKeys.length ? bandKeys.map(bandColumn) : [base(key, type)]))
  const rows = (data?.rows || []).map(row => Object.fromEntries(columns.map(({ key, type }) => {
    const value = row[key]
    return [key, type === 'number' ? toNumber(value) : (value ?? '')]
  })))
  return { columns, rows }
}

export function sourceParams (step) {
  const params = { event: step.event }
  if (step.group) params.group = step.group
  if (step.page_group) params.page_group = step.page_group
  if (step.kind === 'heartrate' || step.kind === 'eeg') {
    params.stream_type = step.kind === 'eeg' ? (step.stream_type && step.stream_type !== 'HeartRate' ? step.stream_type : 'EEG') : (step.stream_type || 'HeartRate')
    params.channel = Math.max(0, Number(step.channel) || 0)
    if (step.kind === 'eeg') {
      params.measure = step.band === ALL_BANDS ? 'bands' : 'band'
      if (step.band !== ALL_BANDS) params.band = /^[a-z0-9_]{1,40}$/.test(String(step.band || '')) ? step.band : 'alpha'
      params.relative = step.relative === false ? 0 : 1
    }
    if (step.condition_question) params.condition_question = step.condition_question
    const exclude = String(step.exclude ?? '').trim().slice(0, 60)
    if (exclude) {
      const buffer = toNumber(step.exclude_buffer)
      params.exclude = exclude
      params.exclude_buffer = buffer === null ? 1 : Math.min(MAX_EXCLUDE_BUFFER, Math.max(0, buffer))
    }
  }
  return params
}

export const sourceUrl = (step) => (step.kind === 'answers' ? 'analysis/table/' : 'analysis/biosignals/')

export function tableToCsv (table, labelOf = (column) => column.label) {
  const cell = (value) => {
    if (value === null || value === undefined) return ''
    const text = typeof value === 'number' ? String(Math.round(value * 1e6) / 1e6) : String(value)
    return /[";\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text
  }
  const lines = [table.columns.map(column => cell(labelOf(column))).join(';')]
  for (const row of table.rows) lines.push(table.columns.map(column => cell(row[column.key])).join(';'))
  return `﻿${lines.join('\r\n')}\r\n`
}

export function formatCell (value, type, column = null) {
  if (value === null || value === undefined || value === '') return '-'
  if (type === 'number' && typeof value === 'number') {
    if (column?.format === 'p') return value < 0.001 ? '< 0.001' : value.toFixed(3)
    if (Number.isInteger(value)) return String(value)
    return value.toFixed(column?.digits ?? (Math.abs(value) >= 100 ? 1 : 2))
  }
  return String(value)
}

const PER_PERSON_THEN_ALL = [
  { type: 'filter', column: 'label', op: 'filled', value: '' },
  { type: 'summarize', by: ['subject', 'phase', 'label'], value: 'value' },
  { type: 'summarize', by: ['phase', 'label'], value: 'mean' },
  { type: 'chart', kind: 'bar', x: 'label', y: 'mean', series: 'phase' }
]

const demoNames = (names) => ({
  groups: names.demoGroups?.length === 3 ? names.demoGroups : ['Training', 'Entspannung', 'Kontrolle'],
  conditions: names.conditions?.length === 3 ? names.conditions : ['Ruhe', 'Aufgabe', 'Erholung'],
  yesNo: names.yesNo?.length === 2 ? names.yesNo : ['ja', 'nein'],
  label: (key) => names.demoLabels?.[key] || ''
})
export const DEMO_LABELS = ['reversed', 'score', 'change', 'rise', 'ratio', 'sum', 'z', 'place', 'age_class', 'coffee01']
export const DEMO_TEMPLATES = [
  {
    id: 'demo_scale', group: 'demo', icon: 'form',
    build: (names) => {
      const { groups, label } = demoNames(names)
      const items = ['q1', 'q2', 'calc_umpolen', 'q4', 'q5']
      return [{ type: 'source', kind: 'practice', practice: 'demo' },
        { id: 'umpolen', type: 'compute', kind: 'reverse', columns: ['q3'], low: 1, high: 5, name: label('reversed') },
        { id: 'wert', type: 'compute', kind: 'mean', columns: items, min_valid: 4, name: label('score') },
        { type: 'test', kind: 'cronbach', columns: items },
        { type: 'chart', kind: 'means', x: 'group', y: 'calc_wert', series: '', error: 'ci' },
        { type: 'test', kind: 'anova', value: 'calc_wert', group: 'group' },
        { type: 'test', kind: 'welch', value: 'calc_wert', group: 'group', a: groups[0], b: groups[2] },
        { id: 'fragen', type: 'reshape', kind: 'long', columns: ['q1', 'q2', 'q3', 'q4', 'q5'] },
        { type: 'chart', kind: 'box', x: 'l_fragen_name', y: 'l_fragen_value', series: '' }]
    }
  },
  {
    id: 'demo_repeated', group: 'demo', icon: 'heart',
    build: (names) => {
      const { conditions, label } = demoNames(names)
      const rest = wideKey('breit', conditions[0])
      const task = wideKey('breit', conditions[1])
      return [{ type: 'source', kind: 'practice', practice: 'demo_long' },
        { type: 'chart', kind: 'means', x: 'condition', y: 'heart_rate', series: '', error: 'se' },
        { id: 'bezug', type: 'compute', kind: 'baseline', columns: ['heart_rate'], by: ['subject'], condition: 'condition', reference: conditions[0],
          mode: 'percent', name: label('change') },
        { type: 'chart', kind: 'line', x: 'condition', y: 'calc_bezug', series: '' },
        { id: 'breit', type: 'reshape', kind: 'wide', by: ['subject'], names: 'condition', value: 'heart_rate' },
        { type: 'test', kind: 'paired', first: task, second: rest },
        { type: 'test', kind: 'wilcoxon', first: task, second: rest },
        { id: 'anstieg', type: 'compute', kind: 'difference', columns: [task, rest], name: label('rise') },
        { id: 'verhaeltnis', type: 'compute', kind: 'ratio', columns: [task, rest], name: label('ratio') },
        { type: 'test', kind: 'onesample', value: 'calc_verhaeltnis', mu: 1 }]
    }
  },
  {
    id: 'demo_relation', group: 'demo', icon: 'chart',
    build: (names) => {
      const { label } = demoNames(names)
      return [{ type: 'source', kind: 'practice', practice: 'demo' },
        { id: 'summe', type: 'compute', kind: 'sum', columns: ['q1', 'q2', 'q4', 'q5'], name: label('sum') },
        { type: 'chart', kind: 'scatter', x: 'sleep', y: 'calc_summe', series: '' },
        { id: 'z', type: 'compute', kind: 'zscore', columns: ['sleep'], name: label('z') },
        { id: 'platz', type: 'compute', kind: 'rank', columns: ['calc_summe'], direction: 'desc', name: '' },
        { type: 'sort', column: 'calc_platz', direction: 'asc' },
        { type: 'columns', keep: ['subject', 'group', 'sleep', 'calc_summe', 'calc_z', 'calc_platz'], rename: { calc_platz: label('place') } },
        { type: 'summarize', by: ['group'], value: 'sleep', with: 'calc_summe' }]
    }
  },
  {
    id: 'demo_task', group: 'demo', icon: 'hourglass',
    build: (names) => {
      const { conditions } = demoNames(names)
      return [{ type: 'source', kind: 'practice', practice: 'demo_long' },
        { type: 'filter', column: 'condition', op: 'eq', value: conditions[1] },
        { type: 'chart', kind: 'hist', x: '', y: 'rt', series: '', bins: '' },
        { id: 'ausreisser', type: 'compute', kind: 'outlier', columns: ['rt'] },
        { type: 'filter', column: 'rt', op: 'inlier', value: '' },
        { id: 'person', type: 'join', kind: 'practice', practice: 'demo', on: [{ left: 'subject', right: 'subject' }], how: 'left', take: ['group', 'coffee'] },
        { type: 'chart', kind: 'box', x: 'j_person_group', y: 'rt', series: '' },
        { type: 'test', kind: 'mannwhitney', value: 'rt', group: 'j_person_coffee' }]
    }
  },
  {
    id: 'demo_counts', group: 'demo', icon: 'table',
    build: (names) => {
      const { yesNo, label } = demoNames(names)
      return [{ type: 'source', kind: 'practice', practice: 'demo' },
        { id: 'alter', type: 'compute', kind: 'bins', columns: ['age'], cuts: '23 28', name: label('age_class') },
        { id: 'kaffee', type: 'compute', kind: 'recode', columns: ['coffee'], map: `${yesNo[0]} = 1; ${yesNo[1]} = 0`, name: label('coffee01') },
        { type: 'test', kind: 'chi2', first: 'sex', second: 'coffee' },
        { type: 'chart', kind: 'bar', x: 'group', y: 'calc_kaffee', series: '' },
        { type: 'summarize', by: ['calc_alter'], value: '', count: true, with: '' },
        { type: 'chart', kind: 'bar', x: 'calc_alter', y: 'n', series: '' }]
    }
  }
]

export const TEMPLATE_GROUPS = ['study', 'practice', 'demo']
export const TEMPLATES = [
  { id: 'empty', group: 'study', icon: 'plus', steps: [{ type: 'source', kind: 'answers' }] },
  {
    id: 'questions', group: 'study', icon: 'form',
    steps: [{ type: 'source', kind: 'answers' }, { type: 'summarize', by: ['group', 'page_group'], value: '', count: false },
      { type: 'chart', kind: 'bar', x: 'page_group', y: 'mean', series: 'group' }]
  },
  {
    id: 'heartrate', group: 'study', icon: 'heart',
    steps: [{ type: 'source', kind: 'heartrate', stream_type: 'HeartRate' }, ...PER_PERSON_THEN_ALL]
  },
  {
    id: 'labchart', group: 'study', icon: 'chartLine',
    steps: [{ type: 'source', kind: 'addon', example: 'labchart_text' },
      { type: 'filter', column: 'channel', op: 'eq', value: '' },
      { type: 'chart', kind: 'bar', x: 'section', y: 'max', series: 'file' }]
  },
  {
    id: 'alpha', group: 'study', icon: 'waves',
    steps: [{ type: 'source', kind: 'eeg', stream_type: 'EEG', band: 'alpha', relative: true }, ...PER_PERSON_THEN_ALL]
  },
  {
    id: 'recording', group: 'study', icon: 'puzzle',
    steps: [{ type: 'source', kind: 'recording', example: 'recording_response', sample: true },
      { type: 'chart', kind: 'bar', x: 'channel', y: 'amplitude_uv', series: 'marker' }]
  },
  {
    id: 'practice_join', group: 'practice', icon: 'cap',
    steps: [{ type: 'source', kind: 'practice', practice: 'answers' },
      { id: 'uebung', type: 'join', kind: 'practice', practice: 'pulse', on: [{ left: 'subject', right: 'subject' }], how: 'left' },
      { type: 'chart', kind: 'scatter', x: 'stress_after', y: 'j_uebung_pulse_task', series: '' },
      { type: 'chart', kind: 'box', x: 'group', y: 'j_uebung_pulse_task', series: '' },
      { type: 'test', kind: 'welch', value: '', group: 'group' }]
  },
  {
    id: 'practice_alpha', group: 'practice', icon: 'cap',
    build: (names) => [{ type: 'source', kind: 'practice', practice: 'rest' }, ...alphaSteps(names, false)]
  },
  {
    id: 'alpha_eyes', group: 'study', icon: 'eye',
    build: (names) => [{ type: 'source', kind: 'eeg', stream_type: 'EEG', band: 'alpha', relative: true },
      { type: 'filter', column: 'label', op: 'contains', value: names.eyesWord || 'Augen' }, ...alphaSteps(names, true)]
  },
  {
    id: 'practice_stimuli', group: 'practice', icon: 'cap',
    build: (names) => [{ type: 'source', kind: 'practice', practice: 'stimuli' },
      { id: 'bezug', type: 'compute', kind: 'baseline', columns: ['alpha'], by: ['subject'], condition: 'stimulus', reference: names.rest || 'Ruhe',
        mode: 'difference', name: names.delta || '' },
      { type: 'filter', column: 'stimulus', op: 'ne', value: names.rest || 'Ruhe' },
      { type: 'chart', kind: 'scatter', x: 'rating', y: 'calc_bezug', series: '' },
      { id: 'person', type: 'summarize', by: ['subject'], value: 'rating', with: 'calc_bezug' },
      { type: 'test', kind: 'onesample', value: '', mu: 0 }]
  },
  {
    id: 'stimuli_compare', group: 'study', icon: 'music',
    build: (names) => [{ type: 'source', kind: 'answers' },
      { id: 'werte', type: 'reshape', kind: 'unpack', value: '' },
      { id: 'eeg', type: 'join', kind: 'eeg', stream_type: 'EEG', band: 'alpha', relative: true, how: 'left', take: ['value'],
        on: [{ left: 'session_id', right: 'session_id' }, { left: 'u_werte_stimulus', right: 'label' }] },
      { id: 'bezug', type: 'compute', kind: 'baseline', columns: ['j_eeg_value'], by: ['subject'], condition: 'u_werte_stimulus',
        reference: names.rest || 'Ruhe', mode: 'difference', name: names.delta || '' },
      { type: 'filter', column: 'u_werte_kind', op: 'ne', value: 'rest' },
      { id: 'person', type: 'summarize', by: ['subject'], value: 'u_werte_rating', with: 'calc_bezug' },
      { type: 'test', kind: 'onesample', value: 'rho', mu: 0 }]
  },
  ...DEMO_TEMPLATES
]

function alphaSteps (names, chosen) {
  const eyes = names.eyes?.length === 2 ? names.eyes : ['Augen auf', 'Augen zu']
  return [
    { id: 'person', type: 'summarize', by: ['subject', 'label'], value: 'value' },
    { type: 'chart', kind: 'means', x: 'label', y: 'mean', series: '', error: 'ci' },
    { id: 'breit', type: 'reshape', kind: 'wide', by: ['subject'], names: 'label', value: 'mean' },
    { type: 'test', kind: 'paired', first: chosen ? wideKey('breit', eyes[0]) : '', second: chosen ? wideKey('breit', eyes[1]) : '' }
  ]
}

export function templateSteps (id, names = {}) {
  const template = TEMPLATES.find(item => item.id === id) || TEMPLATES[0]
  const steps = template.build ? template.build(names || {}) : template.steps
  return steps.map(step => ({ ...newStep(step.type), ...step, id: step.id || stepId() }))
}
