import {
  AddonCheckError, DIALOG, ENDLESS_LOOP, FRAME_CSP, MAX_HTML_BYTES, NETWORK, STORAGE, cleanCode, insertHead, keyOf, listIn,
  normalizeManifest, note, parseManifest, settingValue, text
} from '@/utils/addons'
import { LIBRARY_IMPORTS } from '@/utils/pythonLibraries'
import { hiddenFrame, runInWorker } from '@/utils/addonRunner'

export const MAX_SOURCE_ROWS = 5000
export const MAX_STEP_ROWS = 50000
export const MAX_CHART_POINTS = 2000
export const MAX_CHART_SERIES = 8
export const ADDON_CHART_KINDS = ['line', 'bar']
export const RUN_TIMEOUT_MS = 30000
export const MAX_RECORDING_ROWS = 20000
export const MAX_TABLES = 8
const MAX_COLUMNS = 200
export const MAX_PICTURES = 12
export const MAX_PICTURE_CHARS = 1500000
export const ADDON_KINDS = ['source', 'step', 'recording']
export const SIGNALS = ['eeg', 'pulse', 'any']
const ANALYSIS_CALL = /\beeg\.analysis\s*\(/
const PYTHON = /<script\b[^>]*\btype\s*=\s*["']text\/(?:x-)?python["'][^>]*>([\s\S]*?)<\/script\s*>/gi
const PYTHON_CALL = /^(?:async[ \t]+)?def[ \t]+analy[sz]e[ \t]*\(/m
const PYTHON_IMPORT = /^[ \t]*(?:from[ \t]+([A-Za-z_]\w*)[\w.]*[ \t]+import\b|import[ \t]+([^\n#;]+))/gm
const PYTHON_NETWORK = /^[ \t]*(?:from|import)[ \t]+(?:requests|urllib|http|socket)\b/m
const STANDARD_MODULES = new Set(('__future__ abc array ast base64 bisect cmath collections colorsys contextlib copy csv dataclasses ' +
  'datetime decimal enum fractions functools gc hashlib heapq html http inspect io itertools json locale logging math numbers operator ' +
  'os pathlib pprint queue random re socket statistics string struct sys tempfile textwrap time traceback types typing ' +
  'unicodedata urllib uuid warnings weakref zlib requests').split(' '))
const ACCEPT = /^\.[A-Za-z0-9]{1,10}$/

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
  const raw = [data.libraries ?? []].flat()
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

const READS_RECORDING = ['marker', 'channel']

function normalizeSetting (item, kind, seen, notes) {
  if (!item || typeof item !== 'object') throw new AddonCheckError('setting_not_object')
  const key = keyOf(item, 'setting', seen)
  const type = String(item.type || '').trim().toLowerCase()
  const common = { key, label: text(item.label, 150) || key, type }
  if (READS_RECORDING.includes(type)) {
    if (kind !== 'recording') throw new AddonCheckError('setting_needs_recording', { key, type })
    return { ...common, optional: Boolean(item.optional), help: text(item.help, 300), default: text(item.default, 150) }
  }
  if (type === 'column') {
    return { ...common, numbers: Boolean(item.numbers), optional: Boolean(item.optional), help: text(item.help, 300), default: '' }
  }
  const plain = normalizeManifest({ name: key, settings: [item] })
  notes.push(...plain.notes)
  return plain.manifest.settings[0]
}

function kindOf (data) {
  const kind = text(data.kind || 'step', 20).toLowerCase()
  if (!ADDON_KINDS.includes(kind)) throw new AddonCheckError('kind_invalid', { kind })
  return kind
}

const endingsOf = (accept) => String(accept || '').split(',').map(part => part.trim().toLowerCase())
  .filter(part => ACCEPT.test(part)).slice(0, 10).join(',')

const signalOf = (data) => {
  const signal = text(data.signal, 20).toLowerCase()
  return SIGNALS.includes(signal) ? signal : 'any'
}

export function normalizeAnalysisManifest (data, code = '') {
  const name = text(data.name, 100)
  if (!name) throw new AddonCheckError('name_missing')
  const kind = kindOf(data)
  const source = pythonCode(code)
  const isPython = Boolean(source) || ['python', 'py', 'python3'].includes(text(data.language, 20).toLowerCase())
  const found = librariesOf(data, isPython ? 'python' : 'js', source)
  const notes = [...found.notes]
  const seen = new Set()
  const settings = listIn(data, 'settings', 20).map(item => normalizeSetting(item, kind, seen, notes))
  const manifest = {
    name, description: text(data.description, 500), kind, version: text(data.version, 20),
    accept: kind === 'source' ? endingsOf(data.accept) : '', settings
  }
  if (kind === 'recording') manifest.signal = signalOf(data)
  if (isPython) Object.assign(manifest, { language: 'python', libraries: found.libraries })
  return { manifest, notes }
}

function pythonHints (code) {
  const source = pythonCode(code)
  if (!PYTHON_CALL.test(source)) throw new AddonCheckError('no_python_function')
  return PYTHON_NETWORK.test(source) ? [note('network_used')] : []
}

function scriptHints (code, kind) {
  if (!ANALYSIS_CALL.test(code)) throw new AddonCheckError('no_analysis_call')
  const found = {
    page_in_recording: kind === 'recording' && needsPage(code), storage_used: STORAGE.test(code), dialog_used: DIALOG.test(code),
    network_used: NETWORK.test(code), endless_loop: ENDLESS_LOOP.test(code)
  }
  return Object.keys(found).filter(name => found[name]).map(name => note(name))
}

export function checkAnalysisAddon (input) {
  const { code, cleaned } = cleanCode(input)
  try {
    if (!code) throw new AddonCheckError('code_empty')
    const size = new TextEncoder().encode(code).length
    if (size > MAX_HTML_BYTES) throw new AddonCheckError('code_too_large', { max_kb: MAX_HTML_BYTES / 1000, kb: Math.floor(size / 1000) })
    const { manifest, notes } = normalizeAnalysisManifest(parseManifest(code, 'eeg-analysis'), code)
    const hints = manifest.language === 'python' ? pythonHints(code) : scriptHints(code, manifest.kind)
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

const problem = (code, params = {}) => ({ error: { code, params } })

function columnsIn (result, rows) {
  if (Array.isArray(result.columns) && result.columns.length) return result.columns
  return [...new Set(rows.slice(0, 50).flatMap(Object.keys))].map(key => ({ key }))
}

function cleanColumns (columns) {
  const found = new Map()
  for (const column of columns) {
    const key = text(column?.key, 60)
    if (!key || found.has(key) || found.size >= MAX_COLUMNS) continue
    found.set(key, { key, label: text(column.label, 150) || key, type: ['number', 'text'].includes(column.type) ? column.type : '' })
  }
  return [...found.values()]
}

function typeOfColumn (key, rows) {
  const values = rows.map(row => row[key]).filter(value => value !== null && value !== '')
  return values.length && values.every(value => typeof value === 'number') ? 'number' : 'text'
}

function readTable (result, maxRows) {
  if (!result || typeof result !== 'object' || !Array.isArray(result.rows)) return problem('addon_no_table')
  if (result.rows.length > maxRows) return problem('addon_too_many_rows', { n: result.rows.length, max: maxRows })
  const given = result.rows.filter(row => row && typeof row === 'object' && !Array.isArray(row))
  const columns = cleanColumns(columnsIn(result, given))
  if (!columns.length) return problem('addon_no_table')
  const rows = given.map(row => Object.fromEntries(columns.map(({ key }) => [key, cell(row[key])])))
  return { table: { columns: columns.map(column => ({ ...column, type: column.type || typeOfColumn(column.key, rows) })), rows } }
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
  const hasOwn = Array.isArray(result?.rows) || !extra.length
  return [...(hasOwn ? [{ name: text(result?.name, 80), columns: result?.columns, rows: result?.rows }] : []), ...extra].slice(0, MAX_TABLES)
}

function freeName (wanted, tables) {
  let name = wanted
  while (name && tables.some(known => known.name === name)) name = `${name} *`
  return name
}

export function readAddonResult (result, maxRows = MAX_STEP_ROWS) {
  const tables = []
  for (const entry of tablesIn(result)) {
    const read = readTable(entry, maxRows)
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
  const number = (value) => (typeof value === 'number' && Number.isFinite(value) ? value : null)
  const datasets = []
  for (const entry of series.slice(0, MAX_CHART_SERIES)) {
    const values = firstList(entry?.values, entry?.data)
    if (!values) continue
    const data = x.map((_, index) => number(values[index]))
    if (data.some(value => value !== null)) datasets.push({ label: text(entry.label, 80), data })
  }
  if (!datasets.length) return { problem: 'invalid' }
  const labels = x.map(value => (typeof value === 'number' && Number.isFinite(value) ? String(Math.round(value * 1e6) / 1e6) : text(value, 60)))
  const kind = ADDON_CHART_KINDS.includes(String(chart.kind || '').toLowerCase()) ? String(chart.kind).toLowerCase() : 'line'
  return {
    chart: {
      kind,
      title: text(chart.title, 120),
      labels,
      datasets,
      xTitle: text(chart.xLabel ?? chart.xTitle, 80),
      yTitle: text(chart.yLabel ?? chart.yTitle, 80)
    }
  }
}

const BRIDGE = String.raw`(function () {
  'use strict';
  var handler = null,
    pending = null;
  function send(action, payload) {
    try {
      parent.postMessage({ source: 'eeg-analysis', action: action, payload: payload }, '*');
    } catch (e) {}
  }
  function fail(e) {
    send('error', { message: String((e && e.message) || e).slice(0, 500) });
  }
  function run(input) {
    var out;
    try {
      out = handler(input);
    } catch (e) {
      fail(e);
      return;
    }
    Promise.resolve(out).then(function (r) {
      var plain;
      try {
        plain = JSON.parse(JSON.stringify(r == null ? {} : r));
      } catch (e) {
        fail(e);
        return;
      }
      send('result', plain);
    }, fail);
  }
  var api = {
    analysis: function (fn) {
      if (typeof fn !== 'function' || handler) {
        return;
      }
      handler = fn;
      if (pending) {
        var p = pending;
        pending = null;
        run(p);
      }
    },
    log: function () {}
  };
  Object.defineProperty(window, 'eeg', {
    value: Object.freeze(api),
    writable: false,
    configurable: false,
    enumerable: true
  });
  window.addEventListener('message', function (event) {
    var d = event.data || {};
    if (event.source !== parent || d.source !== 'eeg-host' || d.action !== 'run') {
      return;
    }
    if (handler) {
      run(d.input || {});
    } else {
      pending = d.input || {};
    }
  });
  window.addEventListener('error', function (event) {
    send('error', { message: String(event.message || 'Fehler'), line: event.lineno || 0 });
  });
  window.addEventListener('unhandledrejection', function (event) {
    fail(event.reason);
  });
  document.addEventListener('DOMContentLoaded', function () {
    send('ready', {});
  });
})();`.replace(/\n\s*/g, ' ')

export function buildAnalysisSrcdoc (code) {
  const head = `<meta http-equiv="Content-Security-Policy" content="${FRAME_CSP}"><script>${BRIDGE}<\/script>`
  return insertHead(code, head)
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
    .filter(
      ([, attributes]) =>
        !/\btype\s*=/i.test(attributes) || /\btype\s*=\s*["']?(?:text\/javascript|application\/javascript|module)\b/i.test(attributes)
    )
    .map((match) => match[2])
}

export const needsPage = (code) => PAGE_CODE.test(addonScripts(code).join('\n'))

export function runAnalysisAddon (code, input, options = {}) {
  const plain = String(code || '')
  if (pythonCode(plain))
    return runInWorker({ language: 'python', code: pythonCode(plain), manifest: checkAnalysisAddon(plain).manifest }, input, options)
  return needsPage(plain)
    ? runInPage(plain, input, options)
    : runInWorker({ language: 'js', code: plain, scripts: addonScripts(plain) }, input, options)
}

function runInPage (code, input, { timeoutMs = RUN_TIMEOUT_MS } = {}) {
  return new Promise((resolve) => {
    const frame = hiddenFrame()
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
