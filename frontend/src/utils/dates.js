const pad = (n) => String(n).padStart(2, '0')
const DAY_ONLY = /^(\d{4})-(\d{2})-(\d{2})$/

function parts (value) {
  if (value === null || value === undefined || value === '') return null
  const day = typeof value === 'string' ? value.match(DAY_ONLY) : null
  if (day) return { y: day[1], m: day[2], d: day[3], dayOnly: true }
  const date = value instanceof Date ? value : new Date(value)
  if (Number.isNaN(date.getTime())) return null
  return {
    y: String(date.getFullYear()), m: pad(date.getMonth() + 1), d: pad(date.getDate()),
    hh: pad(date.getHours()), mm: pad(date.getMinutes()), ss: pad(date.getSeconds())
  }
}

const dayText = (p, locale) => (String(locale || 'de').startsWith('de') ? `${p.d}.${p.m}.${p.y}` : `${p.y}-${p.m}-${p.d}`)

export function formatDay (value, locale = 'de') {
  const p = parts(value)
  return p ? dayText(p, locale) : ''
}

export function formatDayTime (value, locale = 'de') {
  const p = parts(value)
  if (!p) return ''
  return p.dayOnly ? dayText(p, locale) : `${dayText(p, locale)}, ${p.hh}:${p.mm}`
}

export function formatDayClock (value, seconds = true) {
  const p = parts(value)
  if (!p || p.dayOnly) return ''
  return seconds ? `${p.hh}:${p.mm}:${p.ss}` : `${p.hh}:${p.mm}`
}
