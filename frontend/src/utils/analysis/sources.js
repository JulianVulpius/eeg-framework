import { ALL_BANDS, BANDS, MAX_EXCLUDE_BUFFER, SIGNIFICANT } from './blocks'
import { toNumber } from './numbers'
import { knownColumn } from './table'
import { fixedNumber, shownNumber } from '@/utils/numberText'
import { isGiven } from '@/utils/values'

const BIOSIGNAL_COLUMNS = {
  subject: 'text', group: 'text', phase_order: 'number', phase: 'text', label: 'text', condition: 'text', value: 'number',
  segment: 'number', start_s: 'number', end_s: 'number', session_id: 'number', file: 'text'
}
const P_DIGITS = [3, 4, 5, 6]
const BAND_KEY = /^[a-z0-9_]{1,40}$/

export function answersTable (data) {
  const columns = (data?.columns || []).map(({ key, label, type, base, form }) => (base ? knownColumn(key, type) : { key, label, type, form }))
  return { columns, rows: data?.rows || [] }
}

export function biosignalTable (data) {
  const bandKeys = Array.isArray(data?.band_columns) ? data.band_columns.map(String) : []
  const columns = Object.entries(BIOSIGNAL_COLUMNS).flatMap(([key, type]) => (
    key === 'value' && bandKeys.length ? bandKeys.map(bandKey => bandColumn(bandKey, data)) : [knownColumn(key, type)]))
  const rows = (data?.rows || []).map(row => Object.fromEntries(
    columns.map(({ key, type }) => [key, type === 'number' ? toNumber(row[key]) : row[key] ?? ''])))
  return { columns, rows }
}

function bandColumn (key, data) {
  const name = key.replace(/^band_/, '')
  if (!data.custom_bands && BANDS.includes(name)) return { key, label: name, labelKey: `builder.bands.${name}`, type: 'number' }
  const band = (data.bands || []).find(entry => `band_${entry.key}` === key)
  return { key, label: band ? `${band.name || band.key} (${shownNumber(band.low)}-${shownNumber(band.high)} Hz)` : name, type: 'number' }
}

export const tableFrom = (step, data) => (step.kind === 'answers' ? answersTable(data) : biosignalTable(data))

export const sourceUrl = (step) => (step.kind === 'answers' ? 'analysis/table/' : 'analysis/biosignals/')

export function sourceParams (step) {
  const params = { event: step.event }
  if (step.group) params.group = step.group
  if (step.page_group) params.page_group = step.page_group
  if (step.kind !== 'heartrate' && step.kind !== 'eeg') return params
  params.stream_type = streamType(step)
  params.channel = Math.max(0, Number(step.channel) || 0)
  if (step.kind === 'eeg') Object.assign(params, bandParams(step))
  if (step.condition_question) params.condition_question = step.condition_question
  const exclude = String(step.exclude ?? '').trim().slice(0, 60)
  if (exclude) {
    params.exclude = exclude
    params.exclude_buffer = excludeBuffer(step)
  }
  return params
}

function streamType (step) {
  if (step.kind === 'heartrate') return step.stream_type || 'HeartRate'
  return step.stream_type && step.stream_type !== 'HeartRate' ? step.stream_type : 'EEG'
}

export const excludeBuffer = (step) => Math.min(MAX_EXCLUDE_BUFFER, Math.max(0, toNumber(step.exclude_buffer) ?? 1))

function bandParams (step) {
  const relative = step.relative === false ? 0 : 1
  if (step.band === ALL_BANDS) return { measure: 'bands', relative }
  return { measure: 'band', band: BAND_KEY.test(String(step.band || '')) ? step.band : 'alpha', relative }
}

function shownP (p) {
  if (p < 0.001) return `< ${shownNumber(0.001)}`
  return fixedNumber(p, P_DIGITS.find(digits => Number(p.toFixed(digits)) !== SIGNIFICANT) ?? P_DIGITS[0])
}

export function formatCell (value, type, column = null) {
  if (!isGiven(value)) return '-'
  if (type !== 'number' || typeof value !== 'number') return String(value)
  if (column?.format === 'p') return shownP(value)
  if (Number.isInteger(value)) return String(value)
  return fixedNumber(value, column?.digits ?? (Math.abs(value) >= 100 ? 1 : 2))
}
