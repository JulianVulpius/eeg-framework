import { describe, expect, it } from 'vitest'
import { ADDON_EXAMPLES } from '@/addons/examples/index.js'
import { isAnalysable } from '@/utils/analysis/triggerAnalysis'
import {
  buildChartData, createSampleBuffer, deviceSeconds, formatElapsed, formatSample, markerLabel, sampleKind, sampleValue
} from '@/utils/signals/biosignal'
import { isWatched } from '@/utils/signals/lsl'

describe('createSampleBuffer', () => {
  it('sends in batches and puts a failed batch back in front', () => {
    const buffer = createSampleBuffer()
    for (let i = 0; i < 5; i++) buffer.add({ value: i })
    const batch = buffer.take(3)
    expect(batch.map(s => s.value)).toEqual([0, 1, 2])
    expect(buffer.size).toBe(2)
    buffer.putBack(batch)
    expect(buffer.take(10).map(s => s.value)).toEqual([0, 1, 2, 3, 4])
  })

  it('drops the oldest samples when full and counts them', () => {
    const buffer = createSampleBuffer(3)
    for (let i = 0; i < 5; i++) buffer.add({ value: i })
    expect(buffer.size).toBe(3)
    expect(buffer.dropped).toBe(2)
    expect(buffer.take(3).map(s => s.value)).toEqual([2, 3, 4])
  })
})

describe('hub messages', () => {
  it('tells the kind of a signal and keeps the pulse as it was', () => {
    expect(sampleKind({ bpm: 72 })).toBe('HR')
    expect(sampleKind({ value: 72 })).toBe('HR')
    expect(sampleKind({ value: 3.2, kind: 'eda' })).toBe('EDA')
    expect(sampleKind({ value: 14, modality: 'RESP' })).toBe('RESP')
    expect(sampleKind({ value: 1, kind: '<script>' })).toBe('HR')
    expect(sampleValue({ value: 0, kind: 'EDA' })).toBe(0)
    expect(sampleValue({ value: -1.5, kind: 'TEMP' })).toBe(-1.5)
    expect(sampleValue({ value: 0 })).toBeNull()
    expect(sampleValue({ value: true, kind: 'EDA' })).toBeNull()
    expect(sampleValue({ value: 'x', kind: 'EDA' })).toBeNull()
    expect([formatSample(71.6, 'HR'), formatSample(3.14159, 'EDA'), formatSample(undefined, 'EDA')]).toEqual(['72', '3.14', '--'])
  })

  it('reads the value and the device time', () => {
    expect(sampleValue({ bpm: '72' })).toBe(72)
    expect(sampleValue({ bpm: 0 })).toBeNull()
    expect(sampleValue({ action: 'session_start' })).toBeNull()
    expect(deviceSeconds({ timestamp: 1700000000123 })).toBeCloseTo(1700000000.123)
    expect(deviceSeconds({ ts: 12.5 })).toBe(12.5)
    expect(deviceSeconds({ bpm: 70 })).toBeNull()
  })
})

describe('chart helpers', () => {
  it('formats elapsed time and marker labels', () => {
    expect(formatElapsed(65)).toBe('1:05')
    expect(formatElapsed(3725)).toBe('1:02:05')
    expect(markerLabel({ kind: 'trigger', trigger_value: '10', message: 'Stimulus A' })).toBe('#10 Stimulus A')
    expect(markerLabel({ kind: 'event', trigger_value: '', message: '' })).toBe('event')
  })

  it('puts markers on the top edge of the signal and draws the signal as a line', () => {
    const data = buildChartData(
      { points: [{ s: 0, v: 60 }, { s: 1, v: 80 }], markers: [{ s: 0.5, kind: 'event', message: 'Start' }] },
      { signalLabel: 'HR', markerLabelText: 'Markers' }
    )
    expect(data.datasets[0].data).toEqual([{ x: 0, y: 60 }, { x: 1, y: 80 }])
    expect(data.datasets[1].data).toEqual([{ x: 0.5, y: 80, label: 'Start' }])
    expect(data.datasets.map(dataset => dataset.showLine)).toEqual([true, false])
  })
})

describe('signals and examples', () => {
  it('a stream that is already shown gets no second button', () => {
    const stream = { uid: 'u1', name: 'OpenBCI', source_id: 's1' }
    expect(isWatched(stream, [])).toBe(false)
    expect(isWatched(stream, [{ running: true, kind: 'lsl:u1' }])).toBe(true)
    expect(isWatched(stream, [{ running: true, kind: 'unicorn', status: { stream: { source_id: 's1', name: 'OpenBCI' } } }])).toBe(true)
    expect(isWatched({ ...stream, source_id: '' }, [{ running: true, kind: 'x', status: { stream: { source_id: '', name: 'OpenBCI' } } }])).toBe(false)
  })

  it('markers can be checked in BDF and EDF files too', () => {
    expect(['a.csv', 'a.BDF', 'a.edf'].every(isAnalysable)).toBe(true)
    expect(isAnalysable('a.xdf')).toBe(false)
  })

  it('there is one example, the rest are ready-made tasks', () => {
    expect(ADDON_EXAMPLES.map(example => example.key)).toEqual(['reaction_time'])
  })
})
