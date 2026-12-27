import {
  DIALOG, ENDLESS_LOOP, NETWORK, STORAGE, AddonCheckError, checkedCode, keyOf, listIn, normalizeManifest,
  note, parseManifest, settingValue, text
} from '@/utils/addons/addons'
import { fail } from '@/utils/analysis'
import { LIBRARY_IMPORTS } from '@/utils/addons/pythonLibraries'

export const MAX_SOURCE_ROWS = 5000
export const MAX_RECORDING_ROWS = 20000
const ADDON_KINDS = ['source', 'step', 'recording']
const SIGNALS = ['eeg', 'pulse', 'any']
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

function normalizeAnalysisManifest (data, code = '') {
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

export const checkAnalysisAddon = (input) => checkedCode(input, (code) => {
  const { manifest, notes } = normalizeAnalysisManifest(parseManifest(code, 'eeg-analysis'), code)
  return { manifest, notes: [...notes, ...(manifest.language === 'python' ? pythonHints(code) : scriptHints(code, manifest.kind))] }
})

export function addonSettings (manifest, values, table) {
  const given = values && typeof values === 'object' ? values : {}
  const settings = {}
  const missing = []
  for (const setting of manifest?.settings || []) {
    const { key, type } = setting
    if (type === 'column') {
      const column = (table?.columns || []).find(entry => entry.key === given[key])
      settings[key] = column && (!setting.numbers || column.type === 'number') ? column.key : ''
    } else if (READS_RECORDING.includes(type)) {
      settings[key] = text(given[key] ?? setting.default, 150)
    } else {
      settings[key] = settingValue(setting, given[key], setting.default)[0]
      continue
    }
    if (!settings[key] && !setting.optional) missing.push(setting.label)
  }
  return { settings, missing }
}

const PAGE_CODE = /\bdocument\b|\bDOMParser\b|\bnew\s+Image\b|\bwindow\.(?:onload|addEventListener)\b|\brequestAnimationFrame\b/
const SCRIPTS = /<script\b([^>]*)>([\s\S]*?)<\/script\s*>/gi

export const settingsMissing = (names) => fail('addon_choose', { names: names.join(', ') })

export function addonScripts (code) {
  return [...String(code || '').matchAll(SCRIPTS)]
    .filter(
      ([, attributes]) =>
        !/\btype\s*=/i.test(attributes) || /\btype\s*=\s*["']?(?:text\/javascript|application\/javascript|module)\b/i.test(attributes)
    )
    .map((match) => match[2])
}

export const needsPage = (code) => PAGE_CODE.test(addonScripts(code).join('\n'))
