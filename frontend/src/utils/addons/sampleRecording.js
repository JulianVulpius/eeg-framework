const SAMPLE_CHANNELS = ['Fz', 'C3', 'Cz', 'C4', 'Pz', 'PO7', 'Oz', 'PO8']
export const SAMPLE_SRATE = 250
const EEG_SECONDS = 120
const PULSE_SECONDS = 240
const P300 = { time: 0.3, width: 0.05, size: 12, weights: [0.4, 0.45, 0.75, 0.45, 1, 0.55, 0.5, 0.55] }
const ALPHA = [1, 1, 1.5, 1, 3, 5, 6, 5]
const HUM_CHANNEL = 3

const WORDS = {
  de: { target: 'Ziel', standard: 'Standard', rest: 'Ruhe', task: 'Aufgabe', subject: 'Beispiel', phase: 'Beispielaufnahme' },
  en: { target: 'Target', standard: 'Standard', rest: 'Rest', task: 'Task', subject: 'Example', phase: 'Example recording' }
}
export const sampleWords = (language) => (String(language || 'de').toLowerCase().startsWith('en') ? WORDS.en : WORDS.de)

function dice (seed) {
  let state = seed >>> 0
  const next = () => {
    state = (state + 0x6D2B79F5) | 0
    let value = Math.imul(state ^ (state >>> 15), 1 | state)
    value = (value + Math.imul(value ^ (value >>> 7), 61 | value)) ^ value
    return ((value ^ (value >>> 14)) >>> 0) / 4294967296
  }
  return { next, normal: () => Math.sqrt(-2 * Math.log(1 - next())) * Math.cos(2 * Math.PI * next()) }
}

function eeg (words) {
  const random = dice(7)
  const samples = EEG_SECONDS * SAMPLE_SRATE
  const markers = []
  for (let time = 4, number = 0; time < EEG_SECONDS - 2; time += 1.4 + random.next() * 0.4, number++) {
    const target = number % 4 === 2
    markers.push({ time: Math.round(time * 1000) / 1000, value: target ? '2' : '1', label: target ? words.target : words.standard })
  }
  const times = Float64Array.from({ length: samples }, (_, index) => index / SAMPLE_SRATE)
  const values = new Float32Array(samples * SAMPLE_CHANNELS.length)
  SAMPLE_CHANNELS.forEach((_, channel) => {
    const phase = random.next() * 6.28
    let slow = 0
    for (let index = 0; index < samples; index++) {
      slow = slow * 0.98 + random.normal() * 0.4
      let value = slow + random.normal() * 2.5 + ALPHA[channel] * Math.sin(2 * Math.PI * 10.1 * times[index] + phase)
      if (channel === HUM_CHANNEL) value += 45 * Math.sin(2 * Math.PI * 50 * times[index])
      values[channel * samples + index] = value
    }
    for (const marker of markers) {
      if (marker.label !== words.target) continue
      const from = Math.round(marker.time * SAMPLE_SRATE)
      for (let index = from; index < from + SAMPLE_SRATE && index < samples; index++) {
        const distance = (times[index] - marker.time - P300.time) / P300.width
        values[channel * samples + index] += P300.size * P300.weights[channel] * Math.exp(-distance * distance / 2)
      }
    }
  })
  return { signal: 'eeg', type: 'EEG', srate: SAMPLE_SRATE, unit: 'µV', channels: [...SAMPLE_CHANNELS], samples, markers, times, values }
}

function pulse (words) {
  const random = dice(11)
  const markers = [{ time: 0, value: '1', label: words.rest }, { time: PULSE_SECONDS / 2, value: '2', label: words.task }]
  const beats = []
  for (let time = 0.4; time < PULSE_SECONDS;) {
    const interval = (time < PULSE_SECONDS / 2 ? 60000 / 65 : 60000 / 90) + random.normal() * (time < PULSE_SECONDS / 2 ? 30 : 12)
    time += interval / 1000
    if (time < PULSE_SECONDS) beats.push([time, interval])
  }
  const times = Float64Array.from(beats, beat => beat[0])
  const values = new Float32Array(beats.length * 2)
  beats.forEach(([, interval], index) => {
    values[index] = 60000 / interval
    values[beats.length + index] = interval
  })
  return {
    signal: 'pulse', type: 'HeartRate', srate: 0, unit: 'bpm', channels: ['heart_rate', 'rr_interval'], samples: beats.length,
    markers, times, values
  }
}

export function sampleRecording (signal = 'eeg', language = 'de') {
  return signal === 'pulse' ? pulse(sampleWords(language)) : eeg(sampleWords(language))
}

export function encodeRecording ({ times, values, ...header }) {
  let head = new TextEncoder().encode(JSON.stringify(header))
  const padded = new Uint8Array(head.length + ((8 - (head.length + 4) % 8) % 8)).fill(32)
  padded.set(head)
  head = padded
  const buffer = new ArrayBuffer(4 + head.length + times.byteLength + values.byteLength)
  new DataView(buffer).setUint32(0, head.length, true)
  new Uint8Array(buffer).set(head, 4)
  new Float64Array(buffer, 4 + head.length, times.length).set(times)
  new Float32Array(buffer, 4 + head.length + times.byteLength, values.length).set(values)
  return buffer
}

export function sampleEntry (signal, language) {
  const words = sampleWords(language)
  const recording = sampleRecording(signal === 'pulse' ? 'pulse' : 'eeg', language)
  return {
    key: 'sample',
    sample: true,
    session_id: 0,
    subject: words.subject,
    group: '-',
    phase_order: 1,
    phase: words.phase,
    file: signal === 'pulse' ? 'beispiel-puls' : 'beispiel-eeg',
    signal: recording.signal,
    type: recording.type,
    channels: recording.channels,
    srate: recording.srate,
    samples: recording.samples,
    duration_s: recording.times[recording.samples - 1],
    recording
  }
}

export function fittingSettings (manifest, values, offer, choose = false) {
  const result = { ...(values || {}) }
  const used = new Set()
  for (const setting of manifest?.settings || []) {
    const names = { marker: offer.markers, channel: offer.channels }[setting.type]
    if (!names?.length) continue
    if (result[setting.key] === undefined && setting.default && !names.includes(setting.default)) {
      result[setting.key] = choose && !setting.optional ? names.find(name => !used.has(name)) || names[0] : ''
    }
    used.add(result[setting.key] ?? setting.default)
  }
  return result
}

export const markerNames = (markers) => [...new Set(markers.flatMap(marker => [marker.label, marker.value]).filter(Boolean))]

export function rareMarkersFirst (markers) {
  const count = (name) => markers.filter(marker => [marker.label, marker.value].includes(name)).length
  return markerNames(markers).sort((one, other) => count(one) - count(other))
}
