import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'
import api from '@/services/api'
import { nowEpochMs } from '@/services/engineApi'
import { usePresentationRun } from '@/composables/presentation/usePresentationRun'
import { useSignalRecorder } from '@/composables/signals/useSignalRecorder'
import { isHeldAwake } from '@/composables/useIdleLogout'
import { fakeBrowser, fakeServer, mountPage, offline, pass, refused, restore, t } from '../mountPage.js'

let browser, server
beforeEach(() => {
  vi.useFakeTimers()
  browser = fakeBrowser()
  server = fakeServer(api)
})
afterEach(restore)

const numbers = (from, to) => Array.from({ length: to - from + 1 }, (_, i) => from + i)

describe('the marker log of a presentation while the server stumbles', () => {
  let down, stored, ids, logs, run

  beforeEach(() => {
    down = false
    stored = []
    ids = 6
    logs = ref([])
    run = usePresentationRun(logs)
    server.answer = ({ url, data }) => {
      if (down) throw offline()
      if (url === 'presentation-runs/') return { id: ++ids }
      const [, id, what] = url.split('/')
      if (what === 'events') stored.push(...data.map(entry => ({ run: Number(id), ...entry })))
      else stored.push({ run: Number(id), finish: data.status })
      return {}
    }
  })

  const add = (msg, status = 'confirmed') => {
    logs.value.unshift({ msg, kind: 'trigger', code: '1', status, ...run.tagEntry() })
    return logs.value[0]
  }
  const story = (id) => stored.filter(entry => entry.run === id).map(entry => entry.finish || entry.message)

  it('1200 entries arrive once each with their own number, although one batch fails', async () => {
    const answer = server.answer
    let batches = 0
    server.answer = (call) => {
      if (call.url.endsWith('/events/') && ++batches === 2) throw offline()
      return answer(call)
    }
    expect(await run.startRun({ session: 1 })).toBe(7)
    for (const number of numbers(1, 1200)) add(`entry ${number}`)
    await pass(3000)
    expect(stored).toHaveLength(500)
    expect([run.unsyncedCount.value, run.syncError.value]).toEqual([700, t('errors.server_unreachable')])
    await pass(3000)
    expect([run.unsyncedCount.value, run.syncError.value]).toEqual([0, null])
    const sorted = [...stored].sort((a, b) => a.sequence - b.sequence)
    expect(sorted.map(entry => entry.sequence)).toEqual(numbers(1, 1200))
    expect(sorted.every(entry => entry.message === `entry ${entry.sequence}`)).toBe(true)
  })

  it('an entry confirmed while it is being sent is sent again before the run is closed', async () => {
    const answer = server.answer
    server.answer = async (call) => {
      if (call.url.endsWith('/events/')) await new Promise(resolve => setTimeout(resolve, 400))
      return answer(call)
    }
    await run.startRun({})
    const entry = add('Start: A', 'pending')
    run.finishRun('COMPLETED')
    await pass(1300)
    expect(server.of('events')).toHaveLength(1)
    entry.status = 'confirmed'
    run.markChanged(entry)
    await pass(10000)
    expect(stored.map(item => item.finish || [item.sequence, item.status])).toEqual([[1, 'pending'], [1, 'confirmed'], 'COMPLETED'])
    expect(run.unsyncedCount.value).toBe(0)
  })

  it('a run is not closed before its last entry is stored', async () => {
    await run.startRun({})
    add('Start: A')
    await pass(3000)
    down = true
    add('End: A')
    run.finishRun('STOPPED')
    await pass(3000)
    expect(server.of('finish')).toEqual([])
    expect([run.finishing.value, browser.asksOnClose()]).toEqual([true, true])
    down = false
    await pass(3000)
    expect(story(7)).toEqual(['Start: A', 'End: A', 'STOPPED'])
    expect([run.saving.value, run.syncError.value, browser.asksOnClose()]).toEqual([false, null, false])
  })

  it('the end of a run is tried every five seconds until it is stored, also while the next run goes on', async () => {
    await run.startRun({})
    add('old 1')
    down = true
    run.finishRun('COMPLETED')
    await pass(5000)
    expect([run.finishing.value, run.saving.value]).toEqual([false, true])
    const before = server.calls.length
    await pass(60000)
    expect(server.calls.length - before).toBe(12)

    down = false
    await run.resetRun()
    logs.value = []
    expect(await run.startRun({})).toBe(8)
    add('new 1')
    expect(run.saving.value).toBe(true)
    await pass(6000)
    expect(story(7)).toEqual(['old 1', 'COMPLETED'])
    expect(run.saving.value).toBe(false)
    run.finishRun('STOPPED')
    await pass(3000)
    expect(story(8)).toEqual(['new 1', 'STOPPED'])
    const all = server.calls.length
    await pass(60000)
    expect(server.calls.length).toBe(all)
  })

  it('a refusal of the server ends it, a lost login or the subject mode in another window does not', async () => {
    let refusal = refused(401)
    const answer = server.answer
    server.answer = (call) => {
      if (call.url.endsWith('/events/')) throw refusal
      return answer(call)
    }
    await run.startRun({})
    add('Start: A')
    run.finishRun('COMPLETED')
    await pass()
    expect(server.of('events'), 'the markers go out at once, not only with the end of the run').toHaveLength(1)
    await pass(20000)
    expect(run.saving.value).toBe(true)
    refusal = refused(403, { error_code: 'KIOSK_ACTIVE' })
    await pass(20000)
    expect(run.saving.value).toBe(true)
    refusal = refused(404)
    await pass(6000)
    expect(run.saving.value).toBe(false)
    const calls = server.calls.length
    await pass(60000)
    expect(server.calls.length).toBe(calls)
    expect(run.syncError.value).toBe(t('errors.not_found'))
  })
})

describe('the pulse recording while the server stumbles', () => {
  let down, sent, recorder, page

  beforeEach(async () => {
    down = false
    sent = []
    let id = 0
    server.answer = ({ url, data }) => {
      if (down) throw offline()
      if (url === 'biosignal-streams/') return { id: ++id }
      sent.push(url.endsWith('/stop/') ? 'stop' : data.map(sample => sample.value))
      return {}
    }
    page = await mountPage({ setup () { recorder = useSignalRecorder('test'); return () => null } })
    await recorder.start({ session: 1 })
  })
  const beat = (...values) => values.forEach(value => recorder.add({ bpm: value }, value))

  it('keeps the values in order and stores each one once', async () => {
    beat(61, 62)
    down = true
    await pass(5000)
    beat(63)
    expect([recorder.recording.sendError, recorder.recording.pending]).toEqual([true, 3])
    expect(await recorder.stop()).toEqual({ stopped: false, saved: 0 })
    expect(recorder.isRecording.value).toBe(true)
    beat(64)
    down = false
    await pass(5000)
    expect(sent.flat()).toEqual([61, 62, 63, 64])
    expect(await recorder.stop()).toEqual({ stopped: true, saved: 4 })
    expect(sent.at(-1)).toBe('stop')
    expect(recorder.isRecording.value).toBe(false)
  })

  it('gives the values the clock of the markers, also after Windows has set its clock', async () => {
    vi.setSystemTime(Date.now() + 3600000)
    beat(61)
    await recorder.stop()
    await recorder.start({ session: 1 })
    await recorder.stop()
    const started = server.calls.filter(call => call.url === 'biosignal-streams/').at(-1).data.started_at
    for (const time of [server.of('samples')[0].data[0].timestamp, started]) {
      expect(Math.abs(Date.parse(time) - nowEpochMs())).toBeLessThan(1000)
    }
  })

  it('goes on when only the end could not be stored', async () => {
    beat(70)
    const answer = server.answer
    server.answer = (call) => {
      if (call.url.endsWith('/stop/')) throw refused(500)
      return answer(call)
    }
    await expect(recorder.stop()).rejects.toThrow('500')
    beat(71)
    server.answer = answer
    expect(await recorder.stop()).toEqual({ stopped: true, saved: 2 })
    expect(sent).toEqual([[70], [71], 'stop'])
  })

  it.each([[400, 'samples'], [404, 'samples'], [403, 'stop']])('a refusal (%i for %s) ends it and says how many values are not stored', async (status, what) => {
    beat(70)
    await pass(5000)
    const answer = server.answer
    server.answer = (call) => {
      if (call.url.endsWith(`/${what}/`)) throw refused(status)
      return answer(call)
    }
    beat(71, 72)
    await pass(5000)
    const lost = what === 'samples' ? { refused: 2 } : {}
    expect(await recorder.stop()).toEqual({ stopped: true, saved: what === 'samples' ? 1 : 3, ...lost })
    expect([recorder.isRecording.value, browser.asksOnClose()]).toEqual([false, false])
  })

  it('nobody is signed out meanwhile, and leaving the page stores the open values with the time of the watch', async () => {
    beat(80)
    recorder.add({ bpm: 81, timestamp: 1767225600500 }, 81)
    expect(isHeldAwake()).toBe(true)
    await page.leave()
    expect([sent, isHeldAwake()]).toEqual([[[80, 81], 'stop'], false])
    expect(server.of('samples')[0].data.map(sample => sample.device_timestamp)).toEqual([undefined, 1767225600.5])
  })

  it('stores the open values and the end when the page is left, also once the server is back', async () => {
    beat(80, 81)
    down = true
    await page.leave()
    expect([sent, browser.asksOnClose()]).toEqual([[], true])
    down = false
    await pass(5000)
    expect([sent, browser.asksOnClose()]).toEqual([[[80, 81], 'stop'], false])
  })
})
