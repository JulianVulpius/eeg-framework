import { afterEach, describe, expect, it, vi } from 'vitest'
import { useAuth } from '@/composables/useAuth'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useToast } from '@/composables/useToast'
import { helpAnchorFor } from '@/config/helpTopics'
import { menuStructure } from '@/config/menuConfig'
import { TOURS } from '@/utils/help/tours'
import { RANGES, validateSettings } from '@/utils/system/systemSettings'
import api from '@/services/api'
import RetentionCard from '@/components/domain/admin/RetentionCard.vue'
import AuditLogView from '@/views/admin/AuditLogView.vue'
import TestCentreView from '@/views/admin/TestCentreView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, refused, restore } from '../mountPage.js'

const t = (key, params) => `${key}:${JSON.stringify(params)}`

describe('system settings', () => {
  const valid = { idle_logout_minutes: 30, max_failed_logins: 5, lock_minutes: 5, audit_retention_days: 0, mail_retention_days: 365, trash_retention_days: 90 }

  it('accepts the defaults and checks the ranges like the backend', () => {
    expect(validateSettings(valid, t)).toEqual({})
    expect(RANGES.idle_logout_minutes).toEqual([5, 480])
    const errors = validateSettings({ ...valid, idle_logout_minutes: 2, max_failed_logins: 2.5, audit_retention_days: 10, mail_retention_days: '', trash_retention_days: 29 }, t)
    expect(Object.keys(errors).sort()).toEqual(['audit_retention_days', 'idle_logout_minutes', 'mail_retention_days', 'max_failed_logins', 'trash_retention_days'])
    expect(errors.idle_logout_minutes).toBe('settings.error_range:{"min":5,"max":480}')
    expect(errors.audit_retention_days).toBe('settings.error_retention:{"min":30,"max":3650}')
  })
})

describe('the retention', () => {
  afterEach(restore)

  it('names the files in the trash and empties it when nothing else is due', async () => {
    vi.useFakeTimers()
    fakeBrowser()
    useAuth().user.value = { username: 'admin', is_admin: true }
    const days = { audit_retention_days: 0, mail_retention_days: 0, trash_retention_days: 90 }
    const counts = { audit_entries: 0, audit_total: 5, mail_entries: 0, mail_total: 0, eml_files: 0, trash_files: 3, trash_total: 8 }
    const result = { audit_entries: 0, mail_entries: 0, eml_files: 0, eml_errors: 0, trash_files: 2, trash_left: 1 }
    fakeServer(api, ({ method }) => (method === 'post' ? { result } : { ...days, retention: { ...days, ...counts, last_cleanup_at: null } }))
    const page = await mountPage(RetentionCard)
    await pass(50)
    expect(page.text).toContain('3 von 8 Dateien im Papierkorb')
    expect(page.node(node => node.props.id === 'settings-trash_retention_days').value).toBe(90)
    await page.click('Jetzt bereinigen')
    await useGlobalModal().confirm()
    await pass(50)
    await page.leave()
    expect(useToast().toasts.value.splice(0).map(toast => toast.message).join(' ')).toMatch(/2 Dateien im Papierkorb.*1 Datei im Papierkorb ließ sich nicht löschen/)
  })
})

describe('the test centre', () => {
  afterEach(restore)

  it('is in the administration menu, has a help chapter and a tour step', () => {
    const admin = menuStructure.find(area => area.items.some(item => item.route === '/admin/tests'))
    expect(admin).toBeTruthy()
    expect(helpAnchorFor('/admin/tests')).toBe('8a-testzentrum')
    expect(TOURS.find(tour => tour.id === 'admin').steps.some(step => step.route === '/admin/tests')).toBe(true)
  })

  it('writes sizes in the language of the page', async () => {
    vi.useFakeTimers()
    fakeBrowser()
    useAuth().user.value = { username: 'admin', is_admin: true }
    fakeServer(api, ({ url }) => (url === 'admin/test-centre/' ? { available: false, runs: [] } : {
      result: 'ok', checks: [{ key: 'database', state: 'ok', params: { size_mb: 1.4 } }, { key: 'free_space', state: 'ok', params: { gb: 34.2 } }]
    }))
    const page = await mountPage(TestCentreView)
    await pass(50)
    expect(page.text).toMatch(/\(1,4 MB\).*34,2 GB frei/)
    await page.speak('en')
    expect(page.text).toMatch(/1\.4 MB.*34\.2 GB/)
    await page.leave()
  })

  it('says once why the demo study could not be made', async () => {
    vi.useFakeTimers()
    fakeBrowser()
    useAuth().user.value = { username: 'admin', is_admin: true }
    fakeServer(api, ({ method, url }) => {
      if (method === 'post') throw refused(409, { error_code: 'DEMO_FAILED', detail: 'Diese Namen gibt es schon.' })
      return url === 'admin/demo-data/' ? { exists: false, name: '' } : {}
    })
    const page = await mountPage(TestCentreView)
    await pass(50)
    await page.click(page.node('demo-create'))
    await useGlobalModal().confirm()
    expect(useToast().toasts.value.map(toast => toast.message)).toEqual(['Diese Namen gibt es schon.'])
    expect(useGlobalModal().isWarningOpen.value).toBe(false)
    await page.leave()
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
