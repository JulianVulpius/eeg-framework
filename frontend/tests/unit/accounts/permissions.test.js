import { describe, expect, it } from 'vitest'
import {
  ADMIN_AREAS, ALL_AREAS, anyAreasForPath, areaForPath, areaKey, AREAS, compactLevels, completeLevels, CONTENT_AREAS,
  grantAllows, isSubjectPath, OWN_AREAS, roleLevel, safeRedirect, STUDY_AREAS, STUDY_TABS, TAB_AREAS
} from '@/utils/accounts/permissions'
import { locale, lookup } from '../support.js'

describe('permissions helpers', () => {
  it('maps pages to areas', () => {
    expect(areaForPath('/masterdata/subjects')).toBe('subjects')
    expect(areaForPath('/masterdata/locations')).toBe('masterdata')
    expect(areaForPath('/events/12')).toBe('studies')
    expect(areaForPath('/sessions/reports/single')).toBe('reports')
    expect(anyAreasForPath('/sessions/list')).toEqual({ areas: ['sessions', 'reports'], level: 'view' })
    expect(areaForPath('/sessions/reports/single?sessionId=3')).toBe('reports')
    expect(areaForPath('/sessions/export')).toBe('export')
    expect(areaForPath('/sessions/runner')).toBe('sessions')
    expect(areaForPath('/admin/users')).toBe('users')
    expect(areaForPath('/account')).toBeNull()
    expect(areaForPath('/')).toBeNull()
    expect(areaForPath('/eventsxyz')).toBeNull()
  })

  it('completes and compacts role rights', () => {
    const full = completeLevels({ studies: 'edit', bogus: 'delete' })
    expect(full.studies).toBe('edit')
    expect(full.users).toBe('none')
    expect(full.bogus).toBeUndefined()
    expect(compactLevels({ studies: 'edit', users: 'none', stimuli: 'x' })).toEqual({ studies: 'edit' })
  })

  it('only redirects inside the app', () => {
    expect(safeRedirect('/stimuli/items')).toBe('/stimuli/items')
    expect(safeRedirect('//evil.example')).toBe('/')
    expect(safeRedirect('https://evil.example')).toBe('/')
    expect(safeRedirect('/login')).toBe('/')
    expect(safeRedirect(undefined)).toBe('/')
  })

  it('study roles count only in their study or group', () => {
    const grants = [
      { event: 1, group: null, levels: { studies: 'edit' } },
      { event: 2, group: 5, levels: { sessions: 'delete' } }
    ]
    expect(grantAllows(grants, 'studies', 'edit', { event: 1 })).toBe(true)
    expect(grantAllows(grants, 'studies', 'delete', { event: 1 })).toBe(false)
    expect(grantAllows(grants, 'studies', 'edit', { event: 2 })).toBe(false)
    expect(grantAllows(grants, 'sessions', 'delete', { event: 2, group: 5 })).toBe(true)
    expect(grantAllows(grants, 'sessions', 'edit', { event: 2, group: 6 })).toBe(false)
    expect(grantAllows(grants, 'sessions', 'edit', { event: 2 })).toBe(false)
    expect(grantAllows(grants, 'users', 'view', { event: 1 })).toBe(false)
    expect(grantAllows(grants, 'studies', 'view', null)).toBe(false)
  })

  it('knows the pages of subject accounts', () => {
    expect(isSubjectPath('/my-data')).toBe(true)
    expect(isSubjectPath('/my-data/fill?sessionId=3')).toBe(true)
    expect(isSubjectPath('/account')).toBe(true)
    expect(isSubjectPath('/events')).toBe(false)
    expect(isSubjectPath('/my-datax')).toBe(false)
  })
})

describe('areas of the rights', () => {
  it('the work of the lab and the administration are separate lists, the tabs of a study areas of their own', () => {
    expect(CONTENT_AREAS.concat(ADMIN_AREAS)).toEqual(AREAS)
    expect(ADMIN_AREAS).toEqual(['users', 'roles', 'settings', 'areas', 'backups', 'server', 'audit', 'test_centre'])
    expect(TAB_AREAS).toEqual(STUDY_TABS.map(tab => `studies.${tab}`))
    expect(ALL_AREAS).toEqual(AREAS.concat(TAB_AREAS))
    expect(STUDY_AREAS).toEqual(['studies', 'sessions', ...TAB_AREAS])
    expect(OWN_AREAS).toEqual(['sessions', 'subjects'])
  })

  it('a tab without a level of its own follows "studies", also when it says "inherit"', () => {
    expect(roleLevel({ studies: 'edit' }, 'studies.media')).toBe('edit')
    expect(roleLevel({ studies: 'edit', 'studies.media': 'inherit' }, 'studies.media')).toBe('edit')
    expect(roleLevel({ studies: 'edit', 'studies.media': 'view' }, 'studies.media')).toBe('view')
    expect(roleLevel({}, 'stimuli')).toBe('none')
  })

  it('the editor fills every area and stores only what differs from the default', () => {
    const full = completeLevels({ studies: 'view', 'studies.gallery': 'edit', 'sessions.own': true })
    expect(full.stimuli).toBe('none')
    expect(full['studies.media']).toBe('inherit')
    expect(full['studies.gallery']).toBe('edit')
    expect(full['sessions.own']).toBe(true)
    expect(full['subjects.own']).toBe(false)
    expect(compactLevels(full)).toEqual({ studies: 'view', 'studies.gallery': 'edit', 'sessions.own': true })
  })

  it('a study role reaches a tab of its study only', () => {
    const grants = [{ event: 3, group: null, levels: { 'studies.gallery': 'edit' } }]
    expect(grantAllows(grants, 'studies.gallery', 'edit', { event: 3 })).toBe(true)
    expect(grantAllows(grants, 'studies.gallery', 'edit', { event: 4 })).toBe(false)
    expect(grantAllows(grants, 'studies.media', 'edit', { event: 3 })).toBe(false)
  })

  it('pages of the administration belong to their own areas; the mail page to settings or audit', () => {
    expect(areaForPath('/admin/backups')).toBe('backups')
    expect(areaForPath('/admin/tests')).toBe('test_centre')
    expect(areaForPath('/admin/audit-log')).toBe('audit')
    expect(areaForPath('/sessions/import')).toBe('import')
    expect(areaForPath('/sessions/lsl')).toBe('biosignals')
    expect(areaForPath('/sessions/analysis/builder')).toBe('analyses')
    expect(anyAreasForPath('/admin/mail')).toEqual({ areas: ['settings', 'audit'], level: 'view' })
    expect(anyAreasForPath('/sessions/devices')).toEqual({ areas: ['biosignals', 'sessions'], level: 'view' })
  })

  it('text keys of tab areas use an underscore', () => {
    expect(areaKey('studies.media')).toBe('studies_media')
    for (const language of ['de', 'en']) {
      const texts = locale(language)
      for (const area of ALL_AREAS) {
        expect(lookup(texts, `auth.areas.${areaKey(area)}`), `${language} auth.areas.${area}`).toBeTruthy()
      }
      for (const area of AREAS) {
        expect(lookup(texts, `auth.area_desc.${areaKey(area)}`), `${language} auth.area_desc.${area}`).toBeTruthy()
      }
      for (const area of STUDY_AREAS) {
        expect(lookup(texts, `study_roles.area_desc.${areaKey(area)}`), `${language} study_roles.area_desc.${area}`).toBeTruthy()
      }
    }
  })
})

