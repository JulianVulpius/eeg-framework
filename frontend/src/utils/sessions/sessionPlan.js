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
  const placeOf = ({ event, subject }) => `${event}_${subject}`
  const busy = new Set(sessions.filter(session => isOpen(statuses?.[session.id]?.state)).map(placeOf))
  const isWanted = ({ event }) => (study ? event === study : !ended(eventOf.get(event), today))
  const isDue = (assignment) => (
    assignment.group != null && eventOf.has(assignment.event) && isWanted(assignment) && !busy.has(placeOf(assignment)))

  return assignments.filter(isDue).flatMap(({ event, subject, group }) => {
    const next = nextAppointment(groupOf.get(group), sessions, subject, event)
    if (!next) return []
    return [{
      key: `p-${event}-${subject}-${group}`, eventId: event, subjectId: subject, eventGroupId: group,
      pageGroupId: next.pageGroupId, phaseOrder: next.order
    }]
  })
}

export function nextInLine (rows, { subject_identifier: identifier, phase_order: order }) {
  const waiting = rows.filter(row => row.phaseOrder === order).sort((a, b) => byName(a.identifier, b.identifier))
  return waiting.find(row => byName(row.identifier, identifier) > 0) || waiting[0] || null
}

export const launchRequest = ({ eventId, subjectId, eventGroupId, pageGroupId, location = null }) => ({
  event: eventId, subject: subjectId, event_group: eventGroupId, page_group: pageGroupId, location
})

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
