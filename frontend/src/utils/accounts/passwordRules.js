export const DEFAULT_PASSWORD_RULES = Object.freeze({
  min_length: 8, require_digit: false, require_mixed_case: false, require_special: false, username_min_length: 3
})

const isSpecial = (char) => !/[\p{L}\p{N}\s]/u.test(char)

export function passwordChecks (password, rules, repeat) {
  const wanted = { ...DEFAULT_PASSWORD_RULES, ...(rules || {}) }
  const value = password || ''
  const chars = [...value]
  const hasLower = chars.some(char => char !== char.toUpperCase())
  const hasUpper = chars.some(char => char !== char.toLowerCase())
  const checks = [{ key: 'length', ok: chars.length >= wanted.min_length, params: { n: wanted.min_length } }]
  if (wanted.require_digit) checks.push({ key: 'digit', ok: chars.some(char => /\p{N}/u.test(char)), params: {} })
  if (wanted.require_mixed_case) checks.push({ key: 'mixed_case', ok: hasLower && hasUpper, params: {} })
  if (wanted.require_special) checks.push({ key: 'special', ok: chars.some(isSpecial), params: {} })
  if (repeat !== undefined) checks.push({ key: 'repeat', ok: value.length > 0 && value === repeat, params: {} })
  return checks
}

export const usernameOk = (username, rules) =>
  (username || '').trim().length >= ({ ...DEFAULT_PASSWORD_RULES, ...(rules || {}) }).username_min_length
