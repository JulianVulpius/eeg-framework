const PATTERNS = { INTEGER: /^[+-]?\d+$/, FLOAT: /^[+-]?(\d+([.,]\d*)?|[.,]\d+)$/ }

export function numberIn (typed, type) {
  if (typeof typed === 'number') return typed
  const text = String(typed ?? '').trim()
  return PATTERNS[type].test(text) ? Number(text.replace(',', '.')) : NaN
}
