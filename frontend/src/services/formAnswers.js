import api, { reportApiError } from '@/services/api'
import { answersOf } from '@/utils/forms/conditions'
import { toFormValue } from '@/utils/forms/metadataValues'

const reportedAs = (fallback) => (error) => {
  reportApiError(error)
  return fallback
}
const dataOf = (response) => response.data

export const valuesOf = (definitions, answers = []) => Object.fromEntries(definitions.map(definition =>
  [definition.id, toFormValue(definition, answers.find(answer => answer.definition === definition.id)?.value)]))

export async function loadAnsweredForm (id) {
  const { data: answered } = await api.get(`metadata-instances/${id}/`)
  const { data: form } = await api.get(`metadata/groups/${answered.group}/`)
  const definitions = form.full_definitions || []
  const stored = () => valuesOf(definitions, answered.values || [])
  return { id, definitions, stored: stored(), values: stored() }
}

export const changedAnswers = (definitions, before, now) => {
  const stored = answersOf(definitions, before)
  return answersOf(definitions, now).filter(({ value }, index) => JSON.stringify(value) !== JSON.stringify(stored[index].value))
}

const putAnswers = (id, values) => api.put(`metadata-instances/${id}/update-manual-instance/`, { values })

export const saveAnsweredForm = ({ id, definitions, stored, values }) => putAnswers(id, changedAnswers(definitions, stored, values))

export const formsForTable = (contentType) => api
  .get('metadata/groups/available-for-table/', { params: { content_type: contentType } }).then(dataOf, reportedAs([]))

export const formsOfRecord = (contentType, record) => api
  .get('metadata-instances/', { params: { content_type: contentType, object_id: record } }).then(dataOf, reportedAs([]))

export const addForm = (contentType, record, group, values) => api
  .post('metadata-instances/save-manual-instance/', { content_type: contentType, object_id: record, group, values })
  .then(() => true, reportedAs(false))

export const changeForm = (id, values) => putAnswers(id, values).then(() => true, reportedAs(false))

export const removeForm = (id) => api.delete(`metadata-instances/${id}/`).then(() => true, reportedAs(false))

export const recordsWithForms = (contentType, records) => (records.length
  ? api.post('metadata-instances/bulk-check/', { content_type: contentType, object_ids: records }, { hideToast: true }).then(dataOf, () => ({}))
  : Promise.resolve({}))

export const recordsWithAnswers = (contentType, matchType, rules) => api
  .post('metadata-instances/search/', { content_type: contentType, match_type: matchType, rules }, { hideToast: true })
  .then(dataOf, reportedAs([]))
