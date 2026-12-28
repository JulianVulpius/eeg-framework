import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { askBeforeLeaving, hasUnsaved, useLeaveQuestion } from '@/composables/useUnsaved'
import SessionControlView from '@/views/sessions/SessionControlView.vue'
import { fakeBrowser, fakeEngine, fakeServer, fire, mountPage, offline, pass, restore, t, textOf } from '../mountPage.js'

const recordings = vi.hoisted(() => ({ start: null, stop: null }))
vi.mock('@/components/domain/presentation/RecordingPlanCard.vue', () => ({
  default: {
    inheritAttrs: false,
    setup (_props, { expose }) {
      expose({ start: () => recordings.start(), stop: () => recordings.stop() })
      return () => null
    }
  }
}))

const ROLES = { start: 30, end: 31, transition_start: 32, transition_end: 33, pause_start: 34, pause_end: 35 }
const CODES = { 30: '1', 31: '2', 32: '3', 33: '4', 34: '5', 35: '6', 36: '9' }
const STIMULI = [
  { id: 1, name: 'A', type: 'CUSTOM', description: 'eins', duration: 1, trigger_code: '' },
  { id: 2, name: 'B', type: 'CUSTOM', description: 'zwei', duration: 1, trigger_code: '77' },
  { id: 3, name: 'C', type: 'CUSTOM', description: 'drei', duration: 1, trigger_code: '' },
  { id: 4, name: 'Film', type: 'VIDEO', file: '/media/film.mp4', duration: 2 },
  { id: 5, name: 'Bild', type: 'IMAGE', file: '/media/bild.png', duration: 1 }
]
const ONE_FRAME_MS = 17
const FLOW = { shuffle: false, blackscreen: false, pauseEnabled: true, autoTransition: false, photodiode: false, transitionTimeS: 0.2 }

let server, engine, browser, page, plan, saved

beforeEach(async () => {
  vi.useFakeTimers()
  vi.spyOn(console, 'error').mockImplementation(() => {})
  browser = fakeBrowser()
  engine = fakeEngine()
  recordings.start = vi.fn(async () => ({ ok: true }))
  recordings.stop = vi.fn()
  plan = { playlist: 10, flow: FLOW }
  saved = { run: null, events: [], finish: [] }
  const lists = {
    'playlists/': [{ id: 10, name: 'Wörter', stimuli: [1, 2, 3] }, { id: 11, name: 'Filme', stimuli: [4, 5] }],
    'triggers/groups/': [{ id: 20, name: 'Marker', triggers: Object.keys(CODES).map(Number), default_roles: ROLES }],
    'triggers/definitions/': Object.entries(CODES).map(([id, code]) => ({ id: Number(id), name: `T${id}`, trigger_character: code })),
    'triggers/hotkeys/': [{ id: 1, group: 20, definition: 36, key_code: 'k' }],
    'stimuli/': STIMULI,
    'sessions/': [{ id: 1, subject_identifier: 'P01' }, { id: 2, subject_identifier: 'P02' }],
    'category/playlist/': [],
    'category/trigger-group/': []
  }
  server = fakeServer(api, ({ url, data }) => {
    if (lists[url]) return lists[url]
    if (url === 'auth/state/') return { user: { is_admin: true } }
    if (url.endsWith('/presentation/')) {
      return { planned: [{ component_id: 5, repeat: 1, trigger_group: 20, shown: false, name: 'Teil 1', ...plan }], last: null }
    }
    if (url === 'presentation-runs/') { saved.run = data; return { id: 77 } }
    if (url.endsWith('/events/')) saved.events.push(...data)
    if (url.endsWith('/finish/')) saved.finish.push(data.status)
    return {}
  })
  await useAuth().refresh()
})
afterEach(async () => {
  if (page) await page.leave()
  page = null
  vi.restoreAllMocks()
  restore()
})

const open = async (session = 1) => {
  page = await mountPage(SessionControlView, {}, { path: `/sessions/control?sessionId=${session}` })
  await pass(20)
}
const NEXT = t('views.session_control.next_stimulus')
const startButton = () => page.nodes(node => node.props.class?.includes?.('desk-bar'))[0].children.find(node => node.type === 'button')
const start = async () => {
  await page.click(startButton())
  await pass(100)
}
const check = (key) => page.nodes(node => node.props['data-check'] === key)[0]
const labelOf = (key) => page.parts('PreflightCard')[0].props.checks.find(entry => entry.key === key).label
const markers = () => engine.markers.map(marker => `${marker.trigger_value} ${marker.description}`)
const media = () => page.nodes(node => ['video', 'audio'].includes(node.type))[0]
const warnings = () => page.parts('SessionControlView')[0].setupState.logs.filter(log => log.isWarning).map(log => log.msg)

describe('before the start', () => {
  it('a plan that does not load keeps the start locked until it is there', async () => {
    const answer = server.answer
    server.answer = (call) => {
      if (call.url.endsWith('/presentation/')) throw offline()
      return answer(call)
    }
    await open()
    expect(labelOf('session')).toBe(t('views.session_control.preflight_plan_failed'))
    page.parts('BaseSearchSelect').find(part => part.props.inputId === 'control-playlist').emit('update:modelValue', 10)
    await pass(20)
    expect(startButton().props.disabled).toBe(true)
    await start()
    expect(saved.run).toBeNull()

    server.answer = answer
    await page.click(check('session'))
    await pass(20)
    expect(labelOf('session')).toBe(t('views.session_control.preflight_session'))
    await start()
    expect(saved.run).toMatchObject({ session: 1, component_id: 5, repeat: 1, playlist: 10, trigger_group: 20 })
    expect(saved.run.settings).toMatchObject(FLOW)
  })

  it('the start waits while the plan of another session is still on its way', async () => {
    await open()
    const answer = server.answer
    server.answer = async (call) => {
      if (call.url.endsWith('/presentation/')) await new Promise(resolve => setTimeout(resolve, 4000))
      return answer(call)
    }
    plan = { playlist: 10, flow: { ...FLOW, shuffle: true } }
    page.parts('BaseSearchSelect').find(part => part.props.inputId === 'control-session').emit('update:modelValue', 2)
    await pass(3000)
    expect(startButton().props.disabled).toBe(true)
    await pass(1100)
    await start()
    expect(saved.run).toMatchObject({ session: 2, component_id: 5 })
    expect(saved.run.settings.shuffle).toBe(true)
    expect(engine.markers[0].description).toBe(`Start: ${saved.run.settings.stimuli[0].name}`)
  })

  it('typing another session drops the old one, and the start waits for a choice', async () => {
    await open()
    expect(startButton().props.disabled).toBe(false)
    const field = page.node(node => node.props.id === 'control-session')
    await fire(field, 'click')
    field.value = 'P02'
    await fire(field, 'input', { data: 'P02' })
    await pass(20)
    expect(startButton().props.disabled).toBe(true)
    expect(labelOf('session')).toBe(t('views.session_control.preflight_session_todo'))
    const choose = (id) => page.parts('BaseSearchSelect').find(part => part.props.inputId === 'control-session').emit('update:modelValue', id)
    choose(null)
    await pass(20)
    expect(startButton().props.disabled).toBe(false)
    choose(2)
    await pass(20)
    await start()
    expect(saved.run).toMatchObject({ session: 2 })
  })

  it('a film that cannot be loaded is named and keeps the start locked', async () => {
    browser.broken.add('/media/film.mp4')
    plan.playlist = 11
    await open()
    expect(labelOf('media')).toBe(t('views.session_control.preflight_media_failed', { names: 'Film' }))
    expect(startButton().props.disabled).toBe(true)
    browser.broken.clear()
    await page.click(check('media'))
    await pass(20)
    expect(labelOf('media')).toBe(t('views.session_control.preflight_media', { loaded: 2, total: 2 }))
    expect(startButton().props.disabled).toBe(false)
  })

  it('a time between the stimuli that is no number keeps the start locked, or the run would have no transition markers', async () => {
    plan.flow = { ...FLOW, autoTransition: true }
    await open()
    await page.click(t('desk.options'))
    await page.click(t('presentation_flow.change'))
    const time = () => page.node(node => node.props.id === 'transition-time')
    const type = async (text) => {
      await fire(time(), 'input', { target: { value: text } })
      await pass()
    }
    for (const text of ['0,2 s', '', '-1']) {
      await type(text)
      expect([text, startButton().props.disabled]).toEqual([text, true])
      expect(labelOf('transition')).toContain(t('views.session_control.transition_time'))
    }
    await type('0,5')
    expect(textOf(page.node('transition-fills'))).toBe(t('views.session_control.transition_fills', { seconds: '1' }))
    await type('0,3')
    expect(page.node('transition-fills')).toBeNull()
    await start()
    expect(saved.run.settings.transitionTimeS).toBe(0.3)
    expect(check('transition')).toBeUndefined()
  })
})

describe('a film that does not play', () => {
  beforeEach(async () => {
    plan.playlist = 11
    await open()
    await start()
  })
  const failed = () => t('views.session_control.log_media_failed', { name: 'Film' })

  it('is told after three seconds, sends no marker, and the next stimulus goes on', async () => {
    await pass(2800)
    expect([warnings(), page.button(NEXT)]).toEqual([[], null])
    await pass(200)
    expect(warnings()).toEqual([failed()])
    expect(page.node('control-state').props.class).toContain('is-error')
    expect(page.text).toContain(t('views.session_control.state_media_failed', { name: 'Film' }))
    expect(markers()).toEqual([])
    await page.click(NEXT)
    await pass(100)
    expect(markers()).toEqual(['1 Start: Bild'])
    await pass(2500)
    expect(markers()).toEqual(['1 Start: Bild', '2 End: Bild (Playlist End)'])
    expect(saved.finish).toEqual(['COMPLETED'])
    expect(saved.events.map(event => event.message)).toContain(failed())
  })

  it('is told at once when the browser gives up', async () => {
    await fire(media(), 'error')
    await pass(20)
    expect(warnings()).toEqual([failed()])
    expect(page.button(NEXT).props.disabled).toBe(false)
  })

  it('and breaks off with automatic transitions does not stop the run', async () => {
    await page.leave()
    plan.flow = { ...FLOW, autoTransition: true }
    engine.markers.length = 0
    await open()
    await start()
    await fire(media(), 'playing')
    media().currentTime = 1
    await pass(300)
    await fire(media(), 'error')
    await pass(20)
    await page.click(NEXT)
    await pass(200)
    expect(markers().slice(-2)).toEqual(['2 End: Film', '1 Start: Bild'])
  })

  it('counts from the moment it really plays', async () => {
    await pass(1500)
    expect(markers()).toEqual([])
    await fire(media(), 'playing')
    await pass(3000)
    expect([markers(), warnings()]).toEqual([['1 Start: Film'], []])
    media().currentTime = 2
    await pass(100)
    expect(markers()).toEqual(['1 Start: Film', '2 End: Film', '1 Start: Bild'])
  })
})

describe('the markers of a run', () => {
  it('carry the value of their role, own codes first, reach the log of the server in the same order, and the page names their session', async () => {
    plan.flow = { ...FLOW, autoTransition: true }
    await open()
    await start()
    await pass(1000)
    await page.click(t('actions.pause'))
    await pass(5000)
    await page.click(t('actions.resume'))
    await pass(5000)
    expect(markers()).toEqual([
      '1 Start: A', '4 Trans End: A', '3 Trans Start Next', '2 End: A',
      '77 Start: B', '5 Pause Start', '6 Pause End', '4 Trans End: B', '3 Trans Start Next', '2 End: B',
      '1 Start: C', '4 Trans End: C', '2 End: C (Playlist End)'])
    const logged = saved.events.filter(event => event.kind === 'trigger').sort((a, b) => a.sequence - b.sequence)
    const latest = [...new Map(logged.map(event => [event.sequence, event])).values()]
    expect(latest.map(event => event.trigger_value)).toEqual(engine.markers.map(marker => marker.trigger_value))
    expect(latest.map(event => event.status)).toEqual(engine.markers.map(() => 'confirmed'))
    expect(latest.map(event => event.message)).toEqual(
      engine.markers.map(marker => t('views.session_control.log_trigger_sent', { code: marker.trigger_value, desc: marker.description })))
    expect(engine.markers.every(marker => marker.session_id === 1 && marker.run_id === 77)).toBe(true)
    expect(saved.finish).toEqual(['COMPLETED'])
    expect(recordings.stop).toHaveBeenCalledTimes(1)
    page.parts('BaseSearchSelect').find(part => part.props.inputId === 'control-session').emit('update:modelValue', 2)
    await pass(20)
    expect(page.text).toContain(t('views.session_control.completed_session', { subject: 'P01' }))
  })

  it('stop when the run is broken off, and the run is not stored as shown', async () => {
    await open()
    await start()
    await pass(300)
    await page.click(t('actions.stop'))
    await pass(5000)
    expect(markers()).toEqual(['1 Start: A'])
    expect(saved.finish).toEqual(['STOPPED'])
    expect(recordings.stop).toHaveBeenCalledTimes(1)
    const sentence = () => textOf(page.node('control-say'))
    expect(sentence()).toBe(t('views.session_control.say_stopped_in_report'))
    page.parts('SessionControlView')[0].setupState.playlist = 11
    await pass()
    expect(sentence()).toBe(t('views.session_control.say_ready', { n: 2, name: 'Film' }, 2))
  })

  it('stay on the screen when the run could not be created, until somebody lets them go', async () => {
    plan.flow = { ...FLOW, autoTransition: true }
    await open()
    const answer = server.answer
    server.answer = (call) => {
      if (call.url === 'presentation-runs/') throw offline()
      return answer(call)
    }
    await start()
    await pass(9000)
    const entries = () => page.parts('SessionControlView')[0].setupState.logs.length
    expect([page.text.includes(t('views.session_control.state_not_saved')), hasUnsaved()]).toEqual([true, true])
    await page.click(t('views.session_control.btn_again'))
    expect(entries()).toBeGreaterThan(0)
    useLeaveQuestion().stay()
    const { log } = page.parts('SessionControlView')[0].setupState
    Object.assign(document, { body: { appendChild () {} }, createElement: () => ({ click () {}, remove () {} }) })
    log.exportCsv()
    expect(hasUnsaved(), 'saved by hand').toBe(false)
    log.add('Marker')
    await page.click(t('views.session_control.btn_again'))
    useLeaveQuestion().discard()
    await pass(10)
    expect([entries(), hasUnsaved()]).toEqual([0, false])
  })

  it('go out after the second frame of the window with the picture, and the page around it is redrawn later', async () => {
    const frames = []
    const paint = async () => { frames.splice(0).forEach(run => run(performance.now())); await pass() }
    const popup = {
      document: {
        documentElement: {}, head: { querySelector: () => null, replaceChildren () {} }, body: { append () {} }, addEventListener () {},
        removeEventListener () {}
      },
      performance, setTimeout: vi.fn((run, ms) => setTimeout(run, ms)), clearTimeout: (id) => clearTimeout(id),
      requestAnimationFrame: (run) => frames.push(run), cancelAnimationFrame () {}, addEventListener () {}, close () {}
    }
    const framesOfTheOtherWindow = vi.fn()
    const progress = () => page.parts('StimulusStrip')[0].props.progress
    vi.stubGlobal('open', () => popup)
    await open()
    await page.click(page.node('participant-toggle'))
    vi.stubGlobal('requestAnimationFrame', framesOfTheOtherWindow)
    await start()
    expect(markers()).toEqual([])
    await paint()
    expect(markers()).toEqual([])
    await paint()
    expect(markers()).toEqual(['1 Start: A'])
    await pass(ONE_FRAME_MS)
    expect(progress()).toBeNull()
    await pass(100)
    expect(progress()).toMatchObject({ index: 0 })
    expect(popup.setTimeout).toHaveBeenCalledTimes(1)
    expect(framesOfTheOtherWindow).not.toHaveBeenCalled()
  })

  it('of a stimulus lie as far apart as its duration, although the screen is a little fast and the code runs late', async () => {
    const frameMs = 20
    const codeRunsAfterMs = 2
    let ahead = 0
    vi.stubGlobal('requestAnimationFrame', (run) => setTimeout(() => {
      ahead += 0.01
      run(performance.now() - codeRunsAfterMs - ahead)
    }, frameMs))
    await open()
    await start()
    await pass(1200)
    const [begun, ended] = engine.markers
    expect([begun.description, ended.description, ended.client_ts - begun.client_ts]).toEqual(['Start: A', 'End: A', 1000])
  })

  it('go out before anything is written into the log', async () => {
    await open()
    const logged = []
    engine.onMarker = (marker) => {
      const newest = page.parts('SessionControlView')[0].setupState.logs[0]?.msg || ''
      logged.push(newest.includes(marker.description))
    }
    await start()
    await pass(1200)
    expect(logged).toEqual([false, false, false])
  })

  it('of a free key go out only while a stimulus is on', async () => {
    browser.stored.set('eeg.desk.presentation', '["markers"]')
    await open()
    page.parts('HotkeysCard')[0].emit('update:enabled', true)
    const press = async (key, target = {}) => {
      browser.listeners.keydown({ key, target, preventDefault () {} })
      await pass(20)
    }
    await press('k')
    await start()
    await press('K')
    await press('x')
    await press('k', { tagName: 'INPUT' })
    await page.click(t('actions.pause'))
    await press('k')
    expect(markers()).toEqual(['1 Start: A', '9 Manual: T36', '5 Pause Start'])
  })

  it('that never reached the engine are stored as not sent', async () => {
    await open()
    await start()
    engine.drop()
    await pass(1200)
    expect(warnings()).toContain(t('views.session_control.log_engine_lost'))
    await page.click(t('actions.stop'))
    await pass(3000)
    const stored = Object.fromEntries(saved.events.filter(event => event.kind === 'trigger').map(event => [event.message, event.status]))
    const text = (code, desc) => t('views.session_control.log_trigger_sent', { code, desc })
    expect(stored).toEqual({
      [text('1', 'Start: A')]: 'confirmed', [text('2', 'End: A')]: 'not_sent', [text('77', 'Start: B')]: 'not_sent'
    })
  })
})

describe('during a run', () => {
  it('a pause keeps the next stimulus away', async () => {
    plan.flow = { ...FLOW, blackscreen: true }
    await open()
    await start()
    await pass(1200)
    expect(markers()).toEqual(['1 Start: A', '2 End: A'])
    await page.click(t('actions.pause'))
    expect(page.button(NEXT).props.disabled).toBe(true)
    await fire(page.button(NEXT), 'click')
    await pass(500)
    expect(markers().slice(2)).toEqual(['5 Pause Start'])
    await page.click(t('actions.resume'))
    await page.click(NEXT)
    await pass(100)
    expect(markers().slice(3)).toEqual(['6 Pause End', '77 Start: B'])
  })

  it('leaving the page is asked about and ends the recordings and the run', async () => {
    await open()
    await start()
    expect(hasUnsaved()).toBe(true)
    askBeforeLeaving()
    await page.leave()
    page = null
    expect(recordings.stop).toHaveBeenCalledTimes(1)
    await pass(3000)
    expect(saved.finish).toEqual(['STOPPED'])
    expect(hasUnsaved()).toBe(false)
  })

  it('leaving while the recordings still start is asked about as well, and no run goes on without the page', async () => {
    let recordingsStarted
    recordings.start = () => new Promise(resolve => { recordingsStarted = () => resolve({ ok: true }) })
    await open()
    await page.click(startButton())
    expect(hasUnsaved()).toBe(true)
    await page.leave()
    page = null
    recordingsStarted()
    await pass(5000)
    expect([saved.finish, markers()]).toEqual([['STOPPED'], []])
  })
})
