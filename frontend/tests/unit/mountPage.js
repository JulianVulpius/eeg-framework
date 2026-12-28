import { createRenderer, h, markRaw, ref, shallowReactive } from 'vue'
import { createI18n } from 'vue-i18n'
import { createMemoryHistory, createRouter } from 'vue-router'
import { AxiosError } from 'axios'
import { vi } from 'vitest'
import de from '@/locales/de.json'
import i18n from '@/i18n'

i18n.global.setLocaleMessage('de', de)
i18n.global.locale.value = 'de'
export const t = i18n.global.t

class ClassList extends Set {
  remove (name) { this.delete(name) }
  contains (name) { return this.has(name) }
  toggle (name, on = !this.has(name)) { on ? this.add(name) : this.delete(name); return on }
}

class PageNode {
  constructor (type, text = '') {
    Object.assign(this, {
      type, text, props: {}, children: [], parent: null, style: {}, listeners: {}, classList: new ClassList(),
      currentTime: 0, naturalWidth: 100, readyState: 4
    })
    markRaw(this)
  }

  get options () { return this.children }
  append (node) { insert(node, this) }
  addEventListener (name, run) { this.listeners[name] = run }
  removeEventListener (name) { delete this.listeners[name] }
  querySelector () { return null }
  querySelectorAll () { return [] }
  closest (selector) {
    const role = selector.match(/^\[role="(.+)"\]$/)?.[1]
    return (role ? this.props.role === role : this.type === selector) ? this : this.parent?.closest(selector) ?? null
  }
  getRootNode () { return this }
  contains () { return false }
  getAttribute (name) { return this.props[name] ?? null }
  setAttribute (name, value) { this.props[name] = value }
  dispatchEvent ({ type }) {
    let node = this
    const stopPropagation = () => { node = null }
    while (node) {
      const current = node
      fire(current, type, { target: this, stopPropagation })
      node = node && current.parent
    }
  }
  focus () {}
  setCustomValidity () {}
  scrollTo () {}
  decode () { return Promise.resolve() }
  play () { this.paused = false; return Promise.resolve() }
  pause () { this.paused = true }
  toJSON () { return `<${this.type}> ${textOf(this).slice(0, 80)}` }
}

const remove = (node) => {
  if (node.parent) node.parent.children = node.parent.children.filter(child => child !== node)
  node.parent = null
}
const insert = (node, parent, anchor = null) => {
  remove(node)
  const at = anchor ? parent.children.indexOf(anchor) : -1
  parent.children.splice(at < 0 ? parent.children.length : at, 0, node)
  node.parent = parent
}
const setText = (node, text) => { node.text = text }

const renderer = createRenderer({
  createElement: (type) => new PageNode(type),
  createText: (text) => new PageNode('#text', text),
  createComment: () => new PageNode('#comment'),
  setText,
  setElementText: (node, text) => { node.children = []; setText(node, text) },
  patchProp: (node, name, _before, value) => { node.props[name] = value },
  insert,
  remove,
  parentNode: (node) => node.parent,
  nextSibling: (node) => node.parent?.children[node.parent.children.indexOf(node) + 1] || null,
  querySelector: () => null,
  setScopeId: () => {},
  insertStaticContent: (text, parent, anchor) => {
    const node = new PageNode('#static', text)
    insert(node, parent, anchor)
    return [node, node]
  }
})

const everyNode = (node) => [node, ...node.children.flatMap(everyNode)]
export const textOf = (node) => `${node.text} ${node.children.map(textOf).join(' ')}`.replace(/\s+/g, ' ').trim()

export const fire = (node, name, details = {}) => {
  const run = [node.props[`on${name[0].toUpperCase()}${name.slice(1)}`], node.listeners[name]].flat().filter(Boolean)
  const event = { type: name, target: node, currentTarget: node, detail: 1, preventDefault () {}, stopPropagation () {}, ...details }
  return Promise.all(run.map(handler => handler(event)))
}

const partsIn = (vnode) => {
  if (!vnode || typeof vnode !== 'object') return []
  if (Array.isArray(vnode)) return vnode.flatMap(partsIn)
  if (vnode.component) return [vnode.component, ...partsIn(vnode.component.subTree)]
  return Array.isArray(vnode.children) ? partsIn(vnode.children) : []
}

export const pass = (ms = 0) => vi.advanceTimersByTimeAsync(ms)

export async function mountPage (component, props = {}, { path = '/', route = '/:any(.*)*' } = {}) {
  const router = createRouter({ history: createMemoryHistory(), routes: [route, '/:any(.*)*'].map(path => ({ path, component: { render: () => null } })) })
  await router.push(path)
  const given = shallowReactive({ ...props })
  const exposed = ref(null)
  const app = renderer.createApp({ render: () => h(component, { ...given, ref: exposed }) })
  app.use(router)
  const words = createI18n({ legacy: false, locale: 'de', messages: { de } })
  app.use(words)
  const root = new PageNode('root')
  app.mount(root)
  await pass()
  const nodes = (test) => everyNode(root).filter(typeof test === 'string' ? node => node.props['data-testid'] === test : test)
  const page = {
    root, router, props: given,
    get use () { return exposed.value },
    get text () { return textOf(root) },
    nodes,
    node: (test) => nodes(test)[0] || null,
    button: (label) => nodes(node => node.type === 'button' && textOf(node).includes(label))[0] || null,
    parts: (name) => partsIn(app._instance.subTree).filter(part => part.type.__name === name),
    click: async (target) => {
      const button = typeof target === 'string' ? page.button(target) : target
      if (!button) throw new Error(`no button "${target}" on the page: ${page.text}`)
      if (!button.props.disabled) await Promise.race([fire(button, 'click'), pass()])
      await pass()
    },
    speak: async (language) => { words.global.locale.value = language; await pass() },
    leave: async () => { app.unmount(); await pass() }
  }
  return page
}

export function fakeBrowser () {
  const browser = {
    broken: new Set(), stored: new Map(), listeners: {},
    asksOnClose: () => {
      let asked = false
      browser.listeners.beforeunload?.({ preventDefault: () => { asked = true } })
      return asked
    }
  }
  class Loader {
    set src (url) { setTimeout(() => (browser.broken.has(url) ? this.onerror?.() : (this.onload || this.oncanplaythrough)?.()), 1) }
  }
  vi.stubGlobal('window', globalThis)
  vi.stubGlobal('addEventListener', (name, run) => { browser.listeners[name] = run })
  vi.stubGlobal('removeEventListener', (name) => { delete browser.listeners[name] })
  vi.stubGlobal('Document', class {})
  vi.stubGlobal('ShadowRoot', class {})
  vi.stubGlobal('Image', Loader)
  vi.stubGlobal('document', Object.assign(new PageNode('document'), {
    createElement: () => new Loader(), documentElement: new PageNode('html'), fullscreenElement: null, visibilityState: 'visible'
  }))
  vi.stubGlobal('localStorage', {
    getItem: (key) => browser.stored.get(key) ?? null, setItem: (key, value) => browser.stored.set(key, String(value)),
    removeItem: (key) => browser.stored.delete(key)
  })
  vi.stubGlobal('requestAnimationFrame', (run) => setTimeout(() => run(performance.now()), 16))
  vi.stubGlobal('cancelAnimationFrame', (id) => clearTimeout(id))
  return browser
}

class Refusal extends Error {
  constructor (status, data) {
    super(status ? `Request failed with status code ${status}` : 'Network Error')
    Object.assign(this, { status, data })
  }
}
export const refused = (status, data = {}) => new Refusal(status, data)
export const offline = () => new Refusal(0)

export function fakeServer (client, answer = () => ({})) {
  const server = { answer, status: 200, calls: [], of: (part) => server.calls.filter(call => `${call.method} ${call.url}`.includes(part)) }
  client.defaults.adapter = async (config) => {
    const data = typeof config.data === 'string' ? JSON.parse(config.data) : config.data
    const call = { method: config.method, url: config.url, data, params: config.params, timeout: config.timeout, headers: config.headers }
    server.calls.push(call)
    try {
      return { data: await server.answer(call), status: server.status, headers: {}, config }
    } catch (why) {
      if (!(why instanceof Refusal)) throw why
      const response = why.status ? { status: why.status, data: why.data, headers: {}, config } : undefined
      throw new AxiosError(why.message, why.status ? AxiosError.ERR_BAD_REQUEST : AxiosError.ERR_NETWORK, config, null, response)
    }
  }
  return server
}

export function fakeEngine () {
  const engine = {
    markers: [], sockets: [], up: true, onMarker: () => {}, reply: () => ({}),
    to: (path) => engine.sockets.filter(socket => socket.url.endsWith(path) && socket.readyState === 1),
    say: (path, message) => engine.to(path).forEach(socket => socket.onmessage?.({ data: JSON.stringify(message) })),
    drop: () => { engine.up = false; engine.to('/ws').forEach(socket => socket.close()) }
  }
  vi.stubGlobal('WebSocket', class {
    static CONNECTING = 0
    static OPEN = 1

    constructor (url) {
      Object.assign(this, { url, readyState: 0 })
      engine.sockets.push(this)
      setTimeout(() => {
        if (this.readyState !== 0) return
        if (!engine.up) { this.close(); return }
        this.readyState = 1
        this.onopen?.()
        if (url.endsWith('/ws')) engine.say('/ws', { type: 'hello', udp_target: '127.0.0.1:1000', lsl_markers: true })
      }, 1)
    }

    send (raw) {
      const message = JSON.parse(raw)
      if (message.type !== 'trigger') return
      engine.markers.push(message)
      engine.onMarker(message)
      const answer = engine.reply(message)
      const data = JSON.stringify({ type: 'ack', id: message.id, ok: true, udp: 'sent', ...answer })
      if (answer) setTimeout(() => this.onmessage?.({ data }), 2)
    }

    close () {
      if (this.readyState === 3) return
      this.readyState = 3
      setTimeout(() => this.onclose?.(), 1)
    }
  })
  return engine
}

export const restore = () => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
}
