export const CATEGORY_USES = Object.freeze({
  event: { route: '/events', labelKey: 'nav.events' },
  'page-group': { route: '/events/page-groups', labelKey: 'nav.page_groups' },
  page: { route: '/events/pages', labelKey: 'nav.pages' },
  component: { route: '/events/components', labelKey: 'nav.components' },
  stimulus: { route: '/stimuli/items', labelKey: 'nav.stimuli' },
  playlist: { route: '/stimuli/playlists', labelKey: 'nav.playlists' },
  'trigger-group': { route: '/triggers/groups', labelKey: 'nav.trigger_groups' },
  'metadata-group': { route: '/metadata/groups', labelKey: 'nav.metadata_groups' },
  metadata: { route: '/metadata/definitions', labelKey: 'nav.metadata_definitions' },
  location: { route: '/masterdata/locations', labelKey: 'nav.locations' },
  'device-model': { route: '/masterdata/device-models', labelKey: 'nav.device_models' },
  manufacturer: { route: '/masterdata/manufacturers', labelKey: 'nav.manufacturers' },
  'generic-recording': { route: null, labelKey: null },
  'media-asset': { route: '/events', labelKey: 'nav.events' },
  'subject-profile-info': { route: '/masterdata/subjects', labelKey: 'nav.subjects' }
})

export const categoryInfoKey = (type) => `categories_info.${String(type || '').replace(/-/g, '_')}`

export const categoryUse = (type) => CATEGORY_USES[type] || null
