import { describe, expect, it } from 'vitest'
import { drawSignals } from '@/utils/signals/signalDrawing'

const COLOURS = { line: 'line', grid: 'grid', text: 'text' }

const recorder = () => {
  const calls = []
  const take = (name) => (...values) => { calls.push([name, ...values]) }
  const ctx = Object.fromEntries(['beginPath', 'moveTo', 'lineTo', 'stroke', 'fill', 'arc', 'fillText'].map(name => [name, take(name)]))
  return { ctx, of: (...names) => calls.filter(([name]) => names.includes(name)) }
}
const bufferOf = (rows) => ({
  size: rows.length, t: rows.map((_, index) => index), min: rows, max: rows, latest: rows.length ? rows.length - 1 : null,
  last: (channel) => rows.at(-1)?.[channel] ?? null
})
const draw = (channels, rows, more = {}) => {
  const seen = recorder()
  drawSignals(seen.ctx, { width: 400, laneHeight: 30, channels, buffer: bufferOf(rows), windowS: 10, isReduced: false, colours: COLOURS, ...more })
  return seen
}
const curve = (seen) => seen.of('moveTo', 'lineTo').slice(2).map(([name]) => name)

describe('the running curves of a stream', () => {
  it('a missing value leaves a gap instead of a straight line', () => {
    const seen = draw(['Fz'], [[1], [2], [null], [3], [4]])
    expect(curve(seen)).toEqual(['moveTo', 'lineTo', 'moveTo', 'lineTo'])
    expect(seen.of('arc')).toHaveLength(4)
  })

  it('a reduced stream shows lowest and highest value of every step, without dots', () => {
    const seen = draw(['Fz'], [[1], [2]], { isReduced: true })
    expect(curve(seen)).toEqual(['moveTo', 'lineTo', 'lineTo', 'lineTo'])
    expect(seen.of('arc')).toHaveLength(0)
  })

  it('every channel has its name, its lane and its last value with the unit', () => {
    const seen = draw(['Fz', ''], [[1, 250.4]], { unit: ' bpm' })
    expect(seen.of('fillText').map(([, text, , y]) => [text, y])).toEqual([['Fz', 15], ['1.0 bpm', 15], ['ch2', 45], ['250 bpm', 45]])
  })

  it('without values only the frame stays', () => {
    const seen = draw(['Fz'], [])
    expect(seen.of('fillText')).toHaveLength(1)
    expect(curve(seen)).toEqual([])
  })
})
