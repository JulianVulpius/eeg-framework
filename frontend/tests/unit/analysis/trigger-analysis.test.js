import { describe, it, expect } from 'vitest'
import { formatFileTime, verdict, visibleRows, isAnalysable } from '@/utils/analysis/triggerAnalysis'

describe('trigger analysis helpers', () => {
  it('formats file times', () => {
    expect(formatFileTime(35.66)).toBe('0:35.660')
    expect(formatFileTime(3725.004)).toBe('1:02:05.004')
    expect(formatFileTime(null)).toBe('-')
  })

  it('judges the result', () => {
    expect(verdict(null)).toBe('empty')
    expect(verdict({ file_triggers: 0, log_triggers: 0 })).toBe('empty')
    expect(verdict({ file_triggers: 3, log_triggers: 3, aligned: false })).toBe('unaligned')
    expect(verdict({ file_triggers: 3, log_triggers: 3, aligned: true, missing: 0, extra: 0, not_sent: 1 })).toBe('ok')
    expect(verdict({ file_triggers: 3, log_triggers: 3, aligned: true, missing: 1, extra: 0 })).toBe('problems')
  })

  it('filters rows and file types', () => {
    const rows = [{ result: 'ok' }, { result: 'missing' }, { result: 'extra' }]
    expect(visibleRows(rows, true).map(r => r.result)).toEqual(['missing', 'extra'])
    expect(visibleRows(rows, false)).toHaveLength(3)
    expect(isAnalysable('P-001.CSV')).toBe(true)
    expect(isAnalysable('scan.pdf')).toBe(false)
  })
})
