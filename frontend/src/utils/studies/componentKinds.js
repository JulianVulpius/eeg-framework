export const COMPONENT_KINDS = Object.freeze([
  { id: 'TEXT_BLOCK', icon: 'text' },
  { id: 'METADATA_FORM', icon: 'form' },
  { id: 'PRESENTATION', icon: 'film' },
  { id: 'MEDIA', icon: 'image' },
  { id: 'DOCUMENT', icon: 'file' },
  { id: 'DEVICE_SETUP', icon: 'plug' },
  { id: 'RECORDING_UPLOAD', icon: 'upload' },
  { id: 'ADDON', icon: 'puzzle' }
])

export const mayBuild = (id, auth) => id !== 'ADDON' || auth.can('addons', 'edit')

const EMPTY = {
  TEXT_BLOCK: () => ({ text: '' }),
  METADATA_FORM: () => ({ metadata_group_id: null, show_title: true, scale_matrix: true }),
  PRESENTATION: () => ({ playlist: null, trigger_group: null, required: true, flow: null }),
  MEDIA: () => ({
    media_asset_ids: [], caption: '', min_seconds: 0, require_complete: false, autoplay: false,
    layout: 'grid', auto_advance_seconds: 0, require_all_viewed: false
  }),
  DOCUMENT: () => ({ media_asset_id: null, caption: '', require_confirm: false, confirm_text: '' }),
  DEVICE_SETUP: () => ({ require_all_devices: false }),
  ADDON: () => ({ html: '', settings: {}, media_asset_ids: [], require_complete: true })
}

export const kindIcon = (id) => COMPONENT_KINDS.find(kind => kind.id === id)?.icon || 'blocks'

export function parameterOf (kind, stored) {
  let given = stored
  if (typeof stored === 'string') {
    try { given = JSON.parse(stored) } catch { given = {} }
  }
  const empty = EMPTY[kind]?.() || {}
  const known = given && typeof given === 'object' ? { ...given } : {}
  if (kind === 'MEDIA' && !known.media_asset_ids && known.media_asset_id) known.media_asset_ids = [known.media_asset_id]
  if (!EMPTY[kind]) return { ...known }
  return Object.fromEntries(Object.entries(empty).map(([key, value]) => [key, known[key] ?? value]))
}

const plain = (html) =>
  String(html || '')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/\s+/g, ' ')
    .trim()

export function firstWords (html, max = 40) {
  const text = plain(html)
  if (text.length <= max) return text
  const cut = text.slice(0, max + 1)
  return `${cut.slice(0, cut.lastIndexOf(' ') > 15 ? cut.lastIndexOf(' ') : max)} …`
}

const READY = {
  TEXT_BLOCK: parameter => !!plain(parameter.text),
  METADATA_FORM: parameter => !!parameter.metadata_group_id,
  PRESENTATION: parameter => !!parameter.playlist,
  MEDIA: parameter => parameter.media_asset_ids.length > 0,
  DOCUMENT: parameter => !!parameter.media_asset_id,
  ADDON: parameter => !!String(parameter.html || '').trim()
}
export const parameterReady = (kind, parameter) => (READY[kind] ? READY[kind](parameter) : true)
