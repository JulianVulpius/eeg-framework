import { FRAME_CSP, insertHead } from '@/utils/addons/addonFrame'
import { hiddenFrame, runInWorker } from '@/utils/addons/addonRunner'
import { text } from '@/utils/addons/addons'
import { addonScripts, checkAnalysisAddon, needsPage, pythonCode } from '@/utils/addons/analysisAddons'

const RUN_TIMEOUT_MS = 30000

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

function buildAnalysisSrcdoc (code) {
  const head = `<meta http-equiv="Content-Security-Policy" content="${FRAME_CSP}"><script>${BRIDGE}<\/script>`
  return insertHead(code, head)
}

function readAnalysisMessage (data) {
  if (!data || typeof data !== 'object' || data.source !== 'eeg-analysis') return null
  const payload = data.payload && typeof data.payload === 'object' ? data.payload : {}
  if (data.action === 'ready') return { action: 'ready' }
  if (data.action === 'result') return { action: 'result', result: payload }
  if (data.action === 'error') return { action: 'error', message: text(payload.message, 500), line: Number(payload.line) || 0 }
  return null
}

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
