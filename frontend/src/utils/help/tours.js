const practiceStudy = (ctx) => ({
  study: ctx.practice?.event?.name || '',
  subject: ctx.practice?.subjects?.[0]?.identifier || ''
})

export const TOURS = [
  {
    id: 'basics', staff: true, pages: ['/'],
    steps: [
      { key: 'welcome' },
      { key: 'signpost', route: '/', target: '[data-testid="roadmap"]', placement: 'bottom', optional: true },
      { key: 'menu', target: 'nav-menu', placement: 'right' },
      { key: 'quick', target: 'menu-run', placement: 'right', optional: true },
      { key: 'search', target: '[data-testid="quick-search-open"]', placement: 'bottom', optional: true },
      { key: 'help', target: 'help-button', placement: 'bottom' },
      { key: 'guides', route: '/guides', target: '[data-testid="guides-list"]', placement: 'top', optional: true },
      { key: 'fullscreen', target: '[data-testid="fullscreen-toggle"]', placement: 'bottom', optional: true },
      { key: 'language', target: 'language-switch', placement: 'bottom' },
      { key: 'account', target: 'user-menu', placement: 'bottom' },
      { key: 'done' }
    ]
  },
  {
    id: 'session', staff: true, needs: '/sessions/runner', practice: true, pages: ['/sessions/list', '/sessions/runner'],
    steps: [
      { key: 'intro', params: practiceStudy },
      { key: 'event', route: '/sessions/list', target: 'launcher-event', params: practiceStudy,
        waitFor: '[data-tour="launcher-subject"]:not(.disabled-card)' },
      { key: 'subject', target: 'launcher-subject', params: practiceStudy, waitFor: '[data-tour="launcher-group"]' },
      { key: 'group', target: 'launcher-group' },
      { key: 'phase', target: 'launcher-phase', waitFor: '[data-tour="launcher-start"]:not([disabled])' },
      { key: 'options', target: '.action-footer', placement: 'top' },
      { key: 'start', target: 'launcher-start', placement: 'top', waitFor: { route: '/sessions/runner' } },
      { key: 'progress', target: 'runner-progress', placement: 'bottom' },
      { key: 'page', target: 'runner-page', placement: 'top' },
      { key: 'finish', target: 'runner-next', placement: 'top', waitFor: '[data-tour="runner-finished"]' },
      { key: 'done', target: 'runner-finished' }
    ]
  },
  {
    id: 'history', staff: true, needs: '/sessions/list', pages: ['/sessions/list', '/sessions/reports'],
    steps: [
      { key: 'list', route: '/sessions/list', target: '.table-container', placement: 'top' },
      { key: 'filters', target: '.history-filters', placement: 'bottom' },
      { key: 'state', target: '.status-line', placement: 'bottom', optional: true },
      { key: 'reports', target: '.page-header', placement: 'bottom' },
      { key: 'done' }
    ]
  },
  {
    id: 'study', staff: true, needs: '/events', practice: true, pages: ['/events'],
    steps: [
      { key: 'intro' },
      { key: 'list', route: '/events', target: '.table-container', placement: 'top', params: practiceStudy },
      { key: 'add', target: 'crud-add', placement: 'left', optional: true },
      { key: 'detail', route: (ctx) => (ctx.practice ? `/events/${ctx.practice.event.id}?tab=design` : '/events'),
        target: '[data-testid="study-design"]', placement: 'top', optional: true },
      { key: 'tabs', target: '.tabs', placement: 'bottom', optional: true },
      { key: 'builder', route: (ctx) => (ctx.practice?.page_group ? `/events/page-groups/${ctx.practice.page_group}` : '/events/page-groups'),
        target: '[data-testid="flow-builder"]', placement: 'top', optional: true },
      { key: 'shared', route: '/events/pages', target: '[data-testid="section-tabs"]', placement: 'bottom', optional: true },
      { key: 'done' }
    ]
  },
  {
    id: 'forms', staff: true, needs: '/metadata/groups', pages: ['/metadata'],
    steps: [
      { key: 'forms', route: '/metadata/groups', target: '.table-container', placement: 'top' },
      { key: 'types', target: 'crud-add', placement: 'left', optional: true },
      { key: 'questions', route: '/metadata/definitions', target: '.table-container', placement: 'top' },
      { key: 'registry', route: '/metadata/registry', target: '.table-container', placement: 'top' },
      { key: 'done' }
    ]
  },
  {
    id: 'masterdata', staff: true, needs: '/masterdata/locations', pages: ['/masterdata'],
    steps: [
      { key: 'intro' },
      { key: 'locations', route: '/masterdata/locations', target: '.table-container', placement: 'top' },
      { key: 'devices', route: '/masterdata/device-models', target: '.table-container', placement: 'top' },
      { key: 'channels', route: '/masterdata/eeg-channels', target: '.table-container', placement: 'top' },
      { key: 'modalities', route: '/masterdata/modalities', target: '.table-container', placement: 'top' },
      { key: 'reference', route: '/masterdata/frequency-bands', target: '.table-container', placement: 'top' },
      { key: 'forms' },
      { key: 'done' }
    ]
  },
  {
    id: 'subjects', staff: true, needs: '/masterdata/subjects', pages: ['/masterdata/subjects'],
    steps: [
      { key: 'list', route: '/masterdata/subjects', target: '.table-container', placement: 'top' },
      { key: 'add', target: 'crud-add', placement: 'left', optional: true },
      { key: 'done' }
    ]
  },
  {
    id: 'categories', staff: true, needs: '/categories/metadata-group', pages: ['/categories'],
    steps: [
      { key: 'intro' },
      { key: 'list', route: '/categories/metadata-group', target: '.table-container', placement: 'top' },
      { key: 'where', target: '[data-testid="category-hint"]', placement: 'bottom' },
      { key: 'registry', route: '/metadata/registry', target: '.table-container', placement: 'top', optional: true },
      { key: 'special' },
      { key: 'done' }
    ]
  },
  {
    id: 'stimuli', staff: true, needs: '/stimuli/items', pages: ['/stimuli'],
    steps: [
      { key: 'items', route: '/stimuli/items', target: '.table-container', placement: 'top' },
      { key: 'add', target: 'crud-add', placement: 'left', optional: true },
      { key: 'playlists', route: '/stimuli/playlists', target: '.table-container', placement: 'top' },
      { key: 'done' }
    ]
  },
  {
    id: 'triggers', staff: true, needs: '/triggers/groups', pages: ['/triggers'],
    steps: [
      { key: 'definitions', route: '/triggers/groups' },
      { key: 'groups', target: '.table-container', placement: 'top' },
      { key: 'pairs', route: '/triggers/pairs', target: '.table-container', placement: 'top' },
      { key: 'done' }
    ]
  },
  {
    id: 'take_home', staff: true, needs: '/sessions/take-home', pages: ['/sessions/take-home'],
    steps: [
      { key: 'intro', route: '/sessions/take-home' },
      { key: 'make', target: '[data-test="make"]', placement: 'right' },
      { key: 'read', target: '[data-test="read"]', placement: 'right' },
      { key: 'limits', target: '.limits', placement: 'top', optional: true },
      { key: 'done' }
    ]
  },
  {
    id: 'devices', staff: true, needs: '/sessions/devices', pages: ['/sessions/devices'],
    steps: [
      { key: 'intro', route: '/sessions/devices' },
      { key: 'connect', target: 'dock-devices', placement: 'left', optional: true },
      { key: 'live', target: 'devices-stage', placement: 'bottom' },
      { key: 'record', target: 'dock-record', placement: 'left' },
      { key: 'start', target: 'devices-bar', placement: 'top' },
      { key: 'files', target: 'dock-files', placement: 'left' },
      { key: 'done' }
    ]
  },
  {
    id: 'account', staff: true, needs: '/account', pages: ['/account'],
    steps: [
      { key: 'prefs', route: '/account', target: '[data-testid="preferences"]', placement: 'right' },
      { key: 'profile', target: 'account-profile', placement: 'left' },
      { key: 'password', target: 'account-password', placement: 'left' },
      { key: 'pin', target: 'account-pin', placement: 'top', optional: true },
      { key: 'rights', target: 'account-rights', placement: 'top' },
      { key: 'done' }
    ]
  },
  {
    id: 'presentation', staff: true, needs: '/sessions/control', pages: ['/sessions/control'],
    steps: [
      { key: 'intro', route: '/sessions/control' },
      { key: 'setup', target: 'control-setup', placement: 'bottom' },
      { key: 'preflight', target: 'control-preflight', placement: 'bottom', optional: true },
      { key: 'plan', target: 'dock-record', placement: 'left' },
      { key: 'roles', target: 'dock-markers', placement: 'left' },
      { key: 'participant', target: '.stage-tools', placement: 'left' },
      { key: 'log', target: 'dock-log', placement: 'left' },
      { key: 'done' }
    ]
  },
  {
    id: 'analysis', staff: true, needs: '/sessions/analysis', practice: true, pages: ['/sessions/analysis'],
    steps: [
      { key: 'intro', params: practiceStudy },
      { key: 'filters', route: (ctx) => (ctx.practice ? `/sessions/analysis?event=${ctx.practice.event.id}` : '/sessions/analysis'),
        target: '.filter-card', placement: 'bottom' },
      { key: 'progress', target: '.tabs', placement: 'bottom', waitFor: '[data-tour="analysis-questions"]' },
      { key: 'questions', target: 'analysis-questions', placement: 'top' },
      { key: 'done' }
    ]
  },
  {
    id: 'data', staff: true, needs: '/sessions/export', pages: ['/sessions/import', '/sessions/export'],
    steps: [
      { key: 'import', route: '/sessions/import', target: '.kind-tabs', placement: 'bottom', optional: true },
      { key: 'check', target: '.template-line', placement: 'top', optional: true },
      { key: 'export', route: '/sessions/export', target: '.export-layout', placement: 'top' },
      { key: 'done' }
    ]
  },
  {
    id: 'admin', staff: true, needs: '/admin/users', pages: ['/admin'],
    steps: [
      { key: 'users', route: '/admin/users', target: '.table-container', placement: 'top' },
      { key: 'roles', route: '/admin/roles', target: '.role-layout', placement: 'top', optional: true },
      { key: 'settings', route: '/admin/settings', target: 'settings-security', placement: 'top', optional: true },
      { key: 'backups', route: '/admin/backups', target: 'settings-backup', placement: 'top', optional: true },
      { key: 'areas', route: '/admin/areas', target: 'areas-card', placement: 'top', optional: true },
      { key: 'audit', route: '/admin/audit-log', target: '.table-container', placement: 'top', optional: true },
      { key: 'mail', route: '/admin/mail', target: '.card.block', placement: 'bottom', optional: true },
      { key: 'tests', route: '/admin/tests', target: '.page-header', placement: 'bottom', optional: true },
      { key: 'server', route: '/admin/server', target: '[data-testid="server-state"]', placement: 'bottom', optional: true },
      { key: 'done' }
    ]
  },
  {
    id: 'build_form', staff: true, edit: 'metadata', needs: '/metadata/groups',
    steps: [
      { key: 'intro', route: '/metadata/groups' },
      { key: 'add', target: 'crud-add', placement: 'left', waitFor: '.modal-content' },
      { key: 'name', target: '.modal-content', placement: 'left', keepFocus: true, waitFor: { routeMatch: '^/metadata/groups/\\d+$' } },
      { key: 'question', target: '[data-testid="question-new"]', placement: 'top', keepFocus: true, waitFor: '[data-testid="question-dialog"]' },
      { key: 'fill', target: '[data-testid="question-dialog"]', placement: 'left', keepFocus: true, waitFor: '[data-question]' },
      { key: 'second', target: '[data-testid="question-new"]', placement: 'top', keepFocus: true },
      { key: 'done', target: '[data-testid="form-preview"]', placement: 'left' }
    ]
  },
  {
    id: 'build_appointment', staff: true, edit: 'studies', needs: '/events/page-groups',
    steps: [
      { key: 'intro', route: '/events/page-groups' },
      { key: 'add', target: 'crud-add', placement: 'left', waitFor: '.modal-content' },
      { key: 'fill', target: '.modal-content', placement: 'left', keepFocus: true, waitFor: { routeMatch: '^/events/page-groups/\\d+$' } },
      { key: 'page', target: '.flow-add-page', placement: 'top', keepFocus: true, waitFor: '.flow-page' },
      { key: 'component', target: '[data-testid="flow-new-component"]', placement: 'top', keepFocus: true,
        waitFor: '[data-testid="component-dialog"]' },
      { key: 'form', target: '[data-testid="component-dialog"]', placement: 'left', keepFocus: true, waitFor: '.flow-components [data-component]' },
      { key: 'preview', target: '[data-testid="flow-preview"]', placement: 'left', keepFocus: true },
      { key: 'done', target: '[data-testid="builder-state"]', placement: 'bottom' }
    ]
  },
  {
    id: 'build_study', staff: true, edit: 'studies', needs: '/events',
    steps: [
      { key: 'intro', route: '/events' },
      { key: 'add', target: 'crud-add', placement: 'left', waitFor: '.modal-content' },
      { key: 'fill', target: '.modal-content', placement: 'left', keepFocus: true, waitFor: { routeMatch: '^/events/\\d+$' } },
      { key: 'design', target: '.group-columns', placement: 'top', keepFocus: true, waitFor: '[data-appointment]' },
      { key: 'group_add', target: '[data-testid="group-new"]', placement: 'bottom' },
      { key: 'done' }
    ]
  },
  {
    id: 'build_subjects', staff: true, edit: 'subjects', needs: '/events',
    steps: [
      { key: 'intro' },
      { key: 'to_study', route: '/events', target: '.table-container', placement: 'top', waitFor: { routeMatch: '^/events/\\d+$' } },
      { key: 'subjects_tab', target: '[data-tab="subjects"]', placement: 'bottom', waitFor: '[data-tab="subjects"][aria-selected="true"]' },
      { key: 'add', target: '[data-testid="subjects-add"]', placement: 'bottom', waitFor: '[data-testid="add-subjects"]' },
      { key: 'fill', target: '.modal-content', placement: 'left', keepFocus: true, waitFor: { gone: '.modal-content' } },
      { key: 'done' }
    ]
  },
  {
    id: 'build_session', staff: true, edit: 'studies', needs: '/sessions/runner',
    steps: [
      { key: 'intro', route: '/sessions/list' },
      { key: 'choose', target: 'launcher-event', placement: 'bottom', waitFor: '[data-tour="launcher-start"]:not([disabled])' },
      { key: 'start', target: 'launcher-start', placement: 'top', waitFor: { route: '/sessions/runner' } },
      { key: 'fill', target: 'runner-page', placement: 'top', keepFocus: true, waitFor: '[data-tour="runner-finished"]' },
      { key: 'done', target: 'runner-finished' }
    ]
  },
  {
    id: 'build_report', staff: true, edit: 'studies', needs: '/sessions/reports/single',
    steps: [
      { key: 'intro', route: '/sessions/list', target: '.table-container', placement: 'top' },
      { key: 'open', target: 'history-report', placement: 'left', waitFor: { routeMatch: '^/sessions/reports/' } },
      { key: 'report', target: '.session-report', placement: 'top', optional: true },
      { key: 'done' }
    ]
  },
  {
    id: 'build_export', staff: true, edit: 'studies', needs: '/sessions/export',
    steps: [
      { key: 'intro', route: '/sessions/export', target: '.export-card', placement: 'right' },
      { key: 'download', target: '.download-btn', placement: 'top', waitFor: '[data-testid="export-done"]' },
      { key: 'done' }
    ]
  },
  {
    id: 'build_stimulus', staff: true, edit: 'stimuli', needs: '/stimuli/items',
    steps: [
      { key: 'intro', route: '/stimuli/items', target: '.table-container', placement: 'top' },
      { key: 'add', target: 'crud-add', placement: 'left', waitFor: '.modal-content' },
      { key: 'fill', target: '.modal-content', placement: 'left', keepFocus: true, waitFor: { gone: '.modal-content' } },
      { key: 'add_picture', target: 'crud-add', placement: 'left', waitFor: '.modal-content' },
      { key: 'picture', target: '.modal-content', placement: 'left', keepFocus: true, waitFor: { gone: '.modal-content' } },
      { key: 'done', target: '.table-container', placement: 'top' }
    ]
  },
  {
    id: 'build_playlist', staff: true, edit: 'stimuli', needs: '/stimuli/playlists',
    steps: [
      { key: 'intro', route: '/stimuli/playlists', target: '.table-container', placement: 'top' },
      { key: 'add', target: 'crud-add', placement: 'left', waitFor: '.modal-content' },
      { key: 'fill', target: '.modal-content', placement: 'left', keepFocus: true, waitFor: { gone: '.modal-content' } },
      { key: 'done', target: '.table-container', placement: 'top' }
    ]
  },
  {
    id: 'build_markers', staff: true, edit: 'triggers', needs: '/triggers/groups',
    steps: [
      { key: 'intro', route: '/triggers/groups', target: '.table-container', placement: 'top' },
      { key: 'open', target: 'template-open', placement: 'bottom', waitFor: '.template-picker' },
      { key: 'choose', target: '[data-pack="markers"]', placement: 'top', keepFocus: true,
        waitFor: '[data-pack="markers"].is-chosen, [data-pack="markers"].is-added' },
      { key: 'add', target: '.template-picker', placement: 'left', keepFocus: true, waitFor: { gone: '.template-picker' } },
      { key: 'done', target: '.table-container', placement: 'top' }
    ]
  },
  {
    id: 'build_presentation', staff: true, edit: 'studies', needs: '/sessions/control',
    steps: [
      { key: 'intro', route: '/sessions/control' },
      { key: 'choose', target: 'control-setup', placement: 'bottom', keepFocus: true,
        waitFor: '.control-buttons .btn-primary:not([disabled])' },
      { key: 'start', target: '.control-buttons', placement: 'top', waitFor: '.presentation-container.is-run' },
      { key: 'watch', target: '.presentation-container', placement: 'top', waitFor: '.complete-message', optional: true },
      { key: 'log', target: 'dock-log', placement: 'left' },
      { key: 'done' }
    ]
  },
  {
    id: 'build_take_home', staff: true, edit: 'studies', needs: '/sessions/take-home',
    steps: [
      { key: 'intro', route: '/sessions/take-home' },
      { key: 'make', target: '[data-test="make"]', placement: 'right', keepFocus: true, waitFor: '[data-test="made"]' },
      { key: 'read', target: '[data-test="read"]', placement: 'right' },
      { key: 'done' }
    ]
  },
  {
    id: 'builder', staff: true, needs: '/sessions/analysis/builder', pages: ['/sessions/analysis/builder'],
    steps: [
      { key: 'intro', route: '/sessions/analysis/builder', target: '.page-header', placement: 'bottom' },
      { key: 'list', target: 'builder-list', placement: 'top', optional: true },
      { key: 'new', target: 'builder-new', placement: 'left' },
      { key: 'addons', target: 'builder-addons', placement: 'top' },
      { key: 'done' }
    ]
  },
  {
    id: 'build_analysis', staff: true, needs: '/sessions/analysis/builder',
    steps: [
      { key: 'intro', route: '/sessions/analysis/builder', target: 'builder-new', placement: 'left' },
      { key: 'new', target: 'builder-new', placement: 'left', waitFor: '[data-tour="builder-templates"]' },
      { key: 'template', target: 'builder-templates', placement: 'top', keepFocus: true,
        waitFor: { routeMatch: '^/sessions/analysis/builder/\\d+$' } },
      { key: 'source', target: '.builder-step[data-type="source"]', placement: 'bottom', keepFocus: true,
        waitFor: '.builder-step[data-type="source"] [data-testid="builder-preview"]' },
      { key: 'value', target: '.builder-step[data-type="summarize"]', placement: 'top', keepFocus: true, optional: true,
        waitFor: '.builder-step[data-type="summarize"] [data-testid="builder-preview"]' },
      { key: 'chart', target: '.builder-step[data-type="chart"]', placement: 'top', optional: true },
      { key: 'add', target: 'builder-add', placement: 'top' },
      { key: 'csv', target: 'builder-csv', placement: 'bottom' },
      { key: 'saved', target: 'builder-saved', placement: 'bottom' },
      { key: 'done' }
    ]
  },
  {
    id: 'admin_role', staff: true, edit: 'roles', needs: '/admin/roles',
    steps: [
      { key: 'intro', route: '/admin/roles' },
      { key: 'new', target: 'role-new', placement: 'bottom', waitFor: '.role-editor input' },
      { key: 'fill', target: '.role-editor', placement: 'left', keepFocus: true },
      { key: 'done' }
    ]
  },
  {
    id: 'admin_user', staff: true, edit: 'users', needs: '/admin/users',
    steps: [
      { key: 'intro', route: '/admin/users' },
      { key: 'add', target: 'crud-add', placement: 'left', waitFor: '.modal-content' },
      { key: 'fill', target: '.modal-content', placement: 'left', keepFocus: true, waitFor: '.start-password' },
      { key: 'password', target: '.start-password', placement: 'left', keepFocus: true },
      { key: 'done' }
    ]
  },
  {
    id: 'admin_security', staff: true, edit: 'settings', needs: '/admin/settings',
    steps: [
      { key: 'intro', route: '/admin/settings' },
      { key: 'rules', target: 'settings-security', placement: 'right' },
      { key: 'login', target: '[aria-labelledby="settings-login"]', placement: 'right', optional: true },
      { key: 'done' }
    ]
  },
  {
    id: 'admin_backup', staff: true, edit: 'backups', needs: '/admin/backups',
    steps: [
      { key: 'intro', route: '/admin/backups' },
      { key: 'now', target: '[data-testid="backup-now"]', placement: 'bottom', waitFor: '[data-testid="backup-list"]' },
      { key: 'list', target: '[data-testid="backup-list"]', placement: 'top', optional: true },
      { key: 'done' }
    ]
  },
  {
    id: 'subject', subject: true, pages: ['/my-data'],
    steps: [
      { key: 'welcome', route: '/my-data' },
      { key: 'sessions', target: 'my-sessions', placement: 'bottom', optional: true },
      { key: 'profile', target: 'my-profile', placement: 'top', optional: true },
      { key: 'done' }
    ]
  }
]


export const LEARNING_PATH = Object.freeze(['basics', 'build_form', 'build_appointment', 'build_study', 'build_subjects',
  'build_session', 'build_report', 'analysis', 'build_export', 'build_stimulus', 'build_playlist', 'build_markers', 'build_presentation',
  'build_take_home', 'build_analysis'])
export const ADMIN_PATH = Object.freeze(['admin_role', 'admin_user', 'admin_security', 'admin_backup', 'admin'])

const wayOf = (id) => (ADMIN_PATH.includes(id) ? ADMIN_PATH : LEARNING_PATH)

export function nextInPath (tours, done = [], currentId) {
  const way = wayOf(currentId)
  const at = way.indexOf(currentId)
  if (at < 0) return null
  const available = new Map(tours.map(tour => [tour.id, tour]))
  for (const id of way.slice(at + 1)) {
    if (available.has(id) && !done.includes(id)) return available.get(id)
  }
  return null
}

export function recommendedTour (tours, done = [], way = LEARNING_PATH) {
  const available = new Map(tours.map(tour => [tour.id, tour]))
  const id = way.find(key => available.has(key) && !done.includes(key))
  return id ? available.get(id) : null
}

export function pathProgress (tours, done = [], way = LEARNING_PATH) {
  const ids = new Set(tours.map(tour => tour.id))
  const steps = way.filter(id => ids.has(id))
  return { done: steps.filter(id => done.includes(id)).length, total: steps.length }
}

const WAY_MINUTES = Object.freeze({ path: 40, admin: 10 })
export function wayWords (id, total) {
  const all = (id === 'admin' ? ADMIN_PATH : LEARNING_PATH).length
  return {
    text: total < all ? `tour.ways.${id}.text_part` : `tour.ways.${id}.text`,
    n: Math.max(5, Math.round(WAY_MINUTES[id] * total / all / 5) * 5)
  }
}

export function pageTour (tours, path) {
  const route = String(path || '/').split(/[?#]/)[0].replace(/\/+$/, '') || '/'
  let best = null
  for (const tour of tours) {
    for (const start of tour.pages || []) {
      const fits = start === '/' ? route === '/' : (route === start || route.startsWith(`${start}/`))
      if (fits && (!best || start.length > best.start.length)) best = { tour, start }
    }
  }
  return best ? best.tour : null
}

export function pageStep (tour, path) {
  const here = tour.steps.findIndex(step => step.route === path)
  const comesLater = here > tour.steps.findIndex(step => step.route)
  return comesLater && !tour.practice ? here : 0
}

export function availableTours(auth, tours = TOURS) {
  const subjectOnly = Boolean(auth?.isSubjectOnly?.value)
  const hasSubject = Boolean(auth?.subject?.value)
  return tours.filter(tour => {
    if (tour.subject) return hasSubject
    if (tour.staff && subjectOnly) return false
    if (tour.edit && !auth?.can?.(tour.edit, 'edit')) return false
    return !tour.needs || Boolean((auth?.offers || auth?.canOpen)?.(tour.needs))
  })
}

export function targetSelector(target) {
  if (!target) return ''
  return /^[.#[]/.test(target) || /[\s>:]/.test(target) ? target : `[data-tour="${target}"]`
}

export function stepRoute(step, ctx = {}) {
  if (!step?.route) return ''
  return typeof step.route === 'function' ? step.route(ctx) || '' : step.route
}

export function routeMatches(currentPath, currentQuery, wanted) {
  if (!wanted) return true
  const [path, query = ''] = wanted.split('?')
  if (currentPath !== path) return false
  const params = new URLSearchParams(query)
  for (const [key, value] of params.entries()) {
    if (String(currentQuery?.[key] ?? '') !== value) return false
  }
  return true
}

export function stepKeys(tourId, step) {
  return { title: `tour.${tourId}.steps.${step.key}.title`, body: `tour.${tourId}.steps.${step.key}.body` }
}

export function waitDone(waitFor, doc, path) {
  if (!waitFor) return false
  if (typeof waitFor === 'string') return Boolean(doc?.querySelector(waitFor))
  if (waitFor.route) return path === waitFor.route
  if (waitFor.routeMatch) return new RegExp(waitFor.routeMatch).test(path || '')
  if (waitFor.gone) return !doc?.querySelector(waitFor.gone)
  return false
}

export function shouldAdvance(before, now) {
  return Boolean(now) && !before
}

export function unionBox(a, b) {
  if (!a) return b || null
  if (!b) return a
  const top = Math.min(a.top, b.top)
  const left = Math.min(a.left, b.left)
  const bottom = Math.max(a.bottom, b.bottom)
  const right = Math.max(a.right, b.right)
  return { top, left, bottom, right, width: right - left, height: bottom - top }
}

export function placePopover(box, pop, view, wanted = 'bottom', gap = 12) {
  const margin = 8
  if (!box) {
    return { top: Math.max(margin, (view.height - pop.height) / 2), left: Math.max(margin, (view.width - pop.width) / 2), side: 'center' }
  }
  const fits = {
    bottom: box.bottom + gap + pop.height <= view.height - margin && box.bottom + gap >= margin,
    top: box.top - gap - pop.height >= margin && box.top - gap <= view.height - margin,
    right: box.right + gap + pop.width <= view.width - margin && box.right + gap >= margin,
    left: box.left - gap - pop.width >= margin && box.left - gap <= view.width - margin
  }
  const opposite = { bottom: 'top', top: 'bottom', left: 'right', right: 'left' }
  const order = [wanted, opposite[wanted], 'bottom', 'top', 'right', 'left']
  const side = order.find(entry => fits[entry]) || 'center'
  const clampLeft = (x) => Math.min(Math.max(margin, x), view.width - pop.width - margin)
  const clampTop = (y) => Math.min(Math.max(margin, y), view.height - pop.height - margin)
  const centreX = box.left + box.width / 2 - pop.width / 2
  const centreY = box.top + box.height / 2 - pop.height / 2
  if (side === 'bottom') return { top: clampTop(box.bottom + gap), left: clampLeft(centreX), side }
  if (side === 'top') return { top: clampTop(box.top - gap - pop.height), left: clampLeft(centreX), side }
  if (side === 'right') return { top: clampTop(centreY), left: clampLeft(box.right + gap), side }
  if (side === 'left') return { top: clampTop(centreY), left: clampLeft(box.left - gap - pop.width), side }
  return { top: clampTop(view.height - pop.height - margin * 3), left: clampLeft(view.width / 2 - pop.width / 2), side }
}
