import { formatDateValue } from '@/utils/forms/metadataValues'
import { GENDERS } from '@/utils/participants/subjects'
import { isGiven } from '@/utils/values'

export const IMPORT_KINDS = [
  { key: 'subjects', area: 'subjects' },
  { key: 'answers', area: 'sessions' },
  { key: 'session-forms', area: 'sessions' },
  { key: 'table-forms', areas: ['masterdata', 'studies', 'stimuli', 'triggers', 'subjects'] }
]

export const FORM_TABLES = {
  stimulus: 'stimuli', playlist: 'stimuli', triggergroup: 'triggers', event: 'studies', location: 'masterdata',
  manufacturer: 'masterdata', frequencyband: 'masterdata', eegchannel: 'masterdata', subjectprofile: 'subjects'
}

export function importAllowed(kind, canSomewhere) {
  const areas = kind.areas || [kind.area]
  return areas.some(area => canSomewhere(area, 'edit'))
}

export const fieldName = (field, t, te) => (te(`data_import.field.${field}`) ? t(`data_import.field.${field}`) : field)

export function issueText(issue, t, te) {
  if (!issue) return ''
  if (typeof issue === 'string') return issue
  const key = `data_import.issue.${issue.code}`
  const params = { ...issue.params }
  if (te && params.field) params.field = fieldName(params.field, t, te)
  return te && te(key) ? t(key, params) : (issue.text || issue.code || '')
}

export function valueText(value, t, field = '', locale = 'de') {
  if (field === 'gender' && GENDERS[value]) return t(GENDERS[value])
  if (value === 'true' || value === 'false') return t(value === 'true' ? 'common.yes' : 'common.no')
  if (/^\d{4}-\d\d-\d\d(T\d\d:\d\d(:\d\d)?)?$/.test(value)) return formatDateValue(value, true, locale)
  if (!String(value).startsWith('[')) return String(value)
  try { return JSON.parse(value).join(', ') } catch { return String(value) }
}

export function problemText(data, t, te) {
  if (!data) return ''
  const group = data.error_code === 'IMPORT_OPTIONS' ? 'option' : 'file'
  const key = `data_import.${group}.${data.code}`
  return data.code && te && te(key) ? t(key, data.params || {}) : (data.detail || '')
}

export function rowClass(status) {
  return { ok: 'is-ok', unchanged: 'is-unchanged', error: 'is-error' }[status] || ''
}

export function importFormData(file, options = {}, dryRun = true) {
  const data = new FormData()
  data.append('file', file)
  for (const [key, value] of Object.entries(options)) {
    if (!isGiven(value) || value === false) continue
    data.append(key, value === true ? '1' : String(value))
  }
  data.append('dry_run', dryRun ? '1' : '0')
  return data
}

export function canApply(result) {
  return Boolean(result?.dry_run && result.summary?.ok > 0)
}

export function visibleRows(result, onlyProblems = false, onlyReplaced = false) {
  const rows = result?.rows || []
  if (!onlyProblems && !onlyReplaced) return rows
  const isProblem = (row) => row.status === 'error'
  const isReplaced = (row) => row.status === 'ok' && row.replaced > 0
  return rows.filter(row => (onlyProblems && isProblem(row)) || (onlyReplaced && isReplaced(row)))
}

const KEY = 'eeg-import-columns'
const KEPT = 30
const readKept = () => {
  try { return JSON.parse(localStorage.getItem(KEY)) || {} } catch { return {} }
}
const placeOf = (kind, event, info) => [kind, event || '', ...info.columns.map(column => column.name).sort()].join('\u0001')

export function keepMapping(kind, event, info, mapping, phase) {
  const all = readKept()
  const place = placeOf(kind, event, info)
  delete all[place]
  const entries = [...Object.entries(all), [place, { mapping, phase }]].slice(-KEPT)
  try { localStorage.setItem(KEY, JSON.stringify(Object.fromEntries(entries))) } catch {}
}

export function keptMapping(kind, event, info) {
  const found = readKept()[placeOf(kind, event, info)]
  if (!found) return null
  const offered = new Set([...info.fields, ...info.questions.map(question => question.value), ''])
  const mapping = Object.fromEntries(Object.entries(found.mapping || {}).filter(([, target]) => offered.has(target)))
  const phase = info.phases.some(entry => String(entry.id) === found.phase) ? found.phase : ''
  return Object.values(mapping).some(Boolean) || phase ? { mapping, phase } : null
}

export const draftOf = (info) => Object.fromEntries(info.columns.map(column => [column.name, column.target || '']))
export const sameMapping = (one, other) => Object.keys({ ...one, ...other })
  .every(name => (one?.[name] || '') === (other?.[name] || ''))
