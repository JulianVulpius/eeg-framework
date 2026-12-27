import { formatDay } from '@/utils/dates'
import { twoDigits } from '@/utils/values'

const isGerman = (locale) => String(locale || 'de').startsWith('de')

function dayOf (y, m, d) {
  const date = new Date(Date.UTC(2000, 0, 1))
  date.setUTCFullYear(y, m - 1, d)
  return y >= 1 && date.getUTCFullYear() === y && date.getUTCMonth() === m - 1 && date.getUTCDate() === d
    ? `${String(y).padStart(4, '0')}-${twoDigits(m)}-${twoDigits(d)}`
    : null
}

function fullYear (text, thisYear) {
  if (text.length === 4) return Number(text)
  const near = 2000 + Number(text)
  return near > thisYear + 10 ? near - 100 : near
}

function parseDay (text, locale, thisYear) {
  const iso = text.match(/^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$/) || (!isGerman(locale) && text.match(/^(\d{4})(\d{2})(\d{2})$/))
  if (iso) return dayOf(Number(iso[1]), Number(iso[2]), Number(iso[3]))
  const local = text.match(isGerman(locale) ? /^(\d{1,2})[-/., ]+(\d{1,2})[-/., ]+(\d{4}|\d{2})$/ : /^(\d{1,2})\.(\d{1,2})\.(\d{4}|\d{2})$/) ||
    (isGerman(locale) && text.match(/^(\d{2})(\d{2})(\d{4}|\d{2})$/))
  return local ? dayOf(fullYear(local[3], thisYear), Number(local[2]), Number(local[1])) : null
}

function parseClock (text) {
  const hit = text.match(/^(\d{1,2})[:.,h ]*(\d{2})$/) || text.match(/^(\d{1,2})$/)
  if (!hit) return null
  const h = Number(hit[1])
  const m = Number(hit[2] || 0)
  return h < 24 && m < 60 ? `${twoDigits(h)}:${twoDigits(m)}` : null
}

export function parseDateText (raw, kind = 'date', locale = 'de', thisYear = new Date().getFullYear()) {
  const text = String(raw ?? '').trim()
  if (!text) return ''
  if (kind === 'time') return parseClock(text.replace(/^(\d{2}:\d{2}):\d{2}$/, '$1'))
  if (kind === 'date') return parseDay(text, locale, thisYear)
  const parts = text.match(/^(.*?\d)(?:T|\s*,\s*|\s+)(\d{1,2}(?:[:.h]?\d{2})?)(?::\d{2})?$/) || text.match(/^(\d{8})(\d{4})$/)
  const day = parts && parseDay(parts[1].trim(), locale, thisYear)
  const clock = parts && parseClock(parts[2])
  return day && clock ? `${day}T${clock}` : null
}

export function dateText (value, kind = 'date', locale = 'de') {
  const text = String(value ?? '')
  if (kind === 'time') return /^\d{2}:\d{2}/.test(text) ? text.slice(0, 5) : text
  const hit = text.match(/^(\d{4}-\d{2}-\d{2})(?:T(\d{2}:\d{2}))?/)
  if (!hit) return text
  const day = formatDay(hit[1], locale)
  return kind === 'datetime' && hit[2] ? `${day} ${hit[2]}` : day
}

export const noSuchDay = (raw) =>
  /^\s*(?:\d{1,2}[-/., ]+\d{1,2}[-/., ]+\d{2,4}|\d{4}[-/.]\d{1,2}[-/.]\d{1,2})(?:[T\s,]+[\d:.h]+)?\s*$/.test(String(raw ?? ''))
