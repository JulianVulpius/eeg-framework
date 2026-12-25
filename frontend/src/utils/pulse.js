const PULSE_SPAN_S = 120
const PULSE_GAP_S = 10

const NICE = [1, 2, 5]
const SPANS_S = [30, 60, PULSE_SPAN_S]

export function pulseSpan (points, now) {
  if (!points?.length) return SPANS_S[0]
  const age = (now - points[0].t) / 1000
  return SPANS_S.find(span => age <= span) || PULSE_SPAN_S
}

export function addPoint (points, point, spanS = PULSE_SPAN_S) {
  points.push(point)
  const cutoff = point.t - (spanS + PULSE_GAP_S) * 1000
  while (points.length && points[0].t < cutoff) points.shift()
  return points
}

export const recentPoints = (points, now, spanS = PULSE_SPAN_S) => (points || []).filter(point => point.t >= now - spanS * 1000)

export function pulseStats (points) {
  if (!points?.length) return null
  const values = points.map(point => point.v)
  return { mean: values.reduce((sum, value) => sum + value, 0) / values.length, low: Math.min(...values), high: Math.max(...values) }
}

export function niceStep (raw) {
  if (!(raw > 0) || !Number.isFinite(raw)) return 1
  const power = 10 ** Math.floor(Math.log10(raw))
  const factor = NICE.find(nice => nice * power >= raw * 0.999)
  return factor ? factor * power : 10 * power
}

export function valueAxis (points, minSpan = 0) {
  const stats = pulseStats(points)
  if (!stats) return { low: 0, high: minSpan || 1, ticks: [] }
  const middle = (stats.low + stats.high) / 2
  const span = Math.max((stats.high - stats.low) * 1.15, minSpan || Math.max(Math.abs(middle) * 0.1, 1e-6))
  const step = niceStep(span / 4)
  const low = Math.floor((middle - span / 2) / step + 1e-9) * step
  const high = Math.ceil((middle + span / 2) / step - 1e-9) * step
  const ticks = []
  for (let k = 0; low + k * step <= high + step / 2; k++) ticks.push(Number((low + k * step).toPrecision(10)))
  return { low, high, ticks }
}

export function pulsePaths (points, { now, low, high, spanS = PULSE_SPAN_S, width = 640, height = 400 }) {
  const range = high - low || 1
  const x = (point) => (width - ((now - point.t) / (spanS * 1000)) * width).toFixed(1)
  const y = (point) => (height - ((point.v - low) / range) * height).toFixed(1)
  const parts = []
  let part = []
  for (const point of points || []) {
    if (part.length && point.t - part[part.length - 1].t > PULSE_GAP_S * 1000) { parts.push(part); part = [] }
    part.push(point)
  }
  if (part.length) parts.push(part)
  const line = (list) => list.map((point, index) => `${index ? 'L' : 'M'}${x(point)} ${y(point)}`).join('')
  return {
    line: parts.map(line).join(''),
    area: parts.filter(list => list.length > 1).map(list => `${line(list)}L${x(list[list.length - 1])} ${height}L${x(list[0])} ${height}Z`).join('')
  }
}

export function sparkline (buffer, channel = 0, { width = 640, height = 60, columns = 160 } = {}) {
  if (!buffer?.size) return ''
  const rows = []
  const step = Math.max(1, Math.floor(buffer.size / columns))
  for (let i = 0; i < buffer.size; i += step) {
    const low = buffer.min[i]?.[channel]
    const high = buffer.max[i]?.[channel]
    if (low == null || high == null) continue
    rows.push([buffer.t[i], (low + high) / 2])
  }
  if (rows.length < 2) return ''
  const values = rows.map(row => row[1])
  const low = Math.min(...values)
  const range = Math.max(...values) - low || 1
  const start = rows[0][0]
  const span = rows[rows.length - 1][0] - start || 1
  const x = (time) => (((time - start) / span) * width).toFixed(1)
  const y = (value) => (height - 4 - ((value - low) / range) * (height - 8)).toFixed(1)
  return rows.map(([time, value], index) => `${index ? 'L' : 'M'}${x(time)} ${y(value)}`).join('')
}

export function pulseLine (history, { now, isPulse, maxSpanS = Infinity }) {
  const spanS = Math.min(maxSpanS, pulseSpan(history, now))
  const points = recentPoints(history, now, spanS)
  const { low, high } = valueAxis(points, isPulse ? 30 : 0)
  return pulsePaths(points, { now, low, high, spanS, height: 60 }).line
}
