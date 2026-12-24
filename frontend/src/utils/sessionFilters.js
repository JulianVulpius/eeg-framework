import { localDay } from './dates'

export const DEFAULT_SESSION_FILTERS = Object.freeze({
  dateFrom: '', dateTo: '', pageGroup: '', location: '', state: '', data: '', notes: ''
})

export const DATA_OPTIONS = [
  'with_recordings', 'without_recordings', 'xdf', 'trigger_issue', 'documents_open', 'channel_issue', 'with_notes',
  'forms_missing'
]

function dataMatches(status, data) {
  switch (data) {
    case 'with_recordings': return status.recordings > 0
    case 'without_recordings': return status.recordings === 0
    case 'xdf': return status.xdf > 0
    case 'trigger_issue': return ['partial', 'missing'].includes(status.trigger_check)
    case 'documents_open': return status.documents_open > 0
    case 'channel_issue': return status.channels_not_good > 0
    case 'with_notes': return Boolean(status.has_notes)
    case 'forms_missing': return (status.forms_missing || []).length > 0
    default: return true
  }
}

export function sessionMatches(session, status, filters) {
  const f = { ...DEFAULT_SESSION_FILTERS, ...(filters || {}) }
  const day = localDay(session.start_datetime || '')
  if (f.dateFrom && (!day || day < f.dateFrom)) return false
  if (f.dateTo && (!day || day > f.dateTo)) return false
  if (f.pageGroup && String(session.page_group) !== String(f.pageGroup)) return false
  if (f.location) {
    if (f.location === 'none' ? session.location != null : String(session.location) !== String(f.location)) return false
  }
  if (f.notes && !String(session.notes || '').toLowerCase().includes(f.notes.trim().toLowerCase())) return false
  if (f.state || f.data) {
    if (!status) return false
    if (f.state && status.state !== f.state) return false
    if (f.data && !dataMatches(status, f.data)) return false
  }
  return true
}

export function activeFilterCount(filters) {
  return Object.entries({ ...DEFAULT_SESSION_FILTERS, ...(filters || {}) })
    .filter(([, value]) => String(value || '').trim() !== '').length
}

export function exportQuery(filters, sessions, all = sessions) {
  const query = {}
  if (filters?.dateFrom) query.date_from = filters.dateFrom
  if (filters?.dateTo) query.date_to = filters.dateTo
  if (filters?.pageGroup) query.page_group = String(filters.pageGroup)
  const events = [...new Set((sessions || []).map(s => s.event))]
  if (events.length === 1 && events[0] != null) query.event = String(events[0])
  const subjects = [...new Set((sessions || []).map(s => s.subject))]
  if (subjects.length === 1 && subjects[0] != null) query.subject = String(subjects[0])
  const taken = (all || []).filter(s => sessionMatches(s, null, { dateFrom: query.date_from, dateTo: query.date_to, pageGroup: query.page_group })
    && (!query.event || String(s.event) === query.event) && (!query.subject || String(s.subject) === query.subject))
  if (taken.length !== (sessions || []).length) query.sessions = sessions.map(s => s.id).join(',')
  return query
}

export function stateBadge(status) {
  if (!status) return null
  const cls = { complete: 'badge-success', started: 'badge-warning', empty: 'badge-neutral' }[status.state] || 'badge-neutral'
  return { key: status.state, cls, pages: status.pages_total && status.state !== 'empty' ? `${status.pages_complete}/${status.pages_total}` : '' }
}
