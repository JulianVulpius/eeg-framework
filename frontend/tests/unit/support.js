import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

export const ROOT = path.resolve(process.env.EEG_CHECK_ROOT || fileURLToPath(new URL('../../../', import.meta.url)))
export const FRONTEND = path.join(ROOT, 'frontend')
export const SRC = path.join(FRONTEND, 'src')
export const BACKEND = path.join(ROOT, 'backend')
export const ENGINE = path.join(ROOT, 'engine')

export const read = (file) => fs.readFileSync(path.resolve(ROOT, file), 'utf8').replace(/\r\n/g, '\n')
export const exists = (file) => fs.existsSync(file)
export const isFile = (file) => {
  try {
    return fs.statSync(file).isFile()
  } catch {
    return false
  }
}
export const rel = (file) => path.relative(ROOT, file).split(path.sep).join('/')
export const lineOf = (text, index) => text.slice(0, index).split('\n').length

const SKIP_DIRS = new Set(['node_modules', 'dist', '.git', '__pycache__', 'venv', 'report', 'results', '.data', '.auth', 'coverage'])

export function walk (dir, extensions) {
  const out = []
  if (!exists(dir)) return out
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) {
      if (!SKIP_DIRS.has(entry.name)) out.push(...walk(full, extensions))
    } else if (extensions.some(ext => entry.name.endsWith(ext))) {
      out.push(full)
    }
  }
  return out.sort()
}

export function flatten (object, prefix = '', out = {}) {
  for (const [key, value] of Object.entries(object || {})) {
    if (value && typeof value === 'object' && !Array.isArray(value)) flatten(value, `${prefix}${key}.`, out)
    else out[`${prefix}${key}`] = value
  }
  return out
}

export const locale = (lang) => JSON.parse(read(`frontend/src/locales/${lang}.json`))
export const lookup = (data, key) => key.split('.').reduce((node, part) => node?.[part], data)

export function parseLocale (lang) {
  const file = path.join(SRC, 'locales', `${lang}.json`)
  const text = read(file)
  try {
    return { file, text, data: JSON.parse(text) }
  } catch (error) {
    return { file, text, error }
  }
}

export const sourceFiles = () => walk(SRC, ['.vue', '.js'])

export function report (problems, title, help = '') {
  if (!problems.length) return ''
  const shown = problems.slice(0, 40).map(p => `  - ${p}`).join('\n')
  const more = problems.length > 40 ? `\n  ... and ${problems.length - 40} more` : ''
  return `\n${title}\n${shown}${more}${help ? `\n${help}` : ''}\n`
}

export function serverValue (file, name) {
  const source = read(`backend/eeg_api/${file}`)
  const start = new RegExp(`^${name} = `, 'm').exec(source)
  if (!start) throw new Error(`${name} is missing in ${file}`)
  const text = source.slice(start.index + start[0].length)
  let depth = 0
  const end = [...text].findIndex((sign) => {
    if ('([{'.includes(sign)) depth++
    if (')]}'.includes(sign)) depth--
    return sign === '\n' && depth === 0
  })
  return JSON.parse(text.slice(0, end).replace(/'/g, '"').replace(/\(/g, '[').replace(/\)/g, ']').replace(/,\s*([\]}])/g, '$1').replace(/(\d)_(\d)/g, '$1$2'))
}

export function routerPaths () {
  const source = read(path.join(SRC, 'router', 'index.js'))
  const paths = []
  for (const match of source.matchAll(/\bpath:\s*'([^']*)'/g)) {
    const value = match[1]
    if (value.includes('pathMatch')) continue
    paths.push(value.startsWith('/') ? value : `/${value}`)
  }
  return paths
}

export function routeExists (wanted, paths = routerPaths()) {
  const clean = String(wanted).split('?')[0].replace(/\/+$/, '') || '/'
  const parts = clean.split('/')
  return paths.some(pattern => {
    const segments = (pattern.replace(/\/+$/, '') || '/').split('/')
    return segments.length === parts.length && segments.every((s, i) => s.startsWith(':') || s === parts[i])
  })
}
