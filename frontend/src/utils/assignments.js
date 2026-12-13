export function assignmentsWithSessions(removedAssignments) {
  return (removedAssignments || []).filter(a => a && a.group != null && (a.session_count || 0) > 0)
}

export function sessionWarningLines(rows, labelSubject, labelGroup) {
  return assignmentsWithSessions(rows).map(a => `${labelSubject(a.subject)} · ${labelGroup(a.group)}: ${a.session_count}`)
}
