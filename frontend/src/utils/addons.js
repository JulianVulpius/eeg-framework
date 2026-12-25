import { formatDayClock, localDay } from './dates'

export const MAX_HTML_BYTES = 300000
export const MAX_JSON_CHARS = 200000
export const MAX_TEXT_CHARS = 10000
export const MAX_MEDIA_BYTES = 15 * 1024 * 1024
export const DEFAULT_HEIGHT = 480
const MIN_HEIGHT = 200
const MAX_HEIGHT = 1600

export const OUTPUT_TYPES = ['number', 'integer', 'text', 'boolean', 'json']
const OUTPUT_ALIASES = {
  float: 'number', double: 'number', decimal: 'number', zahl: 'number', kommazahl: 'number',
  int: 'integer', ganzzahl: 'integer', string: 'text', str: 'text', bool: 'boolean',
  'ja/nein': 'boolean', 'yes/no': 'boolean', object: 'json', array: 'json', list: 'json', liste: 'json'
}
export const SETTING_TYPES = ['integer', 'number', 'text', 'boolean', 'choice']
const SETTING_ALIASES = {
  ...Object.fromEntries(Object.entries(OUTPUT_ALIASES).filter(([, v]) => v !== 'json')),
  select: 'choice', auswahl: 'choice', options: 'choice', enum: 'choice'
}
export const COMPLETED_KEY = '_completed_at'
export const DURATION_KEY = '_duration_s'

export const KEY_PATTERN = /^[A-Za-z][A-Za-z0-9_]{0,39}$/
const TRIGGER_PATTERN = /^[A-Za-z0-9_.:-]{1,20}$/
const manifestOf = (id) => new RegExp(`<script\\b[^>]*\\bid\\s*=\\s*["']${id}["'][^>]*>([\\s\\S]*?)</script\\s*>`, 'i')
const FENCE = /```[A-Za-z0-9_-]*[ \t]*\n([\s\S]*?)```/g
const EXTERNAL = /(?:\b(?:src|href)\s*=\s*["']?\s*|url\(\s*["']?|@import\s+["'])((?:https?:)?\/\/[^\s"'<>)]+)/i
export const STORAGE = /\b(?:localStorage|sessionStorage|indexedDB)\b|document\.cookie/
export const DIALOG = /(?<![\w.$])(?:window\.)?(?:alert|confirm|prompt)\s*\(/
export const NETWORK = /\bfetch\s*\(|\bXMLHttpRequest\b|\bWebSocket\b|navigator\.sendBeacon/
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

const toNumber = (value) => {
  if (value === null || value === undefined || value === '' || typeof value === 'boolean') return null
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
const isGiven = (value) => value !== null && value !== undefined

const readSetting = {
  number (setting, value) {
    const number = toNumber(value)
    if (number === null || (setting.type === 'integer' && !Number.isInteger(number))) return null
    const raised = isGiven(setting.min) ? Math.max(setting.min, number) : number
    const allowed = isGiven(setting.max) ? Math.min(setting.max, raised) : raised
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
  if (!isGiven(value) || value === '') return [instead, false]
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

export function checkCode (code, manifest) {
  const notes = []
  const external = EXTERNAL.exec(code)
  if (external) notes.push(note('external_url', { url: external[1].slice(0, 80) }))
  if (STORAGE.test(code)) notes.push(note('storage_used'))
  if (DIALOG.test(code)) notes.push(note('dialog_used'))
  if (NETWORK.test(code)) notes.push(note('network_used'))
  if (!COMPLETE.test(code)) notes.push(note('no_complete_call'))
  if (REDEFINE.test(code)) notes.push(note('eeg_redefined'))
  if (ENDLESS_LOOP.test(code)) notes.push(note('endless_loop'))
  if (BUSY_WAIT.test(code)) notes.push(note('busy_wait'))
  const declared = new Set(manifest.triggers.map(t => t.code))
  const used = [...new Set([...code.matchAll(TRIGGER_CALL)].map(m => m[1] || m[2]))].filter(c => !declared.has(c)).sort()
  if (used.length) notes.push(note('trigger_undeclared', { codes: used.slice(0, 10).join(', ') }))
  return notes
}

const utf8Length = (value) => new TextEncoder().encode(value).length

export function checkAddon (input) {
  const { code, cleaned } = cleanCode(input)
  try {
    if (!code) throw new AddonCheckError('code_empty')
    const size = utf8Length(code)
    if (size > MAX_HTML_BYTES) throw new AddonCheckError('code_too_large', { max_kb: MAX_HTML_BYTES / 1000, kb: Math.floor(size / 1000) })
    const { manifest, notes } = normalizeManifest(parseManifest(code))
    return {
      ok: true, code, manifest, error: null,
      notes: [...(cleaned ? [note('cleaned')] : []), ...notes, ...checkCode(code, manifest)]
    }
  } catch (error) {
    if (!(error instanceof AddonCheckError)) throw error
    return { ok: false, code, manifest: null, notes: [], error: { code: error.code, params: error.params } }
  }
}

export function cleanSettings (settings, values) {
  const given = values && typeof values === 'object' ? values : {}
  return Object.fromEntries((settings || []).map(s => [s.key, settingValue(s, given[s.key], s.default)[0]]))
}

export const FRAME_CSP = "default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval'; style-src 'unsafe-inline'; " +
  "img-src data: blob:; media-src data: blob:; font-src data:; connect-src 'none'; form-action 'none'"

const BRIDGE = String.raw`(function () {
  'use strict';
  var C = __CONFIG__;
  var started = Date.now();
  var seq = 0;
  var waiting = {};
  var done = false;
  function send(action, payload) {
    try {
      parent.postMessage({ source: 'eeg-addon', action: action, payload: payload }, '*');
    } catch (e) {}
  }
  function now() {
    try {
      return (performance.timeOrigin || 0) + performance.now();
    } catch (e) {
      return Date.now();
    }
  }
  function plain(values) {
    if (!values || typeof values !== 'object' || Array.isArray(values)) {
      return {};
    }
    try {
      return JSON.parse(JSON.stringify(values));
    } catch (e) {
      return {};
    }
  }
  var api = {
    settings: Object.freeze(C.settings || {}),
    media: Object.freeze(
      (C.media || []).map(function (m) {
        return Object.freeze(m);
      })
    ),
    language: C.language || 'de',
    mode: C.mode || 'run',
    session: Number(C.session) || 0,
    save: function (values) {
      send('save', { values: plain(values) });
    },
    complete: function (values) {
      if (done) {
        return;
      }
      done = true;
      send('complete', { values: plain(values), duration_s: (Date.now() - started) / 1000 });
    },
    trigger: function (code, label) {
      var id = ++seq;
      send('trigger', { id: id, code: String(code), label: label == null ? '' : String(label), t: now() });
      return new Promise(function (resolve) {
        waiting[id] = resolve;
        setTimeout(function () {
          if (waiting[id]) {
            delete waiting[id];
            resolve({ ok: false, timeout: true });
          }
        }, 3000);
      });
    },
    next: function () {
      send('next', {});
    },
    log: function () {
      var parts = [];
      for (var i = 0; i < arguments.length; i++) {
        var a = arguments[i];
        try {
          parts.push(typeof a === 'string' ? a : JSON.stringify(a));
        } catch (e) {
          parts.push(String(a));
        }
      }
      send('log', { text: parts.join(' ').slice(0, 2000) });
    }
  };
  Object.defineProperty(window, 'eeg', {
    value: Object.freeze(api),
    writable: false,
    configurable: false,
    enumerable: true
  });
  window.addEventListener('message', function (event) {
    var d = event.data || {};
    if (event.source !== parent || d.source !== 'eeg-host') {
      return;
    }
    if (d.action === 'trigger-result' && waiting[d.id]) {
      var r = waiting[d.id];
      delete waiting[d.id];
      r(d.result || {});
    }
  });
  window.addEventListener('error', function (event) {
    send('error', { message: String(event.message || 'Fehler'), line: event.lineno || 0, column: event.colno || 0 });
  });
  window.addEventListener('unhandledrejection', function (event) {
    var r = event.reason;
    send('error', { message: 'Promise: ' + String((r && r.message) || r), line: 0, column: 0 });
  });
  document.addEventListener('DOMContentLoaded', function () {
    send('ready', {});
    try {
      window.focus();
    } catch (e) {}
  });
  send('alive', {});
  setInterval(function () {
    send('alive', {});
  }, 1000);
})();`.replace(/\n\s*/g, ' ')

export const STALL_MS = 5000
export const FIRST_BEAT_MS = 10000

export function isStalled ({ now, lastBeat, beats = 0, visible = true }) {
  if (!visible) return false
  return now - lastBeat > (beats > 0 ? STALL_MS : FIRST_BEAT_MS)
}

export function frameDelayMs (sentAt, handledAt) {
  if (sentAt === null || sentAt === undefined || !Number.isFinite(sentAt) || !Number.isFinite(handledAt)) return null
  const delay = handledAt - sentAt
  if (delay < -1 || delay > 10000) return null
  return Math.max(0, Math.round(delay * 100) / 100)
}

export function hostTime () {
  try {
    return (performance.timeOrigin || 0) + performance.now()
  } catch {
    return Date.now()
  }
}

export function scriptJson (value) {
  return JSON.stringify(value)
    .replace(/</g, '\\u003c').replace(/>/g, '\\u003e').replace(/&/g, '\\u0026')
    .replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029')
}

export function insertHead (code, head) {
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

export function buildSrcdoc (code, config = {}) {
  const head = `<meta http-equiv="Content-Security-Policy" content="${FRAME_CSP}">` +
    `<script>${BRIDGE.replace('__CONFIG__', () => scriptJson({
      settings: config.settings || {}, media: config.media || [], language: config.language || 'de', mode: config.mode || 'run',
      session: Number(config.session) || 0
    }))}<\/script>`
  return insertHead(code, head)
}

const asObject = (value) => (value && typeof value === 'object' ? value : {})
const plainAction = (payload, action) => ({ action })

const FRAME_ACTIONS = {
  ready: plainAction,
  next: plainAction,
  alive: plainAction,
  save: (payload) => ({ action: 'save', values: asObject(payload.values) }),
  complete (payload) {
    const duration = toNumber(payload.duration_s)
    return {
      action: 'complete', values: asObject(payload.values),
      duration_s: duration === null ? null : Math.max(0, Math.round(duration * 100) / 100)
    }
  },
  trigger (payload) {
    const code = text(payload.code, 40)
    if (!TRIGGER_PATTERN.test(code)) return null
    const message = { action: 'trigger', id: Number(payload.id) || 0, code, label: text(payload.label, 200) }
    return Number.isFinite(payload.t) ? { ...message, sentAt: payload.t } : message
  },
  log: (payload) => ({ action: 'log', text: text(payload.text, 2000) }),
  error: (payload) => ({ action: 'error', message: text(payload.message, 500), line: Number(payload.line) || 0 })
}

export function readFrameMessage (data) {
  if (!data || typeof data !== 'object' || data.source !== 'eeg-addon') return null
  if (typeof data.action !== 'string' || !Object.hasOwn(FRAME_ACTIONS, data.action)) return null
  return FRAME_ACTIONS[data.action](asObject(data.payload), data.action)
}

export function outputValue (type, value) {
  if (value === null || value === undefined) return undefined
  if (type === 'number' || type === 'integer') {
    const number = typeof value === 'number' ? value : toNumber(value)
    if (number === null || !Number.isFinite(number)) return undefined
    if (type === 'integer') return Number.isInteger(number) ? String(number) : String(Math.round(number))
    return String(number)
  }
  if (type === 'boolean') {
    if (typeof value === 'boolean') return value ? 'true' : 'false'
    const lowered = String(value).trim().toLowerCase()
    if (['true', '1', 'yes', 'ja'].includes(lowered)) return 'true'
    if (['false', '0', 'no', 'nein'].includes(lowered)) return 'false'
    return undefined
  }
  if (type === 'json') {
    let json
    try { json = JSON.stringify(value) } catch { return undefined }
    return json && json.length <= MAX_JSON_CHARS ? json : undefined
  }
  const asText = typeof value === 'object' ? JSON.stringify(value) : String(value)
  return asText.slice(0, MAX_TEXT_CHARS)
}

export function outputPayload (values, outputs, outputsMap) {
  const types = Object.fromEntries((outputs || []).map(o => [o.key, o.type]))
  types[COMPLETED_KEY] = 'text'
  types[DURATION_KEY] = 'number'
  const payload = []
  const rejected = []
  for (const [key, raw] of Object.entries(values || {})) {
    const definitionId = (outputsMap || {})[key]
    if (!types[key] || !definitionId) { rejected.push(key); continue }
    const value = outputValue(types[key], raw)
    if (value === undefined) {
      if (raw !== null && raw !== undefined) rejected.push(key)
      continue
    }
    payload.push({ definition_id: definitionId, value })
  }
  return { values: payload, rejected }
}

export function triggerStatus (result) {
  if (result?.ok) return 'confirmed'
  if (!result?.sent) return 'not_sent'
  return result.acked ? 'udp_failed' : 'unconfirmed'
}

export function localTimestamp (date = new Date()) {
  return `${localDay(date)} ${formatDayClock(date)}`
}

export function addonText (kind, item, t, te) {
  if (!item) return ''
  const key = `addons.${kind}.${item.code}`
  return te && te(key) ? t(key, item.params || {}) : item.code
}
