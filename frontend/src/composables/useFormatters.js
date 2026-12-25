import i18n from '@/i18n'
import { formatDay as dayOf, formatDayTime, formatDayClock } from '@/utils/dates'

const language = () => i18n.global.locale?.value ?? i18n.global.locale

export function useFormatters() {
  const formatDate = (value) => formatDayTime(value, language()) || '-'
  const formatDay = (value) => dayOf(value, language()) || '-'
  const formatTime = (value, seconds = true) => formatDayClock(value, seconds) || '-'

  const formatPeriod = (from, to) => {
    const start = formatDate(from)
    if (!to || formatDate(to) === start) return start
    const end = formatDay(from) === formatDay(to) ? formatTime(to, false) : formatDate(to)
    return i18n.global.t('common.range', { from: start, to: end })
  }

  const formatDuration = (seconds) => {
    if (!seconds && seconds !== 0) return '00:00:00'
    const totalMs = Math.round(Number(seconds) * 1000)
    const h = Math.floor(totalMs / 3600000).toString().padStart(2, '0')
    const m = Math.floor((totalMs % 3600000) / 60000).toString().padStart(2, '0')
    const s = Math.floor((totalMs % 60000) / 1000).toString().padStart(2, '0')
    const ms = totalMs % 1000
    return ms ? `${h}:${m}:${s}.${ms.toString().padStart(3, '0')}` : `${h}:${m}:${s}`
  }

  const parseDuration = (text) => {
    const plain = String(text ?? '').replace(',', '.').replace(/[^0-9:.]/g, '').trim()
    if (!plain) return null
    const parts = plain.split(':')
    if (parts.length > 3) return null
    const numbers = parts.map(part => (part === '' ? 0 : Number(part)))
    if (numbers.some(number => Number.isNaN(number))) return null
    let total = 0
    for (const n of numbers) total = total * 60 + n
    return Math.round(total * 1000) / 1000
  }

  const getAbsoluteUrl = (path) => {
    if (!path) return ''
    if (path.startsWith('http')) return path
    const baseUrl = (import.meta.env.VITE_API_URL || '').replace(/\/api\/?$/, '')
    return baseUrl + path
  }

  return {
    formatDate,
    formatDay,
    formatTime,
    formatPeriod,
    formatDuration,
    parseDuration,
    getAbsoluteUrl
  }
}
