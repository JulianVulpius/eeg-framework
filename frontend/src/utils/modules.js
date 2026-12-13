export const MODULES = Object.freeze([
  { id: 'presentation', icon: 'film', routes: ['/sessions/control', '/stimuli'] },
  { id: 'markers', icon: 'flag', routes: ['/triggers'] },
  { id: 'biosignals', icon: 'waves', routes: ['/sessions/lsl', '/masterdata/device-models', '/masterdata/manufacturers',
    '/masterdata/frequency-bands', '/masterdata/eeg-channels', '/masterdata/modalities'] },
  { id: 'heartrate', icon: 'heart', routes: ['/sessions/heartrate'] },
  { id: 'take_home', icon: 'mail', routes: ['/sessions/take-home'] },
  { id: 'analysis_builder', icon: 'blocks', routes: ['/sessions/analysis/builder'] },
  { id: 'data_import', icon: 'upload', routes: ['/sessions/import'] }
].map(module => Object.freeze(module)))

export const MODULE_IDS = Object.freeze(MODULES.map(module => module.id))

const pathOf = (route) => String(route || '').split(/[?#]/)[0].replace(/\/+$/, '') || '/'
const under = (path, start) => path === start || path.startsWith(`${start}/`)

export function moduleOf (route) {
  const path = pathOf(route)
  return MODULES.find(module => module.routes.some(start => under(path, start))) || null
}

export function routeHidden (route, hidden) {
  const module = moduleOf(route)
  return Boolean(module && Array.isArray(hidden) && hidden.includes(module.id))
}

export function cleanHidden (hidden) {
  const wanted = new Set(Array.isArray(hidden) ? hidden : [])
  return MODULE_IDS.filter(id => wanted.has(id))
}
