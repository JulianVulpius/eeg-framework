import { choicesOf, toApiValue } from '@/utils/metadataValues'

const NUMBERS = ['SCALE', 'INTEGER', 'FLOAT']
export const SOURCE_TYPES = ['CHOICE', 'MULTI_CHOICE', 'BOOLEAN', ...NUMBERS]

const limit = (value) => (value === null || value === undefined || value === '' || Number.isNaN(Number(value)) ? null : Number(value))
export const isNumeric = (def) => NUMBERS.includes(def?.expected_data_type)
export const optionsOf = (def) => (def?.expected_data_type === 'BOOLEAN' ? ['true', 'false'] : choicesOf(def).map(String))

export function isUsable (condition, source) {
  if (!condition || !source || !SOURCE_TYPES.includes(source.expected_data_type)) return false
  if (isNumeric(source)) return limit(condition.min) !== null || limit(condition.max) !== null
  const options = optionsOf(source)
  return (condition.values || []).some(value => options.includes(String(value)))
}

function isFulfilled (condition, source, value) {
  if (value === '' || value === null || value === undefined) return false
  if (isNumeric(source)) {
    const number = Number(String(value).replace(',', '.'))
    const [low, high] = [limit(condition.min), limit(condition.max)]
    return !Number.isNaN(number) && (low === null || number >= low) && (high === null || number <= high)
  }
  const wanted = condition.values.map(String)
  return (Array.isArray(value) ? value : [value]).some(entry => wanted.includes(String(entry)))
}

export function shownQuestions (definitions, values) {
  const byId = new Map((definitions || []).map(def => [def.id, def]))
  const isShown = (def, trail) => {
    const source = byId.get(def.condition?.question)
    if (!isUsable(def.condition, source) || trail.includes(source.id)) return true
    return isShown(source, [...trail, def.id]) && isFulfilled(def.condition, source, values?.[source.id])
  }
  return new Set((definitions || []).filter(def => isShown(def, [])).map(def => def.id))
}

export const shownOf = (definitions, values) => {
  const ids = shownQuestions(definitions, values)
  return (definitions || []).filter(def => ids.has(def.id))
}

export function answersOf (definitions, values) {
  const ids = shownQuestions(definitions, values)
  return (definitions || []).map(def => ({ definition: def.id, value: ids.has(def.id) ? toApiValue(def, values[def.id]) : '' }))
}

export const keptCondition = (question, definitions) => {
  const source = definitions.find(def => def.id === question.condition?.question)
  return isUsable(question.condition, source) ? question.condition : null
}

export const isBelow = (question, definitions) => {
  const [at, from] = [question.id, question.condition?.question].map(id => definitions.findIndex(def => def.id === id))
  return from > at
}

export function possibleSources (definitions, question) {
  const at = definitions.findIndex(def => def.id === question.id)
  return definitions.filter((def, index) => SOURCE_TYPES.includes(def.expected_data_type) && def.id !== question.id &&
    (at < 0 || index < at || def.id === question.condition?.question))
}

const rangeKind = (min, max) => {
  if (min === null) return 'to'
  if (max === null) return 'from'
  return min === max ? 'exact' : 'between'
}

export function conditionText (question, definitions, t) {
  const condition = question.condition
  if (!condition) return ''
  const source = definitions.find(def => def.id === condition.question)
  if (!isUsable(condition, source)) return t('conditions.void')
  if (isNumeric(source)) {
    const [min, max] = [limit(condition.min), limit(condition.max)]
    return t(`conditions.text_${rangeKind(min, max)}`, { name: source.name, min, max })
  }
  const answers = optionsOf(source).filter(option => condition.values.map(String).includes(option))
    .map(option => (source.expected_data_type === 'BOOLEAN' ? t(option === 'true' ? 'common.yes' : 'common.no') : option))
  return t('conditions.text_values', { name: source.name, answers: answers.join(', ') })
}
