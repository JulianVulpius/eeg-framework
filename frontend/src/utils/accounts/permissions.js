import { isSame } from '@/utils/values'

export const LEVELS = ['none', 'view', 'edit', 'delete']
export const LEVEL_RANK = { none: 0, view: 1, edit: 2, delete: 3 }

export const AREAS = [
  'studies', 'sessions', 'reports', 'export', 'subjects', 'personal_data', 'stimuli', 'triggers',
  'metadata', 'masterdata', 'categories', 'guides', 'analyses', 'recording_addons', 'addons',
  'biosignals', 'import',
  'users', 'roles', 'settings', 'areas', 'backups', 'server', 'audit', 'test_centre'
]

export const CONTENT_AREAS = AREAS.slice(0, 17)
export const ADMIN_AREAS = AREAS.slice(17)

export const STUDY_TABS = ['general', 'media', 'gallery', 'flow', 'devices', 'groups', 'phases', 'subjects', 'staff', 'roles']
export const TAB_AREAS = STUDY_TABS.map(tab => `studies.${tab}`)
export const ALL_AREAS = [...AREAS, ...TAB_AREAS]

export const OWN_AREAS = ['sessions', 'subjects']

export const STUDY_AREAS = ['studies', 'sessions', ...TAB_AREAS]

const FOLLOWS = { recording_addons: 'analyses', ...Object.fromEntries(TAB_AREAS.map(tab => [tab, 'studies'])) }

export const areaKey = (area) => String(area).replace('.', '_')

export function roleLevel(levels, area) {
  const own = levels?.[area]
  if ((own == null || own === 'inherit') && FOLLOWS[area]) return LEVELS.includes(levels?.[FOLLOWS[area]]) ? levels[FOLLOWS[area]] : 'none'
  return LEVELS.includes(own) ? own : 'none'
}

const SUBJECT_PATHS = ['/my-data', '/account', '/change-password']

const PATH_AREAS = [
  ['/masterdata/subjects', 'subjects'],
  ['/masterdata', 'masterdata'],
  ['/events', 'studies'],
  ['/stimuli', 'stimuli'],
  ['/triggers', 'triggers'],
  ['/metadata', 'metadata'],
  ['/categories', 'categories'],
  ['/sessions/reports', 'reports'],
  ['/sessions/export', 'export'],
  ['/sessions/analysis/builder', 'analyses'],
  ['/sessions/analysis', 'reports'],
  ['/sessions/import', 'import'],
  ['/sessions/lsl', 'biosignals'],
  ['/sessions', 'sessions'],
  ['/admin/users', 'users'],
  ['/admin/roles', 'roles'],
  ['/admin/audit-log', 'audit'],
  ['/admin/mail', 'audit'],
  ['/admin/settings', 'settings'],
  ['/admin/areas', 'areas'],
  ['/admin/tests', 'test_centre'],
  ['/admin/backups', 'backups'],
  ['/admin/server', 'server'],
  ['/admin', 'settings']
]

const PATH_ANY_AREAS = [
  ['/admin/mail', ['settings', 'audit'], 'view'],
  ['/admin/audit-log', ['audit', 'settings'], 'view'],
  ['/admin/backups', ['backups', 'settings'], 'view'],
  ['/admin/tests', ['test_centre', 'settings'], 'view'],
  ['/sessions/devices', ['biosignals', 'sessions'], 'view'],
  ['/sessions/list', ['sessions', 'reports'], 'view'],
  ['/sessions/launcher', ['sessions', 'reports'], 'view'],
  ['/sessions/history', ['sessions', 'reports'], 'view']
]

export function anyAreasForPath(path) {
  const clean = (path || '').split('?')[0]
  const hit = PATH_ANY_AREAS.find(([prefix]) => clean === prefix || clean.startsWith(`${prefix}/`))
  return hit ? { areas: hit[1], level: hit[2] } : null
}

export function areaForPath(path) {
  const clean = (path || '').split('?')[0]
  const hit = PATH_AREAS.find(([prefix]) => clean === prefix || clean.startsWith(`${prefix}/`))
  return hit ? hit[1] : null
}

export function grantAllows(grants, area, level, scope) {
  if (!scope || scope.event == null || !STUDY_AREAS.includes(area)) return false
  return (grants || []).some(grant =>
    isSame(grant.event, scope.event) &&
    (grant.group == null || (scope.group != null && isSame(grant.group, scope.group))) &&
    LEVEL_RANK[roleLevel(grant.levels, area)] >= LEVEL_RANK[level]
  )
}

export function isSubjectPath(path) {
  const clean = (path || '').split('?')[0]
  return SUBJECT_PATHS.some(prefix => clean === prefix || clean.startsWith(`${prefix}/`))
}

export function completeLevels(levels) {
  const result = {}
  for (const area of AREAS) result[area] = roleLevel(levels, area)
  for (const area of TAB_AREAS) result[area] = LEVELS.includes(levels?.[area]) ? levels[area] : 'inherit'
  for (const area of OWN_AREAS) result[`${area}.own`] = levels?.[`${area}.own`] === true
  return result
}

export function compactLevels(levels) {
  const result = {}
  for (const [area, level] of Object.entries(levels || {})) {
    const followed = FOLLOWS[area]
    const follows = level === roleLevel({ [followed]: levels[followed] }, area)
    if (AREAS.includes(area) && LEVELS.includes(level) && !follows) result[area] = level
    if (TAB_AREAS.includes(area) && LEVELS.includes(level)) result[area] = level
    if (OWN_AREAS.some(own => area === `${own}.own`) && level === true) result[area] = true
  }
  return result
}

export function safeRedirect(target) {
  if (typeof target !== 'string' || !target.startsWith('/') || target.startsWith('//')) return '/'
  if (target.startsWith('/login') || target.startsWith('/change-password')) return '/'
  return target
}
