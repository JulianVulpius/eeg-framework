import { sessionMatches } from './sessionFilters'

const byName = (a, b) => String(a).localeCompare(String(b), undefined, { numeric: true })

export const isOpen = (state) => state === 'started' || state === 'empty'

export function nextAppointment (group, sessions, subjectId, eventId) {
  const done = new Set(sessions.filter(session => session.subject === subjectId && session.event === eventId).map(session => session.page_group))
  const order = (group?.page_groups || []).findIndex(id => !done.has(id))
  return order < 0 ? null : { pageGroupId: group.page_groups[order], order: order + 1 }
}

export function plannedRows ({ assignments, groups, sessions, statuses, events, study, today }) {
  const groupOf = new Map(groups.map(group => [group.id, group]))
  const eventOf = new Map(events.map(entry => [entry.id, entry]))
  const busy = new Set(sessions.filter(session => isOpen(statuses?.[session.id]?.state)).map(session => `${session.event}_${session.subject}`))
  const rows = []
  for (const a of assignments) {
    if (a.group == null || (study ? a.event !== study : ended(eventOf.get(a.event), today))) continue
    if (!eventOf.has(a.event) || busy.has(`${a.event}_${a.subject}`)) continue
    const next = nextAppointment(groupOf.get(a.group), sessions, a.subject, a.event)
    if (next) rows.push({
      key: `p-${a.event}-${a.subject}-${a.group}`, eventId: a.event, subjectId: a.subject, eventGroupId: a.group,
      pageGroupId: next.pageGroupId, phaseOrder: next.order
    })
  }
  return rows
}

function ended (event, today) {
  return !event || Boolean(event.event_end && today && String(event.event_end).slice(0, 10) < today)
}

export function matchesText (row, text) {
  const words = String(text || '').trim().toLowerCase().split(/\s+/).filter(Boolean)
  const all = [
    row.subjectName, row.pageGroupName, row.eventGroupName, row.eventName, row.locationName, row.performedBy, row.notes
  ].join(' ').toLowerCase()
  return words.every(word => all.includes(word))
}

export function sections ({ sessions, planned, statuses, filters, text }) {
  const shown = sessions.filter(row => matchesText(row, text) && sessionMatches(row.raw, statuses?.[row.id], filters))
  const newest = (a, b) => String(b.raw.start_datetime || '').localeCompare(String(a.raw.start_datetime || ''))
  const stateOf = (row) => statuses?.[row.id]?.state
  return {
    open: shown.filter(row => isOpen(stateOf(row))).sort(newest),
    planned: planned.filter(row => matchesText(row, text)).sort((a, b) => byName(a.subjectName, b.subjectName)),
    complete: shown.filter(row => !isOpen(stateOf(row))).sort(newest)
  }
}
