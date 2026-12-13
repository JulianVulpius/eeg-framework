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
  '/masterdata/component-types': 'component_type',
  '/admin/users': 'user'
}

export const RECORDS = Object.freeze([...new Set(Object.values(RECORD_OF_PAGE)), 'category'])

export function recordOfPage (path) {
  const clean = String(path || '').split(/[?#]/)[0].replace(/\/+$/, '') || '/'
  if (clean.startsWith('/categories/')) return 'category'
  return RECORD_OF_PAGE[clean] || ''
}
