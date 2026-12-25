import { describe, expect, it } from 'vitest'
import { drawSamplePicture, SAMPLE_PICTURE_NAME, SAMPLE_TONE_NAME, toneWav } from '@/utils/files/sampleMedia'
import { TOURS } from '@/utils/help/tours'

describe('sample media for the learning path', () => {
  it('the tone is a real WAV file: header, length, quiet at both ends', () => {
    const bytes = toneWav({ seconds: 0.5, hz: 440, rate: 8000 })
    const view = new DataView(bytes.buffer)
    const text = (offset) => String.fromCharCode(...bytes.slice(offset, offset + 4))
    expect([text(0), text(8), text(12), text(36)]).toEqual(['RIFF', 'WAVE', 'fmt ', 'data'])
    expect([bytes.length, view.getUint32(4, true), view.getUint32(40, true)]).toEqual([44 + 8000, 36 + 8000, 8000])
    expect([view.getUint16(20, true), view.getUint16(22, true), view.getUint32(24, true), view.getUint16(34, true)]).toEqual([1, 1, 8000, 16])
    const sample = (i) => view.getInt16(44 + i * 2, true)
    expect([sample(0), sample(3999)]).toEqual([0, 0])
    const loudest = Math.max(...Array.from({ length: 4000 }, (_, i) => Math.abs(sample(i))))
    expect(loudest > 12000 && loudest < 14000).toBe(true)
    expect(toneWav().length).toBe(44 + 22050 * 2)
    expect([SAMPLE_TONE_NAME, SAMPLE_PICTURE_NAME]).toEqual(['beispielton.wav', 'beispielbild.png'])
  })

  it('the picture is drawn with simple shapes and the given word', () => {
    const calls = []
    const context = new Proxy({}, { get: (target, name) => (name in target ? target[name] : (...args) => calls.push([name, ...args])), set: (target, name, value) => { target[name] = value; return true } })
    drawSamplePicture(context, 800, 600, 'Beispielbild')
    expect(calls.filter(call => call[0] === 'fillRect').length).toBe(2)
    expect(calls.some(call => call[0] === 'arc')).toBe(true)
    expect(calls.find(call => call[0] === 'fillText').slice(1, 2)).toEqual(['Beispielbild'])
    calls.length = 0
    drawSamplePicture(context, 800, 600)
    expect(calls.some(call => call[0] === 'fillText')).toBe(false)
  })

  it('the tour "create a stimulus" practises a picture as well', () => {
    const tour = TOURS.find(entry => entry.id === 'build_stimulus')
    expect(tour.steps.map(step => step.key)).toEqual(['intro', 'add', 'fill', 'add_picture', 'picture', 'done'])
    expect(Boolean(tour.steps[3].waitFor && tour.steps[4].waitFor?.gone)).toBe(true)
  })
})
