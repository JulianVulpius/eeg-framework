import { readAddonResult } from '@/utils/addons/addonResults'
import { MAX_RECORDING_ROWS, addonScripts, pythonCode } from '@/utils/addons/analysisAddons'
import { AddonRunner, RECORDING_TIMEOUT_MS, pythonRunner } from '@/utils/addons/addonRunner'

export const RECORDING_COLUMNS = [
  ['subject', 'text'], ['group', 'text'], ['phase_order', 'number'], ['phase', 'text'], ['session_id', 'number'], ['file', 'text']
]
const MAX_RECORDING_PICTURES = 200
const MAX_RECORDING_PICTURE_CHARS = 10000000
const MAX_RESULT_CHARS = 4500000
const GIVE_UP_AFTER = 2

const FIXED = new Set(RECORDING_COLUMNS.map(([key]) => key))
const decoder = new TextDecoder()

export function decodeRecording (buffer) {
  const length = new DataView(buffer).getUint32(0, true)
  const header = JSON.parse(decoder.decode(new Uint8Array(buffer, 4, length)))
  const start = 4 + length
  const times = new Float64Array(buffer, start, header.samples)
  const values = new Float32Array(buffer, start + header.samples * 8, header.samples * header.channels.length)
  return { ...header, times, values }
}

export const entryLabel = (entry) => [entry.subject, entry.phase].filter(Boolean).join(', ') || entry.file || ''

function fixedColumns (t) {
  return RECORDING_COLUMNS.map(([key, type]) => ({ key, label: t(`builder.columns.${key}`), labelKey: `builder.columns.${key}`, type }))
}

function withFixedLabels (table) {
  if (!table) return table
  return {
    ...table,
    columns: table.columns.map((column) => (FIXED.has(column.key) ? { ...column, labelKey: `builder.columns.${column.key}` } : column))
  }
}

export class ResultCollector {
  constructor () {
    this.tables = new Map()
    this.pictures = []
    this.pictureChars = 0
    this.warnings = []
    this.failed = []
    this.count = 0
    this.leftOut = 0
  }

  add (entry, read) {
    this.count += 1
    for (const { name, table } of read.tables || [{ name: '', table: read.table }]) this.addTable(entry, name, table)
    const label = entryLabel(entry)
    for (const picture of read.pictures || []) this.keep({ label, name: picture.name, src: picture.src })
    if (read.chart) this.keep({ label, name: read.chart.title, chart: read.chart })
    for (const warning of read.warnings || []) {
      if (this.warnings.length < 20) this.warnings.push(typeof warning === 'string' ? `${label}: ${warning}` : warning)
    }
  }

  addTable (entry, name, table) {
    const known = this.tables.get(name) || { columns: [], rows: [] }
    const nameFor = (key) => (FIXED.has(key) ? `${key}_addon` : key)
    for (const column of table.columns) {
      const key = nameFor(column.key)
      const before = known.columns.find(other => other.key === key)
      if (!before) known.columns.push({ ...column, key })
      else if (before.type === 'number' && column.type === 'text' && table.rows.length) before.type = 'text'
    }
    const facts = Object.fromEntries(RECORDING_COLUMNS.map(([key]) => [key, entry[key] ?? '']))
    for (const row of table.rows) {
      known.rows.push({ ...facts, ...Object.fromEntries(table.columns.map(({ key }) => [nameFor(key), row[key]])) })
    }
    this.tables.set(name, known)
  }

  keep (picture) {
    const size = picture.src?.length || JSON.stringify(picture.chart).length
    if (this.pictures.length >= MAX_RECORDING_PICTURES || this.pictureChars + size > MAX_RECORDING_PICTURE_CHARS) {
      this.leftOut += 1
      return
    }
    this.pictureChars += size
    this.pictures.push(picture)
  }

  fail (entry, error) {
    this.failed.push({ label: entryLabel(entry), error })
  }

  finish (t) {
    const fixed = fixedColumns(t)
    const tables = [...this.tables].map(([name, table]) => ({ name, columns: [...fixed, ...table.columns], rows: table.rows }))
    const rows = Math.max(0, ...tables.map(table => table.rows.length))
    if (rows > MAX_RECORDING_ROWS || JSON.stringify(tables).length > MAX_RESULT_CHARS) {
      return { error: { code: 'addon_result_too_large', params: { n: rows, max: MAX_RECORDING_ROWS } } }
    }
    return { tables, pictures: this.pictures, warnings: [...this.warnings,
      ...(this.leftOut ? [{ code: 'addon_pictures_dropped', params: { n: this.leftOut } }] : [])], failed: this.failed, count: this.count }
  }
}

function recordingRunner (addon, onStatus) {
  const code = addon.html || addon.code
  const python = pythonCode(code)
  if (python) return () => pythonRunner({ code: python, manifest: addon.manifest }, onStatus)
  let runner = null
  return () => {
    if (!runner || runner.stopped) runner = new AddonRunner({ language: 'js', code, scripts: addonScripts(code), onStatus })
    return runner
  }
}

const stopped = () => ({ error: { code: 'addon_stopped', params: {} } })
const ENDS_ALL = ['python_missing', 'python_files', 'addon_frame']

async function readOne (entry, number, { current, load, settings, language, signal }) {
  try {
    const buffer = await load(entry)
    if (signal?.aborted) return stopped()
    const recording = decodeRecording(buffer)
    const answer = await current().run(
      { recording: { ...recording, number }, settings, language }, { timeoutMs: RECORDING_TIMEOUT_MS, transfer: [buffer] })
    return answer.error ? answer : readAddonResult(answer.result, MAX_RECORDING_ROWS)
  } catch (error) {
    return { error: { code: 'recording_unreadable', params: { message: error?.message || String(error) } } }
  }
}

const isHopeless = ({ count, failed }, total) => (
  !count && failed.length >= Math.min(GIVE_UP_AFTER, total)
  && failed.every(one => JSON.stringify(one.error) === JSON.stringify(failed[0].error)))

async function collectAll (entries, collector, tools) {
  for (const [index, entry] of entries.entries()) {
    if (tools.signal?.aborted) return stopped()
    tools.onProgress?.({ index, total: entries.length, label: entryLabel(entry) })
    const read = await readOne(entry, index + 1, tools)
    if (tools.signal?.aborted) return stopped()
    if (!read.error) {
      collector.add(entry, read)
      continue
    }
    if (ENDS_ALL.includes(read.error.code)) return { error: read.error }
    collector.fail(entry, read.error)
    if (isHopeless(collector, entries.length)) return { error: collector.failed[0].error }
  }
  return tools.signal?.aborted ? stopped() : null
}

export async function runRecordings ({ addon, settings, language, entries, load, t, onProgress = null, onStatus = null, signal = null }) {
  const collector = new ResultCollector()
  const current = recordingRunner(addon, onStatus)
  const stop = () => current().stop()
  signal?.addEventListener('abort', stop)
  try {
    const problem = await collectAll(entries, collector, { current, load, settings, language, signal, onProgress })
    if (problem) return problem
    if (!collector.count) return { error: collector.failed[0]?.error || { code: 'no_recordings', params: {} } }
    return collector.finish(t)
  } finally {
    signal?.removeEventListener('abort', stop)
    if (!pythonCode(addon.html || addon.code)) stop()
  }
}

export function storedTable (step) {
  const tables = Array.isArray(step?.data?.tables) ? step.data.tables : []
  const chosen = tables.find(table => table.name === step.table) || tables[0]
  if (!chosen) return null
  return withFixedLabels(readAddonResult({ columns: chosen.columns, rows: chosen.rows }, MAX_RECORDING_ROWS).table || null)
}

export async function provenanceOf (manifest) {
  if (manifest?.language !== 'python') return []
  try {
    const { default: api } = await import('@/services/api')
    const { data } = await api.get('analysis/python/', { hideToast: true })
    const used = new Set(manifest.libraries || [])
    return [`Python ${data.python}`, ...data.libraries.filter(entry => used.has(entry.name)).map(entry => `${entry.name} ${entry.version}`)]
  } catch {
    return []
  }
}
