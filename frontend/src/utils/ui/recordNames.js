import { pathOnly } from '@/utils/paths'

const RECORD_OF_PAGE = {
  '/events': 'study',
  '/events/page-groups': 'appointment',
  '/events/pages': 'page',
  '/events/components': 'component',
  '/stimuli/playlists': 'playlist',
  '/stimuli/items': 'stimulus',
  '/triggers/groups': 'marker_group',
  '/triggers/pairs': 'marker_pair',
  '/triggers/definitions': 'marker_definition',
  '/metadata/groups': 'form',
  '/metadata/definitions': 'question',
  '/masterdata/subjects': 'subject',
  '/masterdata/locations': 'location',
  '/masterdata/device-models': 'device_model',
  '/masterdata/manufacturers': 'manufacturer',
  '/masterdata/frequency-bands': 'frequency_band',
  '/masterdata/eeg-channels': 'eeg_channel',
  '/masterdata/modalities': 'modality',
  '/admin/users': 'user'
}

export const RECORDS = Object.freeze([...new Set(Object.values(RECORD_OF_PAGE)), 'category'])

const RECORD_OF_URL = {
  events: 'study',
  'page-groups': 'appointment',
  pages: 'page',
  components: 'component',
  playlists: 'playlist',
  stimuli: 'stimulus',
  'triggers/groups': 'marker_group',
  'triggers/pairs': 'marker_pair',
  'triggers/definitions': 'marker_definition',
  'metadata/groups': 'form',
  'metadata/definitions': 'question',
  subjects: 'subject',
  locations: 'location',
  'device-models': 'device_model',
  manufacturers: 'manufacturer',
  'frequency-bands': 'frequency_band',
  'eeg-channels': 'eeg_channel',
  modalities: 'modality',
  users: 'user',
  'event-management/groups': 'group',
  'event-management/roles': 'role',
  roles: 'role',
  'lab-guides': 'guide',
  'analysis/recipes': 'analysis',
  'analysis/addons': 'addon'
}

export function recordOfUrl (url) {
  const parts = String(url || '').split(/[?#]/)[0].split('/').filter(part => part && !/^\d+$/.test(part))
  if (parts[0] === 'category' && parts.length === 2) return 'category'
  return RECORD_OF_URL[parts.join('/')] || ''
}

export function recordOfPage (path) {
  const page = pathOnly(path)
  return page.startsWith('/categories/') ? 'category' : RECORD_OF_PAGE[page] || ''
}

export function tableName (model, t, te) {
  const key = `views.registry.tables.${model}`
  return te(key) ? t(key) : model
}

export const nameById = (list, id, fallback = '-') => list.find(entry => entry.id === id)?.name || fallback
