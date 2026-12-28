export const RANGES = {
  idle_logout_minutes: [5, 480],
  max_failed_logins: [3, 20],
  lock_minutes: [1, 1440],
  auto_backup_days: [1, 30],
  auto_backup_keep: [1, 100],
  password_min_length: [6, 64],
  username_min_length: [1, 30]
}

export const RETENTION_MIN = 30
export const RETENTION_MAX = 3650
export const RETENTION_FIELDS = ['audit_retention_days', 'mail_retention_days', 'trash_retention_days']

const isWhole = (value) => typeof value === 'number' && Number.isInteger(value)

export function validateSettings(form, t) {
  const errors = {}
  for (const [field, [min, max]] of Object.entries(RANGES)) {
    if (form && !(field in form)) continue
    const value = form?.[field]
    if (!isWhole(value) || value < min || value > max) errors[field] = t('settings.error_range', { min, max })
  }
  for (const field of RETENTION_FIELDS) {
    if (form && !(field in form)) continue
    const value = form?.[field]
    if (!isWhole(value) || (value !== 0 && (value < RETENTION_MIN || value > RETENTION_MAX))) {
      errors[field] = t('settings.error_retention', { min: RETENTION_MIN, max: RETENTION_MAX })
    }
  }
  return errors
}
