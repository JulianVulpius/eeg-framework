import { describe, expect, it } from 'vitest'
import { helpAnchorFor } from '@/config/helpTopics'
import { menuStructure } from '@/config/menuConfig'
import { TOURS } from '@/utils/help/tours'
import { RANGES, validateSettings } from '@/utils/system/systemSettings'

const t = (key, params) => `${key}:${JSON.stringify(params)}`

describe('system settings', () => {
  const valid = { idle_logout_minutes: 30, max_failed_logins: 5, lock_minutes: 5, audit_retention_days: 0, mail_retention_days: 365 }

  it('accepts the defaults and checks the ranges like the backend', () => {
    expect(validateSettings(valid, t)).toEqual({})
    expect(RANGES.idle_logout_minutes).toEqual([5, 480])
    const errors = validateSettings({ ...valid, idle_logout_minutes: 2, max_failed_logins: 2.5, audit_retention_days: 10, mail_retention_days: '' }, t)
    expect(Object.keys(errors).sort()).toEqual(['audit_retention_days', 'idle_logout_minutes', 'mail_retention_days', 'max_failed_logins'])
    expect(errors.idle_logout_minutes).toBe('settings.error_range:{"min":5,"max":480}')
    expect(errors.audit_retention_days).toBe('settings.error_retention:{"min":30,"max":3650}')
  })
})

describe('the test centre', () => {
  it('is in the administration menu, has a help chapter and a tour step', () => {
    const admin = menuStructure.find(area => area.items.some(item => item.route === '/admin/tests'))
    expect(admin).toBeTruthy()
    expect(helpAnchorFor('/admin/tests')).toBe('8a-testzentrum')
    expect(TOURS.find(tour => tour.id === 'admin').steps.some(step => step.route === '/admin/tests')).toBe(true)
  })
})
