import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { BACKEND, ENGINE, lineOf, read, rel, report, sourceFiles, walk } from '../support.js'

const PARAM = '{param}'

function segments (route) {
  return String(route)
    .replace(/\(\?P<\w+>[^)]*\)/g, PARAM)
    .replace(/<(?:\w+:)?\w+>/g, PARAM)
    .replace(/\{[^}]*\}/g, PARAM)
    .split('/').filter(Boolean)
}

const matches = (wanted, route) => wanted.length === route.length &&
  wanted.every((part, i) => part === route[i] || part === PARAM || route[i] === PARAM)

function viewClasses () {
  const classes = {}
  for (const file of walk(path.join(BACKEND, 'eeg_api', 'views'), ['.py'])) {
    const source = read(file)
    const found = [...source.matchAll(/^class (\w+)\(([^)]*)\)\s*:/gm)]
      .map(m => ({ name: m[1], index: m.index, bases: m[2].split(',').map(b => b.trim().split('.').pop()).filter(Boolean) }))
    for (const cls of found) classes[cls.name] = { bases: cls.bases, actions: [] }
    for (const m of source.matchAll(/^[ \t]+@action\(([\s\S]*?)\)[ \t]*\r?\n(?:[ \t]+@[^\n]*\n)*[ \t]+def (\w+)/gm)) {
      const owner = found.filter(cls => cls.index < m.index).pop()
      if (!owner) continue
      const urlPath = (/url_path\s*=\s*['"]([^'"]+)['"]/.exec(m[1]) || [])[1] || m[2]
      classes[owner.name].actions.push({ detail: /detail\s*=\s*True/.test(m[1]), path: urlPath })
    }
  }
  return classes
}

function backendRoutes () {
  const urls = read(path.join(BACKEND, 'eeg_api', 'urls.py'))
  const classes = viewClasses()
  const actionsOf = (name, seen = new Set()) => {
    if (!classes[name] || seen.has(name)) return []
    seen.add(name)
    return [...classes[name].actions, ...classes[name].bases.flatMap(base => actionsOf(base, seen))]
  }
  const routes = []
  for (const m of urls.matchAll(/router\.register\(\s*r?['"]([^'"]+)['"]\s*,\s*(\w+)/g)) {
    const base = segments(m[1])
    routes.push(base, [...base, PARAM])
    for (const action of actionsOf(m[2])) {
      routes.push(action.detail ? [...base, PARAM, ...segments(action.path)] : [...base, ...segments(action.path)])
    }
  }
  for (const m of urls.matchAll(/\bpath\(\s*['"]([^'"]+)['"]\s*,\s*\w+\.as_view/g)) routes.push(segments(m[1]))
  return routes
}

function engineRoutes () {
  const routes = []
  for (const file of walk(ENGINE, ['.py']).filter(f => !rel(f).startsWith('engine/tests/'))) {
    for (const m of read(file).matchAll(/@(?:router|app)\.(get|post|put|patch|delete|websocket)\(\s*['"]([^'"]+)['"]/g)) {
      routes.push({ method: m[1], segments: segments(m[2]) })
    }
  }
  return routes
}

function calls (client) {
  const pattern = new RegExp(`\\b${client}\\.(get|post|put|patch|delete)\\(\\s*(['"\`])((?:\\\\.|(?!\\2)[^\\\\])*)\\2`, 'g')
  const found = []
  for (const file of sourceFiles()) {
    const source = read(file)
    for (const m of source.matchAll(pattern)) {
      const raw = m[3]
      if (raw.startsWith('${') || /^https?:/.test(raw)) continue
      const address = raw.replace(/\$\{[^}]*\}/g, PARAM).split('?')[0]
      found.push({ method: m[1], raw, address, where: `${rel(file)}:${lineOf(source, m.index)}` })
    }
  }
  return found
}

describe('addresses of the backend API', () => {
  const routes = backendRoutes()
  const used = calls('api')

  it('the addresses of both sides are found', () => {
    expect(routes.length, 'eeg_api/urls.py could not be read').toBeGreaterThan(80)
    expect(used.length, 'no API calls found in the frontend').toBeGreaterThan(100)
  })

  it('every address the frontend calls exists in the backend', () => {
    const problems = used.filter(call => !routes.some(route => matches(segments(call.address), route)))
      .map(call => `${call.where} ${call.method.toUpperCase()} '${call.raw}'`)
    expect(problems, report(problems, 'The frontend calls addresses that the backend does not know (404 on a click):',
      'Typing error in the path? Or was the address renamed in the backend (eeg_api/urls.py, @action url_path)? ' +
      'Both sides have to use the same name.')).toEqual([])
  })

  it('every address ends with a slash', () => {
    const problems = used.filter(call => !call.address.endsWith('/')).map(call => `${call.where} '${call.raw}'`)
    expect(problems, report(problems, 'These API calls do not end with "/":',
      'Django expects the slash at the end; without it saving/deleting fails.')).toEqual([])
  })
})

describe('addresses of the engine', () => {
  const routes = engineRoutes()

  it('every engine address the frontend calls exists with this method', () => {
    const used = calls('engineApi')
    expect(used.length).toBeGreaterThan(5)
    const problems = used.filter(call => !routes.some(route => route.method === call.method &&
      matches(segments(call.address), route.segments))).map(call => `${call.where} ${call.method.toUpperCase()} '${call.raw}'`)
    expect(problems, report(problems, 'The frontend calls engine addresses that do not exist like this:',
      'The routes of the engine are in engine/*.py (@router.get/post ...).')).toEqual([])
  })

  it('every live connection (WebSocket) of the frontend exists in the engine', () => {
    const sockets = routes.filter(route => route.method === 'websocket').map(route => route.segments.join('/'))
    const problems = []
    for (const file of sourceFiles()) {
      const source = read(file)
      for (const m of source.matchAll(/(?<![\w/.-])(ws(?:\/[a-z][a-z-]*)?)(?=['"`])/g)) {
        if (!sockets.includes(m[1])) problems.push(`${rel(file)}:${lineOf(source, m.index)} '${m[1]}'`)
      }
    }
    expect(sockets.length).toBeGreaterThan(2)
    expect(problems, report(problems, 'Live connections to addresses that the engine does not offer:')).toEqual([])
  })
})
