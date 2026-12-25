export function assignmentsWithSessions(removedAssignments) {
  return (removedAssignments || []).filter(assignment => assignment?.group != null && assignment.session_count > 0)
}

export function sessionWarningLines(rows, labelSubject, labelGroup) {
  return assignmentsWithSessions(rows)
    .map(({ subject, group, session_count: count }) => `${labelSubject(subject)} · ${labelGroup(group)}: ${count}`)
}
