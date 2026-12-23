import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createSSRApp, h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { createI18n } from 'vue-i18n'
import PanelDock from '@/components/ui/PanelDock.vue'
import PreflightCard from '@/components/domain/presentation/PreflightCard.vue'
import StimulusStage from '@/components/domain/presentation/StimulusStage.vue'
import StimulusStrip from '@/components/domain/presentation/StimulusStrip.vue'
import { useStageWindow } from '@/composables/useStageWindow'
import { isPulseStream } from '@/composables/useLiveSignals'
import { loadChoice, loadPanels, saveChoice, savePanels } from '@/utils/desk'
import { addPoint, niceStep, pulsePaths, pulseSpan, pulseStats, recentPoints, sparkline, valueAxis } from '@/utils/pulse'
import { createLiveBuffer } from '@/utils/lsl'
import de from '@/locales/de.json'

async function render (component, props, slots) {
  const app = createSSRApp({ render: () => h(component, props, slots) })
  app.use(createI18n({ legacy: false, locale: 'de', messages: { de }, missingWarn: false, fallbackWarn: false }))
  return renderToString(app)
}
const memory = () => {
  const data = new Map()
  return { getItem: (key) => (data.has(key) ? data.get(key) : null), setItem: (key, value) => data.set(key, String(value)), removeItem: (key) => data.delete(key) }
}

beforeEach(() => vi.stubGlobal('localStorage', memory()))
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks() })

describe('the panels beside the stage', () => {
  const panels = [{ id: 'record', icon: 'record', label: 'Aufnahme', keep: true }, { id: 'log', icon: 'text', label: 'Protokoll' }, { id: 'options', icon: 'sliders', label: 'Optionen' }]
  const slots = { record: () => 'Inhalt R', log: () => 'Inhalt L', options: () => 'Inhalt O' }
  const dock = () => render(PanelDock, { name: 'probe', panels, defaults: ['record'] }, slots)
  const pressed = (html) => [...html.matchAll(/aria-pressed="(\w+)" data-tour="dock-(\w+)"/g)].filter(m => m[1] === 'true').map(m => m[2])

  it('start with few and open what this browser had open; a closed one is not built, except the one that records', async () => {
    const html = await dock()
    expect(pressed(html)).toEqual(['record'])
    expect(html).toContain('Alles öffnen')
    expect(html).not.toContain('Inhalt L')
    savePanels('probe', ['log', 'options'])
    const later = await dock()
    expect(pressed(later)).toEqual(['log', 'options'])
    expect(later).toContain('Inhalt L')
    expect(later).toContain('Inhalt R')
    savePanels('probe', ['record', 'log', 'options'])
    expect(await dock()).toContain('Alles schließen')
  })

  it('storage that is broken or blocked falls back to the defaults', () => {
    localStorage.setItem('eeg.desk.x', '{kaputt')
    expect(loadPanels('x', ['a'])).toEqual(['a'])
    savePanels('x', ['b'])
    expect(loadPanels('x', ['a'])).toEqual(['b'])
    vi.stubGlobal('localStorage', { getItem: () => { throw new Error('blocked') }, setItem: () => { throw new Error('blocked') } })
    expect(loadPanels('x', ['a'])).toEqual(['a'])
    expect(() => savePanels('x', [])).not.toThrow()
    expect(loadChoice('x', 1)).toBeNull()
  })

  it('remembers the marker group of each playlist on its own', () => {
    saveChoice('marker-groups', 4, 9)
    saveChoice('marker-groups', 5, 2)
    expect(loadChoice('marker-groups', 4)).toBe(9)
    saveChoice('marker-groups', 4, null)
    expect(loadChoice('marker-groups', 4)).toBeNull()
    expect(loadChoice('marker-groups', 5)).toBe(2)
  })
})

describe('stage and film strip', () => {
  const items = [
    { name: 'Bild', type: 'IMAGE', file: '/a.png', duration: 2 }, { name: 'Text', type: 'CUSTOM', description: 'Hallo', duration: 90 },
    { name: 'Ton traurig', type: 'AUDIO', file: '/a.wav', isUntimed: true, duration: 0 }
  ]

  it('the participant never reads the name of a sound, and the black screen is empty', async () => {
    const sound = await render(StimulusStage, { item: items[2], index: 2 })
    expect(sound).toContain('<audio')
    expect(sound).not.toContain('traurig')
    expect(await render(StimulusStage, { item: items[2], index: 2, blank: true })).not.toContain('<audio')
    const picture = await render(StimulusStage, { item: items[0], index: 0, photodiode: true })
    expect(picture).toContain('src="/a.png"')
    expect(picture).toContain('photodiode-sync')
  })

  it('shows durations and marker codes, and where the presentation is', async () => {
    const html = await render(StimulusStrip, { items, codes: ['1', '7', '1'] })
    expect(html).toContain('2 s')
    expect(html).toContain('1:30')
    expect(html).toContain(de.views.playlist.untimed)
    expect(html).not.toContain('strip-head')
    const running = await render(StimulusStrip, { items, codes: [], progress: { index: 1, key: 5, seconds: 90 }, paused: true })
    expect(running.match(/is-now/g)).toHaveLength(1)
    expect(running).toMatch(/title="Text" aria-current="step"/)
    expect(running).toMatch(/is-paused[^>]*animation-duration:90s/)
  })

  it('a line of the pre-check that can be solved is a button, the others are not', async () => {
    const html = await render(PreflightCard, { checks: [{ key: 'playlist', go: '#control-playlist', todo: true, label: 'Playlist wählen' }, { key: 'engine', label: 'Engine' }] })
    expect(html).toMatch(/<button[^>]*data-check="playlist"/)
    expect(html).toMatch(/<div[^>]*data-check="engine"/)
  })
})

describe('the window of the participant', () => {
  const place = (name) => ({ name, append (node) { node.at = name } })
  const fakeWindow = (shift = 0) => {
    const listeners = {}
    const seen = {}
    const jobs = new Map()
    let id = 0
    const title = { textContent: '' }
    return {
      jobs, listeners, seen, closed: false,
      document: {
        title: '', body: place('fenster'), documentElement: { lang: '', requestFullscreen: async () => {} }, visibilityState: 'visible',
        head: { querySelector: () => title, replaceChildren: () => {}, append: () => {} }, querySelectorAll: () => [], importNode: node => node,
        addEventListener: (name, run) => { seen[name] = run }
      },
      performance: { now: () => performance.now() - shift },
      requestAnimationFrame: (run) => { jobs.set(++id, run); return id },
      cancelAnimationFrame: (handle) => jobs.delete(handle),
      setTimeout: (run) => { jobs.set(++id, run); return id },
      clearTimeout: (handle) => jobs.delete(handle),
      addEventListener: (name, run) => { listeners[name] = run },
      focus: () => {},
      close () { this.closed = true; listeners.pagehide?.() }
    }
  }
  const setup = (options = {}, other = fakeWindow(5000)) => {
    vi.spyOn(console, 'warn').mockImplementation(() => {})
    const main = fakeWindow()
    main.open = () => other
    vi.stubGlobal('window', main)
    vi.stubGlobal('document', main.document)
    const host = { value: { at: 'haupt' } }
    const stage = useStageWindow({ home: { value: place('haupt') }, host, title: () => 'Probandenfenster', ...options })
    return { stage, main, other, host }
  }
  const tick = (win, time) => { const runs = [...win.jobs.values()]; win.jobs.clear(); runs.forEach(run => run(time)) }

  it('takes the stage over and gives it back, without calling its own closing a loss', () => {
    const onLost = vi.fn()
    const { stage, other, host } = setup({ onLost })
    expect(stage.open()).toBe(true)
    expect(host.value.at).toBe('fenster')
    expect(other.document.title).toBe('Probandenfenster')
    stage.close()
    expect(host.value.at).toBe('haupt')
    expect(other.closed).toBe(true)
    expect(onLost).not.toHaveBeenCalled()
  })

  it('closed by hand during a run: picture, time of the film and the waiting frame come back to the main window', () => {
    const onLost = vi.fn()
    const moved = []
    const { stage, main, other, host } = setup({ onLost, beforeMove: () => 3.5, afterMove: (seconds) => moved.push(seconds) })
    stage.open()
    const run = vi.fn()
    stage.frame(run)
    stage.later(run, 100)
    expect([main.jobs.size, other.jobs.size]).toEqual([0, 2])
    other.listeners.pagehide()
    expect([main.jobs.size, other.jobs.size]).toEqual([2, 0])
    expect(host.value.at).toBe('haupt')
    expect(onLost).toHaveBeenCalledTimes(1)
    expect(moved).toEqual([3.5, 3.5])
    expect(stage.isOpen.value).toBe(false)
    tick(main, 10)
    expect(run).toHaveBeenCalledTimes(2)
  })

  it('uses the clock of the window that shows the picture, told in the time of the main window', () => {
    const { stage, other } = setup()
    stage.open()
    const run = vi.fn()
    stage.frame(run)
    tick(other, other.performance.now())
    expect(Math.abs(run.mock.calls[0][0] - performance.now())).toBeLessThan(20)
  })

  it('a covered window hands the clock over, so the run does not stand still, and takes it back', () => {
    const onHidden = vi.fn()
    const { stage, main, other } = setup({ onHidden })
    stage.open()
    stage.frame(() => {})
    other.document.visibilityState = 'hidden'
    other.seen.visibilitychange()
    expect([main.jobs.size, other.jobs.size]).toEqual([1, 0])
    other.document.visibilityState = 'visible'
    other.seen.visibilitychange()
    expect([main.jobs.size, other.jobs.size]).toEqual([0, 1])
    expect(onHidden.mock.calls).toEqual([[true], [false]])
  })

  it('a stopped run leaves no frame behind', () => {
    const { stage, main, other } = setup()
    const run = vi.fn()
    stage.cancel(stage.frame(run))
    expect(main.jobs.size).toBe(0)
    stage.open()
    stage.cancel(stage.frame(run))
    expect(other.jobs.size).toBe(0)
    expect(run).not.toHaveBeenCalled()
  })

  it('says when the browser blocks the window', () => {
    const { stage, host } = setup({}, null)
    expect(stage.open()).toBe(false)
    expect(stage.blocked.value).toBe(true)
    expect(stage.isOpen.value).toBe(false)
    expect(host.value.at).toBe('haupt')
  })
})

describe('the pulse as a picture', () => {
  const now = 1_000_000
  const at = (secondsAgo, v) => ({ t: now - secondsAgo * 1000, v })

  it('keeps two minutes and shows a shorter time at the beginning', () => {
    const points = []
    for (let s = 200; s >= 0; s--) addPoint(points, at(s, 70))
    expect(points[0].t).toBeGreaterThanOrEqual(now - 130_000)
    expect(recentPoints(points, now)).toHaveLength(121)
    expect(pulseSpan([], now)).toBe(30)
    expect(pulseSpan([at(20, 70)], now)).toBe(30)
    expect(pulseSpan([at(45, 70)], now)).toBe(60)
    expect(pulseSpan([at(500, 70)], now)).toBe(120)
  })

  it('has an axis with round numbers that always covers the values', () => {
    expect(pulseStats([at(2, 60), at(1, 80)])).toEqual({ mean: 70, low: 60, high: 80 })
    expect(pulseStats([])).toBeNull()
    expect(niceStep(7)).toBe(10)
    expect(niceStep(0.03)).toBeCloseTo(0.05)
    const axis = valueAxis([at(2, 64), at(1, 84)], 40)
    expect(axis.ticks.every(tick => tick % 10 === 0)).toBe(true)
    for (const values of [[64, 84], [55, 190], [0.1, 0.12], [3, 3]]) {
      const { low, high } = valueAxis(values.map((v, i) => at(i, v)))
      expect(low).toBeLessThanOrEqual(Math.min(...values))
      expect(high).toBeGreaterThanOrEqual(Math.max(...values))
    }
  })

  it('leaves a gap where nothing arrived, instead of drawing a straight line', () => {
    const { line, area } = pulsePaths([at(40, 70), at(39, 71), at(10, 72), at(9, 73)], { now, low: 50, high: 100, spanS: 60 })
    expect(line.match(/M/g)).toHaveLength(2)
    expect(area.match(/Z/g)).toHaveLength(2)
    expect(pulsePaths([], { now, low: 0, high: 1 })).toEqual({ line: '', area: '' })
  })

  it('draws the small picture of a fast signal from its live buffer', () => {
    const buffer = createLiveBuffer()
    expect(sparkline(buffer)).toBe('')
    buffer.push({ t: [0, 1, 2], min: [[0], [1], [0]], max: [[2], [3], [2]] })
    expect(sparkline(buffer)).toMatch(/^M0\.0 \d+\.\dL320\.0 .*L640\.0 /)
  })

  it('takes a chest strap over Bluetooth as pulse, but the watch only once', () => {
    expect(isPulseStream({ key: 'ble_heartrate', modality: 'HR' })).toBe(true)
    expect(isPulseStream({ key: 'smartwatch', modality: 'HR' })).toBe(false)
    expect(isPulseStream({ key: 'unicorn', modality: 'EEG' })).toBe(false)
    expect(isPulseStream(undefined)).toBe(false)
  })
})
