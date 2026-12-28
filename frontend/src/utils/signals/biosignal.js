import { shownNumber } from '@/utils/numberText'
import { finiteOrNull, isGiven, twoDigits } from '@/utils/values'

export const MAX_BATCH = 500
const MAX_BUFFERED = 20000

export function createSampleBuffer(maxBuffered = MAX_BUFFERED) {
  let items = []
  let dropped = 0
  return {
    add(sample) {
      items.push(sample)
      if (items.length > maxBuffered) {
        dropped += items.length - maxBuffered
        items = items.slice(items.length - maxBuffered)
      }
    },
    take(max = MAX_BATCH) {
      const batch = items.slice(0, max)
      items = items.slice(batch.length)
      return batch
    },
    putBack(batch) {
      items = batch.concat(items)
      if (items.length > maxBuffered) {
        dropped += items.length - maxBuffered
        items = items.slice(0, maxBuffered)
      }
    },
    get size() { return items.length },
    get dropped() { return dropped }
  }
}

export function deviceSeconds(payload) {
  const raw = payload?.timestamp ?? payload?.ts ?? payload?.time
  const number = Number(raw)
  if (!isGiven(raw) || !Number.isFinite(number)) return null
  return number > 1e11 ? number / 1000 : number
}

export const PULSE_KIND = 'HR'

export function sampleKind(payload) {
  if (payload?.bpm !== undefined && payload?.bpm !== null) return PULSE_KIND
  const kind = String(payload?.kind ?? payload?.modality ?? payload?.signal ?? '').trim().toUpperCase()
  return /^[A-Z0-9_-]{1,30}$/.test(kind) ? kind : PULSE_KIND
}

export function sampleValue(payload) {
  const raw = payload?.bpm ?? payload?.value
  if (!isGiven(raw) || typeof raw === 'boolean') return null
  const number = Number(raw)
  if (!Number.isFinite(number)) return null
  return sampleKind(payload) === PULSE_KIND && number <= 0 ? null : number
}

export function formatSample(value, kind) {
  const number = finiteOrNull(value)
  if (number === null) return '--'
  if (kind === PULSE_KIND) return String(Math.round(number))
  return shownNumber(Math.round(number * 100) / 100)
}

export function formatElapsed(elapsed) {
  const total = Math.max(0, Math.round(Number(elapsed) || 0))
  const hours = Math.floor(total / 3600)
  const minutes = Math.floor((total % 3600) / 60)
  const seconds = twoDigits(total % 60)
  return hours > 0 ? `${hours}:${twoDigits(minutes)}:${seconds}` : `${minutes}:${seconds}`
}

export function markerLabel(marker) {
  const parts = []
  if (marker.kind === 'trigger' && marker.trigger_value !== '' && marker.trigger_value !== undefined) {
    parts.push(`#${marker.trigger_value}`)
  }
  if (marker.message) parts.push(marker.message)
  return parts.join(' ') || marker.kind
}

export function buildChartData(data, { signalLabel, markerLabelText, color = '#dc2626', markerColor = '#2563eb' }) {
  const points = (data?.points || []).map(point => ({ x: point.s, y: point.v }))
  const values = points.map(point => point.y)
  const top = values.length ? Math.max(...values) : 0
  const markers = (data?.markers || []).map(marker => ({ x: marker.s, y: top, label: markerLabel(marker) }))
  return {
    datasets: [
      {
        type: 'line', label: signalLabel, data: points, borderColor: color, backgroundColor: color,
        showLine: true, borderWidth: 2, pointRadius: 0, tension: 0.2, parsing: false
      },
      {
        type: 'scatter', label: markerLabelText, data: markers, borderColor: markerColor,
        backgroundColor: markerColor, showLine: false, pointStyle: 'triangle', pointRadius: 6, rotation: 180, parsing: false
      }
    ]
  }
}
