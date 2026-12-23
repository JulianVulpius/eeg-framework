import { afterAll, beforeAll, describe, expect, it } from 'vitest'
import i18n from '@/i18n'
import de from '@/locales/de.json'
import en from '@/locales/en.json'
import { useFormatters } from '@/composables/useFormatters'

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
