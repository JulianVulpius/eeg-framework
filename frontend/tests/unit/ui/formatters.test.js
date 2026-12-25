import { afterAll, beforeAll, describe, expect, it } from 'vitest'
import { useFormatters } from '@/composables/useFormatters'
import i18n from '@/i18n'
import de from '@/locales/de.json'
import en from '@/locales/en.json'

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

const { formatPeriod } = useFormatters()
const t = (...args) => i18n.global.t(...args)
const before = i18n.global.locale.value
beforeAll(() => {
  i18n.global.setLocaleMessage('de', de)
  i18n.global.setLocaleMessage('en', en)
})
afterAll(() => { i18n.global.locale.value = before })

describe('a period names the day only once', () => {
  it('shows only the time of the end on the same day', () => {
    i18n.global.locale.value = 'de'
    expect(formatPeriod('2026-12-23T11:01:05', '2026-12-23T11:42:40')).toBe('23.12.2026, 11:01 bis 11:42')
    i18n.global.locale.value = 'en'
    expect(formatPeriod('2026-12-23T11:01:05', '2026-12-23T11:42:40')).toBe('2026-12-23, 11:01 to 11:42')
  })

  it('shows both days when the end is on another day', () => {
    i18n.global.locale.value = 'de'
    expect(formatPeriod('2026-12-23T23:50:00', '2026-12-24T00:10:00')).toBe('23.12.2026, 23:50 bis 24.12.2026, 00:10')
  })

  it('shows one time without an end or within the same minute', () => {
    i18n.global.locale.value = 'de'
    expect(formatPeriod('2026-12-23T11:01:05', null)).toBe('23.12.2026, 11:01')
    expect(formatPeriod('2026-12-23T11:01:05', '2026-12-23T11:01:40')).toBe('23.12.2026, 11:01')
  })
})

describe('counted texts have a singular form', () => {
  it.each([
    ['admin.user_count', 'count', '1 aktives Konto', '2 aktive Konten', '0 aktive Konten'],
    ['data_import.apply', 'n', 'Importieren (1 Zeile)', 'Importieren (2 Zeilen)', 'Importieren (0 Zeilen)'],
    ['builder.blocks_count', 'n', '1 Baustein', '2 Bausteine', '0 Bausteine'],
    ['tour.learning_cleaned', 'n', '1 Eintrag aus dem Lernpfad entfernt.', '2 Einträge aus dem Lernpfad entfernt.', '0 Einträge aus dem Lernpfad entfernt.']
  ])('%s', (key, name, one, two, none) => {
    i18n.global.locale.value = 'de'
    expect([1, 2, 0].map(n => t(key, { [name]: n }, n))).toEqual([one, two, none])
  })
})
