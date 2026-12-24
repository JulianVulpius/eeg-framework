import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { draftOf, issueText, keepMapping, keptMapping, sameMapping, valueText, visibleRows } from '@/utils/dataImport'
import DataImportView from '@/views/session/DataImportView.vue'
import FileField from '@/components/ui/FileField.vue'
import { fakeBrowser, fakeServer, fire, mountPage, pass, refused, restore, t } from './mountPage.js'

let server, page

beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { id: 1, username: 'admin', is_admin: true, permissions: {} }
})
afterEach(async () => {
  if (page) await page.leave()
  page = null
  restore()
})

const info = (more = {}) => ({
  columns: [{ name: 'Laufnr', example: 'P1', target: '', suggested: false, chosen: false }],
  fields: ['subject', 'gender'], questions: [{ value: 'Form - Alter', label: 'Alter', form: 'Form', whole: false }],
  phases: [], missing: true, study_needed: false, ...more
})
const row = (line, more = {}) => ({ line, status: 'ok', target: `P${line}`, action: 'create', changes: 1, errors: [], notes: [], details: [], replaced: 0, ...more })
const answer = (more = {}) => ({
  dry_run: true, summary: { rows: 1, ok: 1, unchanged: 0, error: 0, create: 1, update: 0, changes: 1, replaced: 0 }, rows: [row(2)],
  rows_truncated: false, ignored_columns: [], warnings: [], columns: info({ columns: [], missing: false }), undo: '', ...more
})

describe('the import page', () => {
  let replies

  const open = async (path = '/sessions/import?kind=subjects') => {
    server = fakeServer(api, ({ url }) => {
      if (url === 'events/') return [{ id: 7, name: 'Musik' }]
      if (url === 'event-management/groups/') return [{ id: 3, event: 7, name: 'A' }]
      if (!url.startsWith('import/')) return []
      const reply = replies.shift()
      if (reply instanceof Error) throw reply
      return reply
    })
    page = await mountPage(DataImportView, {}, { path })
    await pass(10)
    await page.parts('FileField')[0].emit('change', { target: { files: [new File(['x'], 'liste.csv')] } })
    await pass()
  }
  const sent = () => server.calls.filter(call => call.url.startsWith('import/')).map(call => Object.fromEntries(call.data))

  it('asks what an unknown column means, checks again with it and remembers it', async () => {
    replies = [refused(400, { error_code: 'IMPORT_FILE', code: 'need_subject_column', params: {}, columns: info() }),
      answer({ columns: info({ missing: false, columns: [{ name: 'Laufnr', example: 'P1', target: 'subject', chosen: true }] }) })]
    await open()
    await page.click(t('data_import.check'))
    expect(page.text).toContain(t('data_import.file.need_subject_column'))
    const mapping = page.parts('ColumnMapping')[0]
    mapping.emit('update:modelValue', { Laufnr: 'subject' })
    await pass()
    await page.click(t('data_import.mapping.check'))
    expect(JSON.parse(sent()[1].columns)).toEqual({ Laufnr: 'subject' })
    expect(sent()[1].dry_run).toBe('1')
    expect(page.button('Importieren (1 Zeile)').props.disabled).toBe(false)

    await page.leave()
    replies = [refused(400, { error_code: 'IMPORT_FILE', code: 'need_subject_column', params: {}, columns: info() }), answer()]
    await open()
    await page.click(t('data_import.check'))
    expect(JSON.parse(sent()[1].columns)).toEqual({ Laufnr: 'subject' })
    expect(sent()).toHaveLength(2)
  })

  it('does not import while a proposal or a change was not checked', async () => {
    const proposal = info({ missing: false, columns: [{ name: 'Alter', example: '31', target: 'Form - Alter', suggested: true }] })
    replies = [answer({ columns: proposal }), answer({ columns: { ...proposal, columns: [{ name: 'Alter', example: '31', target: 'Form - Alter', chosen: true }] } })]
    await open()
    await page.click(t('data_import.check'))
    expect(page.button('Importieren (').props.disabled).toBe(true)
    expect(page.text).toContain(t('data_import.mapping.changed'))
    await page.click(t('data_import.mapping.check'))
    expect(page.button('Importieren (').props.disabled).toBe(false)
  })

  it('shows old and new, and only the rows that replace something', async () => {
    const replacing = row(3, { action: 'update', replaced: 1, details: [{ name: 'gender', field: true, old: 'M', new: 'F' }] })
    replies = [answer({ summary: { rows: 2, ok: 2, error: 0, create: 1, update: 1, changes: 2, replaced: 1 }, rows: [row(2), replacing] })]
    await open()
    await page.click(t('data_import.check'))
    expect(page.node('import-replaced')).toBeTruthy()
    await page.click(page.nodes(node => node.props['aria-label'] === t('data_import.show_values', { line: 3 }))[0])
    expect(page.text).toContain('Geschlecht Männlich Weiblich')
  })

  it('takes the import back after a question and says what stayed', async () => {
    replies = [answer(), answer({ dry_run: false, undo: 'signed' }), { values: 1, kept: 2, kept_names: ['P1', 'P2'] }]
    await open()
    await page.click(t('data_import.check'))
    expect(page.node('import-undo')).toBe(null)
    await page.click('Importieren (')
    await page.click(page.node('import-undo'))
    expect(server.of('undo')).toHaveLength(0)
    await useGlobalModal().confirm()
    await pass(10)
    expect(server.of('undo')[0].data.undo).toBe('signed')
    expect(page.node('import-undone')).toBeTruthy()
    expect(page.text).toContain('2 Einträge blieben')
    expect(page.text).toContain('P1, P2')
  })

  it('opens with the kind, the study and the group of the link', async () => {
    replies = [answer()]
    await open('/sessions/import?kind=subjects&event=7&group=3')
    await page.click(t('data_import.check'))
    expect(sent()[0]).toMatchObject({ event: '7', group: '3' })
  })
})

describe('the helpers of the import', () => {
  it('forgets targets that are no longer offered', () => {
    const now = info({ phases: [{ id: 5, name: 'T1' }] })
    keepMapping('answers', 7, now, { Laufnr: 'subject', Alt: 'Form - Weg' }, '5')
    expect(keptMapping('answers', 7, now)).toEqual({ mapping: { Laufnr: 'subject' }, phase: '5' })
    expect(keptMapping('answers', 7, { ...now, phases: [] })).toEqual({ mapping: { Laufnr: 'subject' }, phase: '' })
    expect(keptMapping('answers', 8, now)).toBe(null)
    expect(keptMapping('answers', 7, { ...now, fields: ['gender'] })).toEqual({ mapping: {}, phase: '5' })
  })

  it('compares assignments without minding empty ones', () => {
    expect(sameMapping({ a: '' }, {})).toBe(true)
    expect(sameMapping({ a: 'subject' }, { a: '' })).toBe(false)
    expect(draftOf(info())).toEqual({ Laufnr: '' })
  })

  it('writes values and fields for people', () => {
    expect(valueText('["Rot","Blau"]', t)).toBe('Rot, Blau')
    expect(valueText('true', t)).toBe(t('common.yes'))
    expect(valueText('[offen', t)).toBe('[offen')
    expect([valueText('O', t, 'gender'), valueText('O', t)]).toEqual([t('master_data.gender_other'), 'O'])
    expect([valueText('1990-05-09', t), valueText('1990-05-09', t, 'birthday', 'en'), valueText('2026-01-02T08:30', t)]).toEqual(['09.05.1990', '1990-05-09', '02.01.2026, 08:30'])
    expect(issueText({ code: 'field_kept', params: { field: 'gender' } }, t, () => true)).toContain('Geschlecht')
  })

  it('filters rows with mistakes and rows that replace', () => {
    const rows = [row(1), row(2, { status: 'error' }), row(3, { replaced: 2 })]
    expect(visibleRows({ rows }, false, true).map(r => r.line)).toEqual([3])
    expect(visibleRows({ rows }, true, true).map(r => r.line)).toEqual([2, 3])
    expect(visibleRows({ rows }).length).toBe(3)
  })
})

describe('the field for files', () => {
  const drop = (names) => ({ dataTransfer: { files: names.map(name => new File(['x'], name)) } })

  it('takes dropped files, one or many', async () => {
    const got = []
    page = await mountPage(FileField, { onChange: (event) => got.push(event.target.files.map(file => file.name)) })
    await fire(page.node('file-field'), 'drop', drop(['a.csv', 'b.csv']))
    expect(got).toEqual([['a.csv']])
    page.props.multiple = true
    await pass()
    await fire(page.node('file-field'), 'drop', drop(['a.csv', 'b.csv']))
    expect(got[1]).toEqual(['a.csv', 'b.csv'])
    page.props.disabled = true
    await pass()
    await fire(page.node('file-field'), 'drop', drop(['c.csv']))
    expect(got).toHaveLength(2)
  })
})
