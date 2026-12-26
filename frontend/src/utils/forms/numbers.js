import { isGiven } from '@/utils/values'

const PATTERNS = { INTEGER: /^[+-]?\d+$/, FLOAT: /^[+-]?(\d+([.,]\d*)?|[.,]\d+)$/ }

export function numberIn (typed, type) {
  if (typeof typed === 'number') return typed
  const text = String(typed ?? '').trim()
  return PATTERNS[type].test(text) ? Number(text.replace(',', '.')) : NaN
}

export function shownNumber (value, locale = 'de') {
  if (!isGiven(value)) return ''
  return typeof value === 'number' && locale.startsWith('de') ? String(value).replace('.', ',') : String(value)
}
