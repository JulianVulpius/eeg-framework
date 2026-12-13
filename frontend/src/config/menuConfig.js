export const categoryPages = [
  { labelKey: 'nav.event_categories', route: '/categories/event' },
  { labelKey: 'nav.page_group_categories', route: '/categories/page-group' },
  { labelKey: 'nav.page_categories', route: '/categories/page' },
  { labelKey: 'nav.component_categories', route: '/categories/component' },
  { labelKey: 'nav.stimulus_categories', route: '/categories/stimulus' },
  { labelKey: 'nav.playlist_categories', route: '/categories/playlist' },
  { labelKey: 'nav.trigger_group_categories', route: '/categories/trigger-group' },
  { labelKey: 'nav.metadata_group_categories', route: '/categories/metadata-group' },
  { labelKey: 'nav.metadata_categories', route: '/categories/metadata' },
  { labelKey: 'nav.location_categories', route: '/categories/location' },
  { labelKey: 'nav.device_model_categories', route: '/categories/device-model' },
  { labelKey: 'nav.manufacturer_categories', route: '/categories/manufacturer' },
  { labelKey: 'nav.generic_recording_categories', route: '/categories/generic-recording' },
  { labelKey: 'nav.media_asset_categories', route: '/categories/media-asset' },
  { labelKey: 'nav.subject_profile_info_categories', route: '/categories/subject-profile-info' }
]

export const menuStructure = [
  {
    id: 'events',
    titleKey: 'nav.study_setup',
    items: [
      { labelKey: 'nav.events', route: '/events', also: 'Events neue Studie anlegen new study' },
      { labelKey: 'nav.page_groups', route: '/events/page-groups', also: 'Seiten-Gruppen Seitengruppen Page Groups Phasen Phases fertige Experimente ready experiments Experiment' },
      { labelKey: 'nav.pages', route: '/events/pages' },
      { labelKey: 'nav.components', route: '/events/components', also: 'Komponenten' }
    ]
  },
  {
    id: 'stimuli',
    titleKey: 'nav.stimuli_management',
    items: [
      { labelKey: 'nav.playlists', route: '/stimuli/playlists' },
      { labelKey: 'nav.stimuli', route: '/stimuli/items', also: 'Items' }
    ]
  },
  {
    id: 'triggers',
    titleKey: 'nav.trigger_engine',
    items: [
      { labelKey: 'nav.trigger_groups', route: '/triggers/groups', also: 'Trigger Triggergruppe trigger group' },
      { labelKey: 'nav.trigger_pairs', route: '/triggers/pairs', also: 'Trigger Triggerpaar trigger pair' },
      { labelKey: 'nav.trigger_definitions', route: '/triggers/definitions', also: 'Trigger Triggerwert trigger value TRIG' }
    ]
  },
  {
    id: 'metadata',
    titleKey: 'nav.metadata_engine',
    items: [
      { labelKey: 'nav.registry_setup', route: '/metadata/registry', also: 'Metadaten Metadata Zusatzformulare Zusatzangaben' },
      { labelKey: 'nav.metadata_groups', route: '/metadata/groups', also: 'Metadaten-Gruppen Metadata Groups Fragebogen Fragebögen Questionnaires' },
      { labelKey: 'nav.metadata_definitions', route: '/metadata/definitions', also: 'Metadaten-Definitionen Metadata Definitions' }
    ]
  },
  {
    id: 'masterData',
    titleKey: 'nav.master_data',
    items: [
      { labelKey: 'nav.subjects', route: '/masterdata/subjects' },
      { labelKey: 'nav.locations', route: '/masterdata/locations' },
      { labelKey: 'nav.device_models', route: '/masterdata/device-models' },
      { labelKey: 'nav.manufacturers', route: '/masterdata/manufacturers' },
      { labelKey: 'nav.frequency_bands', route: '/masterdata/frequency-bands' },
      { labelKey: 'nav.eeg_channels', route: '/masterdata/eeg-channels' },
      { labelKey: 'nav.modalities', route: '/masterdata/modalities' },
      { labelKey: 'nav.component_types', route: '/masterdata/component-types', also: 'Komponenten-Typen' },
      { labelKey: 'nav.categories', route: '/categories/event', match: '/categories', pages: categoryPages, also: 'Kategorie Kategorien Etikett Etiketten ordnen Category Categories Label' }
    ]
  },
  {
    id: 'admin',
    titleKey: 'nav.administration',
    items: [
      { labelKey: 'nav.users', route: '/admin/users' },
      { labelKey: 'nav.roles', route: '/admin/roles' },
      { labelKey: 'nav.audit_log', route: '/admin/audit-log' },
      { labelKey: 'nav.mail', route: '/admin/mail' },
      { labelKey: 'nav.settings', route: '/admin/settings' },
      { labelKey: 'nav.areas', route: '/admin/areas', also: 'Bereiche ausblenden einblenden Menü Menüs Funktionen verstecken Module Herzfrequenz Fragebogen zu Hause Areas hide show menu' },
      { labelKey: 'nav.backups', route: '/admin/backups', also: 'Backup Sicherung Wiederherstellung Restore zurückspielen' },
      { labelKey: 'nav.test_centre', route: '/admin/tests', also: 'Tests testen Testseite Selbsttest Prüfung Testing Centre' }
    ]
  }
];

export const quickActions = [
  { group: 'run', route: '/sessions/launcher', labelKey: 'nav.session_launcher', icon: 'play', iconClass: 'qa-accent', also: 'Session starten Launch Session Launcher' },
  { group: 'run', route: '/sessions/control', labelKey: 'nav.unicorn_sync', icon: 'film', iconClass: 'qa-success', also: 'Unicorn Play & Sync Sitzungssteuerung Session Control Playlist' },
  { group: 'run', route: '/sessions/heartrate', labelKey: 'nav.heartrate_live', icon: 'heart', iconClass: 'qa-danger', also: 'Herzfrequenz Heart rate Puls Pulse Biosignale Biosignals Smartwatch EDA Atmung ohne LSL without LSL' },
  { group: 'run', route: '/sessions/lsl', labelKey: 'nav.lsl', icon: 'waves', iconClass: 'qa-accent' },
  { group: 'run', route: '/sessions/take-home', labelKey: 'nav.take_home', icon: 'mail', iconClass: 'qa-accent' },
  { group: 'evaluate', route: '/sessions/history', labelKey: 'nav.session_history', icon: 'list', iconClass: 'qa-neutral', also: 'Session Historie Session History Berichte Reports' },
  { group: 'evaluate', route: '/sessions/analysis', labelKey: 'nav.study_analysis', icon: 'sigma', iconClass: 'qa-neutral' },
  { group: 'evaluate', route: '/sessions/analysis/builder', labelKey: 'nav.analysis_builder', icon: 'blocks', iconClass: 'qa-accent', also: 'Baukasten Analyse bauen Rezept LabChart Builder Auswertung selbst' },
  { group: 'evaluate', route: '/sessions/import', labelKey: 'nav.data_import', icon: 'upload', iconClass: 'qa-neutral' },
  { group: 'evaluate', route: '/sessions/export', labelKey: 'nav.session_export', icon: 'download', iconClass: 'qa-neutral' }
]
export const QUICK_GROUPS = ['run', 'evaluate']

export const extraPages = [
  { route: '/', labelKey: 'search.home' },
  { route: '/help', labelKey: 'handbook.title' },
  { route: '/guides', labelKey: 'guides.title', also: 'Anleitung Anleitungen Guide Guides Kurzanleitung herunterladen download PDF drucken print Installation' },
  { route: '/account', labelKey: 'auth.account_title' }
]

export function menuFor (offers) {
  return menuStructure.map(section => ({
    ...section,
    items: section.items.map(item => {
      if (!item.pages) return offers(item.route) ? item : null
      const pages = item.pages.filter(page => offers(page.route))
      return pages.length ? { ...item, route: pages[0].route, pages } : null
    }).filter(Boolean)
  })).filter(section => section.items.length)
}

export const underRoute = (path, start) => path === start || String(path).startsWith(`${start}/`)

