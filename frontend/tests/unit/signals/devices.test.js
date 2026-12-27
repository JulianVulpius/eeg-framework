import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import LslSourceCard from '@/components/domain/signals/LslSourceCard.vue'
import { batteryLevel, deviceLabel, qualityCounts, qualityDetail } from '@/utils/signals/lsl'
import { fakeBrowser, mountPage, restore, t } from '../mountPage.js'

let page
const source = { kind: 'test', label: 'Testsignal', description: '', available: true, config_fields: [], running: false }
const running = { ...source, running: true, status: { state: 'running', samples: 3, stream: { name: 'Test', type: 'EEG', channel_count: 1 } } }
const show = async (card, controls) => {
  await page?.leave()
  page = await mountPage(LslSourceCard, { source: card, controls })
  return page.nodes(node => node.type === 'button').length
}

beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
})
afterEach(async () => {
  await page?.leave()
  page = null
  restore()
})

describe('the card of a signal', () => {
  it('starts and stops the signal on the computer of the lab', async () => {
    expect(await show(source, true)).toBe(1)
    expect(page.button(t('actions.start'))).toBeTruthy()
    expect(await show(running, true)).toBeGreaterThan(0)
  })

  it('only shows the state on a device that may not control the engine', async () => {
    expect(await show(source, false)).toBe(0)
    expect(page.text).toContain(t('lsl.sources.control_on_lab_pc'))
    expect(await show(running, false)).toBe(0)
    expect(page.text).toContain('Testsignal')
  })
})

describe('live signal quality and Bluetooth devices', () => {
  it('counts the channels per status', () => {
    const quality = { channels: [{ status: 'good' }, { status: 'bad' }, { status: 'good' }, { status: 'check' }, { status: 'unknown' }] }
    expect(qualityCounts(quality)).toEqual({ good: 2, check: 1, bad: 1 })
    expect(qualityCounts(null)).toEqual({ good: 0, check: 0, bad: 0 })
  })

  it('classifies the battery level of the Unicorn', () => {
    expect(batteryLevel(80)).toBe('ok')
    expect(batteryLevel(20)).toBe('low')
    expect(batteryLevel(9.5)).toBe('critical')
    expect(batteryLevel(null)).toBe(null)
  })

  it('describes a channel and a device', () => {
    expect(qualityDetail({ rms: 7.456, line: 0.031 })).toBe('RMS 7,5 µV · 50 Hz 3 %')
    expect(qualityDetail({ rms: null })).toBe('')
    expect(deviceLabel({ name: 'Forerunner', uid: 'C4:00', rssi: -61 })).toBe('Forerunner · C4:00 · -61 dBm')
    expect(deviceLabel({ name: '', uid: 'AA:01', rssi: null })).toBe('? · AA:01')
  })
})
