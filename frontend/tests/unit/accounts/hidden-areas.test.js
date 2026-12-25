import { describe, expect, it } from 'vitest'
import { useAuth } from '@/composables/useAuth'
import { cleanHidden, moduleOf, MODULES, routeHidden } from '@/utils/accounts/modules'
import { availableTours } from '@/utils/help/tours'
import { roadmapSteps } from '@/utils/studies/roadmap'

describe('areas a lab can hide', () => {
  it('a page belongs to at most one area, only the page of the devices to two; the core of a study never', () => {
    expect(moduleOf('/sessions/lsl')?.id).toBe('biosignals')
    expect(moduleOf('/masterdata/eeg-channels?x=1')?.id).toBe('biosignals')
    expect(moduleOf('/stimuli/items')?.id).toBe('presentation')
    expect(moduleOf('/sessions/analysis/builder#addons')?.id).toBe('analysis_builder')
    expect(moduleOf('/sessions/analysis')).toBeNull()
    expect(moduleOf('/sessions/heartrates')).toBeNull()
    for (const route of ['/events', '/events/page-groups', '/sessions/list', '/metadata/groups', '/masterdata/subjects', '/admin/settings']) {
      expect(moduleOf(route), route).toBeNull()
    }
    const all = MODULES.flatMap(module => module.routes)
    expect(all.filter((route, i) => all.indexOf(route) !== i)).toEqual(['/sessions/devices'])
  })

  it('hidden is hidden only for the parts the lab switched off', () => {
    expect(routeHidden('/sessions/heartrate', ['heartrate'])).toBe(true)
    expect(routeHidden('/sessions/heartrate', [])).toBe(false)
    expect(routeHidden('/sessions/heartrate', undefined)).toBe(false)
    expect(routeHidden('/sessions/devices', ['heartrate'])).toBe(false)
    expect(routeHidden('/sessions/devices', ['biosignals'])).toBe(false)
    expect(routeHidden('/sessions/devices', ['heartrate', 'biosignals'])).toBe(true)
    expect(routeHidden('/events', ['heartrate', 'biosignals'])).toBe(false)
    expect(cleanHidden(['heartrate', 'nonsense', 'biosignals', 'heartrate'])).toEqual(['biosignals', 'heartrate'])
    expect(cleanHidden('heartrate')).toEqual([])
  })

  it('a hidden area brings no tour, but the rights stay as they are', () => {
    const hidden = ['markers', 'biosignals']
    const auth = {
      isSubjectOnly: { value: false }, subject: { value: null }, can: () => true,
      canOpen: () => true, offers: (route) => !routeHidden(route, hidden)
    }
    const ids = availableTours(auth).map(item => item.id)
    expect(ids).not.toContain('build_markers')
    expect(ids).toContain('devices')
    expect(availableTours({ ...auth, offers: (route) => !routeHidden(route, [...hidden, 'heartrate']) }).map(item => item.id)).not.toContain('devices')
    expect(ids).toContain('basics')
    expect(ids).toContain('build_form')
    expect(availableTours({ ...auth, offers: undefined }).map(item => item.id)).toContain('build_markers')
    const data = { event: { id: 1 }, steps: ['design', 'subjects', 'devices', 'sessions', 'evaluate'].map(key => ({ key, state: 'open' })) }
    expect(roadmapSteps(data, { skip: ['devices'] }).map(step => step.key)).toEqual(['design', 'subjects', 'sessions', 'evaluate'])
    expect(roadmapSteps(data).length).toBe(5)
  })

  it('a hidden area can still be opened by its address, it is only no longer offered', () => {
    const auth = useAuth()
    auth.user.value = { is_admin: false, levels: { triggers: 'edit' }, app_settings: { hidden_modules: ['markers'] } }
    expect([auth.canOpen('/triggers/groups'), auth.offers('/triggers/groups')]).toEqual([true, false])
    auth.user.value = { is_admin: false, levels: { triggers: 'edit' }, app_settings: { hidden_modules: [] } }
    expect(auth.offers('/triggers/groups')).toBe(true)
    auth.forget()
  })
})
