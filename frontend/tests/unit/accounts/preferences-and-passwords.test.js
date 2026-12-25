import { describe, expect, it } from 'vitest'
import { passwordChecks, usernameOk } from '@/utils/accounts/passwordRules'
import {
  applyPreferences, DEFAULT_PREFERENCES, differsFromDefaults, standardWith, toastDuration, toastPlacement, withDefaults
} from '@/utils/accounts/preferences'

describe('personal settings', () => {
  it('unknown keys and values fall back to the defaults', () => {
    expect(withDefaults({ density: 'compact', colour: 'pink', font_scale: 'huge' })).toEqual({ ...DEFAULT_PREFERENCES, density: 'compact' })
    expect(withDefaults(null)).toEqual(DEFAULT_PREFERENCES)
  })

  it('how long a message stays: errors and warnings longer', () => {
    expect(toastDuration({}, 'success')).toBe(4500)
    expect(toastDuration({ toast_duration: 'short' }, 'success')).toBe(2500)
    expect(toastDuration({ toast_duration: 'long' }, 'info')).toBe(8000)
    expect(toastDuration({}, 'error')).toBeGreaterThan(toastDuration({}, 'success'))
  })

  it('where messages appear', () => {
    expect(toastPlacement('bottom-center')).toEqual({ vertical: 'bottom', horizontal: 'center' })
    expect(toastPlacement('nonsense')).toEqual({ vertical: 'bottom', horizontal: 'center' })
  })

  it('text size, density and animations land on <html>', () => {
    const set = {}
    applyPreferences({ font_scale: 'large', density: 'compact' }, { setAttribute: (k, v) => { set[k] = v } })
    expect(set).toEqual({ 'data-font-scale': 'large', 'data-density': 'compact', 'data-motion': 'system' })
    applyPreferences({}, null)
  })
})

describe('password rules on the page', () => {
  const strict = { min_length: 10, require_digit: true, require_mixed_case: true, require_special: true }
  it('the list ticks itself off while typing', () => {
    expect(passwordChecks('', strict).map(c => c.key)).toEqual(['length', 'digit', 'mixed_case', 'special'])
    expect(passwordChecks('Labor-EEG-2026', strict).every(c => c.ok)).toBe(true)
    expect(passwordChecks('laboreeg2026', strict).filter(c => !c.ok).map(c => c.key)).toEqual(['mixed_case', 'special'])
    expect(passwordChecks('Ölmühle-2026', strict).every(c => c.ok)).toBe(true)
  })

  it('by default only the length; the second entry must match when it is asked for', () => {
    expect(passwordChecks('abc', null).map(c => c.key)).toEqual(['length'])
    const passwordOk = (password, repeat) => passwordChecks(password, null, repeat).every(c => c.ok)
    expect(passwordOk('achtlang')).toBe(true)
    expect(passwordOk('achtlang', 'achtlanG')).toBe(false)
    expect(passwordOk('achtlang', 'achtlang')).toBe(true)
  })

  it('user names', () => {
    expect(usernameOk('ab', null)).toBe(false)
    expect(usernameOk(' abc ', null)).toBe(true)
    expect(usernameOk('abc', { username_min_length: 5 })).toBe(false)
  })
})

describe('lab standard of the look', () => {
  it('only differences from the built-in defaults are kept', () => {
    expect(standardWith({}, 'toast_position', 'top-right')).toEqual({ toast_position: 'top-right' })
    expect(standardWith({ toast_position: 'top-right' }, 'toast_position', 'bottom-center')).toEqual({})
    expect(differsFromDefaults({})).toBe(false)
    expect(differsFromDefaults({ density: 'compact' })).toBe(true)
    expect(withDefaults({ density: 'compact' }).toast_position).toBe(DEFAULT_PREFERENCES.toast_position)
  })
})
