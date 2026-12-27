import { afterEach, describe, expect, it, vi } from 'vitest'
import { useAuth } from '@/composables/useAuth'
import { helpAnchorFor } from '@/config/helpTopics'
import { menuStructure } from '@/config/menuConfig'
import { TOURS } from '@/utils/help/tours'
import { RANGES, validateSettings } from '@/utils/system/systemSettings'
import api from '@/services/api'
import AuditLogView from '@/views/admin/AuditLogView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, restore } from '../mountPage.js'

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

describe('the audit log', () => {
  afterEach(restore)

  it('names changed research data in plain words', async () => {
    vi.useFakeTimers()
    fakeBrowser()
    useAuth().user.value = { username: 'admin', is_admin: true }
    fakeServer(api, () => ({ count: 2, actions: ['changed'], results: [
      {
        id: 1, created_at: '2026-12-26T10:00:00Z', username: 'anna', action: 'changed', target_type: 'Session', target_label: 'S001',
        details: { fields: ['notes', 'location'] }
      },
      {
        id: 2, created_at: '2026-12-26T10:05:00Z', username: 'admin', action: 'settings_changed', target_label: 'System settings',
        details: { idle_logout_minutes: [30, 45], auto_backup: [true, false], invitation_address: ['', 'http://10.0.0.5:8000'] }
      }
    ] }))
    const page = await mountPage(AuditLogView)
    await pass(50)
    expect(page.text).toContain('Forschungsdaten geändert')
    expect(page.text).toContain('Felder: Notizen, Standort')
    expect(page.text).toContain('Sitzung: S001')
    expect(page.text).toContain('Automatische Abmeldung nach (Minuten): von 30 auf 45')
    expect(page.text).toContain('von Ja auf Nein')
    expect(page.text).toContain('von - auf http://10.0.0.5:8000')
    await page.leave()
  })
})
