import i18n from '@/i18n'
import { formatDay as dayOf, formatDayTime, formatDayClock } from '@/utils/dates'
import { twoDigits } from '@/utils/values'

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
    const totalSeconds = Math.floor(totalMs / 1000)
    const parts = [Math.floor(totalSeconds / 3600), Math.floor((totalSeconds % 3600) / 60), totalSeconds % 60]
    const clock = parts.map(twoDigits).join(':')
    const rest = totalMs % 1000
    return rest ? `${clock}.${String(rest).padStart(3, '0')}` : clock
  }

  const parseDuration = (text) => {
    const plain = String(text ?? '').replace(',', '.').replace(/[^0-9:.]/g, '').trim()
    if (!plain) return null
    const parts = plain.split(':')
    if (parts.length > 3) return null
    const numbers = parts.map(part => (part === '' ? 0 : Number(part)))
    if (numbers.some(number => Number.isNaN(number))) return null
    let total = 0
    for (const number of numbers) total = total * 60 + number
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
