import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { foreignName } from '@/utils/files/recordingMatch'
import LslIncomingPanel from '@/components/domain/signals/LslIncomingPanel.vue'
import StandardRecordingUpload from '@/components/domain/runner/StandardRecordingUpload.vue'
import { fakeBrowser, fakeServer, fire, mountPage, pass, refused, restore, t, textOf } from '../mountPage.js'

let server, page, folder, imported

const session = (id, subject, name) => ({ id, subject_identifier: subject, event_name: 'Musik', event_group_name: 'A', page_group_name: name, start_datetime: '2026-03-02T09:00:00Z' })
const sessions = [session(5, 'VP05', 'Stille'), session(8, 'VP08', 'Musik')]
const file = (name, match) => ({ name, size: 100, modified: '2026-03-02T09:00:00Z', in_use: false, match: { session: null, named: [], ...match } })

beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { username: 'admin', is_admin: true }
  imported = []
  folder = [file('VP08_Musik.csv', { session: 8, named: ['VP08'] }), file('Probe.csv')]
  server = fakeServer(api, ({ url, data }) => {
    if (url === 'lsl/incoming/') return { folder: 'C:/lsl', files: folder }
    if (url === 'lsl/match/') return { files: data.files.map(entry => ({ name: entry.name, session: 5, named: ['VP05'] })) }
    const name = data.get ? data.get('upload').name : data.file
    if (name === 'offen.csv') throw refused(409, { error_code: 'FILE_IN_USE', detail: 'Wird noch geschrieben.' })
    imported.push([name, Number(data.get ? data.get('session') : data.session)])
    folder = folder.filter(entry => entry.name !== name)
    return { recording: { metadata: {} } }
  })
})
afterEach(async () => {
  if (page) await page.leave()
  page = null
  useGlobalModal().closeWarning()
  restore()
})

const open = async (props = {}) => {
  page = await mountPage(LslIncomingPanel, { sessions, sessionId: null, ...props })
  await pass(10)
}
const rowOf = (name) => page.nodes('incoming-file').find(node => textOf(node).includes(name))
const buttonIn = (node) => {
  const all = (entry) => [entry, ...entry.children.flatMap(all)]
  return all(node).find(entry => entry.type === 'button' && textOf(entry) === t('lsl.incoming.import'))
}

describe('recordings of many sessions', () => {
  it('fills in the session the server is sure of and imports only those together', async () => {
    await open()
    expect(textOf(page.node('incoming-all'))).toBe(t('lsl.incoming.import_all', { n: 1 }))
    expect(buttonIn(rowOf('Probe.csv')).props.disabled).toBe(true)
    await page.click(page.node('incoming-all'))
    await pass(50)
    expect(imported).toEqual([['VP08_Musik.csv', 8]])
    expect(textOf(page.node('incoming-results'))).toContain('VP08 · Musik')
    expect(page.nodes('incoming-file').length).toBe(1)
  })

  it('leaves the file alone that LabRecorder is still writing', async () => {
    await open({ recordingFile: 'VP08_Musik.csv' })
    expect(textOf(rowOf('VP08_Musik.csv'))).toContain(t('lsl.incoming.in_use'))
    expect([page.node('incoming-all'), buttonIn(rowOf('VP08_Musik.csv'))]).toEqual([null, undefined])
  })

  it('still puts a file without its own choice into the session chosen at the top', async () => {
    await open({ sessionId: 5 })
    await page.click(buttonIn(rowOf('Probe.csv')))
    await pass(50)
    expect(imported).toEqual([['Probe.csv', 5]])
  })

  it('does not trust a session the page does not know', async () => {
    folder = [file('VP99.csv', { session: 99, named: ['VP99'] })]
    await open()
    expect(page.node('incoming-all')).toBe(null)
  })

  it('warns when the name belongs to somebody else, also for the session at the top', async () => {
    folder = [file('VP08_x.csv', { named: ['VP08'] })]
    await open({ sessionId: 5 })
    expect(textOf(page.node('foreign-name'))).toBe(t('lsl.incoming.foreign', { named: 'VP08', own: 'VP05' }))
    expect(buttonIn(rowOf('VP08_x.csv')).props.disabled).toBeFalsy()
  })

  it('takes files of another folder and goes on after one that cannot be taken, which is said once', async () => {
    await open()
    const picked = ['offen.csv', 'VP05.bdf'].map(name => new File(['x'], name, { lastModified: Date.parse('2026-03-02T09:00:00Z') }))
    await fire(page.node(node => node.props.id === 'incoming-files'), 'change', { target: { files: picked } })
    await pass(10)
    expect(server.of('lsl/match/')[0].data.files).toEqual([{ name: 'offen.csv', day: '2026-03-02' }, { name: 'VP05.bdf', day: '2026-03-02' }])
    await page.click(page.node('incoming-all'))
    await pass(50)
    expect(imported).toEqual([['VP05.bdf', 5], ['VP08_Musik.csv', 8]])
    expect(textOf(page.node('incoming-results'))).toContain('offen.csv: Wird noch geschrieben.')
    expect(rowOf('offen.csv')).toBeTruthy()
    expect(useGlobalModal().isWarningOpen.value).toBe(false)
  })

  it('warns in the session too, and only as long as the wrong file is chosen', async () => {
    server = fakeServer(api, ({ url, data }) => (url === 'lsl/match/'
      ? { subject: 'VP09', files: data.files.map(entry => ({ name: entry.name, session: null, named: [entry.name.slice(0, 4)] })) } : []))
    page = await mountPage(StandardRecordingUpload, { componentId: 3, sessionId: 12 })
    await pass(10)
    const pick = async (name) => {
      await fire(page.node(node => node.props.type === 'file'), 'change', { target: { files: [new File(['x'], name)] } })
      await pass(10)
    }
    await pick('VP08_Musik.csv')
    expect(server.of('lsl/match/')[0].data.session).toBe(12)
    expect(textOf(page.node('foreign-name'))).toBe(t('lsl.incoming.foreign', { named: 'VP08', own: 'VP09' }))
    await pick('VP09_Musik.csv')
    expect(page.node('foreign-name')).toBe(null)
  })

  it('shows the file that is already at this place, asks no needless question, stays when the upload fails and sends no file twice', async () => {
    const there = [[3, 0, 'andere Stelle.xdf'], [3, 1, 'erste.xdf'], [4, 1, 'andere.xdf']]
      .map(([component, repeat, name], id) => ({ id, component, repeat, file_name: name }))
    let isFull = true
    server = fakeServer(api, ({ url, method }) => {
      if (url !== 'recordings/') return url === 'lsl/match/' ? { subject: 'VP09', files: [] } : []
      if (method === 'get') return there
      if (isFull) throw refused(507)
      return { id: 10, file_name: 'zweite.xdf' }
    })
    const sent = () => server.of('post recordings/').length
    page = await mountPage(StandardRecordingUpload, { componentId: 3, repeat: 1, sessionId: 12 })
    await pass(10)
    expect(textOf(page.node('upload-present'))).toBe(t('views.runner.upload_present', { name: 'erste.xdf' }))
    await page.use.submit()
    expect(sent()).toBe(0)
    await fire(page.node(node => node.props.type === 'file'), 'change', { target: { files: [new File(['x'], 'zweite.xdf')] } })
    page.parts('StandardRecordingUpload')[0].setupState.ownName = 'Ruhe'
    await pass(10)
    await expect(page.use.submit()).rejects.toThrow('507')
    isFull = false
    await page.use.submit()
    await page.use.submit()
    expect(sent()).toBe(2)
    const { data } = server.of('post recordings/')[1]
    expect([data.get('component'), data.get('repeat'), data.get('file').name]).toEqual(['3', '1', 'Ruhe.xdf'])
    expect(textOf(page.node('upload-present'))).toContain('zweite.xdf')
  })

  it('compares whole names only', () => {
    expect([foreignName(['VP08'], 'VP09'), foreignName(['VP08', 'VP09'], 'VP09'), foreignName([], 'VP09'), foreignName(['VP08'], '')])
      .toEqual(['VP08', '', '', ''])
  })
})
