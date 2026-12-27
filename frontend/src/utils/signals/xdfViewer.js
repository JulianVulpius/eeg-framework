import { fixedNumber } from '@/utils/numberText'
import { finiteOrNull, twoDigits } from '@/utils/values'

export const MAX_CHANNELS = 8
export const MIN_WINDOW_S = 0.1

export function numericStreams(streams) {
  return (streams || []).filter(stream => stream?.id != null && stream.marker_count == null)
}

export function defaultStream(streams) {
  const numeric = numericStreams(streams)
  return numeric.find(entry => String(entry.type).toUpperCase() === 'EEG') || numeric[0] || null
}

export function channelParam(picked) {
  return [...new Set((picked || []).map(Number).filter(n => Number.isInteger(n) && n >= 0))]
    .slice(0, MAX_CHANNELS).join(',')
}

export function toggleChannel(picked, channel) {
  const list = [...(picked || [])]
  const at = list.indexOf(channel)
  if (at >= 0) {
    if (list.length > 1) list.splice(at, 1)
  } else if (list.length < MAX_CHANNELS) {
    list.push(channel)
    list.sort((a, b) => a - b)
  }
  return list
}

export function channelDatasets(overview, index, colors = {}) {
  const series = overview?.series?.[index]
  if (!series) return []
  const times = overview.t || []
  const points = (values) => times.map((x, i) => ({ x, y: values?.[i] ?? null }))
  const spanGaps = gapSpan(overview)
  const thin = { pointRadius: 0, pointHitRadius: 0, spanGaps }
  return [
    { ...thin, label: 'min', data: points(series.min), borderWidth: 0, fill: false, borderColor: 'transparent' },
    { ...thin, label: 'max', data: points(series.max), borderWidth: 0, fill: '-1', borderColor: 'transparent',
      backgroundColor: colors.band || 'rgba(59, 130, 246, 0.18)' },
    { label: series.label, data: points(series.mean), borderWidth: 1.2, pointRadius: 0, pointHitRadius: 4,
      spanGaps, borderColor: colors.line || '#3b82f6', fill: false }
  ]
}

export function gapSpan(overview) {
  const width = Number(overview?.bucket_s)
  return Number.isFinite(width) && width > 0 ? width * 3.5 : false
}

export function fullRange(overview) {
  if (!overview) return null
  return { start: Number(overview.start_s), end: Number(overview.end_s) }
}

export function shownWindow(overview) {
  if (!overview) return null
  const win = overview.window
  return win ? { start: Number(win.start_s), end: Number(win.end_s) } : fullRange(overview)
}

export function clampWindow(win, full, keepWidth = false) {
  const total = full.end - full.start
  if (!(total > 0)) return { ...full }
  let start = Number(win.start)
  let end = Number(win.end)
  if (win.start === '' || win.start === null || !Number.isFinite(start)) start = full.start
  if (win.end === '' || win.end === null || !Number.isFinite(end)) end = full.end
  if (end < start) [start, end] = [end, start]
  if (!keepWidth) {
    start = Math.max(start, full.start)
    end = Math.min(end, full.end)
  }
  const width = Math.min(total, Math.max(end - start, Math.min(MIN_WINDOW_S, total)))
  if (end - start < width) start = (start + end) / 2 - width / 2
  start = Math.min(Math.max(start, full.start), full.end - width)
  return { start, end: start + width }
}

export function zoomWindow(win, full, factor) {
  const middle = (win.start + win.end) / 2
  const half = ((win.end - win.start) * factor) / 2
  return clampWindow({ start: middle - half, end: middle + half }, full, true)
}

export function panWindow(win, full, share) {
  const delta = (win.end - win.start) * share
  return clampWindow({ start: win.start + delta, end: win.end + delta }, full, true)
}

export function segmentWindow(segment, full, margin = 0.1) {
  const start = Number(segment?.start_s)
  const end = Number(segment?.end_s)
  const pad = Math.max((end - start) * margin, MIN_WINDOW_S / 2)
  return clampWindow({ start: start - pad, end: end + pad }, full)
}

export function isFullWindow(win, full, tolerance = 0.001) {
  if (!win || !full) return true
  return win.start - full.start <= tolerance && full.end - win.end <= tolerance
}

export function windowParams(win, full) {
  if (!win || !full || isFullWindow(win, full)) return {}
  const round = (value) => Math.round(value * 10000) / 10000
  return { start: round(win.start), end: round(win.end) }
}

export function axisDecimals(win) {
  const width = win ? win.end - win.start : Infinity
  if (width < 2) return 2
  return width < 20 ? 1 : 0
}

export function formatSeconds(seconds, decimals = 1) {
  const value = Number(seconds)
  if (!Number.isFinite(value)) return '-'
  const sign = value < 0 ? '-' : ''
  const abs = Number(Math.abs(value).toFixed(decimals))
  const minutes = Math.floor(abs / 60)
  const rest = (abs - minutes * 60).toFixed(decimals)
  const [whole, frac] = rest.split('.')
  return `${sign}${minutes}:${twoDigits(whole)}${frac !== undefined ? `.${frac}` : ''}`
}

export function formatValue(value) {
  const number = finiteOrNull(value)
  if (number === null) return '-'
  if (number === 0) return '0'
  const digits = Math.abs(number) >= 1000 ? 0 : Math.max(0, 3 - Math.floor(Math.log10(Math.abs(number))))
  return fixedNumber(number, Math.min(digits, 4))
}

export function segmentDuration(segment) {
  const value = Number(segment?.end_s) - Number(segment?.start_s)
  return Number.isFinite(value) && value > 0 ? value : 0
}
