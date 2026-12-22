import { AddonCheckError, FRAME_CSP, cleanCode, normalizeManifest, settingValue } from '@/utils/addons'
import { LIBRARY_IMPORTS } from '@/utils/pythonLibraries'
import { runInWorker } from '@/utils/addonRunner'

export const MAX_HTML_BYTES = 300000
export const MAX_SOURCE_ROWS = 5000
export const MAX_STEP_ROWS = 50000
export const MAX_CHART_POINTS = 2000
export const MAX_CHART_SERIES = 8
export const ADDON_CHART_KINDS = ['line', 'bar']
export const RUN_TIMEOUT_MS = 30000
export const MAX_RECORDING_ROWS = 20000
export const MAX_TABLES = 8
export const MAX_PICTURES = 12
export const MAX_PICTURE_CHARS = 1500000
export const ADDON_KINDS = ['source', 'step', 'recording']
export const SIGNALS = ['eeg', 'pulse', 'any']
const KEY = /^[A-Za-z][A-Za-z0-9_]{0,39}$/
const MANIFEST = /<script\b[^>]*\bid\s*=\s*["']eeg-analysis["'][^>]*>([\s\S]*?)<\/script\s*>/i
const ANALYSIS_CALL = /\beeg\.analysis\s*\(/
const STORAGE = /\b(?:localStorage|sessionStorage|indexedDB)\b|document\.cookie/
const DIALOG = /(?<![\w.$])(?:window\.)?(?:alert|confirm|prompt)\s*\(/
const NETWORK = /\bfetch\s*\(|\bXMLHttpRequest\b|\bWebSocket\b|navigator\.sendBeacon/
const ENDLESS_LOOP = /\bwhile\s*\(\s*(?:true|1|!0)\s*\)|\bfor\s*\(\s*;\s*;\s*\)/
const PYTHON = /<script\b[^>]*\btype\s*=\s*["']text\/(?:x-)?python["'][^>]*>([\s\S]*?)<\/script\s*>/gi
const PYTHON_CALL = /^(?:async[ \t]+)?def[ \t]+analy[sz]e[ \t]*\(/m
const PYTHON_IMPORT = /^[ \t]*(?:from[ \t]+([A-Za-z_]\w*)[\w.]*[ \t]+import\b|import[ \t]+([^\n#;]+))/gm
const PYTHON_NETWORK = /^[ \t]*(?:from|import)[ \t]+(?:requests|urllib|http|socket)\b/m
const STANDARD_MODULES = new Set(('__future__ abc array ast base64 bisect cmath collections colorsys contextlib copy csv dataclasses ' +
  'datetime decimal enum fractions functools gc hashlib heapq html http inspect io itertools json locale logging math numbers operator ' +
  'os pathlib pprint queue random re socket statistics string struct sys tempfile textwrap time traceback types typing ' +
  'unicodedata urllib uuid warnings weakref zlib requests').split(' '))
const ACCEPT = /^\.[A-Za-z0-9]{1,10}$/

const note = (code, params = {}) => ({ code, params })
const text = (value, limit) => String(value ?? '').trim().slice(0, limit)

export function parseAnalysisManifest (code) {
  const match = MANIFEST.exec(code || '')
  if (!match) throw new AddonCheckError('manifest_missing')
  let data
  try {
    data = JSON.parse(match[1].trim())
  } catch (error) {
    throw new AddonCheckError('manifest_json', { message: error.message })
  }
  if (!data || typeof data !== 'object' || Array.isArray(data)) throw new AddonCheckError('manifest_not_object')
  return data
}

export const pythonCode = (code) => [...String(code || '').matchAll(PYTHON)].map(match => match[1]).join('\n')

export function importedModules (source) {
  const names = []
  for (const match of String(source || '').matchAll(PYTHON_IMPORT)) {
    for (const part of match[1] ? [match[1]] : match[2].split(',')) {
      const name = part.trim().split(/\s+/)[0].split('.')[0]
      if (name && !names.includes(name)) names.push(name)
    }
  }
  return names
}

function librariesOf (data, language, source) {
  const raw = data.libraries === undefined || data.libraries === null ? [] : Array.isArray(data.libraries) ? data.libraries : [data.libraries]
  const aliases = new Map(Object.entries(LIBRARY_IMPORTS).flatMap(([module, name]) => [[module.toLowerCase(), name], [name.toLowerCase(), name]]))
  const wanted = []
  const notes = []
  for (const item of raw) {
    const given = text(item, 60)
    if (!given) continue
    const name = aliases.get(given.toLowerCase().replace(/_/g, '-')) || aliases.get(given.toLowerCase())
    if (!name) throw new AddonCheckError('library_unknown', { name: given, known: Object.values(LIBRARY_IMPORTS).sort().join(', ') })
    if (!wanted.includes(name)) wanted.push(name)
  }
  if (language !== 'python') {
    if (wanted.length) throw new AddonCheckError('library_needs_python')
    return { libraries: [], notes: [] }
  }
  for (const module of importedModules(source)) {
    const known = LIBRARY_IMPORTS[module]
    if (known && !wanted.includes(known)) wanted.push(known)
    else if (!known && !STANDARD_MODULES.has(module)) notes.push(note('import_unknown', { name: module }))
  }
  return { libraries: wanted, notes }
}

export function normalizeAnalysisManifest (data, code = '') {
  const name = text(data.name, 100)
  if (!name) throw new AddonCheckError('name_missing')
  const kind = text(data.kind || 'step', 20).toLowerCase()
  if (!ADDON_KINDS.includes(kind)) throw new AddonCheckError('kind_invalid', { kind })
  const source = pythonCode(code)
  const language = ['python', 'py', 'python3'].includes(text(data.language, 20).toLowerCase()) || source ? 'python' : 'js'
  const found = librariesOf(data, language, source)
  const raw = data.settings ?? []
  if (!Array.isArray(raw)) throw new AddonCheckError('settings_not_list')
  const settings = []
  const notes = [...found.notes]
  const seen = new Set()
  for (const item of raw) {
    if (!item || typeof item !== 'object') throw new AddonCheckError('setting_not_object')
    const key = text(item.key, 60)
    if (!KEY.test(key)) throw new AddonCheckError('setting_key_invalid', { key })
    if (seen.has(key.toLowerCase())) throw new AddonCheckError('setting_key_twice', { key })
    seen.add(key.toLowerCase())
    const special = String(item.type || '').trim().toLowerCase()
    if (special === 'marker' || special === 'channel') {
      if (kind !== 'recording') throw new AddonCheckError('setting_needs_recording', { key, type: special })
      settings.push({ key, label: text(item.label, 150) || key, type: special, optional: Boolean(item.optional), help: text(item.help, 300),
        default: text(item.default, 150) })
      continue
    }
    if (special === 'column') {
      settings.push({ key, label: text(item.label, 150) || key, type: 'column', numbers: Boolean(item.numbers),
        optional: Boolean(item.optional), help: text(item.help, 300), default: '' })
      continue
    }
    const normalized = normalizeManifest({ name, settings: [item] })
    settings.push(normalized.manifest.settings[0])
    notes.push(...normalized.notes)
  }
  const accept = kind === 'source'
    ? String(data.accept || '').split(',').map(part => part.trim().toLowerCase()).filter(part => ACCEPT.test(part)).slice(0, 10)
    : []
  return {
    manifest: { name, description: text(data.description, 500), kind, version: text(data.version, 20), accept: accept.join(','), settings,
      ...(kind === 'recording' ? { signal: SIGNALS.includes(text(data.signal, 20).toLowerCase()) ? text(data.signal, 20).toLowerCase() : 'any' } : {}),
      ...(language === 'python' ? { language: 'python', libraries: found.libraries } : {}) },
    notes
  }
}

export function checkAnalysisAddon (input) {
  const { code, cleaned } = cleanCode(input)
  try {
    if (!code) throw new AddonCheckError('code_empty')
    const size = new TextEncoder().encode(code).length
    if (size > MAX_HTML_BYTES) throw new AddonCheckError('code_too_large', { max_kb: MAX_HTML_BYTES / 1000, kb: Math.floor(size / 1000) })
    const { manifest, notes } = normalizeAnalysisManifest(parseAnalysisManifest(code), code)
    const hints = []
    if (manifest.language === 'python') {
      const source = pythonCode(code)
      if (!PYTHON_CALL.test(source)) throw new AddonCheckError('no_python_function')
      if (PYTHON_NETWORK.test(source)) hints.push(note('network_used'))
      return { ok: true, code, manifest, error: null, notes: [...(cleaned ? [note('cleaned')] : []), ...notes, ...hints] }
    }
    if (!ANALYSIS_CALL.test(code)) throw new AddonCheckError('no_analysis_call')
    if (manifest.kind === 'recording' && needsPage(code)) hints.push(note('page_in_recording'))
    if (STORAGE.test(code)) hints.push(note('storage_used'))
    if (DIALOG.test(code)) hints.push(note('dialog_used'))
    if (NETWORK.test(code)) hints.push(note('network_used'))
    if (ENDLESS_LOOP.test(code)) hints.push(note('endless_loop'))
    return { ok: true, code, manifest, error: null, notes: [...(cleaned ? [note('cleaned')] : []), ...notes, ...hints] }
  } catch (error) {
    if (!(error instanceof AddonCheckError)) throw error
    return { ok: false, code, manifest: null, notes: [], error: { code: error.code, params: error.params } }
  }
}

export function addonSettings (manifest, values, table) {
  const given = values && typeof values === 'object' ? values : {}
  const result = {}
  const missing = []
  for (const setting of manifest?.settings || []) {
    if (setting.type === 'column') {
      const column = (table?.columns || []).find(c => c.key === given[setting.key])
      const fits = column && (!setting.numbers || column.type === 'number')
      result[setting.key] = fits ? column.key : ''
      if (!fits && !setting.optional) missing.push(setting.label)
    } else if (setting.type === 'marker' || setting.type === 'channel') {
      result[setting.key] = text(given[setting.key] ?? setting.default, 150)
      if (!result[setting.key] && !setting.optional) missing.push(setting.label)
    } else {
      result[setting.key] = settingValue(setting, given[setting.key], setting.default)[0]
    }
  }
  return { settings: result, missing }
}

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

function readTable (result, maxRows) {
  if (!result || typeof result !== 'object' || !Array.isArray(result.rows)) return { error: { code: 'addon_no_table', params: {} } }
  if (result.rows.length > maxRows) return { error: { code: 'addon_too_many_rows', params: { n: result.rows.length, max: maxRows } } }
  const rows = result.rows.filter(row => row && typeof row === 'object' && !Array.isArray(row))
  let columns = Array.isArray(result.columns) ? result.columns : []
  if (!columns.length) {
    const keys = []
    for (const row of rows.slice(0, 50)) for (const key of Object.keys(row)) if (!keys.includes(key)) keys.push(key)
    columns = keys.map(key => ({ key }))
  }
  const seen = new Set()
  const cleanColumns = []
  for (const column of columns) {
    const key = text(column?.key, 60)
    if (!key || seen.has(key) || cleanColumns.length >= 200) continue
    seen.add(key)
    cleanColumns.push({ key, label: text(column.label, 150) || key, type: column.type === 'number' ? 'number' : (column.type === 'text' ? 'text' : '') })
  }
  if (!cleanColumns.length) return { error: { code: 'addon_no_table', params: {} } }
  const cleanRows = rows.map(row => Object.fromEntries(cleanColumns.map(c => [c.key, cell(row[c.key])])))
  for (const column of cleanColumns) {
    if (!column.type) {
      const values = cleanRows.map(row => row[column.key]).filter(value => value !== null && value !== '')
      column.type = values.length && values.every(value => typeof value === 'number') ? 'number' : 'text'
    }
  }
  return { table: { columns: cleanColumns, rows: cleanRows } }
}

const base64 = (value) => btoa(Array.from(new TextEncoder().encode(value), byte => String.fromCharCode(byte)).join(''))

export function readAddonPictures (pictures) {
  const list = Array.isArray(pictures) ? pictures : pictures ? [pictures] : []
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

export function readAddonResult (result, maxRows = MAX_STEP_ROWS) {
  const extra = Array.isArray(result?.tables) ? result.tables
    : result?.tables && typeof result.tables === 'object' ? Object.entries(result.tables).map(([name, value]) => ({ name, ...(Array.isArray(value) ? { rows: value } : value) })) : []
  const given = [...(Array.isArray(result?.rows) || !extra.length ? [{ name: text(result?.name, 80), columns: result?.columns, rows: result?.rows }] : []), ...extra]
  const tables = []
  for (const entry of given.slice(0, MAX_TABLES)) {
    const read = readTable(entry, maxRows)
    if (read.error) return read
    let name = text(entry.name, 80)
    while (name && tables.some(known => known.name === name)) name = `${name} *`
    tables.push({ name, table: read.table })
  }
  const warnings = (Array.isArray(result.warnings) ? result.warnings : []).map(w => text(w, 300)).filter(Boolean).slice(0, 10)
  const drawn = result.chart === undefined || result.chart === null ? null : readAddonChart(result.chart)
  if (drawn?.problem) warnings.push({ code: `addon_chart_${drawn.problem}`, params: drawn.params || {} })
  const { pictures, dropped } = readAddonPictures(result.pictures)
  if (dropped) warnings.push({ code: 'addon_pictures_dropped', params: { n: dropped } })
  return { table: tables[0].table, warnings, ...(drawn?.chart ? { chart: drawn.chart } : {}), ...(tables.length > 1 ? { tables } : {}),
    ...(pictures.length ? { pictures } : {}) }
}

export function chosenTable (read, name) {
  return (read?.tables || []).find(entry => name && entry.name === name)?.table || read?.table || null
}

export function readAddonChart (chart) {
  if (!chart || typeof chart !== 'object' || Array.isArray(chart)) return { problem: 'invalid' }
  const x = Array.isArray(chart.x) ? chart.x : Array.isArray(chart.labels) ? chart.labels : null
  const series = Array.isArray(chart.series) ? chart.series : Array.isArray(chart.datasets) ? chart.datasets : null
  if (!x || !series || !x.length || !series.length) return { problem: 'invalid' }
  if (x.length > MAX_CHART_POINTS) return { problem: 'too_long', params: { n: x.length, max: MAX_CHART_POINTS } }
  const number = (value) => (typeof value === 'number' && Number.isFinite(value) ? value : null)
  const datasets = []
  for (const entry of series.slice(0, MAX_CHART_SERIES)) {
    const values = Array.isArray(entry?.values) ? entry.values : Array.isArray(entry?.data) ? entry.data : null
    if (!values) continue
    const data = x.map((_, index) => number(values[index]))
    if (data.some(value => value !== null)) datasets.push({ label: text(entry.label, 80), data })
  }
  if (!datasets.length) return { problem: 'invalid' }
  const labels = x.map(value => (typeof value === 'number' && Number.isFinite(value) ? String(Math.round(value * 1e6) / 1e6) : text(value, 60)))
  const kind = ADDON_CHART_KINDS.includes(String(chart.kind || '').toLowerCase()) ? String(chart.kind).toLowerCase() : 'line'
  return { chart: { kind, title: text(chart.title, 120), labels, datasets, xTitle: text(chart.xLabel ?? chart.xTitle, 80), yTitle: text(chart.yLabel ?? chart.yTitle, 80) } }
}

const BRIDGE = String.raw`(function(){'use strict';var handler=null,pending=null;
function send(action,payload){try{parent.postMessage({source:'eeg-analysis',action:action,payload:payload},'*');}catch(e){}}
function fail(e){send('error',{message:String(e&&e.message||e).slice(0,500)});}
function run(input){var out;try{out=handler(input);}catch(e){fail(e);return;}Promise.resolve(out).then(function(r){var plain;try{plain=JSON.parse(JSON.stringify(r==null?{}:r));}catch(e){fail(e);return;}send('result',plain);},fail);}
var api={analysis:function(fn){if(typeof fn!=='function'||handler){return;}handler=fn;if(pending){var p=pending;pending=null;run(p);}},log:function(){}};
Object.defineProperty(window,'eeg',{value:Object.freeze(api),writable:false,configurable:false,enumerable:true});
window.addEventListener('message',function(event){var d=event.data||{};if(event.source!==parent||d.source!=='eeg-host'||d.action!=='run'){return;}if(handler){run(d.input||{});}else{pending=d.input||{};}});
window.addEventListener('error',function(event){send('error',{message:String(event.message||'Fehler'),line:event.lineno||0});});
window.addEventListener('unhandledrejection',function(event){fail(event.reason);});
document.addEventListener('DOMContentLoaded',function(){send('ready',{});});})();`.replace(/\n/g, '')

export function buildAnalysisSrcdoc (code) {
  const head = `<meta http-equiv="Content-Security-Policy" content="${FRAME_CSP}"><script>${BRIDGE}<\/script>`
  const source = String(code || '')
  for (const pattern of [/<head\b[^>]*>/i, /<html\b[^>]*>/i, /<!doctype[^>]*>/i]) {
    const match = pattern.exec(source)
    if (match) {
      const at = match.index + match[0].length
      return source.slice(0, at) + head + source.slice(at)
    }
  }
  return head + source
}

export function readAnalysisMessage (data) {
  if (!data || typeof data !== 'object' || data.source !== 'eeg-analysis') return null
  const payload = data.payload && typeof data.payload === 'object' ? data.payload : {}
  if (data.action === 'ready') return { action: 'ready' }
  if (data.action === 'result') return { action: 'result', result: payload }
  if (data.action === 'error') return { action: 'error', message: text(payload.message, 500), line: Number(payload.line) || 0 }
  return null
}

const PAGE_CODE = /\bdocument\b|\bDOMParser\b|\bnew\s+Image\b|\bwindow\.(?:onload|addEventListener)\b|\brequestAnimationFrame\b/
const SCRIPTS = /<script\b([^>]*)>([\s\S]*?)<\/script\s*>/gi

export function addonScripts (code) {
  return [...String(code || '').matchAll(SCRIPTS)]
    .filter(([, attributes]) => !/\btype\s*=/i.test(attributes) || /\btype\s*=\s*["']?(?:text\/javascript|application\/javascript|module)\b/i.test(attributes))
    .map(match => match[2])
}

export const needsPage = (code) => PAGE_CODE.test(addonScripts(code).join('\n'))

export function runAnalysisAddon (code, input, options = {}) {
  const plain = String(code || '')
  if (pythonCode(plain)) return runInWorker({ language: 'python', code: pythonCode(plain), manifest: checkAnalysisAddon(plain).manifest }, input, options)
  return needsPage(plain) ? runInPage(plain, input, options) : runInWorker({ language: 'js', code: plain, scripts: addonScripts(plain) }, input, options)
}

function runInPage (code, input, { timeoutMs = RUN_TIMEOUT_MS } = {}) {
  return new Promise((resolve) => {
    const frame = document.createElement('iframe')
    frame.setAttribute('sandbox', 'allow-scripts')
    frame.setAttribute('aria-hidden', 'true')
    frame.setAttribute('tabindex', '-1')
    frame.style.cssText = 'position:absolute;width:0;height:0;border:0;visibility:hidden'
    let finished = false
    const finish = (answer) => {
      if (finished) return
      finished = true
      clearTimeout(timer)
      window.removeEventListener('message', onMessage)
      frame.remove()
      resolve(answer)
    }
    const onMessage = (event) => {
      if (event.source !== frame.contentWindow) return
      const message = readAnalysisMessage(event.data)
      if (!message) return
      if (message.action === 'ready') {
        frame.contentWindow.postMessage({ source: 'eeg-host', action: 'run', input: JSON.parse(JSON.stringify(input)) }, '*')
      } else if (message.action === 'result') {
        finish({ result: message.result })
      } else if (message.action === 'error') {
        finish({ error: { code: 'addon_failed', params: { message: message.message || '?' } } })
      }
    }
    const timer = setTimeout(() => finish({ error: { code: 'addon_timeout', params: { s: Math.round(timeoutMs / 1000) } } }), timeoutMs)
    window.addEventListener('message', onMessage)
    frame.srcdoc = buildAnalysisSrcdoc(code)
    document.body.appendChild(frame)
  })
}

export function fingerprint (value) {
  const textValue = typeof value === 'string' ? value : JSON.stringify(value)
  let hash = 2166136261
  for (let i = 0; i < textValue.length; i++) {
    hash ^= textValue.charCodeAt(i)
    hash = Math.imul(hash, 16777619)
  }
  return `${textValue.length}-${(hash >>> 0).toString(36)}`
}
