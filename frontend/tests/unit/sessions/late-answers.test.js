import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { fileNameOf } from '@/utils/files/files'
import { latestOnly } from '@/utils/latest'
import FileField from '@/components/ui/FileField.vue'
import DataImportView from '@/views/sessions/DataImportView.vue'
import StudyAnalysisView from '@/views/analysis/StudyAnalysisView.vue'
import TakeHomeView from '@/views/sessions/TakeHomeView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, refused, restore, t, textOf } from '../mountPage.js'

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

const later = (ms, value) => new Promise(resolve => setTimeout(() => resolve(value), ms))
const studies = [{ id: 1, name: 'Langsam', page_groups: [] }, { id: 2, name: 'Schnell', page_groups: [] }]
const choose = async (id, value) => {
  const select = page.nodes(node => node.props.id === id)[0]
  select.props['onUpdate:modelValue'](value)
  await pass()
  select.props.onChange?.()
  await pass()
}

describe('an answer that comes too late', () => {
  it('counts only the latest question', () => {
    const ask = latestOnly()
    const [first, second] = [ask(), ask()]
    expect([first(), second()]).toEqual([false, true])
  })

  it('does not put the subjects of the study before into the page for home', async () => {
    const overview = (name) => ({ phases: { 1: { order: 1, group_name: 'A', page_group_name: 'T1', usable: true, pages: 1, questions: 1, left_out: [], team_pages: 0 } },
      rows: [{ subject: 1, identifier: name, phase: 1, order: 1, state: null, take_home: null, link: null, allowed: true }] })
    server = fakeServer(api, ({ url, params }) => {
      if (url === 'events/') return studies
      return String(params.event) === '1' ? later(900, overview('VP-langsam')) : later(50, overview('VP-schnell'))
    })
    page = await mountPage(TakeHomeView, {}, { path: '/sessions/take-home?event=1' })
    await pass(100)
    await choose('take-home-study', '2')
    await pass(200)
    expect(page.text).toContain('VP-schnell')
    await pass(2000)
    expect(page.text).toContain('VP-schnell')
    expect(page.text).not.toContain('VP-langsam')
  })

  it('does not show the signals of the study before, and asks for the new ones', async () => {
    const signals = (more) => ({ available: [{ type: 'EEG', channels: ['Fz'], recordings: 1 }], stimulus_questions: [], ...more })
    server = fakeServer(api, ({ url, params }) => {
      if (url === 'events/') return studies
      if (url === 'analysis/biosignals/') return params.stream_type ? later(900, signals({ groups: [], rows: [], warnings: ['VON-LANGSAM'] })) : signals()
      if (url === 'analysis/study/') return { progress: { rows: [], groups: [], totals: {} }, questions: { questions: [] } }
      return []
    })
    page = await mountPage(StudyAnalysisView, {}, { path: '/analysis/study?event=1' })
    await pass(100)
    const asked = () => server.of('analysis/biosignals/').filter(call => !call.params.stream_type).map(call => String(call.params.event))
    const open = async (tab) => { page.parts('BaseTabs')[0].emit('update:modelValue', tab); await pass(20) }
    await open('biosignals')
    expect(asked()).toEqual(['1'])
    await page.click(t('analysis.compute'))
    await open('progress')
    await choose('analysis-event', '2')
    await pass(20)
    await open('biosignals')
    expect(asked()).toEqual(['1', '2'])
    await pass(2000)
    expect(page.text).not.toContain('VON-LANGSAM')
  })
})

describe('the result of the biosignals', () => {
  it('says what was measured, also after somebody has chosen something else', async () => {
    const result = {
      available: [{ type: 'EEG', channels: ['Fz', 'Oz'], srate: 250, files: 1 }], stimulus_questions: [], stream_type: 'EEG', measure: 'band', band: 'alpha',
      relative: true, files: 1, warnings: [], grouped_by: null, rows: [{ channel: 'Oz' }, { channel: 'Oz' }],
      summary: [{ label: 'Bild', group: 'A', phase_order: 1, phase: 'T1', n: 1, mean: 0.5, sd: null, min: 0.5, max: 0.5 }]
    }
    server = fakeServer(api, ({ url }) => {
      if (url === 'analysis/biosignals/') return result
      return url === 'events/' ? studies : url === 'analysis/study/' ? { progress: { rows: [], groups: [], totals: {} }, questions: { questions: [] } } : []
    })
    page = await mountPage(StudyAnalysisView, {}, { path: '/analysis/study?event=1' })
    await pass(100)
    page.parts('BaseTabs')[0].emit('update:modelValue', 'biosignals')
    await pass(20)
    await page.click(t('analysis.compute'))
    await choose('bio-measure', 'mean')
    expect(page.text).toContain('EEG · Oz · Bandleistung Alpha (8 bis 13 Hz), relativ (Anteil an 1 bis 45 Hz)')
  })
})

describe('the questions of a study split by an answer', () => {
  it('go to the server for the page and for the file of the questions, and end with the study, also when a link names another one', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    const data = { progress: { rows: [], groups: [], totals: {} }, questions: { questions: [], condition_questions: [{ source: 'subject', id: 12, name: 'Hand' }] } }
    server = fakeServer(api, ({ url, params }) => {
      if (url === 'analysis/study/') return params.download ? new Blob(['x']) : data
      return url === 'events/' ? studies : []
    })
    page = await mountPage(StudyAnalysisView, {}, { path: '/analysis/study?event=1' })
    await pass(100)
    const state = page.parts('StudyAnalysisView')[0].setupState
    state.questionSplit = 'subject:12'
    await state.load()
    const split = { condition_question: '12', condition_from: 'subject' }
    expect(server.calls.at(-1).params).toMatchObject(split)
    for (const what of ['progress', 'questions']) await state.download(what)
    const files = server.calls.slice(-2).map(call => call.params)
    expect([files[0].condition_question, files[1].condition_question]).toEqual([undefined, '12'])
    await choose('analysis-event', '2')
    await pass(20)
    expect(server.of('analysis/study/').at(-1).params.condition_question).toBeUndefined()
    await page.router.push('/analysis/study?event=1')
    await pass(20)
    expect([server.of('analysis/study/').at(-1).params.event, page.router.currentRoute.value.query.event]).toEqual(['1', '1'])
  })
})

describe('the assignment of the columns', () => {
  it('stays on the page when it leads to a problem, so that it can be corrected', async () => {
    const info = { columns: [{ name: 'Nr', example: 'P1', target: '' }, { name: 'Code2', example: 'x', target: '' }], fields: ['subject', 'gender'],
      questions: [], phases: [], missing: true, study_needed: false }
    const replies = [refused(400, { error_code: 'IMPORT_FILE', code: 'need_subject_column', params: {}, columns: info }),
      refused(400, { error_code: 'IMPORT_FILE', code: 'column_twice', params: { column: 'subject' }, columns: {} })]
    server = fakeServer(api, ({ url }) => {
      if (!url.startsWith('import/')) return []
      const reply = replies.shift()
      if (reply instanceof Error) throw reply
      return reply
    })
    page = await mountPage(DataImportView, {}, { path: '/sessions/import?kind=subjects' })
    await pass(10)
    page.parts('FileField')[0].emit('change', { target: { files: [new File(['x'], 'liste.csv')] } })
    await pass()
    await page.click(t('data_import.check'))
    page.parts('ColumnMapping')[0].emit('update:modelValue', { Nr: 'subject', Code2: 'gender' })
    await pass()
    await page.click(t('data_import.mapping.check'))
    expect(page.text).toContain(t('data_import.file.column_twice', { column: 'subject' }))
    expect(page.parts('ColumnMapping')[0].props.modelValue).toEqual({ Nr: 'subject', Code2: 'gender' })
    expect(textOf(page.node('column-mapping'))).toContain(`${t('data_import.mapping.title')}: Nr, Code2`)
  })
})

describe('the name of a downloaded file', () => {
  it('keeps letters that are not western', () => {
    const answer = (header) => ({ headers: { 'content-disposition': header } })
    expect(fileNameOf(answer("attachment; filename*=utf-8''progress_%C5%81%C3%B3d%C5%BA.csv"), 'x')).toBe('progress_Łódź.csv')
    expect(fileNameOf(answer("attachment; filename*=utf-8''%E0%A4%A"), 'x.csv')).toBe('x.csv')
  })
})

describe('the field for files', () => {
  it('names a few files and only counts many', async () => {
    page = await mountPage(FileField, { multiple: true, inputId: 'x' })
    const pick = async (n) => {
      const input = page.nodes(node => node.type === 'input')[0]
      await input.props.onChange({ target: { files: Array.from({ length: n }, (_, index) => new File(['x'], `a${index}.csv`)) } })
      await pass()
      return textOf(page.node('file-field-names'))
    }
    expect(await pick(2)).toBe('a0.csv, a1.csv')
    expect(await pick(40)).toBe(t('file_field.chosen', { n: 40 }))
  })
})
