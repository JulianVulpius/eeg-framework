import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/services/api'
import engineApi from '@/services/engineApi'
import { useAuth } from '@/composables/useAuth'
import LslRecordingCard from '@/components/domain/signals/LslRecordingCard.vue'
import PulseRecordingRow from '@/components/domain/presentation/PulseRecordingRow.vue'
import { fakeBrowser, fakeEngine, fakeServer, mountPage, offline, pass, refused, restore, t } from '../mountPage.js'

let server, page, browser

beforeEach(() => {
  vi.useFakeTimers()
  browser = fakeBrowser()
})
afterEach(async () => {
  if (page) await page.leave()
  page = null
  restore()
})

describe('the recording in a file by LabRecorder', () => {
  let lab, story, problems, imports

  beforeEach(() => {
    lab = { running: null, reachable: true, eeg: true, ready: true, grows: true, seen: true, size: 0, number: 0 }
    story = []
    problems = []
    imports = []
    fakeServer(engineApi, ({ url, data }) => {
      if (url === 'lsl/status') {
        if (lab.running && lab.grows) lab.size += 1000
        const current = lab.running && { ...lab.running, size: lab.size, elapsed_s: 5, local: true }
        return { available: true, labrecorder: { reachable: lab.reachable }, recording: { recording: !!lab.running, current } }
      }
      if (url === 'lsl/preflight') {
        story.push('check')
        return { ready: lab.ready, checks: [{ key: 'eeg', level: lab.eeg ? 'ok' : 'warn', params: { names: 'UN-2021' } }] }
      }
      if (url === 'lsl/recording/start') {
        if (lab.running) throw refused(409, { detail: `a recording is already running: ${lab.running.filename}` })
        lab.running = { filename: `${data.participant}_${++lab.number}.xdf`, session_id: data.session_id, file_seen: lab.seen }
        story.push(`start ${lab.running.filename}`)
        return lab.running
      }
      if (url === 'lsl/recording/stop' && !lab.reachable) throw refused(409, { detail: 'LabRecorder not reachable' })
      if (url === 'lsl/recording/stop') {
        const stopped = lab.running
        lab.running = null
        story.push(`stop ${stopped?.filename}`)
        return stopped ? { ...stopped, known: true, exists: true, size: lab.size, duration_s: 9 } : { known: false }
      }
      if (url === 'lsl/recording/forget') {
        story.push('forget')
        lab.running = null
      }
      return {}
    })
    server = fakeServer(api, ({ data }) => {
      imports.push(data)
      return { recording: { id: 1, metadata: { streams: [] } } }
    })
  })

  const open = async (props = {}) => {
    page = await mountPage(LslRecordingCard, { sessionId: 2, participant: 'P02', onProblem: (text) => problems.push(text), ...props })
    await pass(10)
    story.length = 0
  }
  const say = (key) => t(`lsl.card.${key}`)

  it('a start right after a stop waits for it and records the second run too', async () => {
    await open()
    expect(await page.use.startChecked()).toBe(true)
    await pass(10000)
    page.use.stopSoon()
    await pass(500)
    page.use.stopSoon()
    const second = page.use.startChecked()
    await pass(30000)
    expect(await second).toBe(true)
    expect(story).toEqual(['check', 'start P02_1.xdf', 'stop P02_1.xdf', 'check', 'start P02_2.xdf'])
    expect(lab.running.filename).toBe('P02_2.xdf')
    expect(imports).toEqual([{ session: 2, file: 'P02_1.xdf' }])
    expect(server.of('lsl/import/')[0].timeout).toBe(0)
    expect(page.use.phase).toBe('recording')
  })

  it('a recording of another session is not taken over and keeps its own session', async () => {
    lab.running = { filename: 'P01_7.xdf', session_id: 1, file_seen: true }
    await open()
    expect(await page.use.startChecked()).toBe(false)
    await pass()
    expect(page.text).toContain(say('other_session'))
    expect(story).toEqual([])
    await page.click(page.node('lsl-stop'))
    await pass(100)
    expect(imports).toEqual([{ session: 1, file: 'P01_7.xdf' }])
    expect(await page.use.startChecked()).toBe(true)
    expect(lab.running).toMatchObject({ filename: 'P02_1.xdf', session_id: 2 })
  })

  it('a LabRecorder that is gone is told within seconds, and the next start begins anew', async () => {
    await open()
    await page.use.startChecked()
    await pass(9000)
    expect([page.node('lsl-problem'), problems]).toEqual([null, []])
    lab.reachable = false
    await pass(3000)
    expect(page.text).toContain(say('recorder_lost'))
    expect(problems).toEqual([say('recorder_lost')])
    lab.reachable = true
    await pass(3000)
    expect(page.node('lsl-problem')).toBeNull()
    lab.reachable = false
    await pass(3000)
    story.length = 0
    const next = page.use.startChecked()
    await pass(100)
    expect(await next).toBe(true)
    expect(story).toEqual(['forget', 'check', 'start P02_2.xdf'])
  })

  it('a LabRecorder that crashed during the run and is started again records the next run', async () => {
    await open()
    await page.use.startChecked()
    lab.reachable = false
    await pass(6000)
    page.use.stopSoon()
    await pass(5000)
    lab.reachable = true
    story.length = 0
    const next = page.use.startChecked()
    await pass(1000)
    expect([await next, story]).toEqual([true, ['check', 'start P02_2.xdf']])
  })

  it('a recording that writes nothing any more does not count as recorded', async () => {
    lab.running = { filename: 'alt.xdf', session_id: 2, file_seen: true }
    lab.grows = false
    await open()
    await pass(30000)
    expect(page.text).toContain(say('file_stuck'))
    expect([await page.use.startChecked(), story]).toEqual([false, []])
  })

  it('the window asks before it closes until the file is in the session', async () => {
    const asks = () => { const event = { preventDefault: vi.fn() }; browser.listeners.beforeunload(event); return event.preventDefault.mock.calls.length > 0 }
    await open()
    expect(asks()).toBe(false)
    await page.use.startChecked()
    expect(asks()).toBe(true)
    page.use.stopSoon()
    await pass(500)
    expect([page.use.phase, asks()]).toEqual(['stopping', true])
    await pass(30000)
    expect([page.use.phase, asks()]).toEqual(['idle', false])
  })

  it('a file that no longer grows, or never appeared, is told', async () => {
    await open()
    await page.use.startChecked()
    await pass(30000)
    expect(problems).toEqual([])
    lab.grows = false
    await pass(12000)
    expect(problems).toEqual([])
    await pass(9000)
    expect(problems).toEqual([say('file_stuck')])
    expect(page.text).toContain(say('file_stuck'))
    lab.grows = true
    await pass(3000)
    expect(page.node('lsl-problem')).toBeNull()
    await page.leave()

    Object.assign(lab, { running: null, seen: false, grows: false, size: null })
    await open()
    await page.use.startChecked()
    await pass(20)
    expect(problems.slice(1)).toEqual([say('file_not_seen')])
    await page.leave()

    Object.assign(lab, { running: null, seen: true, eeg: false, size: 812 })
    await open()
    await page.use.startChecked()
    await pass(120000)
    expect(page.node('lsl-problem'), 'pulse and markers alone reach the drive every two minutes').toBeNull()
    await pass(90000)
    expect(page.text).toContain(say('file_stuck'))
  })

  it('everything is checked again before each start', async () => {
    await open()
    await pass(40 * 60000)
    lab.ready = false
    expect(await page.use.startChecked()).toBe(false)
    await pass()
    expect(story).toEqual(['check'])
    expect(page.text).toContain(say('not_ready'))
    page.props.sessionId = 3
    await pass(10)
    expect(story).toEqual(['check', 'check'])
  })

  it('an EEG that has vanished needs a second click, for every start', async () => {
    await open()
    lab.eeg = false
    for (const file of ['P02_1.xdf', 'P02_2.xdf']) {
      story.length = 0
      expect(await page.use.startChecked()).toBe(false)
      await pass()
      expect(page.text).toContain(say('eeg_gone'))
      expect(await page.use.startChecked()).toBe(true)
      expect(story).toEqual(['check', 'check', `start ${file}`])
      page.use.stopSoon()
      await pass(3000)
    }
  })

  it('a lab that never had an EEG starts with the first click', async () => {
    lab.eeg = false
    await open()
    expect(await page.use.startChecked()).toBe(true)
  })

  it('a file still in use is imported a little later, another refusal is shown at once', async () => {
    let busy = 4
    server.answer = ({ data }) => {
      imports.push(data)
      if (busy-- > 0) throw refused(400, { error_code: 'FILE_IN_USE', detail: 'The file is still being written.' })
      return { recording: { id: 1, metadata: { streams: [] } } }
    }
    await open()
    await page.use.startChecked()
    page.use.stopSoon()
    await pass(9000)
    expect([imports.length, page.use.phase]).toEqual([4, 'importing'])
    await pass(2000)
    expect([imports.length, page.use.phase]).toEqual([5, 'idle'])
    expect(page.text).toContain(say('imported'))

    server.answer = ({ data }) => {
      imports.push(data)
      throw refused(400, { error_code: 'NO_XDF', detail: 'Das ist keine XDF-Datei.' })
    }
    await page.use.startChecked()
    page.use.stopSoon()
    await pass(20000)
    expect(imports.length).toBe(6)
    expect(page.text).toContain('Das ist keine XDF-Datei.')
    server.answer = () => ({ recording: { id: 2, metadata: { streams: [] } } })
    await page.click(say('import_again'))
    await pass(10)
    expect(page.text).toContain(say('imported'))
  })
})

describe('the recording of the pulse', () => {
  let engine, down, streams

  beforeEach(async () => {
    engine = fakeEngine()
    down = false
    streams = []
    server = fakeServer(api, ({ url, data }) => {
      if (url === 'auth/state/') return { user: { is_admin: true } }
      if (url === 'modalities/') return [{ id: 4, identifier: 'HR' }]
      if (url === 'biosignal-streams/') {
        streams.push({ session: data.session, values: [], stopped: false })
        return { id: streams.length }
      }
      if (down) throw offline()
      const stream = streams[Number(url.split('/')[1]) - 1]
      if (url.endsWith('/stop/')) stream.stopped = true
      else stream.values.push(...data.map(sample => sample.value))
      return {}
    })
    await useAuth().refresh()
    page = await mountPage(PulseRecordingRow, { sessionId: 1, playlist: 'Wörter' })
    await pass(10)
  })
  const beat = async (bpm) => {
    engine.say('/ws/heartrate', { bpm })
    await pass(1000)
  }

  it('a new start waits until the old recording has its tail and its end', async () => {
    expect(await page.use.start()).toBe(true)
    await beat(61)
    page.use.stop()
    await pass()
    expect(streams[0].values, 'whoever closes the window now loses only the tail').toEqual([61])
    await beat(62)
    const next = page.use.start()
    await pass(200)
    expect(streams).toHaveLength(1)
    await pass(2000)
    expect(await next).toBe(true)
    await beat(63)
    await pass(10000)
    expect(streams).toEqual([{ session: 1, values: [61, 62], stopped: true }, { session: 1, values: [63], stopped: false }])
    expect(page.use.isRecording).toBe(true)
  })

  it('a start is refused while the old values cannot be stored, and nothing of them is lost', async () => {
    await page.use.start()
    await beat(61)
    down = true
    page.use.stop()
    const next = page.use.start()
    await pass(10100)
    expect(await next).toBe(false)
    expect(page.text).toContain(t('plan.pulse.still_saving'))
    down = false
    await pass(5000)
    expect(streams).toEqual([{ session: 1, values: [61], stopped: true }])
    expect(page.node('pulse-saved').props.class).toContain('note-success')
  })

  it('a recording without a single value is no success', async () => {
    await page.use.start()
    page.use.stop()
    await pass(3000)
    expect(streams[0].stopped).toBe(true)
    expect(page.node('pulse-saved').props.class).toContain('note-warning')
    expect(page.text).toContain(t('views.biosignal.nothing_saved'))
  })
})
