const PATTERN = /^(.*?)(\d+)$/

export function nextIdentifier (identifiers) {
  const counts = new Map()
  for (const identifier of identifiers || []) {
    const match = PATTERN.exec(String(identifier).trim())
    if (!match) continue
    const [, prefix, digits] = match
    const entry = counts.get(prefix) || { prefix, uses: 0, last: 0, width: 0 }
    entry.uses++
    if (Number(digits) >= entry.last) Object.assign(entry, { last: Number(digits), width: digits.length })
    counts.set(prefix, entry)
  }
  const best = [...counts.values()].sort((a, b) => b.uses - a.uses)[0]
  return best ? `${best.prefix}${String(best.last + 1).padStart(best.width, '0')}` : 'P-001'
}

export function identifierSeries (first, count) {
  const amount = Math.max(0, Math.floor(Number(count) || 0))
  const match = PATTERN.exec(String(first || '').trim())
  if (!match) return amount === 1 && String(first || '').trim() ? [String(first).trim()] : []
  const [, prefix, digits] = match
  return Array.from({ length: amount }, (_, i) => `${prefix}${String(Number(digits) + i).padStart(digits.length, '0')}`)
}
