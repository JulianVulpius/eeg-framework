(function () {
  'use strict'
  const post = self.postMessage.bind(self)
  const say = (action, payload) => post({ action, payload })
  const fail = (error) => say('error', { message: String((error && error.message) || error).trim().slice(-1500) })
  const TYPES = { wasm: 'application/wasm', json: 'application/json' }
  const typeOf = (name) => TYPES[name.split('.').pop()] || 'application/octet-stream'
  const moduleOf = (buffer) => import(URL.createObjectURL(new Blob([buffer], { type: 'text/javascript' })))
  const BASE = 'https://python-paket.invalid/'
  let python = null
  let answer = null

  const boot = async ({ files, lock, libraries, bridge, code }) => {
    self.fetch = async (address) => {
      const name = String(address?.url || address).split('/').pop()
      if (!files[name]) throw new TypeError(name)
      return new Response(files[name], { headers: { 'Content-Type': typeOf(name) } })
    }
    const loader = await moduleOf(files['pyodide.mjs'])
    const core = await moduleOf(files['pyodide.asm.mjs'])
    python = await loader.loadPyodide({ indexURL: BASE, packageBaseUrl: BASE, createPyodideModule: core.default, lockFileContents: lock })
    say('status', { step: 'libraries' })
    const problems = []
    await python.loadPackage(libraries, { messageCallback () {}, errorCallback: text => problems.push(text) })
    if (problems.length) throw new Error(problems.join(' '))
    python.runPython(bridge)
    answer = python.globals.get('answer')
    const problem = python.globals.get('load_addon')(code)
    if (problem) throw new Error(problem)
    for (const name of Object.keys(files)) delete files[name]
  }

  const run = async (input) => {
    try {
      const { recording, ...rest } = input
      const text = await answer(JSON.stringify({ ...rest, ...(recording ? { recording: { ...recording, times: null, values: null } } : {}) }),
        recording ? recording.times : null, recording ? recording.values : null)
      const parsed = JSON.parse(text)
      if (parsed.problem) say('error', { message: parsed.problem })
      else say('result', parsed)
    } catch (error) {
      fail(error)
    }
  }

  self.addEventListener('message', (event) => {
    const data = event.data || {}
    if (data.action === 'boot') boot(data).then(() => say('ready'), fail)
    else if (data.action === 'run') run(data.input || {})
  })
})()
