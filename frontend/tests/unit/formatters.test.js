import { describe, it, expect } from 'vitest'
import { useFormatters } from '@/composables/useFormatters'

const { formatDuration, parseDuration } = useFormatters()

describe('formatDuration', () => {
  it('formats whole seconds as HH:MM:SS', () => {
    expect(formatDuration(0)).toBe('00:00:00')
    expect(formatDuration(190)).toBe('00:03:10')
    expect(formatDuration(3661)).toBe('01:01:01')
  })

  it('adds milliseconds only when present', () => {
    expect(formatDuration(1.25)).toBe('00:00:01.250')
    expect(formatDuration(10.077)).toBe('00:00:10.077')
  })

  it('returns zero for empty values', () => {
    expect(formatDuration(null)).toBe('00:00:00')
    expect(formatDuration(undefined)).toBe('00:00:00')
  })
})

describe('parseDuration', () => {
  it('parses seconds, MM:SS and HH:MM:SS', () => {
    expect(parseDuration('45')).toBe(45)
    expect(parseDuration('03:10')).toBe(190)
    expect(parseDuration('01:00:05')).toBe(3605)
  })

  it('keeps milliseconds and accepts a decimal comma', () => {
    expect(parseDuration('1.250')).toBe(1.25)
    expect(parseDuration('00:02,5')).toBe(2.5)
  })

  it('returns null for empty or invalid input', () => {
    expect(parseDuration('')).toBeNull()
    expect(parseDuration('1.2.3')).toBeNull()
    expect(parseDuration('1:2:3:4')).toBeNull()
  })

  it('round-trips with formatDuration', () => {
    for (const value of [0.001, 1.5, 59.999, 190, 3725.125]) {
      expect(parseDuration(formatDuration(value))).toBe(value)
    }
  })
})
