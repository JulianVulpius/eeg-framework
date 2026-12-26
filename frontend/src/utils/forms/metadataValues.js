import { numberIn } from '@/utils/forms/numbers'
import { isGiven } from '@/utils/values'

const isEmpty = (value) => !isGiven(value) || Number.isNaN(value)
const wholeOr = (value, fallback) => (isGiven(value) && Number.isFinite(Number(value)) ? Math.round(Number(value)) : fallback)

export function scaleRange(question) {
  return { min: wholeOr(question?.min_value, 1), max: wholeOr(question?.max_value, 5) }
}

export function scalePoints(question) {
  const { min, max } = scaleRange(question)
  const points = []
  for (let p = min; p <= max && points.length < 21; p++) points.push(p)
  return points
}

export const SLIDER_FROM_POINTS = 12
export function isSliderScale(question) {
  if ((question?.expected_data_type || '') !== 'SCALE') return false
  const { min, max } = scaleRange(question)
  return max - min + 1 >= SLIDER_FROM_POINTS
}
export function sliderStart(question) {
  const { min, max } = scaleRange(question)
  return Math.round((min + max) / 2)
}

export function choicesOf(question) {
  return Array.isArray(question?.choices) ? question.choices.filter(isGiven) : []
}

function parseList(raw) {
  let list = raw
  if (typeof raw === 'string') {
    try { list = JSON.parse(raw) } catch { list = null }
  }
  return Array.isArray(list) ? list : null
}

export function parseMulti(raw, question) {
  const list = parseList(raw) || []
  const choices = choicesOf(question)
  return [...choices.filter(choice => list.includes(choice)), ...list.filter(entry => !choices.includes(entry))]
}

export function toggleMulti(value, option, question) {
  const current = Array.isArray(value) ? value : []
  const alone = Array.isArray(question?.exclusive_choices) ? question.exclusive_choices : []
  let next
  if (current.includes(option)) next = current.filter(entry => entry !== option)
  else if (alone.includes(option)) next = [option]
  else next = [...current.filter(entry => !alone.includes(entry)), option]
  return parseMulti(next, question)
}

export const isExclusiveChoice = (question, option) => Array.isArray(question?.exclusive_choices) && question.exclusive_choices.includes(option)

export function toDatetimeLocal(raw) {
  const match = String(raw || '').match(/^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})/)
  return match ? `${match[1]}T${match[2]}` : ''
}

function parseRanking(raw, question) {
  let list = raw
  if (typeof raw === 'string') {
    try { list = JSON.parse(raw) } catch { list = null }
  }
  const choices = choicesOf(question)
  if (!Array.isArray(list)) return [...choices]
  const kept = list.filter(entry => choices.includes(entry))
  return [...kept, ...choices.filter(choice => !kept.includes(choice))]
}

const numberOrEmpty = (number) => (Number.isNaN(number) ? '' : number)
const FORM_VALUES = {
  BOOLEAN: (raw) => [true, 'true', 'True'].includes(raw),
  RANKING: (raw, question) => (choicesOf(question).length ? parseRanking(raw, question) : ''),
  DATE: (raw) => String(raw).slice(0, 10),
  DATETIME: (raw) => toDatetimeLocal(raw),
  INTEGER: (raw) => numberOrEmpty(parseInt(raw, 10)),
  SCALE: (raw) => numberOrEmpty(parseInt(raw, 10)),
  FLOAT: (raw) => numberOrEmpty(parseFloat(raw))
}

export function toFormValue(question, raw) {
  const type = question?.expected_data_type
  if (type === 'MULTI_CHOICE') return parseMulti(raw, question)
  if (isEmpty(raw)) return ''
  return FORM_VALUES[type] ? FORM_VALUES[type](raw, question) : raw
}

export function toApiValue(question, value) {
  const type = question?.expected_data_type || 'STRING'
  if (type === 'RANKING' || type === 'MULTI_CHOICE') return Array.isArray(value) ? value : []
  if (isEmpty(value)) return ''
  if (type === 'BOOLEAN') return value ? 'true' : 'false'
  return value
}

const PATTERNS = { DATE: /^\d{4}-\d{2}-\d{2}$/, DATETIME: /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/ }

const outside = (question, number) => {
  if (!isEmpty(question.min_value) && number < question.min_value) return 'min'
  return !isEmpty(question.max_value) && number > question.max_value ? 'max' : ''
}
const limitText = (question, side, name, t) => t(`views.runner.${name}_${side}`, { [side]: question[`${side}_value`] })

const checkNumber = (question, value, t) => {
  const isWhole = question.expected_data_type === 'INTEGER'
  const number = numberIn(value, question.expected_data_type)
  if (Number.isNaN(number) || (isWhole && !Number.isInteger(number))) return t(isWhole ? 'errors.invalid_whole_number' : 'errors.invalid_number')
  const side = outside(question, number)
  return side ? limitText(question, side, 'limit', t) : ''
}
const checkDate = (question, value, t) => (PATTERNS[question.expected_data_type].test(String(value)) ? '' : t('views.runner.invalid_date'))

const CHECKS = {
  DATE: checkDate,
  DATETIME: checkDate,
  INTEGER: checkNumber,
  FLOAT: checkNumber,
  SCALE (question, value, t) {
    const { min, max } = scaleRange(question)
    const number = Number(value)
    return Number.isInteger(number) && number >= min && number <= max ? '' : t('views.runner.limit_between', { min, max })
  },
  CHOICE: (question, value, t) => (choicesOf(question).includes(value) ? '' : t('errors.required_field')),
  STRING (question, value, t) {
    const isTooLong = question?.max_length && String(value).length > question.max_length
    return isTooLong ? t('views.runner.limit_length', { max: question.max_length }) : ''
  }
}

export function validateValue(question, value, required, t) {
  const type = question?.expected_data_type || 'STRING'
  const missing = required ? t('errors.required_field') : ''
  if (type === 'MULTI_CHOICE') {
    const ticked = Array.isArray(value) ? value.length : 0
    const side = ticked ? outside(question, ticked) : ''
    if (!ticked) return missing
    return side ? limitText(question, side, 'limit_multi', t) : ''
  }
  if (isEmpty(value)) return missing
  return CHECKS[type]?.(question, value, t) ?? ''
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
  SCALE: (raw, { def: question }) => (question ? `${raw} / ${scaleRange(question).max}` : String(raw)),
  JSON: (raw, { t }) => shortJson(raw, t)
}

export function formatAnswer(type, raw, t, question = null, locale = 'de') {
  if (!isGiven(raw)) return '-'
  return FORMATS[type]?.(raw, { t, def: question, locale }) ?? String(raw)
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
  const key = (question) => {
    const { min, max } = scaleRange(question)
    return `${min}|${max}|${question.scale_min_label || ''}|${question.scale_max_label || ''}`
  }
  let run = []
  const flush = () => {
    if (run.length >= 2) {
      blocks.push({
        kind: 'matrix', defs: run, points: scalePoints(run[0]),
        minLabel: run[0].scale_min_label || '', maxLabel: run[0].scale_max_label || ''
      })
    } else {
      run.forEach(question => blocks.push({ kind: 'single', def: question }))
    }
    run = []
  }
  const likert = (question) => question.expected_data_type === 'SCALE' && !isSliderScale(question)
  for (const question of definitions || []) {
    if (matrix && likert(question) && (!run.length || key(run[0]) === key(question))) {
      run.push(question)
      continue
    }
    flush()
    if (matrix && likert(question)) run.push(question)
    else blocks.push({ kind: 'single', def: question })
  }
  flush()
  return blocks
}
