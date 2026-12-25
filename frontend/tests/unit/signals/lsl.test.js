import { describe, expect, it } from 'vitest'
import { channelRange, createLiveBuffer, parsePeers, streamLabel, triggerCheckState } from '@/utils/signals/lsl'
import { freeCodes } from '@/utils/signals/markerCodes'

describe('lsl helpers', () => {
  it('labels streams and splits computer lists', () => {
    expect(streamLabel({ name: 'UN-1', type: 'EEG', channel_count: 17, nominal_srate: 250 })).toBe('UN-1 · EEG · 17 ch · 250 Hz')
    expect(streamLabel({ name: 'HR', type: 'HeartRate', channel_count: 1, nominal_srate: 0 }, 'unregelmäßig'))
      .toBe('HR · HeartRate · 1 ch · unregelmäßig')
    expect(parsePeers(' 192.168.1.20, labpc-2\n10.0.0.5;192.168.1.20 ')).toEqual(['192.168.1.20', 'labpc-2', '10.0.0.5'])
    expect(parsePeers('')).toEqual([])
  })

  it('rates the trigger check', () => {
    expect(triggerCheckState(null)).toBe('none')
    expect(triggerCheckState({ marker_stream: 'M', markers: 3, triggers_in_file_window: 0, matched: 0 })).toBe('markers_only')
    expect(triggerCheckState({ marker_stream: 'M', markers: 3, triggers_in_file_window: 3, matched: 3 })).toBe('ok')
    expect(triggerCheckState({ marker_stream: 'M', markers: 3, triggers_in_file_window: 3, matched: 2 })).toBe('warn')
  })

  it('keeps only the last seconds in the live buffer', () => {
    const buffer = createLiveBuffer(2)
    buffer.push({ t: [0, 1, 2], min: [[0], [1], [2]], max: [[0], [1], [5]] })
    buffer.push({ t: [3, 4], min: [[3], [4]], max: [[3], [null]] })
    expect(buffer.t).toEqual([2, 3, 4])
    expect(buffer.last(0)).toBe(3)
    const [low, high] = channelRange(buffer, 0)
    expect(Math.abs(low - 1.7) < 1e-9 && Math.abs(high - 5.3) < 1e-9).toBe(true)
    buffer.push({ t: [0.5], min: [[9]], max: [[9]] })
    expect(buffer.t).toEqual([0.5])
    expect(channelRange(buffer, 0)).toEqual([8, 10])
    buffer.push({ t: [] })
    expect(buffer.size).toBe(1)
  })
})

describe('markers', () => {
  it('proposes codes that nobody uses yet', () => {
    expect(freeCodes([{ trigger_character: '1' }, { trigger_character: ' 3 ' }], 2)).toEqual(['2', '4'])
    expect(freeCodes(Array.from({ length: 255 }, (_, i) => ({ trigger_character: String(i + 1) })), 2)).toEqual([])
  })
})
