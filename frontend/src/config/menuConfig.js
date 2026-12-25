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

const labLists = [
  { labelKey: 'nav.locations', route: '/masterdata/locations' },
  { labelKey: 'nav.device_models', route: '/masterdata/device-models', also: 'Geräte Devices' },
  { labelKey: 'nav.manufacturers', route: '/masterdata/manufacturers' },
  { labelKey: 'nav.eeg_channels', route: '/masterdata/eeg-channels' },
  { labelKey: 'nav.frequency_bands', route: '/masterdata/frequency-bands' },
  { labelKey: 'nav.modalities', route: '/masterdata/modalities' },
  {
    labelKey: 'nav.categories', route: '/categories/event', match: '/categories', pages: categoryPages,
    also: 'Kategorie Kategorien Etikett Etiketten ordnen Category Categories Label'
  }
]

export const menuStructure = [
  {
    id: 'run',
    titleKey: 'nav.quick_run',
    items: [
      { labelKey: 'nav.sessions', route: '/sessions/list', icon: 'play',
        also: 'Sitzung starten Start a session Session starten Launch Session Launcher Sitzungsverlauf Verlauf History Session Historie Session History Berichte Reports fortsetzen continue' },
      { labelKey: 'nav.subjects', route: '/masterdata/subjects', icon: 'user', also: 'Proband Teilnehmer Versuchsperson participant' },
      { labelKey: 'nav.unicorn_sync', route: '/sessions/control', icon: 'film',
        also: 'Unicorn Play & Sync Sitzungssteuerung Session Control Playlist' },
      { labelKey: 'nav.devices', route: '/sessions/devices', icon: 'waves',
        also: 'Herzfrequenz Heart rate Puls & Signale live Pulse Biosignale & LSL Biosignals Smartwatch Uhr watch Unicorn EEG LabRecorder XDF Brustgurt EDA Atmung Signalqualität' },
      { labelKey: 'nav.take_home', route: '/sessions/take-home', icon: 'mail' }
    ]
  },
  {
    id: 'prepare',
    titleKey: 'nav.prepare',
    items: [
      { labelKey: 'nav.events', route: '/events', icon: 'flask', also: 'Events neue Studie anlegen new study Studienaufbau Study setup' },
      {
        labelKey: 'nav.page_groups', route: '/events/page-groups', icon: 'steps',
        pages: [
          { labelKey: 'nav.page_groups', route: '/events/page-groups',
            also: 'Seitengruppen Seiten-Gruppen Page Groups Phasen Phases fertige Experimente ready experiments Experiment' },
          { labelKey: 'nav.pages', route: '/events/pages' },
          { labelKey: 'nav.components', route: '/events/components', also: 'Komponenten' }
        ]
      },
      {
        labelKey: 'nav.questionnaires', route: '/metadata/groups', icon: 'form',
        pages: [
          { labelKey: 'nav.metadata_groups', route: '/metadata/groups',
            also: 'Metadatengruppen Metadata Groups Fragebogen Fragebögen Questionnaires' },
          { labelKey: 'nav.metadata_definitions', route: '/metadata/definitions', also: 'Metadatendefinitionen Metadata Definitions' },
          { labelKey: 'nav.registry_setup', route: '/metadata/registry', also: 'Register Registry Metadaten Metadata Zusatzangaben' }
        ]
      },
      {
        labelKey: 'nav.stimuli', route: '/stimuli/items', icon: 'image',
        pages: [
          { labelKey: 'nav.stimuli', route: '/stimuli/items', also: 'Items Bilder Töne Videos pictures sounds' },
          { labelKey: 'nav.playlists', route: '/stimuli/playlists' }
        ]
      },
      {
        labelKey: 'nav.markers', route: '/triggers/groups', icon: 'flag',
        pages: [
          { labelKey: 'nav.trigger_groups', route: '/triggers/groups', also: 'Trigger Triggergruppe trigger group' },
          { labelKey: 'nav.trigger_pairs', route: '/triggers/pairs', also: 'Trigger Triggerpaar trigger pair' },
          { labelKey: 'nav.trigger_definitions', route: '/triggers/definitions',
            also: 'Trigger Triggerwert trigger value TRIG Markerdefinitionen Marker definitions' }
        ]
      }
    ]
  },
  {
    id: 'evaluate',
    titleKey: 'nav.quick_evaluate',
    items: [
      { labelKey: 'nav.study_analysis', route: '/sessions/analysis', icon: 'sigma' },
      { labelKey: 'nav.analysis_builder', route: '/sessions/analysis/builder', icon: 'blocks',
        also: 'Baukasten Analyse bauen Rezept LabChart Builder Auswertung selbst' },
      { labelKey: 'nav.data_import', route: '/sessions/import', icon: 'upload' },
      { labelKey: 'nav.session_export', route: '/sessions/export', icon: 'download' }
    ]
  },
  {
    id: 'admin',
    titleKey: 'nav.administration',
    folds: true,
    items: [
      { labelKey: 'nav.lab_lists', route: '/masterdata/locations', icon: 'list', also: 'Stammdaten Master data', pages: labLists },
      {
        labelKey: 'nav.accounts', route: '/admin/users', icon: 'key',
        pages: [{ labelKey: 'nav.users', route: '/admin/users', also: 'Benutzer Users' },
          { labelKey: 'nav.roles', route: '/admin/roles', also: 'Rechte Rights' }]
      },
      {
        labelKey: 'nav.settings', route: '/admin/settings', icon: 'sliders',
        pages: [
          { labelKey: 'nav.settings', route: '/admin/settings' },
          { labelKey: 'nav.areas', route: '/admin/areas',
            also: 'Bereiche ausblenden einblenden Menü Menüs Funktionen verstecken Module Herzfrequenz Fragebogen zu Hause Areas hide show menu' }
        ]
      },
      { labelKey: 'nav.backups', route: '/admin/backups', icon: 'shield',
        also: 'Backup Sicherung Wiederherstellung Restore zurückspielen automatisch' },
      {
        labelKey: 'nav.log_mail', route: '/admin/audit-log', icon: 'book',
        pages: [{ labelKey: 'nav.audit_log', route: '/admin/audit-log', also: 'Aufbewahrung Datenschutz retention' },
          { labelKey: 'nav.mail', route: '/admin/mail' }]
      },
      { labelKey: 'nav.server', route: '/admin/server', icon: 'plug',
        also: 'Server PostgreSQL Datenbank mehrere Rechner Laborrechner verbinden umziehen gemeinsame Daten Database several computers' },
      { labelKey: 'nav.test_centre', route: '/admin/tests', icon: 'lifebuoy',
        also: 'Tests testen Testseite Selbsttest Prüfung Testing Centre Systemprüfung Hilfepaket Version Installation Beispielstudie help package' }
    ]
  }
]

export const extraPages = [
  { route: '/', labelKey: 'search.home' },
  { route: '/help', labelKey: 'handbook.title' },
  { route: '/guides', labelKey: 'guides.title', also: 'Anleitung Anleitungen Guide Guides Kurzanleitung herunterladen download PDF drucken print Installation' },
  { route: '/account', labelKey: 'auth.account_title' }
]

const offered = (item, offers) => {
  if (!item.pages) return offers(item.route) ? item : null
  const pages = item.pages.map(page => offered(page, offers)).filter(Boolean)
  return pages.length ? { ...item, route: pages[0].route, pages } : null
}

export function menuFor (offers) {
  return menuStructure
    .map(section => ({ ...section, items: section.items.map(item => offered(item, offers)).filter(Boolean) }))
    .filter(section => section.items.length)
}

export const underRoute = (path, start) => path === start || String(path).startsWith(`${start}/`)

const startsOf = (item) => (item.pages ? item.pages.flatMap(startsOf).concat(item.match || []) : [item.match || item.route])

export function placeInMenu (menu, path) {
  let found = null
  for (const section of menu) {
    for (const item of section.items) {
      for (const start of startsOf(item)) {
        if (underRoute(path, start) && (!found || start.length > found.start.length)) found = { section, item, start }
      }
    }
  }
  return found
}

export const siblingPages = (item, path) => {
  const pages = item?.pages || []
  const isHere = (page) => (page.match ? underRoute(path, page.match) : page.route === path)
  return pages.length > 1 && pages.some(isHere) ? pages.map(page => ({ ...page, active: isHere(page) })) : []
}
