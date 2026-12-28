import { describe, expect, it } from 'vitest'
import { useFormatters } from '@/composables/useFormatters'
import i18n from '@/i18n'
import de from '@/locales/de.json'
import { csvCell } from '@/utils/files/csv'
import { preflightIcon, preflightState } from '@/utils/sessions/preflight'
import {
  buildLogCsv, buildPlaylistSchedule, findTriggerCodeConflicts, formatClock, stimulusStartCode, toTriggerEventPayload,
  triggerStatusText
} from '@/utils/sessions/presentation'
import { choosePlanned, emptyFlow, flowOf, flowSummary, isSameFlow, mixedOrder } from '@/utils/sessions/presentationFlow'
import { COMPONENT_KINDS, parameterOf, parameterReady } from '@/utils/studies/componentKinds'

i18n.global.locale.value = 'de'
const { formatDuration } = useFormatters()
const labels = { dependsOnClick: 'click', afterClick: (seconds) => `after ${seconds}s`, manual: 'manual' }
const t = (key) => key

describe('buildPlaylistSchedule', () => {
  const items = [
    { name: 'A', duration: 10 },
    { name: 'B', duration: 4 },
    { name: 'C', duration: 20 }
  ]

  it('adds up start and end times', () => {
    const { items: s, totalExpected } = buildPlaylistSchedule(items, { autoTransition: false, blackscreen: false, transitionTime: 0 }, formatDuration, labels)
    expect(s.map(i => i.startStr)).toEqual(['00:00:00', '00:00:10', '00:00:14'])
    expect(s.map(i => i.endStr)).toEqual(['00:00:10', '00:00:14', '00:00:34'])
    expect(totalExpected).toBe('00:00:34')
  })

  it('limits transitions to half of a short stimulus and warns', () => {
    const { items: s } = buildPlaylistSchedule(items, { autoTransition: true, blackscreen: false, transitionTime: 3 }, formatDuration, labels)
    expect(s[0].effectiveTransS).toBe(3)
    expect(s[1].effectiveTransS).toBe(2)
    expect(s[1].hasOverlapWarning).toBe(true)
    expect(s[0].hasOverlapWarning).toBe(false)
  })

  it('announces no transition start for the last stimulus, because none is sent', () => {
    const transitionStarts = (list) => buildPlaylistSchedule(
      list, { autoTransition: true, blackscreen: false, transitionTime: 3 }, formatDuration, labels).items.map(i => [i.transStartStr, i.endStr])
    const task = { name: 'Task', duration: null }
    expect(transitionStarts(items)).toEqual([['00:00:07', '00:00:10'], ['00:00:12', '00:00:14'], ['-', '00:00:34']])
    expect(transitionStarts([task, items[0]])).toEqual([['after 0s', 'after 3s'], ['-', 'click']])
    expect(transitionStarts([task])).toEqual([['-', 'after 0s']])
  })

  it('ignores transitions in blackscreen mode', () => {
    const { items: s } = buildPlaylistSchedule(items, { autoTransition: true, blackscreen: true, transitionTime: 3 }, formatDuration, labels)
    expect(s.every(i => i.effectiveTransS === 0)).toBe(true)
  })

  it('marks everything after an untimed stimulus as depending on a click', () => {
    const withManual = [items[0], { name: 'Task', duration: null }, items[1]]
    const { items: s, totalExpected } = buildPlaylistSchedule(withManual, { autoTransition: false, blackscreen: false, transitionTime: 0 }, formatDuration, labels)
    expect(s[1].isUntimed).toBe(true)
    expect(s[1].endStr).toBe('after 0s')
    expect(s[2].startStr).toBe('click')
    expect(totalExpected).toBe('00:00:14+ (manual)')
  })

  it('keeps millisecond durations', () => {
    const { items: s } = buildPlaylistSchedule([{ name: 'X', duration: 1.25 }, { name: 'Y', duration: 0.5 }], { autoTransition: false }, formatDuration, labels)
    expect(s[1].startStr).toBe('00:00:01.250')
    expect(s[1].endStr).toBe('00:00:01.750')
  })
})

describe('log export', () => {
  const logs = [
    { iso: '2026-10-29T06:48:14.818Z', runElapsedS: 10.0771, kind: 'trigger', code: '2', msg: 'End: "Song", A', status: 'confirmed', roundTripMs: 1.234, engineWallNs: '1793252894818269100', error: null, isWarning: false },
    { iso: '2026-10-29T06:48:04.741Z', runElapsedS: 0, kind: 'trigger', code: '1', msg: 'Start', status: 'not_sent', roundTripMs: null, engineWallNs: null, error: 'engine not connected', isWarning: true }
  ]

  it('quotes cells that need it', () => {
    expect(csvCell('plain')).toBe('plain')
    expect(csvCell('a;b')).toBe('"a;b"')
    expect(csvCell('a,b')).toBe('a,b')
    expect(csvCell(1.5)).toBe('1,5')
    expect(csvCell('=1+1')).toBe("'=1+1")
    expect(csvCell('-3,5')).toBe('-3,5')
    expect(csvCell('say "hi"')).toBe('"say ""hi"""')
    expect(csvCell(null)).toBe('')
  })

  it('writes chronological CSV rows', () => {
    const lines = buildLogCsv(logs).split('\n')
    expect(lines[0].startsWith('\uFEFFclient_time_iso;')).toBe(true)
    expect(lines[1]).toContain('Start')
    expect(lines[1]).toContain('not_sent')
    expect(lines[2]).toContain('"End: ""Song"", A"')
    expect(lines[2]).toContain('1793252894818269100')
  })

  it('builds the payload for the backend', () => {
    const payload = toTriggerEventPayload({ ...logs[0], sequence: 7 })
    expect(payload).toEqual({
      sequence: 7, kind: 'trigger', trigger_value: '2', message: 'End: "Song", A', status: 'confirmed',
      client_time: '2026-10-29T06:48:14.818Z', run_elapsed_s: 10.0771, roundtrip_ms: 1.234,
      engine_wall_ns: '1793252894818269100', lsl_time: null, error: '', is_warning: false
    })
    expect(toTriggerEventPayload({ ...logs[0], sequence: 8, lslTime: 4321.123456 }).lsl_time).toBe(4321.123456)
  })

  it('describes the delivery status', () => {
    expect(triggerStatusText({ status: 'confirmed', roundTripMs: 1.26 }, t)).toBe('OK 1.3 ms')
    expect(triggerStatusText({ status: 'pending' }, t)).toBe('…')
    expect(triggerStatusText({ status: 'not_sent' }, t)).toContain('trigger_not_sent')
    expect(triggerStatusText({ status: 'lsl_failed', error: 'LSL: nobody records the marker stream' }, t)).toContain('trigger_lsl_failed')
  })

  it('formats clock times with milliseconds', () => {
    expect(formatClock(new Date(2026, 9, 29, 6, 5, 4, 3).getTime())).toBe('06:05:04.003')
  })
})

describe('stimulusStartCode', () => {
  it('uses the stimulus trigger code when set', () => {
    expect(stimulusStartCode({ trigger_code: '11' }, '1')).toBe('11')
    expect(stimulusStartCode({ trigger_code: ' 12 ' }, '1')).toBe('12')
  })

  it('falls back to the generic start value', () => {
    expect(stimulusStartCode({ trigger_code: '' }, '1')).toBe('1')
    expect(stimulusStartCode({}, '1')).toBe('1')
    expect(stimulusStartCode(null, '1')).toBe('1')
  })
})

describe('findTriggerCodeConflicts', () => {
  const items = [
    { id: 1, name: 'Fixation', trigger_code: '' },
    { id: 2, name: 'Happy', trigger_code: '11' },
    { id: 3, name: 'Sad', trigger_code: '2' },
    { id: 3, name: 'Sad', trigger_code: '2' }
  ]

  it('reports codes that already mean something else', () => {
    expect(findTriggerCodeConflicts(items, { End: '2', Pause: '5' }))
      .toEqual([{ stimulus: 'Sad', code: '2', usedBy: 'End' }])
  })

  it('ignores unassigned roles and stimuli without code', () => {
    expect(findTriggerCodeConflicts(items, { End: null, Marker: '' })).toEqual([])
  })
})

const german = (key, params = {}) => key.split('.').reduce((at, part) => at[part], de).replace(/\{(\w+)\}/g, (_, name) => params[name])

describe('the course of a presentation', () => {
  it('is compared and put into words', () => {
    const flow = { ...emptyFlow(), autoTransition: true, transitionTimeS: 2.5, shuffle: true }
    expect(isSameFlow(flow, { ...flow })).toBe(true)
    expect(isSameFlow(flow, { ...flow, transitionTimeS: 3 })).toBe(false)
    expect(isSameFlow(emptyFlow(), { ...emptyFlow(), transitionTimeS: 3 })).toBe(true)
    expect(flowSummary(flow, german)).toBe('Übergangsmarker 2,5 s, gemischte Reihenfolge')
    expect(flowSummary(emptyFlow(), german)).toBe(de.presentation_flow.short.plain)
    expect(flowOf(null)).toEqual(emptyFlow())
  })

  it('mixes the same way for one session and differently for others', () => {
    const items = Array.from({ length: 12 }, (_, i) => i)
    const orders = Array.from({ length: 40 }, (_, session) => mixedOrder(items, `${session}:5:1:0`))
    expect(mixedOrder(items, '7:5:1:0')).toEqual(orders[7])
    expect(new Set(orders.map(String)).size).toBe(40)
    orders.forEach(order => expect([...order].sort((a, b) => a - b)).toEqual(items))
    const first = Array.from({ length: 1200 }, (_, session) => mixedOrder([0, 1, 2, 3], `${session}:1:1:0`)[0])
    for (const item of [0, 1, 2, 3]) expect(Math.abs(first.filter(entry => entry === item).length - 300)).toBeLessThan(75)
  })

  it('belongs to the right place when a playlist is shown twice', () => {
    const before = { component_id: 5, repeat: 0, playlist: 1, shown: true }
    const after = { component_id: 5, repeat: 1, playlist: 1, shown: false }
    const other = { component_id: 6, repeat: 0, playlist: 2, shown: false }
    const planned = [before, after, other]
    expect(choosePlanned(planned)).toBe(after)
    expect(choosePlanned(planned, { playlist: 1 })).toBe(after)
    expect(choosePlanned(planned, { playlist: 1, component: 5, repeat: 0 })).toBe(before)
    expect(choosePlanned(planned, { playlist: 2, component: 5, repeat: 0 })).toBe(other)
    expect(choosePlanned([])).toBe(null)
  })
})

describe('one block for pictures, sound and video', () => {
  it('replaces the gallery and reads what is stored', () => {
    expect(COMPONENT_KINDS.some(kind => kind.id === 'GALLERY')).toBe(false)
    expect(parameterOf('MEDIA', { media_asset_id: 4, caption: 'x' })).toMatchObject({ media_asset_ids: [4], caption: 'x', layout: 'grid' })
    expect(parameterOf('MEDIA', { media_asset_ids: [4, 5], layout: 'slideshow' })).toMatchObject({ media_asset_ids: [4, 5], layout: 'slideshow' })
    expect(parameterReady('MEDIA', parameterOf('MEDIA', {}))).toBe(false)
  })
})

describe('checks before a presentation: not chosen yet is not an error', () => {
  it('five states', () => {
    expect(preflightState({ ok: true })).toBe('ok')
    expect(preflightState({ ok: true, warn: true })).toBe('warn')
    expect(preflightState({ ok: false, todo: true })).toBe('todo')
    expect(preflightState({ ok: false, waiting: true, todo: true })).toBe('wait')
    expect(preflightState({ ok: false })).toBe('err')
    expect(['ok', 'warn', 'wait', 'todo', 'err'].map(preflightIcon).map(icon => `${icon.name}/${icon.tone}`))
      .toEqual(['check/ok', 'alert/warn', 'hourglass/muted', 'circle/muted', 'x/error'])
  })
})
