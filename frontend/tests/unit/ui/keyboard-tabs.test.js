import { describe, expect, it } from 'vitest'
import { nextTabKey, panelIdFor, tabIdFor } from '@/utils/ui/tabs'

describe('tabs: the keyboard of the WAI-ARIA pattern', () => {
  const keys = ['general', 'groups', 'roles']

  it('the arrow keys go round, Home and End jump to the ends', () => {
    expect(nextTabKey(keys, 'general', 'ArrowRight')).toBe('groups')
    expect(nextTabKey(keys, 'roles', 'ArrowRight')).toBe('general')
    expect(nextTabKey(keys, 'general', 'ArrowLeft')).toBe('roles')
    expect(nextTabKey(keys, 'groups', 'Home')).toBe('general')
    expect(nextTabKey(keys, 'groups', 'End')).toBe('roles')
  })

  it('other keys are left to the browser, an unknown tab starts at the first', () => {
    expect(nextTabKey(keys, 'groups', 'Enter')).toBe(null)
    expect(nextTabKey(keys, 'groups', 'Tab')).toBe(null)
    expect(nextTabKey([], 'groups', 'ArrowRight')).toBe(null)
    expect(nextTabKey(undefined, 'groups', 'ArrowRight')).toBe(null)
    expect(nextTabKey(keys, 'gone', 'ArrowRight')).toBe('groups')
  })

  it('tab and panel ids are stable and safe as HTML ids', () => {
    expect(tabIdFor('study', 'groups')).toBe('study-tab-groups')
    expect(tabIdFor('device', 'meta data')).toBe('device-tab-meta_data')
    expect(tabIdFor('device', 7)).toBe('device-tab-7')
    expect(panelIdFor('study')).toBe('study-panel')
  })
})
