import { TRIGGER_PATTERN, text, toNumber } from '@/utils/addons/addons'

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
