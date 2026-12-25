import jsBridge from '@/addons/worker/js-bridge.js?raw'
import pythonHost from '@/addons/worker/python-host.js?raw'
import pythonBridge from '@/addons/worker/bridge.py?raw'
import { neededLibraries } from '@/utils/addons/pythonLibraries'
import { loadPythonFiles } from '@/utils/addons/pythonPack'

const JS_TIMEOUT_MS = 30000
const PYTHON_TIMEOUT_MS = 180000
export const RECORDING_TIMEOUT_MS = 300000
const OPEN_TIMEOUT_MS = 20000
const BOOT_TIMEOUT_MS = 180000
const MAX_PYTHON = 2

const problem = (code, params = {}) => ({ error: { code, params } })
const scriptText = (value) => JSON.stringify(value).replace(/</g, '\\u003c')

export function hiddenFrame () {
  const frame = document.createElement('iframe')
  frame.setAttribute('sandbox', 'allow-scripts')
  frame.setAttribute('aria-hidden', 'true')
  frame.setAttribute('tabindex', '-1')
  frame.style.cssText = 'position:absolute;width:0;height:0;border:0;visibility:hidden'
  return frame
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

export class AddonRunner {
  constructor ({ language = 'js', code, manifest = null, scripts = [], onStatus = null }) {
    Object.assign(this, { language, code, manifest, scripts, onStatus })
    this.waiting = null
    this.stopped = false
    this.starting = null
  }

  start () {
    if (!this.starting) this.starting = this.open()
    return this.starting
  }

  say (step, params = {}) {
    this.onStatus?.({ step, ...params })
  }

  async open () {
    let python = null
    if (this.language === 'python') {
      this.say('files')
      python = await loadPythonFiles(neededLibraries(this.manifest), (done, total) => this.say('files', { done, total }))
      if (python.error) {
        this.stop()
        return python
      }
      if (this.stopped) return problem('addon_stopped')
    }
    const opened = await this.openFrame(python)
    if (opened.error) this.stop()
    return opened
  }

  openFrame (python) {
    return new Promise((resolve) => {
      const frame = hiddenFrame()
      this.frame = frame
      let timer = setTimeout(() => resolve(problem('addon_frame')), OPEN_TIMEOUT_MS)
      this.settle = (answer) => { clearTimeout(timer); resolve(answer) }
      const post = (message) => frame.contentWindow?.postMessage({ source: 'eeg-host', ...message }, '*', message.transfer || [])
      this.post = post
      this.onMessage = (event) => {
        if (event.source !== frame.contentWindow || event.data?.source !== 'eeg-runner') return
        const { action, payload } = event.data
        if (action === 'open') {
          post({ action: 'start', worker: python ? pythonHost : `${jsBridge}\nself.__load(${scriptText(this.scripts)})` })
        } else if (action === 'started' && python) {
          clearTimeout(timer)
          timer = setTimeout(() => resolve(problem('addon_timeout', { s: BOOT_TIMEOUT_MS / 1000 })), BOOT_TIMEOUT_MS)
          this.say('start')
          const files = Object.fromEntries(python.files.map(({ name, buffer }) => [name, buffer.slice(0)]))
          const transfer = Object.values(files)
          post({ action: 'post', transfer, message: {
            action: 'boot', files, lock: python.lock, libraries: neededLibraries(this.manifest), bridge: pythonBridge,
            code: this.code
          } })
        } else if (action === 'message') {
          this.receive(payload || {})
        } else if (action === 'crash') {
          this.receive({ action: 'error', payload: { message: payload?.message } })
        }
      }
      window.addEventListener('message', this.onMessage)
      frame.src = `${import.meta.env.BASE_URL}addon-runner.html`
      document.body.appendChild(frame)
    })
  }

  receive ({ action, payload = {} }) {
    if (action === 'status') this.say(payload.step)
    else if (action === 'ready') this.settle({ ok: true })
    else if (action === 'result' && this.waiting) this.waiting({ result: payload })
    else if (action === 'error') {
      const answer = problem('addon_failed', { message: String(payload.message || '?').slice(0, 1500) })
      if (this.waiting) this.waiting(answer)
      else this.settle(answer)
    }
  }

  async run (input, { timeoutMs, transfer = [] } = {}) {
    const started = await this.start()
    if (started.error) return started
    if (this.stopped) return problem('addon_stopped')
    this.say('run')
    const limit = timeoutMs || (this.language === 'python' ? PYTHON_TIMEOUT_MS : JS_TIMEOUT_MS)
    return new Promise((resolve) => {
      const timer = setTimeout(() => {
        this.waiting = null
        this.stop()
        resolve(problem('addon_timeout', { s: Math.round(limit / 1000) }))
      }, limit)
      this.waiting = (answer) => {
        clearTimeout(timer)
        this.waiting = null
        resolve(answer)
      }
      this.post({ action: 'post', transfer, message: { action: 'run', input } })
    })
  }

  stop () {
    if (this.stopped) return
    this.stopped = true
    window.removeEventListener('message', this.onMessage)
    this.frame?.remove()
    this.settle?.(problem('addon_stopped'))
    this.waiting?.(problem('addon_stopped'))
  }
}

const pythons = new Map()

export function pythonRunner (addon, onStatus = null) {
  const key = fingerprint(addon.code)
  let runner = pythons.get(key)
  if (!runner || runner.stopped) runner = new AddonRunner({ language: 'python', ...addon })
  runner.onStatus = onStatus
  pythons.delete(key)
  pythons.set(key, runner)
  while (pythons.size > MAX_PYTHON) {
    const idle = [...pythons].find(([, other]) => other !== runner && !other.waiting)
    if (!idle) break
    idle[1].stop()
    pythons.delete(idle[0])
  }
  return runner
}

export function stopPythons () {
  for (const runner of pythons.values()) runner.stop()
  pythons.clear()
}

export async function runInWorker (addon, input, { timeoutMs, onStatus = null } = {}) {
  const plain = JSON.parse(JSON.stringify(input))
  if (addon.language === 'python') {
    const runner = pythonRunner(addon, onStatus)
    const before = runner.queue || Promise.resolve()
    const answer = before.then(() => runner.run(plain, { timeoutMs }))
    runner.queue = answer.catch(() => null)
    return answer
  }
  const runner = new AddonRunner({ ...addon, onStatus })
  try {
    return await runner.run(plain, { timeoutMs })
  } finally {
    runner.stop()
  }
}
