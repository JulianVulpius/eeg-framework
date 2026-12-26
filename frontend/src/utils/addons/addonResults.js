import { text } from '@/utils/addons/addons'

const MAX_STEP_ROWS = 50000
export const MAX_CHART_POINTS = 2000
export const MAX_CHART_SERIES = 8
const ADDON_CHART_KINDS = ['line', 'bar']
export const MAX_TABLES = 8
const MAX_COLUMNS = 200
export const MAX_PICTURES = 12
const MAX_PICTURE_CHARS = 1500000

const cell = (value) => {
  if (value === null || value === undefined) return null
  if (typeof value === 'number') return Number.isFinite(value) ? value : null
  if (typeof value === 'boolean') return value ? 'true' : 'false'
  if (typeof value === 'string') return value.slice(0, 1000)
  try {
    return JSON.stringify(value).slice(0, 1000)
  } catch {
    return String(value).slice(0, 1000)
  }
}

const problem = (code, params = {}) => ({ error: { code, params } })

function columnsIn (result, rows) {
  if (Array.isArray(result.columns) && result.columns.length) return result.columns
  return [...new Set(rows.slice(0, 50).flatMap(Object.keys))].map(key => ({ key }))
}

function cleanColumns (columns, given) {
  const found = new Map()
  const nameOf = (key, label) => given.find(column => column.key === key && [column.label, key].includes(label))?.labelKey
  for (const column of columns) {
    const key = text(column?.key, 60)
    if (!key || found.has(key) || found.size >= MAX_COLUMNS) continue
    const label = text(column.label, 150) || key
    const labelKey = nameOf(key, label)
    found.set(key, { key, label, type: ['number', 'text'].includes(column.type) ? column.type : '', ...(labelKey && { labelKey }) })
  }
  return [...found.values()]
}

function typeOfColumn (key, rows) {
  const values = rows.map(row => row[key]).filter(value => value !== null && value !== '')
  return values.length && values.every(value => typeof value === 'number') ? 'number' : 'text'
}

function readTable (result, maxRows, known) {
  if (!result || typeof result !== 'object' || !Array.isArray(result.rows)) return problem('addon_no_table')
  if (result.rows.length > maxRows) return problem('addon_too_many_rows', { n: result.rows.length, max: maxRows })
  const given = result.rows.filter(row => row && typeof row === 'object' && !Array.isArray(row))
  const columns = cleanColumns(columnsIn(result, given), known)
  if (!columns.length) return problem('addon_no_table')
  const cellsOf = (row) => Object.fromEntries(columns.map(({ key }) => [key, cell(row[key])]))
  const rows = given.map(cellsOf)
  const typed = columns.map(column => ({ ...column, type: column.type || typeOfColumn(column.key, rows) }))
  return { table: { columns: typed, rows } }
}

const base64 = (value) => btoa(Array.from(new TextEncoder().encode(value), byte => String.fromCharCode(byte)).join(''))

export function readAddonPictures (pictures) {
  const list = Array.isArray(pictures) ? pictures : [pictures].filter(Boolean)
  const result = []
  for (const entry of list.slice(0, MAX_PICTURES)) {
    const given = typeof entry === 'string' ? { src: entry } : entry
    if (!given || typeof given !== 'object') continue
    let src = String(given.src ?? given.svg ?? given.png ?? '').trim()
    if (/^(?:<\?xml[^>]*>\s*)?<svg[\s>]/i.test(src)) {
      if (!/\bxmlns\s*=/.test(src.slice(0, 2000))) src = src.replace(/<svg/i, '<svg xmlns="http://www.w3.org/2000/svg"')
      src = `data:image/svg+xml;base64,${base64(src)}`
    }
    if (!/^data:image\/(?:png|jpeg|webp|svg\+xml)[;,]/.test(src) || src.length > MAX_PICTURE_CHARS) continue
    result.push({ name: text(given.name, 120), src })
  }
  return { pictures: result, dropped: list.length - result.length }
}

const namedTables = (tables) => {
  if (Array.isArray(tables)) return tables
  if (!tables || typeof tables !== 'object') return []
  return Object.entries(tables).map(([name, value]) => ({ name, ...(Array.isArray(value) ? { rows: value } : value) }))
}

function tablesIn (result) {
  const extra = namedTables(result?.tables)
  const own = { name: text(result?.name, 80), columns: result?.columns, rows: result?.rows }
  const hasOwn = Array.isArray(result?.rows) || !extra.length
  return (hasOwn ? [own, ...extra] : extra).slice(0, MAX_TABLES)
}

function freeName (wanted, tables) {
  let name = wanted
  while (name && tables.some(known => known.name === name)) name = `${name} *`
  return name
}

export function readAddonResult (result, maxRows = MAX_STEP_ROWS, known = []) {
  const tables = []
  for (const entry of tablesIn(result)) {
    const read = readTable(entry, maxRows, known)
    if (read.error) return read
    tables.push({ name: freeName(text(entry.name, 80), tables), table: read.table })
  }
  const warnings = (Array.isArray(result.warnings) ? result.warnings : []).map(warning => text(warning, 300)).filter(Boolean).slice(0, 10)
  const answer = { table: tables[0].table, warnings }
  const drawn = (result.chart ?? null) === null ? null : readAddonChart(result.chart)
  if (drawn?.problem) warnings.push({ code: `addon_chart_${drawn.problem}`, params: drawn.params || {} })
  if (drawn?.chart) answer.chart = drawn.chart
  if (tables.length > 1) answer.tables = tables
  const { pictures, dropped } = readAddonPictures(result.pictures)
  if (dropped) warnings.push({ code: 'addon_pictures_dropped', params: { n: dropped } })
  if (pictures.length) answer.pictures = pictures
  return answer
}

export function chosenTable (read, name) {
  return (read?.tables || []).find(entry => name && entry.name === name)?.table || read?.table || null
}

const firstList = (...candidates) => candidates.find(Array.isArray) || null

export function readAddonChart (chart) {
  if (!chart || typeof chart !== 'object' || Array.isArray(chart)) return { problem: 'invalid' }
  const x = firstList(chart.x, chart.labels)
  const series = firstList(chart.series, chart.datasets)
  if (!x || !series || !x.length || !series.length) return { problem: 'invalid' }
  if (x.length > MAX_CHART_POINTS) return { problem: 'too_long', params: { n: x.length, max: MAX_CHART_POINTS } }
  const number = (value) => (Number.isFinite(value) ? value : null)
  const datasets = []
  for (const entry of series.slice(0, MAX_CHART_SERIES)) {
    const values = firstList(entry?.values, entry?.data)
    if (!values) continue
    const data = x.map((_, index) => number(values[index]))
    if (data.some(value => value !== null)) datasets.push({ label: text(entry.label, 80), data })
  }
  if (!datasets.length) return { problem: 'invalid' }
  const labels = x.map(value => (Number.isFinite(value) ? String(Math.round(value * 1e6) / 1e6) : text(value, 60)))
  const kind = String(chart.kind || '').toLowerCase()
  return {
    chart: {
      kind: ADDON_CHART_KINDS.includes(kind) ? kind : 'line',
      title: text(chart.title, 120),
      labels,
      datasets,
      xTitle: text(chart.xLabel ?? chart.xTitle, 80),
      yTitle: text(chart.yLabel ?? chart.yTitle, 80)
    }
  }
}
