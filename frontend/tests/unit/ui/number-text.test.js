import { afterEach, describe, expect, it } from 'vitest'
import { computed } from 'vue'
import i18n from '@/i18n'
import { formatCell, histogramData } from '@/utils/analysis'
import { formatNumber } from '@/utils/analysis/studyAnalysis'
import { csvCell } from '@/utils/files/csv'
import { formatBytes } from '@/utils/files/files'
import { fixedNumber, shownNumber } from '@/utils/numberText'
import { formatSample } from '@/utils/signals/biosignal'
import { bandRange, formatBand, formatPower } from '@/utils/signals/eegBands'
import { formatValue } from '@/utils/signals/xdfViewer'
import { themed } from '@/utils/ui/chartTheme'

const before = i18n.global.locale.value
const speak = (language) => { i18n.global.locale.value = language }
const inBoth = (write) => ['de', 'en'].map((language) => {
  speak(language)
  return write()
})

afterEach(() => speak(before))

describe('numbers on the screen', () => {
  it('have a comma in German and a point in English', () => {
    expect(inBoth(() => [shownNumber(7.5), fixedNumber(4, 2), shownNumber(1234.5), shownNumber(-0.25)]))
      .toEqual([['7,5', '4,00', '1234,5', '-0,25'], ['7.5', '4.00', '1234.5', '-0.25']])
    expect([shownNumber(7.5, 'de'), shownNumber(7.5, 'en')]).toEqual(['7,5', '7.5'])
  })

  it('leave texts and empty values as they are', () => {
    expect(inBoth(() => [shownNumber('v1.2'), shownNumber(''), shownNumber(null), shownNumber(0)]))
      .toEqual([['v1.2', '', '', '0'], ['v1.2', '', '', '0']])
  })

  it('follow the language in every table and measurement', () => {
    const band = { low: 0.5, high: 4 }
    const range = (key, { from, to }) => `${from} bis ${to}`
    expect(inBoth(() => [
      formatNumber(3.14159), formatCell(12.345, 'number'), formatCell(0.0123, 'number', { format: 'p' }),
      formatCell(0.00002, 'number', { format: 'p' }), formatBand(0.885, true), formatPower(0.04567), formatValue(72), formatSample(3.14159, 'EDA'),
      formatBytes(1.5 * 1024 ** 2), bandRange(band, range), histogramData({ rows: [{ y: 0.1 }, { y: 0.9 }] }, { y: 'y', bins: 2 }).labels[0]
    ])).toEqual([
      ['3,14', '12,35', '0,012', '< 0,001', '88,5 %', '0,0457', '72,00', '3,14', '1,5 MB', '0,5 bis 4 Hz', '0 … 0,5'],
      ['3.14', '12.35', '0.012', '< 0.001', '88.5 %', '0.0457', '72.00', '3.14', '1.5 MB', '0.5 bis 4 Hz', '0 … 0.5']
    ])
  })

  it('change at once when somebody switches the language', () => {
    speak('de')
    const shown = computed(() => fixedNumber(1.5, 1))
    expect(shown.value).toBe('1,5')
    speak('en')
    expect(shown.value).toBe('1.5')
  })

  it('give charts the language of the app and files always the same comma', () => {
    expect(inBoth(() => [themed({}, {}).locale, csvCell(1.5)])).toEqual([['de', '1,5'], ['en', '1,5']])
  })
})
