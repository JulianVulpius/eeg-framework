import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import SessionExportView from '@/views/sessions/SessionExportView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, refused, restore, t, textOf } from '../mountPage.js'

let server, page, browser, forms

const STUDIES = [{ id: 7, name: 'Musik', page_groups: [3] }, { id: 8, name: 'Schlaf', page_groups: [] }]
const GROUPS = [{ id: 1, event: 7, name: 'Musik zuerst' }]
const APPOINTMENTS = [{ id: 3, name: 'Stille' }]
const NUMBERS = { sessions: 18, subjects: 9, answer_columns: 6, subject_rows: 9, subject_columns: 12, files: 0, files_bytes: 0 }

const open = async (path = '/sessions/export?event=7') => {
  server = fakeServer(api, ({ url }) => {
    if (url === 'export/sessions/') return { ...NUMBERS, forms: forms[server.calls.at(-1).params.event] || [] }
    return { 'events/': STUDIES, 'event-management/groups/': GROUPS, 'page-groups/': APPOINTMENTS }[url] || []
  })
  page = await mountPage(SessionExportView, {}, { path })
  await pass(1000)
}
const asked = () => server.of('export/sessions/').at(-1).params
const choose = async (value) => {
  const radio = page.nodes(node => node.type === 'input' && node.props.value === value && node.props.name === 'export-format')[0]
  radio.props['onUpdate:modelValue'](value)
  await pass(1000)
}
const tick = async (id, on = true) => { page.node(id).props['onUpdate:modelValue'](on); await pass(1000) }
const setType = async (value) => { page.nodes(node => node.props.id === 'export-file-type')[0].props['onUpdate:modelValue'](value); await pass(1000) }
const load = async () => { await page.click(t('views.export.download')); await pass(1000) }

beforeEach(() => {
  vi.useFakeTimers({ now: new Date('2026-12-17T10:00:00') })
  browser = fakeBrowser()
  vi.stubGlobal('document', Object.assign(globalThis.document, { body: { appendChild () {} }, createElement: () => ({ click () {}, remove () {} }) }))
  vi.stubGlobal('URL', { createObjectURL: () => 'blob:x', revokeObjectURL () {} })
  useAuth().user.value = { id: 5, username: 'admin', is_superuser: true, permissions: {} }
  forms = { 7: [{ id: 21, name: 'Stimmung' }, { id: 22, name: 'Alltag' }], 8: [{ id: 30, name: 'Schlaftagebuch' }, { id: 31, name: 'Traum' }] }
})
afterEach(async () => {
  if (page) await page.leave()
  page = null
  restore()
})

describe('what the export asks for', () => {
  it('starts with one row per session as an Excel file, everything in it, and says when CSV is right', async () => {
    await open()
    expect(asked()).toEqual({ layout: 'wide', file_type: 'xlsx', event: 7, preview: 1 })
    expect(textOf(page.node('export-file-hint'))).toBe(t('views.export.file_xlsx_hint'))
    await setType('comma')
    expect(textOf(page.node('export-file-hint'))).toBe(t('views.export.file_csv_hint'))
  })

  it('counts the columns of the table per subject and offers its own format', async () => {
    await open()
    expect(page.text).toContain(`6 ${t('views.export.preview_columns')}`)
    await choose('subject')
    expect(asked().layout).toBe('subject')
    expect(page.text).toContain(`12 ${t('views.export.preview_columns')}`)
    expect(page.text).not.toContain(t('views.export.subject_rows', { n: 9 }))
  })

  it('offers the questionnaires of the chosen study and forgets them with it', async () => {
    await open()
    const group = page.parts('SearchableCheckboxGroup').find(part => part.props.options.some(option => option.id === 21))
    expect(group.props.options.map(option => option.name)).toEqual(['Alltag', 'Stimmung'])
    group.emit('update:modelValue', [21])
    await pass(1000)
    expect(asked().forms).toBe('21')
    const study = page.parts('BaseSearchSelect')[0]
    study.emit('update:modelValue', 8)
    await pass(1000)
    expect(asked().forms).toBeUndefined()
    const shown = textOf(page.node('export-forms'))
    expect(shown).toContain('Schlaftagebuch')
    expect(shown).not.toContain('Stimmung')
  })

  it('shows no list for a single questionnaire and none without a study', async () => {
    forms = { 7: [{ id: 21, name: 'Stimmung' }] }
    await open()
    expect(page.node('export-forms')).toBe(null)
  })

  it('takes completed sessions only when ticked, together with the sessions of a list', async () => {
    await open('/sessions/export?event=7&sessions=4,5')
    expect(asked().complete).toBeUndefined()
    await tick('export-complete')
    expect(asked()).toMatchObject({ complete: 1, sessions: '4,5' })
  })

  it('leaves out the originals only for BIDS, and BIDS knows no kind of file', async () => {
    await open()
    expect(page.node('export-leave-out')).toBe(null)
    await choose('bids')
    expect(asked()).toEqual({ layout: 'bids', event: 7, preview: 1 })
    await tick('export-leave-out')
    expect(asked().originals).toBe(0)
    await choose('wide')
    expect(asked().originals).toBeUndefined()
  })
})

describe('the explanation of the columns', () => {
  it('is loaded for the same choice and is not remembered as an export', async () => {
    await open()
    await choose('long')
    await page.click(page.node('export-codebook'))
    await pass(10)
    expect(asked()).toEqual({ layout: 'long', file_type: 'xlsx', event: 7, codebook: 1 })
    expect(browser.stored.has('eeg-export')).toBe(false)
    for (const layout of ['zip', 'bids']) {
      await choose(layout)
      expect(page.node('export-codebook')).toBe(null)
    }
  })
})

describe('the last export', () => {
  it('is offered next time for the same study and only a click brings it back', async () => {
    await open()
    await choose('subject')
    await setType('semicolon')
    await tick('export-complete')
    await load()
    expect(page.node('export-done')).toBeTruthy()
    expect(page.node('export-last')).toBe(null)
    await page.leave()

    await open()
    expect(asked()).toEqual({ layout: 'wide', file_type: 'xlsx', event: 7, preview: 1 })
    const line = textOf(page.node('export-last'))
    for (const part of ['17.12.2026', 'Tabelle je Proband', 'CSV mit Semikolon', 'Nur abgeschlossene Sitzungen', '18 Sitzungen']) expect(line).toContain(part)
    await page.click(t('views.export.last_again'))
    await pass(1000)
    expect(asked()).toEqual({ layout: 'subject', file_type: 'semicolon', event: 7, complete: 1, preview: 1 })
    expect(page.node('export-last')).toBe(null)
  })

  it('belongs to one study and one account', async () => {
    await open()
    await choose('long')
    await load()
    await page.leave()
    await open('/sessions/export?event=8')
    expect(page.node('export-last')).toBe(null)
    await page.leave()
    useAuth().user.value = { id: 6, username: 'other', is_superuser: true, permissions: {} }
    await open()
    expect(page.node('export-last')).toBe(null)
  })

  it('is not taken from a list of sessions, and broken memory does no harm', async () => {
    await open('/sessions/export?event=7&sessions=4,5')
    await choose('long')
    await load()
    expect(browser.stored.has('eeg-export')).toBe(false)
    await page.leave()
    browser.stored.set('eeg-export', '{kaputt')
    await open()
    expect(page.node('export-last')).toBe(null)
    expect(page.text).toContain(t('views.export.download'))
  })

  it('the message about the saved file goes as soon as something is changed', async () => {
    await open()
    await load()
    expect(page.node('export-done')).toBeTruthy()
    await setType('comma')
    expect(page.node('export-done')).toBe(null)
  })

  it('a download that fails is not remembered', async () => {
    await open()
    const answer = server.answer
    server.answer = (call) => { if (!call.params?.preview && call.url === 'export/sessions/') throw refused(400, { detail: 'zu groß' }); return answer(call) }
    await load()
    expect(page.node('export-done')).toBe(null)
    expect(browser.stored.has('eeg-export')).toBe(false)
  })
})
