import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import api from '@/services/api'
import { isHeldAwake } from '@/composables/useIdleLogout'
import { nowEpochMs } from '@/services/engineApi'
import StandardAddonBlock from '@/components/domain/runner/StandardAddonBlock.vue'
import { fakeBrowser, fakeEngine, fakeServer, mountPage, offline, pass, refused, restore, t } from '../mountPage.js'

const results = vi.hoisted(() => [])
vi.mock('@/components/domain/addons/AddonFrame.vue', () => ({
  default: {
    __name: 'AddonFrame',
    props: ['title'],
    emits: ['save', 'complete', 'trigger', 'next', 'error', 'stalled', 'recovered'],
    setup (props, { expose }) {
      expose({ sendTriggerResult: (id, result) => results.push([props.title, id, result.ok]), restart () {}, requestFullscreen () {} })
      return () => null
    }
  }
}))

let browser, server, engine, page, down, stored, events, blocks

beforeEach(() => {
  vi.useFakeTimers()
  browser = fakeBrowser()
  engine = fakeEngine()
  results.length = 0
  down = false
  stored = {}
  events = []
  blocks = {}
  let runs = 0
  server = fakeServer(api, ({ url, data }) => {
    if (url.endsWith('/saved_metadata/')) return {}
    if (down) throw offline()
    if (url.endsWith('/save_metadata/')) {
      for (const { definition_id: id, value } of data.values) stored[`${data.component_id}:${id}`] = value
    }
    if (url.endsWith('/addon-events/')) {
      const run = data.run_id || ++runs
      events.push(...data.events.map(event => `${data.component_id} ${event.kind} ${event.sequence} ${event.status}`))
      if (data.finish) events.push(`${data.component_id} ${data.finish}`)
      return { run_id: run }
    }
    return {}
  })
})
afterEach(async () => {
  if (page) await page.leave()
  page = null
  restore()
})

const parameters = (triggers = [{ code: '11' }]) => ({
  html: '<html></html>', outputs_map: { hits: 1, _completed_at: 99, _duration_s: 98 },
  manifest: { name: 'x', triggers, outputs: [{ key: 'hits', type: 'integer' }] }
})
const open = async (names, options) => {
  const Pages = {
    props: ['now'],
    render () {
      return names.map((name, index) => h(StandardAddonBlock, {
        ref: (block) => { blocks[name] = block }, componentName: name, componentId: index + 1, sessionId: 1, form: { group_id: 5 },
        parameters: parameters(options), active: this.now === index
      }))
    }
  }
  page = await mountPage(Pages, { now: 0 })
  await pass(20)
}
const task = (name) => page.parts('AddonFrame').find(part => part.props.title === name)
const done = (name, hits) => task(name).emit('complete', { values: { hits }, duration_s: 3 })
const problemOf = async (name) => {
  const answer = blocks[name].submit().then(() => '', error => error.message)
  await pass(10)
  return answer
}

describe('tasks in the session', () => {
  it('two in a row both send their markers, and the second keeps the connection', async () => {
    await open(['Oddball', 'Go'])
    vi.setSystemTime(Date.now() + 3600000)
    task('Oddball').emit('trigger', { id: 1, code: '11', label: 'tone' })
    await pass(20)
    const [{ client_time: time }] = server.of('addon-events')[0].data.events
    expect(Math.abs(Date.parse(time) - nowEpochMs()), 'the clock of the presentation markers').toBeLessThan(1000)
    done('Oddball', 5)
    expect(await problemOf('Oddball')).toBe('')
    page.props.now = 1
    await pass(20)
    task('Go').emit('trigger', { id: 1, code: '11', label: 'go' })
    await pass(5000)
    task('Go').emit('trigger', { id: 2, code: '11', label: 'no go' })
    await pass(20)
    expect(engine.markers.map(marker => marker.description)).toEqual(['tone', 'go', 'no go'])
    expect(results).toEqual([['Oddball', 1, true], ['Go', 1, true], ['Go', 2, true]])
    expect(events).toEqual(['1 trigger 1 confirmed', '1 event 2 ', '1 COMPLETED', '2 trigger 1 confirmed', '2 trigger 2 confirmed'])
    await page.leave()
    await pass(20)
    expect(engine.to('/ws')).toEqual([])
    expect(events.slice(5)).toEqual(['2 event 3 ', '2 STOPPED'])
  })

  it('a finished task does not start again when its page opens before the server has said that it is finished', async () => {
    const answer = server.answer
    server.answer = async (call) => {
      if (!call.url.endsWith('/saved_metadata/')) return answer(call)
      await new Promise(resolve => setTimeout(resolve, 300))
      return { 99: '2026-12-28 10:00:00' }
    }
    await open(['Oddball', 'Go'])
    page.props.now = 1
    await pass(500)
    expect([task('Go'), page.text.includes(t('addons.runner.run_again'))]).toEqual([undefined, true])
  })

  it('a task left and opened again while its results are being saved still sends its markers', async () => {
    await open(['Oddball', 'Go'])
    const answer = server.answer
    server.answer = async (call) => {
      if (call.url.endsWith('/save_metadata/')) await new Promise(resolve => setTimeout(resolve, 2000))
      return answer(call)
    }
    task('Oddball').emit('trigger', { id: 1, code: '11', label: 'tone' })
    task('Oddball').emit('save', { values: { hits: 1 } })
    await pass(20)
    page.props.now = 1
    await pass(500)
    page.props.now = 0
    await pass(5000)
    task('Oddball').emit('trigger', { id: 2, code: '11', label: 'again' })
    await pass(20)
    expect(engine.markers.map(marker => marker.description)).toEqual(['tone', 'again'])
    expect(events).toEqual(['1 trigger 1 confirmed', '1 event 2 ', '1 STOPPED', '1 trigger 1 confirmed'])
  })

  it('a task finished while the server is away counts as done once its results are stored', async () => {
    await open(['Oddball'])
    down = true
    done('Oddball', 7)
    await pass(20)
    expect(page.text).toContain(t('addons.runner.save_failed'))
    expect(await problemOf('Oddball')).toBe('add-on results not saved')
    expect(browser.asksOnClose()).toBe(true)
    down = false
    expect(await problemOf('Oddball')).toBe('')
    expect(browser.asksOnClose()).toBe(false)
    expect(stored).toMatchObject({ '1:1': '7', '1:98': '3' })
    expect(stored['1:99']).toMatch(/^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$/)
    expect(page.text).toContain(t('addons.runner.completed'))
  })

  it('the open results are sent again by themselves, and newer ones win over them', async () => {
    await open(['Oddball'])
    const answer = server.answer
    server.answer = async (call) => {
      if (!call.url.endsWith('/save_metadata/')) return answer(call)
      await new Promise(resolve => setTimeout(resolve, 500))
      throw offline()
    }
    task('Oddball').emit('save', { values: { hits: 1 } })
    await pass(1000)
    expect(server.of('save_metadata')).toHaveLength(1)
    task('Oddball').emit('save', { values: { hits: 2 } })
    await pass(2000)
    expect(page.text).toContain(t('addons.runner.save_failed'))
    server.answer = answer
    await pass(6000)
    expect(stored['1:1']).toBe('2')
    expect(page.text).not.toContain(t('addons.runner.save_failed'))
    expect(await problemOf('Oddball')).toBe('add-on not completed')
  })

  it('the marker log is sent again until it is stored, but not after a refusal', async () => {
    const answer = server.answer
    const refuseLog = (error) => {
      server.answer = (call) => {
        if (call.url.endsWith('/addon-events/')) throw error
        return answer(call)
      }
    }
    refuseLog(offline())
    await open(['Oddball'])
    task('Oddball').emit('trigger', { id: 1, code: '11', label: 'tone' })
    await pass(20)
    done('Oddball', 5)
    await pass(12000)
    expect([stored['1:1'], events]).toEqual(['5', []])
    expect(page.text).toContain(t('addons.runner.log_failed'))
    server.answer = answer
    await pass(6000)
    expect(events).toEqual(['1 trigger 1 confirmed', '1 event 2 ', '1 COMPLETED'])
    expect(page.text).not.toContain(t('addons.runner.log_failed'))
    await page.leave()

    refuseLog(refused(404))
    await open(['Oddball'])
    task('Oddball').emit('trigger', { id: 1, code: '11', label: 'tone' })
    await pass(20)
    const calls = server.of('addon-events').length
    await pass(60000)
    expect(server.of('addon-events')).toHaveLength(calls)
  })

  it('keep the login while they run and let it go afterwards', async () => {
    await open(['Oddball'], [])
    expect(isHeldAwake()).toBe(true)
    done('Oddball', 5)
    await pass(20)
    expect(isHeldAwake()).toBe(false)
  })
})
