import { formatDayClock, localDay } from '@/utils/dates'
import { isGiven } from '@/utils/values'

const MAX_HTML_BYTES = 300000
const MAX_JSON_CHARS = 200000
const MAX_TEXT_CHARS = 10000
export const MAX_MEDIA_BYTES = 15 * 1024 * 1024
const DEFAULT_HEIGHT = 480
const MIN_HEIGHT = 200
const MAX_HEIGHT = 1600

const OUTPUT_TYPES = ['number', 'integer', 'text', 'boolean', 'json']
const OUTPUT_ALIASES = {
  float: 'number', double: 'number', decimal: 'number', zahl: 'number', kommazahl: 'number',
  int: 'integer', ganzzahl: 'integer', string: 'text', str: 'text', bool: 'boolean',
  'ja/nein': 'boolean', 'yes/no': 'boolean', object: 'json', array: 'json', list: 'json', liste: 'json'
}
const SETTING_TYPES = ['integer', 'number', 'text', 'boolean', 'choice']
const SETTING_ALIASES = {
  ...Object.fromEntries(Object.entries(OUTPUT_ALIASES).filter(([, v]) => v !== 'json')),
  select: 'choice', auswahl: 'choice', options: 'choice', enum: 'choice'
}
export const COMPLETED_KEY = '_completed_at'
export const DURATION_KEY = '_duration_s'

const KEY_PATTERN = /^[A-Za-z][A-Za-z0-9_]{0,39}$/
export const TRIGGER_PATTERN = /^[A-Za-z0-9_.:-]{1,20}$/
const manifestOf = (id) => new RegExp(`<script\\b[^>]*\\bid\\s*=\\s*["']${id}["'][^>]*>([\\s\\S]*?)</script\\s*>`, 'i')
const FENCE = /```[A-Za-z0-9_-]*[ \t]*\n([\s\S]*?)```/g
const EXTERNAL = /(?:\b(?:src|href)\s*=\s*["']?\s*|url\(\s*["']?|@import\s+["'])((?:https?:)?\/\/[^\s"'<>)]+)/i
export const STORAGE = /\b(?:localStorage|sessionStorage|indexedDB)\b|document\.cookie/
export const DIALOG = /(?<![\w.$])(?:window\.)?(?:alert|confirm|prompt)\s*\(/
export const NETWORK = /\bfetch\s*\(|\bXMLHttpRequest\b|\bWebSocket\b|\bRTCPeerConnection\b|navigator\.sendBeacon/
const COMPLETE = /\beeg\.complete\s*\(/
const REDEFINE = /\b(?:const|let|var|function)\s+eeg\b|\bwindow\.eeg\s*=(?!=)/
export const ENDLESS_LOOP = /\bwhile\s*\(\s*(?:true|1|!0)\s*\)|\bfor\s*\(\s*;\s*;\s*\)/
const BUSY_WAIT = /\bwhile\s*\([^()]*(?:Date\.now|performance\.now)\s*\(\s*\)[^()]*\)\s*(?:\{\s*\}|;)/
const TRIGGER_CALL = /\beeg\.trigger\s*\(\s*(?:["']([^"'\n]{1,40})["']|(\d{1,20})\b)/g

export class AddonCheckError extends Error {
  constructor (code, params = {}) {
    super(code)
    this.code = code
    this.params = params
  }
}

export const note = (code, params = {}) => ({ code, params })
export const text = (value, limit) => String(value ?? '').trim().slice(0, limit)

export const toNumber = (value) => {
  if (!isGiven(value) || typeof value === 'boolean') return null
  const number = Number(String(value).replace(',', '.'))
  return Number.isFinite(number) ? number : null
}

const typeOf = (value, allowed, aliases) => {
  const name = String(value ?? '').trim().toLowerCase()
  const mapped = aliases[name] || name
  return allowed.includes(mapped) ? mapped : null
}

export function cleanCode (input) {
  const raw = String(input ?? '').replace(/\r\n?/g, '\n').trim()
  let code = raw
  for (const match of raw.matchAll(FENCE)) {
    const block = match[1]
    if (block.includes('<') && (block.includes('eeg-addon') || block.toLowerCase().includes('<html'))) {
      code = block.trim()
      break
    }
  }
  let lower = code.toLowerCase()
  const starts = [lower.indexOf('<!doctype'), lower.indexOf('<html')].filter(i => i >= 0)
  if (starts.length && Math.min(...starts) > 0) {
    code = code.slice(Math.min(...starts))
    lower = code.toLowerCase()
  }
  const end = lower.lastIndexOf('</html>')
  if (end >= 0) code = code.slice(0, end + '</html>'.length)
  code = code.trim()
  return { code, cleaned: code !== raw }
}

export function parseManifest (code, id = 'eeg-addon') {
  const match = manifestOf(id).exec(code || '')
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

const YES = ['true', '1', 'yes', 'ja', 'on']
const NO = ['false', '0', 'no', 'nein', 'off']
const isNumeric = (type) => type === 'integer' || type === 'number'
const isSet = (value) => value !== null && value !== undefined

const readSetting = {
  number (setting, value) {
    const number = toNumber(value)
    if (number === null || (setting.type === 'integer' && !Number.isInteger(number))) return null
    const raised = isSet(setting.min) ? Math.max(setting.min, number) : number
    const allowed = isSet(setting.max) ? Math.min(setting.max, raised) : raised
    return [setting.type === 'integer' ? Math.trunc(allowed) : allowed, allowed !== number]
  },
  boolean (setting, value) {
    const lowered = String(value).trim().toLowerCase()
    if (YES.includes(lowered)) return [true, false]
    return NO.includes(lowered) ? [false, false] : null
  },
  choice (setting, value) {
    const chosen = text(value, 100)
    return (setting.options || []).includes(chosen) ? [chosen, false] : null
  },
  text: (setting, value) => [text(value, 500), false]
}

const neutralValue = (setting) => {
  if (isNumeric(setting.type)) return setting.min ?? 0
  return { text: '', boolean: false, choice: (setting.options || [''])[0] }[setting.type]
}

export function settingValue (setting, value, fallback) {
  const instead = fallback === undefined ? neutralValue(setting) : fallback
  if (!isGiven(value)) return [instead, false]
  const read = readSetting[isNumeric(setting.type) ? 'number' : setting.type] || readSetting.text
  return read(setting, value) || [instead, true]
}

export function listIn (data, name, max) {
  const list = data[name] ?? []
  if (!Array.isArray(list)) throw new AddonCheckError(`${name}_not_list`)
  if (list.length > max) throw new AddonCheckError(`too_many_${name}`, { max })
  return list
}

export function keyOf (item, kind, seen) {
  const key = text(item.key, 60)
  if (!KEY_PATTERN.test(key)) throw new AddonCheckError(`${kind}_key_invalid`, { key })
  if (seen.has(key.toLowerCase())) throw new AddonCheckError(`${kind}_key_twice`, { key })
  seen.add(key.toLowerCase())
  return key
}

const TYPES = { output: [OUTPUT_TYPES, OUTPUT_ALIASES], setting: [SETTING_TYPES, SETTING_ALIASES] }

function headOf (item, kind, seen) {
  if (!item || typeof item !== 'object' || Array.isArray(item)) throw new AddonCheckError(`${kind}_not_object`)
  const key = keyOf(item, kind, seen)
  const type = typeOf(item.type || 'text', ...TYPES[kind])
  if (!type) throw new AddonCheckError(`${kind}_type_invalid`, { key, type: String(item.type) })
  return { key, label: text(item.label, 150) || key, type }
}

function limitsOf (item, type) {
  const limits = [toNumber(item.min), toNumber(item.max)]
  if (!limits.includes(null)) limits.sort((a, b) => a - b)
  const [min, max] = limits.map(limit => (limit !== null && type === 'integer' ? Math.round(limit) : limit))
  return { min, max }
}

function optionsOf (item, key) {
  const given = (Array.isArray(item.options) ? item.options : []).filter(option => ['string', 'number'].includes(typeof option))
  const options = [...new Set(given.map(option => text(option, 100)).filter(Boolean))]
  if (!options.length) throw new AddonCheckError('setting_options_missing', { key })
  return options.slice(0, 50)
}

function normalizeSetting (item, seen, notes) {
  const setting = { ...headOf(item, 'setting', seen), help: text(item.help || item.description, 300) }
  if (isNumeric(setting.type)) Object.assign(setting, limitsOf(item, setting.type))
  if (setting.type === 'choice') setting.options = optionsOf(item, setting.key)
  const [value, isFixed] = settingValue(setting, item.default, undefined)
  if (isFixed) notes.push(note('setting_default_fixed', { key: setting.key }))
  return { ...setting, default: value }
}

function normalizeTriggers (list) {
  const triggers = new Map()
  for (const raw of list) {
    const item = raw && typeof raw === 'object' ? raw : { code: raw }
    const code = text(item.code, 40)
    if (!TRIGGER_PATTERN.test(code)) throw new AddonCheckError('trigger_code_invalid', { code })
    if (!triggers.has(code)) triggers.set(code, { code, label: text(item.label, 100) })
  }
  return [...triggers.values()]
}

const heightOf = (value) => {
  const height = toNumber(value)
  return height === null ? DEFAULT_HEIGHT : Math.round(Math.min(MAX_HEIGHT, Math.max(MIN_HEIGHT, height)))
}

export function normalizeManifest (data) {
  const name = text(data.name, 100)
  if (!name) throw new AddonCheckError('name_missing')
  const notes = []
  const outputKeys = new Set()
  const outputs = listIn(data, 'outputs', 30).map(item => ({ ...headOf(item, 'output', outputKeys), unit: text(item.unit, 20) }))
  const settingKeys = new Set()
  const settings = listIn(data, 'settings', 20).map(item => normalizeSetting(item, settingKeys, notes))
  const triggers = normalizeTriggers(listIn(data, 'triggers', 30))
  return {
    manifest: {
      name, version: text(data.version, 20), description: text(data.description, 500), outputs, settings, triggers, height: heightOf(data.height)
    },
    notes
  }
}

const HINTS = [
  ['storage_used', code => STORAGE.test(code)],
  ['dialog_used', code => DIALOG.test(code)],
  ['network_used', code => NETWORK.test(code)],
  ['no_complete_call', code => !COMPLETE.test(code)],
  ['eeg_redefined', code => REDEFINE.test(code)],
  ['endless_loop', code => ENDLESS_LOOP.test(code)],
  ['busy_wait', code => BUSY_WAIT.test(code)]
]

function hintsIn (code, manifest) {
  const external = EXTERNAL.exec(code)
  const declared = manifest.triggers.map(trigger => trigger.code)
  const called = [...code.matchAll(TRIGGER_CALL)].map(match => match[1] || match[2])
  const undeclared = [...new Set(called)].filter(trigger => !declared.includes(trigger)).sort()
  return [
    ...(external ? [note('external_url', { url: external[1].slice(0, 80) })] : []),
    ...HINTS.filter(([, isFound]) => isFound(code)).map(([name]) => note(name)),
    ...(undeclared.length ? [note('trigger_undeclared', { codes: undeclared.slice(0, 10).join(', ') })] : [])
  ]
}

const utf8Length = (value) => new TextEncoder().encode(value).length

export function checkedCode (input, read) {
  const { code, cleaned } = cleanCode(input)
  try {
    if (!code) throw new AddonCheckError('code_empty')
    const size = utf8Length(code)
    if (size > MAX_HTML_BYTES) throw new AddonCheckError('code_too_large', { max_kb: MAX_HTML_BYTES / 1000, kb: Math.floor(size / 1000) })
    const { manifest, notes } = read(code)
    return { ok: true, code, manifest, error: null, notes: [...(cleaned ? [note('cleaned')] : []), ...notes] }
  } catch (error) {
    if (!(error instanceof AddonCheckError)) throw error
    return { ok: false, code, manifest: null, notes: [], error: { code: error.code, params: error.params } }
  }
}

export const checkAddon = (input) => checkedCode(input, (code) => {
  const { manifest, notes } = normalizeManifest(parseManifest(code))
  return { manifest, notes: [...notes, ...hintsIn(code, manifest)] }
})

export function cleanSettings (settings, values) {
  const given = values && typeof values === 'object' ? values : {}
  const valueOf = (setting) => settingValue(setting, given[setting.key], setting.default)[0]
  return Object.fromEntries((settings || []).map(setting => [setting.key, valueOf(setting)]))
}

const numberOutput = (value) => {
  const number = typeof value === 'number' ? value : toNumber(value)
  return number === null || !Number.isFinite(number) ? undefined : number
}
const OUTPUTS = {
  number: (value) => numberOutput(value)?.toString(),
  integer (value) {
    const number = numberOutput(value)
    return number === undefined ? undefined : String(Math.round(number))
  },
  boolean (value) {
    const word = String(value).trim().toLowerCase()
    if (['true', '1', 'yes', 'ja'].includes(word)) return 'true'
    return ['false', '0', 'no', 'nein'].includes(word) ? 'false' : undefined
  },
  json (value) {
    try {
      const json = JSON.stringify(value)
      return json && json.length <= MAX_JSON_CHARS ? json : undefined
    } catch { return undefined }
  },
  text: (value) => (typeof value === 'object' ? JSON.stringify(value) : String(value)).slice(0, MAX_TEXT_CHARS)
}

export function outputPayload (values, outputs, outputsMap) {
  const types = Object.fromEntries((outputs || []).map(output => [output.key, output.type]))
  types[COMPLETED_KEY] = 'text'
  types[DURATION_KEY] = 'number'
  const payload = []
  const rejected = []
  for (const [key, given] of Object.entries(values || {})) {
    const definitionId = (outputsMap || {})[key]
    const isKnown = types[key] && definitionId
    if (isKnown && !isSet(given)) continue
    const value = isKnown ? (OUTPUTS[types[key]] || OUTPUTS.text)(given) : undefined
    if (value === undefined) rejected.push(key)
    else payload.push({ definition_id: definitionId, value })
  }
  return { values: payload, rejected }
}

export function localTimestamp (date = new Date()) {
  return `${localDay(date)} ${formatDayClock(date)}`
}

export function analysisAddonText ({ code, params = {} }, t, te) {
  const key = [`builder.addon_check.${code}`, `addons.error.${code}`, `addons.note.${code}`].find(candidate => te(candidate))
  return key ? t(key, params) : code
}

export function addonText (kind, item, t, te) {
  if (!item) return ''
  const key = `addons.${kind}.${item.code}`
  return te && te(key) ? t(key, item.params || {}) : item.code
}
