import { describe, expect, it } from 'vitest'
import { QR_INTERNALS, qrMatrix, qrSvg } from '@/utils/files/qrcode'

const fingerprint = (m) => m.flat().reduce((h, b, i) => (h * 31 + (b ? 1 : 0) + i) % 1000000007, 0)

describe('qrcode', () => {
  it('computes the Reed-Solomon codewords of the example in ISO/IEC 18004', () => {
    const data = [0x10, 0x20, 0x0c, 0x56, 0x61, 0x80, 0xec, 0x11, 0xec, 0x11, 0xec, 0x11, 0xec, 0x11, 0xec, 0x11]
    expect(QR_INTERNALS.rsRemainder(data, QR_INTERNALS.rsDivisor(10)))
      .toEqual([165, 36, 212, 193, 237, 54, 199, 135, 44, 85])
  })

  it('picks the smallest version that fits', () => {
    expect(qrMatrix('A').length).toBe(21)
    expect(qrMatrix('http://192.168.178.20:5173/login?username=S001').length).toBe(33)
    expect(QR_INTERNALS.alignmentPositions(7, 45)).toEqual([6, 22, 38])
    expect(() => qrMatrix('x'.repeat(700))).toThrow()
  })

  it('has the three finder patterns and the timing lines', () => {
    const m = qrMatrix('EEG Framework')
    const n = m.length
    for (const [x0, y0] of [[0, 0], [n - 7, 0], [0, n - 7]]) {
      expect(m[y0][x0]).toBe(true)
      expect(m[y0 + 1][x0 + 1]).toBe(false)
      expect(m[y0 + 3][x0 + 3]).toBe(true)
    }
    for (let i = 8; i < n - 8; i++) {
      expect(m[6][i]).toBe(i % 2 === 0)
      expect(m[i][6]).toBe(i % 2 === 0)
    }
    expect(m[n - 8][8]).toBe(true)
  })

  it('stays the same for a typical login address', () => {
    expect(fingerprint(qrMatrix('http://192.168.178.20:5173/login?username=S001'))).toBe(234411620)
  })

  it('renders an SVG with a quiet zone', () => {
    const svg = qrSvg('A', { scale: 2, margin: 4 })
    expect(svg.startsWith('<svg')).toBe(true)
    expect(svg).toContain('viewBox="0 0 29 29"')
    expect(svg).toContain('width="58"')
  })
})
