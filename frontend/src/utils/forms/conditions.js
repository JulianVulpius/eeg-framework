import { choicesOf, toApiValue } from '@/utils/forms/metadataValues'
import { shownNumber } from '@/utils/numberText'
import { isGiven, numberOrNull } from '@/utils/values'

const NUMBERS = ['SCALE', 'INTEGER', 'FLOAT']
const SOURCE_TYPES = ['CHOICE', 'MULTI_CHOICE', 'BOOLEAN', ...NUMBERS]

export const isNumeric = (question) => NUMBERS.includes(question?.expected_data_type)
export const optionsOf = (question) => (question?.expected_data_type === 'BOOLEAN' ? ['true', 'false'] : choicesOf(question).map(String))

export const optionText = (option, question, t) =>
  (question.expected_data_type === 'BOOLEAN' ? t(option === 'true' ? 'common.yes' : 'common.no') : option)

export function isUsable (condition, source) {
  if (!condition || !source || !SOURCE_TYPES.includes(source.expected_data_type)) return false
  if (isNumeric(source)) return numberOrNull(condition.min) !== null || numberOrNull(condition.max) !== null
  const options = optionsOf(source)
  return (condition.values || []).some(value => options.includes(String(value)))
}

function isFulfilled (condition, source, value) {
  if (!isGiven(value)) return false
  if (isNumeric(source)) {
    const number = Number(String(value).replace(',', '.'))
    const [low, high] = [numberOrNull(condition.min), numberOrNull(condition.max)]
    return !Number.isNaN(number) && (low === null || number >= low) && (high === null || number <= high)
  }
  const wanted = condition.values.map(String)
  return (Array.isArray(value) ? value : [value]).some(entry => wanted.includes(String(entry)))
}

export function shownQuestions (definitions, values) {
  const byId = new Map((definitions || []).map(question => [question.id, question]))
  const isShown = (question, trail) => {
    const source = byId.get(question.condition?.question)
    if (!isUsable(question.condition, source) || trail.includes(source.id)) return true
    return isShown(source, [...trail, question.id]) && isFulfilled(question.condition, source, values?.[source.id])
  }
  return new Set((definitions || []).filter(question => isShown(question, [])).map(question => question.id))
}

export const shownOf = (definitions, values) => {
  const ids = shownQuestions(definitions, values)
  return (definitions || []).filter(question => ids.has(question.id))
}

export function answersOf (definitions, values) {
  const ids = shownQuestions(definitions, values)
  const valueOf = (question) => (ids.has(question.id) ? toApiValue(question, values[question.id]) : '')
  return (definitions || []).map(question => ({ definition: question.id, value: valueOf(question) }))
}

export const keptCondition = (question, definitions) => {
  const source = definitions.find(entry => entry.id === question.condition?.question)
  return isUsable(question.condition, source) ? question.condition : null
}

export const isBelow = (question, definitions) => {
  const [at, from] = [question.id, question.condition?.question].map(id => definitions.findIndex(entry => entry.id === id))
  return from > at
}

export function possibleSources (definitions, question) {
  const at = definitions.findIndex(entry => entry.id === question.id)
  return definitions.filter((entry, index) => SOURCE_TYPES.includes(entry.expected_data_type) && entry.id !== question.id &&
    (at < 0 || index < at || entry.id === question.condition?.question))
}

const rangeKind = (min, max) => {
  if (min === null) return 'to'
  if (max === null) return 'from'
  return min === max ? 'exact' : 'between'
}

export function conditionText (question, definitions, t) {
  const condition = question.condition
  if (!condition) return ''
  const source = definitions.find(entry => entry.id === condition.question)
  if (!isUsable(condition, source)) return t('conditions.void')
  if (isNumeric(source)) {
    const [min, max] = [numberOrNull(condition.min), numberOrNull(condition.max)]
    return t(`conditions.text_${rangeKind(min, max)}`, { name: source.name, min: shownNumber(min), max: shownNumber(max) })
  }
  const answers = optionsOf(source).filter(option => condition.values.map(String).includes(option)).map(option => optionText(option, source, t))
  return t('conditions.text_values', { name: source.name, answers: answers.join(', ') })
}
