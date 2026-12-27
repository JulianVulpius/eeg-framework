import { describe, expect, it } from 'vitest'
import { backupState, REMIND_DAYS } from '@/utils/system/backupReminder'
import { canDelete, confirmMatches, downloadUrl, lastRestoreState, problemText, restoreProblem, spaceLow } from '@/utils/system/backups'

const MB = 1024 ** 2

describe('backups on the page', () => {
  const manual = { name: 'eeg_framework_2026-11-18_1200_von_hand.zip', kind: 'manual', size: 40 * MB }
  const automatic = { name: 'eeg_framework_2026-11-18_0300.zip', kind: 'automatic', size: 40 * MB }

  it('only backups made by hand can be deleted - and not the one waiting to be restored', () => {
    expect(canDelete(manual, null)).toBe(true)
    expect(canDelete(automatic, null)).toBe(false)
    expect(canDelete(manual, { name: manual.name })).toBe(false)
    expect(canDelete(manual, { name: automatic.name })).toBe(true)
    expect(canDelete(undefined, null)).toBe(false)
  })

  it('a restore is confirmed by typing the exact name (spaces around it do not matter)', () => {
    expect(confirmMatches(manual.name, manual)).toBe(true)
    expect(confirmMatches(`  ${manual.name} `, manual)).toBe(true)
    expect(confirmMatches(manual.name.toUpperCase(), manual)).toBe(false)
    expect(confirmMatches('', manual)).toBe(false)
    expect(confirmMatches(undefined, manual)).toBe(false)
    expect(confirmMatches(manual.name, null)).toBe(false)
  })

  it('the download is a link below the API, with the name encoded', () => {
    expect(downloadUrl('a b.zip')).toBe('/api/admin/backups/a%20b.zip/download/')
    expect(downloadUrl('x.zip', '/api')).toBe('/api/admin/backups/x.zip/download/')
    expect(downloadUrl('../x.zip')).toBe('/api/admin/backups/..%2Fx.zip/download/')
  })

  it('an error of the server is shown in the language of the page when its code is known', () => {
    const t = (key, params) => `${key}:${JSON.stringify(params)}`
    expect(problemText({ code: 'no_space', params: { needed: '80 MB' }, detail: 'Not enough space.' }, t))
      .toBe('backups.problem.no_space:{"needed":"80 MB"}')
    expect(problemText({ code: 'new_thing', detail: 'Something new.' }, t, () => false)).toBe('Something new.')
    expect(problemText({ detail: 'No code.' }, t)).toBe('No code.')
    expect(problemText(undefined, t)).toBe('')
  })

  it('the drive counts as getting full below two backups of the newest size plus 500 MB', () => {
    const overview = (free) => ({ free_space: free, backups: [{ size: 100 * MB }, { size: 10 * MB }] })
    expect(spaceLow(overview(699 * MB))).toBe(true)
    expect(spaceLow(overview(700 * MB))).toBe(false)
    expect(spaceLow({ free_space: 1, backups: [] })).toBe(false)
    expect(spaceLow({ free_space: null, backups: [{ size: 1 }] })).toBe(false)
  })

  it('the last restore is reported as done or failed - or not at all', () => {
    expect(lastRestoreState({ last_restore: { ok: true } })).toBe('ok')
    expect(lastRestoreState({ last_restore: { ok: false, error: 'x' } })).toBe('failed')
    expect(lastRestoreState({ last_restore: null })).toBe('')
    expect(lastRestoreState(undefined)).toBe('')
  })

  it('a restore that failed says why, one that was cut off has to be repeated', () => {
    const t = (key, params) => `${key} ${Object.values(params).join(', ')}`.trim()
    const problem = (last) => restoreProblem({ name: 'a.zip', ...last }, t, (key) => key === 'backups.problem.newer')
    expect(problem({ code: 'interrupted', error: 'The restore was interrupted.' })).toBe('backups.restore_interrupted a.zip')
    expect(problem({ code: 'newer', error: 'This backup comes from ...' })).toBe('backups.restore_failed a.zip, backups.problem.newer')
    expect(problem({ code: '', error: 'Disk full.' })).toBe('backups.restore_failed a.zip, Disk full')
  })
})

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
