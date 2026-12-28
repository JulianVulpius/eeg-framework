import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import BackupReminder from '@/components/home/BackupReminder.vue'
import api from '@/services/api'
import { backupState, REMIND_DAYS } from '@/utils/system/backupReminder'
import { fakeBrowser, fakeServer, mountPage, pass, restore, t } from '../mountPage.js'

const DAY = 24 * 60 * 60 * 1000

describe('backup reminder', () => {
  const now = Date.parse('2026-11-20T10:00:00Z')

  it('no backup at all, an old one and a fresh one', () => {
    expect(backupState([], now).state).toBe('none')
    expect(backupState(undefined, now).state).toBe('none')
    const old = backupState([{ created_at: new Date(now - 9 * DAY).toISOString() }], now)
    expect(old).toMatchObject({ state: 'old', days: 9 })
    expect(backupState([{ created_at: new Date(now - DAY).toISOString() }], now).state).toBe('ok')
  })

  it('the newest backup of any kind counts, broken dates are ignored', () => {
    const list = [{ created_at: new Date(now - 30 * DAY).toISOString() }, { created_at: 'kaputt' },
      { created_at: new Date(now - 2 * DAY).toISOString() }]
    expect(backupState(list, now)).toMatchObject({ state: 'ok', days: 2 })
    expect(backupState([{ created_at: new Date(now - REMIND_DAYS * DAY).toISOString() }], now).state).toBe('old')
  })
})

describe('backup reminder with the days of the server', () => {
  it('a lab that backs up every 14 days is reminded after 28 days', () => {
    const now = Date.parse('2026-11-20T10:00:00Z')
    const list = [{ created_at: new Date(now - 20 * DAY).toISOString() }]
    expect(backupState(list, now, 28).state).toBe('ok')
    expect(backupState(list, now, 7).state).toBe('old')
  })
})

describe('backup reminder on the start page', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    fakeBrowser()
    vi.stubGlobal('sessionStorage', localStorage)
  })
  afterEach(restore)

  it.each([[false, false], [true, true]])('with a study (%s) it is shown: %s', async (hasStudies, isShown) => {
    fakeServer(api, () => ({ backups: [], reminder_days: 7, has_studies: hasStudies }))
    const page = await mountPage(BackupReminder)
    await pass(10)
    expect(page.text.includes(t('backup_reminder.title'))).toBe(isShown)
    await page.leave()
  })
})
