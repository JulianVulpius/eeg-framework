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

export function issueText(issue, t, te) {
  if (!issue) return ''
  if (typeof issue === 'string') return issue
  const key = `data_import.issue.${issue.code}`
  return te && te(key) ? t(key, issue.params || {}) : (issue.text || issue.code || '')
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
    if (value === null || value === undefined || value === '' || value === false) continue
    data.append(key, value === true ? '1' : String(value))
  }
  data.append('dry_run', dryRun ? '1' : '0')
  return data
}

export function canApply(result) {
  return Boolean(result && result.dry_run && result.summary && result.summary.ok > 0)
}

export function visibleRows(result, onlyProblems = false) {
  const rows = result?.rows || []
  return onlyProblems ? rows.filter(r => r.status === 'error') : rows
}
