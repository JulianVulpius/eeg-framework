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
  return { id, group: answered.group, definitions, values: valuesOf(definitions, answered.values || []) }
}

export const saveAnsweredForm = ({ id, group, definitions, values }) =>
  api.patch(`metadata-instances/${id}/`, { group, values: answersOf(definitions, values) })

export const formsForTable = (contentType) => api
  .get('metadata/groups/available-for-table/', { params: { content_type: contentType } }).then(dataOf, reportedAs([]))

export const formsOfRecord = (contentType, record) => api
  .get('metadata-instances/', { params: { content_type: contentType, object_id: record } }).then(dataOf, reportedAs([]))

export const addForm = (contentType, record, group, values) => api
  .post('metadata-instances/save-manual-instance/', { content_type: contentType, object_id: record, group, values })
  .then(() => true, reportedAs(false))

export const changeForm = (id, values) => api
  .put(`metadata-instances/${id}/update-manual-instance/`, { values }).then(() => true, reportedAs(false))

export const removeForm = (id) => api.delete(`metadata-instances/${id}/`).then(() => true, reportedAs(false))

export const recordsWithForms = (contentType, records) => (records.length
  ? api.post('metadata-instances/bulk-check/', { content_type: contentType, object_ids: records }, { hideToast: true }).then(dataOf, () => ({}))
  : Promise.resolve({}))

export const recordsWithAnswers = (contentType, matchType, rules) => api
  .post('metadata-instances/search/', { content_type: contentType, match_type: matchType, rules }, { hideToast: true })
  .then(dataOf, reportedAs([]))
