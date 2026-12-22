import { describe, expect, it } from 'vitest'
import { canApply, importFormData, issueText, problemText, rowClass, visibleRows } from '@/utils/dataImport'
import { anyAreasForPath, areaForPath } from '@/utils/permissions'
import {
  DEFAULT_SESSION_FILTERS, activeFilterCount, exportQuery, localDate, sessionMatches, stateBadge
} from '@/utils/sessionFilters'
import {
  analysisParams, categoryRows, formatNumber, percent, phaseCounts, phaseLabel, rankRows, stateIcon
} from '@/utils/studyAnalysis'

const texts = {
  'data_import.issue.subject_unknown': 'Unbekannter Proband {subject}',
  'data_import.file.too_many_rows': 'Höchstens {max} Zeilen',
  'data_import.option.form_missing': 'Bitte ein Formular wählen.'
}
const te = (key) => key in texts
const t = (key, params = {}) => texts[key].replace(/\{(\w+)\}/g, (_, name) => params[name])

describe('Import: texts of problems', () => {
  it('translates known codes with their parameters and falls back to the English text', () => {
    expect(issueText({ code: 'subject_unknown', params: { subject: 'S9' }, text: "unknown subject 'S9'" }, t, te))
      .toBe('Unbekannter Proband S9')
    expect(issueText({ code: 'new_code', params: {}, text: 'something new' }, t, te)).toBe('something new')
    expect(issueText('plain text', t, te)).toBe('plain text')
    expect(issueText(null, t, te)).toBe('')
  })

  it('picks the namespace of a 400 answer by its error code', () => {
    expect(problemText({ error_code: 'IMPORT_FILE', code: 'too_many_rows', params: { max: 5000 } }, t, te))
      .toBe('Höchstens 5000 Zeilen')
    expect(problemText({ error_code: 'IMPORT_OPTIONS', code: 'form_missing', params: {} }, t, te))
      .toBe('Bitte ein Formular wählen.')
    expect(problemText({ error_code: 'IMPORT_FILE', code: 'unknown', detail: 'English detail' }, t, te))
      .toBe('English detail')
    expect(problemText({ detail: 'Not allowed' }, t, te)).toBe('Not allowed')
  })
})

describe('Import page rights', () => {
  it('opens with the right "Daten importieren"', () => {
    expect(anyAreasForPath('/sessions/import')).toBe(null)
    expect(areaForPath('/sessions/import')).toBe('import')
    expect(anyAreasForPath('/sessions/list')).toEqual({ areas: ['sessions', 'reports'], level: 'view' })
    expect(areaForPath('/sessions/analysis')).toBe('reports')
  })
})

describe('Import: request and result', () => {
  it('builds the form data without empty options', () => {
    const file = new Blob(['identifier\nS1\n'], { type: 'text/csv' })
    const data = importFormData(file, { mode: 'fill', event: 3, group: '', create_sessions: false, group_id: null }, true)
    expect(data.get('mode')).toBe('fill')
    expect(data.get('event')).toBe('3')
    expect(data.has('group')).toBe(false)
    expect(data.has('create_sessions')).toBe(false)
    expect(data.has('group_id')).toBe(false)
    expect(data.get('dry_run')).toBe('1')
    expect(data.get('file')).toBeTruthy()
    const apply = importFormData(file, { create_sessions: true }, false)
    expect(apply.get('create_sessions')).toBe('1')
    expect(apply.get('dry_run')).toBe('0')
  })

  it('offers "import" only after a check with something to save', () => {
    expect(canApply({ dry_run: true, summary: { ok: 2 } })).toBe(true)
    expect(canApply({ dry_run: true, summary: { ok: 0 } })).toBe(false)
    expect(canApply({ dry_run: false, summary: { ok: 2 } })).toBe(false)
    expect(canApply(null)).toBe(false)
  })

  it('filters rows with problems and maps the row classes', () => {
    const result = { rows: [{ line: 2, status: 'ok' }, { line: 3, status: 'error' }, { line: 4, status: 'unchanged' }] }
    expect(visibleRows(result).length).toBe(3)
    expect(visibleRows(result, true).map(r => r.line)).toEqual([3])
    expect(visibleRows(undefined, true)).toEqual([])
    expect(rowClass('error')).toBe('is-error')
    expect(rowClass('ok')).toBe('is-ok')
    expect(rowClass('other')).toBe('')
  })
})

describe('Session list filters', () => {
  const session = {
    id: 1, event: 7, subject: 11, page_group: 5, location: 2, notes: 'Elektrode Fz neu gesetzt',
    start_datetime: '2026-03-05T10:00:00'
  }
  const status = {
    state: 'started', pages_total: 4, pages_complete: 2, recordings: 1, xdf: 1, trigger_check: 'partial',
    documents_open: 0, channels_not_good: 2, has_notes: true
  }

  it('reads the local day of a timestamp', () => {
    expect(localDate('2026-03-05T10:00:00')).toBe('2026-03-05')
    expect(localDate('')).toBe('')
    expect(localDate('kein Datum')).toBe('')
  })

  it('filters by date range, phase, location and notes', () => {
    expect(sessionMatches(session, status, {})).toBe(true)
    expect(sessionMatches(session, status, { dateFrom: '2026-03-05', dateTo: '2026-03-05' })).toBe(true)
    expect(sessionMatches(session, status, { dateFrom: '2026-03-06' })).toBe(false)
    expect(sessionMatches(session, status, { dateTo: '2026-03-04' })).toBe(false)
    expect(sessionMatches(session, status, { pageGroup: '5' })).toBe(true)
    expect(sessionMatches(session, status, { pageGroup: 6 })).toBe(false)
    expect(sessionMatches(session, status, { location: '2' })).toBe(true)
    expect(sessionMatches(session, status, { location: 'none' })).toBe(false)
    expect(sessionMatches({ ...session, location: null }, status, { location: 'none' })).toBe(true)
    expect(sessionMatches(session, status, { notes: '  fz ' })).toBe(true)
    expect(sessionMatches(session, status, { notes: 'Cz' })).toBe(false)
  })

  it('filters by state and data, and hides sessions whose state is still loading', () => {
    expect(sessionMatches(session, status, { state: 'started' })).toBe(true)
    expect(sessionMatches(session, status, { state: 'complete' })).toBe(false)
    expect(sessionMatches(session, undefined, { state: 'started' })).toBe(false)
    expect(sessionMatches(session, undefined, { notes: 'fz' })).toBe(true)
    const cases = {
      with_recordings: true, without_recordings: false, xdf: true, trigger_issue: true,
      documents_open: false, channel_issue: true, with_notes: true
    }
    for (const [data, expected] of Object.entries(cases)) {
      expect(sessionMatches(session, status, { data })).toBe(expected)
    }
    expect(sessionMatches(session, { ...status, trigger_check: 'ok' }, { data: 'trigger_issue' })).toBe(false)
    expect(sessionMatches(session, { ...status, recordings: 0 }, { data: 'without_recordings' })).toBe(true)
  })

  it('counts active filters and passes what the export understands', () => {
    expect(activeFilterCount(DEFAULT_SESSION_FILTERS)).toBe(0)
    expect(activeFilterCount({ dateFrom: '2026-01-01', notes: '  ', state: 'complete' })).toBe(2)
    expect(exportQuery({ dateFrom: '2026-01-01', pageGroup: 5, state: 'complete' }, [session, { ...session, id: 2 }]))
      .toEqual({ date_from: '2026-01-01', page_group: '5', event: '7', subject: '11' })
    expect(exportQuery({}, [session, { ...session, id: 2, event: 8, subject: 12 }])).toEqual({})
  })

  it('shows a state badge with the pages', () => {
    expect(stateBadge(status)).toEqual({ key: 'started', cls: 'badge-warning', pages: '2/4' })
    expect(stateBadge({ state: 'complete', pages_total: 0, pages_complete: 0 }))
      .toEqual({ key: 'complete', cls: 'badge-success', pages: '' })
    expect(stateBadge(null)).toBe(null)
  })
})

describe('Study evaluation', () => {
  it('builds the query from the filters', () => {
    expect(analysisParams({ event: 3, group: '', pageGroup: 9, dateFrom: '2026-01-01', dateTo: '' }))
      .toEqual({ event: 3, page_group: 9, date_from: '2026-01-01' })
    expect(analysisParams(null)).toEqual({})
  })

  it('formats numbers and shares', () => {
    expect(formatNumber(3.14159)).toBe('3.14')
    expect(formatNumber(2, 1)).toBe('2.0')
    expect(formatNumber(null)).toBe('–')
    expect(formatNumber('abc')).toBe('–')
    expect(percent(1, 3)).toBe(33)
    expect(percent(2, 0)).toBe(0)
  })

  it('turns summaries into table rows', () => {
    expect(categoryRows({ n: 4, counts: { gut: 3, mittel: 1, schlecht: 0 } })).toEqual([
      { option: 'gut', count: 3, pct: 75 }, { option: 'mittel', count: 1, pct: 25 }, { option: 'schlecht', count: 0, pct: 0 }
    ])
    expect(rankRows({ n: 2, ranks: { Blau: 1.5, Rot: 2, Gruen: null } }).map(r => r.option)).toEqual(['Blau', 'Rot', 'Gruen'])
    expect(categoryRows(undefined)).toEqual([])
  })

  it('labels phases and progress cells', () => {
    expect(phaseLabel({ group: 'Placebo', phase_order: 1, phase: 'Intro' })).toBe('1. Intro (Placebo)')
    expect(phaseLabel({ phase: 'Intro' })).toBe('Intro')
    expect(stateIcon('complete')).toEqual({ name: 'check', tone: 'ok' })
    expect(stateIcon('missing')).toEqual({ name: 'minus', tone: 'muted' })
    expect(stateIcon('x').name).toBe('info')
    expect(phaseCounts({ complete: 3, missing: 2, started: 0 })).toEqual([
      { state: 'complete', count: 3 }, { state: 'missing', count: 2 }
    ])
  })
})
