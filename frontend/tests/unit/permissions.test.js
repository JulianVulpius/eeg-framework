import { describe, it, expect } from 'vitest'
import { anyAreasForPath, areaForPath, completeLevels, compactLevels, grantAllows, isSubjectPath, safeRedirect } from '@/utils/permissions'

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
