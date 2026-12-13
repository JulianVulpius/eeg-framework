import { describe, it, expect } from 'vitest'
import { assignmentsWithSessions, sessionWarningLines } from '@/utils/assignments'

describe('assignment session warnings', () => {
  const rows = [
    { id: 1, subject: 10, group: 1, session_count: 2 },
    { id: 2, subject: 11, group: 1, session_count: 0 },
    { id: 3, subject: 12, group: null, session_count: 0 },
    { id: 4, subject: 13, group: 2 }
  ]

  it('keeps only rows of a group that already has sessions', () => {
    expect(assignmentsWithSessions(rows).map(r => r.id)).toEqual([1])
  })

  it('formats one line per affected row', () => {
    const lines = sessionWarningLines(rows, id => `S${id}`, id => `G${id}`)
    expect(lines).toEqual(['S10 · G1: 2'])
  })

  it('handles empty input', () => {
    expect(assignmentsWithSessions(undefined)).toEqual([])
  })
})
