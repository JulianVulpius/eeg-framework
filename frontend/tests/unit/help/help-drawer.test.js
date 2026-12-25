import { describe, expect, it } from 'vitest'
import { closeHelp, openHelp, toggleHelp, useHelpDrawer } from '@/composables/help/useHelpDrawer'
import { helpAnchorFor, helpTopics } from '@/config/helpTopics'
import { FORM_TABLES, IMPORT_KINDS, importAllowed } from '@/utils/files/dataImport'
import { DATA_OPTIONS, sessionMatches } from '@/utils/sessions/sessionFilters'
import { START_HELP, STEP_HELP } from '@/utils/studies/roadmap'
import { RANGES, validateSettings } from '@/utils/system/systemSettings'

describe('help for the page that is open', () => {
  it('finds the chapter of a page by the longest matching start', () => {
    expect(helpAnchorFor('/')).toBe('einstieg-der-weg-zur-ersten-studie')
    expect(helpAnchorFor('/account')).toBe('1-erste-schritte')
    expect(helpAnchorFor('/events')).toBe('3-eine-studie-aufbauen-studienleitung')
    expect(helpAnchorFor('/events/12')).toBe('3-eine-studie-aufbauen-studienleitung')
    expect(helpAnchorFor('/masterdata/subjects')).toBe('3-eine-studie-aufbauen-studienleitung')
    expect(helpAnchorFor('/metadata/groups')).toBe('4-formulare-und-zusatzangaben')
    expect(helpAnchorFor('/sessions/runner')).toBe('5-eine-sitzung-durchfuhren-versuchsleitung')
    expect(helpAnchorFor('/sessions/reports/single')).toBe('6-nach-der-sitzung-verlauf-berichte-export-import')
    expect(helpAnchorFor('/sessions/analysis')).toBe('7-auswertung')
    expect(helpAnchorFor('/admin/settings')).toBe('8-administration')
    expect(helpAnchorFor('/my-data/fill')).toBe('11-meine-daten-probanden')
    expect(helpAnchorFor('/gibt-es-nicht')).toBe('einstieg-der-weg-zur-ersten-studie')
    expect(helpAnchorFor('/eventsXY')).toBe('einstieg-der-weg-zur-ersten-studie')
    expect(helpAnchorFor('/help')).toBe(null)
    expect(helpAnchorFor(undefined)).toBe('einstieg-der-weg-zur-ersten-studie')
  })

  it('the steps of the signpost and the page help use the same chapters', () => {
    const anchors = new Set(helpTopics.map(([, anchor]) => anchor))
    for (const anchor of [...Object.values(STEP_HELP), START_HELP]) expect(anchors.has(anchor), anchor).toBe(true)
  })
})

describe('help beside the page', () => {
  it('opens at a chapter, F1 again closes, another page changes the chapter', () => {
    const { open, anchor } = useHelpDrawer()
    closeHelp()
    openHelp('3-eine-studie-aufbauen-studienleitung')
    expect([open.value, anchor.value]).toEqual([true, '3-eine-studie-aufbauen-studienleitung'])
    toggleHelp('3-eine-studie-aufbauen-studienleitung')
    expect(open.value).toBe(false)
    toggleHelp('7-auswertung')
    expect([open.value, anchor.value]).toEqual([true, '7-auswertung'])
    toggleHelp('glossar')
    expect([open.value, anchor.value]).toEqual([true, 'glossar'])
    openHelp()
    expect(anchor.value).toBe('glossar')
    closeHelp()
    expect(open.value).toBe(false)
    expect(useHelpDrawer().open).toBe(open)
  })
})

const t = (key, params) => (params ? `${key}:${JSON.stringify(params)}` : key)

describe('required forms, table forms, backup settings', () => {
  it('filters sessions with a missing required form', () => {
    expect(DATA_OPTIONS).toContain('forms_missing')
    const session = { start_datetime: '2026-11-15T10:00:00' }
    expect(sessionMatches(session, { forms_missing: ['Zusatz'] }, { data: 'forms_missing' })).toBe(true)
    expect(sessionMatches(session, { forms_missing: [] }, { data: 'forms_missing' })).toBe(false)
  })

  it('allows the table import with the right of any of its tables', () => {
    const tableForms = IMPORT_KINDS.find(k => k.key === 'table-forms')
    expect(importAllowed(tableForms, (area) => area === 'stimuli')).toBe(true)
    expect(importAllowed(tableForms, () => false)).toBe(false)
    expect(importAllowed(IMPORT_KINDS[0], (area) => area === 'subjects')).toBe(true)
    expect(FORM_TABLES.subjectprofile).toBe('subjects')
  })

  it('checks the backup settings like the backend', () => {
    expect(RANGES.auto_backup_days).toEqual([1, 30])
    const form = { idle_logout_minutes: 30, max_failed_logins: 5, lock_minutes: 15, audit_retention_days: 0,
      mail_retention_days: 0, auto_backup_days: 0, auto_backup_keep: 14 }
    expect(Object.keys(validateSettings(form, t))).toEqual(['auto_backup_days'])
  })
})
