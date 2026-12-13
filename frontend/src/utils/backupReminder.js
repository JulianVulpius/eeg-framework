export const REMIND_DAYS = 7
const DAY_MS = 24 * 60 * 60 * 1000

export function backupState (backups, now = Date.now(), remindDays = REMIND_DAYS) {
  const times = (Array.isArray(backups) ? backups : [])
    .map(entry => Date.parse(entry?.created_at || ''))
    .filter(time => Number.isFinite(time))
  if (!times.length) return { state: 'none', days: null, newest: null }
  const newest = Math.max(...times)
  const days = Math.max(0, Math.floor((now - newest) / DAY_MS))
  return { state: days >= remindDays ? 'old' : 'ok', days, newest: new Date(newest).toISOString() }
}
