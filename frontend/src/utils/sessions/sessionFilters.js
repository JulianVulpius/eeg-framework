import { localDay } from '@/utils/dates'
import { isSame } from '@/utils/values'

export const DEFAULT_SESSION_FILTERS = Object.freeze({
  dateFrom: '', dateTo: '', pageGroup: '', location: '', state: '', data: '', notes: ''
})

export const DATA_OPTIONS = [
  'with_recordings', 'without_recordings', 'xdf', 'trigger_issue', 'documents_open', 'channel_issue', 'with_notes',
  'forms_missing'
]

const DATA_CHECKS = {
  with_recordings: (status) => status.recordings > 0,
  without_recordings: (status) => status.recordings === 0,
  xdf: (status) => status.xdf > 0,
  trigger_issue: (status) => ['partial', 'missing'].includes(status.trigger_check),
  documents_open: (status) => status.documents_open > 0,
  channel_issue: (status) => status.channels_not_good > 0,
  with_notes: (status) => Boolean(status.has_notes),
  forms_missing: (status) => (status.forms_missing || []).length > 0
}

const FILTER_CHECKS = {
  dateFrom: (from, { day }) => Boolean(day) && day >= from,
  dateTo: (to, { day }) => Boolean(day) && day <= to,
  pageGroup: (id, { session }) => isSame(session.page_group, id),
  location: (id, { session }) => (id === 'none' ? (session.location ?? null) === null : isSame(session.location, id)),
  notes: (text, { session }) => String(session.notes || '').toLowerCase().includes(text.trim().toLowerCase()),
  state: (state, { status }) => status?.state === state,
  data: (name, { status }) => Boolean(status) && (DATA_CHECKS[name]?.(status) ?? true)
}

export function sessionMatches(session, status, filters) {
  const facts = { session, status, day: localDay(session.start_datetime || '') }
  return Object.entries(FILTER_CHECKS).every(([name, fits]) => !filters?.[name] || fits(filters[name], facts))
}

export function activeFilterCount(filters) {
  return Object.entries({ ...DEFAULT_SESSION_FILTERS, ...(filters || {}) })
    .filter(([, value]) => String(value || '').trim() !== '').length
}

function commonValue(sessions, field) {
  const values = new Set((sessions || []).map(session => session[field] ?? null))
  const [value] = values
  return values.size === 1 && value !== null ? String(value) : null
}

export function exportQuery(filters, sessions, all = sessions) {
  const query = {}
  if (filters?.dateFrom) query.date_from = filters.dateFrom
  if (filters?.dateTo) query.date_to = filters.dateTo
  if (filters?.pageGroup) query.page_group = String(filters.pageGroup)
  const event = commonValue(sessions, 'event')
  const subject = commonValue(sessions, 'subject')
  if (event) query.event = event
  if (subject) query.subject = subject
  const asked = { dateFrom: query.date_from, dateTo: query.date_to, pageGroup: query.page_group }
  const taken = (all || []).filter(entry => sessionMatches(entry, null, asked) &&
    (!query.event || String(entry.event) === query.event) && (!query.subject || String(entry.subject) === query.subject))
  if (taken.length !== (sessions || []).length) query.sessions = sessions.map(session => session.id).join(',')
  return query
}

export function stateBadge(status) {
  if (!status) return null
  const cls = { complete: 'badge-success', started: 'badge-warning', empty: 'badge-neutral' }[status.state] || 'badge-neutral'
  return { key: status.state, cls, pages: status.pages_total && status.state !== 'empty' ? `${status.pages_complete}/${status.pages_total}` : '' }
}
