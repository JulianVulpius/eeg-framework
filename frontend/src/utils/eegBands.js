export const BANDS = [
  { key: 'delta', low: 1, high: 4 },
  { key: 'theta', low: 4, high: 8 },
  { key: 'alpha', low: 8, high: 13 },
  { key: 'beta', low: 13, high: 30 },
  { key: 'gamma', low: 30, high: 45 }
]
export const BAND_WINDOWS = [1, 2, 4]
export const DEFAULT_BAND_WINDOW = 2
export const MIN_BAND_SRATE = 90

export function bandList (data) {
  const list = Array.isArray(data?.bands) ? data.bands.filter(band => band && band.key && Number(band.high) > Number(band.low)) : []
  return list.length ? list.map(band => ({ key: String(band.key), name: band.name || '', low: Number(band.low), high: Number(band.high) })) : BANDS
}

export function bandName (band, t) {
  if (!band) return ''
  return band.name || t(`lsl.bands.name_${band.key}`)
}

export function canComputeBands(stream, bands = BANDS) {
  const srate = Number(stream?.nominal_srate ?? stream?.srate ?? 0)
  if (bands === BANDS) return srate >= MIN_BAND_SRATE
  return bands.length > 0 && srate >= 2 * Math.min(...bands.map(band => band.high))
}

export function bandIndex(key, bands = BANDS) {
  return bands.findIndex(b => b.key === key)
}

export function bandRange(band, t) {
  return band ? `${t('common.range', { from: band.low, to: band.high })} Hz` : ''
}

export function bandValue(part, channel, bandKey, relative, bands = BANDS) {
  const list = (relative ? part?.relative : part?.absolute)?.[channel]
  if (!Array.isArray(list)) return null
  const value = list[bandIndex(bandKey, bands)]
  return value === undefined || value === null || !Number.isFinite(Number(value)) ? null : Number(value)
}

export function formatPower(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return '-'
  const number = Number(value)
  const size = Math.abs(number)
  if (size >= 100) return number.toFixed(0)
  if (size >= 10) return number.toFixed(1)
  if (size >= 1) return number.toFixed(2)
  if (size === 0) return '0'
  return number.toPrecision(3)
}

export function formatBand(value, relative) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return '-'
  return relative ? `${(Number(value) * 100).toFixed(1)} %` : formatPower(value)
}

export function measureParams(measure, relative, bands = BANDS) {
  if (!measure || measure === 'mean') return {}
  const band = String(measure).replace(/^band:/, '')
  return bandIndex(band, bands) >= 0 ? { measure: 'band', band, relative: relative ? 1 : 0 } : {}
}

export function formatMeasure(value, result, formatNumber) {
  if (result?.measure === 'band') return formatBand(value, result.relative)
  return formatNumber(value)
}

export function bandParams({ stream, channels, markers, window }) {
  const params = { stream }
  if (channels?.length) params.channels = channels.join(',')
  if (markers !== null && markers !== undefined && markers !== '') params.markers = markers
  params.window = BAND_WINDOWS.includes(Number(window)) ? Number(window) : DEFAULT_BAND_WINDOW
  return params
}
