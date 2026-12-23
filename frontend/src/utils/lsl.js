export const LIVE_WINDOW_S = 10

export function formatBytes(bytes) {
  if (bytes === null || bytes === undefined || bytes === '') return '-'
  const n = Number(bytes)
  if (!Number.isFinite(n) || n < 0) return '-'
  if (n < 1024) return `${n} B`
  const units = ['KB', 'MB', 'GB', 'TB']
  let value = n / 1024
  let i = 0
  while (value >= 1024 && i < units.length - 1) { value /= 1024; i++ }
  return `${value >= 100 ? Math.round(value) : value.toFixed(1)} ${units[i]}`
}

export function streamLabel(stream, irregularText = 'irregular') {
  if (!stream) return ''
  const rate = Number(stream.nominal_srate) > 0 ? `${Number(stream.nominal_srate)} Hz` : irregularText
  return [stream.name, stream.type, `${stream.channel_count} ch`, rate].filter(Boolean).join(' · ')
}

export function parsePeers(text) {
  const items = String(text || '').split(/[\s,;]+/).map(s => s.trim()).filter(Boolean)
  return [...new Set(items)]
}

export const isWatched = (stream, sources) => (sources || []).some(source => source.running && (
  source.kind === `lsl:${stream.uid}` ||
  (!!stream.source_id && source.status?.stream?.source_id === stream.source_id && source.status.stream.name === stream.name)))

export function triggerCheckState(check) {
  if (!check || !check.marker_stream) return 'none'
  if (!check.triggers_in_file_window) return check.markers ? 'markers_only' : 'none'
  return check.matched === check.triggers_in_file_window ? 'ok' : 'warn'
}

export function createLiveBuffer(windowS = LIVE_WINDOW_S) {
  let t = []
  let min = []
  let max = []
  return {
    push(chunk) {
      if (!chunk || !Array.isArray(chunk.t) || !chunk.t.length) return
      if (t.length && chunk.t[0] < t[t.length - 1] - 1) { t = []; min = []; max = [] }
      t = t.concat(chunk.t)
      min = min.concat(chunk.min)
      max = max.concat(chunk.max)
      const cutoff = t[t.length - 1] - windowS
      let drop = 0
      while (drop < t.length && t[drop] < cutoff) drop++
      if (drop) { t = t.slice(drop); min = min.slice(drop); max = max.slice(drop) }
    },
    clear() { t = []; min = []; max = [] },
    get t() { return t },
    get min() { return min },
    get max() { return max },
    get size() { return t.length },
    get latest() { return t.length ? t[t.length - 1] : null },
    last(channel) {
      for (let i = max.length - 1; i >= 0; i--) {
        const v = max[i]?.[channel]
        if (v !== null && v !== undefined) return v
      }
      return null
    }
  }
}

export function channelRange(buffer, channel) {
  let low = Infinity
  let high = -Infinity
  for (let i = 0; i < buffer.size; i++) {
    const a = buffer.min[i]?.[channel]
    const b = buffer.max[i]?.[channel]
    if (a !== null && a !== undefined && a < low) low = a
    if (b !== null && b !== undefined && b > high) high = b
  }
  if (!Number.isFinite(low) || !Number.isFinite(high)) return [0, 1]
  if (high - low < 1e-9) return [low - 1, high + 1]
  const pad = (high - low) * 0.1
  return [low - pad, high + pad]
}

export function loadFlag(key, fallback = false) {
  try {
    const raw = localStorage.getItem(key)
    return raw === null ? fallback : raw === '1'
  } catch { return fallback }
}

export function saveFlag(key, value) {
  try { localStorage.setItem(key, value ? '1' : '0') } catch {}
}

export function qualityCounts(quality) {
  const counts = { good: 0, check: 0, bad: 0 }
  for (const channel of quality?.channels || []) {
    if (channel.status in counts) counts[channel.status]++
  }
  return counts
}

export function batteryLevel(percent) {
  const value = Number(percent)
  if (percent === null || percent === undefined || !Number.isFinite(value)) return null
  return value >= 30 ? 'ok' : (value >= 15 ? 'low' : 'critical')
}

export function qualityDetail(channel, lineHz = 50) {
  if (!channel || channel.rms === null || channel.rms === undefined) return ''
  const share = Math.round((Number(channel.line) || 0) * 100)
  return `RMS ${Number(channel.rms).toFixed(1)} µV · ${lineHz} Hz ${share} %`
}

export function deviceLabel(device) {
  if (!device) return ''
  const parts = [device.name || '?', device.uid]
  if (device.rssi !== null && device.rssi !== undefined) parts.push(`${device.rssi} dBm`)
  return parts.filter(Boolean).join(' · ')
}
