
const isEmpty = (v) => v === '' || v === null || v === undefined || (typeof v === 'number' && Number.isNaN(v))

export function scaleRange(def) {
  const min = Number.isFinite(Number(def?.min_value)) && def?.min_value !== null && def?.min_value !== '' ? Math.round(Number(def.min_value)) : 1
  const max = Number.isFinite(Number(def?.max_value)) && def?.max_value !== null && def?.max_value !== '' ? Math.round(Number(def.max_value)) : 5
  return { min, max }
}

export function scalePoints(def) {
  const { min, max } = scaleRange(def)
  const points = []
  for (let p = min; p <= max && points.length < 21; p++) points.push(p)
  return points
}

export const SLIDER_FROM_POINTS = 12
export const MAX_SCALE_POINTS = 101
export function isSliderScale(def) {
  if ((def?.expected_data_type || '') !== 'SCALE') return false
  const { min, max } = scaleRange(def)
  return max - min + 1 >= SLIDER_FROM_POINTS
}
export function sliderStart(def) {
  const { min, max } = scaleRange(def)
  return Math.round((min + max) / 2)
}

export function choicesOf(def) {
  return Array.isArray(def?.choices) ? def.choices.filter(c => c !== '' && c !== null && c !== undefined) : []
}

function parseList(raw) {
  let list = raw
  if (typeof raw === 'string') {
    try { list = JSON.parse(raw) } catch { list = null }
  }
  return Array.isArray(list) ? list : null
}

export function parseMulti(raw, def) {
  const list = parseList(raw) || []
  const choices = choicesOf(def)
  return [...choices.filter(c => list.includes(c)), ...list.filter(c => !choices.includes(c))]
}

export function toggleMulti(value, option, def) {
  const current = Array.isArray(value) ? value : []
  const alone = Array.isArray(def?.exclusive_choices) ? def.exclusive_choices : []
  let next
  if (current.includes(option)) next = current.filter(c => c !== option)
  else if (alone.includes(option)) next = [option]
  else next = [...current.filter(c => !alone.includes(c)), option]
  return parseMulti(next, def)
}

export const isExclusiveChoice = (def, option) => Array.isArray(def?.exclusive_choices) && def.exclusive_choices.includes(option)

export function toDatetimeLocal(raw) {
  const match = String(raw || '').match(/^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})/)
  return match ? `${match[1]}T${match[2]}` : ''
}

function parseRanking(raw, def) {
  let list = raw
  if (typeof raw === 'string') {
    try { list = JSON.parse(raw) } catch { list = null }
  }
  const choices = choicesOf(def)
  if (!Array.isArray(list)) return [...choices]
  const kept = list.filter(c => choices.includes(c))
  return [...kept, ...choices.filter(c => !kept.includes(c))]
}

export function toFormValue(def, raw) {
  const type = def?.expected_data_type || 'STRING'
  if (type === 'BOOLEAN') return isEmpty(raw) ? '' : raw === true || raw === 'true' || raw === 'True'
  if (type === 'RANKING') return isEmpty(raw) || !choicesOf(def).length ? '' : parseRanking(raw, def)
  if (type === 'MULTI_CHOICE') return parseMulti(raw, def)
  if (isEmpty(raw)) return ''
  if (type === 'DATE') return String(raw).slice(0, 10)
  if (type === 'DATETIME') return toDatetimeLocal(raw)
  if (type === 'INTEGER' || type === 'SCALE') {
    const n = parseInt(raw, 10)
    return Number.isNaN(n) ? '' : n
  }
  if (type === 'FLOAT') {
    const n = parseFloat(raw)
    return Number.isNaN(n) ? '' : n
  }
  return raw
}

export function emptyFormValue(def) {
  const type = def?.expected_data_type || 'STRING'
  return type === 'MULTI_CHOICE' ? [] : ''
}

export function toApiValue(def, value) {
  const type = def?.expected_data_type || 'STRING'
  if (type === 'RANKING' || type === 'MULTI_CHOICE') return Array.isArray(value) ? value : []
  if (isEmpty(value)) return ''
  if (type === 'BOOLEAN') return value ? 'true' : 'false'
  return value
}

const PATTERNS = { DATE: /^\d{4}-\d{2}-\d{2}$/, DATETIME: /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/ }

const outside = (def, number) => {
  if (!isEmpty(def.min_value) && number < def.min_value) return 'min'
  return !isEmpty(def.max_value) && number > def.max_value ? 'max' : ''
}
const limitText = (def, side, name, t) => t(`views.runner.${name}_${side}`, { [side]: def[`${side}_value`] })

const checkNumber = (def, value, t) => {
  const number = Number(value)
  if (Number.isNaN(number)) return t('errors.invalid_number')
  const side = outside(def, number)
  return side ? limitText(def, side, 'limit', t) : ''
}
const checkDate = (def, value, t) => (PATTERNS[def.expected_data_type].test(String(value)) ? '' : t('views.runner.invalid_date'))

const CHECKS = {
  DATE: checkDate,
  DATETIME: checkDate,
  INTEGER: checkNumber,
  FLOAT: checkNumber,
  SCALE (def, value, t) {
    const { min, max } = scaleRange(def)
    const number = Number(value)
    return Number.isInteger(number) && number >= min && number <= max ? '' : t('views.runner.limit_between', { min, max })
  },
  CHOICE: (def, value, t) => (choicesOf(def).includes(value) ? '' : t('errors.required_field')),
  STRING (def, value, t) {
    const isTooLong = def?.max_length && String(value).length > def.max_length
    return isTooLong ? t('views.runner.limit_length', { max: def.max_length }) : ''
  }
}

export function validateValue(def, value, required, t) {
  const type = def?.expected_data_type || 'STRING'
  const missing = required ? t('errors.required_field') : ''
  if (type === 'MULTI_CHOICE') {
    const ticked = Array.isArray(value) ? value.length : 0
    const side = ticked ? outside(def, ticked) : ''
    if (!ticked) return missing
    return side ? limitText(def, side, 'limit_multi', t) : ''
  }
  if (isEmpty(value)) return missing
  return CHECKS[type]?.(def, value, t) ?? ''
}

export function formatDateValue(raw, withTime, locale = 'de') {
  const match = String(raw || '').match(/^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/)
  if (!match) return String(raw || '')
  const [, y, m, d, hh, mm] = match
  const day = locale.startsWith('de') ? `${d}.${m}.${y}` : `${y}-${m}-${d}`
  return withTime && hh ? `${day}, ${hh}:${mm}` : day
}

const parsed = (raw, instead) => {
  if (typeof raw !== 'string') return raw
  try { return JSON.parse(raw) } catch { return instead }
}

const shortJson = (raw, t) => {
  if (String(raw).length <= JSON_INLINE_CHARS) return String(raw)
  const value = parsed(raw, undefined)
  if (value === undefined) return `${String(raw).slice(0, JSON_INLINE_CHARS)} …`
  if (Array.isArray(value)) return t('views.report.json_list', { n: value.length })
  return value && typeof value === 'object' ? t('views.report.json_object', { n: Object.keys(value).length }) : String(raw)
}

const FORMATS = {
  BOOLEAN: (raw, { t }) => t(['true', 'True', true].includes(raw) ? 'common.yes' : 'common.no'),
  MULTI_CHOICE (raw) {
    const list = parseList(raw)
    return list ? list.join(', ') || '-' : String(raw)
  },
  DATE: (raw, { locale }) => formatDateValue(raw, false, locale),
  DATETIME: (raw, { locale }) => formatDateValue(raw, true, locale),
  RANKING (raw) {
    const list = parsed(raw, null)
    return Array.isArray(list) ? list.map((choice, index) => `${index + 1}. ${choice}`).join(', ') : String(raw)
  },
  SCALE: (raw, { def }) => (def ? `${raw} / ${scaleRange(def).max}` : String(raw)),
  JSON: (raw, { t }) => shortJson(raw, t)
}

export function formatAnswer(type, raw, t, def = null, locale = 'de') {
  if (raw === null || raw === undefined || raw === '') return '-'
  return FORMATS[type]?.(raw, { t, def, locale }) ?? String(raw)
}

const JSON_INLINE_CHARS = 120

export function moveRanking(list, index, step) {
  const target = index + step
  if (target < 0 || target >= list.length) return list
  const copy = [...list]
  const [item] = copy.splice(index, 1)
  copy.splice(target, 0, item)
  return copy
}

export function groupScaleBlocks(definitions, matrix = true) {
  const blocks = []
  const key = (def) => {
    const { min, max } = scaleRange(def)
    return `${min}|${max}|${def.scale_min_label || ''}|${def.scale_max_label || ''}`
  }
  let run = []
  const flush = () => {
    if (run.length >= 2) {
      blocks.push({
        kind: 'matrix', defs: run, points: scalePoints(run[0]),
        minLabel: run[0].scale_min_label || '', maxLabel: run[0].scale_max_label || ''
      })
    } else {
      run.forEach(def => blocks.push({ kind: 'single', def }))
    }
    run = []
  }
  const likert = (def) => def.expected_data_type === 'SCALE' && !isSliderScale(def)
  for (const def of definitions || []) {
    if (matrix && likert(def) && (!run.length || key(run[0]) === key(def))) {
      run.push(def)
      continue
    }
    flush()
    if (matrix && likert(def)) run.push(def)
    else blocks.push({ kind: 'single', def })
  }
  flush()
  return blocks
}
