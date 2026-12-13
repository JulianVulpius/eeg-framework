export const DEFAULT_PASSWORD_RULES = Object.freeze({
  min_length: 8, require_digit: false, require_mixed_case: false, require_special: false, username_min_length: 3
})

export const isSpecial = (char) => !/[\p{L}\p{N}\s]/u.test(char)

export function passwordChecks (password, rules, repeat) {
  const value = password || ''
  const r = { ...DEFAULT_PASSWORD_RULES, ...(rules || {}) }
  const chars = [...value]
  const checks = [{ key: 'length', ok: chars.length >= r.min_length, params: { n: r.min_length } }]
  if (r.require_digit) checks.push({ key: 'digit', ok: chars.some(c => /\p{N}/u.test(c)), params: {} })
  if (r.require_mixed_case) {
    checks.push({ key: 'mixed_case', ok: chars.some(c => c !== c.toUpperCase()) && chars.some(c => c !== c.toLowerCase()), params: {} })
  }
  if (r.require_special) checks.push({ key: 'special', ok: chars.some(isSpecial), params: {} })
  if (repeat !== undefined) checks.push({ key: 'repeat', ok: value.length > 0 && value === repeat, params: {} })
  return checks
}

export const passwordOk = (password, rules, repeat) => passwordChecks(password, rules, repeat).every(check => check.ok)

export const usernameOk = (username, rules) =>
  (username || '').trim().length >= ({ ...DEFAULT_PASSWORD_RULES, ...(rules || {}) }).username_min_length
