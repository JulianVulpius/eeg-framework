import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useDownload } from '@/composables/useDownload'
import { exportQuery } from '@/utils/sessions/sessionFilters'
import { answerOutcome } from '@/utils/participants/takeHome'
import SessionRecordings from '@/components/domain/signals/SessionRecordings.vue'
import SessionExportView from '@/views/sessions/SessionExportView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, refused, restore, t } from '../mountPage.js'

let server, page

beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { username: 'admin', is_admin: true, permissions: {} }
})
afterEach(async () => {
  if (page) await page.leave()
  page = null
  restore()
})

describe('a file from the server', () => {
  const saved = []
  const link = { click () { saved.push(this.download) }, remove () {} }
  beforeEach(() => {
    saved.length = 0
    vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: () => 'blob:x', revokeObjectURL () {} }))
    document.body = { appendChild () {} }
    document.createElement = () => link
  })
  const headers = (name) => ({ 'content-disposition': `attachment; filename="${name}"` })

  it('has the name the server gives it, and the button waits for it', async () => {
    api.defaults.adapter = async (config) => ({ data: new Blob(['x']), status: 200, headers: headers('audit_log_1.csv'), config })
    const { busy, download } = useDownload()
    const waiting = download('audit-log/export/', 'audit_log.csv', { user: 'a' })
    expect(busy.value).toBe(true)
    expect(await waiting).toBe('audit_log_1.csv')
    expect([busy.value, saved]).toEqual([false, ['audit_log_1.csv']])
  })

  it('has the usual name without one, and a refusal saves nothing', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    server = fakeServer(api, () => new Blob(['x']))
    const { busy, download } = useDownload()
    expect(await download('import/subjects/template/', 'import_subjects.csv')).toBe('import_subjects.csv')
    server.answer = () => { throw refused(403) }
    expect(await download('import/subjects/template/', 'import_subjects.csv')).toBe('')
    expect([busy.value, saved]).toEqual([false, ['import_subjects.csv']])
  })
})

const session = (id, more = {}) => ({ id, event: 7, subject: 11, page_group: 5, start_datetime: '2026-03-02T09:00:00', ...more })

describe('the export of the sessions shown in the list', () => {
  const all = [session(1), session(2, { subject: 12 }), session(3, { subject: 13, page_group: 6 }), session(4, { event: 8, subject: 11 })]

  it('names the sessions as soon as the filters of the export would take others', () => {
    expect(exportQuery({ state: 'complete' }, [all[0], all[2]], all)).toEqual({ event: '7', sessions: '1,3' })
    expect(exportQuery({ data: 'xdf' }, [all[1]], all)).toEqual({ event: '7', subject: '12' })
  })

  it('names none when the filters already say the same', () => {
    expect(exportQuery({}, all, all)).toEqual({})
    expect(exportQuery({}, all.slice(0, 3), all)).toEqual({ event: '7' })
    expect(exportQuery({ pageGroup: '5' }, all.slice(0, 2), all.slice(0, 3))).toEqual({ event: '7', page_group: '5' })
  })

  const studies = [{ id: 7, name: 'Musik' }, { id: 9, name: 'Übung', is_practice: true }]
  const open = async (path) => {
    server = fakeServer(api, ({ url }) => (url === 'export/sessions/' ? { sessions: 2, subjects: 2, columns: 3 } : url === 'events/' ? studies : []))
    page = await mountPage(SessionExportView, {}, { path })
    await pass(1000)
  }
  const asked = () => server.of('export/sessions/').at(-1).params

  it('says how many sessions of the list are taken and lets go of them', async () => {
    await open('/sessions/export?sessions=1,3')
    expect(page.node('export-listed')).toBeTruthy()
    expect(page.text).toContain(t('views.export.from_list', { n: 2 }, 2))
    expect(asked().sessions).toBe('1,3')
    await page.click(t('views.export.from_list_off'))
    await pass(1000)
    expect(page.node('export-listed')).toBe(null)
    expect(asked().sessions).toBeUndefined()
  })

  it('takes the practice study when its list is exported, not all the others', async () => {
    await open('/sessions/export?event=9')
    expect(asked().event).toBe(9)
  })

  it('stays as it was without a list', async () => {
    await open('/sessions/export')
    expect(page.node('export-listed')).toBe(null)
    expect(asked().sessions).toBeUndefined()
  })
})

describe('the recordings of a session', () => {
  const open = async (streams, files) => {
    server = fakeServer(api, ({ url }) => (url === 'recordings/' ? files : streams))
    page = await mountPage(SessionRecordings, { sessionId: 4 })
    await pass(10)
  }

  it('also shows files that were uploaded or imported', async () => {
    await open([], [{ id: 9, file: '/media/recordings/lsl/VP05_Musik.xdf', file_name: 'VP05_Musik.xdf', created_at: '2026-03-02T09:00:00Z', slot_label: 'EEG' }])
    expect(page.text).toContain('VP05_Musik.xdf')
    expect(page.text).not.toContain(t('signals.none_recorded'))
    expect(server.of('recordings/').at(-1).params).toEqual({ session: 4 })
  })

  it('says that there is none only when there is none', async () => {
    await open([], [])
    expect(page.text).toContain(t('signals.none_recorded'))
  })
})

describe('an answer file that is not needed', () => {
  it('is neither an error nor something to save', () => {
    expect(answerOutcome({ status: 'skipped', summary: { save: 0 } })).toBe('nothing')
    expect(answerOutcome({ status: 'error' })).toBe('error')
    expect(answerOutcome({ status: 'ok', summary: { save: 2 } })).toBe('ok')
  })
})
